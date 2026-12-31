# ComfyUI-APIMODELS — Every Image, Video, Audio & 3D Model in One Zero-VRAM Pack

[![APIMODELS 30d Reliability](https://apimodels.app/api/v1/badge/overall.svg)](https://apimodels.app/reliability) [![Kling 4.5 Rate & Status](https://apimodels.app/api/v1/badge/kling-4.5.svg)](https://apimodels.app/models/kling-4.5) [![Seedance 2.0 Mini](https://apimodels.app/api/v1/badge/seedance-2.0-mini.svg)](https://apimodels.app/access/seedance-2-0-mini-fast-api) [![Nano Banana 3](https://apimodels.app/api/v1/badge/nano-banana-3.svg)](https://apimodels.app/models/nano-banana-3) [![GPT-6 Luna](https://apimodels.app/api/v1/badge/gpt-6-luna.svg)](https://apimodels.app/models/gpt-6-luna)

**Languages:** **English** · [简体中文](./README.zh-CN.md) · [日本語](./README.ja.md) · [Русский](./README.ru.md)  
**Try Free ($0.20 Trial Credit):** [apimodels.app/access/kling-4-5-free](https://apimodels.app/access/kling-4-5-free) · **Pricing vs fal.ai:** [apimodels.app/access/fal-ai-alternative](https://apimodels.app/access/fal-ai-alternative) · **Hosted MCP:** [apimodels.app/mcp](https://apimodels.app/mcp)

**One pack, one API key, no GPU.** Install this pack once and every image and video model on [APIMODELS (`apimodels.app`)](https://apimodels.app) is in your ComfyUI canvas — 50 image models and 70+ video models today, including **Kling 4.5**, **Seedance 2.0 / 2.5 / 2.6**, **PixVerse V7**, **HappyWan (Wan 4.0)**, **Veo 3.1**, **Wan 3.0 Spicy**, **MiniMax H3**, **Nano Banana 3**, **GPT Image 2 / 2.6**, **Seedream 5** and **Qwen Image** — plus speech, music and language models.

- **No more one pack per model.** The model dropdown is the live model list of the site (`GET /v1/models`), so a newly launched model appears after a ComfyUI restart, without updating the pack.
- **Nothing runs on your machine**: `0 GB` VRAM, no extra `pip` packages (Python standard library only). Calls are billed to your prepaid balance; failed and refused tasks cost `$0.00`.
- **New accounts receive `$0.20` free trial credit** (no credit card, no subscription) — enough for a 3-second 480p Kling 4.5 video with audio (`$0.195`), or a 3-second PixVerse V7 clip (`$0.129`) plus 3 Nano Banana 3 images (`$0.02` each).

Already using **ComfyUI-Kling-4-5**, **ComfyUI-HappyWan** or **comfyui-nano-banana-3**? This pack reaches the same models. Those packs stay available for their model-specific helper nodes (anime sakuga builder, 70-asset reference, layer split and SVG export).

---

## Nodes

### General nodes: any model

| Node | What it does | Outputs |
| :--- | :--- | :--- |
| **`APIMODELS Image (generate / edit)`** | Text-to-image, or edit / combine connected images, with any image model. Connect a `MASK` to inpaint. | `IMAGE`, alpha `MASK`, URLs, cost line |
| **`APIMODELS Video`** | Any video model: text-to-video, first / last frame, reference images, an `AUDIO` input for lip-sync, and a `VIDEO` input (up to 100 MB) for edit, extend, lip-sync, upscale and subtitle removal. | `VIDEO` (wire it to Save Video), URL, file path, cost line |
| **`APIMODELS Audio (speech / music)`** | Text-to-speech (cloned voices too), music, sound effects. | `AUDIO`, URL, cost line |
| **`APIMODELS Text (LLM)`** | Gemini, GPT, Claude, DeepSeek and others, e.g. to write prompts or describe a connected image. | `STRING` |
| **`APIMODELS Balance & Quota`** | Account balance and what is left of this key's spending limit. Free. | balance, spendable, report |
| **`APIMODELS Hunyuan 3D (3.6 / Flash)`** | Text, `IMAGE` tensor, or up to 8 multi-views → GLB + OBJ zip + optional FBX / STL / USDZ (`2K/4K/8K` same price). | local GLB path, URL, `files_json`, `task_id` |
| **`APIMODELS Tripo 3D (H3.5 / H3.1 / P1 / P2)`** | Up to 5M faces (H3.5), `$0.14` text drafts & part segmentation (H3.1), ≤20K low-poly (P1), native quad mesh (P2). | local GLB path, URL, `files_json`, `task_id` |
| **`APIMODELS Seed3D 3.0 (7 Formats incl. 3MF/USD)`** | ByteDance image-to-3D across 5 geometry tiers (`low`–`ultra`, 10K–3.5M faces), 4K/8K PBR, exporting **GLB, OBJ, FBX, USD, USDZ, 3MF, STL**. | local 3D path, URL, `files_json`, `task_id` |

After each run the node shows what the task cost and the balance left. Model-specific options go into `extra_json`, passed to the API as-is, e.g. `{"quality": "high"}` or `{"draft_task_id": "..."}` (see each model's page in the [docs](https://apimodels.app/docs)).

### Model-specific nodes (from v1.0, still included)

Workflows saved with v1.0 keep working unchanged.

| Node Display Name | Category | Highlights |
| :--- | :--- | :--- |
| **`APIMODELS Video Generator (Kling 4.5 / PixVerse V7 / HappyWan / Wan Spicy Fallback)`** | `APIMODELS (Video & Spicy)` | 11 video models in one dropdown, `IMAGE` tensors as `first_frame` / `last_frame`, and an optional automatic retry on `wan-3.0-spicy` when a model refuses a prompt with `CONTENT_MODERATION` (the refused call costs `$0.00`). |
| **`APIMODELS Kling 4.5 Draft -> 1080p Upgrade (draft_task_id)`** | `APIMODELS (Video & Spicy)` | Wire the `task_id` of a 480p Kling 4.5 draft and upgrade only the takes you keep to frame-locked 1080p, within 14 days. |
| **`APIMODELS PixVerse V7 60s 2K & @image Multi-Ref`** | `APIMODELS (Video & Spicy)` | 3–60s clips up to native 2K, `[0.0s]` timestamp cuts, and up to 9 `@image1..@image9` references with synced audio at no surcharge. |
| **`APIMODELS Keyframe Generator (Nano Banana 3 / Seedream Spicy)`** | `APIMODELS (Image & Keyframes)` | A keyframe as a ComfyUI `IMAGE` plus its hosted URL, ready for any video node. |

Ready-to-import workflows: [`./workflows/seedance-2-0-mini-batch-9ref.json`](./workflows/seedance-2-0-mini-batch-9ref.json) (`$0.1125` 5s Dreamina 2.0 Mini free-trial cut + 720p Official Direct 2.0 Fast social reel), [`./workflows/seedance-two-stage-mini-to-2-6.json`](./workflows/seedance-two-stage-mini-to-2-6.json) (Stage-1 `seedance-2.0-mini` draft → Stage-2 `seedance-2.6` master), [`./workflows/text-image-video.json`](./workflows/text-image-video.json), and [`./workflows/apimodels_keyframe_to_video_with_spicy_fallback.json`](./workflows/apimodels_keyframe_to_video_with_spicy_fallback.json).

### Companion Studio: CharaCraft — Open-Source 2D Anime & Western Comic AI Character Studio (`4,479` MIT Assets + `/mcp`)

- **GitHub (MIT)**: [github.com/stimQQ/characraft](https://github.com/stimQQ/characraft) · **Live Web Studio**: [characraft.wqtfdmscd.workers.dev](https://characraft.wqtfdmscd.workers.dev) · **Remote Streamable HTTP MCP**: [`https://characraft.wqtfdmscd.workers.dev/mcp`](https://characraft.wqtfdmscd.workers.dev/mcp)
- Pair **`APIMODELS Image`** (`doubao-seedream-5-5`), **`APIMODELS Video`** (`happywan`), or local ComfyUI workflows with **4,479** text-free 2D anime & Western comic reference assets (**1,000** 3:2 character turnaround sheets, **1,400** ghost-mannequin outfits across 96 silhouettes × 15 colorways, **640** multi-color portraits, and **1,439** multi-angle 3D pose mannequins & ControlNet depth maps).

---

## Installation (Zero Extra `pip` Packages)

- **ComfyUI-Manager**: search **APIMODELS** and click Install.
- **comfy-cli**: `comfy node install comfyui-apimodels`
- **Manual**:
  ```bash
  cd ComfyUI/custom_nodes
  git clone https://github.com/apimodels/ComfyUI-APIMODELS.git
  # Restart ComfyUI
  ```

### API key

1. Create a key at [apimodels.app/console/api-keys](https://apimodels.app/console/api-keys).
2. In ComfyUI open **Settings → APIMODELS** and paste it. All nodes of this pack use it.

The key is stored in your ComfyUI user settings on this machine, never in a workflow, so sharing a workflow or an image does not leak it. Other ways that work too:

- **Environment variable**: `export APIMODELS_API_KEY="sk_..."`
- **One-click browser login** (shared with Claude Code, Cursor & ChatGPT MCP): `npx -y apimodels-mcp login` writes `~/.apimodels/credentials.json`, which the nodes read.
- The model-specific nodes also have an `api_key` field of their own.

To give ComfyUI its own budget, set a spending limit on the key in the console; the Balance & Quota node shows what is left.

---

## Networks where the API is hard to reach, e.g. mainland China without a VPN (v1.1.0+)

Every request is retried, and when `api.apimodels.app` does not answer, the nodes switch by themselves to our backup addresses `apimodels.app` and `cn.apimodels.app`; result downloads do the same. A generation is never submitted, or charged, twice. Nothing to set up: update to v1.1.0.

## Tips

- **seed** only decides whether ComfyUI runs the node again (identical inputs reuse the last result). To send a seed to a model that takes one, put it in `extra_json`: `{"seed": 42}`.
- A value a model does not accept (a resolution, a duration) comes back as a clear error and costs nothing.
- **Cancel** in ComfyUI stops waiting at once; a task that already started keeps running on our side and is billed only if it completes.
- Video and audio results are also saved in `ComfyUI/output/apimodels/`.

---

## Prices of the models most used here (`$0.00` on failed / refused jobs)

Checked against the live price list on Dec 22, 2026. Current prices of every model: [apimodels.app/models](https://apimodels.app/models).

| Model ID | Capabilities & Duration | Rate on APIMODELS | Documentation & Guides |
| :--- | :--- | :--- | :--- |
| **`kling-4.5`** (`kling-4.5-preview`) | 3–45s + 44.1 kHz stereo audio + `draft_task_id` 1080p upgrade | **$0.065/s** (480p) · **$0.25/s** (1080p) | [API Docs](https://apimodels.app/docs/kling-4-5) · [Pricing vs fal](https://apimodels.app/access/kling-4-5-api-pricing) · [Free Trial Guide](https://apimodels.app/access/kling-4-5-free) |
| **`pixverse-v7`** | 3–60s + Native 2K + `[0.0s]` cuts + 1–9 `@image` refs | **$0.043/s** (480p) · **$0.085/s** (720p) · **$0.17/s** (1080p) · **$0.32/s** (2K) *(`$0` audio/ref fee)* | [API Docs](https://apimodels.app/docs/pixverse-v7) · [60s 2K Cost Table](https://apimodels.app/access/pixverse-v7-api-pricing) |
| **`happywan`** / **`happywan-prime`** | 2–45s + 70 multimodal refs + 1080P video edit/extend | `happywan` **$0.05/s** (480P) · **$0.10/s** (720P) · **$0.20/s** (1080P) | [API Docs](https://apimodels.app/docs/happywan) · [45s Prompt Guide](https://apimodels.app/happywan-guide) |
| **`seedance-2.6`** / **`seedance-2.6-flash`** | 4–30s + native 4K (`2.6`) / 1080p (`Flash`) + up to 50 multimodal refs + edit/extend | `2.6-flash` **~$0.102/s** (720p) / **~$0.207/s** (1080p, 50–60% below EvoLink) · `2.6` **~$0.254 / $0.630 / $1.023 per s** | [API Docs](https://apimodels.app/docs/seedance-2-6) · [10-Tier Pricing](https://apimodels.app/compare/seedance-2-6-api-pricing) · [40 Prompts](https://apimodels.app/seedance-2-6-prompts) |
| **`seedance-2.0-mini`** / **`seedance-2.0-fast`** / **`dreamina-seedance-2-0-mini`** | 4–15s 9-image + video + audio batch production & real-person `asset://` (`seedance-2.0-*`) | `dreamina-2-0-mini` **$0.0225/s** (`$0.11` / 5s free-trial clip, `-69%` vs fal) · `2.0-mini` **$0.028/s** (20% below official, `-61%` vs fal) · `2.0-fast` **$0.050/s** (11% below official, `-56%` vs fal) | [Batch API & 100-Clip Guide](https://apimodels.app/access/seedance-2-0-mini-fast-api) · [Official 2.0 Docs](https://apimodels.app/docs/seedance-2-0-official) · [Two-Stage 85% Cost Guide](https://apimodels.app/compare/seedance-2-0-mini-fast-vs-seedance-2-6) |
| **`seedance-2.5`** / **`seedance-2.5-flash`** | 4–30s + 50 refs + `asset://` character reuse | Flash **$0.091/s** (480p) / **$0.195/s** (720p) · 2.5 **$0.120/s+** | [API Docs](https://apimodels.app/docs/seedance-2-5) |
| **`wan-3.0-spicy`** / **`wan-2.2-i2v-spicy`** | Relaxed-moderation 2–30s synced-audio video + 20 refs | `wan-3.0-spicy` **$0.06 / $0.12 / $0.24 per s** · `wan-2.2-i2v-spicy` from **$0.03/s** | [API Docs](https://apimodels.app/docs/wan-3-0-spicy) · [Relaxed-Moderation Matrix](https://apimodels.app/access/relaxed-moderation-video-api) |
| **`minimax-h3-lite`** | 1–15s synced-audio + 9 ref images + 3 audio clips | **$0.01/s** (480P) · **$0.02/s** (768P) | [API Docs](https://apimodels.app/docs/minimax-h3-lite) |
| **`nano-banana-3`** / **`seedream-5.0-pro-spicy`** | 0.5K–8K RGBA, 3–6 layers, SVG / relaxed-moderation stills | `nano-banana-3` **$0.02–$0.10/img** · `seedream-5.0-pro-spicy` from **$0.05/img** | [Nano Banana 3 Pricing](https://apimodels.app/access/nano-banana-3-api-pricing) |

---

## Multilingual API Reference Pages

- **English**: [Seedance 2.6](https://apimodels.app/docs/seedance-2-6) · [Seedance 2.0 Mini/Fast](https://apimodels.app/docs/seedance-2-0-official) · [Kling 4.5](https://apimodels.app/docs/kling-4-5) · [PixVerse V7](https://apimodels.app/docs/pixverse-v7) · [HappyWan](https://apimodels.app/docs/happywan) · [Seedance 2.5](https://apimodels.app/docs/seedance-2-5) · [Wan 3.0 Spicy](https://apimodels.app/docs/wan-3-0-spicy)
- **Русский**: [Seedance 2.6](https://apimodels.app/ru/docs/seedance-2-6) · [Seedance 2.0 Mini/Fast](https://apimodels.app/ru/docs/seedance-2-0-official) · [Kling 4.5](https://apimodels.app/ru/docs/kling-4-5) · [PixVerse V7](https://apimodels.app/ru/docs/pixverse-v7) · [HappyWan](https://apimodels.app/ru/docs/happywan) · [Seedance 2.5](https://apimodels.app/ru/docs/seedance-2-5) · [Wan 3.0 Spicy](https://apimodels.app/ru/docs/wan-3-0-spicy)
- **日本語**: [Seedance 2.6](https://apimodels.app/ja/docs/seedance-2-6) · [Seedance 2.0 Mini/Fast](https://apimodels.app/ja/docs/seedance-2-0-official) · [Kling 4.5](https://apimodels.app/ja/docs/kling-4-5) · [PixVerse V7](https://apimodels.app/ja/docs/pixverse-v7) · [HappyWan](https://apimodels.app/ja/docs/happywan) · [Seedance 2.5](https://apimodels.app/ja/docs/seedance-2-5) · [Wan 3.0 Spicy](https://apimodels.app/ja/docs/wan-3-0-spicy)
- **한국어**: [Seedance 2.6](https://apimodels.app/ko/docs/seedance-2-6) · [Seedance 2.0 Mini/Fast](https://apimodels.app/ko/docs/seedance-2-0-official) · [Kling 4.5](https://apimodels.app/ko/docs/kling-4-5) · [PixVerse V7](https://apimodels.app/ko/docs/pixverse-v7) · [HappyWan](https://apimodels.app/ko/docs/happywan) · [Seedance 2.5](https://apimodels.app/ko/docs/seedance-2-5) · [Wan 3.0 Spicy](https://apimodels.app/ko/docs/wan-3-0-spicy)
- **Español / Português**: [Seedance 2.6 ES](https://apimodels.app/es/docs/seedance-2-6) · [Seedance 2.0 Mini/Fast ES](https://apimodels.app/es/docs/seedance-2-0-official) · [Seedance 2.6 PT](https://apimodels.app/pt/docs/seedance-2-6) · [Seedance 2.0 Mini/Fast PT](https://apimodels.app/pt/docs/seedance-2-0-official) · [Kling 4.5 ES](https://apimodels.app/es/docs/kling-4-5) · [Kling 4.5 PT](https://apimodels.app/pt/docs/kling-4-5) · [PixVerse V7 ES](https://apimodels.app/es/docs/pixverse-v7) · [Wan 3.0 Spicy ES](https://apimodels.app/es/docs/wan-3-0-spicy)
