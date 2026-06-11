---
# 详细文档见https://modelscope.cn/docs/%E5%88%9B%E7%A9%BA%E9%97%B4%E5%8D%A1%E7%89%87
domain: #领域：cv/nlp/audio/multi-modal/AutoML
# - cv
tags: #自定义标签
-
datasets: #关联数据集
  evaluation:
  #- iic/ICDAR13_HCTR_Dataset
  test:
  #- iic/MTWI
  train:
  #- iic/SIBR
models: #关联模型
#- iic/ofa_ocr-recognition_general_base_zh

## 启动文件(若SDK为Gradio/Streamlit，默认为app.py, 若为Static HTML, 默认为index.html)
# deployspec:
#   entry_file: app.py
license: Apache License 2.0
---
#### Clone with HTTP
```bash
 git clone https://www.modelscope.cn/studios/tiffany23w/HowAreYou-AI.git
```

## Project positioning

HowAreYou is a youth-focused emotional labeling and next-step planning tool.

It helps users translate vague distress into:

- a more specific emotional description
- a possible psychological mechanism
- one small, low-risk action they can take now

It is not a diagnostic, therapy, or crisis-intervention tool. When users mention safety risks, the app directs them toward real-world trusted adults, school counselors, emergency services, or professional crisis support.

## Current direction

- Sparse first screen with only the brand, one line, two entrances, and a safety boundary.
- Sakura wind field built with CSS animation: petals enter from outside the frame, pause visually near the middle, then fade into depth.
- Two product paths:
  - `此刻落花`: quick emotional naming and one small next step.
  - `慢慢看见`: a generic recurring-pattern flow that uses only the background the user explicitly supplies.
- No default private-context assumptions.
- Streaming output for Claude, Zhipu-compatible APIs, and local demo mode.
- Continuation buttons pass the clicked direction into the next turn, so the answer advances instead of repeating the previous suggestion.

## Model setup

The app prefers Claude when `ANTHROPIC_API_KEY` is available, then falls back to DeepSeek when `DEEPSEEK_API_KEY` is available, then Zhipu when `ZHIPU_API_KEY` is available. If no key is set, it stays usable in local demo mode instead of crashing. All paths render the reflection progressively so users see the answer appear as it is being written.

Model calls use a 45-second timeout by default so the page does not sit in a permanent thinking state. Locally, if a proxy is listening on `127.0.0.1:7897`, the app will route Claude, DeepSeek, and Zhipu requests through it automatically. You can override this with `MODEL_PROXY_URL`, `LOCAL_PROXY_PORT`, or `MODEL_TIMEOUT_SECONDS`.

Local testing:

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

Then fill in the real key in `.streamlit/secrets.toml`. Do not commit that file.

ModelScope deployment:

- Add `ANTHROPIC_API_KEY` in the Space secrets/settings panel.
- Optional: set `ANTHROPIC_MODEL` to another Claude model ID.
- Optional fallback: add `DEEPSEEK_API_KEY` and `DEEPSEEK_MODEL`.
- Optional fallback: add `ZHIPU_API_KEY` and `ZHIPU_MODEL`.

## Visual design notes

The interface follows a few psychology-informed visual rules:

- Keep the first screen low-complexity.
- Use soft contrast and readable line length.
- Let the sakura motion carry atmosphere while keeping text readable.
- Prefer one main question per screen.
- Keep private context opt-in only.
