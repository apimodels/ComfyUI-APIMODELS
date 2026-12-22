# ComfyUI-APIMODELS — 一个包用上全部图片和视频模型（零显存）

[English](./README.md) · [日本語](./README.ja.md) · [Русский](./README.ru.md) · [免费领 $0.20 体验金](https://apimodels.app/zh/access/kling-4-5-free) · [Kling 4.5 API 比价](https://apimodels.app/zh/access/kling-4-5-api-pricing) · [宽松审核 Spicy 指南](https://apimodels.app/zh/access/relaxed-moderation-video-api)

**只装这一个包，一把 API Key，不占显卡。** 装好后，[APIMODELS (`apimodels.app`)](https://apimodels.app/zh) 上的全部图片模型和视频模型都能在 ComfyUI 画布里直接用：目前有 50 个图片模型、70 多个视频模型，包括 **可灵 Kling 4.5**、**Seedance 2.0 / 2.5 / 2.6**、**PixVerse V7**、**HappyWan（万相 4.0）**、**Veo 3.1**、**Wan 3.0 Spicy**、**MiniMax H3**、**Nano Banana 3**、**GPT Image 2 / 2.6**、**Seedream 5**、**通义千问图像**，另外还有配音、音乐和大语言模型。

- **不用再一个模型装一个包。** 模型下拉框就是网站的实时模型列表（`GET /v1/models`），上了新模型，重启 ComfyUI 就能选到，不用更新节点包。
- **全部在云端运行**：本地 0 显存，不需要安装任何额外的 Python 包。按调用从预付余额扣费，失败或被拒绝的任务不扣费。
- **新账户送 `$0.20` 体验金**（不用绑卡、不用订阅），够跑一条 3 秒 480p 带声音的 Kling 4.5 视频（`$0.195`），或一条 3 秒 PixVerse V7（`$0.129`）加 3 张 Nano Banana 3 图片（每张 `$0.02`）。

已经装了 **ComfyUI-Kling-4-5**、**ComfyUI-HappyWan** 或 **comfyui-nano-banana-3**？这个包能调用同样的模型。那几个包仍然保留，里面有各自模型的专用辅助节点（动漫分镜、70 素材参考、拆图层和导出 SVG）。

## 节点

### 通用节点：任何模型都能选

| 节点 | 作用 | 输出 |
|---|---|---|
| **APIMODELS Image (generate / edit)** | 文生图，或编辑、合成接入的图片，任何图片模型都能选；接 `MASK` 做局部重绘 | `IMAGE`、透明通道 `MASK`、链接、费用 |
| **APIMODELS Video** | 任何视频模型：文生视频、首尾帧、参考图、接 `AUDIO` 做口型同步；接 `VIDEO`（最大 100 MB）做视频编辑、续写、对口型、超分、去字幕 | `VIDEO`（可直接接 Save Video）、链接、文件路径、费用 |
| **APIMODELS Audio (speech / music)** | 配音（含克隆音色）、音乐、音效 | `AUDIO`、链接、费用 |
| **APIMODELS Text (LLM)** | Gemini、GPT、Claude、DeepSeek 等，比如帮你写提示词、看图描述 | `STRING` |
| **APIMODELS Balance & Quota** | 账户余额，以及这把 key 的消费上限还剩多少，免费 | 余额、可用额度、文字报告 |

每次运行后，节点上会显示这次花了多少钱、余额还剩多少。模型专属参数写在 `extra_json` 里，原样传给 API，例如 `{"quality": "high"}`、`{"draft_task_id": "..."}`，参数见各模型的[文档](https://apimodels.app/zh/docs)。

### 专用节点（v1.0 就有，继续保留）

用 v1.0 保存的工作流不用改，照常运行。

| 节点 | 作用 |
|---|---|
| **APIMODELS Video Generator (Kling 4.5 / PixVerse V7 / HappyWan / Wan Spicy Fallback)** | 一个下拉框切换 11 个视频模型，可接首帧 / 尾帧；模型以 `CONTENT_MODERATION` 拒绝提示词时（被拒的那次不扣费），可自动改用 `wan-3.0-spicy` 再跑一次 |
| **APIMODELS Kling 4.5 Draft -> 1080p Upgrade (draft_task_id)** | 把 480p 的 Kling 4.5 草稿任务（14 天内）锁帧升级到 1080p，只升级满意的那几条 |
| **APIMODELS PixVerse V7 60s 2K & @image Multi-Ref** | 3–60 秒、最高原生 2K，`[0.0s]` 时间戳分镜，最多 9 张 `@image` 参考图 |
| **APIMODELS Keyframe Generator (Nano Banana 3 / Seedream Spicy)** | 生成首帧图，输出 ComfyUI `IMAGE` 和图片链接，直接接视频节点 |

示例工作流（拖到画布上即可）：`workflows/text-image-video.json`（大模型写提示词 → Nano Banana 3 出图 → Seedance 让画面动起来）和 `workflows/apimodels_keyframe_to_video_with_spicy_fallback.json`。

## 安装

- **ComfyUI-Manager**：搜索 **APIMODELS**，点安装。
- **comfy-cli**：`comfy node install comfyui-apimodels`
- **手动**：
  ```bash
  cd ComfyUI/custom_nodes
  git clone https://github.com/apimodels/ComfyUI-APIMODELS.git
  # 重启 ComfyUI
  ```

## API Key

1. 在 [apimodels.app/console/api-keys](https://apimodels.app/console/api-keys) 创建一把 key。
2. 在 ComfyUI 打开 **设置 → APIMODELS**，粘贴进去。这个包的所有节点都用它。

key 只保存在这台电脑的 ComfyUI 用户设置里，不会写进工作流，分享工作流或发图都不会带出去。也可以用下面的方式：

- 环境变量：`export APIMODELS_API_KEY="sk_..."`
- 一键登录：`npx -y apimodels-mcp login`（和 Claude Code、Cursor 的 MCP 共用），节点会自动读取它保存的 key。
- 专用节点上另有自己的 `api_key` 输入框。

想给 ComfyUI 单独设预算？在控制台给这把 key 设消费上限，Balance & Quota 节点会显示还剩多少。

## 网络说明：国内不开代理也能用（v1.1.0 起）

每个请求都会自动重试；主线路 `api.apimodels.app` 没有回应时，节点会自己改走备用线路 `apimodels.app` 和 `cn.apimodels.app`，下载结果文件也一样。同一个任务不会被重复提交，也不会重复扣费。不需要任何设置，升级到 v1.1.0 即可。

## 小贴士

- **seed** 只决定 ComfyUI 是否重新运行这个节点（输入完全相同会复用上次结果）。要把 seed 传给支持的模型，写在 `extra_json` 里：`{"seed": 42}`。
- 选了模型不支持的分辨率或时长，会直接返回明确的报错，不扣费。
- 在 ComfyUI 里点 **取消** 会立刻停止等待；已经开始的任务会在我们这边继续跑，只有成功才扣费。
- 视频和音频结果同时保存在 `ComfyUI/output/apimodels/`。

## 价格与文档

各模型的当前价格见 [apimodels.app/models](https://apimodels.app/zh/models)。

- [Kling 4.5 API 文档](https://apimodels.app/zh/docs/kling-4-5) · [PixVerse V7 API 文档](https://apimodels.app/zh/docs/pixverse-v7) · [HappyWan API 文档](https://apimodels.app/zh/docs/happywan) · [Seedance 2.5 API 文档](https://apimodels.app/zh/docs/seedance-2-5) · [Wan 3.0 Spicy API 文档](https://apimodels.app/zh/docs/wan-3-0-spicy)
