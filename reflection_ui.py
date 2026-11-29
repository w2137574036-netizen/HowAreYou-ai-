"""Shared presentation for the two HowAreYou reflection paths."""

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components


LANGUAGES = {"en": "English", "zh": "中文"}
LANG_COOKIE = "howareyou_language"

COPY = {
    "en": {
        "title": "Name the feeling.",
        "intro": "Start with this moment, or look at a feeling that keeps coming back.",
        "light": ("Quick Emotion Check", "Find a word for what you feel now and choose one thing to try."),
        "deep": ("Recurring Pattern Review", "Explore when a feeling returns and what you notice just before it."),
        "about": "About HowAreYou",
        "purpose": "Yihang Wang built HowAreYou to help people put everyday feelings into words. "
                   "The quick check focuses on one moment. The pattern review lets you compare "
                   "what tends to happen around a recurring feeling.",
        "design": "The quiet cherry blossoms and short choices leave room to think. "
                  "You decide which words fit and when to finish.",
        "limits": "HowAreYou is a non-diagnostic reflection tool. It cannot assess your safety, "
                  "provide therapy, or contact help for you. If anyone is in immediate danger, "
                  "contact local emergency services.",
        "privacy": "The app keeps answers in server memory for your session. Starting a new reflection clears "
                   "that mode’s previous answers and results. The app does not write reflections to files or "
                   "a database. Your browser remembers your chosen language for up to one year.",
        "model_privacy": "If you opt into model assistance and submit, the named provider receives the current "
                         "mode’s choices and optional note to help select an action. The hosting service and "
                         "any provider you use have their own data policies.",
    },
    "zh": {
        "title": "把情绪说清楚。",
        "intro": "可以从此刻的感受说起，也可以梳理最近反复出现的情绪。",
        "light": ("快速整理当下情绪", "给眼前的感受找一个贴切的词，选一件现在就能尝试的小事。"),
        "deep": ("梳理反复出现的模式", "回顾熟悉的情绪常在什么时候出现，以及出现前有哪些信号。"),
        "about": "关于 HowAreYou",
        "purpose": "Yihang Wang 开发了 HowAreYou，希望人们更容易说清日常感受。"
                   "快速整理聚焦一个当下的片段，模式梳理帮助你回顾一种感受反复出现时的情境。",
        "design": "淡淡的樱花和简短的选项给思考留出空间。你可以自己判断哪种说法贴切，也可以随时结束。",
        "limits": "本工具仅供非诊断性的自我反思，无法评估安全状况、提供心理治疗或代为呼救。"
                  "若有人正面临紧迫危险，请联系当地急救服务。",
        "privacy": "回答暂存在服务器内存中，供本次会话使用。在某个模式中重新开始，会清除该模式原有的回答和结果。"
                   "本应用不会将反思内容写入文件或数据库。浏览器会记住你主动选择的语言，最长一年。",
        "model_privacy": "若勾选模型协助并提交，界面标明的模型服务商将收到本模式的选项和自选补充文字，用来协助选择行动。"
                         "托管平台和使用的模型服务商各自适用其数据政策。",
    },
}


def apply_style():
    st.html(Path(__file__).with_name("sakura.css"))
    petals = []
    for i in range(8):
        petals.append(
            f'<i style="--y:{7 + (i * 19) % 85}vh;--delay:{-i * 5.7}s;'
            f'--dur:{38 + i % 5 * 3}s;--o:{0.09 + (i % 4) * 0.025:.3f};'
            f'--d:{-8 + (i % 5) * 3}vh"></i>'
        )
    st.html('<div class="sakura-field" aria-hidden="true">' + "".join(petals) + "</div>")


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
        components.html(
            f"""<script>
            try {{
              const policy = location.protocol === "https:" || document.baseURI.startsWith("https:")
                ? "; Secure; SameSite=None; Partitioned" : "; SameSite=Lax";
              document.cookie = "{LANG_COOKIE}={preference}; Path=/; Max-Age=31536000" + policy;
            }} catch {{ /* The selection still works for this session if cookies are blocked. */ }}
            </script>""", height=0, width=0,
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


def render_about(language, privacy_text=None):
    t = COPY[language]
    with st.expander(t["about"]):
        st.write(t["purpose"])
        st.write(t["design"])
        st.write(t["limits"])
        st.write(t["privacy"])
        st.write(t["model_privacy"])
        if privacy_text:
            st.write(privacy_text)
