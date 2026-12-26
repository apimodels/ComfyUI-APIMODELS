"""HTTP client for the APIMODELS API (https://apimodels.app), standard library only.

Everything the nodes need: finding the API key, the model catalog, uploading inputs, submitting a task
and waiting for it (with ComfyUI's progress bar and Cancel button), downloading results, the cost of a
task and the account balance / key quota.
"""

from __future__ import annotations

import json
import mimetypes
import os
import threading
import time
import urllib.parse
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import apimodels_net as net

VERSION = "1.1.0"
USER_AGENT = f"ComfyUI-APIMODELS/{VERSION}"
API_BASE = os.environ.get("APIMODELS_BASE_URL", "https://api.apimodels.app/v1").rstrip("/")
SETTING_ID = "APIMODELS.ApiKey"  # the key the frontend setting is saved under (web/apimodels.js)
KEYS_URL = "https://apimodels.app/console/api-keys"
TOP_UP_URL = "https://apimodels.app/console/credits"
PACK_DIR = Path(__file__).resolve().parent


class ApiModelsError(RuntimeError):
    """A readable error shown in ComfyUI's error dialog."""


class ApiModelsUnreachable(ApiModelsError):
    """No address of the API answered (network trouble on the way, not an answer of the API)."""


# ── API key ────────────────────────────────────────────────────────────────────────────────────────

def _settings_files() -> List[Path]:
    """ComfyUI's per-user settings (Settings dialog), default user first."""
    try:
        import folder_paths  # type: ignore

        user_dir = Path(folder_paths.get_user_directory())
    except Exception:
        return []
    files = [user_dir / "default" / "comfy.settings.json"]
    try:
        files += sorted(p for p in user_dir.glob("*/comfy.settings.json") if p not in files)
    except Exception:
        pass
    return files


def find_api_key() -> Tuple[str, str]:
    """(key, where it came from). Order: ComfyUI settings, APIMODELS_API_KEY, the apimodels-mcp login file,
    config.json next to this pack. The key never goes into a workflow, so sharing a workflow is safe."""
    for f in _settings_files():
        try:
            k = str(json.loads(f.read_text(encoding="utf-8")).get(SETTING_ID) or "").strip()
            if k:
                return k, "ComfyUI settings"
        except Exception:
            continue
    k = os.environ.get("APIMODELS_API_KEY", "").strip()
    if k:
        return k, "APIMODELS_API_KEY"
    for f, label in ((Path.home() / ".apimodels" / "credentials.json", "~/.apimodels/credentials.json"),
                     (PACK_DIR.parent / "config.json", "config.json")):
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            k = str(d.get("api_key") or d.get("apiKey") or "").strip()
            if k:
                return k, label
        except Exception:
            continue
    return "", ""


def require_api_key() -> str:
    k, _ = find_api_key()
    if not k:
        raise ApiModelsError(
            "No APIMODELS API key yet. Open ComfyUI Settings -> APIMODELS and paste your key (sk_...), "
            f"or set the APIMODELS_API_KEY environment variable. Create a key at {KEYS_URL}"
        )
    return k


# ── HTTP ───────────────────────────────────────────────────────────────────────────────────────────

def _error_text(status: int, raw: bytes) -> str:
    msg = ""
    try:
        j = json.loads(raw.decode("utf-8", errors="replace"))
        err = j.get("error")
        msg = (err.get("message") if isinstance(err, dict) else err) or j.get("msg") or j.get("message") or ""
    except Exception:
        msg = raw.decode("utf-8", errors="replace")[:300]
    if status == 401:
        return f"The APIMODELS API key was rejected (deleted or mistyped). Check it in Settings -> APIMODELS. ({msg})"
    if status == 402:
        return f"Not enough APIMODELS balance for this request; nothing was charged. Top up at {TOP_UP_URL}"
    if status == 403 and "limit" in str(msg).lower():
        return f"{msg}"
    return f"HTTP {status}: {msg}" if msg else f"HTTP {status}"


def request(method: str, path: str, body: Any = None, *, key: Optional[str] = None, timeout: float = 60,
            raw_body: Optional[bytes] = None, content_type: Optional[str] = None, resend_ok: bool = True,
            rounds: int = 2) -> Any:
    """One API request. Retries and the backup addresses are in apimodels_net.py (why: see the top of that file).
    resend_ok=False for a request that costs money each time it arrives (an LLM call): it is sent again only
    when it certainly did not arrive. Generations go through run_task, which never submits one twice."""
    url = path if path.startswith("http") else f"{API_BASE}{path}"
    data = raw_body
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        content_type = "application/json"
    try:
        status, raw = net.request(method, url, key or "", USER_AGENT, data, content_type, timeout, resend_ok, rounds)
    except net.Unreachable as e:
        raise ApiModelsUnreachable(str(e)) from None
    if status >= 400:
        raise ApiModelsError(_error_text(status, raw))
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        raise ApiModelsError(f"Unexpected answer from {url.split('?')[0]}: {raw[:200]!r}") from None


def download(url: str, timeout: float = 120) -> bytes:
    """A result file. `timeout` is per read, so a stalled line is given up on and another address is tried."""
    try:
        return net.download(url, USER_AGENT, timeout=min(timeout, 120))
    except Exception as e:
        raise ApiModelsError(f"Could not download the result {url}: {e}") from None


def upload(data: bytes, filename: str, key: str, content_type: Optional[str] = None) -> str:
    """Upload an input file (image / video / audio) and return its public URL (temporary task input)."""
    ctype = content_type or mimetypes.guess_type(filename)[0] or "application/octet-stream"
    boundary = f"----apimodels{uuid.uuid4().hex}"
    head = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
            f"Content-Type: {ctype}\r\n\r\n").encode("utf-8")
    body = head + data + f"\r\n--{boundary}--\r\n".encode("utf-8")
    j = request("POST", "/files", key=key, raw_body=body, content_type=f"multipart/form-data; boundary={boundary}", timeout=300)
    url = (j.get("data") or {}).get("publicUrl")
    if not url:
        raise ApiModelsError(f"Upload of {filename} failed: {j.get('msg') or j}")
    return url


# ── Model catalog ──────────────────────────────────────────────────────────────────────────────────

ENDPOINTS = {
    "image": "/v1/images/generations",
    "video": "/v1/video/generations",
    "audio": "/v1/audio/generations",
    "chat": "/v1/chat/completions",
}
# Shown first in each dropdown; the rest follow alphabetically.
FEATURED = {
    "image": ["nano-banana-3", "doubao-seedream-5-5", "muse-image-2", "gpt-image-2", "gpt-image-2.6-flare",
              "gpt-image-2.6-sunburst", "nano-banana-2-1", "gemini-3-pro-image", "doubao-seedream-5-0-pro",
              "flux-2-klein-4b", "kling-image-4.0"],
    "video": ["seedance-2.6", "seedance-2.6-flash", "seedance-2.0-mini", "dreamina-seedance-2-0-mini",
              "seedance-2.0-fast", "seedance-2.0", "kling-4.5", "muse-video-2", "pixverse-v7", "happywan",
              "veo-3.1-lite", "grok-imagine-video-1.5"],
    "audio": ["seed-tts-3.0", "minimax-speech-2.8-hd", "fish-s2.1-pro", "suno-v5", "eleven-sfx-v3", "kling-tts"],
    "chat": ["gemini-3-flash-preview", "gpt-6.3-astra", "claude-sonnet-5-5", "deepseek-v4-flash"],
}
_CACHE_FILE = PACK_DIR / ".catalog_cache.json"
_CACHE_TTL = 6 * 3600
_catalog: Optional[Dict[str, List[str]]] = None
_catalog_lock = threading.Lock()


def _order(kind: str, ids: List[str]) -> List[str]:
    seen = set(ids)
    first = [m for m in FEATURED.get(kind, []) if m in seen]
    return first + sorted(m for m in seen if m not in first)


def _fetch_catalog() -> Dict[str, List[str]]:
    j = request("GET", "/models", timeout=5, rounds=1)  # runs while ComfyUI starts: do not hold it up when offline
    items = j.get("data") if isinstance(j, dict) else j
    out: Dict[str, List[str]] = {k: [] for k in ENDPOINTS}
    for it in items or []:
        for kind, ep in ENDPOINTS.items():
            if it.get("endpoint") == ep and it.get("id"):
                out[kind].append(str(it["id"]))
    if not out["image"]:
        raise ApiModelsError("empty catalog")
    return out


def models(kind: str) -> List[str]:
    """Model ids for one node. Live catalog (cached 6 h on disk) merged with the bundled list, so a model
    saved in an older workflow stays selectable even when the live list cannot be fetched."""
    global _catalog
    with _catalog_lock:
        if _catalog is None:
            bundled = json.loads((PACK_DIR / "catalog_fallback.json").read_text(encoding="utf-8"))
            live: Optional[Dict[str, List[str]]] = None
            try:
                c = json.loads(_CACHE_FILE.read_text(encoding="utf-8"))
                if time.time() - c.get("at", 0) < _CACHE_TTL:
                    live = c["models"]
            except Exception:
                pass
            if live is None and os.environ.get("APIMODELS_OFFLINE") != "1":
                try:
                    live = _fetch_catalog()
                    _CACHE_FILE.write_text(json.dumps({"at": time.time(), "models": live}), encoding="utf-8")
                except Exception:
                    live = None
            _catalog = {k: _order(k, list(set(bundled.get(k, [])) | set((live or {}).get(k, [])))) for k in ENDPOINTS}
        return list(_catalog.get(kind) or ["(no models)"])


# ── Tasks ──────────────────────────────────────────────────────────────────────────────────────────

TYPICAL_S = {"images": 60, "video": 240, "audio": 30}
TIMEOUT_S = {"images": 15 * 60, "video": 45 * 60, "audio": 15 * 60}


def _interrupted() -> None:
    try:
        import comfy.model_management as mm  # type: ignore

        mm.throw_exception_if_processing_interrupted()
    except ImportError:
        pass


def _progress_bar(total: int) -> Callable[[int], None]:
    try:
        import comfy.utils  # type: ignore

        bar = comfy.utils.ProgressBar(total)
        return lambda v: bar.update_absolute(min(v, total - 1), total)
    except Exception:
        return lambda v: None


def run_task(kind: str, body: Dict[str, Any], key: str, poll_s: float = 3.0) -> Dict[str, Any]:
    """Submit to /v1/{kind}/generations and wait. Returns {taskId, urls, result}. Cancel in ComfyUI stops
    waiting (the task itself keeps running on our side and is billed only if it completes)."""
    payload = dict(body)
    if kind == "images":
        payload.setdefault("async", True)
        payload.setdefault("response_format", "url")
    try:
        created = net.submit(f"{API_BASE}/{kind}/generations", key, payload, USER_AGENT)
    except net.ApiError as e:
        raise ApiModelsError(_error_text(e.status, e.body.encode("utf-8"))) from None
    except net.Unreachable as e:
        raise ApiModelsUnreachable(str(e)) from None
    except RuntimeError as e:
        raise ApiModelsError(str(e)) from None
    data = created.get("data") if isinstance(created, dict) else None
    if isinstance(data, list):  # OpenAI-style synchronous answer
        urls = [d.get("url") for d in data if isinstance(d, dict) and d.get("url")]
        if urls:
            return {"taskId": "", "urls": urls, "result": {}}
    task_id = str((data or {}).get("taskId") or "").strip()
    if not task_id:
        raise ApiModelsError(f"No task id in the answer: {json.dumps(created)[:300]}")
    started = time.time()
    typical = TYPICAL_S[kind]
    bar = _progress_bar(100)
    silent_since = 0.0
    while True:
        _interrupted()
        try:
            d = (request("GET", f"/{kind}/generations?task_id={urllib.parse.quote(task_id)}", key=key, timeout=15).get("data") or {})
            silent_since = 0.0
        except ApiModelsUnreachable as e:
            # The task goes on on our side: a bad minute on the line must not lose it.
            silent_since = silent_since or time.time()
            if time.time() - silent_since > 180:
                raise ApiModelsError(f"{e} Task {task_id} is still running; its result will be in your APIMODELS console.") from None
            d = {}
        state = str(d.get("state") or "").lower()
        if state == "completed":
            bar(100)
            result = d.get("resultJson")
            if isinstance(result, str):
                try:
                    result = json.loads(result)
                except Exception:
                    result = {}
            return {"taskId": task_id, "urls": [str(u) for u in d.get("resultUrls") or []], "result": result or {}}
        if state == "failed":
            raise ApiModelsError(f"Task {task_id} failed: {d.get('failMsg') or d.get('failCode') or 'unknown error'} (failed tasks are not charged)")
        elapsed = time.time() - started
        if elapsed > TIMEOUT_S[kind]:
            raise ApiModelsError(f"Task {task_id} is still running after {int(elapsed)} s; its result will be in your APIMODELS console when it finishes.")
        # creeps toward 95% around the typical time, never claims done early
        bar(int(95 * (1 - 0.5 ** (elapsed / typical * 2))))
        for _ in range(int(poll_s * 4)):
            _interrupted()
            time.sleep(0.25)


def task_cost(task_id: str, key: str) -> Optional[float]:
    """What the task actually cost (USD), from GET /v1/records/{id}; None if not settled yet."""
    if not task_id:
        return None
    for _ in range(3):
        try:
            d = request("GET", f"/records/{urllib.parse.quote(task_id)}", key=key, timeout=20).get("data") or {}
            if d.get("settled") is not False and d.get("credits") is not None:
                return float(d["credits"])
        except Exception:
            return None
        time.sleep(1.0)
    return None


def balance(key: str) -> Dict[str, Any]:
    return request("GET", "/balance", key=key, timeout=20).get("data") or {}


def usd(v: Any) -> str:
    """$2.50, $0.03, $0.0315 — two decimals at least, four at most."""
    try:
        s = f"{float(v):.4f}".rstrip("0")
    except Exception:
        return "-"
    whole, _, frac = s.partition(".")
    return f"${whole}.{frac.ljust(2, '0')}"


def info_line(task_id: str, key: str) -> str:
    """'task t1 · charged $0.03 · balance $4.97 left' — best effort, never fails the node."""
    parts = [f"task {task_id}"] if task_id else []
    cost = task_cost(task_id, key)
    if cost is not None:
        parts.append(f"charged {usd(cost)}")
    try:
        b = balance(key)
        parts.append(f"balance {usd(b.get('spendable', b.get('balance')))} left")
    except Exception:
        pass
    return " · ".join(parts)
