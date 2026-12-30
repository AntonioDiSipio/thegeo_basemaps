#!/usr/bin/env python3
"""Package the Basi Cartografiche Italia QGIS plugin into an installable ZIP archive."""

from __future__ import annotations

import os
import zipfile

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
PLUGIN_NAME = "thegeo_basemaps"
PLUGIN_DIR = os.path.join(REPO_ROOT, PLUGIN_NAME)
OUTPUT_ZIP = os.path.join(REPO_ROOT, f"{PLUGIN_NAME}.zip")

PLUGIN_FILES = (
    "__init__.py",
    "dialog.py",
    "icon.svg",
    "identify_icon.svg",
    "identify_tool.py",
    "importer.py",
    "istat_downloader.py",
    "layer_formatter.py",
    "metadata.txt",
    "plugin.py",
)

XML_CATALOGS = (
    "agenzia_entrate_wfs.xml",
    "agenzia_entrate_wms.xml",
    "aubac_arcgis_rest.xml",
    "mase_wfs.xml",
    "mase_wms.xml",
    "regione_abruzzo_arcgis_rest.xml",
    "regione_abruzzo_wms.xml",
)


PLUGIN_DATA_FILES = (
    "data/istat_index.json",
    "data/styles/comuni_istat.qml",
    "data/styles/provincie_istat.qml",
    "data/styles/regioni_istat.qml",
    "data/styles/ripartizioni_istat.qml",
)


def build() -> str:
    with zipfile.ZipFile(OUTPUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fname in PLUGIN_FILES:
            src = os.path.join(PLUGIN_DIR, fname)
            zf.write(src, arcname=f"{PLUGIN_NAME}/{fname}")
        for rel_path in PLUGIN_DATA_FILES:
            src = os.path.join(PLUGIN_DIR, rel_path)
            zf.write(src, arcname=f"{PLUGIN_NAME}/{rel_path}")
        for xml_name in XML_CATALOGS:
            src = os.path.join(REPO_ROOT, xml_name)
            zf.write(src, arcname=f"{PLUGIN_NAME}/data/{xml_name}")
    return OUTPUT_ZIP


if __name__ == "__main__":
    out = build()
    print(f"Built QGIS plugin package: {out}")
