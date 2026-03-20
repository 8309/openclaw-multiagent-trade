from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
import csv
import io
import json
from pathlib import Path
import shutil
from urllib import error, request
import zipfile


ALLOWED_SYMBOLS = {"BTCUSDT", "ETHUSDT"}
DATASET_MANIFEST_ID = "binance-historical-dataset-manifest/v1"
NORMALIZED_EVENTS_CONTRACT_ID = "perp-event-stream/v1"


def default_repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"invalid date, expected YYYY-MM-DD: {value}") from exc


def _allowed_symbol(symbol: str) -> str:
    normalized = symbol.upper()
    if normalized not in ALLOWED_SYMBOLS:
        raise ValueError(f"unsupported Phase 3 symbol: {symbol}")
    return normalized


def _dataset_id(symbol: str, start: date, end: date) -> str:
    return f"{symbol.lower()}-{start.isoformat()}-to-{end.isoformat()}"


def _datasets_root(repo_root: Path) -> Path:
    return repo_root / "services" / "binance-historical-adapter" / "datasets"


def _prepare_output_root(dataset_root: Path, *, replace: bool) -> None:
    if dataset_root.exists():
        if not dataset_root.is_dir():
            raise ValueError(f"dataset root already exists and is not a directory: {dataset_root}")
        if any(dataset_root.iterdir()):
            if not replace:
                raise ValueError(
                    f"dataset root already exists and is not empty: {dataset_root}; pass --replace to overwrite"
                )
            shutil.rmtree(dataset_root)
    dataset_root.mkdir(parents=True, exist_ok=True)


def _date_range(start: date, end: date) -> list[date]:
    if end < start:
        raise ValueError("end date must be on or after start date")
    cursor = start
    days: list[date] = []
    while cursor <= end:
        days.append(cursor)
        cursor += timedelta(days=1)
    return days


def _relative(repo_root: Path, path: Path) -> str:
    return str(path.resolve().relative_to(repo_root.resolve()))


def _download_bytes(url: str) -> bytes:
    try:
        with request.urlopen(url) as response:
            return response.read()
    except error.HTTPError as exc:
        if exc.code == 404:
            raise ValueError(f"incomplete historical dataset coverage: {url}") from exc
        raise ValueError(f"unable to download {url}: HTTP {exc.code}") from exc
    except error.URLError as exc:
        if isinstance(exc.reason, FileNotFoundError):
            raise ValueError(f"incomplete historical dataset coverage: {url}") from exc
        raise ValueError(f"unable to download {url}: {exc.reason}") from exc


def _iso_from_ms(value: str) -> str:
    try:
        milliseconds = int(value)
    except ValueError as exc:
        raise ValueError(f"invalid aggTrade timestamp: {value}") from exc
    return datetime.fromtimestamp(milliseconds / 1000, tz=UTC).isoformat()


def _normalize_archive(
    archive_bytes: bytes,
    *,
    symbol: str,
    raw_zip_path: Path,
    normalized_file,
) -> int:
    event_count = 0
    raw_zip_path.write_bytes(archive_bytes)
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
        names = archive.namelist()
        if len(names) != 1:
            raise ValueError(f"expected one CSV file in archive: {raw_zip_path.name}")
        with archive.open(names[0], "r") as csv_file:
            wrapper = io.TextIOWrapper(csv_file, encoding="utf-8")
            reader = csv.reader(wrapper)
            for row in reader:
                if not row:
                    continue
                if row[0].lower() == "agg_trade_id":
                    continue
                if len(row) < 7:
                    raise ValueError(f"aggTrade row has too few columns in {raw_zip_path.name}")
                payload = {
                    "ts": _iso_from_ms(row[5]),
                    "symbol": symbol,
                    "event": "trade",
                    "price": float(row[1]),
                    "size": float(row[2]),
                    "agg_trade_id": int(row[0]),
                    "first_trade_id": int(row[3]),
                    "last_trade_id": int(row[4]),
                    "buyer_maker": row[6].lower() == "true",
                }
                normalized_file.write(json.dumps(payload) + "\n")
                event_count += 1
    return event_count


def sync_public_aggtrades(
    *,
    repo_root: Path,
    symbol: str,
    start_date: str,
    end_date: str,
    base_url: str,
    replace: bool,
) -> dict[str, object]:
    repo_root = repo_root.resolve()
    symbol = _allowed_symbol(symbol)
    start = _parse_date(start_date)
    end = _parse_date(end_date)
    dataset_id = _dataset_id(symbol, start, end)
    dataset_root = _datasets_root(repo_root) / dataset_id
    _prepare_output_root(dataset_root, replace=replace)

    raw_root = dataset_root / "raw"
    normalized_root = dataset_root / "normalized"
    raw_root.mkdir(parents=True, exist_ok=True)
    normalized_root.mkdir(parents=True, exist_ok=True)
    normalized_events_path = normalized_root / "events.jsonl"

    raw_files: list[str] = []
    event_count = 0
    base = base_url.rstrip("/")
    days = _date_range(start, end)
    with normalized_events_path.open("w", encoding="utf-8") as normalized_file:
        for current_day in days:
            filename = f"{symbol}-aggTrades-{current_day.isoformat()}.zip"
            url = f"{base}/{symbol}/{filename}"
            raw_zip_path = raw_root / filename
            archive_bytes = _download_bytes(url)
            event_count += _normalize_archive(
                archive_bytes,
                symbol=symbol,
                raw_zip_path=raw_zip_path,
                normalized_file=normalized_file,
            )
            raw_files.append(_relative(repo_root, raw_zip_path))

    dataset_manifest_path = dataset_root / "dataset-manifest.json"
    manifest = {
        "contractId": DATASET_MANIFEST_ID,
        "dataset_id": dataset_id,
        "source": "binance-public-archive",
        "symbol": symbol,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "raw_files": raw_files,
        "normalized_events_contract": NORMALIZED_EVENTS_CONTRACT_ID,
        "normalized_events_path": _relative(repo_root, normalized_events_path),
        "event_count": event_count,
    }
    dataset_manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    return {
        "ok": True,
        "datasetId": dataset_id,
        "datasetRoot": str(dataset_root),
        "datasetManifestPath": str(dataset_manifest_path),
        "normalizedEventsPath": str(normalized_events_path),
        "eventCount": event_count,
    }
