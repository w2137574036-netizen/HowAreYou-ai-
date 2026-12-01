from html import escape

import streamlit as st

from model_support import configured_provider, select_action
from reflection import OPTIONS, default_answers, follow_up, label, reflection, summary
from reflection_ui import apply_style, language_control, render_about, render_home, render_scope
from safety import crisis_response, detect_crisis


UI = {
    "en": {
        "light": "Quick Emotion Check", "deep": "Recurring Pattern Review",
        "home": "Back to both modes", "step_words": ["Feeling", "Source", "Support"],
        "step_titles": ["Which feeling is closest?", "Where might it come from?", "What would help right now?"],
        "feeling": "Feeling", "intensity": "Intensity (optional; 1 = mild, 5 = very strong)",
        "feeling_word": "Your own feeling words (optional)", "rename": "Change the feeling word",
        "source": "Possible source", "need": "What you would like",
        "optional_feeling": "Feeling, if you can name it (optional)",
        "state": "Which state keeps coming back?", "scene": "When do you notice it?",
        "signal": "Which body, thought or behavior signal do you notice?",
        "optional_signal": "Any body, thought or behavior signal? (optional)",
        "support": "What kind of support would suit you?",
        "detail": "What happened, in your own words? (optional)",
        "privacy": "Leave out names, contact details, school or experiment details, and private health information. Answers stay in this session; see About.",
        "model": "Request optional action selection from {provider}",
        "consent": "Only if checked and submitted: {provider} receives fixed choices (feeling, intensity if set, context, signals and support) and two generic actions. Your own words and notes are excluded. Its data policies apply. If unavailable, local reflection still works.",
        "back": "Back", "next": "Continue", "start": "See my reflection",
        "result": "Your reflection", "edit": "Edit my answers", "finish": "Finish reflection",
        "follow": "Explore one part", "understand": "Understand it better", "action": "Take one small step",
        "trigger": "Find the trigger", "express": "Express it to someone",
        "done": "Reflection complete", "restart": "Start a new reflection",
        "local": "Built from your choices using local rules.",
        "fallback": "Model assistance was unavailable. Local rules selected your action.",
        "assisted": "Local rules built this reflection. {provider} selected the suggested action.",
        "crisis": "Get support now",
        "skip": "All questions are optional. Use your own words, choose a label, or continue without one.",
        "unset": "Leave unspecified", "review": "What you shared",
        "review_hint": "Check your answers here; use Back to change them before submitting.",
        "local_scope": "This review uses only what you share now. There is no saved history or trend tracking.",
        "optional_action": "You can try this, choose another action below, or finish here.",
    },
    "zh": {
        "light": "快速整理当下情绪", "deep": "梳理反复出现的模式",
        "home": "返回模式选择", "step_words": ["感受", "来源", "需要"],
        "step_titles": ["现在最接近哪种感受？", "它更可能从哪里来？", "此刻你想得到什么帮助？"],
        "feeling": "当下的感受", "intensity": "感受强度（选填；1 为轻微，5 为非常强烈）",
        "feeling_word": "用自己的词形容感受（选填）", "rename": "修改感受的名称",
        "source": "可能的来源", "need": "希望得到的帮助",
        "optional_feeling": "如果能找到合适的词，你的感受是什么？（选填）",
        "state": "最近反复出现的状态是什么？", "scene": "你常在什么时候察觉它？",
        "signal": "你会留意到什么身体、思维或行为信号？",
        "optional_signal": "你留意到身体、思维或行为的变化了吗？（选填）",
        "support": "哪种支持方式适合你？", "detail": "如果愿意，用自己的话写下发生了什么（选填）",
        "privacy": "请省略姓名、联系方式、学校、实验信息和健康隐私。回答仅保留在当前会话；详见关于。",
        "model": "请求 {provider} 协助选择行动（可选）",
        "consent": "仅在勾选并提交后，{provider} 才会收到预设选项（感受、已填写的强度、情境、信号及支持偏好）和两个通用行动。自定义词语与补充文字不会发送。该服务商的数据政策适用；服务不可用时仍可完成本地整理。",
        "back": "上一步", "next": "继续", "start": "查看我的整理",
        "result": "这次的整理", "edit": "调整我的回答", "finish": "结束本次反思",
        "follow": "再看看其中一部分", "understand": "更好地理解它", "action": "试一个小行动",
        "trigger": "梳理触发点", "express": "向别人表达",
        "done": "本次反思已结束", "restart": "重新开始一次反思",
        "local": "本次整理由本地规则根据你的选择生成。",
        "fallback": "模型协助暂不可用，本次行动已由本地规则选出。",
        "assisted": "本次整理由本地规则生成，{provider} 协助选择了行动。",
        "crisis": "现在先获得现实支持",
        "skip": "各项均可跳过。可以先写自己的词、选择标签，也可以暂时不命名。",
        "unset": "暂不填写", "review": "你刚才填写的内容",
        "review_hint": "可以在这里核对回答；提交前可用“上一步”修改。",
        "local_scope": "仅整理你这次提供的内容，不保存历史记录，也不追踪长期趋势。",
        "optional_action": "可以试试这个建议、在下方换一个行动，也可以直接结束。",
    },
}
FOLLOW_UPS = ("understand", "action", "trigger", "express")


def new_session():
    return {"step": 1, "screen": "questions", "answers": default_answers(None),
            "completed": [], "variant": "default", "source": "local", "use_model": False}


def set_mode(mode):
    st.session_state.mode = mode


def restart(mode):
    for key in list(st.session_state):
        if key.startswith(f"input_{mode}_"):
            del st.session_state[key]
    st.session_state.sessions[mode] = new_session()


def record_input(mode, field, key):
    session = st.session_state.sessions[mode]
    if field == "use_model":
        session["use_model"] = st.session_state[key]
        return
    value = st.session_state[key]
    session["answers"][field] = value
    if field in ("detail", "feeling_word"):
        kind = detect_crisis(session["answers"].get("detail", ""), session["answers"].get("feeling_word", ""))
        if kind:
            session.update(screen="crisis", crisis=kind)
            return
    if field == "feeling_word":
        session["answers"]["feeling"] = "my own words" if value.strip() else "unclear"
        session.update(source="local", variant="default")


def widget_args(mode, field, language):
    # Distinct widget instances may have translated labels. The draft survives their cleanup.
    key = f"input_{mode}_{field}_{language}"
    return dict(key=key, on_change=record_input, args=(mode, field, key))


def choice(mode, session, language, field, title=None):
    st.pills(UI[language][title or field], list(OPTIONS[field]),
             default=session["answers"].get(field) or None,
             format_func=lambda value: label(field, value, language),
             **widget_args(mode, field, language))


def intensity(mode, session, language):
    value = session["answers"].get("intensity")
    st.selectbox(UI[language]["intensity"], [1, 2, 3, 4, 5],
                 index=value - 1 if value else None, placeholder=UI[language]["unset"],
                 **widget_args(mode, "intensity", language))


def feeling_word(mode, session, language):
    st.text_input(UI[language]["feeling_word"], value=session["answers"].get("feeling_word", ""),
                  max_chars=80, **widget_args(mode, "feeling_word", language))



def render_steps(language, current):
    items = []
    for index, word in enumerate(UI[language]["step_words"], start=1):
        state = "current" if index == current else "past" if index < current else ""
        items.append(f'<span class="{state}">{index} · {escape(word)}</span>')
    st.markdown(f'<div class="steps">{"".join(items)}</div>', unsafe_allow_html=True)


def set_step(session, step):
    session["step"] = step


def submit(mode, session):
    answers = session["answers"]
    kind = detect_crisis(answers.get("detail", ""), answers.get("feeling_word", ""))
    if kind:
        session.update(screen="crisis", crisis=kind)
        return
    if session["screen"] != "questions":
        return
    session.update(screen="result", completed=[], source="local", variant="default")
    provider = st.session_state.get("active_provider")
    if session["use_model"] and provider:
        session["variant"], session["source"] = select_action(provider, answers, mode=mode)
        session["use_model"] = False
        for key in list(st.session_state):
            if key.startswith(f"input_{mode}_use_model_"):
                del st.session_state[key]
        if session["source"] == "fallback":
            st.session_state.failed_provider = provider


def last_inputs(mode, session, language):
    t = UI[language]
    st.caption(t["privacy"])
    st.text_area(t["detail"], value=session["answers"]["detail"], max_chars=1000, height=100,
                 **widget_args(mode, "detail", language))
    provider = st.session_state.get("active_provider")
    if provider:
        st.checkbox(t["model"].format(provider=provider), value=session["use_model"],
                    **widget_args(mode, "use_model", language))
        st.caption(t["consent"].format(provider=provider))


def render_light(language, session):
    t = UI[language]
    answers, step = session["answers"], session["step"]
    render_steps(language, step)
    st.subheader(t["step_titles"][step - 1], anchor=False)
    if step == 1:
        st.caption(t["skip"])
        st.caption(t["privacy"])
        feeling_word("light", session, language)
        choice("light", session, language, "feeling")
        intensity("light", session, language)
        st.button(t["next"], type="primary", on_click=set_step, args=(session, 2))
        return
    if step == 2:
        choice("light", session, language, "source")
        choice("light", session, language, "signal", "optional_signal")
    else:
        choice("light", session, language, "need")
        last_inputs("light", session, language)
        render_answers("light", session, language)
        st.caption(t["review_hint"])
    left, right = st.columns(2)
    left.button(t["back"], on_click=set_step, args=(session, step - 1), width="stretch")
    if step == 2:
        right.button(t["next"], type="primary", on_click=set_step, args=(session, 3),
                     width="stretch")
    elif right.button(t["start"], type="primary", width="stretch"):
        submit("light", session)
        st.rerun()


def render_deep(language, session):
    t = UI[language]
    st.caption(t["local_scope"])
    st.caption(t["skip"])
    st.caption(t["privacy"])
    feeling_word("deep", session, language)
    choice("deep", session, language, "state")
    choice("deep", session, language, "feeling", "optional_feeling")
    intensity("deep", session, language)
    for field in ("scene", "signal", "support"):
        choice("deep", session, language, field)
    last_inputs("deep", session, language)
    render_answers("deep", session, language)
    if st.button(t["start"], type="primary", width="stretch"):
        submit("deep", session)
        st.rerun()


def show_text(content):
    # Notes may include arbitrary Markdown, URLs or HTML. Render them as literal text.
    st.markdown('<div style="white-space:pre-line;overflow-wrap:anywhere">'
                + escape(content) + '</div>', unsafe_allow_html=True)


def render_answers(mode, session, language):
    t = UI[language]
    with st.expander(t["review"]):
        a = session["answers"]
        fields = ("feeling_word", "feeling", "intensity", "source", "signal", "need", "detail") if mode == "light" else ("feeling_word", "feeling", "intensity", "state", "scene", "signal", "support", "detail")
        for field in fields:
            value = a.get(field)
            shown = label(field, value, language) if field in OPTIONS and value else value
            show_text(f"{t[field]}: {shown if shown not in (None, '') else t['unset']}")


def complete_topic(session, kind):
    if session["screen"] == "result" and kind not in session["completed"]:
        session["completed"].append(kind)


def render_result(mode, language, session):
    t = UI[language]
    answers, variant = session["answers"], session["variant"]
    source = session["source"]
    st.subheader(t["result"], anchor=False)
    render_answers(mode, session, language)
    st.caption(t["optional_action"])
    if source != "local":
        st.caption(t["fallback"] if source == "fallback" else t["assisted"].format(provider=source))
    for heading, body in reflection(mode, answers, language, variant):
        with st.container(border=True):
            st.markdown(f"#### {heading}")
            show_text(body)
    with st.expander(t["rename"]):
        feeling_word(mode, session, language)
    st.button(t["finish"], type="primary", width="stretch",
              on_click=session.update, kwargs={"screen": "done"})
    for kind in session["completed"]:
        with st.container(border=True):
            st.markdown(f"#### {t[kind]}")
            show_text(follow_up(mode, answers, language, kind, variant))
    remaining = [kind for kind in FOLLOW_UPS if kind not in session["completed"]]
    if remaining:
        st.markdown(f"#### {t['follow']}")
        for index in range(0, len(remaining), 2):
            for column, kind in zip(st.columns(2), remaining[index:index + 2]):
                column.button(t[kind], key=f"follow_{mode}_{kind}", width="stretch",
                              on_click=complete_topic, args=(session, kind))
    st.button(t["edit"], on_click=session.update, kwargs={"screen": "questions", "step": 1})


def main():
    st.set_page_config(page_title="HowAreYou", page_icon="🌸", layout="centered")
    apply_style()
    language = language_control()
    render_scope(language)
    # Reading configuration does not contact a provider. Only consent + submission does.
    provider = configured_provider()
    st.session_state.active_provider = None if provider == st.session_state.get("failed_provider") else provider
    t = UI[language]
    if "sessions" not in st.session_state:
        st.session_state.sessions = {mode: new_session() for mode in ("light", "deep")}
        st.session_state.mode = None
    mode = st.session_state.mode
    if not mode:
        render_home(language, set_mode)
    else:
        session = st.session_state.sessions[mode]
        st.button(t["home"], key="back_home", on_click=set_mode, args=(None,))
        st.header(t[mode], anchor=False)
        if session["screen"] == "questions":
            if mode == "light":
                render_light(language, session)
            else:
                render_deep(language, session)
        elif session["screen"] == "result":
            render_result(mode, language, session)
        else:
            if session["screen"] == "crisis":
                st.subheader(t["crisis"], anchor=False)
                st.warning(crisis_response(language, session["crisis"]))
            else:
                st.subheader(t["done"], anchor=False)
                show_text(summary(mode, session["answers"], language,
                                  session["completed"], session["variant"]))
            st.button(t["restart"], type="primary", on_click=restart, args=(mode,))
    render_about(language, provider=provider)


if __name__ == "__main__":
    main()
