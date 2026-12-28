# ComfyUI-APIMODELS — все модели изображений и видео в одном наборе нод (без затрат VRAM)

[![APIMODELS 30d Reliability](https://apimodels.app/api/v1/badge/overall.svg)](https://apimodels.app/reliability) [![Kling 4.5 Rate & Status](https://apimodels.app/api/v1/badge/kling-4.5.svg)](https://apimodels.app/models/kling-4.5) [![Seedance 2.0 Mini](https://apimodels.app/api/v1/badge/seedance-2.0-mini.svg)](https://apimodels.app/access/seedance-2-0-mini-fast-api) [![Nano Banana 3](https://apimodels.app/api/v1/badge/nano-banana-3.svg)](https://apimodels.app/models/nano-banana-3) [![GPT-6 Luna](https://apimodels.app/api/v1/badge/gpt-6-luna.svg)](https://apimodels.app/models/gpt-6-luna)

[English](./README.md) · [简体中文](./README.zh-CN.md) · [日本語](./README.ja.md) · [Бесплатный тест $0.20](https://apimodels.app/access/kling-4-5-free)

Набор кастомных нод **ComfyUI** без внешних `pip`-зависимостей (`0 ГБ` локальной видеопамяти). Один набор и один API-ключ [APIMODELS (`apimodels.app`)](https://apimodels.app/ru) открывают в ComfyUI все модели изображений (50) и видео (более 70) с сайта: **Kling 4.5**, **Seedance 2.0 / 2.5 / 2.6**, **PixVerse V7 (до 60 с в нативном 2K)**, **HappyWan (Wan 4.0, 45 с)**, **Veo 3.1**, **Wan 3.0 Spicy**, **Nano Banana 3**, **GPT Image 2** и другие. Список моделей загружается с сайта, поэтому новые модели появляются после перезапуска ComfyUI, без обновления нод. Неудачные и отклонённые задачи стоят `$0.00`.

- Универсальные ноды: `APIMODELS Image` (генерация и редактирование), `APIMODELS Video` (текст, первый/последний кадр, референсы, аудио и видео на входе), `APIMODELS Audio`, `APIMODELS Text (LLM)`, `APIMODELS Balance & Quota`.
- Ноды v1.0 для отдельных моделей (включая видео-ноду с автоматическим фолбэком на `wan-3.0-spicy` при отказе `CONTENT_MODERATION`) остаются в наборе.
- API-ключ вставляется в ComfyUI: **Settings → APIMODELS**.
- Документация на русском языке: [Kling 4.5](https://apimodels.app/ru/docs/kling-4-5) · [PixVerse V7](https://apimodels.app/ru/docs/pixverse-v7) · [HappyWan](https://apimodels.app/ru/docs/happywan) · [Seedance 2.5](https://apimodels.app/ru/docs/seedance-2-5) · [Wan 3.0 Spicy](https://apimodels.app/ru/docs/wan-3-0-spicy)
