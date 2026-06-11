import os
import re
import socket
import time
from html import escape

import httpx
import streamlit as st
from anthropic import Anthropic
from openai import OpenAI


def config_value(name, default=None):
    env_value = os.environ.get(name)
    if env_value:
        return env_value
    try:
        return st.secrets.get(name, default)
    except Exception:
        return default


MODEL_NAME = config_value("ZHIPU_MODEL", "glm-4")
ZHIPU_API_KEY = config_value("ZHIPU_API_KEY")
DEEPSEEK_API_KEY = config_value("DEEPSEEK_API_KEY")
DEEPSEEK_MODEL = config_value("DEEPSEEK_MODEL", "deepseek-chat")
ANTHROPIC_API_KEY = config_value("ANTHROPIC_API_KEY")
ANTHROPIC_MODEL = config_value("ANTHROPIC_MODEL", "claude-sonnet-4-6")
MODEL_PROXY_URL = config_value("MODEL_PROXY_URL")
MODEL_TIMEOUT_SECONDS = float(config_value("MODEL_TIMEOUT_SECONDS", 45))
LOCAL_PROXY_PORT = int(config_value("LOCAL_PROXY_PORT", 7897))

CRISIS_KEYWORDS = (
    "自杀",
    "想死",
    "不想活",
    "活不下去",
    "伤害自己",
    "伤害别人",
    "割腕",
    "跳楼",
    "吞药",
    "suicide",
    "kill myself",
    "self harm",
)

WIDGET_KEYS = (
    "language_choice",
    "feeling_choice",
    "intensity_choice",
    "source_choice",
    "need_choice",
    "detail_choice",
    "profile_state_choice",
    "profile_scene_choice",
    "profile_signal_choice",
    "profile_support_choice",
    "profile_detail_choice",
    "follow_text",
)

UI = {
    "zh": {
        "clear": "清空",
        "caption": "一个非诊断的情绪整理工具：把模糊不适转成情绪命名、可能原因和一个可做的小行动。",
        "hero_line": "把情绪说清楚。",
        "safety": "它不能替代心理咨询或诊断；如果涉及自伤、伤人或无法保证安全，请先联系现实中的可信成年人、心理老师或急救支持。",
        "model_claude": "Claude 已连接",
        "model_deepseek": "DeepSeek 密钥已配置",
        "model_zhipu": "Zhipu 已连接",
        "model_demo": "本地演示",
        "gate_label": "选择这次要整理什么",
        "light_name": "快速整理当下情绪",
        "deep_name": "梳理反复出现的模式",
        "light_hint": "选感受、来源和需要，生成一个解释和一个小行动",
        "deep_hint": "整理最近反复出现的状态、场景、信号和支持方式",
        "step_words": ["靠近", "来源", "需要"],
        "step_titles": ["现在最接近哪种感受？", "它更可能从哪里来？", "你现在最需要哪种帮助？"],
        "feelings": ["乱", "堵", "累", "空", "怕", "烦", "委屈", "说不清"],
        "sources": ["身体", "关系", "任务", "未来", "过去", "评价", "孤独", "其他"],
        "needs": ["安静下来", "被理解", "拆小一步", "换个角度", "说给别人听"],
        "intensity": "有多重",
        "detail": "愿意的话，留一句发生了什么",
        "detail_placeholder": "不用完整。比如：一想到开始，就像被按住。",
        "back": "返回",
        "next": "继续",
        "start": "开始整理",
        "result_title": "整理结果",
        "result_hint": "下面会生成情绪命名、可能机制和一个低风险小行动。",
        "your_trace": "你留下的线索",
        "answer_trace": "HowAreYou",
        "streaming": "正在浮出来",
        "edit": "重新选",
        "continue_label": "继续细化",
        "continuations_light": ["更准确地命名", "给一个今天能做的小行动", "改成更直接的话"],
        "continuations_deep": ["做成一周微计划", "继续找触发点", "变成执行清单"],
        "follow_label": "还有一句没说完",
        "follow_placeholder": "比如：我其实怕的不是这件事，是它证明我不够好。",
        "follow_button": "接着看",
        "empty_follow": "先写一点，再继续。",
        "profile_title": "梳理反复出现的状态",
        "profile_state": "最近常回来的状态",
        "profile_states": ["反复内耗", "容易耗尽", "启动困难", "关系敏感", "睡眠拖累", "目标太散"],
        "profile_scene": "它常在哪些时候出现",
        "profile_scenes": ["独处时", "被评价时", "开始之前", "结束之后", "人群里", "夜里"],
        "profile_signal": "它来之前，身体或行为会怎样",
        "profile_signals": ["心口发紧", "刷手机逃开", "脑子变吵", "突然很困", "想解释很多", "开始责备自己"],
        "profile_support": "哪种帮助更可能有用",
        "profile_supports": ["有人帮我拆小", "先让我安静", "给我几个选择", "说得直接一点", "把原因讲清", "给我可执行顺序"],
        "profile_detail": "补充一点背景，方便生成更具体的整理",
        "profile_placeholder": "只写你愿意放进来的信息。系统不会默认假设你的学校、家庭或目标。",
        "deep_start": "生成整理",
    },
    "en": {
        "clear": "Clear",
        "caption": "A non-diagnostic emotion-organization tool that turns vague distress into a clearer label, possible mechanism, and one small action.",
        "hero_line": "Name the feeling.",
        "safety": "It does not replace counseling or diagnosis. If safety is at risk, contact a trusted adult, counselor, emergency service, or crisis support first.",
        "model_claude": "Claude connected",
        "model_deepseek": "DeepSeek key configured",
        "model_zhipu": "Zhipu connected",
        "model_demo": "Local demo",
        "gate_label": "Choose what to organize",
        "light_name": "Quick Emotion Check",
        "deep_name": "Recurring Pattern Review",
        "light_hint": "Choose feeling, source, and need; get one explanation and one small action",
        "deep_hint": "Organize recurring states, scenes, signals, and support style",
        "step_words": ["near", "source", "need"],
        "step_titles": ["Which feeling is closest?", "Where might it come from?", "What kind of help is needed first?"],
        "feelings": ["messy", "blocked", "tired", "empty", "afraid", "irritated", "hurt", "unclear"],
        "sources": ["body", "relationship", "task", "future", "past", "judgment", "loneliness", "other"],
        "needs": ["quiet down", "be understood", "one small step", "new angle", "words for someone"],
        "intensity": "How heavy",
        "detail": "If you want, leave one sentence",
        "detail_placeholder": "It does not need to be complete. Example: when I think of starting, I feel pinned down.",
        "back": "Back",
        "next": "Continue",
        "start": "Begin",
        "result_title": "Organized Result",
        "result_hint": "The result will name the feeling, explain a possible mechanism, and give one low-risk action.",
        "your_trace": "Your trace",
        "answer_trace": "HowAreYou",
        "streaming": "appearing",
        "edit": "Choose again",
        "continue_label": "Continue refining",
        "continuations_light": ["name it more accurately", "give one action for today", "make it more direct"],
        "continuations_deep": ["make a 7-day micro plan", "keep finding the trigger", "turn it into an action list"],
        "follow_label": "One sentence still left",
        "follow_placeholder": "For example: I am not afraid of the task. I am afraid it proves I am not enough.",
        "follow_button": "Keep looking",
        "empty_follow": "Write a little first.",
        "profile_title": "Review a recurring state",
        "profile_state": "Recent recurring state",
        "profile_states": ["rumination", "easily drained", "hard to start", "relationship sensitivity", "sleep drag", "scattered goals"],
        "profile_scene": "When it often appears",
        "profile_scenes": ["alone", "being judged", "before starting", "after finishing", "in groups", "at night"],
        "profile_signal": "What happens before it arrives",
        "profile_signals": ["chest tightens", "scrolling away", "thoughts get loud", "suddenly sleepy", "over-explaining", "self-blame starts"],
        "profile_support": "What help is more likely to work",
        "profile_supports": ["make it smaller with me", "let me get quiet first", "give me choices", "be more direct", "explain the mechanism", "give me order"],
        "profile_detail": "Add brief context so the result can be more specific",
        "profile_placeholder": "Only write what you want to include. The system will not assume your school, family, or goals.",
        "deep_start": "Generate result",
    },
}


def get_system_prompt(language):
    if language == "en":
        return """
You are HowAreYou: a calm, precise companion for emotional naming and next steps.

Boundaries:
- Do not diagnose or pretend to provide therapy.
- If safety risk appears, direct the user to real-world help immediately.
- Do not assume private background. Use only what the user gave.

Style:
- Minimal, vivid, concrete. No corporate AI tone.
- Avoid "not X but Y" as a repeated structure.
- No generic reassurance, no productivity cliches.
- Use short paragraphs. Let silence and space exist.

For quick mode:
- Name what seems present.
- Explain one possible mechanism in plain language.
- Give one small action for today.
- End with three concrete continuation choices.

For slow mode:
- Build from recurring state, scene, signal, support style, and user-supplied detail.
- Give specific, executable suggestions.
- End each suggestion with possible next directions.
"""
    return """
你是 HowAreYou：一个冷静、精准、有人味的情绪命名与下一步整理工具。

边界：
- 不诊断，不冒充心理咨询或治疗。
- 如果出现自伤、伤人、想死、无法保证安全等内容，立刻把重点转向现实求助。
- 不默认使用用户私人背景。用户没主动写，就不要假设学校、申请、家庭、目标。

风格：
- 少字，具体，有画面。
- 不要反复使用“不是……而是……”句式。
- 不要客服腔，不要鸡汤，不要普通效率建议。
- 段落短一点，让页面有呼吸。

此刻落花：
- 命名当下。
- 用普通语言解释一个可能机制。
- 给今天能做的一小步。
- 结尾给三个能继续选择的方向。

慢慢看见：
- 只根据用户提供的状态、场景、信号、帮助偏好和补充信息生成。
- 建议要具体可执行。
- 每条建议后留出后续方向。
"""


def get_zhipu_client():
    if not ZHIPU_API_KEY:
        return None
    return OpenAI(
        api_key=ZHIPU_API_KEY,
        base_url="https://open.bigmodel.cn/api/paas/v4/",
        timeout=MODEL_TIMEOUT_SECONDS,
        http_client=get_http_client(),
    )


def get_deepseek_client():
    if not DEEPSEEK_API_KEY:
        return None
    return OpenAI(
        api_key=DEEPSEEK_API_KEY,
        base_url="https://api.deepseek.com",
        timeout=MODEL_TIMEOUT_SECONDS,
        http_client=get_http_client(),
    )


def get_anthropic_client():
    if not ANTHROPIC_API_KEY:
        return None
    return Anthropic(
        api_key=ANTHROPIC_API_KEY,
        timeout=MODEL_TIMEOUT_SECONDS,
        http_client=get_http_client(),
    )


def local_proxy_url():
    try:
        with socket.create_connection(("127.0.0.1", LOCAL_PROXY_PORT), timeout=0.2):
            return f"http://127.0.0.1:{LOCAL_PROXY_PORT}"
    except OSError:
        return None


def resolved_proxy_url():
    explicit_proxy = MODEL_PROXY_URL or os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or os.environ.get("ALL_PROXY")
    if explicit_proxy:
        return explicit_proxy
    return local_proxy_url()


def get_http_client():
    proxy_url = resolved_proxy_url()
    timeout = httpx.Timeout(MODEL_TIMEOUT_SECONDS, connect=min(12, MODEL_TIMEOUT_SECONDS))
    if proxy_url:
        return httpx.Client(proxy=proxy_url, timeout=timeout)
    return httpx.Client(timeout=timeout)


def model_status(language):
    t = UI[language]
    if ANTHROPIC_API_KEY:
        return t["model_claude"]
    if DEEPSEEK_API_KEY:
        return t["model_deepseek"]
    if ZHIPU_API_KEY:
        return t["model_zhipu"]
    return t["model_demo"]


def default_checkin(language):
    t = UI[language]
    return {
        "feeling": t["feelings"][0],
        "intensity": 3,
        "source": t["sources"][0],
        "need": t["needs"][0],
        "detail": "",
    }


def default_profile(language):
    t = UI[language]
    return {
        "state": t["profile_states"][0],
        "scene": t["profile_scenes"][0],
        "signal": t["profile_signals"][0],
        "support": t["profile_supports"][0],
        "detail": "",
    }


def clear_widgets():
    for key in WIDGET_KEYS:
        st.session_state.pop(key, None)


def reset_page(language):
    clear_widgets()
    st.session_state.active_language = language
    st.session_state.mode = "light"
    st.session_state.step = 1
    st.session_state.checkin = default_checkin(language)
    st.session_state.profile = default_profile(language)
    st.session_state.messages = [{"role": "system", "content": get_system_prompt(language)}]
    st.session_state.visible_messages = []
    st.session_state.pending_turn = None
    st.session_state.last_mode = "light"


def ensure_state(language):
    if "active_language" not in st.session_state or st.session_state.active_language != language:
        reset_page(language)
    for key, value in {
        "mode": "light",
        "step": 1,
        "checkin": default_checkin(language),
        "profile": default_profile(language),
        "messages": [{"role": "system", "content": get_system_prompt(language)}],
        "visible_messages": [],
        "pending_turn": None,
        "last_mode": "light",
    }.items():
        if key not in st.session_state:
            st.session_state[key] = value


def is_crisis(text):
    lowered = text.lower()
    return any(keyword in lowered for keyword in CRISIS_KEYWORDS)


def crisis_response(language):
    if language == "en":
        return (
            "I am pausing the ordinary reflection because this may involve immediate safety.\n\n"
            "Please contact a real person now: a trusted adult nearby, a school counselor, emergency services, or professional crisis support. "
            "If there is anything near you that could be used to hurt yourself, move it away and go where another person is present.\n\n"
            "The first task is safety. Explanation can wait."
        )
    return (
        "我先停下普通整理，因为这可能已经涉及安全。\n\n"
        "请现在就联系现实中的人：身边可信成年人、学校心理老师、当地急救电话或专业危机支持。"
        "如果身边有可能伤害自己的东西，先放远，去一个有人在的地方。\n\n"
        "第一件事是安全。解释可以晚一点。"
    )


def safe_html(content):
    return escape(content).replace("\n\n", "<br><br>").replace("\n", "<br>")


def message_html(language, role, content, streaming=False):
    t = UI[language]
    label = t["your_trace"] if role == "user" else t["answer_trace"]
    cursor = '<span class="stream-cursor"></span>' if streaming else ""
    return f"""
    <div class="message {role}">
      <div class="message-label">{escape(label)}</div>
      <div class="message-body">{safe_html(content)}{cursor}</div>
    </div>
    """


def show_message(language, role, content):
    st.markdown(message_html(language, role, content), unsafe_allow_html=True)


def update_placeholder(placeholder, language, answer, streaming=True):
    placeholder.markdown(message_html(language, "assistant", answer, streaming), unsafe_allow_html=True)


def demo_response(language, mode, prompt):
    prompt_lower = prompt.lower()
    selected = ""
    zh_match = re.search(r"用户选择继续方向：(.+)", prompt)
    en_match = re.search(r"The user chose: (.+)", prompt)
    if zh_match:
        selected = zh_match.group(1).strip()
    elif en_match:
        selected = en_match.group(1).strip()
    selected_lower = selected.lower()
    if language == "en":
        if "sharper" in selected_lower:
            return "Sharper: this sounds less like simple tiredness and more like pressure without a clean exit. Try naming the exact moment where the body starts pulling away. Continue with: the body signal, the first avoidance move, or the sentence you cannot say out loud."
        if "small action" in selected_lower or "7-day" in selected_lower:
            return "One small action: set a 12-minute window and touch only the entrance, not the whole task. Open the file, write the first ugly sentence, then stop on purpose. Continue with: make it 5 minutes, make it social, or make it stricter."
        if "direct" in selected_lower or "stricter" in selected_lower:
            return "Direct version: stop trying to solve the whole feeling before you move. Pick the smallest visible part and do it badly for ten minutes. Continue with: a timer plan, a line to tell someone, or the next obstacle."
        if mode == "deep":
            return "Pattern: this seems to return before starting, around judgment, and when the body is already carrying tension. Today, do not ask for motivation. Ask for a smaller threshold. Choose one place where the task can begin without needing to prove anything. Continue with: a seven-day rhythm, the trigger chain, or a stricter action order."
        return "It sounds like the feeling has arrived before the story is ready. Start with the body: where is it tight, heavy, or blank? Give it one small name, then reduce the next action until it no longer feels like a verdict. Continue with: make the name sharper, give one tiny action, or say it more directly."
    if "更准" in selected or "触发" in selected:
        return "更准一点：这不像单纯的累，更像“还没开始就已经被结果盯住”。身体先紧起来，是因为它把这件事当成了评判。你可以继续看：最早发紧的瞬间、你躲开的第一个动作、或者那句说不出口的话。"
    if "小动作" in selected or "微计划" in selected:
        return "今天只做一个很小的入口：给自己 12 分钟，只碰开头，不碰结论。打开、写一句很丑的第一版、到点停下。你可以继续选：缩成 5 分钟、找人陪着做、或者把顺序写死。"
    if "直接" in selected or "更狠" in selected:
        return "直接说：别再等感觉整理好才开始。你现在需要的不是想通，是把动作小到无法拒绝。先做十分钟很烂的版本。你可以继续选：计时器版本、发给别人的一句话、或者下一处阻力。"
    if mode == "deep":
        return "这个模式像是：它常在开始前、被评价时、身体已经发紧的时候回来。今天先别找动力，找门槛。把任务缩到一个不需要证明自己的入口。你可以继续选：一周节奏、触发链、或者更严格的执行顺序。"
    return "它好像先从身体里起风，故事还没来得及说完整。先不用解释全部，找一个最小的名字：乱、堵、累，或者说不清。然后把下一步缩到不会像审判。你可以继续选：说得更准、给一个小动作、或换成更直接的话。"


def demo_chunks(text):
    for paragraph in text.strip().split("\n\n"):
        pieces = [piece for piece in re.split(r"(?<=[。！？.!?])", paragraph) if piece]
        for piece in pieces:
            yield piece
        yield "\n\n"


def append_error(language, answer, error=None, fallback=None):
    error_text = str(error or "")
    if "Insufficient Balance" in error_text or "402" in error_text:
        tail = "模型余额不足。先用本地整理接住这一轮。" if language == "zh" else "The model balance is insufficient. Using local reflection for this turn."
    else:
        tail = "模型连接断了一下。先用本地整理接住这一轮。" if language == "zh" else "The model connection broke. Using local reflection for this turn."
    if fallback:
        tail = f"{tail}\n\n{fallback.strip()}"
    return f"{answer.rstrip()}\n\n{tail}" if answer.strip() else tail


def stream_answer(language, prompt, placeholder, mode):
    if is_crisis(prompt):
        answer = crisis_response(language)
        update_placeholder(placeholder, language, answer, streaming=False)
        return answer

    update_placeholder(placeholder, language, UI[language]["streaming"], streaming=True)
    answer = ""
    anthropic_client = get_anthropic_client()
    deepseek_client = get_deepseek_client()
    zhipu_client = get_zhipu_client()

    if anthropic_client:
        try:
            api_messages = [m for m in st.session_state.messages if m["role"] != "system"]
            with anthropic_client.messages.stream(
                model=ANTHROPIC_MODEL,
                max_tokens=850,
                temperature=0.56,
                system=get_system_prompt(language),
                messages=api_messages,
            ) as stream:
                for text in stream.text_stream:
                    if not text:
                        continue
                    answer += text
                    update_placeholder(placeholder, language, answer, streaming=True)
        except Exception as error:
            answer = append_error(language, answer, error, demo_response(language, mode, prompt))
        update_placeholder(placeholder, language, answer, streaming=False)
        return answer

    if deepseek_client:
        try:
            response = deepseek_client.chat.completions.create(
                model=DEEPSEEK_MODEL,
                messages=st.session_state.messages,
                temperature=0.5,
                stream=True,
            )
            for chunk in response:
                choices = getattr(chunk, "choices", None) or []
                if not choices:
                    continue
                delta = getattr(choices[0], "delta", None)
                text = getattr(delta, "content", None)
                if not text:
                    continue
                answer += text
                update_placeholder(placeholder, language, answer, streaming=True)
        except Exception as error:
            answer = append_error(language, answer, error, demo_response(language, mode, prompt))
        update_placeholder(placeholder, language, answer, streaming=False)
        return answer

    if zhipu_client:
        try:
            response = zhipu_client.chat.completions.create(
                model=MODEL_NAME,
                messages=st.session_state.messages,
                temperature=0.5,
                stream=True,
            )
            for chunk in response:
                choices = getattr(chunk, "choices", None) or []
                if not choices:
                    continue
                delta = getattr(choices[0], "delta", None)
                text = getattr(delta, "content", None)
                if not text:
                    continue
                answer += text
                update_placeholder(placeholder, language, answer, streaming=True)
        except Exception as error:
            answer = append_error(language, answer, error, demo_response(language, mode, prompt))
        update_placeholder(placeholder, language, answer, streaming=False)
        return answer

    for chunk in demo_chunks(demo_response(language, mode, prompt)):
        answer += chunk
        update_placeholder(placeholder, language, answer, streaming=True)
        time.sleep(0.04)
    update_placeholder(placeholder, language, answer, streaming=False)
    return answer


def process_turn(language, prompt, visible, mode):
    st.session_state.messages.append({"role": "user", "content": prompt})
    st.session_state.visible_messages.append({"role": "user", "content": visible})
    show_message(language, "user", visible)
    placeholder = st.empty()
    answer = stream_answer(language, prompt, placeholder, mode)
    st.session_state.messages.append({"role": "assistant", "content": answer})
    st.session_state.visible_messages.append({"role": "assistant", "content": answer})


def build_light_prompt(language, checkin):
    detail = checkin["detail"].strip() or ("用户没有补充具体事件。" if language == "zh" else "The user did not add a specific event.")
    if language == "en":
        return f"""
Quick mode.
Feeling: {checkin["feeling"]}
Intensity: {checkin["intensity"]}/5
Source: {checkin["source"]}
Need: {checkin["need"]}
Detail: {detail}
Respond with emotional naming, one plain mechanism, one tiny action, and continuation choices.
"""
    return f"""
此刻落花模式。
感觉：{checkin["feeling"]}
强度：{checkin["intensity"]}/5
来源：{checkin["source"]}
需要：{checkin["need"]}
补充：{detail}
请做情绪命名、一个普通语言机制解释、一个很小的今日动作，并给继续选项。
"""


def visible_light(language, checkin):
    if language == "en":
        visible = f"{checkin['feeling']} · {checkin['intensity']}/5 · {checkin['source']} · needs {checkin['need']}"
        if checkin["detail"].strip():
            visible += f"\n\n{checkin['detail'].strip()}"
        return visible
    visible = f"{checkin['feeling']} · {checkin['intensity']}/5 · {checkin['source']} · 想要{checkin['need']}"
    if checkin["detail"].strip():
        visible += f"\n\n{checkin['detail'].strip()}"
    return visible


def build_deep_prompt(language, profile):
    detail = profile["detail"].strip() or ("用户没有额外背景；不要假设私人信息。" if language == "zh" else "No extra background; do not assume private information.")
    if language == "en":
        return f"""
Slow mode.
Recurring state: {profile["state"]}
Scene: {profile["scene"]}
Signal: {profile["signal"]}
Helpful style: {profile["support"]}
User-supplied detail: {detail}
Use only this information. Do not assume school, family, applications, money, or private goals unless stated.
Give specific, executable guidance and continuation choices.
"""
    return f"""
慢慢看见模式。
反复状态：{profile["state"]}
常见场景：{profile["scene"]}
出现信号：{profile["signal"]}
更可能有效的帮助：{profile["support"]}
用户主动补充：{detail}
只能使用这些信息。不要默认假设学校、申请、经济、家庭或私人目标。
请给具体、可执行的建议，并留下继续选项。
"""


def visible_deep(language, profile):
    if language == "en":
        visible = f"{profile['state']} · appears {profile['scene']} · signal: {profile['signal']} · help: {profile['support']}"
        if profile["detail"].strip():
            visible += f"\n\n{profile['detail'].strip()}"
        return visible
    visible = f"{profile['state']} · 常在{profile['scene']} · 信号是{profile['signal']} · 需要{profile['support']}"
    if profile["detail"].strip():
        visible += f"\n\n{profile['detail'].strip()}"
    return visible


def continuation_prompt(language, choice, mode):
    previous = ""
    for message in reversed(st.session_state.visible_messages):
        if message["role"] == "assistant":
            previous = message["content"][-1200:]
            break
    if language == "en":
        return f"""
The user chose: {choice}
Mode: {mode}
Previous answer excerpt:
{previous}

Continue from that exact direction. Do not repeat the previous answer. Produce a new, changed response.
If other option labels appear inside the previous excerpt, ignore them. Follow only: {choice}.
"""
    return f"""
用户选择继续方向：{choice}
模式：{"慢慢看见" if mode == "deep" else "此刻落花"}
上一段回答节选：
{previous}

请沿着“{choice}”这个具体方向继续。上一段里如果出现其他按钮文字，请忽略。不要复述上一段，要生成新的内容。
"""


def render_background():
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
    st.markdown(
        f"""
        <div class="sakura-field" aria-hidden="true">
          <div class="sky-haze"></div>
          {''.join(petals)}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_header(language):
    t = UI[language]
    st.markdown(
        f"""
        <section class="hero">
          <div class="brand">HowAreYou</div>
          <h1>{escape(t["hero_line"])}</h1>
          <p>{escape(t["caption"])}</p>
        </section>
        <div class="safety-line">{escape(t["safety"])}</div>
        """,
        unsafe_allow_html=True,
    )


def set_mode(mode):
    if st.session_state.mode != mode:
        st.session_state.mode = mode
        st.session_state.step = 1
        st.session_state.pending_turn = None


def render_gate(language):
    t = UI[language]
    st.markdown(f'<div class="gate-label">{escape(t["gate_label"])}</div>', unsafe_allow_html=True)
    left, right = st.columns(2)
    with left:
        st.markdown(f'<div class="gate-text"><b>{escape(t["light_name"])}</b><span>{escape(t["light_hint"])}</span></div>', unsafe_allow_html=True)
        if st.button(t["light_name"], use_container_width=True, type="primary" if st.session_state.mode == "light" else "secondary"):
            set_mode("light")
            st.rerun()
    with right:
        st.markdown(f'<div class="gate-text"><b>{escape(t["deep_name"])}</b><span>{escape(t["deep_hint"])}</span></div>', unsafe_allow_html=True)
        if st.button(t["deep_name"], use_container_width=True, type="primary" if st.session_state.mode == "deep" else "secondary"):
            set_mode("deep")
            st.rerun()


def render_steps(language, current):
    t = UI[language]
    items = []
    for index, word in enumerate(t["step_words"], start=1):
        state = "current" if index == current else "past" if index < current else ""
        items.append(f'<span class="{state}">{escape(word)}</span>')
    st.markdown(f'<div class="steps">{"".join(items)}</div>', unsafe_allow_html=True)


def render_light(language):
    t = UI[language]
    checkin = st.session_state.checkin
    render_steps(language, st.session_state.step)
    st.markdown(f'<h2 class="question">{escape(t["step_titles"][st.session_state.step - 1])}</h2>', unsafe_allow_html=True)

    if st.session_state.step == 1:
        checkin["feeling"] = st.pills(
            "",
            t["feelings"],
            default=checkin["feeling"],
            required=True,
            key="feeling_choice",
            label_visibility="collapsed",
            width="stretch",
        )
        checkin["intensity"] = st.slider(t["intensity"], 1, 5, int(checkin["intensity"]), key="intensity_choice")
        if st.button(t["next"], type="primary", use_container_width=True):
            st.session_state.step = 2
            st.rerun()

    elif st.session_state.step == 2:
        checkin["source"] = st.pills(
            "",
            t["sources"],
            default=checkin["source"],
            required=True,
            key="source_choice",
            label_visibility="collapsed",
            width="stretch",
        )
        left, right = st.columns(2)
        if left.button(t["back"], use_container_width=True):
            st.session_state.step = 1
            st.rerun()
        if right.button(t["next"], type="primary", use_container_width=True):
            st.session_state.step = 3
            st.rerun()

    elif st.session_state.step == 3:
        checkin["need"] = st.pills(
            "",
            t["needs"],
            default=checkin["need"],
            required=True,
            key="need_choice",
            label_visibility="collapsed",
            width="stretch",
        )
        checkin["detail"] = st.text_area(
            t["detail"],
            value=checkin["detail"],
            placeholder=t["detail_placeholder"],
            height=110,
            key="detail_choice",
        )
        left, right = st.columns(2)
        if left.button(t["back"], use_container_width=True):
            st.session_state.step = 2
            st.rerun()
        if right.button(t["start"], type="primary", use_container_width=True):
            st.session_state.pending_turn = {
                "prompt": build_light_prompt(language, checkin),
                "visible": visible_light(language, checkin),
                "mode": "light",
            }
            st.session_state.step = 4
            st.rerun()


def render_deep(language):
    t = UI[language]
    profile = st.session_state.profile
    st.markdown(f'<h2 class="question">{escape(t["profile_title"])}</h2>', unsafe_allow_html=True)
    profile["state"] = st.pills(t["profile_state"], t["profile_states"], default=profile["state"], required=True, key="profile_state_choice", width="stretch")
    profile["scene"] = st.pills(t["profile_scene"], t["profile_scenes"], default=profile["scene"], required=True, key="profile_scene_choice", width="stretch")
    profile["signal"] = st.pills(t["profile_signal"], t["profile_signals"], default=profile["signal"], required=True, key="profile_signal_choice", width="stretch")
    profile["support"] = st.pills(t["profile_support"], t["profile_supports"], default=profile["support"], required=True, key="profile_support_choice", width="stretch")
    profile["detail"] = st.text_area(t["profile_detail"], value=profile["detail"], placeholder=t["profile_placeholder"], height=120, key="profile_detail_choice")
    if st.button(t["deep_start"], type="primary", use_container_width=True):
        st.session_state.pending_turn = {
            "prompt": build_deep_prompt(language, profile),
            "visible": visible_deep(language, profile),
            "mode": "deep",
        }
        st.session_state.step = 4
        st.rerun()


def render_continuations(language):
    t = UI[language]
    mode = st.session_state.last_mode
    options = t["continuations_deep"] if mode == "deep" else t["continuations_light"]
    st.markdown(f'<div class="continue-label">{escape(t["continue_label"])}</div>', unsafe_allow_html=True)
    cols = st.columns(3)
    for index, option in enumerate(options):
        if cols[index].button(option, use_container_width=True, key=f"cont_{mode}_{index}_{len(st.session_state.messages)}"):
            st.session_state.pending_turn = {
                "prompt": continuation_prompt(language, option, mode),
                "visible": option,
                "mode": mode,
            }
            st.rerun()


def render_result(language):
    t = UI[language]
    st.markdown(
        f"""
        <section class="result-head">
          <h2>{escape(t["result_title"])}</h2>
          <p>{escape(t["result_hint"])}</p>
        </section>
        """,
        unsafe_allow_html=True,
    )
    for message in st.session_state.visible_messages:
        show_message(language, message["role"], message["content"])

    pending = st.session_state.pending_turn
    if pending:
        st.session_state.last_mode = pending.get("mode", st.session_state.mode)
        st.session_state.pending_turn = None
        process_turn(language, pending["prompt"], pending["visible"], st.session_state.last_mode)

    if st.session_state.visible_messages:
        render_continuations(language)
        if st.button(t["edit"], use_container_width=True):
            st.session_state.step = 1
            st.rerun()

    with st.expander(t["follow_label"]):
        text = st.text_area("", placeholder=t["follow_placeholder"], height=110, key="follow_text", label_visibility="collapsed")
        if st.button(t["follow_button"], use_container_width=True):
            if text.strip():
                st.session_state.pending_turn = {"prompt": text.strip(), "visible": text.strip(), "mode": st.session_state.last_mode}
                st.rerun()
            else:
                st.warning(t["empty_follow"])


st.set_page_config(page_title="HowAreYou", page_icon="🌸", layout="centered")

st.markdown(
    """
    <style>
      :root {
        --ink: #3e2432;
        --muted: #785b66;
        --rose: #d87595;
        --rose-deep: #8d3f5b;
        --paper: rgba(255, 250, 247, .72);
        --paper-strong: rgba(255, 253, 251, .88);
        --sky: #edf8fb;
        --green: #dcecd9;
      }
      @keyframes sky-drift {
        from { transform: translate3d(-2vw, 0, 0); }
        to { transform: translate3d(2vw, -1vh, 0); }
      }
      @keyframes petal-wind {
        0% {
          transform: translate3d(-18vw, var(--y), 0) rotate(-80deg) scale(var(--s));
          opacity: 0;
          filter: blur(0);
        }
        14% { opacity: var(--o); }
        42% {
          transform: translate3d(43vw, calc(var(--y) + 8vh), 0) rotate(130deg) scale(var(--s));
          opacity: var(--o);
          filter: blur(0);
        }
        58% {
          transform: translate3d(52vw, calc(var(--y) + 7vh), 0) rotate(190deg) scale(var(--s));
          opacity: var(--o);
          filter: blur(.4px);
        }
        100% {
          transform: translate3d(116vw, calc(var(--y) + var(--d)), 0) rotate(420deg) scale(.34);
          opacity: 0;
          filter: blur(5px);
        }
      }
      @keyframes cursor {
        0%, 50% { opacity: 1; }
        51%, 100% { opacity: 0; }
      }
      html, body, .stApp, [data-testid="stAppViewContainer"] {
        min-height: 100%;
        background:
          radial-gradient(circle at 14% 10%, rgba(216, 117, 149, .22), transparent 28%),
          radial-gradient(circle at 78% 12%, rgba(174, 218, 232, .42), transparent 30%),
          radial-gradient(circle at 86% 82%, rgba(220, 236, 217, .58), transparent 34%),
          linear-gradient(145deg, #fff6f2 0%, #fbf1ee 38%, #eef8fb 100%);
        color: var(--ink);
        font-family: "Noto Sans SC", "Avenir Next", "PingFang SC", "Hiragino Sans GB", system-ui, sans-serif;
      }
      .stApp > header { background: transparent; }
      [data-testid="stHeader"] { background: rgba(255, 248, 246, .46); backdrop-filter: blur(14px); }
      .block-container {
        max-width: 760px;
        padding-top: 1.2rem;
        padding-bottom: 5rem;
      }
      [data-testid="stSidebar"] {
        background: rgba(255, 248, 246, .82);
        backdrop-filter: blur(18px);
        border-right: 0;
      }
      .sakura-field {
        position: fixed;
        inset: 0;
        z-index: 0;
        pointer-events: none;
        overflow: hidden;
      }
      .sky-haze {
        position: absolute;
        inset: -12vh -10vw;
        background:
          radial-gradient(ellipse at 8% 30%, rgba(255,255,255,.62), transparent 24%),
          radial-gradient(ellipse at 80% 24%, rgba(255,255,255,.58), transparent 28%),
          radial-gradient(ellipse at 46% 72%, rgba(255,255,255,.34), transparent 32%);
        animation: sky-drift 18s ease-in-out alternate infinite;
      }
      .wind-petal {
        position: absolute;
        left: 0;
        top: 0;
        width: 18px;
        height: 34px;
        border-radius: 80% 18% 74% 26% / 72% 28% 70% 30%;
        background:
          radial-gradient(circle at 38% 24%, rgba(255,255,255,.72), transparent 34%),
          linear-gradient(160deg, #f4b6c5 0%, #d87595 62%, #b95876 100%);
        box-shadow: 0 8px 18px rgba(141, 63, 91, .11);
        animation: petal-wind var(--dur) cubic-bezier(.34, .01, .18, 1) infinite;
        animation-delay: var(--delay);
      }
      .stApp [data-testid="stAppViewContainer"] > .main,
      [data-testid="stSidebar"],
      [data-testid="stHeader"] {
        position: relative;
        z-index: 1;
      }
      .hero {
        position: relative;
        margin: 0 0 1rem;
        padding: 4.4rem .25rem 3.1rem;
        border-radius: 0;
        background: transparent;
        box-shadow: none;
        overflow: hidden;
      }
      .hero::before {
        content: "";
        position: absolute;
        width: 520px;
        height: 230px;
        left: -80px;
        top: 72px;
        border-radius: 50%;
        background: rgba(255,255,255,.46);
        filter: blur(42px);
      }
      .brand {
        margin-bottom: 1.35rem;
        color: var(--rose-deep);
        font-family: Georgia, "Noto Serif SC", serif;
        font-size: 1.08rem;
        letter-spacing: .02em;
      }
      .hero h1, .question, .result-head h2 {
        margin: 0;
        color: var(--ink);
        font-family: Georgia, "Noto Serif SC", "Songti SC", serif;
        font-weight: 500;
        letter-spacing: 0;
        line-height: 1.18;
      }
      .hero h1 {
        max-width: 610px;
        font-size: clamp(3.2rem, 9vw, 6.8rem);
      }
      .hero p {
        margin: 1.05rem 0 0;
        max-width: 390px;
        color: var(--muted);
        font-size: .98rem;
        line-height: 1.7;
      }
      .safety-line {
        margin: -.2rem 0 1.1rem;
        color: rgba(62, 36, 50, .58);
        font-size: .78rem;
        line-height: 1.55;
      }
      .gate-label, .continue-label {
        margin: 1rem 0 .55rem;
        color: var(--rose-deep);
        font-size: .86rem;
        letter-spacing: .04em;
      }
      .gate-text {
        min-height: 92px;
        margin-bottom: .55rem;
        padding: 1rem 1rem .9rem;
        border-radius: 42px 24px 44px 26px;
        background: var(--paper);
        box-shadow: 0 18px 54px rgba(121, 55, 76, .1);
      }
      .gate-text b {
        display: block;
        margin-bottom: .42rem;
        color: var(--ink);
        font-family: Georgia, "Noto Serif SC", serif;
        font-size: 1.42rem;
        font-weight: 500;
      }
      .gate-text span {
        color: var(--muted);
        font-size: .9rem;
      }
      .steps {
        display: flex;
        gap: .55rem;
        margin: 1.15rem 0 .9rem;
      }
      .steps span {
        padding: .34rem .76rem;
        border-radius: 999px;
        background: rgba(255,255,255,.44);
        color: rgba(62, 36, 50, .48);
        font-size: .86rem;
      }
      .steps .current {
        background: rgba(216, 117, 149, .18);
        color: var(--rose-deep);
      }
      .steps .past {
        background: rgba(220, 236, 217, .46);
      }
      .question {
        margin: .2rem 0 1.05rem;
        font-size: clamp(1.65rem, 4vw, 2.35rem);
      }
      [data-testid="stBaseButton-pills"],
      [data-testid="stBaseButton-pillsActive"] {
        min-height: 2.65rem;
        border: 0 !important;
        border-radius: 999px !important;
        background: rgba(255,255,255,.54) !important;
        color: var(--ink) !important;
        box-shadow: 0 12px 34px rgba(121, 55, 76, .08);
        font-family: inherit !important;
      }
      [data-testid="stBaseButton-pillsActive"] {
        background: linear-gradient(120deg, rgba(255,231,238,.92), rgba(238,248,251,.86)) !important;
        color: var(--rose-deep) !important;
      }
      .stButton button, [data-testid="stFormSubmitButton"] button {
        min-height: 2.85rem;
        border: 0;
        border-radius: 999px;
        background: rgba(141, 63, 91, .88);
        color: white;
        box-shadow: 0 18px 44px rgba(141, 63, 91, .2);
        transition: transform .14s ease, box-shadow .14s ease;
      }
      .stButton button:hover, [data-testid="stFormSubmitButton"] button:hover {
        background: rgba(141, 63, 91, .96);
        color: white;
        transform: translateY(-1px);
        box-shadow: 0 24px 54px rgba(141, 63, 91, .24);
      }
      .stSlider, .stTextArea, .stExpander {
        position: relative;
        z-index: 2;
      }
      .stTextArea textarea {
        border: 0;
        border-radius: 28px;
        background: var(--paper-strong);
        color: var(--ink);
        line-height: 1.75;
        box-shadow: 0 16px 44px rgba(121, 55, 76, .08);
      }
      .result-head {
        margin: 1rem 0 1.2rem;
        padding: 1.5rem 1.1rem;
        border-radius: 48px 30px 52px 32px;
        background: var(--paper);
      }
      .result-head h2 {
        font-size: clamp(1.8rem, 4vw, 2.7rem);
      }
      .result-head p {
        margin: .65rem 0 0;
        color: var(--muted);
      }
      .message {
        margin: 1rem 0;
      }
      .message-label {
        margin: 0 0 .34rem .3rem;
        color: var(--rose-deep);
        font-size: .78rem;
        letter-spacing: .05em;
      }
      .message-body {
        padding: 1.05rem 1.12rem;
        border-radius: 34px 22px 38px 24px;
        background: var(--paper-strong);
        color: var(--ink);
        line-height: 1.9;
        box-shadow: 0 18px 52px rgba(121, 55, 76, .1);
      }
      .message.user .message-body {
        background: rgba(240, 249, 252, .75);
      }
      .message.assistant .message-body {
        background: rgba(255, 248, 250, .86);
      }
      .stream-cursor {
        display: inline-block;
        width: .52em;
        height: 1.05em;
        margin-left: .16em;
        transform: translateY(.16em);
        border-radius: 999px;
        background: var(--rose);
        animation: cursor 1s steps(1) infinite;
      }
      details {
        border: 0 !important;
        border-radius: 32px !important;
        background: rgba(255,255,255,.42) !important;
      }
      @media (max-width: 640px) {
        .block-container {
          padding-left: 1rem;
          padding-right: 1rem;
          padding-top: .65rem;
        }
        .hero {
          padding: 2.35rem .95rem 1.85rem;
          border-radius: 38px 24px 44px 26px;
        }
        .hero h1 {
          font-size: 2.35rem;
        }
        .hero p {
          font-size: .9rem;
          max-width: 290px;
        }
        .gate-text {
          min-height: 74px;
          padding: .82rem .82rem;
          border-radius: 32px 20px 34px 22px;
        }
        .gate-text b {
          font-size: 1.15rem;
        }
        .gate-text span {
          font-size: .78rem;
        }
        .question {
          font-size: 1.65rem;
        }
        .wind-petal {
          width: 14px;
          height: 28px;
        }
      }
      @media (prefers-reduced-motion: reduce) {
        .wind-petal, .sky-haze, .stream-cursor {
          animation: none;
        }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

language_label = st.sidebar.radio("Language / 语言", ["中文", "English"], horizontal=True, key="language_choice")
language = "en" if language_label == "English" else "zh"
ensure_state(language)
t = UI[language]

with st.sidebar:
    st.header("HowAreYou")
    st.caption(model_status(language))
    if st.button(t["clear"], use_container_width=True):
        reset_page(language)
        st.rerun()

render_background()
render_header(language)

if st.session_state.step == 4:
    render_result(language)
else:
    render_gate(language)
    if st.session_state.mode == "light":
        render_light(language)
    else:
        render_deep(language)
