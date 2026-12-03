"""Shared presentation for the two HowAreYou reflection paths."""

from pathlib import Path

import streamlit as st


LANGUAGES = {"en": "English", "zh": "中文"}
LANG_COOKIE = "howareyou_language"

COPY = {
    "en": {
        "title": "Name the feeling.",
        "intro": "Start with this moment, or look at a feeling that keeps coming back.",
        "light": ("Quick Emotion Check", "Find a word for what you feel now and choose one thing to try."),
        "deep": ("Recurring Pattern Review", "Explore when a feeling returns and what you notice just before it."),
        "about": "About HowAreYou",
        "purpose": "Use HowAreYou to put everyday feelings into words and choose a next step. "
                   "The quick check focuses on one moment. The pattern review helps you notice "
                   "what tends to happen around a recurring feeling, using only this round’s answers. There is no saved history or trend tracking.",
        "design": "Reflections use rules based on your answers. They may miss context. "
                  "You can change a feeling word, edit your answers, or finish at any time.",
        "scope": "A self-reflection tool, not medical advice or a crisis service. In immediate danger, contact local emergency services.",
        "limits": "HowAreYou is a non-diagnostic reflection tool. It cannot assess your safety, "
                  "provide therapy, or contact help for you. If anyone is in immediate danger, "
                  "contact local emergency services.",
        "privacy": "The app keeps answers in server memory for your current session; a full page reload starts a new session. Starting a new reflection clears "
                   "that mode’s previous answers and results. The app does not write reflections to files or "
                   "a database. Your browser remembers your chosen language for up to one year.",
        "model_privacy": "If you opt into model assistance and submit, the named provider receives the current "
                         "mode’s fixed choices and two generic actions to help select one. Custom words, notes and previous reflections are never sent. No provider request is made before you choose this option and submit. The hosting service and "
                         "any provider you use have their own data policies.",
    },
    "zh": {
        "title": "把情绪说清楚。",
        "intro": "可以从此刻的感受说起，也可以梳理最近反复出现的情绪。",
        "light": ("快速整理当下情绪", "给眼前的感受找一个贴切的词，选一件现在就能尝试的小事。"),
        "deep": ("梳理反复出现的模式", "回顾熟悉的情绪常在什么时候出现，以及出现前有哪些信号。"),
        "about": "关于 HowAreYou",
        "purpose": "HowAreYou 帮助你整理日常感受，选择下一步可以做的事。"
                   "快速整理聚焦一个当下的片段，模式梳理只根据本轮回答回顾一种感受反复出现时的情境，不保存历史，也不追踪趋势。",
        "design": "整理内容由规则结合你的回答生成，可能遗漏背景。你可以修改感受的名称、调整回答，也可以随时结束。",
        "scope": "供日常自我整理使用，不提供医疗建议或危机救援。若有紧迫危险，请联系当地急救服务。",
        "limits": "本工具仅供非诊断性的自我反思，无法评估安全状况、提供心理治疗或代为呼救。"
                  "若有人正面临紧迫危险，请联系当地急救服务。",
        "privacy": "回答暂存在服务器内存中，供当前会话使用；完整刷新页面会开始新的会话。在某个模式中重新开始，会清除该模式原有的回答和结果。"
                   "本应用不会将反思内容写入文件或数据库。浏览器会记住你主动选择的语言，最长一年。",
        "model_privacy": "若勾选模型协助并提交，界面标明的模型服务商将收到本模式的预设选项和两个通用行动，用来协助选一个。自定义词语、补充文字和历史反思不会发送；勾选并提交前不会请求模型。"
                         "托管平台和使用的模型服务商各自适用其数据政策。",
    },
}


def apply_style():
    st.html(Path(__file__).with_name("sakura.css"))
    petals = []
    for i in range(56):
        y = -2 + (i * 9) % 94
        delay = -1 * ((i * 1.9) % 34)
        duration = 16 + (i % 8) * 3.8
        size = 0.58 + (i % 8) * 0.15
        opacity = 0.25 + (i % 6) * 0.08
        drift = -18 + (i % 9) * 4
        petals.append(
            f'<span class="wind-petal" style="--y:{y}vh;--delay:{delay}s;--dur:{duration}s;--s:{size};--o:{opacity};--d:{drift}vh"></span>'
        )
    st.html('<div class="sakura-field" aria-hidden="true"><div class="sky-haze"></div>' + "".join(petals) + "</div>")


def _remember_language():
    st.session_state["save_language_preference"] = st.session_state.language_choice


def language_control():
    """Return a stable language ID on every page. Only explicit choices set a cookie."""
    if "language_choice" not in st.session_state:
        preferred = st.context.cookies.get(LANG_COOKIE)
        st.session_state.language_choice = preferred if preferred in LANGUAGES else "en"

    with st.container(key="howareyou_nav", horizontal=True, vertical_alignment="center"):
        st.html('<div class="brand"><span aria-hidden="true">✿</span> HowAreYou</div>')
        language = st.radio(
            "Language / 语言", LANGUAGES.keys(), format_func=LANGUAGES.__getitem__,
            horizontal=True, label_visibility="collapsed", key="language_choice",
            on_change=_remember_language,
        )

    preference = st.session_state.pop("save_language_preference", None)
    if preference in LANGUAGES:
        # The iframe receives only a validated language ID. HTTPS also supports
        # partitioned cookies when the app is embedded on another site.
        st.iframe(
            f"""<script>
            try {{
              const policy = location.protocol === "https:" || document.baseURI.startsWith("https:")
                ? "; Secure; SameSite=None; Partitioned" : "; SameSite=Lax";
              document.cookie = "{LANG_COOKIE}={preference}; Path=/; Max-Age=31536000" + policy;
            }} catch {{ /* The selection still works for this session if cookies are blocked. */ }}
            </script>""", height=1, width=1, tab_index=-1,
        )
    return language


def render_home(language, on_select):
    t = COPY[language]
    st.html(
        f'<section class="hero"><h1>{t["title"]}</h1><p>{t["intro"]}</p>'
        '<div class="hero-blossom" aria-hidden="true">' + '<i></i>' * 5 + '</div></section>'
    )
    for col, mode in zip(st.columns(2), ("light", "deep")):
        name, description = t[mode]
        with col, st.container(border=True, key=f"gate_{mode}"):
            st.button(name, key=f"open_{mode}", width="stretch", on_click=on_select, args=(mode,))
            st.caption(description)


def render_scope(language):
    st.caption(COPY[language]["scope"])


def render_about(language, provider=None):
    t = COPY[language]
    with st.expander(t["about"]):
        st.write(t["purpose"])
        st.write(t["design"])
        st.write(t["limits"])
        st.write(t["privacy"])
        if provider:
            st.write(t["model_privacy"])
        else:
            st.write("The hosting service has its own data handling policies." if language == "en"
                     else "托管平台另有其数据处理政策。")
