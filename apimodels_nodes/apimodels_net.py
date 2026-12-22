"""Network layer of the APIMODELS ComfyUI nodes (standard library only).

Why this file exists. From some networks (mainland China without a VPN in particular) a few percent of
the requests to api.apimodels.app / r2.apimodels.app get no answer, and on some lines one address never
answers at all. One generation needs dozens of requests in a row (submit, a status check every few
seconds, the download), so without retries nearly every run died on one of them.

What it does:
  * every request is retried, and when the main address does not answer, the same API is reached
    through two other addresses of ours (the one that worked is remembered for half an hour):
        API    api.apimodels.app/v1  ->  apimodels.app/api/v1  ->  cn.apimodels.app/api/v1
        files  r2.apimodels.app/     ->  cn.apimodels.app/_r2/ ->  apimodels.app/_r2/
  * a generation is never submitted twice by accident. A submit is sent again only when it certainly
    did not arrive. When it was sent and no answer came back, the account's records are read first:
    if the task started it is picked up, and only if nothing started is it sent again.
  * a proxy that is configured on the machine but not running (a VPN client that is switched off)
    is bypassed with a direct connection.
"""

from __future__ import annotations

import http.client
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional, Tuple

API_ROUTES = ["https://api.apimodels.app/v1", "https://apimodels.app/api/v1", "https://cn.apimodels.app/api/v1"]
FILE_ROUTES = ["https://r2.apimodels.app/", "https://cn.apimodels.app/_r2/", "https://apimodels.app/_r2/"]
KEEP_ROUTE_S = 1800  # how long the address that worked stays first choice
RECORDS_URL = "https://apimodels.app/console/records"
# After a submit without an answer: look in the records every CHECK_EVERY_S, until CHECK_FOR_S after sending
# (and at least CHECK_AFTER_FAIL_S after the failure), before deciding that nothing started. Generous on purpose:
# our side stores inline images before it creates the task, which can take several seconds.
CHECK_EVERY_S, CHECK_FOR_S, CHECK_AFTER_FAIL_S = 3.0, 45.0, 20.0

# An error page that is not JSON comes from a gateway in between, not from the API. With these statuses the
# request was certainly not processed (sending it again is safe); with any other 5xx that cannot be told.
_NOT_PROCESSED = {408, 413, 429, 503, 521, 522, 523, 525, 526, 530}


class ApiError(RuntimeError):
    """The API answered with an error (wrong key, no balance, bad parameter ...)."""

    def __init__(self, status: int, body: bytes):
        self.status = status
        text = body.decode("utf-8", errors="replace").strip()
        self.body = "" if text.startswith("<") else text[:2000]  # a gateway's HTML page says nothing useful
        super().__init__(f"APIMODELS HTTP {status}: {self.body}" if self.body else f"APIMODELS HTTP {status}")


class Unreachable(RuntimeError):
    """No address answered."""


class _NotSent(Exception):
    """The request did not reach the server (connecting or sending failed)."""


class _Unsure(Exception):
    """The request was sent and no usable answer came back."""

    route = -1


_lock = threading.Lock()
_state: Dict[str, Any] = {"api": (0, 0.0), "file": (0, 0.0), "direct": False}
_direct_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _routes(kind: str) -> List[str]:
    return API_ROUTES if kind == "api" else FILE_ROUTES


def _candidates(url: str, kind: str) -> List[Tuple[int, str]]:
    """The same request on every address, the one that worked last first: [(route number, url)]."""
    routes = _routes(kind)
    for base in routes:
        if url.startswith(base) and (kind == "file" or url[len(base):len(base) + 1] in ("", "/", "?")):
            rest = url[len(base):]
            with _lock:
                first, until = _state[kind]
            if time.time() > until or first >= len(routes):
                first = 0
            order = [first] + [i for i in range(len(routes)) if i != first]
            return [(i, routes[i] + rest) for i in order]
    return [(-1, url)]  # not one of our addresses (a result on another host): no other way to it


def _worked(kind: str, route: int, direct: bool) -> None:
    with _lock:
        if route >= 0:
            _state[kind] = (route, time.time() + KEEP_ROUTE_S)
        _state["direct"] = direct


def _has_proxy() -> bool:
    try:
        p = urllib.request.getproxies()
        return bool(p.get("https") or p.get("http") or p.get("all"))
    except Exception:
        return False


def _host(url: str) -> str:
    return urllib.parse.urlsplit(url).netloc


def _attempt(method: str, url: str, headers: Dict[str, str], data: Optional[bytes], timeout: float,
             direct: bool, sink: Any = None) -> Tuple[int, Any, bytes]:
    """One request to one address. (status, headers, body); with `sink`, a 200 body is written there."""
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    opener = _direct_opener.open if direct else urllib.request.urlopen
    try:
        with opener(req, timeout=timeout) as resp:
            if sink is None:
                return resp.status, resp.headers, resp.read()
            expected = resp.headers.get("Content-Length")
            got = 0
            while True:
                chunk = resp.read(256 * 1024)
                if not chunk:
                    break
                sink.write(chunk)
                got += len(chunk)
            if expected and expected.isdigit() and got != int(expected):
                raise http.client.IncompleteRead(b"", int(expected) - got)
            return resp.status, resp.headers, b""
    except urllib.error.HTTPError as e:
        try:
            body = e.read()
        except Exception:
            body = b""
        return e.code, e.headers, body
    except urllib.error.URLError as e:  # raised only while connecting / sending: the server got nothing
        raise _NotSent(str(e.reason)) from None
    except (OSError, http.client.HTTPException) as e:  # time-out, reset or cut off while waiting for the answer
        raise _Unsure(f"{type(e).__name__}: {e}".rstrip(": ")) from None


def _send(method: str, url: str, headers: Dict[str, str], data: Optional[bytes], timeout: float, kind: str,
          resend_ok: bool, sink_factory: Any = None, rounds: int = 2) -> Tuple[int, Any, bytes]:
    """One request, tried on every address (`rounds` times round). Returns the first real answer.

    resend_ok=False (submitting a generation): stops with _Unsure as soon as a request may have been
    processed, so the caller can check before anything is sent a second time."""
    cands = _candidates(url, kind)
    with _lock:
        direct_first = bool(_state["direct"])
    modes = [direct_first] + ([not direct_first] if _has_proxy() else [])
    problems: List[str] = []
    last_http: Optional[Tuple[int, bytes]] = None
    for direct in modes:
        reached = False
        for rnd in range(rounds):
            for route, u in cands:
                sink = sink_factory() if sink_factory else None
                try:
                    status, hdrs, body = _attempt(method, u, headers, data, timeout, direct, sink)
                except _NotSent as e:
                    problems.append(f"{_host(u)}: {e}")
                    continue
                except _Unsure as e:
                    reached = True
                    if not resend_ok:
                        raise _unsure(f"{_host(u)}: {e}", route) from None
                    problems.append(f"{_host(u)}: {e}")
                    continue
                reached = True
                if status < 400:
                    _worked(kind, route, direct)
                    return status, hdrs, body
                from_api = kind == "api" and body.lstrip()[:1] in (b"{", b"[")
                if from_api and status != 413:
                    if status == 429 or (status >= 500 and method == "GET"):
                        problems.append(f"{_host(u)}: HTTP {status}")
                        last_http = (status, body)
                        continue
                    _worked(kind, route, direct)
                    return status, hdrs, body  # the API's own answer (wrong key, no balance, bad parameter ...)
                if status < 500 or status in _NOT_PROCESSED or resend_ok:
                    problems.append(f"{_host(u)}: HTTP {status}")
                    last_http = (status, body)
                    continue
                raise _unsure(f"{_host(u)}: HTTP {status}", route)
            if rnd + 1 < rounds:
                time.sleep(1.5)
        if reached:
            break  # the other mode (with / without the proxy) is only for "could not connect at all"
    if last_http:
        raise ApiError(*last_http)
    seen: List[str] = []
    for p in problems:
        if p not in seen:
            seen.append(p)
    raise Unreachable(
        "Could not reach APIMODELS (" + "; ".join(seen[-4:]) + "). Check the network or the proxy settings "
        "of the machine that runs ComfyUI."
    )


def _unsure(msg: str, route: int) -> _Unsure:
    e = _Unsure(msg)
    e.route = route
    return e


def _headers(key: str, ua: str, json_body: bool = False) -> Dict[str, str]:
    h = {"User-Agent": ua, "Accept": "application/json"}
    if key:
        h["Authorization"] = f"Bearer {key}"
    if json_body:
        h["Content-Type"] = "application/json"
    return h


def _json(status: int, body: bytes, url: str) -> Dict[str, Any]:
    if status >= 400:
        raise ApiError(status, body)
    try:
        return json.loads(body.decode("utf-8"))
    except Exception:
        raise RuntimeError(f"Unexpected answer from {_host(url)}: {body[:200]!r}") from None


def get_json(url: str, key: str, ua: str, timeout: float = 15, patience: float = 0) -> Dict[str, Any]:
    """GET that survives a bad line. `patience`: keep trying this many seconds when nothing answers
    (status checks of a running task: the task goes on on our side, so one bad minute must not lose it)."""
    give_up = time.time() + patience
    while True:
        try:
            status, _, body = _send("GET", url, _headers(key, ua), None, timeout, "api", True)
            return _json(status, body, url)
        except Unreachable:
            if time.time() >= give_up:
                raise
            time.sleep(5)
        except ApiError as e:
            if e.status < 500 and e.status != 429 or time.time() >= give_up:
                raise
            time.sleep(5)


def post_json(url: str, key: str, payload: Dict[str, Any], ua: str, timeout: float = 120) -> Dict[str, Any]:
    """POST that may safely be repeated (does not start a paid task), e.g. a file upload request."""
    data = json.dumps(payload).encode("utf-8")
    status, _, body = _send("POST", url, _headers(key, ua, True), data, timeout, "api", True)
    return _json(status, body, url)


def request(method: str, url: str, key: str, ua: str, data: Optional[bytes] = None, content_type: Optional[str] = None,
            timeout: float = 60, resend_ok: bool = True, rounds: int = 2) -> Tuple[int, bytes]:
    """Any other API request: (status, body), also for error statuses. resend_ok=False for a request that costs
    money each time it arrives (not a generation: use submit for those): it is then sent again only when it
    certainly did not arrive, and Unreachable is raised when no answer came back."""
    headers = _headers(key, ua)
    if content_type:
        headers["Content-Type"] = content_type
    try:
        if not resend_ok:
            _find_route(url, key, ua)
        status, _, body = _send(method, url, headers, data, timeout, "api", resend_ok, None, rounds)
    except _Unsure as e:
        _distrust(e.route)
        raise Unreachable(f"APIMODELS did not answer ({e}). Check the network of the machine that runs ComfyUI.") from None
    except ApiError as e:  # every address gave the same refusal (rate limit, body too large ...)
        return e.status, e.body.encode("utf-8")
    return status, body


def _api_base(url: str) -> Optional[str]:
    for base in API_ROUTES:
        if url.startswith(base):
            return API_ROUTES[0]
    return None


def _find_route(url: str, key: str, ua: str) -> None:
    """Before a request that must not be sent twice: when no address is known to work, a tiny free request
    finds one that answers (and a wrong key is rejected before anything is sent)."""
    with _lock:
        known = time.time() <= _state["api"][1]
    base = _api_base(url)
    if base and not known:
        get_json(f"{base}/balance", key, ua)


def _distrust(route: int) -> None:
    """That address went silent: start from the next one."""
    if route >= 0:
        with _lock:
            _state["api"] = ((route + 1) % len(API_ROUTES), time.time() + KEEP_ROUTE_S)


def _norm(s: Any) -> str:
    return " ".join(str(s or "").split())[:300]


def _started_task(endpoint: str, key: str, payload: Dict[str, Any], sent_at: float, failed_at: float, ua: str) -> Optional[str]:
    """After a submit without an answer: the id of the task if it started, None if it did not.
    Raises when that cannot be told (then nothing may be sent again)."""
    base = _api_base(endpoint)
    if not base:
        raise Unreachable("no answer")
    want = _norm(payload.get("prompt") or payload.get("text"))
    look_until = max(failed_at + CHECK_AFTER_FAIL_S, sent_at + CHECK_FOR_S)  # time for our side to create the task
    while True:
        time.sleep(CHECK_EVERY_S)
        for _ in range(2):  # a slow first try (it had to find a working address) is repeated on that address
            asked = time.time()
            status, hdrs, body = _send("GET", f"{base}/records?limit=10", _headers(key, ua), None, 15, "api", True)
            answered = time.time()
            if answered - asked <= 3:
                break
        rows = (_json(status, body, base).get("data") or {}).get("records") or []
        # Our clock and the server's may differ, so "created after I sent it" is counted on the server's clock:
        # its time now (Date header) minus the seconds that passed here since the submit.
        try:
            now_ms = parsedate_to_datetime(hdrs.get("Date")).timestamp() * 1000
        except Exception:
            now_ms = answered * 1000
        window_ms = (answered - sent_at + 2) * 1000
        fresh = [r for r in rows if isinstance(r, dict) and now_ms - float(r.get("created_at") or 0) <= window_ms]
        for r in fresh:
            if _norm(r.get("prompt")) == want and r.get("task_id"):
                return str(r["task_id"])
        if fresh:
            raise Unreachable("another new task is in the records")
        if time.time() >= look_until:
            return None


def submit(endpoint: str, key: str, payload: Dict[str, Any], ua: str, timeout: float = 120) -> Dict[str, Any]:
    """Start a generation: POST `payload` to `endpoint`, return the parsed answer ({"data": {"taskId": ...}}).
    Never starts the same generation twice (see the top of this file)."""
    _find_route(endpoint, key, ua)
    data = json.dumps(payload).encode("utf-8")
    for again in range(2):
        sent_at = time.time()
        try:
            status, _, body = _send("POST", endpoint, _headers(key, ua, True), data, timeout, "api", False)
            return _json(status, body, endpoint)
        except _Unsure as e:
            why = str(e)
            _distrust(e.route)
            try:
                task_id = _started_task(endpoint, key, payload, sent_at, time.time(), ua)
            except Exception:
                task_id = ""
            if task_id:
                return {"data": {"taskId": task_id, "state": "pending"}, "recovered": True}
            if task_id is None and again == 0:
                continue  # it certainly did not start: send it once more
            if task_id is None:
                raise Unreachable(f"APIMODELS did not answer ({why}). Nothing was started and nothing was charged; try again.") from None
            raise RuntimeError(
                f"The request was sent but no answer came back ({why}), and it is not clear whether the task started. "
                f"Look at {RECORDS_URL} before running again, so the same generation is not paid twice."
            ) from None
    raise RuntimeError("unreachable")


def download(url: str, ua: str, timeout: float = 60, to_path: Optional[str] = None) -> bytes:
    """Download a result. Returns the bytes, or writes them to `to_path` (and returns b"")."""
    import io

    headers = {"User-Agent": ua}
    if to_path is None:
        box: Dict[str, Any] = {}

        def factory() -> Any:
            box["buf"] = io.BytesIO()
            return box["buf"]

        status, _, body = _send("GET", url, headers, None, timeout, "file", True, factory)
        if status >= 400:
            raise ApiError(status, body)
        return box["buf"].getvalue()
    part = f"{to_path}.part"
    opened: List[Any] = []

    def file_factory() -> Any:
        for f in opened:
            f.close()
        f = open(part, "wb")
        opened[:] = [f]
        return f

    done = False
    try:
        status, _, body = _send("GET", url, headers, None, timeout, "file", True, file_factory)
        if status >= 400:
            raise ApiError(status, body)
        done = True
    finally:
        for f in opened:
            f.close()
        if not done:
            try:
                os.remove(part)
            except OSError:
                pass
    os.replace(part, to_path)
    return b""
