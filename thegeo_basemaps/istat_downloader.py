"""Official ISTAT Administrative Boundaries downloader (QGIS cache, TLS/redirect/ZIP hardened)."""

from __future__ import annotations

import json
import os
import shutil
import ssl
import stat
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

ALLOWED_ISTAT_HOSTS = frozenset({"www.istat.it", "istat.it"})
MAX_DOWNLOAD_BYTES = 250 * 1024 * 1024  # 250 MB safety cap
MAX_EXTRACTED_BYTES = 800 * 1024 * 1024  # 800 MB uncompressed zip-bomb guard
MAX_ZIP_FILES = 200
ALLOWED_SHP_EXTENSIONS = frozenset(
    {".shp", ".dbf", ".shx", ".prj", ".cpg", ".sbn", ".sbx", ".qpj", ".xml", ".txt"}
)


@dataclass(frozen=True)
class IstatDataset:
    key: str
    year: int
    generalized: bool
    label: str
    filename: str
    url: str
    size_mb: int


@dataclass(frozen=True)
class IstatFilter:
    cod_reg: Optional[int] = None
    reg_name: str = ""
    cod_uts: Optional[int] = None
    prov_name: str = ""
    pro_com: Optional[int] = None
    com_name: str = ""
    include_reg: bool = True
    include_prov: bool = True
    include_com: bool = True

    @property
    def is_filtered(self) -> bool:
        return any(x is not None for x in (self.cod_reg, self.cod_uts, self.pro_com))

    def group_suffix(self) -> str:
        if self.pro_com is not None and self.com_name:
            return f" — {self.com_name}"
        if self.cod_uts is not None and self.prov_name:
            return f" — Prov. {self.prov_name}"
        if self.cod_reg is not None and self.reg_name:
            return f" — {self.reg_name}"
        return ""


ISTAT_DATASETS: Tuple[IstatDataset, ...] = (
    IstatDataset(
        key="2026_non_gen",
        year=2026,
        generalized=False,
        label="2026 — Non generalizzati (~94 MB)",
        filename="Limiti01012026.zip",
        url="https://www.istat.it/storage/cartografia/confini_amministrativi/non_generalizzati/2026/Limiti01012026.zip",
        size_mb=94,
    ),
    IstatDataset(
        key="2025_non_gen",
        year=2025,
        generalized=False,
        label="2025 — Non generalizzati (~95 MB)",
        filename="Limiti01012025.zip",
        url="https://www.istat.it/storage/cartografia/confini_amministrativi/non_generalizzati/2025/Limiti01012025.zip",
        size_mb=95,
    ),
    IstatDataset(
        key="2024_non_gen",
        year=2024,
        generalized=False,
        label="2024 — Non generalizzati (~86 MB)",
        filename="Limiti01012024.zip",
        url="https://www.istat.it/storage/cartografia/confini_amministrativi/non_generalizzati/2024/Limiti01012024.zip",
        size_mb=86,
    ),
    IstatDataset(
        key="2023_non_gen",
        year=2023,
        generalized=False,
        label="2023 — Non generalizzati (~86 MB)",
        filename="Limiti01012023.zip",
        url="https://www.istat.it/storage/cartografia/confini_amministrativi/non_generalizzati/2023/Limiti01012023.zip",
        size_mb=86,
    ),
    IstatDataset(
        key="2022_non_gen",
        year=2022,
        generalized=False,
        label="2022 — Non generalizzati (~86 MB)",
        filename="Limiti01012022.zip",
        url="https://www.istat.it/storage/cartografia/confini_amministrativi/non_generalizzati/2022/Limiti01012022.zip",
        size_mb=86,
    ),
)

_LAYER_ORDER = (
    ("ripgeo", 0, "Ripartizioni Geografiche"),
    ("reg", 1, "Regioni"),
    ("prov", 2, "Province / Città Metropolitane"),
    ("com", 3, "Comuni"),
)


class DownloadCancelledError(Exception):
    """Raised when the user cancels an in-progress download."""


class SecurityValidationError(ValueError):
    """Raised when a URL, redirect, or ZIP archive violates security checks."""


def validate_istat_url(url: str) -> str:
    """Strictly enforce HTTPS and official istat.it host allowlist."""
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme.lower() != "https":
        raise SecurityValidationError(f"Schema URL non consentito (richiesto HTTPS): {parsed.scheme}")
    host = (parsed.hostname or "").lower()
    if host not in ALLOWED_ISTAT_HOSTS:
        raise SecurityValidationError(f"Host non autorizzato per il download ISTAT: {host}")
    return url


class _SafeIstatRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Allow HTTP redirects only if the target URL stays on HTTPS + allowed ISTAT hosts."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        resolved = urllib.parse.urljoin(req.full_url, newurl)
        validate_istat_url(resolved)
        return super().redirect_request(req, fp, code, msg, headers, resolved)


def _create_tls_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    if hasattr(ssl, "TLSVersion"):
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    return ctx


def get_istat_cache_dir() -> str:
    """Return the dedicated QGIS profile cache directory for ISTAT datasets."""
    try:
        from qgis.core import QgsApplication

        settings_dir = QgsApplication.qgisSettingsDirPath()
        if settings_dir:
            cache_dir = os.path.join(settings_dir, "cache", "thegeo_basemaps", "istat")
            os.makedirs(cache_dir, exist_ok=True)
            return cache_dir
    except Exception:
        pass

    try:
        from qgis.PyQt.QtCore import QStandardPaths

        loc_enum = (
            QStandardPaths.StandardLocation.CacheLocation
            if hasattr(QStandardPaths, "StandardLocation")
            else QStandardPaths.CacheLocation
        )
        base = QStandardPaths.writableLocation(loc_enum)
        if base:
            cache_dir = os.path.join(base, "thegeo_basemaps", "istat")
            os.makedirs(cache_dir, exist_ok=True)
            return cache_dir
    except Exception:
        pass

    cache_dir = os.path.join(tempfile.gettempdir(), "thegeo_basemaps_cache", "istat")
    os.makedirs(cache_dir, exist_ok=True)
    return cache_dir


def is_dataset_cached(dataset: IstatDataset, cache_root: Optional[str] = None) -> bool:
    """Return True if the dataset ZIP is already present and valid in the QGIS cache."""
    base = cache_root or get_istat_cache_dir()
    zip_path = os.path.join(base, str(dataset.year), os.path.basename(dataset.filename))
    return os.path.isfile(zip_path) and zipfile.is_zipfile(zip_path)


def get_cache_size_bytes(cache_dir: Optional[str] = None) -> int:
    """Return total bytes stored inside the ISTAT cache directory."""
    base = cache_dir or get_istat_cache_dir()
    if not os.path.isdir(base):
        return 0
    total = 0
    for root, _dirs, files in os.walk(base):
        for fname in files:
            fpath = os.path.join(root, fname)
            try:
                if not os.path.islink(fpath):
                    total += os.path.getsize(fpath)
            except OSError:
                pass
    return total


def clear_istat_cache(cache_dir: Optional[str] = None) -> int:
    """Safely remove all cached ISTAT archives and extracted shapefiles. Returns bytes freed."""
    base = os.path.abspath(cache_dir or get_istat_cache_dir())
    if os.path.basename(base) != "istat":
        raise SecurityValidationError("Percorso cache non valido.")
    freed = get_cache_size_bytes(base)
    if os.path.isdir(base):
        for entry in os.listdir(base):
            target = os.path.abspath(os.path.join(base, entry))
            if os.path.commonpath([base, target]) != base:
                continue
            if os.path.isdir(target) and not os.path.islink(target):
                shutil.rmtree(target, ignore_errors=True)
            else:
                try:
                    os.remove(target)
                except OSError:
                    pass
    return freed


def load_istat_index(plugin_dir: str) -> Dict[str, list]:
    """Load the bundled Italian administrative hierarchy (Regioni, Province, Comuni)."""
    candidates = [
        os.path.join(plugin_dir, "data", "istat_index.json"),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "istat_index.json"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as fh:
                return json.load(fh)
    return {"r": [], "p": [], "c": []}


_STYLE_BY_KIND: Dict[str, str] = {
    "com": "comuni_istat.qml",
    "prov": "provincie_istat.qml",
    "reg": "regioni_istat.qml",
    "ripgeo": "ripartizioni_istat.qml",
}


def resolve_istat_style_path(layer_kind: Optional[str], plugin_dir: str) -> Optional[str]:
    """Return the path to the bundled QML style for 'com', 'prov', 'reg', or 'ripgeo' if present."""
    fname = _STYLE_BY_KIND.get(layer_kind or "")
    if not fname:
        return None
    candidates = [
        os.path.join(plugin_dir, "data", "styles", fname),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "styles", fname),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def classify_istat_shapefile(shp_path: str) -> Optional[str]:
    """Classify an ISTAT shapefile path into 'com', 'prov', 'reg', or 'ripgeo'."""
    base = os.path.basename(shp_path).lower()
    for prefix, _, _ in _LAYER_ORDER:
        if base.startswith(prefix):
            return prefix
    return None


def _shp_sort_key(shp_path: str) -> Tuple[int, str]:
    base = os.path.basename(shp_path).lower()
    for prefix, rank, _ in _LAYER_ORDER:
        if base.startswith(prefix):
            return (rank, base)
    return (99, base)


def should_load_layer(layer_kind: Optional[str], flt: IstatFilter) -> bool:
    """Return True if this shapefile kind should be loaded according to user selection."""
    if layer_kind == "com":
        return flt.include_com
    if layer_kind == "prov":
        return flt.include_prov
    if layer_kind == "reg":
        return flt.include_reg
    if layer_kind == "ripgeo":
        return not flt.is_filtered and flt.include_reg and flt.include_prov and flt.include_com
    return False


def _validate_positive_id(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0 or value > 10_000_000:
        raise SecurityValidationError(f"Codice ISTAT non valido: {value!r}")
    return value


def build_subset_expression(layer_kind: Optional[str], flt: IstatFilter) -> str:
    """Build a strictly typed OGR/QGIS SQL subset expression for the ISTAT layer kind."""
    if layer_kind == "com":
        if flt.pro_com is not None:
            return f'"PRO_COM" = {_validate_positive_id(flt.pro_com)}'
        if flt.cod_uts is not None:
            return f'"COD_UTS" = {_validate_positive_id(flt.cod_uts)}'
        if flt.cod_reg is not None:
            return f'"COD_REG" = {_validate_positive_id(flt.cod_reg)}'
        return ""
    if layer_kind == "prov":
        if flt.cod_uts is not None:
            return f'"COD_UTS" = {_validate_positive_id(flt.cod_uts)}'
        if flt.cod_reg is not None:
            return f'"COD_REG" = {_validate_positive_id(flt.cod_reg)}'
        return ""
    if layer_kind == "reg":
        if flt.cod_reg is not None:
            return f'"COD_REG" = {_validate_positive_id(flt.cod_reg)}'
        return ""
    return ""


def friendly_istat_layer_name(
    shp_path: str,
    year: int,
    generalized: bool = False,
    flt: Optional[IstatFilter] = None,
) -> str:
    """Return a clean Italian QGIS layer name for an extracted ISTAT shapefile."""
    kind = classify_istat_shapefile(shp_path)
    if flt is not None:
        if kind == "com":
            if flt.pro_com is not None and flt.com_name:
                return f"Comune di {flt.com_name} (ISTAT {year})"
            if flt.cod_uts is not None and flt.prov_name:
                return f"Comuni prov. {flt.prov_name} (ISTAT {year})"
            if flt.cod_reg is not None and flt.reg_name:
                return f"Comuni {flt.reg_name} (ISTAT {year})"
            return f"Comuni Italia (ISTAT {year})"
        if kind == "prov":
            if flt.cod_uts is not None and flt.prov_name:
                return f"Provincia {flt.prov_name} (ISTAT {year})"
            if flt.cod_reg is not None and flt.reg_name:
                return f"Province {flt.reg_name} (ISTAT {year})"
            return f"Province / CM Italia (ISTAT {year})"
        if kind == "reg":
            if flt.cod_reg is not None and flt.reg_name:
                return f"Regione {flt.reg_name} (ISTAT {year})"
            return f"Regioni Italia (ISTAT {year})"

    base = os.path.basename(shp_path)
    low = base.lower()
    suffix = " (gen.)" if generalized else ""
    for prefix, _, label in _LAYER_ORDER:
        if low.startswith(prefix):
            return f"{label} ISTAT {year}{suffix}"
    stem = os.path.splitext(base)[0]
    return f"{stem} (ISTAT {year})"


def _is_zip_symlink(member: zipfile.ZipInfo) -> bool:
    mode = member.external_attr >> 16
    return stat.S_ISLNK(mode)


def safe_extract_zip(zip_path: str, dest_dir: str) -> List[str]:
    """Safely extract only allowlisted shapefile members with zip-slip, symlink, and zip-bomb guards."""
    abs_dest = os.path.abspath(dest_dir)
    os.makedirs(abs_dest, exist_ok=True)
    shp_paths: List[str] = []

    with zipfile.ZipFile(zip_path, "r") as zf:
        members = zf.infolist()
        if len(members) > MAX_ZIP_FILES:
            raise SecurityValidationError(
                f"Archivio ZIP sospetto: contiene troppi elementi ({len(members)} > {MAX_ZIP_FILES})."
            )

        total_uncompressed = 0
        validated_members: List[Tuple[zipfile.ZipInfo, str]] = []

        for member in members:
            if _is_zip_symlink(member):
                raise SecurityValidationError(
                    f"Archivio ZIP rifiutato: contiene un collegamento simbolico ({member.filename})."
                )
            member_path = os.path.abspath(os.path.join(abs_dest, member.filename))
            if os.path.commonpath([abs_dest, member_path]) != abs_dest:
                raise SecurityValidationError(
                    f"Percorso non sicuro nell'archivio ZIP: {member.filename}"
                )
            if member.is_dir():
                continue
            if "__MACOSX" in member.filename or os.path.basename(member.filename).startswith("._"):
                continue

            ext = os.path.splitext(member.filename)[1].lower()
            if ext not in ALLOWED_SHP_EXTENSIONS:
                continue

            total_uncompressed += max(0, member.file_size)
            if total_uncompressed > MAX_EXTRACTED_BYTES:
                raise SecurityValidationError(
                    "Archivio ZIP rifiutato: dimensione decompressa superiore al limite di sicurezza."
                )
            validated_members.append((member, member_path))

        # Stream extraction member-by-member to enforce actual written byte cap
        written_total = 0
        for member, target_path in validated_members:
            os.makedirs(os.path.dirname(target_path), exist_ok=True)
            with zf.open(member, "r") as src, open(target_path, "wb") as dst:
                while True:
                    chunk = src.read(64 * 1024)
                    if not chunk:
                        break
                    written_total += len(chunk)
                    if written_total > MAX_EXTRACTED_BYTES:
                        raise SecurityValidationError(
                            "Estrazione interrotta: superato il limite massimo di dimensione."
                        )
                    dst.write(chunk)
            if target_path.lower().endswith(".shp"):
                shp_paths.append(target_path)

    shp_paths.sort(key=_shp_sort_key)
    return shp_paths


def find_existing_shapefiles(zip_path: str, dest_dir: str) -> List[str]:
    """Check if all shapefiles listed in zip_path are already extracted in dest_dir."""
    if not os.path.isfile(zip_path):
        return []
    abs_dest = os.path.abspath(dest_dir)
    found: List[str] = []
    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            for member in zf.infolist():
                if not member.is_dir() and member.filename.lower().endswith(".shp"):
                    if "__MACOSX" in member.filename or os.path.basename(member.filename).startswith("._"):
                        continue
                    candidate = os.path.abspath(os.path.join(abs_dest, member.filename))
                    if os.path.commonpath([abs_dest, candidate]) != abs_dest:
                        return []
                    if not os.path.isfile(candidate):
                        return []
                    found.append(candidate)
    except zipfile.BadZipFile:
        return []
    found.sort(key=_shp_sort_key)
    return found


def download_istat_dataset(
    dataset: IstatDataset,
    cache_root: Optional[str] = None,
    extract: bool = True,
    reuse_existing: bool = True,
    progress_cb: Optional[Callable[[int, int], None]] = None,
    status_cb: Optional[Callable[[str], None]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
    timeout: int = 60,
) -> Tuple[str, List[str]]:
    """Download an ISTAT ZIP into a dedicated per-year cache folder and safely extract shapefiles."""
    validate_istat_url(dataset.url)

    base_cache = cache_root or get_istat_cache_dir()
    dest_dir = os.path.join(base_cache, str(dataset.year))
    os.makedirs(dest_dir, exist_ok=True)
    zip_path = os.path.join(dest_dir, os.path.basename(dataset.filename))
    part_path = zip_path + ".part"

    if reuse_existing and os.path.isfile(zip_path) and zipfile.is_zipfile(zip_path):
        if status_cb:
            status_cb(f"Dati ISTAT {dataset.year} già in cache, caricamento rapido...")
        if extract:
            existing_shps = find_existing_shapefiles(zip_path, dest_dir)
            if existing_shps:
                return zip_path, existing_shps
            if status_cb:
                status_cb("Estrazione dalla cache locale...")
            return zip_path, safe_extract_zip(zip_path, dest_dir)
        return zip_path, []

    if status_cb:
        status_cb(f"Connessione HTTPS a istat.it ({dataset.filename})...")

    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=_create_tls_context()),
        _SafeIstatRedirectHandler(),
    )
    req = urllib.request.Request(
        dataset.url,
        headers={
            "User-Agent": "QGIS-TheGeoBasemaps/1.0 (+https://github.com/AntonioDiSipio/thegeo_basemaps)"
        },
    )

    try:
        with opener.open(req, timeout=timeout) as resp:
            validate_istat_url(resp.geturl())
            content_length = resp.headers.get("Content-Length")
            total_bytes = int(content_length) if content_length and content_length.isdigit() else 0
            if total_bytes > MAX_DOWNLOAD_BYTES:
                raise SecurityValidationError(
                    f"File remoto troppo grande ({total_bytes} byte > limite di sicurezza)."
                )
            downloaded = 0
            chunk_size = 64 * 1024

            with open(part_path, "wb") as fh:
                while True:
                    if cancel_check and cancel_check():
                        raise DownloadCancelledError("Download annullato dall'utente.")
                    chunk = resp.read(chunk_size)
                    if not chunk:
                        break
                    downloaded += len(chunk)
                    if downloaded > MAX_DOWNLOAD_BYTES:
                        raise SecurityValidationError(
                            "Download interrotto: superato il limite massimo di dimensione."
                        )
                    fh.write(chunk)
                    if progress_cb:
                        progress_cb(downloaded, total_bytes)

        os.replace(part_path, zip_path)
    except Exception:
        if os.path.exists(part_path):
            try:
                os.remove(part_path)
            except OSError:
                pass
        raise

    shp_paths: List[str] = []
    if extract:
        if cancel_check and cancel_check():
            raise DownloadCancelledError("Operazione annullata dall'utente.")
        if status_cb:
            status_cb("Estrazione sicura nella cache...")
        shp_paths = safe_extract_zip(zip_path, dest_dir)

    return zip_path, shp_paths


try:
    from qgis.PyQt.QtCore import QThread, pyqtSignal

    class IstatDownloadWorker(QThread):
        """Background Qt worker to download & extract ISTAT ZIPs into QGIS cache."""

        progress = pyqtSignal(int, int)
        status = pyqtSignal(str)
        finished_ok = pyqtSignal(str, list)
        failed = pyqtSignal(str)
        cancelled = pyqtSignal()

        def __init__(
            self,
            dataset: IstatDataset,
            cache_root: Optional[str] = None,
            extract: bool = True,
            parent=None,
        ):
            super().__init__(parent)
            self.dataset = dataset
            self.cache_root = cache_root
            self.extract = extract
            self._cancel_requested = False

        def request_cancel(self) -> None:
            self._cancel_requested = True

        def run(self) -> None:
            try:
                zip_path, shp_paths = download_istat_dataset(
                    self.dataset,
                    cache_root=self.cache_root,
                    extract=self.extract,
                    reuse_existing=True,
                    progress_cb=lambda d, t: self.progress.emit(d, t),
                    status_cb=lambda msg: self.status.emit(msg),
                    cancel_check=lambda: self._cancel_requested,
                )
                self.finished_ok.emit(zip_path, shp_paths)
            except DownloadCancelledError:
                self.cancelled.emit()
            except SecurityValidationError as exc:
                self.failed.emit(f"Controllo di sicurezza fallito: {exc}")
            except urllib.error.HTTPError as exc:
                self.failed.emit(f"Errore HTTP {exc.code} durante il download da ISTAT: {exc.reason}")
            except urllib.error.URLError as exc:
                self.failed.emit(f"Errore di rete durante la connessione a istat.it: {exc.reason}")
            except zipfile.BadZipFile:
                self.failed.emit("L'archivio scaricato sembra corrotto o incompleto (BadZipFile).")
            except Exception as exc:
                self.failed.emit(f"Errore durante il download/estrazione ISTAT: {exc}")

except ImportError:
    IstatDownloadWorker = None
