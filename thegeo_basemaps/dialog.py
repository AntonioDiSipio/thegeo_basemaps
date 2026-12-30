"""Modern styled, searchable, categorized PyQt catalog dialog for TheGeo Basemaps."""

from __future__ import annotations

import os
from collections import defaultdict
from typing import Dict, List, Tuple

from qgis.core import Qgis, QgsCoordinateTransform, QgsProject, QgsSettings, QgsVectorLayer
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont, QIcon, QPixmap
from qgis.PyQt.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .importer import (
    CATALOG_SOURCES,
    categorize_connection,
    cleanup_legacy_truncated_keys,
    get_plugin_version,
    import_entries,
    parse_connections,
    remove_entries,
    resolve_xml_path,
)
from .istat_downloader import (
    ISTAT_DATASETS,
    IstatDataset,
    IstatDownloadWorker,
    IstatFilter,
    build_subset_expression,
    classify_istat_shapefile,
    clear_istat_cache,
    friendly_istat_layer_name,
    get_cache_size_bytes,
    get_istat_cache_dir,
    is_dataset_cached,
    load_istat_index,
    resolve_istat_style_path,
    should_load_layer,
)

_PROTOCOL_COLORS = {
    "wms": "#1565C0",
    "wfs": "#2E7D32",
    "arcgis": "#E65100",
}

_SOURCE_ICONS = {
    "Agenzia delle Entrate": "🏛️",
    "AUBAC (Appennino Centrale)": "🌊",
    "Geoportale Nazionale (MASE)": "🌍",
    "Regione Abruzzo": "⛰️",
}

_CHECKED = Qt.CheckState.Checked if hasattr(Qt, "CheckState") else Qt.Checked
_UNCHECKED = Qt.CheckState.Unchecked if hasattr(Qt, "CheckState") else Qt.Unchecked
_PARTIAL = Qt.CheckState.PartiallyChecked if hasattr(Qt, "CheckState") else Qt.PartiallyChecked
_ITEM_CHECKABLE = Qt.ItemFlag.ItemIsUserCheckable if hasattr(Qt, "ItemFlag") else Qt.ItemIsUserCheckable
_ITEM_TRISTATE = Qt.ItemFlag.ItemIsAutoTristate if hasattr(Qt, "ItemFlag") else Qt.ItemIsAutoTristate
_USER_ROLE = Qt.ItemDataRole.UserRole if hasattr(Qt, "ItemDataRole") else Qt.UserRole
_ALIGN_CENTER = Qt.AlignmentFlag.AlignCenter if hasattr(Qt, "AlignmentFlag") else Qt.AlignCenter

_DIALOG_STYLESHEET = """
QDialog {
    background-color: #F4F6F9;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
    color: #1E293B;
}
QFrame#HeaderBanner {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0F3D6E, stop:0.65 #1565C0, stop:1 #2E7D32);
    border-radius: 10px;
}
QFrame#FilterCard, QFrame#FooterCard {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
}
QLineEdit#SearchInput {
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
    color: #0F172A;
}
QLineEdit#SearchInput:focus {
    background-color: #FFFFFF;
    border: 1.5px solid #1565C0;
}
QComboBox#SourceCombo {
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 5px 10px;
    font-size: 12px;
    color: #0F172A;
}
QComboBox#SourceCombo:hover {
    border-color: #94A3B8;
}
QPushButton.chip {
    background-color: #F1F5F9;
    color: #475569;
    border: 1px solid #CBD5E1;
    border-radius: 13px;
    padding: 4px 12px;
    font-size: 11px;
    font-weight: 600;
}
QPushButton.chip:hover {
    background-color: #E2E8F0;
}
QPushButton#ChipAll:checked {
    background-color: #0F172A;
    color: #FFFFFF;
    border-color: #0F172A;
}
QPushButton#ChipWms:checked {
    background-color: #1565C0;
    color: #FFFFFF;
    border-color: #1565C0;
}
QPushButton#ChipWfs:checked {
    background-color: #2E7D32;
    color: #FFFFFF;
    border-color: #2E7D32;
}
QPushButton#ChipArcgis:checked {
    background-color: #E65100;
    color: #FFFFFF;
    border-color: #E65100;
}
QTreeWidget#CatalogTree {
    background-color: #FFFFFF;
    alternate-background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    outline: none;
    padding: 2px;
}
QTreeWidget#CatalogTree::item {
    padding: 5px 4px;
    border-radius: 4px;
}
QTreeWidget#CatalogTree::item:hover {
    background-color: #EFF6FF;
}
QTreeWidget#CatalogTree::item:selected {
    background-color: #DBEAFE;
    color: #0F172A;
}
QHeaderView::section {
    background-color: #F1F5F9;
    color: #475569;
    font-weight: bold;
    font-size: 11px;
    padding: 6px 8px;
    border: none;
    border-bottom: 1px solid #E2E8F0;
}
QPushButton#SecondaryBtn {
    background-color: #FFFFFF;
    color: #334155;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 5px 11px;
    font-size: 11px;
    font-weight: 600;
}
QPushButton#SecondaryBtn:hover {
    background-color: #F1F5F9;
    border-color: #94A3B8;
}
QPushButton#DangerBtn {
    background-color: #FFFFFF;
    color: #B91C1C;
    border: 1px solid #FCA5A5;
    border-radius: 6px;
    padding: 6px 13px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton#DangerBtn:hover {
    background-color: #FEF2F2;
    border-color: #EF4444;
}
QPushButton#PrimaryBtn {
    background-color: #2E7D32;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 7px 18px;
    font-size: 12px;
    font-weight: bold;
}
QPushButton#PrimaryBtn:hover {
    background-color: #1B5E20;
}
QPushButton#PrimaryBtn:disabled {
    background-color: #94A3B8;
}
QLabel#UrlPreview {
    background-color: #F1F5F9;
    color: #475569;
    border-radius: 5px;
    padding: 5px 8px;
    font-size: 11px;
}
QFrame#IstatCard {
    background-color: #FFFFFF;
    border: 1px solid #C7D2FE;
    border-left: 4px solid #1565C0;
    border-radius: 8px;
}
QComboBox#IstatCombo {
    background-color: #F8FAFC;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 5px 10px;
    font-size: 12px;
    color: #0F172A;
}
QComboBox#IstatCombo:hover {
    border-color: #1565C0;
}
QPushButton#IstatBtn {
    background-color: #1565C0;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: bold;
}
QPushButton#IstatBtn:hover {
    background-color: #0D47A1;
}
QPushButton#IstatBtn:disabled {
    background-color: #94A3B8;
}
QProgressBar#IstatProgress {
    background-color: #E2E8F0;
    border: none;
    border-radius: 4px;
    height: 10px;
    text-align: center;
    font-size: 10px;
    color: #0F172A;
}
QProgressBar#IstatProgress::chunk {
    background-color: #1565C0;
    border-radius: 4px;
}
"""


class BasiCartograficheDialog(QDialog):
    """Modern searchable & categorized catalog explorer for TheGeo Basemaps."""

    def __init__(self, iface, plugin_dir: str, parent=None):
        super().__init__(parent or iface.mainWindow())
        self.iface = iface
        self.plugin_dir = plugin_dir
        self._leaf_items: List[QTreeWidgetItem] = []
        self._selected_protocol: str = ""
        self._istat_worker = None
        self._istat_index = load_istat_index(plugin_dir)
        self._setup_ui()
        self._populate_istat_regions()
        self._update_istat_cache_btn()
        self._populate_tree()
        self._update_selected_count()

    def _setup_ui(self) -> None:
        version = get_plugin_version(self.plugin_dir)
        self.setWindowTitle(f"TheGeo Basemaps v{version}")
        icon_path = os.path.join(self.plugin_dir, "icon.svg")
        if os.path.isfile(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        self.resize(880, 720)
        self.setMinimumSize(720, 600)
        self.setStyleSheet(_DIALOG_STYLESHEET)

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(10)

        # 1. Hero Header Banner
        banner = QFrame()
        banner.setObjectName("HeaderBanner")
        banner_layout = QHBoxLayout(banner)
        banner_layout.setContentsMargins(14, 12, 14, 12)
        banner_layout.setSpacing(12)

        if os.path.isfile(icon_path):
            logo_lbl = QLabel()
            pm = QPixmap(icon_path)
            if not pm.isNull():
                smooth = (
                    Qt.TransformationMode.SmoothTransformation
                    if hasattr(Qt, "TransformationMode")
                    else Qt.SmoothTransformation
                )
                keep = (
                    Qt.AspectRatioMode.KeepAspectRatio
                    if hasattr(Qt, "AspectRatioMode")
                    else Qt.KeepAspectRatio
                )
                logo_lbl.setPixmap(pm.scaled(42, 42, keep, smooth))
                banner_layout.addWidget(logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title_lbl = QLabel(
            f"<span style='color:#FFFFFF; font-size:16px; font-weight:bold;'>TheGeo Basemaps</span> "
            f"<span style='background-color:rgba(255,255,255,0.22); color:#FFFFFF; "
            f"font-size:11px; padding:1px 6px; border-radius:8px;'>v{version}</span>"
        )
        sub_lbl = QLabel(
            "<span style='color:#E2E8F0; font-size:11px;'>"
            "Catalogo basi cartografiche italiane — cerca, filtra e importa in QGIS solo i servizi che ti servono"
            "</span>"
        )
        title_col.addWidget(title_lbl)
        title_col.addWidget(sub_lbl)
        banner_layout.addLayout(title_col, stretch=1)

        self.lbl_badge_total = QLabel("")
        self.lbl_badge_total.setStyleSheet(
            "background-color: rgba(255,255,255,0.18); color: #FFFFFF; "
            "border-radius: 12px; padding: 5px 12px; font-weight: bold; font-size: 11px;"
        )
        banner_layout.addWidget(self.lbl_badge_total)
        root_layout.addWidget(banner)

        # 2. Search & Filter Card
        filter_card = QFrame()
        filter_card.setObjectName("FilterCard")
        fc_layout = QVBoxLayout(filter_card)
        fc_layout.setContentsMargins(10, 10, 10, 10)
        fc_layout.setSpacing(8)

        search_row = QHBoxLayout()
        search_row.setSpacing(8)
        self.txt_search = QLineEdit()
        self.txt_search.setObjectName("SearchInput")
        self.txt_search.setPlaceholderText(
            "Cerca servizio... (es. ortofoto, PAI, alluvioni, catasto, valanghe, Natura 2000, ERDAS)"
        )
        self.txt_search.setClearButtonEnabled(True)
        self.txt_search.textChanged.connect(self._apply_filters)
        search_row.addWidget(self.txt_search, stretch=3)

        self.cmb_source = QComboBox()
        self.cmb_source.setObjectName("SourceCombo")
        self.cmb_source.addItem("Tutte le fonti", "")
        seen_sources = []
        for src in CATALOG_SOURCES:
            if src.source_label not in seen_sources:
                seen_sources.append(src.source_label)
                icon_txt = _SOURCE_ICONS.get(src.source_label, "•")
                self.cmb_source.addItem(f"{icon_txt} {src.source_label}", src.source_label)
        self.cmb_source.currentIndexChanged.connect(self._apply_filters)
        search_row.addWidget(self.cmb_source, stretch=1)
        fc_layout.addLayout(search_row)

        # Protocol filter chips + quick tree controls
        chip_row = QHBoxLayout()
        chip_row.setSpacing(6)
        proto_lbl = QLabel("<span style='color:#64748B; font-size:11px; font-weight:600;'>Protocollo:</span>")
        chip_row.addWidget(proto_lbl)

        self._proto_group = QButtonGroup(self)
        self._proto_group.setExclusive(True)
        for obj_name, label, proto_val in (
            ("ChipAll", "Tutti", ""),
            ("ChipWms", "WMS / WMTS", "wms"),
            ("ChipWfs", "WFS", "wfs"),
            ("ChipArcgis", "ArcGIS REST", "arcgis"),
        ):
            btn = QPushButton(label)
            btn.setObjectName(obj_name)
            btn.setProperty("class", "chip")
            btn.setCheckable(True)
            if proto_val == "":
                btn.setChecked(True)
            btn.clicked.connect(lambda _chk, p=proto_val: self._set_protocol_filter(p))
            self._proto_group.addButton(btn)
            chip_row.addWidget(btn)

        chip_row.addStretch()

        for text, handler in (
            ("Espandi", self.tree_expand_all),
            ("Comprimi", self.tree_collapse_sources),
            ("Seleziona visibili", lambda: self._set_visible_checked(True)),
            ("Deseleziona", lambda: self._set_all_checked(False)),
        ):
            b = QPushButton(text)
            b.setObjectName("SecondaryBtn")
            b.clicked.connect(handler)
            chip_row.addWidget(b)

        fc_layout.addLayout(chip_row)
        root_layout.addWidget(filter_card)

        # 3. Categorized Tree Widget
        self.tree = QTreeWidget()
        self.tree.setObjectName("CatalogTree")
        self.tree.setColumnCount(2)
        self.tree.setHeaderLabels(["Fonte  ›  Categoria  ›  Servizio", "Protocollo"])
        self.tree.setAlternatingRowColors(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setIndentation(20)

        hdr = self.tree.header()
        stretch_mode = QHeaderView.ResizeMode.Stretch if hasattr(QHeaderView, "ResizeMode") else QHeaderView.Stretch
        fixed_mode = QHeaderView.ResizeMode.Fixed if hasattr(QHeaderView, "ResizeMode") else QHeaderView.Fixed
        hdr.setSectionResizeMode(0, stretch_mode)
        hdr.setSectionResizeMode(1, fixed_mode)
        hdr.resizeSection(1, 110)

        self.tree.itemChanged.connect(self._on_item_changed)
        self.tree.currentItemChanged.connect(self._on_current_item_changed)
        root_layout.addWidget(self.tree, stretch=1)

        # 4. Selected item URL preview strip
        self.lbl_preview = QLabel("Seleziona un servizio nell'elenco per vedere il suo endpoint.")
        self.lbl_preview.setObjectName("UrlPreview")
        self.lbl_preview.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            if hasattr(Qt, "TextInteractionFlag")
            else Qt.TextSelectableByMouse
        )
        root_layout.addWidget(self.lbl_preview)

        # 4b. ISTAT Administrative Boundaries Downloader Card
        istat_card = QFrame()
        istat_card.setObjectName("IstatCard")
        istat_layout = QVBoxLayout(istat_card)
        istat_layout.setContentsMargins(10, 8, 10, 8)
        istat_layout.setSpacing(7)

        # Row 1: Title + Year dropdown + Download / Cancel button
        istat_top = QHBoxLayout()
        istat_top.setSpacing(8)

        istat_lbl = QLabel(
            "<span style='color:#0F172A; font-weight:700; font-size:12px;'>"
            "📊 Dati ISTAT — Confini Amministrativi:</span>"
        )
        istat_top.addWidget(istat_lbl)

        self.cmb_istat = QComboBox()
        self.cmb_istat.setObjectName("IstatCombo")
        self.cmb_istat.setToolTip(
            "Seleziona l'anno dell'archivio ufficiale ISTAT non generalizzato"
        )
        for ds in ISTAT_DATASETS:
            self.cmb_istat.addItem(ds.label, ds)
        self.cmb_istat.currentIndexChanged.connect(lambda _idx: self._update_istat_cache_btn())
        istat_top.addWidget(self.cmb_istat, stretch=1)

        self.btn_istat_download = QPushButton("⬇ Scarica e importa in QGIS")
        self.btn_istat_download.setObjectName("IstatBtn")
        self.btn_istat_download.setToolTip(
            "Scarica il pacchetto ISTAT nella cache di QGIS (se non già presente) e importa i confini filtrati nel progetto"
        )
        self.btn_istat_download.clicked.connect(self._on_istat_download)
        istat_top.addWidget(self.btn_istat_download)

        self.btn_istat_cancel = QPushButton("Annulla")
        self.btn_istat_cancel.setObjectName("DangerBtn")
        self.btn_istat_cancel.setVisible(False)
        self.btn_istat_cancel.clicked.connect(self._on_istat_cancel)
        istat_top.addWidget(self.btn_istat_cancel)

        istat_layout.addLayout(istat_top)

        # Row 2: Cascading Region / Province / Comune dropdowns
        istat_geo = QHBoxLayout()
        istat_geo.setSpacing(8)

        lbl_reg = QLabel("<span style='color:#475569; font-size:11px; font-weight:600;'>Regione:</span>")
        istat_geo.addWidget(lbl_reg)
        self.cmb_istat_reg = QComboBox()
        self.cmb_istat_reg.setObjectName("IstatCombo")
        self.cmb_istat_reg.currentIndexChanged.connect(self._on_istat_region_changed)
        istat_geo.addWidget(self.cmb_istat_reg, stretch=1)

        lbl_prov = QLabel("<span style='color:#475569; font-size:11px; font-weight:600;'>Provincia:</span>")
        istat_geo.addWidget(lbl_prov)
        self.cmb_istat_prov = QComboBox()
        self.cmb_istat_prov.setObjectName("IstatCombo")
        self.cmb_istat_prov.currentIndexChanged.connect(self._on_istat_province_changed)
        istat_geo.addWidget(self.cmb_istat_prov, stretch=1)

        lbl_com = QLabel("<span style='color:#475569; font-size:11px; font-weight:600;'>Comune:</span>")
        istat_geo.addWidget(lbl_com)
        self.cmb_istat_com = QComboBox()
        self.cmb_istat_com.setObjectName("IstatCombo")
        istat_geo.addWidget(self.cmb_istat_com, stretch=1)

        istat_layout.addLayout(istat_geo)

        # Row 3: Layer-level checkboxes + Cache button + Progress bar
        istat_bottom = QHBoxLayout()
        istat_bottom.setSpacing(10)

        self.chk_istat_load = QCheckBox("Importa livelli:")
        self.chk_istat_load.setChecked(True)
        self.chk_istat_load.toggled.connect(self._on_istat_load_toggled)
        istat_bottom.addWidget(self.chk_istat_load)

        self.chk_istat_reg = QCheckBox("Regioni")
        self.chk_istat_reg.setChecked(True)
        istat_bottom.addWidget(self.chk_istat_reg)

        self.chk_istat_prov = QCheckBox("Province / CM")
        self.chk_istat_prov.setChecked(True)
        istat_bottom.addWidget(self.chk_istat_prov)

        self.chk_istat_com = QCheckBox("Comuni")
        self.chk_istat_com.setChecked(True)
        istat_bottom.addWidget(self.chk_istat_com)

        istat_bottom.addStretch()

        self.btn_istat_clear_cache = QPushButton("Svuota cache")
        self.btn_istat_clear_cache.setObjectName("SecondaryBtn")
        self.btn_istat_clear_cache.setToolTip(
            "Elimina gli archivi ISTAT salvati nella cache del profilo QGIS"
        )
        self.btn_istat_clear_cache.clicked.connect(self._on_istat_clear_cache)
        istat_bottom.addWidget(self.btn_istat_clear_cache)

        self.prg_istat = QProgressBar()
        self.prg_istat.setObjectName("IstatProgress")
        self.prg_istat.setRange(0, 100)
        self.prg_istat.setValue(0)
        self.prg_istat.setVisible(False)
        self.prg_istat.setFixedWidth(160)
        istat_bottom.addWidget(self.prg_istat)

        self.lbl_istat_status = QLabel("")
        self.lbl_istat_status.setStyleSheet("color: #475569; font-size: 11px;")
        self.lbl_istat_status.setVisible(False)
        istat_bottom.addWidget(self.lbl_istat_status)

        istat_layout.addLayout(istat_bottom)
        root_layout.addWidget(istat_card)

        # 5. Bottom Action Footer Card
        footer_card = QFrame()
        footer_card.setObjectName("FooterCard")
        footer_layout = QHBoxLayout(footer_card)
        footer_layout.setContentsMargins(12, 8, 12, 8)
        footer_layout.setSpacing(10)

        self.chk_overwrite = QCheckBox("Sovrascrivi connessioni esistenti")
        self.chk_overwrite.setChecked(True)
        footer_layout.addWidget(self.chk_overwrite)

        footer_layout.addStretch()

        self.lbl_count = QLabel("")
        self.lbl_count.setStyleSheet("color: #475569; font-weight: 600; font-size: 12px;")
        footer_layout.addWidget(self.lbl_count)

        self.btn_remove = QPushButton("Rimuovi selezionati")
        self.btn_remove.setObjectName("DangerBtn")
        self.btn_remove.setToolTip("Rimuove da QGIS le connessioni spuntate")
        self.btn_remove.clicked.connect(self._on_remove)
        footer_layout.addWidget(self.btn_remove)

        self.btn_import = QPushButton("Importa in QGIS")
        self.btn_import.setObjectName("PrimaryBtn")
        self.btn_import.setDefault(True)
        self.btn_import.clicked.connect(self._on_import)
        footer_layout.addWidget(self.btn_import)

        root_layout.addWidget(footer_card)

    def tree_expand_all(self) -> None:
        self.tree.expandAll()

    def tree_collapse_sources(self) -> None:
        for i in range(self.tree.topLevelItemCount()):
            src_node = self.tree.topLevelItem(i)
            for j in range(src_node.childCount()):
                src_node.child(j).setExpanded(False)
            src_node.setExpanded(True)

    def _set_protocol_filter(self, proto: str) -> None:
        self._selected_protocol = proto
        self._apply_filters()

    def _populate_tree(self) -> None:
        self.tree.blockSignals(True)
        self.tree.clear()
        self._leaf_items.clear()

        bold_font = QFont()
        bold_font.setBold(True)
        cat_font = QFont()
        cat_font.setBold(True)

        grouped: Dict[str, Dict[str, List[Tuple[str, str, Dict[str, str]]]]] = defaultdict(
            lambda: defaultdict(list)
        )
        for src in CATALOG_SOURCES:
            xml_path = resolve_xml_path(src.filename, plugin_dir=self.plugin_dir)
            if not os.path.isfile(xml_path):
                continue
            try:
                entries = parse_connections(xml_path, src.protocol)
            except Exception:
                continue
            for entry in entries:
                cat = categorize_connection(src.key, entry["name"])
                grouped[src.source_label][cat].append((src.protocol, src.protocol_label, entry))

        for source_label in sorted(grouped.keys(), key=str.casefold):
            cats = grouped[source_label]
            total_in_source = sum(len(v) for v in cats.values())
            icon_txt = _SOURCE_ICONS.get(source_label, "•")
            src_node = QTreeWidgetItem(self.tree, [f"{icon_txt}  {source_label}  ({total_in_source})", ""])
            src_node.setFont(0, bold_font)
            src_node.setForeground(0, QColor("#0F172A"))
            src_node.setFlags(src_node.flags() | _ITEM_CHECKABLE | _ITEM_TRISTATE)
            src_node.setCheckState(0, _UNCHECKED)
            src_node.setData(0, _USER_ROLE, {"kind": "source", "source_label": source_label})

            for cat_name in sorted(cats.keys(), key=str.casefold):
                items = cats[cat_name]
                items.sort(key=lambda x: (x[2]["name"].casefold(), x[0]))
                cat_node = QTreeWidgetItem(src_node, [f"📁  {cat_name}  ({len(items)})", ""])
                cat_node.setFont(0, cat_font)
                cat_node.setForeground(0, QColor("#334155"))
                cat_node.setFlags(cat_node.flags() | _ITEM_CHECKABLE | _ITEM_TRISTATE)
                cat_node.setCheckState(0, _UNCHECKED)
                cat_node.setData(0, _USER_ROLE, {"kind": "category", "source_label": source_label})

                for proto, proto_label, entry in items:
                    leaf = QTreeWidgetItem(cat_node, [entry["name"], proto_label])
                    leaf.setFlags(leaf.flags() | _ITEM_CHECKABLE)
                    leaf.setCheckState(0, _UNCHECKED)
                    leaf.setToolTip(0, entry.get("url", ""))
                    leaf.setTextAlignment(1, _ALIGN_CENTER)
                    leaf.setForeground(1, QColor(_PROTOCOL_COLORS.get(proto, "#475569")))
                    leaf.setFont(1, bold_font)
                    leaf.setData(
                        0,
                        _USER_ROLE,
                        {
                            "kind": "leaf",
                            "source_label": source_label,
                            "category": cat_name,
                            "protocol": proto,
                            "entry": entry,
                        },
                    )
                    self._leaf_items.append(leaf)

                cat_node.setExpanded(False)

            # Expand top-level sources by default so categories are immediately visible
            src_node.setExpanded(True)

        self.tree.blockSignals(False)
        self.lbl_badge_total.setText(f"{len(self._leaf_items)} servizi • {len(grouped)} fonti")

    def _apply_filters(self) -> None:
        query = self.txt_search.text().strip().lower()
        selected_source = self.cmb_source.currentData() or ""
        selected_proto = self._selected_protocol
        has_filter = bool(query or selected_source or selected_proto)

        for i in range(self.tree.topLevelItemCount()):
            src_node = self.tree.topLevelItem(i)
            src_visible = False
            for j in range(src_node.childCount()):
                cat_node = src_node.child(j)
                cat_visible = False
                for k in range(cat_node.childCount()):
                    leaf = cat_node.child(k)
                    meta = leaf.data(0, _USER_ROLE)
                    match_source = not selected_source or meta["source_label"] == selected_source
                    match_proto = not selected_proto or meta["protocol"] == selected_proto
                    haystack = f"{meta['entry']['name']} {meta['category']} {meta['source_label']}".lower()
                    match_query = not query or all(tok in haystack for tok in query.split())
                    visible = match_source and match_proto and match_query
                    leaf.setHidden(not visible)
                    if visible:
                        cat_visible = True
                cat_node.setHidden(not cat_visible)
                if cat_visible:
                    src_visible = True
                    cat_node.setExpanded(has_filter)
            src_node.setHidden(not src_visible)
            if src_visible:
                src_node.setExpanded(True)

    def _on_current_item_changed(self, current: QTreeWidgetItem | None, _prev) -> None:
        if current is None:
            return
        meta = current.data(0, _USER_ROLE)
        if isinstance(meta, dict) and meta.get("kind") == "leaf":
            url = meta["entry"].get("url", "")
            self.lbl_preview.setText(f"🔗  {url}")
        elif isinstance(meta, dict) and meta.get("kind") == "category":
            self.lbl_preview.setText(
                f"Categoria: {meta.get('source_label', '')} — espandi o spunta per selezionare tutti i servizi del gruppo."
            )
        else:
            self.lbl_preview.setText("Seleziona un servizio nell'elenco per vedere il suo endpoint.")

    def _on_item_changed(self, _item: QTreeWidgetItem, _col: int) -> None:
        self._update_selected_count()

    def _set_visible_checked(self, checked: bool) -> None:
        state = _CHECKED if checked else _UNCHECKED
        self.tree.blockSignals(True)
        for leaf in self._leaf_items:
            if not leaf.isHidden():
                parent_cat = leaf.parent()
                parent_src = parent_cat.parent() if parent_cat else None
                if (parent_cat and parent_cat.isHidden()) or (parent_src and parent_src.isHidden()):
                    continue
                leaf.setCheckState(0, state)
        self._sync_parent_states()
        self.tree.blockSignals(False)
        self._update_selected_count()

    def _set_all_checked(self, checked: bool) -> None:
        state = _CHECKED if checked else _UNCHECKED
        self.tree.blockSignals(True)
        for i in range(self.tree.topLevelItemCount()):
            self.tree.topLevelItem(i).setCheckState(0, state)
        self.tree.blockSignals(False)
        self._update_selected_count()

    def _sync_parent_states(self) -> None:
        for i in range(self.tree.topLevelItemCount()):
            src_node = self.tree.topLevelItem(i)
            src_checked = 0
            src_total = 0
            for j in range(src_node.childCount()):
                cat_node = src_node.child(j)
                cat_checked = 0
                cat_total = cat_node.childCount()
                for k in range(cat_total):
                    if cat_node.child(k).checkState(0) == _CHECKED:
                        cat_checked += 1
                if cat_checked == 0:
                    cat_node.setCheckState(0, _UNCHECKED)
                elif cat_checked == cat_total:
                    cat_node.setCheckState(0, _CHECKED)
                else:
                    cat_node.setCheckState(0, _PARTIAL)
                src_checked += cat_checked
                src_total += cat_total
            if src_checked == 0:
                src_node.setCheckState(0, _UNCHECKED)
            elif src_checked == src_total:
                src_node.setCheckState(0, _CHECKED)
            else:
                src_node.setCheckState(0, _PARTIAL)

    def _selected_by_protocol(self) -> Dict[str, List[Dict[str, str]]]:
        by_proto: Dict[str, List[Dict[str, str]]] = defaultdict(list)
        for leaf in self._leaf_items:
            if leaf.checkState(0) == _CHECKED:
                meta = leaf.data(0, _USER_ROLE)
                by_proto[meta["protocol"]].append(meta["entry"])
        return by_proto

    def _update_selected_count(self) -> None:
        total = len(self._leaf_items)
        selected = sum(1 for leaf in self._leaf_items if leaf.checkState(0) == _CHECKED)
        self.lbl_count.setText(f"Selezionati: {selected} / {total}")
        self.btn_import.setText(
            f"Importa {selected} in QGIS" if selected else "Importa in QGIS"
        )
        self.btn_import.setEnabled(selected > 0)
        self.btn_remove.setEnabled(selected > 0)

    def _reload_browser(self) -> None:
        browser_model = self.iface.browserModel()
        if browser_model is not None:
            for item in browser_model.rootItems():
                if hasattr(item, "refreshConnections"):
                    try:
                        item.refreshConnections()
                    except Exception:
                        pass
                if hasattr(item, "refresh"):
                    try:
                        item.refresh()
                    except Exception:
                        pass
            browser_model.reload()

    def _on_import(self) -> None:
        by_proto = self._selected_by_protocol()
        if not by_proto:
            return

        settings = QgsSettings()
        cleanup_legacy_truncated_keys(settings, Qgis.QGIS_VERSION_INT)
        overwrite = self.chk_overwrite.isChecked()
        total_imported = 0
        total_skipped = 0

        for proto, entries in by_proto.items():
            imp, skp = import_entries(
                proto, entries, settings, Qgis.QGIS_VERSION_INT, overwrite=overwrite
            )
            total_imported += imp
            total_skipped += skp

        settings.sync()
        self._reload_browser()

        msg = f"Importate {total_imported} connessioni nel pannello Browser di QGIS."
        if total_skipped:
            msg += f" ({total_skipped} già esistenti saltate)."
        success_lvl = Qgis.MessageLevel.Success if hasattr(Qgis, "MessageLevel") else Qgis.Success
        self.iface.messageBar().pushMessage(
            "TheGeo Basemaps", msg, level=success_lvl, duration=6
        )
        QMessageBox.information(self, "Importazione completata", msg)

    def _on_remove(self) -> None:
        by_proto = self._selected_by_protocol()
        if not by_proto:
            return

        count_sel = sum(len(v) for v in by_proto.values())
        reply = QMessageBox.question(
            self,
            "Conferma rimozione",
            f"Vuoi rimuovere da QGIS le {count_sel} connessioni selezionate?",
        )
        yes_btn = QMessageBox.Yes if hasattr(QMessageBox, "Yes") else QMessageBox.StandardButton.Yes
        if reply != yes_btn:
            return

        settings = QgsSettings()
        cleanup_legacy_truncated_keys(settings, Qgis.QGIS_VERSION_INT)
        total_removed = 0
        for proto, entries in by_proto.items():
            total_removed += remove_entries(proto, entries, settings, Qgis.QGIS_VERSION_INT)

        settings.sync()
        self._reload_browser()

        msg = f"Rimosse {total_removed} connessioni dal pannello Browser di QGIS."
        info_lvl = Qgis.MessageLevel.Info if hasattr(Qgis, "MessageLevel") else Qgis.Info
        self.iface.messageBar().pushMessage(
            "TheGeo Basemaps", msg, level=info_lvl, duration=5
        )
        QMessageBox.information(self, "Rimozione completata", msg)

    # ------------------------------------------------------------------
    # ISTAT Administrative Boundaries Downloader & Cascading Filter
    # ------------------------------------------------------------------

    def _populate_istat_regions(self) -> None:
        self.cmb_istat_reg.blockSignals(True)
        self.cmb_istat_reg.clear()
        self.cmb_istat_reg.addItem("Tutte le regioni", None)
        for cod_reg, name in self._istat_index.get("r", []):
            self.cmb_istat_reg.addItem(name, (cod_reg, name))
        self.cmb_istat_reg.blockSignals(False)
        self._populate_istat_provinces(None)

    def _populate_istat_provinces(self, cod_reg: int | None) -> None:
        self.cmb_istat_prov.blockSignals(True)
        self.cmb_istat_prov.clear()
        if cod_reg is None:
            self.cmb_istat_prov.addItem("Tutte le province", None)
        else:
            reg_data = self.cmb_istat_reg.currentData()
            reg_lbl = reg_data[1] if reg_data else ""
            self.cmb_istat_prov.addItem(f"Tutte le province ({reg_lbl})", None)

        for cod_uts, p_reg, name, sigla in self._istat_index.get("p", []):
            if cod_reg is None or p_reg == cod_reg:
                label = f"{name} ({sigla})" if sigla else name
                self.cmb_istat_prov.addItem(label, (cod_uts, p_reg, name))
        self.cmb_istat_prov.blockSignals(False)
        self._populate_istat_comuni(cod_reg, None)

    def _populate_istat_comuni(self, cod_reg: int | None, cod_uts: int | None) -> None:
        self.cmb_istat_com.blockSignals(True)
        self.cmb_istat_com.clear()
        if cod_uts is not None:
            prov_data = self.cmb_istat_prov.currentData()
            prov_lbl = prov_data[2] if prov_data else ""
            self.cmb_istat_com.addItem(f"Tutti i comuni ({prov_lbl})", None)
        elif cod_reg is not None:
            reg_data = self.cmb_istat_reg.currentData()
            reg_lbl = reg_data[1] if reg_data else ""
            self.cmb_istat_com.addItem(f"Tutti i comuni ({reg_lbl})", None)
        else:
            self.cmb_istat_com.addItem("Tutti i comuni", None)

        for pro_com, c_uts, c_reg, name in self._istat_index.get("c", []):
            if cod_uts is not None:
                if c_uts != cod_uts:
                    continue
            elif cod_reg is not None:
                if c_reg != cod_reg:
                    continue
            self.cmb_istat_com.addItem(name, (pro_com, c_uts, c_reg, name))
        self.cmb_istat_com.blockSignals(False)

    def _on_istat_region_changed(self) -> None:
        reg_data = self.cmb_istat_reg.currentData()
        cod_reg = reg_data[0] if reg_data else None
        self._populate_istat_provinces(cod_reg)

    def _on_istat_province_changed(self) -> None:
        prov_data = self.cmb_istat_prov.currentData()
        if prov_data is not None:
            cod_uts, p_reg, _ = prov_data
            # Sync region combo if user picked a province while region was "Tutte le regioni"
            reg_data = self.cmb_istat_reg.currentData()
            if reg_data is None or reg_data[0] != p_reg:
                self.cmb_istat_reg.blockSignals(True)
                for idx in range(1, self.cmb_istat_reg.count()):
                    d = self.cmb_istat_reg.itemData(idx)
                    if d and d[0] == p_reg:
                        self.cmb_istat_reg.setCurrentIndex(idx)
                        break
                self.cmb_istat_reg.blockSignals(False)
            self._populate_istat_comuni(p_reg, cod_uts)
        else:
            reg_data = self.cmb_istat_reg.currentData()
            cod_reg = reg_data[0] if reg_data else None
            self._populate_istat_comuni(cod_reg, None)

    def _on_istat_load_toggled(self, checked: bool) -> None:
        self.chk_istat_reg.setEnabled(checked)
        self.chk_istat_prov.setEnabled(checked)
        self.chk_istat_com.setEnabled(checked)

    def _current_istat_filter(self) -> IstatFilter:
        reg_data = self.cmb_istat_reg.currentData()
        prov_data = self.cmb_istat_prov.currentData()
        com_data = self.cmb_istat_com.currentData()

        cod_reg = reg_data[0] if reg_data else None
        reg_name = reg_data[1] if reg_data else ""
        cod_uts = prov_data[0] if prov_data else None
        prov_name = prov_data[2] if prov_data else ""
        pro_com = com_data[0] if com_data else None
        com_name = com_data[3] if com_data else ""

        # If a specific Comune was selected while Province/Region were unfiltered,
        # resolve its parent cod_uts / cod_reg so all checked layers match consistently.
        if com_data is not None:
            if cod_uts is None:
                cod_uts = com_data[1]
                for p_uts, _p_reg, p_name, _sigla in self._istat_index.get("p", []):
                    if p_uts == cod_uts:
                        prov_name = p_name
                        break
            if cod_reg is None:
                cod_reg = com_data[2]
                for r_cod, r_name in self._istat_index.get("r", []):
                    if r_cod == cod_reg:
                        reg_name = r_name
                        break

        return IstatFilter(
            cod_reg=cod_reg,
            reg_name=reg_name,
            cod_uts=cod_uts,
            prov_name=prov_name,
            pro_com=pro_com,
            com_name=com_name,
            include_reg=self.chk_istat_reg.isChecked(),
            include_prov=self.chk_istat_prov.isChecked(),
            include_com=self.chk_istat_com.isChecked(),
        )

    def _update_istat_cache_btn(self) -> None:
        size_bytes = get_cache_size_bytes()
        if size_bytes > 0:
            mb = size_bytes / (1024 * 1024)
            self.btn_istat_clear_cache.setText(f"Svuota cache ({mb:.0f} MB)")
            self.btn_istat_clear_cache.setEnabled(True)
        else:
            self.btn_istat_clear_cache.setText("Svuota cache")
            self.btn_istat_clear_cache.setEnabled(False)

        ds = self.cmb_istat.currentData()
        if ds is not None and is_dataset_cached(ds):
            self.btn_istat_download.setText("Importa in QGIS (da cache)")
        else:
            self.btn_istat_download.setText("⬇ Scarica e importa in QGIS")

    def _on_istat_clear_cache(self) -> None:
        if self._istat_worker is not None and self._istat_worker.isRunning():
            return
        cache_dir = get_istat_cache_dir()
        size_mb = get_cache_size_bytes(cache_dir) / (1024 * 1024)
        reply = QMessageBox.question(
            self,
            "Svuota cache ISTAT",
            f"Vuoi eliminare gli archivi ISTAT salvati nella cache di QGIS ({size_mb:.1f} MB)?\n"
            f"Cartella cache: {cache_dir}",
        )
        yes_btn = QMessageBox.Yes if hasattr(QMessageBox, "Yes") else QMessageBox.StandardButton.Yes
        if reply != yes_btn:
            return
        freed = clear_istat_cache(cache_dir)
        self._update_istat_cache_btn()
        info_lvl = Qgis.MessageLevel.Info if hasattr(Qgis, "MessageLevel") else Qgis.Info
        self.iface.messageBar().pushMessage(
            "TheGeo Basemaps — ISTAT",
            f"Cache ISTAT svuotata ({freed / (1024 * 1024):.1f} MB liberati).",
            level=info_lvl,
            duration=5,
        )

    def _set_istat_busy(self, busy: bool) -> None:
        self.cmb_istat.setEnabled(not busy)
        self.cmb_istat_reg.setEnabled(not busy)
        self.cmb_istat_prov.setEnabled(not busy)
        self.cmb_istat_com.setEnabled(not busy)
        self.chk_istat_load.setEnabled(not busy)
        load_on = (not busy) and self.chk_istat_load.isChecked()
        self.chk_istat_reg.setEnabled(load_on)
        self.chk_istat_prov.setEnabled(load_on)
        self.chk_istat_com.setEnabled(load_on)
        self.btn_istat_download.setVisible(not busy)
        self.btn_istat_cancel.setVisible(busy)
        self.btn_istat_clear_cache.setVisible(not busy)
        self.prg_istat.setVisible(busy)
        self.lbl_istat_status.setVisible(busy)

    def _on_istat_download(self) -> None:
        if self._istat_worker is not None and self._istat_worker.isRunning():
            return
        if IstatDownloadWorker is None:
            QMessageBox.warning(
                self,
                "Download non disponibile",
                "Impossibile avviare il thread di download in questo ambiente Qt.",
            )
            return

        dataset: IstatDataset = self.cmb_istat.currentData()
        if dataset is None:
            return

        extract = self.chk_istat_load.isChecked()
        flt = self._current_istat_filter()
        if extract and not (flt.include_reg or flt.include_prov or flt.include_com):
            QMessageBox.warning(
                self,
                "Nessun livello selezionato",
                "Seleziona almeno un livello da caricare (Regioni, Province / CM o Comuni).",
            )
            return

        cache_root = get_istat_cache_dir()

        self._set_istat_busy(True)
        self.prg_istat.setRange(0, 100)
        self.prg_istat.setValue(0)
        self.lbl_istat_status.setText(f"Preparazione {dataset.filename} in cache...")

        worker = IstatDownloadWorker(dataset, cache_root=cache_root, extract=extract, parent=self)
        worker.progress.connect(self._on_istat_progress)
        worker.status.connect(self._on_istat_status)
        worker.finished_ok.connect(
            lambda zip_path, shps, ds=dataset, load=extract, f=flt: self._on_istat_finished(
                ds, zip_path, shps, load, f
            )
        )
        worker.failed.connect(self._on_istat_failed)
        worker.cancelled.connect(self._on_istat_cancelled)
        self._istat_worker = worker
        worker.start()

    def _on_istat_cancel(self) -> None:
        if self._istat_worker is not None and self._istat_worker.isRunning():
            self._istat_worker.request_cancel()
            self.lbl_istat_status.setText("Annullamento in corso...")
            self.btn_istat_cancel.setEnabled(False)

    def _on_istat_progress(self, downloaded: int, total: int) -> None:
        dl_mb = downloaded / (1024 * 1024)
        if total > 0:
            tot_mb = total / (1024 * 1024)
            pct = min(100, int((downloaded * 100) / total))
            self.prg_istat.setRange(0, 100)
            self.prg_istat.setValue(pct)
            self.lbl_istat_status.setText(f"Scaricati {dl_mb:.1f} / {tot_mb:.1f} MB ({pct}%)")
        else:
            self.prg_istat.setRange(0, 0)
            self.lbl_istat_status.setText(f"Scaricati {dl_mb:.1f} MB...")

    def _on_istat_status(self, message: str) -> None:
        self.lbl_istat_status.setText(message)

    def _zoom_to_layer(self, vlayer: QgsVectorLayer) -> None:
        try:
            canvas = self.iface.mapCanvas()
            if canvas is None:
                return
            vlayer.updateExtents()
            ext = vlayer.extent()
            if ext.isEmpty():
                return
            canvas_crs = canvas.mapSettings().destinationCrs()
            if canvas_crs.isValid() and vlayer.crs().isValid() and canvas_crs != vlayer.crs():
                xform = QgsCoordinateTransform(vlayer.crs(), canvas_crs, QgsProject.instance())
                ext = xform.transformBoundingBox(ext)
            ext.scale(1.1)
            canvas.setExtent(ext)
            canvas.refresh()
        except Exception:
            pass

    def _on_istat_finished(
        self,
        dataset: IstatDataset,
        zip_path: str,
        shp_paths: List[str],
        load_layers: bool,
        flt: IstatFilter,
    ) -> None:
        self._set_istat_busy(False)
        self.btn_istat_cancel.setEnabled(True)
        self._istat_worker = None
        self._update_istat_cache_btn()

        loaded_layers: List[QgsVectorLayer] = []
        if load_layers and shp_paths:
            project = QgsProject.instance()
            root = project.layerTreeRoot()
            group_name = f"ISTAT Confini {dataset.year}{flt.group_suffix()}"
            group = root.findGroup(group_name)
            if group is None:
                group = root.insertGroup(0, group_name)

            for shp_path in shp_paths:
                kind = classify_istat_shapefile(shp_path)
                if not should_load_layer(kind, flt):
                    continue
                layer_name = friendly_istat_layer_name(
                    shp_path, dataset.year, generalized=dataset.generalized, flt=flt
                )
                vlayer = QgsVectorLayer(shp_path, layer_name, "ogr")
                if not vlayer.isValid():
                    continue
                subset = build_subset_expression(kind, flt)
                if subset:
                    vlayer.setSubsetString(subset)
                style_path = resolve_istat_style_path(kind, self.plugin_dir)
                if style_path:
                    vlayer.loadNamedStyle(style_path)
                    vlayer.triggerRepaint()
                project.addMapLayer(vlayer, False)
                group.addLayer(vlayer)
                loaded_layers.append(vlayer)

            if loaded_layers and flt.is_filtered:
                self._zoom_to_layer(loaded_layers[0])

        if loaded_layers:
            msg = (
                f"Caricati {len(loaded_layers)} layer ISTAT ({dataset.year}{flt.group_suffix()}) "
                f"dalla cache di QGIS."
            )
        else:
            msg = f"Archivio ISTAT salvato nella cache di QGIS:\n{zip_path}"

        success_lvl = Qgis.MessageLevel.Success if hasattr(Qgis, "MessageLevel") else Qgis.Success
        self.iface.messageBar().pushMessage(
            "TheGeo Basemaps — ISTAT",
            msg.replace("\n", " "),
            level=success_lvl,
            duration=7,
        )
        QMessageBox.information(self, "ISTAT completato", msg)

    def _on_istat_failed(self, error_message: str) -> None:
        self._set_istat_busy(False)
        self.btn_istat_cancel.setEnabled(True)
        self._istat_worker = None
        self._update_istat_cache_btn()
        warn_lvl = Qgis.MessageLevel.Warning if hasattr(Qgis, "MessageLevel") else Qgis.Warning
        self.iface.messageBar().pushMessage(
            "TheGeo Basemaps — ISTAT", error_message, level=warn_lvl, duration=8
        )
        QMessageBox.warning(self, "Errore download ISTAT", error_message)

    def _on_istat_cancelled(self) -> None:
        self._set_istat_busy(False)
        self.btn_istat_cancel.setEnabled(True)
        self._istat_worker = None
        self._update_istat_cache_btn()
        info_lvl = Qgis.MessageLevel.Info if hasattr(Qgis, "MessageLevel") else Qgis.Info
        self.iface.messageBar().pushMessage(
            "TheGeo Basemaps — ISTAT", "Download ISTAT annullato.", level=info_lvl, duration=4
        )

    def closeEvent(self, event) -> None:
        if self._istat_worker is not None and self._istat_worker.isRunning():
            self._istat_worker.request_cancel()
            self._istat_worker.wait(3000)
        super().closeEvent(event)


