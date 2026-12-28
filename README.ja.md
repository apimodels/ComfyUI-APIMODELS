# ComfyUI-APIMODELS — 画像・動画の全モデルを1つのパックで（VRAM不要）

[![APIMODELS 30d Reliability](https://apimodels.app/api/v1/badge/overall.svg)](https://apimodels.app/reliability) [![Kling 4.5 Rate & Status](https://apimodels.app/api/v1/badge/kling-4.5.svg)](https://apimodels.app/models/kling-4.5) [![Seedance 2.0 Mini](https://apimodels.app/api/v1/badge/seedance-2.0-mini.svg)](https://apimodels.app/access/seedance-2-0-mini-fast-api) [![Nano Banana 3](https://apimodels.app/api/v1/badge/nano-banana-3.svg)](https://apimodels.app/models/nano-banana-3) [![GPT-6 Luna](https://apimodels.app/api/v1/badge/gpt-6-luna.svg)](https://apimodels.app/models/gpt-6-luna)

[English](./README.md) · [简体中文](./README.zh-CN.md) · [Русский](./README.ru.md) · [$0.20 無料トライアル](https://apimodels.app/access/kling-4-5-free)

追加 `pip` パッケージ不要の **ComfyUI カスタムノード**。このパック1つと [APIMODELS (`apimodels.app`)](https://apimodels.app/ja) のAPIキー1つで、サイト上のすべての画像モデル（50種）と動画モデル（70種以上）をローカルの ComfyUI から直接実行できます：**Kling 4.5**、**Seedance 2.0 / 2.5 / 2.6**、**PixVerse V7（最大60秒・ネイティブ2K）**、**HappyWan（Wan 4.0・45秒）**、**Veo 3.1**、**Wan 3.0 Spicy**、**Nano Banana 3**、**GPT Image 2** など。モデル一覧はサイトから自動取得されるため、新しいモデルは ComfyUI を再起動するだけで選べます。失敗・拒否されたタスクの課金は `$0` です。

- 汎用ノード：`APIMODELS Image`（生成・編集）、`APIMODELS Video`（テキスト、最初/最後のフレーム、参照画像、音声入力、動画入力）、`APIMODELS Audio`、`APIMODELS Text (LLM)`、`APIMODELS Balance & Quota`。
- v1.0 のモデル専用ノード（`CONTENT_MODERATION` 拒否時に `wan-3.0-spicy` へ自動フォールバックする動画ノードなど）も引き続き含まれます。
- APIキーは ComfyUI の **設定 → APIMODELS** に貼り付けます。
- 日本語API仕様書：[Kling 4.5](https://apimodels.app/ja/docs/kling-4-5) · [PixVerse V7](https://apimodels.app/ja/docs/pixverse-v7) · [HappyWan](https://apimodels.app/ja/docs/happywan) · [Seedance 2.5](https://apimodels.app/ja/docs/seedance-2-5) · [Wan 3.0 Spicy](https://apimodels.app/ja/docs/wan-3-0-spicy)
