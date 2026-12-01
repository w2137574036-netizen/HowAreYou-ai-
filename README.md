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

# HowAreYou

[Open HowAreYou](https://howareyou-ai.streamlit.app/)

This bilingual Streamlit tool helps people name everyday feelings and choose a small next step. Quick Emotion Check guides the user through their current feeling, source, signals and preferred support. Recurring Pattern Review focuses on a recurring state, its setting and its early signs. Each mode has an independent draft, result and ending. All questions are optional; intensity starts unset. The first step accepts custom feeling words without requiring a label. Users can review their answers and go back to edit them before submitting. People can use their own feeling words, correct them in a result, and leave a source or setting uncertain.

## How a reflection is made

The app uses bilingual rules for all five sections. A user can finish immediately or explore up to four distinct follow-ups. Switching languages translates the same selections, result and completed topics. The optional note stays in the user's own words.

Model assistance is off by default. If a provider is configured, users can separately request action selection and submit. Only then does the app contact the provider. There is no background connectivity probe. The first configured provider is used in the original priority order of Claude, DeepSeek and Zhipu. Requests accept only a single A/B response, have no automatic retries and use a maximum eight-second SDK timeout. Unavailable services fall back to the local action with a short notice and are not offered again in that session.

Only allowlisted fixed choices and two generic candidate actions may leave the app. Custom feeling words, optional notes, identifiers and prior reflections are excluded, including from the candidate actions. An explicit request therefore chooses an action variant using fixed choices only; the local rendering can still adapt that variant to the user's note. Consent resets after each request. Displaying, translating or exploring an existing result never sends it again.

Explicit task details such as math homework, a presentation, a draft or an exam select concrete actions. Relationship replies and disagreements have separate strategies. Intensity, fatigue and behavioral signals change the burden of the first action. Rules do not infer motives or diagnose conditions; unusual or ambiguous notes may not change the selected action.

## Privacy and safety

Answers are held in the Streamlit server session. The application does not write reflection data to a database, file, URL or browser storage. Starting a new reflection clears that mode’s previous answers and follow-ups. A browser cookie remembers an explicitly selected language for up to one year. Browser privacy settings can limit this. A full page reload starts a fresh app session. Streamlit usage statistics are disabled in .streamlit/config.toml. Hosting infrastructure and optional model providers have their own data handling policies; the app does not promise anonymity or absolute confidentiality.

The tool offers non-diagnostic reflection. Local Chinese and English safety checks interrupt ordinary reflection for recognized crisis disclosures and display real-world help. This text-based check can miss indirect statements and can flag benign ones. The app cannot monitor anyone or contact emergency services.

## Run and test

Use the existing Streamlit entry point and dependencies.

```sh
python -m pip install -r requirements.txt
streamlit run app.py
```

The app works with no API key. Existing secrets or environment variables remain supported. Use Streamlit deployment secrets for service credentials. Model configuration uses `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY` or `ZHIPU_API_KEY`, with the corresponding optional `*_MODEL` settings. The existing proxy and timeout settings remain supported.

```sh
python -m unittest discover -s tests -v
```

## Release verification

Run the Python suite and real Chrome regression suite below. Python tests cover bilingual grounding, optional and custom inputs, crisis routing, separate session state, literal text rendering, model consent and allowlisted payloads. Browser tests cover both modes in English and Chinese at widths 320, 375, 768 and 1440, plus separate private browser contexts, reset/reload, oversized and special-character inputs, keyboard focus and real SDK connection failure. Navigation stays in document flow rather than overlaying content. The release report distinguishes local tests from production checks.

```sh
python -m unittest discover -s tests -v
BROWSER_CHANNEL=chrome node tests/browser.cjs
```

Browser tests require a test-only Playwright installation and use only synthetic inputs. They close their browser contexts and temporary servers afterward. Optional screenshots can be saved outside the app with SCREENSHOT_DIR. There are no prefilled test answers or demonstration pages.

Text matching can miss crisis disclosures or misunderstand unusual notes. Ambiguous notes remain uncertain. Model success uses mocked responses in tests; a configured key is not evidence of a working provider. This is a current-session reflection tool with no longitudinal records, clinical validation or research data collection.
