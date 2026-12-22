"""APIMODELS nodes for ComfyUI: image, video, audio and text generation on every hosted model, plus balance
and API key quota. Nothing runs on your GPU; each call is billed to your APIMODELS prepaid balance, and
failed tasks are not charged."""

from __future__ import annotations

import io
import json
import time
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import client
from .client import ApiModelsError

CATEGORY = "APIMODELS"
IMAGE_RATIOS = ["auto", "1:1", "16:9", "9:16", "4:3", "3:4", "3:2", "2:3", "4:5", "5:4", "21:9"]
IMAGE_RES = ["auto", "1K", "2K", "4K"]
VIDEO_RATIOS = ["auto", "16:9", "9:16", "1:1", "4:3", "3:4", "21:9"]
VIDEO_RES = ["auto", "480p", "720p", "768p", "1080p", "2k", "4K"]
TRISTATE = ["model default", "on", "off"]
SEED_TIP = "Changing the seed runs the node again (ComfyUI caches results with identical inputs). It is not sent to the model; put {\"seed\": n} in extra_json for models that take one."
EXTRA_TIP = "Optional JSON object passed to the API as-is, for model-specific options (see the model's page on apimodels.app/docs), e.g. {\"quality\": \"high\"}."


# ── helpers ────────────────────────────────────────────────────────────────────────────────────────

def _extra(extra_json: str) -> Dict[str, Any]:
    s = (extra_json or "").strip()
    if not s:
        return {}
    try:
        v = json.loads(s)
    except json.JSONDecodeError as e:
        raise ApiModelsError(f"extra_json is not valid JSON: {e}") from None
    if not isinstance(v, dict):
        raise ApiModelsError("extra_json must be a JSON object, e.g. {\"quality\": \"high\"}")
    return v


def _png_bytes(frame: Any) -> bytes:
    import numpy as np
    from PIL import Image

    arr = frame.detach().cpu().numpy()
    img = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _upload_images(images: Any, key: str, limit: int = 16) -> List[str]:
    if images is None:
        return []
    batch = images if images.dim() == 4 else images.unsqueeze(0)
    if batch.shape[0] > limit:
        raise ApiModelsError(f"At most {limit} input images; got {batch.shape[0]}.")
    return [client.upload(_png_bytes(batch[i]), f"comfyui-input-{i + 1}.png", key, "image/png") for i in range(batch.shape[0])]


def _upload_mask(mask: Any, key: str) -> str:
    import numpy as np
    from PIL import Image

    arr = mask.detach().cpu().numpy()
    while arr.ndim > 2:
        arr = arr[0]
    img = Image.fromarray(np.where(arr > 0.5, 255, 0).astype(np.uint8), mode="L")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return client.upload(buf.getvalue(), "comfyui-mask.png", key, "image/png")


def _wav_bytes(audio: Dict[str, Any]) -> bytes:
    import numpy as np

    wf = audio["waveform"]
    wf = wf[0] if wf.dim() == 3 else wf  # [channels, samples]
    pcm = (np.clip(wf.detach().cpu().numpy().T, -1, 1) * 32767).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(pcm.shape[1] if pcm.ndim > 1 else 1)
        w.setsampwidth(2)
        w.setframerate(int(audio["sample_rate"]))
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


VIDEO_UPLOAD_MAX = 100 * 1024 * 1024  # what POST /v1/files takes for a video


def _upload_video(video: Any, key: str) -> str:
    """A ComfyUI VIDEO (Load Video, or the output of another video node) -> a URL the API can read."""
    import mimetypes
    import tempfile

    name, data = "comfyui-video.mp4", None
    try:
        src = video.get_stream_source()  # the file as it is, when the video came from a file
    except Exception:
        src = None
    if isinstance(src, str):
        name, data = "comfyui-video" + (Path(src).suffix.lower() or ".mp4"), Path(src).read_bytes()
    elif src is not None and hasattr(src, "read"):
        src.seek(0)
        data = src.read()
    if not data:  # built from frames, or an older ComfyUI: have it write an MP4
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / name
            try:
                video.save_to(str(out))
            except Exception as e:
                raise ApiModelsError(f"Could not read the connected video ({e}). Put its link in extra_json instead: {{\"video_url\": \"https://...\"}}") from None
            data = out.read_bytes()
    if len(data) > VIDEO_UPLOAD_MAX:
        raise ApiModelsError(f"The connected video is {len(data) / 1048576:.0f} MB; the limit is 100 MB. Shorten or compress it.")
    ctype = mimetypes.guess_type(name)[0] or "video/mp4"
    return client.upload(data, name, key, ctype if ctype.startswith("video/") else "video/mp4")


def _images_from_urls(urls: List[str]):
    import numpy as np
    import torch
    from PIL import Image, ImageSequence

    rgb, alpha = [], []
    size = None
    for u in urls:
        img = Image.open(io.BytesIO(client.download(u)))
        frames = [f.copy() for f in ImageSequence.Iterator(img)] if getattr(img, "is_animated", False) else [img]
        for f in frames:  # an animated GIF becomes a batch of frames
            f = f.convert("RGBA")
            if size is None:
                size = f.size
            elif f.size != size:
                f = f.resize(size, Image.LANCZOS)
            a = np.asarray(f).astype(np.float32) / 255.0
            rgb.append(a[:, :, :3])
            alpha.append(a[:, :, 3])
    if not rgb:
        raise ApiModelsError("The task finished without an image.")
    # ComfyUI masks: 1 = masked. A transparent pixel (alpha 0) is masked, like LoadImage does.
    return torch.from_numpy(np.stack(rgb)), 1.0 - torch.from_numpy(np.stack(alpha))


def _output_dir() -> Path:
    try:
        import folder_paths  # type: ignore

        base = Path(folder_paths.get_output_directory())
    except Exception:
        import tempfile

        base = Path(tempfile.gettempdir())
    d = base / "apimodels"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _save(url: str, prefix: str, default_ext: str) -> Path:
    ext = Path(url.split("?")[0]).suffix.lower() or default_ext
    path = _output_dir() / f"{prefix}_{time.strftime('%Y%m%d-%H%M%S')}_{int(time.time() * 1000) % 1000:03d}{ext}"
    path.write_bytes(client.download(url, timeout=600))
    return path


def _audio_from_file(path: Path) -> Dict[str, Any]:
    try:
        from comfy_extras.nodes_audio import load  # type: ignore

        waveform, sr = load(str(path))
    except ImportError:
        import av  # type: ignore
        import numpy as np
        import torch

        with av.open(str(path)) as c:
            stream = c.streams.audio[0]
            sr = stream.rate
            chunks = [f.to_ndarray().astype(np.float32) for f in c.decode(stream)]
        arr = np.concatenate(chunks, axis=1)
        waveform = torch.from_numpy(arr / 32768.0 if arr.max() > 1.5 else arr)
    return {"waveform": waveform.unsqueeze(0), "sample_rate": sr}


def _ui(text: str, result: tuple) -> Dict[str, Any]:
    return {"ui": {"apimodels_text": [text]}, "result": result}


# ── nodes ──────────────────────────────────────────────────────────────────────────────────────────

class APIMODELSImage:
    DESCRIPTION = "Generate or edit images with any APIMODELS image model (Nano Banana 3, GPT Image 2, Seedream, Kling, Qwen ...). Connect images to edit or combine them; connect a mask to inpaint."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (client.models("image"), {"tooltip": "Image model. Prices per model: apimodels.app/models"}),
                "prompt": ("STRING", {"multiline": True, "default": "", "tooltip": "What to generate, or the edit to make."}),
                "aspect_ratio": (IMAGE_RATIOS, {"default": "auto"}),
                "resolution": (IMAGE_RES, {"default": "auto", "tooltip": "Output tier; higher tiers cost more on most models."}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0x7FFFFFFF, "control_after_generate": True, "tooltip": SEED_TIP}),
            },
            "optional": {
                "images": ("IMAGE", {"tooltip": "Input / reference images (a batch; up to 16 depending on the model)."}),
                "mask": ("MASK", {"tooltip": "Inpainting mask (white/1 = change). Models that support masks only."}),
                "extra_json": ("STRING", {"multiline": True, "default": "", "tooltip": EXTRA_TIP}),
            },
        }

    RETURN_TYPES = ("IMAGE", "MASK", "STRING", "STRING")
    RETURN_NAMES = ("images", "alpha_mask", "urls", "info")
    FUNCTION = "run"
    CATEGORY = CATEGORY

    def run(self, model, prompt, aspect_ratio, resolution, seed, images=None, mask=None, extra_json=""):
        key = client.require_api_key()
        body: Dict[str, Any] = {**_extra(extra_json), "model": model}
        if prompt.strip():
            body["prompt"] = prompt
        if aspect_ratio != "auto":
            body["aspect_ratio"] = aspect_ratio
        if resolution != "auto":
            body["resolution"] = resolution
        refs = _upload_images(images, key)
        if len(refs) == 1:
            body["image_url"] = refs[0]
        elif refs:
            body["image_urls"] = refs
        if mask is not None:
            body["mask_url"] = _upload_mask(mask, key)
        if "prompt" not in body and not refs:
            raise ApiModelsError("Write a prompt, or connect images to edit.")
        r = client.run_task("images", body, key)
        imgs, alpha = _images_from_urls(r["urls"])
        info = client.info_line(r["taskId"], key)
        return _ui(info, (imgs, alpha, "\n".join(r["urls"]), info))


class APIMODELSVideo:
    DESCRIPTION = "Generate or process videos with any APIMODELS video model (Seedance, Kling, Veo, HappyWan, PixVerse, Grok Imagine ...): text-to-video, first/last frame, reference images, lip-sync with an audio input, and video in (edit, extend, lip-sync, upscale)."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (client.models("video"), {"tooltip": "Video model. Prices per second: apimodels.app/models"}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "duration": ("INT", {"default": 5, "min": 0, "max": 60, "tooltip": "Seconds (0 = model default). Allowed values depend on the model; billing is usually per second."}),
                "aspect_ratio": (VIDEO_RATIOS, {"default": "auto"}),
                "resolution": (VIDEO_RES, {"default": "auto"}),
                "generate_audio": (TRISTATE, {"default": "model default", "tooltip": "Native soundtrack, for models that support it."}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0x7FFFFFFF, "control_after_generate": True, "tooltip": SEED_TIP}),
            },
            "optional": {
                "first_frame": ("IMAGE",),
                "last_frame": ("IMAGE",),
                "reference_images": ("IMAGE", {"tooltip": "Reference images (characters, products, style)."}),
                "audio": ("AUDIO", {"tooltip": "Driving audio for lip-sync / talking-avatar models."}),
                "video": ("VIDEO", {"tooltip": "Source video (up to 100 MB) for models that take one: edit, extend, lip-sync, upscale, subtitle removal, motion reference."}),
                "extra_json": ("STRING", {"multiline": True, "default": "", "tooltip": EXTRA_TIP}),
            },
        }

    RETURN_TYPES = ("VIDEO", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("video", "url", "file_path", "info")
    FUNCTION = "run"
    CATEGORY = CATEGORY

    def run(self, model, prompt, duration, aspect_ratio, resolution, generate_audio, seed,
            first_frame=None, last_frame=None, reference_images=None, audio=None, video=None, extra_json=""):
        key = client.require_api_key()
        body: Dict[str, Any] = {**_extra(extra_json), "model": model}
        if prompt.strip():
            body["prompt"] = prompt
        if duration > 0:
            body["duration"] = duration
        if aspect_ratio != "auto":
            body["aspect_ratio"] = aspect_ratio
        if resolution != "auto":
            body["resolution"] = resolution
        if generate_audio != "model default":
            body["generate_audio"] = generate_audio == "on"
        if first_frame is not None:
            body["first_frame_url"] = _upload_images(first_frame[:1], key)[0]
        if last_frame is not None:
            body["last_frame_url"] = _upload_images(last_frame[:1], key)[0]
        refs = _upload_images(reference_images, key)
        if refs:
            body["reference_image_urls"] = refs
        if audio is not None:
            body["audio_url"] = client.upload(_wav_bytes(audio), "comfyui-audio.wav", key, "audio/wav")
        if video is not None:
            body["video_url"] = _upload_video(video, key)
        r = client.run_task("video", body, key)
        if not r["urls"]:
            raise ApiModelsError("The task finished without a video.")
        path = _save(r["urls"][0], "apimodels_video", ".mp4")
        video = None
        try:
            from comfy_api.input_impl import VideoFromFile  # type: ignore

            video = VideoFromFile(str(path))
        except ImportError:
            pass  # older ComfyUI without the VIDEO type: use file_path / url
        info = client.info_line(r["taskId"], key)
        return _ui(f"{info}\nsaved: {path}", (video, r["urls"][0], str(path), info))


class APIMODELSAudio:
    DESCRIPTION = "Speech (TTS, cloned voices), music, sound effects and other audio models on APIMODELS."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (client.models("audio"),),
                "text": ("STRING", {"multiline": True, "default": "", "tooltip": "Text to speak (TTS models)."}),
                "voice_id": ("STRING", {"default": "", "tooltip": "Voice for TTS models (see GET /v1/voices or apimodels.app/voices). Empty = model default."}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0x7FFFFFFF, "control_after_generate": True, "tooltip": SEED_TIP}),
            },
            "optional": {
                "prompt": ("STRING", {"multiline": True, "default": "", "tooltip": "Music / sound-effect description."}),
                "lyrics": ("STRING", {"multiline": True, "default": ""}),
                "audio": ("AUDIO", {"tooltip": "Input audio, for models that process audio (separation, isolation)."}),
                "extra_json": ("STRING", {"multiline": True, "default": "", "tooltip": EXTRA_TIP}),
            },
        }

    RETURN_TYPES = ("AUDIO", "STRING", "STRING")
    RETURN_NAMES = ("audio", "url", "info")
    FUNCTION = "run"
    CATEGORY = CATEGORY

    def run(self, model, text, voice_id, seed, prompt="", lyrics="", audio=None, extra_json=""):
        key = client.require_api_key()
        body: Dict[str, Any] = {**_extra(extra_json), "model": model}
        for k, v in (("text", text), ("voice_id", voice_id), ("prompt", prompt), ("lyrics", lyrics)):
            if v and v.strip():
                body[k] = v
        if audio is not None:
            body["audio_url"] = client.upload(_wav_bytes(audio), "comfyui-audio.wav", key, "audio/wav")
        r = client.run_task("audio", body, key)
        if not r["urls"]:
            raise ApiModelsError("The task finished without audio.")
        path = _save(r["urls"][0], "apimodels_audio", ".mp3")
        info = client.info_line(r["taskId"], key)
        return _ui(info, (_audio_from_file(path), r["urls"][0], info))


class APIMODELSText:
    DESCRIPTION = "Ask a language model (Gemini, GPT, Claude, DeepSeek ...) — e.g. to write or expand prompts, or describe a connected image."

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "model": (client.models("chat"),),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
                "max_tokens": ("INT", {"default": 1024, "min": 16, "max": 32768}),
                "temperature": ("FLOAT", {"default": 0.7, "min": 0.0, "max": 2.0, "step": 0.05}),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0x7FFFFFFF, "control_after_generate": True, "tooltip": SEED_TIP}),
            },
            "optional": {
                "system": ("STRING", {"multiline": True, "default": ""}),
                "image": ("IMAGE", {"tooltip": "Optional image for vision models (first image of the batch)."}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("text", "info")
    FUNCTION = "run"
    CATEGORY = CATEGORY

    def run(self, model, prompt, max_tokens, temperature, seed, system="", image=None):
        import base64

        key = client.require_api_key()
        if not prompt.strip():
            raise ApiModelsError("Write a prompt.")
        content: Any = prompt
        if image is not None:
            b64 = base64.b64encode(_png_bytes(image[0] if image.dim() == 4 else image)).decode("ascii")
            content = [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}]
        messages = ([{"role": "system", "content": system}] if system.strip() else []) + [{"role": "user", "content": content}]
        j = client.request("POST", "/chat/completions", {"model": model, "messages": messages, "max_tokens": max_tokens, "temperature": temperature}, key=key, timeout=600, resend_ok=False)
        try:
            text = j["choices"][0]["message"]["content"] or ""
        except Exception:
            raise ApiModelsError(f"Unexpected answer: {json.dumps(j)[:300]}") from None
        if isinstance(text, list):
            text = "".join(p.get("text", "") for p in text if isinstance(p, dict))
        u = j.get("usage") or {}
        info = f"{model} · {u.get('prompt_tokens', '?')} in / {u.get('completion_tokens', '?')} out tokens"
        return _ui(text, (text, info))


class APIMODELSBalance:
    DESCRIPTION = "Account balance and this API key's spending limit (quota). Runs every time the workflow is queued; free."

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {}}

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return time.time()  # always fresh

    RETURN_TYPES = ("FLOAT", "FLOAT", "STRING")
    RETURN_NAMES = ("balance_usd", "spendable_usd", "report")
    FUNCTION = "run"
    CATEGORY = CATEGORY
    OUTPUT_NODE = True

    def run(self):
        key, source = client.find_api_key()
        if not key:
            client.require_api_key()
        d = client.balance(key)
        bal = float(d.get("balance") or 0)
        spendable = float(d.get("spendable", bal) or 0)
        lines = [f"Balance: {client.usd(bal)} available ({client.usd(d.get('frozen') or 0)} held for running tasks)"]
        k = d.get("key_limit")
        if isinstance(k, dict):
            lines.append(f"Key quota: {client.usd(k.get('used'))} used of {client.usd(k.get('limit'))} since {str(k.get('since', ''))[:10]} · {client.usd(k.get('remaining'))} left")
            lines.append(f"This key can spend {client.usd(spendable)} now")
        else:
            lines.append("Key quota: none (this key can use the whole balance)")
        lines.append(f"Key from {source} · ends {key[-4:]}")
        lines.append(f"Top up: {client.TOP_UP_URL}")
        report = "\n".join(lines)
        return _ui(report, (bal, spendable, report))


NODE_CLASS_MAPPINGS = {
    "APIMODELSImage": APIMODELSImage,
    "APIMODELSVideo": APIMODELSVideo,
    "APIMODELSAudio": APIMODELSAudio,
    "APIMODELSText": APIMODELSText,
    "APIMODELSBalance": APIMODELSBalance,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "APIMODELSImage": "APIMODELS Image (generate / edit)",
    "APIMODELSVideo": "APIMODELS Video",
    "APIMODELSAudio": "APIMODELS Audio (speech / music)",
    "APIMODELSText": "APIMODELS Text (LLM)",
    "APIMODELSBalance": "APIMODELS Balance & Quota",
}
