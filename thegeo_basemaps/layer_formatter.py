"""Automatic layer naming and legend label expansion based on real AUBAC/MASE/AdE schemas."""

from __future__ import annotations

import re
from typing import Dict, Optional

# Expanded Italian legend labels for standard PAI / PSDA / PGRA / Natura 2000 codes
LEGEND_LABEL_MAP: Dict[str, str] = {
    # Pericolosità (codice -> codice + descrizione)
    "P0": "P0 — Pericolosità bassa / nulla",
    "P1": "P1 — Pericolosità moderata",
    "P2": "P2 — Pericolosità media",
    "P3": "P3 — Pericolosità elevata",
    "P4": "P4 — Pericolosità molto elevata",
    "PA": "PA — Area di attenzione",
    "P3A": "P3a — Pericolosità elevata (alveo)",
    "P3B": "P3b — Pericolosità elevata (aree inondabili)",
    # PAI Fiora & Ombrone (codici frana / idraulica)
    "PF1": "PF1 — Pericolosità da frana moderata",
    "PF2": "PF2 — Pericolosità da frana media",
    "PF3": "PF3 — Pericolosità da frana elevata",
    "PF4": "PF4 — Pericolosità da frana molto elevata",
    "P.F.E": "P.F.E. — Pericolosità da frana elevata",
    "P.F.E.": "P.F.E. — Pericolosità da frana elevata",
    "P.F.M.E": "P.F.M.E. — Pericolosità da frana molto elevata",
    "P.F.M.E.": "P.F.M.E. — Pericolosità da frana molto elevata",
    "P.I.E": "P.I.E. — Pericolosità idraulica elevata",
    "P.I.E.": "P.I.E. — Pericolosità idraulica elevata",
    "P.I.M.E": "P.I.M.E. — Pericolosità idraulica molto elevata",
    "P.I.M.E.": "P.I.M.E. — Pericolosità idraulica molto elevata",
    # Pericolosità (descrizione nuda -> codice + descrizione)
    "PERICOLOSITÀ MODERATA": "P1 — Pericolosità moderata",
    "PERICOLOSITA' MODERATA": "P1 — Pericolosità moderata",
    "PERICOLOSITÀ MEDIA": "P2 — Pericolosità media",
    "PERICOLOSITA' MEDIA": "P2 — Pericolosità media",
    "PERICOLOSITÀ ELEVATA": "P3 — Pericolosità elevata",
    "PERICOLOSITA' ELEVATA": "P3 — Pericolosità elevata",
    "PERICOLOSITÀ MOLTO ELEVATA": "P4 — Pericolosità molto elevata",
    "PERICOLOSITA' MOLTO ELEVATA": "P4 — Pericolosità molto elevata",
    # Rischio (codice, varianti e descrizione)
    "R1": "R1 — Rischio moderato",
    "R2": "R2 — Rischio medio",
    "R3": "R3 — Rischio elevato",
    "R4": "R4 — Rischio molto elevato",
    "RISCHIO R1": "R1 — Rischio moderato",
    "RISCHIO R2": "R2 — Rischio medio",
    "RISCHIO R3": "R3 — Rischio elevato",
    "RISCHIO R4": "R4 — Rischio molto elevato",
    "R4-MOLTO ELEVATO": "R4 — Rischio molto elevato",
    "R1 PARCO": "R1 (Parco) — Rischio moderato",
    "R2 PARCO": "R2 (Parco) — Rischio medio",
    "R3 PARCO": "R3 (Parco) — Rischio elevato",
    "R4 PARCO": "R4 (Parco) — Rischio molto elevato",
    "RISCHIO MODERATO": "R1 — Rischio moderato",
    "RISCHIO MEDIO": "R2 — Rischio medio",
    "RISCHIO ELEVATO": "R3 — Rischio elevato",
    "RISCHIO MOLTO ELEVATO": "R4 — Rischio molto elevato",
    # PAI Lazio / Tevere / Liri-Garigliano (Fasce fluviali e attenzione)
    "A": "Fascia A — Deflusso della piena",
    "A1": "Fascia A1 — Area di inondazione (alta probabilità)",
    "A2": "Fascia A2 — Area di inondazione (media probabilità)",
    "AA": "AA — Area di attenzione",
    "B": "Fascia B — Esondazione",
    "B1": "Fascia B1 — Esondazione (fascia interna)",
    "B2": "Fascia B2 — Esondazione (fascia esterna)",
    "C": "Fascia C — Inondazione per piena catastrofica",
    "C1": "C1 — Area di attenzione (frane)",
    "C2": "C2 — Area di attenzione (possibile evoluzione)",
    "APA": "Apa — Area di possibile ampliamento (alta attenzione)",
    "APB": "Apb — Area di possibile ampliamento (media attenzione)",
    "RPA": "Rpa — Rischio potenziale alto",
    "RPB": "Rpb — Rischio potenziale medio-basso",
    "RPA PARCO": "Rpa (Parco) — Rischio potenziale alto",
    "RPB PARCO": "Rpb (Parco) — Rischio potenziale medio-basso",
    "DGPV - ATTIVO": "DGPV — Deformazione Gravitativa Profonda (attiva)",
    "DGPV - QUIESCENTE": "DGPV — Deformazione Gravitativa Profonda (quiescente)",
    # PGRA 2021 (Direttiva Alluvioni)
    "HPH": "HPH — Alta probabilità (P3)",
    "MPH": "MPH — Media probabilità (P2)",
    "LPH": "LPH — Bassa probabilità (P1)",
    "HIGH": "HPH — Alta probabilità (P3)",
    "MEDIUM": "MPH — Media probabilità (P2)",
    "LOW": "LPH — Bassa probabilità (P1)",
    # Rete Natura 2000
    "SIC": "SIC — Sito di Importanza Comunitaria",
    "ZSC": "ZSC — Zona Speciale di Conservazione",
    "ZPS": "ZPS — Zona di Protezione Speciale",
    "SIC/ZPS": "SIC/ZPS — Sito Natura 2000",
    "ZSC/ZPS": "ZSC/ZPS — Sito Natura 2000",
    # Placeholder GIS generici
    "<ALL OTHER VALUES>": "Altri valori",
    "<NULL>": "Non classificato",
}

# AUBAC PAI_Abruzzo_Sangro_05_11_2025/MapServer parent group hints by layer ID
_AUBAC_LAYER_HINTS: Dict[str, str] = {
    # Aree inondabili (PSDA)
    "1815": "PSDA Alluvioni",
    "1817": "PSDA Alluvioni",
    "149": "PSDA Alluvioni",
    # Aree in frana (PAI)
    "102": "PAI Frane",
    "116": "PAI Frane",
    "117": "PAI Frane",
    "122": "PAI Frane",
    # Tavole cartografiche
    "129": "Tavole",
    "158": "Tavole",
    "1816": "Tavole",
    "1818": "Tavole",
    # Geomorfologia
    **{
        str(i): "Geomorfologia"
        for i in (
            111, 112, 113, 114, 115, 118, 119, 150, 151, 152, 153, 154,
            155, 156, 157, 168, 169, 171, 172, 173, 174, 175, 176, 191, 1701,
        )
    },
}

# Exact readable names for MASE Geoportale Nazionale WFS/WMS layer codes
_MASE_LAYER_NAMES: Dict[str, str] = {
    "RN.PAI.PERICOLOSITA.ALLUVIONE": "MASE PAI — Pericolosità Alluvione",
    "RN.PAI.PERICOLOSITA.FRANA_01": "MASE PAI — Pericolosità Frana",
    "RN.PAI.PERICOLOSITA.FRANA_02": "MASE PAI — Pericolosità Valanga",
    "RN.PAI.RISCHIO.ALLUVIONE": "MASE PAI — Rischio Alluvione",
    "RN.PAI.RISCHIO.FRANA_01": "MASE PAI — Rischio Frana",
    "RN.PAI.RISCHIO.FRANA_02": "MASE PAI — Rischio Valanga",
    "RN.CATALOGO_FRANE.PIFF": "MASE — Catalogo Frane (IFFI)",
    "SP.SITIPROTETTI.SIC_ZSC_ZPS": "MASE — Rete Natura 2000 (SIC/ZSC e ZPS)",
    "SP.SITIPROTETTI.EUAP": "MASE — Aree Protette (EUAP)",
    "GE.CARTAGEOLOGICA": "MASE — Carta Geologica d'Italia",
    "CS.CLC.1990": "MASE — Corine Land Cover 1990",
    "CS.CLC.2000": "MASE — Corine Land Cover 2000",
    "CS.CLC.2006": "MASE — Corine Land Cover 2006",
    "CS.CLC.2012": "MASE — Corine Land Cover 2012",
    "UA.UNITAAMMINISTRATIVE.REGIONI": "MASE — Limiti Regionali (ISTAT)",
    "UA.UNITAAMMINISTRATIVE.PROVINCE": "MASE — Limiti Provinciali (ISTAT)",
    "UA.UNITAAMMINISTRATIVE.COMUNI": "MASE — Limiti Comunali (ISTAT)",
}

# Exact readable names for Agenzia delle Entrate Catasto INSPIRE WFS/WMS layers
_ADE_LAYER_NAMES: Dict[str, str] = {
    "CP:CADASTRALZONING": "Catasto AdE — Fogli Catastali",
    "CP.CADASTRALZONING": "Catasto AdE — Fogli Catastali",
    "CP:CADASTRALPARCEL": "Catasto AdE — Particelle Catastali",
    "CP.CADASTRALPARCEL": "Catasto AdE — Particelle Catastali",
    "FABBRICATI": "Catasto AdE — Fabbricati",
    "STRADE": "Catasto AdE — Strade",
    "ACQUE": "Catasto AdE — Acque",
    "VESTIZIONI": "Catasto AdE — Vestizioni",
    "MAPPE": "Catasto AdE — Quadro d'unione Fogli",
    "PROVINCE": "Catasto AdE — Province",
}

_ARCGIS_SVC_RE = re.compile(
    r"webgis\.abdac\.it/server/rest/services/(?:[^/]+/)?([^/?'\"\s]+)/(?:MapServer|FeatureServer)(?:/(\d+))?",
    re.I,
)
_LAYER_PARAM_RE = re.compile(r"\blayer=['\"]?(\d+)['\"]?", re.I)
_DATE_SUFFIX_RE = re.compile(r"[_-]?\d{2}[_-]\d{2}[_-]\d{4}$|[_-]?\d{8}$")


def _clean_service_name(raw_service: str) -> str:
    """Turn 'PAI_Abruzzo_Sangro_05_11_2025' into 'PAI Abruzzo Sangro'."""
    cleaned = _DATE_SUFFIX_RE.sub("", raw_service).strip("_- ")
    cleaned = re.sub(r"[_]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def suggest_layer_name(current_name: str, source_uri: str) -> Optional[str]:
    """Return a clearer layer name if the layer comes from AUBAC/MASE/AdE with a cryptic/generic title."""
    if not current_name or not source_uri:
        return None
    low_src = source_uri.lower()
    up_name = current_name.strip().upper()

    # 1. AUBAC ArcGIS REST services (FeatureServer /MapServer/<id> and arcgismapserver layer='<id>')
    m = _ARCGIS_SVC_RE.search(source_uri)
    if m:
        svc_raw, layer_id = m.group(1), m.group(2) or ""
        if not layer_id:
            m_lyr = _LAYER_PARAM_RE.search(source_uri)
            if m_lyr:
                layer_id = m_lyr.group(1)
        svc_clean = _clean_service_name(svc_raw)
        if not svc_clean:
            return None
        if svc_clean.lower() in current_name.lower() or current_name.lower().startswith("aubac"):
            return None
        hint = _AUBAC_LAYER_HINTS.get(layer_id, "")
        if hint and hint.lower() not in current_name.lower():
            return f"{svc_clean} ({hint}) — {current_name}"
        return f"{svc_clean} — {current_name}"

    # 2. MASE Geoportale Nazionale WFS/WMS cryptic layer names
    if "wms.pcn.minambiente.it" in low_src:
        if up_name in _MASE_LAYER_NAMES:
            return _MASE_LAYER_NAMES[up_name]
        m_pgra = re.match(r"^(IT[A-H]\d{4})_Estensione_(HPH|MPH|LPH)$", current_name.strip(), re.I)
        if m_pgra:
            dist, code = m_pgra.group(1).upper(), m_pgra.group(2).upper()
            return f"MASE PGRA {dist} — {LEGEND_LABEL_MAP.get(code, code)}"
        m_risk = re.match(r"^(IT[A-H]\d{4})_Classi_di_Rischio_Alluvioni$", current_name.strip(), re.I)
        if m_risk:
            return f"MASE PGRA {m_risk.group(1).upper()} — Classi di Rischio Alluvioni"

    # 3. Agenzia delle Entrate Catasto INSPIRE WFS/WMS
    if "agenziaentrate.gov.it" in low_src:
        if up_name in _ADE_LAYER_NAMES:
            return _ADE_LAYER_NAMES[up_name]

    return None


def expand_legend_label(label: str) -> Optional[str]:
    """Return an expanded Italian legend label if `label` is a bare PAI/PGRA/Natura2000 code."""
    if not label:
        return None
    key = label.strip().upper()
    expanded = LEGEND_LABEL_MAP.get(key)
    if expanded and expanded != label.strip():
        return expanded
    return None


def format_layer(layer, iface=None) -> bool:
    """Apply readable name and expanded legend labels to a QGIS map layer.

    Returns True if any change was made.
    """
    changed = False

    # 1. Layer name
    try:
        new_name = suggest_layer_name(layer.name(), layer.source())
        if new_name:
            layer.setName(new_name)
            changed = True
    except Exception:
        pass

    # 2. Categorized vector renderer legend labels
    try:
        renderer = layer.renderer() if hasattr(layer, "renderer") else None
        if renderer is not None and hasattr(renderer, "categories") and hasattr(renderer, "updateCategoryLabel"):
            categories = renderer.categories()
            legend_changed = False
            for idx, cat in enumerate(categories):
                new_label = expand_legend_label(cat.label())
                if new_label is None and cat.value() is not None:
                    if not (cat.label() or "").strip():
                        new_label = expand_legend_label(str(cat.value()))
                if new_label:
                    renderer.updateCategoryLabel(idx, new_label)
                    legend_changed = True
            if legend_changed:
                changed = True
                if hasattr(layer, "triggerRepaint"):
                    layer.triggerRepaint()
                if iface is not None and iface.layerTreeView() is not None:
                    iface.layerTreeView().refreshLayerSymbology(layer.id())
    except Exception:
        pass

    return changed


def format_all_project_layers(iface) -> int:
    """Format all currently loaded layers in the active QGIS project."""
    from qgis.core import QgsProject

    updated = 0
    for layer in QgsProject.instance().mapLayers().values():
        if format_layer(layer, iface=iface):
            updated += 1
    return updated
