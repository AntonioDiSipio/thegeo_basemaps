"""Custom Identify Map Tool and HTML Info Card DockWidget for WMS, WFS, and ArcGIS REST layers."""

from __future__ import annotations

import html
import re
from typing import Dict, List, Optional, Tuple

# Human-readable Italian field labels covering AdE Catasto, AUBAC, MASE (PAI, PGRA, Natura 2000,
# EUAP, Corine, Carta Geologica, IFFI, ISTAT), and Regione Abruzzo schemas.
FIELD_LABELS: Dict[str, str] = {
    # PAI / PSDA / AUBAC / MASE
    "autorita": "Autorità di Bacino",
    "adb": "Autorità di Bacino",
    "cod_adb": "Codice Autorità di Bacino",
    "bacino": "Bacino idrografico",
    "piano": "Piano di riferimento",
    "legenda": "Descrizione",
    "pericolosita": "Pericolosità",
    "tipo_pericolosita": "Tipo pericolosità",
    "pericol": "Pericolosità",
    "tr": "Tempo di ritorno",
    "delibera": "Delibera",
    "data_aggiornamento": "Data aggiornamento",
    "classe": "Classe",
    "codice": "Codice",
    "rischio": "Rischio",
    "livello": "Livello",
    "scenario": "Scenario",
    "probabilita": "Probabilità",
    "tipologia": "Tipologia",
    "tipo": "Tipo",
    "decreto": "Decreto",
    "bur": "BUR",
    "link_bur": "Link BUR",
    "link_decreto": "Link Decreto",
    "note": "Note",
    "norma": "Norma / Riferimento",
    # PGRA 2021 (MASE WFS / WMS)
    "rbdname": "Distretto Idrografico",
    "uomcode": "Unità di Gestione (UoM)",
    "apsfrcode": "Codice APSFR",
    "category": "Categoria",
    "eu_cd_hp": "Codice Pericolosità UE",
    "it_cd_rk": "Codice Rischio IT",
    "riskclass": "Classe di Rischio",
    "rcdescript": "Descrizione Rischio",
    "source": "Origine alluvione",
    "character": "Caratteristica",
    "mechanism": "Meccanismo",
    "frequency": "Frequenza / Scenario",
    "detmetod": "Metodo determinazione",
    "beginlife": "Data pubblicazione",
    # Agenzia delle Entrate — Catasto INSPIRE (WFS / WMS)
    "inspireid_localid": "ID Catastale INSPIRE",
    "nationalcadastralreference": "Riferimento Catastale",
    "nationalcadastralzoningreference": "Riferimento Foglio Catastale",
    "label": "Foglio / Particella",
    "administrativeunit": "Codice Comune (Belfiore)",
    "levelname": "Livello Catastale",
    "originalmapscaledenominator": "Scala originale (1:N)",
    "beginlifespanversion": "Inizio validità",
    "endlifespanversion": "Fine validità",
    "foglio": "Foglio",
    "particella": "Particella",
    "sezione": "Sezione",
    "allegato": "Allegato",
    # Rete Natura 2000 & EUAP (MASE)
    "site_code": "Codice Sito Natura 2000",
    "tipo_sito": "Tipo Sito",
    "denominazi": "Denominazione",
    "denominazione": "Denominazione",
    "reg_biog": "Regione Biogeografica",
    "aggiorn": "Ultimo aggiornamento",
    "hectares": "Superficie (ha)",
    "area_ha": "Superficie (ha)",
    "sic_zsc": "SIC / ZSC",
    "zps": "ZPS",
    "codice_are": "Codice Area Protetta",
    "nome_gazze": "Nome ufficiale (EUAP)",
    "ente_gesto": "Ente gestore",
    "provvedime": "Provvedimento istitutivo",
    "naz_reg": "Rilievo",
    # Corine Land Cover (MASE)
    "clc12_3l_2": "Codice Corine Land Cover",
    "liv_1": "Uso del suolo (Liv. 1)",
    "liv_2": "Uso del suolo (Liv. 2)",
    "liv_3": "Uso del suolo (Liv. 3)",
    "area_mq": "Superficie",
    "perimeterm": "Perimetro",
    # Carta Geologica (MASE)
    "formazione": "Formazione geologica",
    "formation_": "Formazione (sigla)",
    "lithounit": "Unità litologica",
    "etainf": "Età inferiore",
    "etasup": "Età superiore",
    "composizio": "Composizione",
    "tipo_mat": "Tipo materiale",
    "litho1": "Litologia principale",
    "litho2": "Litologia secondaria",
    "cod_lege": "Codice legenda",
    # Catalogo Frane IFFI (MASE)
    "idfrana": "ID Frana (IFFI)",
    "direzione": "Direzione",
    "latitudi": "Latitudine",
    "longitu": "Longitudine",
    # Unità Amministrative ISTAT (MASE)
    "comune": "Comune",
    "comune_a": "Comune (bilingue)",
    "provincia": "Provincia",
    "den_prov": "Provincia",
    "den_cm": "Città Metropolitana",
    "den_uts": "Provincia / Città Metr.",
    "regione": "Regione",
    "den_reg": "Regione",
    "sigla": "Sigla Provincia",
    "codice_istat": "Codice ISTAT",
    "pro_com": "Codice ISTAT Comune",
    "pro_com_t": "Codice ISTAT Comune",
    "nome": "Nome",
    "corso_acqua": "Corso d'acqua",
    # Geometria / Misure
    "area": "Superficie",
    "superficie": "Superficie",
    "shape_area": "Superficie (Shape)",
    "st_area": "Superficie",
    "shape_length": "Perimetro",
    "st_length": "Perimetro",
    "perimetro": "Perimetro",
    "perimeter": "Perimetro",
}

TECHNICAL_FIELDS = {
    "objectid",
    "objectid_1",
    "objectid_12",
    "fid",
    "gid",
    "id",
    "globalid",
    "shape",
    "geom",
    "geometry",
    "boundary",
    "wkb_geometry",
    "shape_area",
    "shape_length",
    "shape_leng",
    "st_area",
    "st_length",
    "rosso",
    "blu",
    "nero",
    "colore",
    "urn_litho",
    "nowprint",
    "inspireid_namespace",
    "levelname_locale",
    "namespace",
    "coord_orig",
    "coord_system_originale",
    "x_coord",
    "y_coord",
    "punti",
    "linee",
    "poligoni",
    "cod_rip",
    "cod_reg",
    "cod_prov",
    "cod_cm",
    "cod_uts",
    "cc_uts",
    "tipo_uts",
    "fuso",
    "superfic_1",
    "cod_regione",
    "cod_provincia",
    "cod_comune",
}

# Badge colors and fallback Italian descriptions for hazard, risk, and protected-area classes
_HAZARD_BADGES: List[Tuple[re.Pattern, str, str, str]] = [
    (re.compile(r"\b(P4|R4|molto\s+elevat[ao])\b", re.I), "#B71C1C", "#FFEBEE", "Molto elevata"),
    (re.compile(r"\b(P3|R3|HPH|elevat[ao]|alta\s+probabilit|high)\b", re.I), "#D84315", "#FBE9E7", "Elevata"),
    (re.compile(r"\b(P2|R2|MPH|medi[ao]|medium)\b", re.I), "#EF6C00", "#FFF3E0", "Media"),
    (re.compile(r"\b(P1|R1|LPH|moderat[ao]|bass[ao]|low)\b", re.I), "#1565C0", "#E3F2FD", "Moderata / Bassa"),
    (re.compile(r"\b(attenzione|fascia|rispetto)\b", re.I), "#6A1B9A", "#F3E5F5", "Fascia / Attenzione"),
    (re.compile(r"\b(SIC|ZSC|ZPS|natura\s*2000|parco|riserva)\b", re.I), "#2E7D32", "#E8F5E9", "Area Protetta"),
]

_MAPSERVER_KV_RE = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*=\s*(.+?)\s*$")
_HTML_ROW_RE = re.compile(
    r"<tr\b[^>]*>\s*<t[hd]\b[^>]*>(.*?)</t[hd]>\s*<td\b[^>]*>(.*?)</td>\s*</tr>",
    re.I | re.S,
)
_HTML_TAG_RE = re.compile(r"<[^>]+>")


def _is_empty(raw_value: object) -> bool:
    """Return True for None, Qt NULL QVariant, empty strings, or literal 'Null'/'None'."""
    if raw_value is None:
        return True
    is_null = getattr(raw_value, "isNull", None)
    if callable(is_null):
        try:
            if is_null():
                return True
        except Exception:
            pass
    text = str(raw_value).strip()
    if len(text) >= 2 and text[0] == "'" and text[-1] == "'":
        text = text[1:-1].strip()
    return not text or text.lower() in ("null", "none", "nan", "qpynullvariant")


def _clean_text(raw_value: object) -> str:
    text = str(raw_value).strip()
    if len(text) >= 2 and text[0] == "'" and text[-1] == "'":
        text = text[1:-1].strip()
    return text


_MAX_WMS_PAYLOAD = 200_000
_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def normalize_wms_attributes(raw_attrs: Dict[str, object]) -> Dict[str, object]:
    """Parse raw MapServer text/plain or AdE HTML GetFeatureInfo blobs into clean key-value dicts."""
    if not raw_attrs:
        return {}

    # Check if WMS returned a single raw text/plain or text/html payload
    if len(raw_attrs) == 1:
        sole_key, sole_val = next(iter(raw_attrs.items()))
        text = str(sole_val or "").strip()
        if len(text) > _MAX_WMS_PAYLOAD:
            text = text[:_MAX_WMS_PAYLOAD]
        # 1. HTML table response (e.g. Agenzia delle Entrate Catasto WMS)
        if "<tr" in text.lower() and "<td" in text.lower():
            parsed: Dict[str, object] = {}
            for m in _HTML_ROW_RE.finditer(text):
                k = html.unescape(_HTML_TAG_RE.sub("", m.group(1))).strip().rstrip(":")
                v = html.unescape(_HTML_TAG_RE.sub("", m.group(2))).strip()
                if k and not _is_empty(v):
                    parsed[k] = v
            if parsed:
                return parsed
        # 2. MapServer plain-text GetFeatureInfo response (e.g. MASE WMS)
        if "GetFeatureInfo" in text or ("\n" in text and " = " in text):
            parsed = {}
            for line in text.splitlines():
                m = _MAPSERVER_KV_RE.match(line)
                if m:
                    k, v = m.group(1).strip(), _clean_text(m.group(2))
                    if k and not _is_empty(v):
                        parsed[k] = v
            if parsed:
                return parsed

    # Otherwise clean single-quoted MapServer values on already-structured dicts
    return {k: (_clean_text(v) if isinstance(v, str) else v) for k, v in raw_attrs.items()}


def _format_number_it(val: float, decimals: int = 2) -> str:
    formatted = f"{val:,.{decimals}f}"
    return formatted.replace(",", "_").replace(".", ",").replace("_", ".")


def _format_value(key: str, raw_value: object) -> str:
    if _is_empty(raw_value):
        return "—"
    text = _clean_text(raw_value)

    low_key = key.lower()
    if low_key in ("hectares", "area_ha"):
        try:
            num = float(text.replace(",", "."))
            return f"{_format_number_it(num, 2)} ha"
        except ValueError:
            pass
    elif low_key in ("area", "area_mq", "shape_area", "st_area", "superficie"):
        try:
            num = float(text.replace(",", "."))
            if num >= 10000:
                return f"{_format_number_it(num, 0)} m² ({_format_number_it(num / 10000.0, 2)} ha)"
            return f"{_format_number_it(num, 2)} m²"
        except ValueError:
            pass
    elif low_key in ("shape_length", "shape_leng", "st_length", "perimetro", "perimeter", "perimeterm"):
        try:
            num = float(text.replace(",", "."))
            if num >= 1000:
                return f"{_format_number_it(num, 1)} m ({_format_number_it(num / 1000.0, 2)} km)"
            return f"{_format_number_it(num, 1)} m"
        except ValueError:
            pass
    elif low_key == "originalmapscaledenominator":
        try:
            num = int(float(text.replace(",", ".")))
            return f"1:{_format_number_it(num, 0)}"
        except ValueError:
            pass
    return text


def _detect_badge(attrs: Dict[str, object]) -> Optional[Tuple[str, str, str]]:
    """Detect a primary hazard/risk/protected-area badge (label, header_bg, soft_bg)."""
    priority_keys = (
        "pericolosita",
        "pericol",
        "rischio",
        "riskclass",
        "rcdescript",
        "classe",
        "legenda",
        "livello",
        "scenario",
        "frequency",
        "eu_cd_hp",
        "tipo_sito",
    )
    candidates: List[str] = []
    for k, v in attrs.items():
        if _is_empty(v):
            continue
        lk = k.lower()
        if any(pk in lk for pk in priority_keys):
            candidates.append(_clean_text(v))
    if not candidates:
        return None

    joined = " | ".join(candidates)
    for pattern, header_bg, soft_bg, fallback_desc in _HAZARD_BADGES:
        if pattern.search(joined):
            code = ""
            desc = ""
            for k, v in attrs.items():
                if _is_empty(v):
                    continue
                lk = k.lower()
                sv = _clean_text(v)
                if any(pk in lk for pk in ("pericolosita", "pericol", "rischio", "riskclass", "classe", "frequency", "tipo_sito")) and len(sv) <= 16:
                    if not code:
                        code = sv
                elif any(pk in lk for pk in ("legenda", "descriz", "rcdescript", "denominazi")):
                    if not desc:
                        desc = sv
            if code and desc and code.lower() not in desc.lower():
                label = f"{code} — {desc}"
            elif desc:
                label = desc
            elif code:
                label = f"{code} — {fallback_desc}"
            else:
                label = candidates[0]
            return label, header_bg, soft_bg
    return None


def _pretty_label(key: str) -> str:
    lk = key.lower().strip()
    if lk in FIELD_LABELS:
        return FIELD_LABELS[lk]
    for k, label in FIELD_LABELS.items():
        if lk.startswith(k) and len(k) >= 4:
            return label
    return key.replace("_", " ").strip().capitalize()


def _filter_attrs(
    attrs: Dict[str, object], show_all: bool = False
) -> List[Tuple[str, str]]:
    """Return filtered (pretty_label, formatted_value) rows."""
    norm = normalize_wms_attributes(attrs)
    has_area = any(
        k.lower() in ("area", "area_mq", "superficie") and not _is_empty(v)
        for k, v in norm.items()
    )
    rows: List[Tuple[str, str]] = []
    for k, v in norm.items():
        lk = k.lower().strip()
        if not show_all:
            if _is_empty(v):
                continue
            if lk in TECHNICAL_FIELDS:
                if lk == "shape_area" and not has_area:
                    pass
                elif lk in ("shape_length", "shape_leng", "perimetro", "perimeter", "perimeterm"):
                    pass
                else:
                    continue
        rows.append((_pretty_label(k), _format_value(k, v)))
    return rows


def format_results_html(
    items: List[Tuple[str, Dict[str, object]]],
    show_technical: bool = False,
) -> str:
    """Render identified layer items as crisp Qt-RichText-compatible HTML cards."""
    if not items:
        return (
            "<div style='font-family: \"Segoe UI\", Arial, sans-serif; padding: 18px; "
            "color: #607D8B; text-align: center;'>"
            "<b>Nessun elemento trovato nel punto cliccato.</b><br>"
            "<span style='font-size: 11px;'>Assicurati che il layer sia visibile e riprova.</span>"
            "</div>"
        )

    cards: List[str] = []
    for layer_name, raw_attrs in items:
        norm_attrs = normalize_wms_attributes(raw_attrs)
        badge = _detect_badge(norm_attrs)
        header_bg = "#1565C0"
        badge_line = ""
        if badge:
            b_label, raw_bg, _soft_bg = badge
            if _HEX_COLOR_RE.match(raw_bg):
                header_bg = raw_bg
            badge_line = (
                f"<br><span style='font-size: 11px; font-weight: normal; color: #FFFFFF;'>"
                f"● {html.escape(b_label)}</span>"
            )

        rows = _filter_attrs(norm_attrs, show_all=show_technical)
        if not rows:
            rows = [("Info", "Nessun attributo valorizzato (spunta 'Mostra campi vuoti / tecnici')")]

        rows_html: List[str] = []
        for idx, (label, val) in enumerate(rows):
            row_bg = "#FFFFFF" if idx % 2 == 0 else "#F4F7FA"
            rows_html.append(
                f"<tr style='background-color: {row_bg};'>"
                f"<td style='padding: 6px 10px; color: #455A64; font-weight: bold; "
                f"vertical-align: top; width: 38%; border-top: 1px solid #ECEFF1;'>"
                f"{html.escape(label)}</td>"
                f"<td style='padding: 6px 10px; color: #212121; vertical-align: top; "
                f"border-top: 1px solid #ECEFF1;'>{html.escape(val)}</td>"
                f"</tr>"
            )

        card = (
            f"<table width='100%' cellspacing='0' cellpadding='0' "
            f"style='border: 1px solid #CFD8DC; margin-bottom: 12px; font-size: 12px;'>"
            f"<tr>"
            f"<td colspan='2' style='background-color: {header_bg}; color: #FFFFFF; "
            f"padding: 8px 10px; font-size: 13px; font-weight: bold;'>"
            f"{html.escape(layer_name)}{badge_line}"
            f"</td>"
            f"</tr>"
            + "".join(rows_html)
            + "</table>"
        )
        cards.append(card)

    return (
        "<div style='font-family: \"Segoe UI\", Arial, sans-serif; padding: 6px;'>"
        + "".join(cards)
        + "</div>"
    )


def format_results_plain(
    items: List[Tuple[str, Dict[str, object]]],
    show_technical: bool = False,
) -> str:
    """Render identified layer items as clean plain text for pasting into reports."""
    blocks: List[str] = []
    for layer_name, raw_attrs in items:
        norm_attrs = normalize_wms_attributes(raw_attrs)
        badge = _detect_badge(norm_attrs)
        header = f"=== {layer_name} ({badge[0]}) ===" if badge else f"=== {layer_name} ==="
        lines = [header]
        for label, val in _filter_attrs(norm_attrs, show_all=show_technical):
            lines.append(f"- {label}: {val}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)


def create_identify_widgets(iface):
    """Create and return (dock_widget, map_tool) using QGIS PyQt bindings."""
    from qgis.gui import QgsMapToolIdentify
    from qgis.PyQt.QtCore import Qt
    from qgis.PyQt.QtWidgets import (
        QApplication,
        QCheckBox,
        QDockWidget,
        QHBoxLayout,
        QPushButton,
        QTextBrowser,
        QVBoxLayout,
        QWidget,
    )

    from .importer import get_plugin_version

    version = get_plugin_version()

    class SchedaElementoDock(QDockWidget):
        def __init__(self, parent=None):
            super().__init__(f"Scheda Elemento — TheGeo Basemaps v{version}", parent)
            self.setObjectName("TheGeoBasemapsSchedaDock")
            self._last_items: List[Tuple[str, Dict[str, object]]] = []

            container = QWidget()
            vbox = QVBoxLayout(container)
            vbox.setContentsMargins(6, 6, 6, 6)
            vbox.setSpacing(6)

            top_bar = QHBoxLayout()
            self.chk_tech = QCheckBox("Mostra campi vuoti / tecnici")
            self.chk_tech.stateChanged.connect(self._refresh)
            top_bar.addWidget(self.chk_tech)
            top_bar.addStretch()

            self.btn_copy = QPushButton("Copia scheda")
            self.btn_copy.setToolTip("Copia i dati formattati negli appunti")
            self.btn_copy.clicked.connect(self._copy_plain)
            top_bar.addWidget(self.btn_copy)

            vbox.addLayout(top_bar)

            self.browser = QTextBrowser()
            self.browser.setOpenExternalLinks(False)
            self.browser.setOpenLinks(False)
            self.browser.setHtml(
                "<div style='font-family: \"Segoe UI\", Arial, sans-serif; padding: 16px; color: #546E7A;'>"
                "Clicca su un punto della mappa per visualizzare la scheda leggibile degli elementi "
                "(WMS, WFS, ArcGIS REST e layer locali)."
                "</div>"
            )
            vbox.addWidget(self.browser)
            self.setWidget(container)

        def show_items(self, items: List[Tuple[str, Dict[str, object]]]) -> None:
            self._last_items = items
            self._refresh()
            self.show()
            self.raise_()

        def _refresh(self) -> None:
            self.browser.setHtml(
                format_results_html(self._last_items, show_technical=self.chk_tech.isChecked())
            )

        def _copy_plain(self) -> None:
            if not self._last_items:
                return
            text = format_results_plain(self._last_items, show_technical=self.chk_tech.isChecked())
            QApplication.clipboard().setText(text)

    class SchedaIdentifyTool(QgsMapToolIdentify):
        def __init__(self, canvas, dock: SchedaElementoDock):
            super().__init__(canvas)
            self.dock = dock
            cursor = Qt.WhatsThisCursor if hasattr(Qt, "WhatsThisCursor") else Qt.CursorShape.WhatsThisCursor
            self.setCursor(cursor)

        def canvasReleaseEvent(self, event) -> None:
            pt = event.pos()
            mode = (
                self.IdentifyMode.TopDownAll
                if hasattr(self, "IdentifyMode")
                else self.TopDownAll
            )
            layer_types = (
                (self.Type.VectorLayer | self.Type.RasterLayer)
                if hasattr(self, "Type")
                else (self.VectorLayer | self.RasterLayer)
            )
            results = self.identify(pt.x(), pt.y(), mode, layer_types)
            items: List[Tuple[str, Dict[str, object]]] = []
            for res in results:
                layer_name = res.mLayer.name() if res.mLayer else (res.mLabel or "Layer")
                attrs: Dict[str, object] = {}
                if res.mFeature and res.mFeature.isValid():
                    fields = res.mFeature.fields()
                    for idx in range(fields.count()):
                        attrs[fields.field(idx).name()] = res.mFeature.attribute(idx)
                if not attrs and res.mAttributes:
                    attrs = dict(res.mAttributes)
                if attrs:
                    items.append((layer_name, attrs))
            self.dock.show_items(items)

    dock = SchedaElementoDock(iface.mainWindow())
    right_area = Qt.RightDockWidgetArea if hasattr(Qt, "RightDockWidgetArea") else Qt.DockWidgetArea.RightDockWidgetArea
    iface.addDockWidget(right_area, dock)
    dock.hide()

    tool = SchedaIdentifyTool(iface.mapCanvas(), dock)
    return dock, tool
