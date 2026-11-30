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

This bilingual Streamlit tool helps people name everyday feelings and choose a small next step. Quick Emotion Check guides the user through their current feeling, source, signals and preferred support. Recurring Pattern Review focuses on a recurring state, its setting and its early signs. Each mode has an independent draft, result and ending. People can use their own feeling words, correct them in a result, and leave a source or setting uncertain.

## How a reflection is made

The app uses bilingual rules for all five sections. A user can finish immediately or explore up to four distinct follow-ups. Switching languages translates the same selections, result and completed topics. The optional note stays in the user's own words.

When a model provider is configured and passes a connectivity check, users can choose model-assisted action selection at submission. The provider receives the current mode’s answers, optional note and two candidate actions. The app accepts only a choice between those actions. The first configured provider is used in the original priority order of Claude, DeepSeek and Zhipu. A five-second connectivity check uses generic content without user answers; its result is cached for five minutes. Unavailable providers have no feature checkbox or unused model privacy description. Network errors or unusable replies at submission select the local action, and the result explains the fallback. Displaying or translating an existing result never sends the reflection again.

Explicit task details such as math homework, a presentation, a draft or an exam select concrete actions. Relationship replies and disagreements have separate strategies. Intensity, fatigue and behavioral signals change the burden of the first action. Rules do not infer motives or diagnose conditions; unusual or ambiguous notes may not change the selected action.

## Privacy and safety

Answers are held in the Streamlit server session. The application does not write reflection data to a database, file, URL or browser storage. Starting a new reflection clears that mode’s previous answers and follow-ups. A browser cookie remembers an explicitly selected language for up to one year. Browser privacy settings can limit this. Hosting infrastructure and optional model providers have their own data handling policies.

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

## Verified on 2026-11-30

The 25 Python tests cover input-specific bilingual results, custom feeling corrections, uncertain sources, optional fields, crisis routing across both free-text inputs, provider consent, readiness and failure handling. The content tests also cover 1,356 combinations of scenarios, languages and action variants.

Real Chrome tests exercise both complete reflection modes at 1280 × 800 and 390 × 844, including language switches at every step, retained notes, custom feeling entry and correction, language preference on a later visit, four distinct follow-ups, isolated mode state, immediate finish, restart and safety interruption. The scrollable document begins below the fixed language strip, with automated bounds checks at each language switch. A local failing proxy verifies the real model SDK failure path and hidden unavailable controls without sending data to an external provider. All browser contexts and temporary test servers are closed afterward; the application contains no preset test answers or demonstration pages.

Browser regression tests use a test-only installation of Playwright.

```sh
BROWSER_CHANNEL=chrome node tests/browser.cjs
```

Text matching can miss crisis disclosures or misunderstand unusual notes. Ambiguous notes are preserved without speculative interpretation. Provider success is covered with mocked replies. Live production credentials and provider availability require deployment verification.
