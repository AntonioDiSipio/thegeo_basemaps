"""XML catalog loader and QGIS QgsSettings connection importer."""

from __future__ import annotations

import os
import re
import urllib.parse
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class CatalogSource:
    """Metadata describing a bundled QGIS connections XML catalog."""

    key: str
    source_label: str
    protocol: str  # "wms", "wfs", or "arcgis"
    protocol_label: str
    filename: str
    description: str


CATALOG_SOURCES: Tuple[CatalogSource, ...] = (
    CatalogSource(
        key="agenzia_entrate_wms",
        source_label="Agenzia delle Entrate",
        protocol="wms",
        protocol_label="WMS",
        filename="agenzia_entrate_wms.xml",
        description="Cartografia Catastale Nazionale (INSPIRE WMS)",
    ),
    CatalogSource(
        key="agenzia_entrate_wfs",
        source_label="Agenzia delle Entrate",
        protocol="wfs",
        protocol_label="WFS",
        filename="agenzia_entrate_wfs.xml",
        description="Cartografia Catastale Nazionale (INSPIRE WFS)",
    ),
    CatalogSource(
        key="aubac_arcgis_rest",
        source_label="AUBAC (Appennino Centrale)",
        protocol="arcgis",
        protocol_label="ArcGIS REST",
        filename="aubac_arcgis_rest.xml",
        description="Catalogo completo ArcGIS REST + collegamenti diretti PAI e PGRA",
    ),
    CatalogSource(
        key="mase_wms",
        source_label="Geoportale Nazionale (MASE)",
        protocol="wms",
        protocol_label="WMS",
        filename="mase_wms.xml",
        description="Catalogo ufficiale WMS: ortofoto, IGM, PGRA, PAI, Natura 2000, LiDAR, DTM",
    ),
    CatalogSource(
        key="mase_wfs",
        source_label="Geoportale Nazionale (MASE)",
        protocol="wfs",
        protocol_label="WFS",
        filename="mase_wfs.xml",
        description="Catalogo ufficiale WFS vettoriale: PGRA, PAI, limiti, aree protette",
    ),
    CatalogSource(
        key="regione_abruzzo_wms",
        source_label="Regione Abruzzo",
        protocol="wms",
        protocol_label="WMS / WMTS",
        filename="regione_abruzzo_wms.xml",
        description="Catalogo completo Geoportale Cartanet (ERDAS, PRP, vincoli, AIB, valanghe, DBTI, rete geodetica)",
    ),
    CatalogSource(
        key="regione_abruzzo_arcgis_rest",
        source_label="Regione Abruzzo",
        protocol="arcgis",
        protocol_label="ArcGIS REST",
        filename="regione_abruzzo_arcgis_rest.xml",
        description="Catalogo completo ArcGIS REST + 10 cartelle tematiche Regione Abruzzo",
    ),
)

_TAG_BY_PROTOCOL = {
    "wms": "wms",
    "wfs": "wfs",
    "arcgis": "arcgisfeatureserver",
}


def get_plugin_version(plugin_dir: str | None = None) -> str:
    """Read the plugin version string from metadata.txt."""
    base = plugin_dir or os.path.dirname(os.path.abspath(__file__))
    meta_path = os.path.join(base, "metadata.txt")
    try:
        with open(meta_path, "r", encoding="utf-8") as fh:
            for line in fh:
                if line.strip().lower().startswith("version="):
                    return line.split("=", 1)[1].strip()
    except OSError:
        pass
    return "?"


def resolve_xml_path(filename: str, plugin_dir: str | None = None) -> str:
    """Locate an XML catalog in plugin_dir/data/ or fallback to parent repo root."""
    base = plugin_dir or os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(base, "data", filename),
        os.path.join(os.path.dirname(base), filename),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return candidates[0]


_CTRL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


def _is_safe_service_url(url: str) -> bool:
    """Allow only http/https URLs with a valid hostname and no control/whitespace chars."""
    if not url or _CTRL_CHARS_RE.search(url) or any(ch.isspace() for ch in url):
        return False
    parsed = urllib.parse.urlsplit(url)
    return parsed.scheme.lower() in ("http", "https") and bool(parsed.hostname)


_UNSAFE_DTD_RE = re.compile(
    r"<!\s*ENTITY\b|<!\s*DOCTYPE\b[^>]*(?:\[|\bSYSTEM\b|\bPUBLIC\b)",
    re.I | re.S,
)


def parse_connections(xml_path: str, protocol: str) -> List[Dict[str, str]]:
    """Safely parse QGIS connection entries from an XML file (blocking XXE/ENTITY and unsafe URLs)."""
    tag = _TAG_BY_PROTOCOL[protocol]
    with open(xml_path, "r", encoding="utf-8") as fh:
        raw_xml = fh.read()
    if _UNSAFE_DTD_RE.search(raw_xml):
        raise ValueError(f"Dichiarazioni DTD/ENTITY non consentite nel catalogo XML: {xml_path}")
    root = ET.fromstring(raw_xml)
    connections: List[Dict[str, str]] = []
    for elem in root.findall(tag):
        name = _CTRL_CHARS_RE.sub("", (elem.get("name") or "")).strip()
        url = (elem.get("url") or "").strip()
        if name and _is_safe_service_url(url):
            attrib = dict(elem.attrib)
            attrib["name"] = name
            attrib["url"] = url
            # Never propagate credentials from bundled public XML catalogs
            attrib.pop("username", None)
            attrib.pop("password", None)
            connections.append(attrib)
    return connections


def _as_bool(val: str | None, default: bool = False) -> bool:
    if val is None or val == "":
        return default
    return str(val).strip().lower() in ("1", "true", "yes")


def _as_int(val: str | None, default: int = 7) -> int:
    try:
        return int(val) if val not in (None, "") else default
    except ValueError:
        return default


def _sanitize_name(name: str) -> str:
    """Replace path/group delimiters and control characters unsafe for QgsSettings keys."""
    cleaned = _CTRL_CHARS_RE.sub("", name)
    cleaned = cleaned.replace("/", "-").replace("\\", "-").replace("..", ".")
    return cleaned.strip(" .")


def _base_key(protocol: str, name: str, modern: bool) -> str:
    safe_name = _sanitize_name(name)
    if not safe_name:
        raise ValueError("Nome connessione non valido dopo la sanitizzazione.")
    if protocol in ("wms", "wfs"):
        if modern:
            return f"connections/ows/items/{protocol}/connections/items/{safe_name}"
        return f"qgis/connections-{protocol}/{safe_name}"
    if protocol == "arcgis":
        if modern:
            return f"connections/arcgisfeatureserver/items/{safe_name}"
        return f"qgis/connections-arcgisfeatureserver/{safe_name}"
    raise ValueError(f"Unsupported protocol: {protocol}")


def categorize_connection(source_key: str, name: str) -> str:
    """Assign a clean thematic category to a connection for tree grouping in the UI."""
    low = name.lower()
    if source_key.startswith("agenzia_entrate"):
        return "Catasto Nazionale (INSPIRE)"
    if source_key.startswith("aubac"):
        if "cartella" in low or "catalogo completo" in low:
            return "Catalogo e Cartelle"
        if "pgra" in low:
            return "PGRA — Alluvioni"
        return "PAI — Assetto Idrogeologico"
    if source_key == "regione_abruzzo_arcgis_rest":
        return "Catalogo e Cartelle ArcGIS REST"
    if source_key.startswith("regione_abruzzo"):
        parts = [p.strip() for p in name.split(" - ")]
        if len(parts) >= 3:
            return parts[1]
        return "Cartografia di base (ERDAS)"
    # MASE thematic categories
    if "lidar" in low:
        return "Prodotti LiDAR"
    if any(k in low for k in ("sar ", "interferometr", "scatterers", "quadro di unione")):
        return "SAR e Interferometria"
    if "ortofoto" in low:
        return "Ortofoto"
    if any(k in low for k in ("alluvion", "pai", "pgra", "apsfr", "pfra", "frane", "sismic", "zs9", "aib", "antincendi")):
        return "Rischi, PAI e Alluvioni"
    if any(k in low for k in ("corine", "uso del suolo", "iuti")):
        return "Uso del Suolo (Corine / IUTI)"
    if any(k in low for k in ("modello digitale", "modelli digitali")):
        return "DTM e Modelli di Elevazione"
    if any(k in low for k in ("natura 2000", "euap", "ramsar", "iba", "zpe", "santuario", "siti protetti")):
        return "Ambiente e Aree Protette"
    if any(k in low for k in ("igm", "deagostini", "toponimi")):
        return "Cartografia di base (IGM)"
    if any(k in low for k in ("amministrativ", "istat", "censimento", "scuole", "edificato", "civici", "ferroviar", "porti", "unitofmanagement")):
        return "Limiti Amministrativi e Infrastrutture"
    return "Geologia, Idrografia e Coste"


def import_entries(
    protocol: str,
    entries: List[Dict[str, str]],
    settings,
    qgis_version_int: int,
    overwrite: bool = True,
) -> Tuple[int, int]:
    """Import an explicit list of connection dicts for a given protocol into QgsSettings."""
    modern = qgis_version_int >= 33000
    imported = 0
    skipped = 0

    for entry in entries:
        name = entry["name"]
        url = (entry.get("url") or "").strip()
        if not _is_safe_service_url(url):
            skipped += 1
            continue
        prefix = _base_key(protocol, name, modern)
        url_key = f"{prefix}/url"

        if not overwrite and settings.contains(url_key):
            skipped += 1
            continue

        settings.setValue(url_key, url)
        settings.setValue(f"{prefix}/username", "")
        settings.setValue(f"{prefix}/password", "")

        if protocol == "wms":
            if modern:
                settings.setValue(f"{prefix}/dpi-mode", _as_int(entry.get("dpiMode"), 7))
                settings.setValue(f"{prefix}/ignore-axis-orientation", _as_bool(entry.get("ignoreAxisOrientation")))
                settings.setValue(f"{prefix}/ignore-get-feature-info-uri", _as_bool(entry.get("ignoreGetFeatureInfoURI")))
                settings.setValue(f"{prefix}/ignore-get-map-uri", _as_bool(entry.get("ignoreGetMapURI")))
                settings.setValue(f"{prefix}/invert-axis-orientation", _as_bool(entry.get("invertAxisOrientation")))
                settings.setValue(f"{prefix}/smooth-pixmap-transform", _as_bool(entry.get("smoothPixmapTransform")))
            else:
                settings.setValue(f"{prefix}/dpiMode", _as_int(entry.get("dpiMode"), 7))
                settings.setValue(f"{prefix}/ignoreAxisOrientation", _as_bool(entry.get("ignoreAxisOrientation")))
                settings.setValue(f"{prefix}/ignoreGetFeatureInfoURI", _as_bool(entry.get("ignoreGetFeatureInfoURI")))
                settings.setValue(f"{prefix}/ignoreGetMapURI", _as_bool(entry.get("ignoreGetMapURI")))
                settings.setValue(f"{prefix}/invertAxisOrientation", _as_bool(entry.get("invertAxisOrientation")))
                settings.setValue(f"{prefix}/smoothPixmapTransform", _as_bool(entry.get("smoothPixmapTransform")))
        elif protocol == "wfs":
            if modern:
                settings.setValue(f"{prefix}/version", entry.get("version", "auto"))
                settings.setValue(f"{prefix}/feature-mode", entry.get("featureMode", "default"))
                settings.setValue(f"{prefix}/max-num-features", entry.get("maxnumfeatures", ""))
                settings.setValue(f"{prefix}/page-size", entry.get("pagesize", ""))
                settings.setValue(f"{prefix}/paging-enabled", entry.get("pagingenabled", "default"))
                settings.setValue(f"{prefix}/ignore-axis-orientation", _as_bool(entry.get("ignoreAxisOrientation")))
                settings.setValue(f"{prefix}/invert-axis-orientation", _as_bool(entry.get("invertAxisOrientation")))
            else:
                settings.setValue(f"{prefix}/version", entry.get("version", "auto"))
                settings.setValue(f"{prefix}/featureMode", entry.get("featureMode", "default"))
                settings.setValue(f"{prefix}/maxnumfeatures", entry.get("maxnumfeatures", ""))
                settings.setValue(f"{prefix}/pagesize", entry.get("pagesize", ""))
                settings.setValue(f"{prefix}/pagingenabled", entry.get("pagingenabled", "default"))
                settings.setValue(f"{prefix}/ignoreAxisOrientation", _as_bool(entry.get("ignoreAxisOrientation")))
                settings.setValue(f"{prefix}/invertAxisOrientation", _as_bool(entry.get("invertAxisOrientation")))
        elif protocol == "arcgis":
            settings.setValue(f"{prefix}/authcfg", entry.get("authcfg", ""))

        imported += 1

    return imported, skipped


def remove_entries(
    protocol: str,
    entries: List[Dict[str, str]],
    settings,
    qgis_version_int: int,
) -> int:
    """Remove an explicit list of connection dicts for a given protocol from QgsSettings."""
    modern = qgis_version_int >= 33000
    removed = 0
    for entry in entries:
        prefix = _base_key(protocol, entry["name"], modern)
        if settings.contains(f"{prefix}/url"):
            settings.remove(prefix)
            removed += 1
    return removed


def import_catalog(
    source: CatalogSource,
    settings,
    qgis_version_int: int,
    overwrite: bool = True,
    plugin_dir: str | None = None,
) -> Tuple[int, int]:
    """Import all connections from a CatalogSource into QgsSettings."""
    xml_path = resolve_xml_path(source.filename, plugin_dir=plugin_dir)
    entries = parse_connections(xml_path, source.protocol)
    return import_entries(source.protocol, entries, settings, qgis_version_int, overwrite=overwrite)


def remove_catalog(
    source: CatalogSource,
    settings,
    qgis_version_int: int,
    plugin_dir: str | None = None,
) -> int:
    """Remove all connections belonging to a CatalogSource from QgsSettings."""
    xml_path = resolve_xml_path(source.filename, plugin_dir=plugin_dir)
    entries = parse_connections(xml_path, source.protocol)
    return remove_entries(source.protocol, entries, settings, qgis_version_int)


_LEGACY_TRUNCATED_KEYS: Tuple[Tuple[str, str], ...] = (
    ("arcgis", "AUBAC - PAI Abruzzo-Sangro (05"),
    ("arcgis", "AUBAC - PAI Fiora (05"),
    ("arcgis", "AUBAC - PAI Lazio (05"),
    ("arcgis", "AUBAC - PAI Liri-Garigliano (05"),
    ("arcgis", "AUBAC - PAI Marche (05"),
    ("arcgis", "AUBAC - PAI Marecchia-Conca (05"),
    ("arcgis", "AUBAC - PAI Ombrone (05"),
    ("arcgis", "AUBAC - PAI Tevere (05"),
    ("arcgis", "AUBAC - PAI Tronto (05"),
    ("arcgis", "AUBAC - PGRA (05"),
    ("wms", "MASE - Rete Natura 2000 (SIC"),
    ("wfs", "MASE - Rete Natura 2000 (SIC"),
    ("wms", "MASE - Ortofoto a colori alluvione Casamicciola Terme (Napoli) - Novembre 2009"),
    ("wms", "Regione Abruzzo - Pianificazione e Vincoli (SeaGIS)"),
    ("wms", "Regione Abruzzo - Rete Geodetica"),
)


def cleanup_legacy_truncated_keys(settings, qgis_version_int: int) -> None:
    """Remove broken v1.0.0 truncated keys and verified-offline endpoints from QgsSettings."""
    modern = qgis_version_int >= 33000
    for protocol, broken_name in _LEGACY_TRUNCATED_KEYS:
        settings.remove(_base_key(protocol, broken_name, modern))

