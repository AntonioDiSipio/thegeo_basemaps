"""Main QGIS plugin lifecycle class for TheGeo Basemaps."""

from __future__ import annotations

import os

from qgis.core import Qgis, QgsProject
from qgis.PyQt.QtGui import QIcon
from qgis.PyQt.QtWidgets import QAction

from .dialog import BasiCartograficheDialog
from .identify_tool import create_identify_widgets
from .layer_formatter import format_all_project_layers, format_layer


class BasiCartograficheItaliaPlugin:
    """QGIS Plugin: catalog importer, Scheda Elemento identify tool, and layer/legend formatter."""

    MENU_NAME = "&TheGeo Basemaps"

    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(os.path.abspath(__file__))
        self.action_import = None
        self.action_identify = None
        self.action_format = None
        self.dialog = None
        self.identify_dock = None
        self.identify_tool = None

    def initGui(self) -> None:
        icon_path = os.path.join(self.plugin_dir, "icon.svg")
        icon = QIcon(icon_path) if os.path.isfile(icon_path) else QIcon()

        self.action_import = QAction(
            icon, "Importa TheGeo Basemaps...", self.iface.mainWindow()
        )
        self.action_import.setStatusTip(
            "Importa connessioni WMS, WFS e ArcGIS REST (MASE, AUBAC, AdE, Regione Abruzzo)"
        )
        self.action_import.triggered.connect(self.run_import)
        self.iface.addToolBarIcon(self.action_import)
        self.iface.addPluginToWebMenu(self.MENU_NAME, self.action_import)

        id_icon_path = os.path.join(self.plugin_dir, "identify_icon.svg")
        id_icon = QIcon(id_icon_path) if os.path.isfile(id_icon_path) else icon

        self.action_identify = QAction(
            id_icon, "Scheda Elemento (Interroga mappa)", self.iface.mainWindow()
        )
        self.action_identify.setCheckable(True)
        self.action_identify.setStatusTip(
            "Clicca sulla mappa per aprire una scheda leggibile con badge di pericolosità e valori formattati"
        )
        self.action_identify.triggered.connect(self.run_identify)
        self.iface.addToolBarIcon(self.action_identify)
        self.iface.addPluginToWebMenu(self.MENU_NAME, self.action_identify)

        self.action_format = QAction(
            icon, "Formatta nomi e legende PAI/PSDA nel progetto", self.iface.mainWindow()
        )
        self.action_format.setStatusTip(
            "Rinomina i layer AUBAC/MASE con il nome del piano ed espande le etichette P1-P4 / R1-R4 in legenda"
        )
        self.action_format.triggered.connect(self.run_format_layers)
        self.iface.addPluginToWebMenu(self.MENU_NAME, self.action_format)

        self.iface.mapCanvas().mapToolSet.connect(self._on_map_tool_changed)
        QgsProject.instance().layersAdded.connect(self._on_layers_added)

    def unload(self) -> None:
        for signal, slot in (
            (self.iface.mapCanvas().mapToolSet, self._on_map_tool_changed),
            (QgsProject.instance().layersAdded, self._on_layers_added),
        ):
            try:
                signal.disconnect(slot)
            except Exception:
                pass

        if self.identify_tool is not None:
            if self.iface.mapCanvas().mapTool() == self.identify_tool:
                self.iface.mapCanvas().unsetMapTool(self.identify_tool)
            self.identify_tool = None

        if self.identify_dock is not None:
            self.iface.removeDockWidget(self.identify_dock)
            self.identify_dock.deleteLater()
            self.identify_dock = None

        for act in (self.action_import, self.action_identify):
            if act is not None:
                self.iface.removePluginWebMenu(self.MENU_NAME, act)
                self.iface.removeToolBarIcon(act)
        if self.action_format is not None:
            self.iface.removePluginWebMenu(self.MENU_NAME, self.action_format)

        if self.dialog is not None:
            try:
                self.dialog.close()
                self.dialog.deleteLater()
            except Exception:
                pass
            self.dialog = None

        self.action_import = None
        self.action_identify = None
        self.action_format = None

    def run_import(self) -> None:
        if self.dialog is None:
            self.dialog = BasiCartograficheDialog(self.iface, self.plugin_dir)
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()

    def run_identify(self, checked: bool = True) -> None:
        if self.identify_dock is None or self.identify_tool is None:
            self.identify_dock, self.identify_tool = create_identify_widgets(self.iface)
        if checked:
            self.iface.mapCanvas().setMapTool(self.identify_tool)
            self.identify_dock.show()
            self.identify_dock.raise_()
        else:
            if self.iface.mapCanvas().mapTool() == self.identify_tool:
                self.iface.mapCanvas().unsetMapTool(self.identify_tool)

    def run_format_layers(self) -> None:
        count = format_all_project_layers(self.iface)
        lvl = Qgis.MessageLevel.Success if hasattr(Qgis, "MessageLevel") else Qgis.Success
        self.iface.messageBar().pushMessage(
            "TheGeo Basemaps",
            f"Aggiornati nomi/legende di {count} layer nel progetto.",
            level=lvl,
            duration=4,
        )

    def _on_layers_added(self, layers) -> None:
        for layer in layers:
            if layer is not None:
                format_layer(layer, iface=self.iface)

    def _on_map_tool_changed(self, new_tool, _old_tool=None) -> None:
        if self.action_identify is not None:
            self.action_identify.setChecked(new_tool == self.identify_tool)
