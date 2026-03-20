from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import signal
import shutil
import time
from urllib import error as urllib_error
from urllib import parse, request
import uuid


CAPTURE_CONTRACT_ID = "binance-live-capture-session/v1"
NORMALIZED_EVENTS_CONTRACT_ID = "perp-event-stream/v1"
QUALITY_CONTRACT_ID = "binance-live-capture-quality/v1"
INCIDENT_CONTRACT_ID = "binance-live-capture-incident/v1"
GAP_CONTRACT_ID = "binance-live-capture-gap/v1"
ROTATION_GAP_THRESHOLD_SECONDS = 30.0
SNAPSHOT_REFRESH_LIMIT = 5
RECEIVE_IDLE_TIMEOUT_SECONDS = 15.0
ATTENTION_FAILURE_THRESHOLD = 3


def default_repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _captures_root(repo_root: Path) -> Path:
    return repo_root / "services" / "binance-live-capture" / "captures"


def _runtime_root(repo_root: Path) -> Path:
    return repo_root / "services" / "binance-live-capture" / "runtime"


def _incidents_root(repo_root: Path) -> Path:
    return repo_root / "services" / "binance-live-capture" / "incidents"


def _capture_quality_path(capture_root: Path) -> Path:
    return capture_root / "capture-quality.json"


def _incident_log_path(repo_root: Path) -> Path:
    return _incidents_root(repo_root) / "incidents.jsonl"


def _gap_log_path(repo_root: Path) -> Path:
    return _incidents_root(repo_root) / "gaps.jsonl"


def _incident_summary_path(repo_root: Path) -> Path:
    return _incidents_root(repo_root) / "latest.md"


def _control_path(repo_root: Path, symbol: str) -> Path:
    return _runtime_root(repo_root) / f"recorder-{symbol.lower()}.control.json"


def _prepare_capture_root(capture_root: Path, *, replace: bool) -> None:
    if capture_root.exists():
        if not capture_root.is_dir():
            raise ValueError(f"capture root already exists and is not a directory: {capture_root}")
        if any(capture_root.iterdir()):
            if not replace:
                raise ValueError(
                    f"capture root already exists and is not empty: {capture_root}; pass --replace to overwrite"
                )
            shutil.rmtree(capture_root)
    capture_root.mkdir(parents=True, exist_ok=True)


def _relative(repo_root: Path, path: Path) -> str:
    return str(path.resolve().relative_to(repo_root.resolve()))


def _allowed_symbol(symbol: str) -> str:
    normalized = symbol.upper()
    if not normalized.isalnum() or len(normalized) < 5 or len(normalized) > 20:
        raise ValueError(f"unsupported Phase 3 symbol: {symbol}")
    return normalized


def _reject_credentials() -> None:
    for env_name in ("BINANCE_API_KEY", "BINANCE_API_SECRET", "BINANCE_KEY", "BINANCE_SECRET"):
        if env_name in os.environ:
            raise ValueError("keyless live capture must not run with exchange credentials configured")


def _iso_from_ms(milliseconds: int) -> str:
    return datetime.fromtimestamp(milliseconds / 1000, tz=UTC).isoformat()


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _read_json(path: Path) -> dict[str, object] | None:
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return payload if isinstance(payload, dict) else None


def _consume_control(path: Path) -> dict[str, object] | None:
    payload = _read_json(path)
    if payload is None:
        return None
    try:
        path.unlink()
    except OSError:
        pass
    return payload


def _append_jsonl(path: Path, payload: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload) + "\n")


def _iter_jsonl(path: Path) -> list[dict[str, object]]:
    if not path.is_file():
        return []
    rows: list[dict[str, object]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(payload, dict):
                rows.append(payload)
    return rows


def _rewrite_incident_summary(repo_root: Path) -> None:
    incidents = _iter_jsonl(_incident_log_path(repo_root))[-10:]
    gaps = _iter_jsonl(_gap_log_path(repo_root))[-10:]
    lines = [
        "# Capture Incidents",
        "",
        f"- Generated at: `{datetime.now(UTC).isoformat()}`",
        f"- Incidents tracked: `{len(incidents)}`",
        f"- Gaps tracked: `{len(gaps)}`",
        "",
    ]
    if incidents:
        lines.extend(["## Latest Incidents", ""])
        for item in incidents:
            lines.extend(
                [
                    f"- `{item.get('symbol', 'unknown')}` `{item.get('kind', 'unknown')}` `{item.get('severity', 'unknown')}`",
                    f"  - incident id: `{item.get('incident_id')}`",
                    f"  - capture id: `{item.get('capture_id')}`",
                    f"  - message: {item.get('message', 'n/a')}",
                ]
            )
        lines.append("")
    if gaps:
        lines.extend(["## Latest Gaps", ""])
        for item in gaps:
            lines.extend(
                [
                    f"- `{item.get('symbol', 'unknown')}` `{item.get('classification', 'unknown')}` `{item.get('gap_seconds', 'n/a')}s`",
                    f"  - from `{item.get('from_capture_id')}` to `{item.get('to_capture_id')}`",
                    f"  - cause: {item.get('cause', 'n/a')}",
                    f"  - confidence: `{item.get('confidence', 'unknown')}`",
                ]
            )
        lines.append("")
    _incident_summary_path(repo_root).write_text("\n".join(lines) + "\n", encoding="utf-8")


def _iso_from_event_time(event_time: int | None) -> str | None:
    if event_time is None:
        return None
    return _iso_from_ms(event_time)


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _duration_seconds(start: str | None, end: str | None) -> float | None:
    start_dt = _parse_iso(start)
    end_dt = _parse_iso(end)
    if start_dt is None or end_dt is None:
        return None
    return round((end_dt - start_dt).total_seconds(), 3)


def _soft_channel_causes(event_counts: dict[str, int]) -> list[str]:
    causes: list[str] = []
    if event_counts.get("bookTicker", 0) == 0:
        causes.append("missing_bookticker")
    if event_counts.get("markPrice", 0) == 0:
        causes.append("missing_markprice")
    return causes


def _classify_success(event_counts: dict[str, int]) -> tuple[str, bool, bool, list[str]]:
    cause_codes = _soft_channel_causes(event_counts)
    if cause_codes:
        return "degraded", True, True, cause_codes
    return "good", True, True, []


def _classify_failure_kind(message: str) -> str:
    lowered = message.lower()
    if "broken depth sequence" in lowered:
        return "depth_sequence"
    if "snapshot and first depth event do not overlap" in lowered:
        return "snapshot_overlap"
    if "stale live feed" in lowered:
        return "stale_feed"
    if "depth update" in lowered or "depth sequence" in lowered:
        return "depth_sequence"
    if "timed out" in lowered or "timeout" in lowered:
        return "network_binance"
    if "disk" in lowered or "write" in lowered or "no space" in lowered:
        return "disk_write"
    return "unknown"


def _quality_state_for(classification: str, consecutive_failures: int) -> str:
    if consecutive_failures >= ATTENTION_FAILURE_THRESHOLD:
        return "attention_required"
    if classification in {"failed"}:
        return "error"
    if classification in {"degraded", "gap_detected"}:
        return "degraded"
    return "healthy"


def _capture_root(repo_root: Path, capture_id: str) -> Path:
    return _captures_root(repo_root) / capture_id


def _build_live_observation(
    *,
    symbol: str,
    event_type: str,
    event_time: int | None,
    best_bid: float | None = None,
    best_ask: float | None = None,
    last_trade_price: float | None = None,
    last_trade_size: float | None = None,
    mark_price: float | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "symbol": symbol,
        "event_type": event_type,
        "event_time": _iso_from_event_time(event_time),
    }
    if best_bid is not None:
        payload["best_bid"] = best_bid
    if best_ask is not None:
        payload["best_ask"] = best_ask
    if best_bid is not None and best_ask is not None:
        payload["mid_price"] = round((best_bid + best_ask) / 2, 10)
    if last_trade_price is not None:
        payload["last_trade_price"] = last_trade_price
    if last_trade_size is not None:
        payload["last_trade_size"] = last_trade_size
    if mark_price is not None:
        payload["mark_price"] = mark_price
    payload["display_price"] = (
        last_trade_price
        if last_trade_price is not None
        else mark_price
        if mark_price is not None
        else payload.get("mid_price")
    )
    return payload


def _derive_live_observation_from_capture(
    *,
    symbol: str,
    snapshot_path: Path,
    raw_messages_path: Path,
) -> dict[str, object] | None:
    if not snapshot_path.is_file() or not raw_messages_path.is_file():
        return None

    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    snapshot_last_update_id, bids, asks = _book_from_snapshot(snapshot)
    current_last_u: int | None = None
    best_bid, best_ask = _best_prices(bids, asks)
    last_trade_price: float | None = None
    last_trade_size: float | None = None
    mark_price: float | None = None
    last_event_time: int | None = None
    last_event_type = "snapshot"

    with raw_messages_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            payload = json.loads(line)
            stream = payload.get("stream")
            data = payload.get("data")
            if not isinstance(stream, str) or not isinstance(data, dict):
                continue
            event_time = data.get("E") if isinstance(data.get("E"), int) else data.get("T")
            if isinstance(event_time, int):
                last_event_time = event_time
            last_event_type = stream

            if "@depth" in stream:
                next_last_u = _apply_depth_update(
                    data,
                    snapshot_last_update_id=snapshot_last_update_id,
                    current_last_u=current_last_u,
                    bids=bids,
                    asks=asks,
                )
                if next_last_u is not None:
                    current_last_u = next_last_u
                    best_bid, best_ask = _best_prices(bids, asks)
            elif "@aggtrade" in stream.lower():
                price = data.get("p")
                quantity = data.get("q")
                if isinstance(price, str):
                    last_trade_price = float(price)
                if isinstance(quantity, str):
                    last_trade_size = float(quantity)
            elif "@bookticker" in stream.lower():
                bid_value = data.get("b")
                ask_value = data.get("a")
                if isinstance(bid_value, str):
                    best_bid = float(bid_value)
                if isinstance(ask_value, str):
                    best_ask = float(ask_value)
            elif "@markprice" in stream.lower():
                price = data.get("p")
                if isinstance(price, str):
                    mark_price = float(price)

    return _build_live_observation(
        symbol=symbol,
        event_type=last_event_type,
        event_time=last_event_time,
        best_bid=best_bid,
        best_ask=best_ask,
        last_trade_price=last_trade_price,
        last_trade_size=last_trade_size,
        mark_price=mark_price,
    )


def _load_fixture(path: Path) -> tuple[str, dict[str, object], list[dict[str, object]]]:
    fixture = json.loads(path.read_text(encoding="utf-8"))
    symbol = fixture.get("symbol")
    snapshot = fixture.get("snapshot")
    messages = fixture.get("messages")
    if not isinstance(symbol, str) or not symbol:
        raise ValueError("fixture symbol must be a non-empty string")
    if not isinstance(snapshot, dict):
        raise ValueError("fixture snapshot must be an object")
    if not isinstance(messages, list) or not messages:
        raise ValueError("fixture messages must be a non-empty list")
    return symbol, snapshot, messages


def _book_from_snapshot(snapshot: dict[str, object]) -> tuple[int, dict[float, float], dict[float, float]]:
    last_update_id = snapshot.get("lastUpdateId")
    bids = snapshot.get("bids")
    asks = snapshot.get("asks")
    if not isinstance(last_update_id, int):
        raise ValueError("snapshot lastUpdateId must be an integer")
    if not isinstance(bids, list) or not isinstance(asks, list):
        raise ValueError("snapshot bids and asks must be arrays")

    bid_book: dict[float, float] = {}
    ask_book: dict[float, float] = {}
    for price, quantity in bids:
        bid_book[float(price)] = float(quantity)
    for price, quantity in asks:
        ask_book[float(price)] = float(quantity)
    return last_update_id, bid_book, ask_book


def _best_prices(bids: dict[float, float], asks: dict[float, float]) -> tuple[float, float]:
    active_bids = [price for price, qty in bids.items() if qty > 0]
    active_asks = [price for price, qty in asks.items() if qty > 0]
    if not active_bids or not active_asks:
        raise ValueError("live capture book must retain at least one bid and one ask")
    return max(active_bids), min(active_asks)


def _apply_depth_update(
    depth: dict[str, object],
    *,
    snapshot_last_update_id: int,
    current_last_u: int | None,
    bids: dict[float, float],
    asks: dict[float, float],
) -> int | None:
    event_u = depth.get("u")
    event_U = depth.get("U")
    event_pu = depth.get("pu")
    if not isinstance(event_u, int) or not isinstance(event_U, int):
        raise ValueError("depth event missing integer U/u sequence numbers")
    if current_last_u is None:
        if event_u < snapshot_last_update_id:
            return None
        if not (event_U <= snapshot_last_update_id + 1 <= event_u):
            raise ValueError("snapshot and first depth event do not overlap")
    else:
        if isinstance(event_pu, int):
            if event_pu != current_last_u:
                raise ValueError("broken depth sequence: pu does not match previous u")
        elif event_U != current_last_u + 1:
            raise ValueError("broken depth sequence: U does not continue the prior update")

    for price, quantity in depth.get("b", []):
        bids[float(price)] = float(quantity)
    for price, quantity in depth.get("a", []):
        asks[float(price)] = float(quantity)
    return event_u


def _depth_event_sequences(depth: dict[str, object]) -> tuple[int, int]:
    event_u = depth.get("u")
    event_U = depth.get("U")
    if not isinstance(event_u, int) or not isinstance(event_U, int):
        raise ValueError("depth event missing integer U/u sequence numbers")
    return event_U, event_u


def _write_capture_quality(capture_root: Path, payload: dict[str, object]) -> Path:
    path = _capture_quality_path(capture_root)
    _write_json(path, payload)
    return path


def _build_quality_payload(
    *,
    capture_id: str,
    symbol: str,
    chunk_started_at: str,
    chunk_completed_at: str,
    first_event_at: str | None,
    last_event_at: str | None,
    event_counts: dict[str, int],
    snapshot_refresh_count: int,
    reconnect_count: int,
    stale_feed_detections: int,
    sequence_integrity_failures: int,
    classification: str,
    depth_usable: bool,
    trade_usable: bool,
    cause_codes: list[str],
    operator_intervention: bool,
    previous_capture_id: str | None = None,
    inter_chunk_gap_seconds: float | None = None,
    quality_state: str = "healthy",
) -> dict[str, object]:
    payload: dict[str, object] = {
        "contractId": QUALITY_CONTRACT_ID,
        "capture_id": capture_id,
        "symbol": symbol,
        "chunk_started_at": chunk_started_at,
        "chunk_completed_at": chunk_completed_at,
        "first_event_at": first_event_at,
        "last_event_at": last_event_at,
        "wall_clock_duration_seconds": _duration_seconds(chunk_started_at, chunk_completed_at),
        "event_time_duration_seconds": _duration_seconds(first_event_at, last_event_at),
        "event_counts": event_counts,
        "snapshot_refresh_count": snapshot_refresh_count,
        "reconnect_count": reconnect_count,
        "stale_feed_detections": stale_feed_detections,
        "sequence_integrity_failures": sequence_integrity_failures,
        "classification": classification,
        "depth_usable": depth_usable,
        "trade_usable": trade_usable,
        "cause_codes": cause_codes,
        "operator_intervention": operator_intervention,
        "quality_state": quality_state,
    }
    if previous_capture_id is not None:
        payload["previous_capture_id"] = previous_capture_id
    if inter_chunk_gap_seconds is not None:
        payload["inter_chunk_gap_seconds"] = inter_chunk_gap_seconds
    return payload


def _append_incident(
    repo_root: Path,
    *,
    symbol: str,
    capture_id: str,
    severity: str,
    kind: str,
    message: str,
    resumed_automatically: bool,
    continuity_broken: bool,
    depth_replay_valid_afterward: bool,
) -> str:
    incident_id = f"incident-{datetime.now(UTC).strftime('%Y%m%dT%H%M%S%fZ')}-{uuid.uuid4().hex[:8]}"
    payload = {
        "contractId": INCIDENT_CONTRACT_ID,
        "incident_id": incident_id,
        "recorded_at": datetime.now(UTC).isoformat(),
        "symbol": symbol,
        "severity": severity,
        "kind": kind,
        "capture_id": capture_id,
        "message": message,
        "started_at": datetime.now(UTC).isoformat(),
        "resolved_at": datetime.now(UTC).isoformat() if resumed_automatically else None,
        "resumed_automatically": resumed_automatically,
        "continuity_broken": continuity_broken,
        "depth_replay_valid_afterward": depth_replay_valid_afterward,
    }
    _append_jsonl(_incident_log_path(repo_root), payload)
    _rewrite_incident_summary(repo_root)
    return incident_id


def _gap_already_recorded(repo_root: Path, *, from_capture_id: str, to_capture_id: str) -> bool:
    for item in _iter_jsonl(_gap_log_path(repo_root)):
        if item.get("from_capture_id") == from_capture_id and item.get("to_capture_id") == to_capture_id:
            return True
    return False


def _append_gap(
    repo_root: Path,
    *,
    symbol: str,
    from_capture_id: str,
    to_capture_id: str,
    from_last_event_at: str,
    to_first_event_at: str,
    gap_seconds: float,
    classification: str,
    cause: str,
    confidence: str,
) -> None:
    if _gap_already_recorded(repo_root, from_capture_id=from_capture_id, to_capture_id=to_capture_id):
        return
    payload = {
        "contractId": GAP_CONTRACT_ID,
        "recorded_at": datetime.now(UTC).isoformat(),
        "symbol": symbol,
        "from_capture_id": from_capture_id,
        "to_capture_id": to_capture_id,
        "from_last_event_at": from_last_event_at,
        "to_first_event_at": to_first_event_at,
        "gap_seconds": gap_seconds,
        "classification": classification,
        "cause": cause,
        "confidence": confidence,
    }
    _append_jsonl(_gap_log_path(repo_root), payload)
    _rewrite_incident_summary(repo_root)


def _normalize_messages(
    *,
    repo_root: Path,
    capture_root: Path,
    symbol: str,
    snapshot: dict[str, object],
    messages: list[dict[str, object]],
) -> dict[str, object]:
    raw_root = capture_root / "raw"
    normalized_root = capture_root / "normalized"
    raw_root.mkdir(parents=True, exist_ok=True)
    normalized_root.mkdir(parents=True, exist_ok=True)

    snapshot_path = raw_root / "snapshot.json"
    raw_messages_path = raw_root / "messages.jsonl"
    normalized_events_path = normalized_root / "events.jsonl"
    snapshot_path.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8")

    snapshot_last_update_id, bids, asks = _book_from_snapshot(snapshot)
    current_last_u: int | None = None
    last_event_time: int | None = None
    first_normalized_event_at: str | None = None
    last_normalized_event_at: str | None = None
    event_counts = {
        "depth": 0,
        "aggTrade": 0,
        "bookTicker": 0,
        "markPrice": 0,
        "normalized_trade": 0,
        "normalized_book_snapshot": 0,
    }

    with raw_messages_path.open("w", encoding="utf-8") as raw_file, normalized_events_path.open("w", encoding="utf-8") as normalized_file:
        for message in messages:
            raw_file.write(json.dumps(message) + "\n")
            stream = message.get("stream")
            data = message.get("data")
            if not isinstance(stream, str) or not isinstance(data, dict):
                raise ValueError("capture message must contain stream and data fields")

            event_time = data.get("E") if isinstance(data.get("E"), int) else data.get("T")
            if isinstance(event_time, int):
                if last_event_time is not None and event_time - last_event_time > 5000:
                    raise ValueError("stale live feed: event gap exceeded 5000ms")
                last_event_time = event_time

            if "@depth" in stream:
                next_last_u = _apply_depth_update(
                    data,
                    snapshot_last_update_id=snapshot_last_update_id,
                    current_last_u=current_last_u,
                    bids=bids,
                    asks=asks,
                )
                if next_last_u is None:
                    continue
                current_last_u = next_last_u
                best_bid, best_ask = _best_prices(bids, asks)
                normalized_ts = _iso_from_ms(int(event_time if isinstance(event_time, int) else 0))
                normalized_file.write(
                    json.dumps(
                        {
                            "ts": normalized_ts,
                            "symbol": symbol,
                            "event": "book_snapshot",
                            "bid": best_bid,
                            "ask": best_ask,
                        }
                    )
                    + "\n"
                )
                event_counts["depth"] += 1
                event_counts["normalized_book_snapshot"] += 1
                if first_normalized_event_at is None:
                    first_normalized_event_at = normalized_ts
                last_normalized_event_at = normalized_ts
                continue

            if "@aggtrade" in stream.lower():
                price = data.get("p")
                quantity = data.get("q")
                trade_time = data.get("T") if isinstance(data.get("T"), int) else event_time
                if not isinstance(price, str) or not isinstance(quantity, str) or not isinstance(trade_time, int):
                    raise ValueError("aggTrade message missing price, quantity, or timestamp")
                normalized_ts = _iso_from_ms(trade_time)
                normalized_file.write(
                    json.dumps(
                        {
                            "ts": normalized_ts,
                            "symbol": symbol,
                            "event": "trade",
                            "price": float(price),
                            "size": float(quantity),
                            "buyer_maker": bool(data.get("m", False)),
                        }
                    )
                    + "\n"
                )
                event_counts["aggTrade"] += 1
                event_counts["normalized_trade"] += 1
                if first_normalized_event_at is None:
                    first_normalized_event_at = normalized_ts
                last_normalized_event_at = normalized_ts
                continue

            if "@bookticker" in stream.lower():
                event_counts["bookTicker"] += 1
                continue

            if "@markprice" in stream.lower():
                event_counts["markPrice"] += 1
                continue

    if current_last_u is None:
        raise ValueError("live capture did not observe any depth updates")
    if event_counts["normalized_trade"] == 0:
        raise ValueError("live capture did not observe any aggTrade events")

    session_path = capture_root / "capture-session.json"
    session = {
        "contractId": CAPTURE_CONTRACT_ID,
        "capture_id": capture_root.name,
        "symbol": symbol,
        "snapshot_path": _relative(repo_root, snapshot_path),
        "raw_messages_path": _relative(repo_root, raw_messages_path),
        "normalized_events_contract": NORMALIZED_EVENTS_CONTRACT_ID,
        "normalized_events_path": _relative(repo_root, normalized_events_path),
        "sequence_status": "ok",
        "event_counts": event_counts,
    }
    session_path.write_text(json.dumps(session, indent=2) + "\n", encoding="utf-8")
    return {
        "ok": True,
        "captureRoot": str(capture_root),
        "captureSessionPath": str(session_path),
        "normalizedEventsPath": str(normalized_events_path),
        "eventCounts": event_counts,
        "firstEventAt": first_normalized_event_at,
        "lastEventAt": last_normalized_event_at,
    }


async def _collect_live_capture(
    *,
    symbol: str,
    seconds: int,
    rest_base_url: str,
    ws_base_url: str,
    state_callback: Callable[[dict[str, object]], None] | None = None,
    metrics: dict[str, int] | None = None,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    try:
        import websockets
    except ModuleNotFoundError as exc:
        raise ValueError("websockets dependency is required for live capture") from exc

    stream_symbol = symbol.lower()
    streams = "/".join(
        [
            f"{stream_symbol}@depth@100ms",
            f"{stream_symbol}@aggTrade",
            f"{stream_symbol}@bookTicker",
            f"{stream_symbol}@markPrice",
        ]
    )
    url = f"{ws_base_url}?{parse.urlencode({'streams': streams})}"
    messages: list[dict[str, object]] = []
    deadline = asyncio.get_running_loop().time() + seconds
    snapshot = await asyncio.to_thread(_load_live_snapshot, symbol, rest_base_url)
    snapshot_last_update_id, bids, asks = _book_from_snapshot(snapshot)
    current_last_u: int | None = None
    best_bid, best_ask = _best_prices(bids, asks)
    last_trade_price: float | None = None
    last_trade_size: float | None = None
    mark_price: float | None = None
    reconnect_budget = 3
    reconnect_attempts = 0
    if state_callback is not None:
        state_callback(
            _build_live_observation(
                symbol=symbol,
                event_type="snapshot",
                event_time=None,
                best_bid=best_bid,
                best_ask=best_ask,
            )
        )

    while asyncio.get_running_loop().time() < deadline:
        remaining_total = max(1.0, deadline - asyncio.get_running_loop().time())
        try:
            async with websockets.connect(url) as websocket:
                while asyncio.get_running_loop().time() < deadline:
                    remaining = max(1.0, deadline - asyncio.get_running_loop().time())
                    receive_timeout = min(remaining, RECEIVE_IDLE_TIMEOUT_SECONDS)
                    try:
                        payload = await asyncio.wait_for(websocket.recv(), timeout=receive_timeout)
                    except asyncio.TimeoutError as exc:
                        if metrics is not None:
                            metrics["stale_feed_detections"] = metrics.get("stale_feed_detections", 0) + 1
                        raise ValueError("stale live feed: websocket receive timed out") from exc

                    parsed = json.loads(payload)
                    if not isinstance(parsed, dict):
                        raise ValueError("unexpected websocket payload shape")
                    messages.append(parsed)
                    stream = parsed.get("stream")
                    data = parsed.get("data")
                    if not isinstance(stream, str) or not isinstance(data, dict):
                        raise ValueError("capture message must contain stream and data fields")
                    event_time = data.get("E") if isinstance(data.get("E"), int) else data.get("T")

                    if "@depth" in stream:
                        if current_last_u is None:
                            event_U, event_u = _depth_event_sequences(data)
                            refresh_attempts = 0
                            while event_u >= snapshot_last_update_id and not (
                                event_U <= snapshot_last_update_id + 1 <= event_u
                            ):
                                refresh_attempts += 1
                                if metrics is not None:
                                    metrics["snapshot_refresh_count"] = metrics.get("snapshot_refresh_count", 0) + 1
                                if refresh_attempts > SNAPSHOT_REFRESH_LIMIT:
                                    raise ValueError("snapshot and first depth event do not overlap")
                                snapshot = await asyncio.to_thread(_load_live_snapshot, symbol, rest_base_url)
                                snapshot_last_update_id, bids, asks = _book_from_snapshot(snapshot)
                                best_bid, best_ask = _best_prices(bids, asks)
                            if event_u < snapshot_last_update_id:
                                continue
                        next_last_u = _apply_depth_update(
                            data,
                            snapshot_last_update_id=snapshot_last_update_id,
                            current_last_u=current_last_u,
                            bids=bids,
                            asks=asks,
                        )
                        if next_last_u is not None:
                            current_last_u = next_last_u
                            best_bid, best_ask = _best_prices(bids, asks)
                    elif "@aggtrade" in stream.lower():
                        price = data.get("p")
                        quantity = data.get("q")
                        if isinstance(price, str):
                            last_trade_price = float(price)
                        if isinstance(quantity, str):
                            last_trade_size = float(quantity)
                    elif "@bookticker" in stream.lower():
                        bid_value = data.get("b")
                        ask_value = data.get("a")
                        if isinstance(bid_value, str):
                            best_bid = float(bid_value)
                        if isinstance(ask_value, str):
                            best_ask = float(ask_value)
                    elif "@markprice" in stream.lower():
                        price = data.get("p")
                        if isinstance(price, str):
                            mark_price = float(price)

                    if state_callback is not None:
                        state_callback(
                            _build_live_observation(
                                symbol=symbol,
                                event_type=stream,
                                event_time=event_time if isinstance(event_time, int) else None,
                                best_bid=best_bid,
                                best_ask=best_ask,
                                last_trade_price=last_trade_price,
                                last_trade_size=last_trade_size,
                                mark_price=mark_price,
                            )
                        )
                break
        except Exception as exc:
            if isinstance(exc, ValueError):
                raise
            if current_last_u is not None or reconnect_attempts >= reconnect_budget:
                if metrics is not None:
                    metrics["stale_feed_detections"] = metrics.get("stale_feed_detections", 0) + 1
                raise ValueError(f"stale live feed: websocket disconnect after capture started ({exc})") from exc
            reconnect_attempts += 1
            if metrics is not None:
                metrics["reconnect_count"] = metrics.get("reconnect_count", 0) + 1
            snapshot = await asyncio.to_thread(_load_live_snapshot, symbol, rest_base_url)
            snapshot_last_update_id, bids, asks = _book_from_snapshot(snapshot)
            best_bid, best_ask = _best_prices(bids, asks)
            if state_callback is not None:
                state_callback(
                    _build_live_observation(
                        symbol=symbol,
                        event_type="reconnect",
                        event_time=None,
                        best_bid=best_bid,
                        best_ask=best_ask,
                        last_trade_price=last_trade_price,
                        last_trade_size=last_trade_size,
                        mark_price=mark_price,
                    )
                )
            await asyncio.sleep(min(1.0, remaining_total))
    return snapshot, messages


def _load_live_snapshot(symbol: str, rest_base_url: str) -> dict[str, object]:
    url = f"{rest_base_url.rstrip('/')}/fapi/v1/depth?{parse.urlencode({'symbol': symbol, 'limit': 20})}"
    last_error: Exception | None = None
    for _attempt in range(3):
        try:
            with request.urlopen(url, timeout=10) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib_error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            last_error = exc
            time.sleep(1)
    raise ValueError(f"failed to load live snapshot: {last_error}")


def capture_fixture(
    *,
    repo_root: Path,
    fixture_path: Path,
    capture_id: str,
    replace: bool,
    chunk_started_at: str | None = None,
    operator_intervention: bool = False,
) -> dict[str, object]:
    repo_root = repo_root.resolve()
    capture_root = _captures_root(repo_root) / capture_id
    _prepare_capture_root(capture_root, replace=replace)
    symbol, snapshot, messages = _load_fixture(fixture_path)
    result = _normalize_messages(
        repo_root=repo_root,
        capture_root=capture_root,
        symbol=_allowed_symbol(symbol),
        snapshot=snapshot,
        messages=messages,
    )
    classification, depth_usable, trade_usable, cause_codes = _classify_success(result["eventCounts"])
    quality_payload = _build_quality_payload(
        capture_id=capture_id,
        symbol=_allowed_symbol(symbol),
        chunk_started_at=chunk_started_at or datetime.now(UTC).isoformat(),
        chunk_completed_at=datetime.now(UTC).isoformat(),
        first_event_at=result["firstEventAt"],
        last_event_at=result["lastEventAt"],
        event_counts=result["eventCounts"],
        snapshot_refresh_count=0,
        reconnect_count=0,
        stale_feed_detections=0,
        sequence_integrity_failures=0,
        classification=classification,
        depth_usable=depth_usable,
        trade_usable=trade_usable,
        cause_codes=cause_codes,
        operator_intervention=operator_intervention,
        quality_state=_quality_state_for(classification, 0),
    )
    quality_path = _write_capture_quality(capture_root, quality_payload)
    result["captureQualityPath"] = str(quality_path)
    result["quality"] = quality_payload
    return result


def capture_live(
    *,
    repo_root: Path,
    symbol: str,
    capture_id: str,
    seconds: int,
    rest_base_url: str,
    ws_base_url: str,
    replace: bool,
    state_callback: Callable[[dict[str, object]], None] | None = None,
    metrics: dict[str, int] | None = None,
    chunk_started_at: str | None = None,
    operator_intervention: bool = False,
) -> dict[str, object]:
    repo_root = repo_root.resolve()
    symbol = _allowed_symbol(symbol)
    _reject_credentials()
    if seconds <= 0:
        raise ValueError("seconds must be positive")
    capture_root = _captures_root(repo_root) / capture_id
    _prepare_capture_root(capture_root, replace=replace)
    snapshot, messages = asyncio.run(
        _collect_live_capture(
            symbol=symbol,
            seconds=seconds,
            rest_base_url=rest_base_url,
            ws_base_url=ws_base_url,
            state_callback=state_callback,
            metrics=metrics,
        )
    )
    result = _normalize_messages(
        repo_root=repo_root,
        capture_root=capture_root,
        symbol=symbol,
        snapshot=snapshot,
        messages=messages,
    )
    metrics = metrics or {}
    classification, depth_usable, trade_usable, cause_codes = _classify_success(result["eventCounts"])
    quality_payload = _build_quality_payload(
        capture_id=capture_id,
        symbol=symbol,
        chunk_started_at=chunk_started_at or datetime.now(UTC).isoformat(),
        chunk_completed_at=datetime.now(UTC).isoformat(),
        first_event_at=result["firstEventAt"],
        last_event_at=result["lastEventAt"],
        event_counts=result["eventCounts"],
        snapshot_refresh_count=metrics.get("snapshot_refresh_count", 0),
        reconnect_count=metrics.get("reconnect_count", 0),
        stale_feed_detections=metrics.get("stale_feed_detections", 0),
        sequence_integrity_failures=metrics.get("sequence_integrity_failures", 0),
        classification=classification,
        depth_usable=depth_usable,
        trade_usable=trade_usable,
        cause_codes=cause_codes,
        operator_intervention=operator_intervention,
        quality_state=_quality_state_for(classification, 0),
    )
    quality_path = _write_capture_quality(capture_root, quality_payload)
    result["captureQualityPath"] = str(quality_path)
    result["quality"] = quality_payload
    return result


def record_loop(
    *,
    repo_root: Path,
    symbol: str,
    chunk_seconds: int,
    sleep_seconds: int,
    rest_base_url: str,
    ws_base_url: str,
    fixture_path: Path | None = None,
    max_chunks: int | None = None,
    capture_prefix: str | None = None,
) -> dict[str, object]:
    repo_root = repo_root.resolve()
    symbol = _allowed_symbol(symbol)
    _reject_credentials()

    if chunk_seconds <= 0:
        raise ValueError("chunk_seconds must be positive")
    if sleep_seconds < 0:
        raise ValueError("sleep_seconds must be zero or positive")
    if max_chunks is not None and max_chunks <= 0:
        raise ValueError("max_chunks must be positive when provided")

    prefix = capture_prefix or f"{symbol.lower()}-auto"
    runtime_root = _runtime_root(repo_root)
    runtime_root.mkdir(parents=True, exist_ok=True)
    state_path = runtime_root / f"recorder-{symbol.lower()}.json"
    control_path = _control_path(repo_root, symbol)

    stop_requested = False
    prior_state = _read_json(state_path) or {}
    control_payload = _consume_control(control_path) or {}
    captures_completed = int(prior_state.get("captures_completed", 0) or 0)
    run_captures_completed = 0
    last_success = prior_state.get("last_success") if isinstance(prior_state.get("last_success"), dict) else None
    last_error = prior_state.get("last_error") if isinstance(prior_state.get("last_error"), dict) else None
    latest_observation = (
        prior_state.get("live_observation") if isinstance(prior_state.get("live_observation"), dict) else None
    )
    current_capture_id: str | None = None
    current_chunk_started_at: str | None = None
    current_metrics: dict[str, int] = {}
    consecutive_failures = int(prior_state.get("consecutive_failures", 0) or 0)
    restart_count = int(prior_state.get("restart_count", 0) or 0)
    last_restart_reason = (
        str(control_payload.get("reason"))
        if isinstance(control_payload.get("reason"), str)
        else str(prior_state.get("last_restart_reason"))
        if isinstance(prior_state.get("last_restart_reason"), str)
        else None
    )
    last_incident_id = (
        str(prior_state.get("last_incident_id")) if isinstance(prior_state.get("last_incident_id"), str) else None
    )
    last_quality_classification = (
        str(prior_state.get("last_quality_classification"))
        if isinstance(prior_state.get("last_quality_classification"), str)
        else None
    )
    last_quality_path = (
        str(prior_state.get("last_quality_path")) if isinstance(prior_state.get("last_quality_path"), str) else None
    )
    quality_state = (
        str(prior_state.get("quality_state")) if isinstance(prior_state.get("quality_state"), str) else "healthy"
    )
    pending_operator_intervention = bool(control_payload.get("operator_intervention", False))
    if pending_operator_intervention:
        restart_count += 1
    last_live_emit_at = 0.0

    def emit_state(state: str, *, current_capture_id: str | None = None) -> None:
        payload: dict[str, object] = {
            "recorder_id": symbol.lower(),
            "symbol": symbol,
            "state": state,
            "chunk_seconds": chunk_seconds,
            "sleep_seconds": sleep_seconds,
            "capture_prefix": prefix,
            "captures_completed": captures_completed,
            "updated_at": datetime.now(UTC).isoformat(),
            "fixture_mode": fixture_path is not None,
            "quality_state": quality_state,
            "consecutive_failures": consecutive_failures,
            "restart_count": restart_count,
        }
        if max_chunks is not None:
            payload["max_chunks"] = max_chunks
        if current_capture_id is not None:
            payload["current_capture_id"] = current_capture_id
        if current_chunk_started_at is not None:
            payload["current_chunk_started_at"] = current_chunk_started_at
        payload["current_snapshot_refresh_count"] = current_metrics.get("snapshot_refresh_count", 0)
        payload["current_reconnect_count"] = current_metrics.get("reconnect_count", 0)
        if last_quality_classification is not None:
            payload["last_quality_classification"] = last_quality_classification
        if last_quality_path is not None:
            payload["last_quality_path"] = last_quality_path
        if last_restart_reason is not None:
            payload["last_restart_reason"] = last_restart_reason
        if last_incident_id is not None:
            payload["last_incident_id"] = last_incident_id
        if last_success is not None:
            payload["last_success"] = last_success
        if last_error is not None:
            payload["last_error"] = last_error
        if latest_observation is not None:
            payload["live_observation"] = latest_observation
        _write_json(state_path, payload)

    def publish_live_observation(observation: dict[str, object]) -> None:
        nonlocal latest_observation, last_live_emit_at
        latest_observation = observation
        now = time.monotonic()
        if now - last_live_emit_at >= 1.0:
            emit_state("running", current_capture_id=current_capture_id)
            last_live_emit_at = now

    def request_stop(_signum: int, _frame: object) -> None:
        nonlocal stop_requested
        stop_requested = True

    previous_sigterm = signal.getsignal(signal.SIGTERM)
    previous_sigint = signal.getsignal(signal.SIGINT)
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)

    try:
        emit_state("starting")
        while not stop_requested and (max_chunks is None or run_captures_completed < max_chunks):
            capture_id = f"{prefix}-{datetime.now(UTC).strftime('%Y%m%dT%H%M%S%fZ')}"
            current_capture_id = capture_id
            current_chunk_started_at = datetime.now(UTC).isoformat()
            current_metrics = {
                "snapshot_refresh_count": 0,
                "reconnect_count": 0,
                "stale_feed_detections": 0,
                "sequence_integrity_failures": 0,
            }
            emit_state("running", current_capture_id=capture_id)
            try:
                if fixture_path is not None:
                    result = capture_fixture(
                        repo_root=repo_root,
                        fixture_path=fixture_path.resolve(),
                        capture_id=capture_id,
                        replace=True,
                        chunk_started_at=current_chunk_started_at,
                        operator_intervention=pending_operator_intervention,
                    )
                else:
                    result = capture_live(
                        repo_root=repo_root,
                        symbol=symbol,
                        capture_id=capture_id,
                        seconds=chunk_seconds,
                        rest_base_url=rest_base_url,
                        ws_base_url=ws_base_url,
                        replace=True,
                        state_callback=publish_live_observation,
                        metrics=current_metrics,
                        chunk_started_at=current_chunk_started_at,
                        operator_intervention=pending_operator_intervention,
                    )
                quality_payload = (
                    result.get("quality") if isinstance(result.get("quality"), dict) else {}
                )
                previous_capture = last_success if isinstance(last_success, dict) else None
                previous_capture_id = (
                    str(previous_capture.get("capture_id"))
                    if previous_capture and isinstance(previous_capture.get("capture_id"), str)
                    else None
                )
                previous_last_event_at = (
                    str(previous_capture.get("last_event_at"))
                    if previous_capture and isinstance(previous_capture.get("last_event_at"), str)
                    else None
                )
                current_first_event_at = (
                    str(quality_payload.get("first_event_at"))
                    if isinstance(quality_payload.get("first_event_at"), str)
                    else None
                )
                current_last_event_at = (
                    str(quality_payload.get("last_event_at"))
                    if isinstance(quality_payload.get("last_event_at"), str)
                    else None
                )
                if previous_capture_id and previous_last_event_at and current_first_event_at:
                    gap_seconds = _duration_seconds(previous_last_event_at, current_first_event_at)
                    if gap_seconds is not None and gap_seconds > 0:
                        cause = "operator_restart" if pending_operator_intervention else "expected_rotation_gap"
                        gap_classification = "good_with_rotation_gap"
                        if gap_seconds > ROTATION_GAP_THRESHOLD_SECONDS or pending_operator_intervention:
                            gap_classification = "gap_detected"
                            if cause != "operator_restart":
                                cause = "capture_gap"
                        quality_payload["inter_chunk_gap_seconds"] = gap_seconds
                        quality_payload["previous_capture_id"] = previous_capture_id
                        if quality_payload.get("classification") == "good":
                            quality_payload["classification"] = gap_classification
                        if gap_classification == "gap_detected":
                            quality_payload["cause_codes"] = sorted(
                                set([*quality_payload.get("cause_codes", []), cause])
                            )
                        quality_payload["quality_state"] = _quality_state_for(
                            str(quality_payload.get("classification")),
                            0,
                        )
                        _write_capture_quality(_capture_root(repo_root, capture_id), quality_payload)
                        _append_gap(
                            repo_root,
                            symbol=symbol,
                            from_capture_id=previous_capture_id,
                            to_capture_id=capture_id,
                            from_last_event_at=previous_last_event_at,
                            to_first_event_at=current_first_event_at,
                            gap_seconds=gap_seconds,
                            classification=gap_classification,
                            cause=cause,
                            confidence="confirmed",
                        )
                captures_completed += 1
                run_captures_completed += 1
                capture_session_path = Path(str(result["captureSessionPath"]))
                raw_messages_path = capture_session_path.parent / "raw" / "messages.jsonl"
                snapshot_path = capture_session_path.parent / "raw" / "snapshot.json"
                derived_observation = _derive_live_observation_from_capture(
                    symbol=symbol,
                    snapshot_path=snapshot_path,
                    raw_messages_path=raw_messages_path,
                )
                if derived_observation is not None:
                    latest_observation = derived_observation
                consecutive_failures = 0
                last_success = {
                    "capture_id": capture_id,
                    "capture_session_path": result["captureSessionPath"],
                    "normalized_events_path": result["normalizedEventsPath"],
                    "capture_quality_path": result.get("captureQualityPath"),
                    "completed_at": datetime.now(UTC).isoformat(),
                    "first_event_at": current_first_event_at,
                    "last_event_at": current_last_event_at,
                    "classification": quality_payload.get("classification"),
                    "depth_usable": quality_payload.get("depth_usable"),
                    "trade_usable": quality_payload.get("trade_usable"),
                }
                last_quality_classification = str(quality_payload.get("classification"))
                last_quality_path = str(result.get("captureQualityPath"))
                quality_state = _quality_state_for(last_quality_classification, consecutive_failures)
                last_error = None
                pending_operator_intervention = False
            except Exception as exc:
                failure_kind = _classify_failure_kind(str(exc))
                if failure_kind == "depth_sequence":
                    current_metrics["sequence_integrity_failures"] = current_metrics.get(
                        "sequence_integrity_failures", 0
                    ) + 1
                chunk_completed_at = datetime.now(UTC).isoformat()
                capture_root = _capture_root(repo_root, capture_id)
                failure_quality_payload = _build_quality_payload(
                    capture_id=capture_id,
                    symbol=symbol,
                    chunk_started_at=current_chunk_started_at or chunk_completed_at,
                    chunk_completed_at=chunk_completed_at,
                    first_event_at=None,
                    last_event_at=None,
                    event_counts={
                        "depth": 0,
                        "aggTrade": 0,
                        "bookTicker": 0,
                        "markPrice": 0,
                        "normalized_trade": 0,
                        "normalized_book_snapshot": 0,
                    },
                    snapshot_refresh_count=current_metrics.get("snapshot_refresh_count", 0),
                    reconnect_count=current_metrics.get("reconnect_count", 0),
                    stale_feed_detections=current_metrics.get("stale_feed_detections", 0),
                    sequence_integrity_failures=current_metrics.get("sequence_integrity_failures", 0),
                    classification="failed",
                    depth_usable=False,
                    trade_usable=False,
                    cause_codes=[failure_kind],
                    operator_intervention=pending_operator_intervention,
                    quality_state=_quality_state_for("failed", consecutive_failures + 1),
                )
                try:
                    if capture_root.exists():
                        last_quality_path = str(_write_capture_quality(capture_root, failure_quality_payload))
                    else:
                        last_quality_path = None
                except OSError:
                    last_quality_path = None
                consecutive_failures += 1
                quality_state = _quality_state_for("failed", consecutive_failures)
                incident_id = _append_incident(
                    repo_root,
                    symbol=symbol,
                    capture_id=capture_id,
                    severity="error",
                    kind=failure_kind,
                    message=str(exc),
                    resumed_automatically=max_chunks is None and not stop_requested,
                    continuity_broken=True,
                    depth_replay_valid_afterward=False,
                )
                last_incident_id = incident_id
                last_quality_classification = "failed"
                last_error = {
                    "capture_id": capture_id,
                    "message": str(exc),
                    "kind": failure_kind,
                    "incident_id": incident_id,
                    "capture_quality_path": last_quality_path,
                    "recorded_at": datetime.now(UTC).isoformat(),
                }
                restart_count += 1
                last_restart_reason = failure_kind
                emit_state("error", current_capture_id=capture_id)
                if max_chunks is not None:
                    raise
                if stop_requested:
                    break
                pending_operator_intervention = False
                time.sleep(sleep_seconds)
                continue

            current_capture_id = None
            current_chunk_started_at = None
            current_metrics = {}
            if stop_requested:
                break
                if max_chunks is not None and run_captures_completed >= max_chunks:
                    break
            emit_state("sleeping")
            time.sleep(sleep_seconds)

        current_capture_id = None
        current_chunk_started_at = None
        current_metrics = {}
        final_state = "stopped" if stop_requested else "complete"
        emit_state(final_state)
        return {
            "ok": True,
            "statePath": str(state_path),
            "symbol": symbol,
            "capturesCompleted": run_captures_completed,
            "state": final_state,
        }
    finally:
        signal.signal(signal.SIGTERM, previous_sigterm)
        signal.signal(signal.SIGINT, previous_sigint)
