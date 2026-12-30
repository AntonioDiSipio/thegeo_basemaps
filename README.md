<div align="center">

<img src="thegeo_basemaps/icon.svg" width="72" height="72" alt="TheGeo Basemaps"/>

# TheGeo Basemaps

**Plugin QGIS e cataloghi XML pronti all'uso per le principali basi cartografiche italiane (WMS, WFS, ArcGIS REST).**

<p>
  <img src="https://img.shields.io/badge/QGIS-3.x%20%7C%204.x-589632?style=for-the-badge&logo=qgis&logoColor=white" alt="QGIS 3.x / 4.x"/>
  <img src="https://img.shields.io/badge/Connessioni-326-0D47A1?style=for-the-badge" alt="326 Connessioni"/>
  <img src="https://img.shields.io/badge/WMS%20%2F%20WMTS-232-1565C0?style=for-the-badge" alt="WMS/WMTS"/>
  <img src="https://img.shields.io/badge/WFS-67-2E7D32?style=for-the-badge" alt="WFS"/>
  <img src="https://img.shields.io/badge/ArcGIS%20REST-27%2B-F57C00?style=for-the-badge" alt="ArcGIS REST"/>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Licenza-CC%20BY%204.0-455A64?style=for-the-badge&logo=creativecommons&logoColor=white" alt="Licenza CC BY 4.0"/></a>
</p>

<p>
  <a href="#-plugin-qgis-installazione-rapida">Plugin QGIS</a> •
  <a href="#-catalogo-file-xml">Catalogo XML</a> •
  <a href="#-importazione-manuale-in-qgis">Importazione manuale</a> •
  <a href="#-fonti-e-contenuti">Fonti</a> •
  <a href="#-consigli-duso">Consigli d'uso</a> •
  <a href="#-licenza-e-disclaimer">Licenza</a>
</p>

</div>

---

## 🧩 Plugin QGIS (installazione rapida)

Installa il plugin **TheGeo Basemaps** direttamente in QGIS per importare o rimuovere tutti i cataloghi (WMS, WFS, ArcGIS REST) da un'unica finestra grafica, con aggiornamento immediato del pannello Browser:

<div align="center">
  <a href="https://raw.githubusercontent.com/AntonioDiSipio/thegeo_basemaps/main/thegeo_basemaps.zip">
    <img src="https://img.shields.io/badge/Scarica%20Plugin%20QGIS-thegeo__basemaps.zip%20(v1.0.1)-589632?style=for-the-badge&logo=qgis&logoColor=white" alt="Scarica Plugin QGIS"/>
  </a>
</div>

<br>

1. Scarica [`thegeo_basemaps.zip`](https://raw.githubusercontent.com/AntonioDiSipio/thegeo_basemaps/main/thegeo_basemaps.zip).
2. In QGIS vai su **Plugin → Gestisci e installa plugin... → Installa da ZIP**.
3. Seleziona `thegeo_basemaps.zip` e clicca **Installa plugin**.
4. Dalla toolbar (o da **Web → TheGeo Basemaps**):
   - **Catalogo Servizi (ricerca e categorie)**: cerca istantaneamente per parola chiave (`ortofoto`, `PAI`, `alluvioni`, `catasto`, `valanghe`, `Natura 2000`), filtra per fonte/protocollo, esplora l'albero per categoria tematica e importa in QGIS **solo i servizi selezionati** (così il menu di QGIS resta ordinato e veloce).
   - **Dati ISTAT — Confini Amministrativi non generalizzati (2022–2026)**: menu a tendina a cascata per scegliere **Anno**, **Regione** (*Tutte le regioni* o singola), **Provincia / CM** (*Tutte le province* o singola) e **Comune** (*Tutti i comuni* o singolo), con download diretto nella **cache del profilo QGIS** (pulsante **Svuota cache** incluso), caricamento filtrato dei livelli selezionati (`Regioni`, `Province / CM`, `Comuni`), **stili QML multi-scala ed etichette applicati automaticamente** e zoom sull'area scelta.
   - **Scheda Elemento (Interroga mappa)**: clicca su qualsiasi punto della mappa per aprire una scheda HTML leggibile su layer **WMS, WFS e ArcGIS REST** (parser automatico `GetFeatureInfo` MapServer/Catasto, badge di pericolosità/aree protette `P1`–`P4`, `R1`–`R4`, `SIC/ZSC/ZPS`, superfici/perimetri formattati `m²`/`ha`, `m`/`km`, campi vuoti/tecnici nascondibili e pulsante **Copia scheda**).
   - **Nomi layer e legende automatiche**: rinomina automaticamente i layer AUBAC/MASE/AdE con il nome del piano (es. `PAI Abruzzo Sangro (PSDA Alluvioni) — Pericolosità`) ed espande le legende dei layer vettoriali.

> [!NOTE]
> Compatibile con **QGIS 3.16 – 3.40+** e **QGIS 4.x (Qt6)**. Per rigenerare lo ZIP dopo eventuali modifiche agli XML, esegui `python3 build_plugin.py`.

---

## 📦 Catalogo file XML

Tutti i file sono suddivisi per **fonte** e **protocollo**, ordinati alfabeticamente e validati per l'importazione diretta in **QGIS**.

| Fonte | Servizio | File XML | Connessioni | Download |
| :--- | :---: | :--- | :---: | :---: |
| 🏛️ **Agenzia delle Entrate** | ![WFS](https://img.shields.io/badge/WFS-2E7D32?style=flat-square&logo=qgis&logoColor=white) | [`agenzia_entrate_wfs.xml`](agenzia_entrate_wfs.xml) | **1** | [![Scarica](https://img.shields.io/badge/%E2%AC%87%20Scarica-263238?style=flat-square)](https://raw.githubusercontent.com/AntonioDiSipio/thegeo_basemaps/main/agenzia_entrate_wfs.xml) |
| 🏛️ **Agenzia delle Entrate** | ![WMS](https://img.shields.io/badge/WMS-1565C0?style=flat-square&logo=openstreetmap&logoColor=white) | [`agenzia_entrate_wms.xml`](agenzia_entrate_wms.xml) | **1** | [![Scarica](https://img.shields.io/badge/%E2%AC%87%20Scarica-263238?style=flat-square)](https://raw.githubusercontent.com/AntonioDiSipio/thegeo_basemaps/main/agenzia_entrate_wms.xml) |
| 🌊 **AUBAC** *(Appennino Centrale)* | ![ArcGIS REST](https://img.shields.io/badge/ArcGIS%20REST-F57C00?style=flat-square&logo=arcgis&logoColor=white) | [`aubac_arcgis_rest.xml`](aubac_arcgis_rest.xml) | **16+** | [![Scarica](https://img.shields.io/badge/%E2%AC%87%20Scarica-263238?style=flat-square)](https://raw.githubusercontent.com/AntonioDiSipio/thegeo_basemaps/main/aubac_arcgis_rest.xml) |
| 🌍 **MASE** *(Geoportale Nazionale)* | ![WFS](https://img.shields.io/badge/WFS-2E7D32?style=flat-square&logo=qgis&logoColor=white) | [`mase_wfs.xml`](mase_wfs.xml) | **66** | [![Scarica](https://img.shields.io/badge/%E2%AC%87%20Scarica-263238?style=flat-square)](https://raw.githubusercontent.com/AntonioDiSipio/thegeo_basemaps/main/mase_wfs.xml) |
| 🌍 **MASE** *(Geoportale Nazionale)* | ![WMS](https://img.shields.io/badge/WMS-1565C0?style=flat-square&logo=openstreetmap&logoColor=white) | [`mase_wms.xml`](mase_wms.xml) | **115** | [![Scarica](https://img.shields.io/badge/%E2%AC%87%20Scarica-263238?style=flat-square)](https://raw.githubusercontent.com/AntonioDiSipio/thegeo_basemaps/main/mase_wms.xml) |
| ⛰️ **Regione Abruzzo** *(Cartanet)* | ![ArcGIS REST](https://img.shields.io/badge/ArcGIS%20REST-F57C00?style=flat-square&logo=arcgis&logoColor=white) | [`regione_abruzzo_arcgis_rest.xml`](regione_abruzzo_arcgis_rest.xml) | **11+** | [![Scarica](https://img.shields.io/badge/%E2%AC%87%20Scarica-263238?style=flat-square)](https://raw.githubusercontent.com/AntonioDiSipio/thegeo_basemaps/main/regione_abruzzo_arcgis_rest.xml) |
| ⛰️ **Regione Abruzzo** *(Cartanet)* | ![WMS / WMTS](https://img.shields.io/badge/WMS%20%2F%20WMTS-1565C0?style=flat-square&logo=openstreetmap&logoColor=white) | [`regione_abruzzo_wms.xml`](regione_abruzzo_wms.xml) | **116** | [![Scarica](https://img.shields.io/badge/%E2%AC%87%20Scarica-263238?style=flat-square)](https://raw.githubusercontent.com/AntonioDiSipio/thegeo_basemaps/main/regione_abruzzo_wms.xml) |

### 📊 Dati ISTAT — Confini Amministrativi non generalizzati

Scaricabili direttamente dal **menu a tendina del plugin QGIS** (con estrazione e caricamento automatico dei layer) oppure tramite i link ufficiali ISTAT:

| Anno | Archivio non generalizzato *(alta precisione)* | Dimensione |
| :---: | :--- | :---: |
| **2026** | [`Limiti01012026.zip`](https://www.istat.it/storage/cartografia/confini_amministrativi/non_generalizzati/2026/Limiti01012026.zip) | ~94 MB |
| **2025** | [`Limiti01012025.zip`](https://www.istat.it/storage/cartografia/confini_amministrativi/non_generalizzati/2025/Limiti01012025.zip) | ~95 MB |
| **2024** | [`Limiti01012024.zip`](https://www.istat.it/storage/cartografia/confini_amministrativi/non_generalizzati/2024/Limiti01012024.zip) | ~86 MB |
| **2023** | [`Limiti01012023.zip`](https://www.istat.it/storage/cartografia/confini_amministrativi/non_generalizzati/2023/Limiti01012023.zip) | ~86 MB |
| **2022** | [`Limiti01012022.zip`](https://www.istat.it/storage/cartografia/confini_amministrativi/non_generalizzati/2022/Limiti01012022.zip) | ~86 MB |

---

## 🚀 Importazione manuale in QGIS

Se preferisci importare i singoli file XML senza usare il plugin, apri il pannello **Browser** di QGIS:

<details>
<summary><strong>🟢 WFS / OGC API - Features</strong> — <code>agenzia_entrate_wfs.xml</code>, <code>mase_wfs.xml</code></summary>

1. Nel pannello **Browser**, fai tasto destro su **WFS / OGC API - Features**.
2. Seleziona **Carica connessioni...** (*Load Connections...*).
3. Scegli `agenzia_entrate_wfs.xml` e/o `mase_wfs.xml`.
4. Clicca **Seleziona tutto** (oppure scegli solo i servizi desiderati) e premi **Importa**.

</details>

<details>
<summary><strong>🔵 WMS / WMTS</strong> — <code>agenzia_entrate_wms.xml</code>, <code>mase_wms.xml</code>, <code>regione_abruzzo_wms.xml</code></summary>

1. Nel pannello **Browser**, fai tasto destro su **WMS/WMTS**.
2. Seleziona **Carica connessioni...** (*Load Connections...*).
3. Scegli uno o più file WMS (`agenzia_entrate_wms.xml`, `mase_wms.xml`, `regione_abruzzo_wms.xml`).
4. Clicca **Seleziona tutto** e premi **Importa**.

</details>

<details>
<summary><strong>🟠 ArcGIS REST Servers</strong> — <code>aubac_arcgis_rest.xml</code>, <code>regione_abruzzo_arcgis_rest.xml</code></summary>

1. Nel pannello **Browser**, fai tasto destro su **ArcGIS REST Servers**.
2. Seleziona **Carica connessioni...** (*Load Connections...*).
3. Scegli `aubac_arcgis_rest.xml` e/o `regione_abruzzo_arcgis_rest.xml`, clicca **Seleziona tutto** e premi **Importa**.

</details>

---

## 🏛️ Fonti e contenuti

| Ente | Principali dataset inclusi |
| :--- | :--- |
| 🏛️ **Agenzia delle Entrate (AdE)** | Cartografia Catastale Nazionale conforme allo standard INSPIRE (fogli, particelle, fabbricati, strade, acque) in **WMS** e **WFS**. |
| 🌊 **AUBAC** *(Appennino Centrale)* | Catalogo completo **ArcGIS REST** (`523+` servizi e cartelle `PAI`, `Hosted`, `SENSORI`) + collegamenti diretti ai **PAI** aggiornati (`Abruzzo-Sangro`, `Lazio`, `Marche`, `Tevere`, `Tronto`, `Fiora`, `Liri-Garigliano`, `Ombrone`, `Marecchia-Conca`, `Distretto Frane`, `Distrettuale Idraulico`) e **PGRA**. |
| 🌍 **MASE** *(Geoportale Nazionale)* | Catalogo completo **WMS (115)** e **WFS (66)**: ortofoto storiche e recenti (1988–2012), IGM 25k/100k/250k, **PGRA 2021** (alluvioni), **PAI**, Rete Natura 2000, EUAP, Corine Land Cover, DTM, LiDAR regionali, limiti amministrativi ISTAT e carte geologiche. |
| ⛰️ **Regione Abruzzo** *(Cartanet)* | Catalogo completo **WMS (116)** + **ArcGIS REST (11 cartelle/catalogo)**: Geocatalogo Raster ERDAS (ortofoto, CTR, DTM), Piano Regionale Paesistico (1985/2004), Vincolo Idrogeologico, Protezione Civile (AIB 2005–2025, CLPV, Catasto Valanghe), Difesa del Suolo e Geologia, Agricoltura e Uso del Suolo, Rete Geodetica, DBTI e Sistema delle Conoscenze Condivise. |

---

## 💡 Consigli d'uso

> [!TIP]
> **Layer vuoti sul Geoportale Nazionale (MASE)?**
> - **Scala di visibilità**: molti servizi WMS (es. *Ortofoto 2012*, *IGM 25.000*) si attivano solo facendo zoom a scala dettagliata (es. `< 1:100.000` o `< 1:50.000`).
> - **Fuso UTM**: alcuni layer sono separati tra fuso **32** e fuso **33** (per l'Abruzzo e il Centro-Sud usa il fuso `33`).
> - **Filtri WFS**: i server MapServer del MASE non gestiscono correttamente i filtri SQL lato server di QGIS (*Costruttore di query*). Spunta *"Richiedi solo gli elementi che intersecano l'estensione della vista corrente"* ed esegui eventuali filtri lato client o dopo aver esportato i dati in GeoPackage.

---

## 📄 Licenza e Disclaimer

I file di configurazione XML, la documentazione e il plugin di questo repository sono distribuiti con licenza **Creative Commons Attribuzione 4.0 Internazionale ([CC BY 4.0](LICENSE))**.

Puoi condividere, copiare, ridistribuire e adattare il materiale con qualsiasi mezzo e per qualsiasi fine, **a condizione di citare la fonte** (Attribuzione):

> `Fonte: Antonio Di Sipio — TheGeo Basemaps (https://github.com/AntonioDiSipio/thegeo_basemaps) — Licenza CC BY 4.0`

I dati cartografici richiamati dai servizi restano di proprietà dei rispettivi enti erogatori e sono distribuiti secondo le rispettive licenze d'uso (IODL, Creative Commons, direttiva INSPIRE).

> [!CAUTION]
> **Disclaimer** — I file di configurazione e i collegamenti ai servizi esterni sono forniti **"così come sono" (*as is*)**, senza alcuna garanzia di disponibilità, continuità, esattezza o aggiornamento degli endpoint remoti. L'autore e i contributori non assumono alcuna responsabilità per eventuali interruzioni, modifiche dei servizi da parte degli enti erogatori o danni diretti o indiretti derivanti dall'utilizzo delle configurazioni. Per usi ufficiali, legali o amministrativi verificare sempre i dati direttamente presso gli enti competenti.
