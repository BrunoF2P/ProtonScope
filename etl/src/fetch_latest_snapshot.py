import json
import os
import re
import shutil
import tarfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen


NAME_RE = re.compile(r"reports_([a-z]{3})(\d{1,2})_(\d{4})\.tar\.gz$")
MONTHS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


@dataclass
class ArchiveEntry:
    name: str
    download_url: str
    archive_date: date


PROTONDB_REPO = os.getenv("PROTONDB_REPO", "BrunoF2P/protondb-data")
PROTONDB_BRANCH = os.getenv("PROTONDB_BRANCH", "master")
PROTONDB_REPORTS_DIR = os.getenv("PROTONDB_REPORTS_DIR", "reports")
REPORT_ARCHIVE_NAME = os.getenv("REPORT_ARCHIVE_NAME")
WORKSPACE_ROOT = Path("/workspace") if Path("/workspace").exists() else Path(__file__).resolve().parents[2]
RAW_DOWNLOAD_DIR = Path(os.getenv("RAW_DOWNLOAD_DIR", str(WORKSPACE_ROOT / "data/raw/archives")))
RAW_EXTRACT_DIR = Path(os.getenv("RAW_EXTRACT_DIR", str(WORKSPACE_ROOT / "data/raw/extracted")))
RAW_JSON_PATH = Path(os.getenv("RAW_JSON_PATH", str(WORKSPACE_ROOT / "data/raw/latest/reports_piiremoved.json")))
SOURCE_METADATA_PATH = Path(
    os.getenv("SOURCE_METADATA_PATH", str(WORKSPACE_ROOT / "data/raw/latest/source_metadata.json"))
)


def github_get_json(url: str) -> object:
    headers = {"User-Agent": "reports-etl"}
    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = Request(url, headers=headers)
    with urlopen(req, timeout=60) as resp:
        return json.load(resp)


def parse_archive_entry(item: dict) -> ArchiveEntry | None:
    name = item.get("name", "")
    match = NAME_RE.match(name)
    if not match:
        return None

    mon = match.group(1)
    day = int(match.group(2))
    year = int(match.group(3))
    archive_date = date(year, MONTHS[mon], day)

    download_url = item.get("download_url")
    if not download_url:
        return None

    return ArchiveEntry(name=name, download_url=download_url, archive_date=archive_date)


def select_archive(entries: list[ArchiveEntry]) -> ArchiveEntry:
    if REPORT_ARCHIVE_NAME:
        for entry in entries:
            if entry.name == REPORT_ARCHIVE_NAME:
                return entry
        raise ValueError(f"REPORT_ARCHIVE_NAME nao encontrado: {REPORT_ARCHIVE_NAME}")

    return max(entries, key=lambda x: x.archive_date)


def download_file(url: str, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)

    headers = {"User-Agent": "reports-etl"}
    req = Request(url, headers=headers)
    with urlopen(req, timeout=120) as resp, target.open("wb") as out:
        shutil.copyfileobj(resp, out)


def safe_extract_tar_gz(archive_path: Path, extract_dir: Path) -> None:
    extract_dir.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive_path, "r:gz") as tar:
        for member in tar.getmembers():
            member_path = (extract_dir / member.name).resolve()
            if not str(member_path).startswith(str(extract_dir.resolve())):
                raise ValueError(f"Entrada insegura no tar: {member.name}")
        tar.extractall(extract_dir)


def find_report_json(root: Path) -> Path:
    candidates = list(root.rglob("*.json"))
    if not candidates:
        raise FileNotFoundError(f"Nenhum JSON encontrado em {root}")

    preferred = [p for p in candidates if p.name == "reports_piiremoved.json"]
    if preferred:
        return preferred[0]

    return max(candidates, key=lambda p: p.stat().st_size)


def main() -> None:
    api_url = (
        f"https://api.github.com/repos/{PROTONDB_REPO}/contents/{PROTONDB_REPORTS_DIR}?ref={PROTONDB_BRANCH}"
    )
    data = github_get_json(api_url)
    if not isinstance(data, list):
        raise RuntimeError("Resposta inesperada da API do GitHub")

    entries = [e for item in data if isinstance(item, dict) for e in [parse_archive_entry(item)] if e]
    if not entries:
        raise RuntimeError("Nenhum arquivo de reports encontrado no repositorio")

    selected = select_archive(entries)

    archive_path = RAW_DOWNLOAD_DIR / selected.name
    extract_path = RAW_EXTRACT_DIR / selected.name.removesuffix(".tar.gz")

    print(f"Selecionado: {selected.name} ({selected.archive_date.isoformat()})")
    print(f"Download: {selected.download_url}")

    if not archive_path.exists():
        download_file(selected.download_url, archive_path)
        print(f"Baixado: {archive_path}")
    else:
        print(f"Reutilizando arquivo existente: {archive_path}")

    if extract_path.exists():
        shutil.rmtree(extract_path)
    safe_extract_tar_gz(archive_path, extract_path)

    source_json = find_report_json(extract_path)

    RAW_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_json, RAW_JSON_PATH)

    metadata = {
        "repo": PROTONDB_REPO,
        "branch": PROTONDB_BRANCH,
        "reports_dir": PROTONDB_REPORTS_DIR,
        "selected_archive": selected.name,
        "selected_archive_date": selected.archive_date.isoformat(),
        "download_url": selected.download_url,
        "source_json": str(source_json),
        "materialized_json": str(RAW_JSON_PATH),
    }

    SOURCE_METADATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    SOURCE_METADATA_PATH.write_text(json.dumps(metadata, ensure_ascii=True, indent=2) + "\n", encoding="utf-8")

    print(f"JSON pronto em: {RAW_JSON_PATH}")
    print(f"Metadata em: {SOURCE_METADATA_PATH}")


if __name__ == "__main__":
    main()
