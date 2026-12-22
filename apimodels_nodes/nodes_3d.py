"""
Zero-VRAM ComfyUI nodes for unified 3D generation via POST https://api.apimodels.app/v1/3d/generations.
Supports all 7 production 3D models:
  1. APIMODELS_Hunyuan3D  — hunyuan-3d-3.6 & hunyuan-3d-3.6-flash
  2. APIMODELS_Tripo3D    — tripo-h3.5, tripo-h3.1, tripo-p1, tripo-p2
  3. APIMODELS_Seed3D     — seed3d-3.0 (5 geometry tiers, 7 formats incl. 3MF & USD)
"""

from __future__ import annotations

import base64
import io
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

ENDPOINT = "https://api.apimodels.app/v1/3d/generations"


def _resolve_api_key(api_key: str) -> str:
    key = (api_key or "").strip() or os.environ.get("APIMODELS_API_KEY", "").strip()
    if not key:
        cred = Path.home() / ".apimodels" / "credentials.json"
        if cred.is_file():
            try:
                data = json.loads(cred.read_text(encoding="utf-8"))
                key = str(data.get("apiKey") or data.get("api_key") or "").strip()
            except Exception:
                pass
    if not key:
        raise ValueError(
            "Missing APIMODELS API key. Paste your key into api_key or set APIMODELS_API_KEY. "
            "Docs: https://apimodels.app/compare/ai-3d-api-comparison"
        )
    return key


def _output_dir() -> Path:
    try:
        import folder_paths  # type: ignore
        out = Path(folder_paths.get_output_directory()) / "apimodels_3d"
    except Exception:
        out = Path.cwd() / "output" / "apimodels_3d"
    out.mkdir(parents=True, exist_ok=True)
    return out


def _tensor_to_data_uri(image_tensor: Any) -> str:
    import numpy as np  # type: ignore
    from PIL import Image  # type: ignore

    arr = image_tensor
    if hasattr(arr, "cpu"):
        arr = arr.cpu().numpy()
    if arr.ndim == 4:
        arr = arr[0]
    arr = np.clip(arr * 255.0, 0, 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _api_json(url: str, key: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"APIMODELS HTTP {exc.code}: {body}") from exc


def _submit_and_download(payload: Dict[str, Any], key: str, poll_interval: int, max_wait: int, ext_hint: str = "glb") -> Tuple[str, str, str, str]:
    created = _api_json(ENDPOINT, key, payload)
    if created.get("code") != 200:
        raise RuntimeError(f"Validation error ($0 billed): {created.get('msg')}")
    task_id = created["data"]["taskId"]

    deadline = time.time() + max_wait
    while time.time() < deadline:
        polled = _api_json(f"{ENDPOINT}?task_id={task_id}", key)
        data = polled.get("data") or {}
        state = data.get("state")
        if state == "completed":
            urls = data.get("resultUrls") or []
            primary_url = urls[0] if urls else ""
            raw_json = data.get("resultJson") or "{}"
            parsed = json.loads(raw_json) if isinstance(raw_json, str) else raw_json
            files_map = parsed.get("files") or {}
            local_path = ""
            if primary_url:
                suffix = Path(primary_url.split("?")[0]).suffix or f".{ext_hint}"
                target = _output_dir() / f"{payload['model']}_{task_id}{suffix}"
                urllib.request.urlretrieve(primary_url, target)
                local_path = str(target)
            return (local_path, primary_url, json.dumps(files_map, ensure_ascii=False), task_id)
        if state == "failed":
            raise RuntimeError(f"3D generation failed ($0 refunded): {data.get('failMsg')}")
        time.sleep(max(5, poll_interval))

    raise TimeoutError(f"Task {task_id} still running after {max_wait}s; poll GET {ENDPOINT}?task_id={task_id}")


class APIMODELS_Hunyuan3D:
    CATEGORY = "APIMODELS/3D"
    FUNCTION = "generate"
    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("local_glb_path", "primary_url", "files_json", "task_id")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (["hunyuan-3d-3.6", "hunyuan-3d-3.6-flash"], {"default": "hunyuan-3d-3.6"}),
                "texture": ("BOOLEAN", {"default": True}),
                "texture_quality": (["2k", "4k", "8k"], {"default": "4k"}),
                "extra_format": (["none", "fbx", "stl", "usdz"], {"default": "none"}),
                "face_limit": ("INT", {"default": 200000, "min": 1000, "max": 2000000, "step": 10000}),
                "pbr": ("BOOLEAN", {"default": True}),
            },
            "optional": {
                "image": ("IMAGE",),
                "image_url": ("STRING", {"default": ""}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "style": (["none", "qinghuaci", "china_style", "sculpture", "cartoon", "cyberpunk"], {"default": "none"}),
                "api_key": ("STRING", {"default": ""}),
                "poll_interval_sec": ("INT", {"default": 15, "min": 5, "max": 60}),
                "max_wait_sec": ("INT", {"default": 600, "min": 60, "max": 1200}),
            },
        }

    def generate(
        self,
        model: str,
        texture: bool,
        texture_quality: str,
        extra_format: str,
        face_limit: int,
        pbr: bool,
        image: Any = None,
        image_url: str = "",
        prompt: str = "",
        style: str = "none",
        api_key: str = "",
        poll_interval_sec: int = 15,
        max_wait_sec: int = 600,
    ):
        key = _resolve_api_key(api_key)
        payload: Dict[str, Any] = {"model": model, "texture": texture, "face_limit": face_limit}
        if image is not None:
            payload["image_url"] = _tensor_to_data_uri(image)
        elif image_url.strip():
            payload["image_url"] = image_url.strip()
        elif prompt.strip():
            payload["prompt"] = prompt.strip()
            if style != "none":
                payload["style"] = style
        else:
            raise ValueError("Provide one of image tensor, image_url, or prompt.")

        if texture:
            payload["texture_quality"] = "4k" if (model == "hunyuan-3d-3.6-flash" and texture_quality == "8k") else texture_quality
            payload["pbr"] = pbr
            if extra_format != "none" and model == "hunyuan-3d-3.6":
                payload["format"] = extra_format
        return _submit_and_download(payload, key, poll_interval_sec, max_wait_sec, "glb")


class APIMODELS_Tripo3D:
    CATEGORY = "APIMODELS/3D"
    FUNCTION = "generate"
    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("local_glb_path", "primary_url", "files_json", "task_id")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (["tripo-h3.5", "tripo-h3.1", "tripo-p1", "tripo-p2"], {"default": "tripo-h3.5"}),
                "texture": ("BOOLEAN", {"default": True}),
                "texture_quality": (["standard", "detailed", "8k"], {"default": "standard"}),
                "geometry_quality": (["standard", "detailed"], {"default": "standard"}),
                "quad": ("BOOLEAN", {"default": False}),
                "smart_low_poly": ("BOOLEAN", {"default": False}),
                "generate_parts": ("BOOLEAN", {"default": False}),
            },
            "optional": {
                "image": ("IMAGE",),
                "image_url": ("STRING", {"default": ""}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "face_limit": ("INT", {"default": 0, "min": 0, "max": 5000000}),
                "api_key": ("STRING", {"default": ""}),
                "poll_interval_sec": ("INT", {"default": 15, "min": 5, "max": 60}),
                "max_wait_sec": ("INT", {"default": 600, "min": 60, "max": 1200}),
            },
        }

    def generate(
        self,
        model: str,
        texture: bool,
        texture_quality: str,
        geometry_quality: str,
        quad: bool,
        smart_low_poly: bool,
        generate_parts: bool,
        image: Any = None,
        image_url: str = "",
        prompt: str = "",
        face_limit: int = 0,
        api_key: str = "",
        poll_interval_sec: int = 15,
        max_wait_sec: int = 600,
    ):
        key = _resolve_api_key(api_key)
        payload: Dict[str, Any] = {"model": model, "texture": texture}
        if image is not None:
            payload["image_url"] = _tensor_to_data_uri(image)
        elif image_url.strip():
            payload["image_url"] = image_url.strip()
        elif prompt.strip():
            payload["prompt"] = prompt.strip()
        else:
            raise ValueError("Provide one of image tensor, image_url, or prompt.")

        if texture and model in ("tripo-h3.5", "tripo-h3.1") and texture_quality != "standard":
            payload["texture_quality"] = texture_quality
        if model in ("tripo-h3.5", "tripo-h3.1") and geometry_quality == "detailed":
            payload["geometry_quality"] = "detailed"
        if quad and model in ("tripo-h3.1", "tripo-p2") and not generate_parts:
            payload["quad"] = True
        if smart_low_poly and model == "tripo-h3.1":
            payload["smart_low_poly"] = True
        if generate_parts and model in ("tripo-h3.5", "tripo-h3.1"):
            payload["texture"] = False
            payload["generate_parts"] = True
        if face_limit > 0:
            payload["face_limit"] = face_limit
        return _submit_and_download(payload, key, poll_interval_sec, max_wait_sec, "glb")


class APIMODELS_Seed3D:
    CATEGORY = "APIMODELS/3D"
    FUNCTION = "generate"
    RETURN_TYPES = ("STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("local_model_path", "primary_url", "files_json", "task_id")

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "geometry_quality": (["low", "medium", "high", "xhigh", "ultra"], {"default": "medium"}),
                "texture": ("BOOLEAN", {"default": True}),
                "texture_quality": (["4k", "8k"], {"default": "4k"}),
                "output_format": (["glb", "obj", "fbx", "usd", "usdz", "3mf", "stl"], {"default": "glb"}),
                "geometry_detail": (["default", "micro", "smooth"], {"default": "default"}),
            },
            "optional": {
                "image": ("IMAGE",),
                "image_url": ("STRING", {"default": ""}),
                "face_limit": ("INT", {"default": 0, "min": 0, "max": 3500000}),
                "api_key": ("STRING", {"default": ""}),
                "poll_interval_sec": ("INT", {"default": 15, "min": 5, "max": 60}),
                "max_wait_sec": ("INT", {"default": 600, "min": 60, "max": 1200}),
            },
        }

    def generate(
        self,
        geometry_quality: str,
        texture: bool,
        texture_quality: str,
        output_format: str,
        geometry_detail: str,
        image: Any = None,
        image_url: str = "",
        face_limit: int = 0,
        api_key: str = "",
        poll_interval_sec: int = 15,
        max_wait_sec: int = 600,
    ):
        key = _resolve_api_key(api_key)
        payload: Dict[str, Any] = {
            "model": "seed3d-3.0",
            "geometry_quality": geometry_quality,
            "format": output_format,
            "texture": False if output_format == "stl" else texture,
        }
        if image is not None:
            payload["image_url"] = _tensor_to_data_uri(image)
        elif image_url.strip():
            payload["image_url"] = image_url.strip()
        else:
            raise ValueError("Seed3D 3.0 is image-to-3D only: connect an IMAGE tensor or pass image_url.")

        if payload["texture"]:
            payload["texture_quality"] = texture_quality
        if geometry_detail != "default" and geometry_quality in ("high", "xhigh", "ultra"):
            payload["geometry_detail"] = geometry_detail
        if face_limit > 0:
            payload["face_limit"] = face_limit
        return _submit_and_download(payload, key, poll_interval_sec, max_wait_sec, output_format)


NODE_CLASS_MAPPINGS = {
    "APIMODELS_Hunyuan3D": APIMODELS_Hunyuan3D,
    "APIMODELS_Tripo3D": APIMODELS_Tripo3D,
    "APIMODELS_Seed3D": APIMODELS_Seed3D,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "APIMODELS_Hunyuan3D": "APIMODELS Hunyuan 3D (3.6 / Flash)",
    "APIMODELS_Tripo3D": "APIMODELS Tripo 3D (H3.5 / H3.1 / P1 / P2)",
    "APIMODELS_Seed3D": "APIMODELS Seed3D 3.0 (7 Formats incl. 3MF/USD)",
}
