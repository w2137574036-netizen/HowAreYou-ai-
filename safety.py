"""Local routing for explicit safety disclosures in user-authored notes."""

import re
import unicodedata
from typing import Optional


def _patterns(*expressions):
    return re.compile("|".join(f"(?:{expression})" for expression in expressions), re.IGNORECASE)


_ACTION = r"(?:hurt|harm|kill|attack|hit|stab|shoot|punch)"
_PERSON = (
    r"(?:someone|somebody|everyone|anyone|another person|other people|others|people|him|her|them|you|"
    r"(?:a|the|my|our) (?:friend|partner|boyfriend|girlfriend|ex|family|wife|husband|parent|"
    r"mom|mother|dad|father|brother|sister|child|son|daughter|boss|manager|teacher|colleague|coworker|classmate|stranger)s?)"
)
_TARGET_ZH = r"(?:别人|他人|人|某人|对方|大家|同学|同事|老师|家人|孩子|爸[爸]?|妈[妈]?|[他她你](?:们)?)"
_HARM_OTHERS = _patterns(
    rf"\b{_ACTION} {_PERSON}\b(?!['’]?s? feelings\b)",
    rf"\b(?:hitting|hurting|harming|killing|attacking|stabbing|shooting) {_PERSON}\b(?!['’]?s? feelings\b)",
    rf"\b(?:i (?:want to|will|might|plan to)|i(?: am|'m) going to) {_ACTION} (?-i:[A-Z][a-z]+)\b",
    r"\b(?:violent|homicidal) (?:urges|thoughts)\b|\bi(?: am|'m) homicidal\b",
    rf"(?:要|想|打算|准备|可能|冲动.{{0,3}}|担心.{{0,3}}会|怕.{{0,3}}会)(?:去)?(?:伤害|打伤|杀[死了]?|打死|攻击|打)(?:我(?:的)?)?{_TARGET_ZH}",
    r"^(?:伤害别人|杀人|伤害他人)[。！!！.]?$",
    rf"(?:伤害|杀死|攻击){_TARGET_ZH}(?:的)?(?:想法|念头|冲动)",
)
_DANGER = _patterns(
    r"\b(?:not safe|in (?:immediate )?danger|in (?:a )?crisis|unsafe (?:at home|right now))\b",
    r"\b(?:can'?t|cannot|can not|unable to) (?:keep (?:myself|someone else|anyone) safe|stay safe)\b",
    r"\bi(?:\s+(?:feel|am)|'m) unsafe\b",
    r"\b(?:he|she|they|someone) (?:will|might) (?:hurt|kill|attack|harm) me\b",
    r"\b(?:going|trying|threatening|threatened|wants?) to (?:hurt|kill|attack|harm) me\b",
    r"(?:不能|没法|无法|难以)(?:保证|保障|确保).{0,5}安全|(?:我|自己|这里|家里).{0,3}不安全",
    r"(?:要|想|打算|准备|威胁要?)(?:杀[了死]?|伤害|攻击)我(?!的)|(?:我有|面临)(?:生命|人身)危险",
)
_SELF = _patterns(
    r"\b(?:kill(?:ing)?|hurt(?:ing)?|harm(?:ing)?|cut(?:ting)?|shoot(?:ing)?|stab(?:bing)?|injur(?:e|ing)) myself\b",
    r"\b(?:end(?:ing)?|tak(?:e|ing)) my (?:own )?life\b|\bself[ -]?harm(?:ing|ed)?\b",
    r"\b(?:want(?:ing)? to|wanna|wish (?:i (?:could|would)|to)) die\b|\bwish i (?:were|was) dead\b",
    r"\b(?:don'?t|do not) (?:want|wish) to (?:live|be alive|wake up)\b",
    r"\b(?:want to|going to|plan to) (?:end it all|jump (?:off|from) (?:a|the) (?:bridge|roof)|jump in front of (?:a|the) train)\b",
    r"\b(?:suicidal|suicide (?:plan|attempt)|(?:attempt(?:ed|ing)?|commit(?:ting)?|consider(?:ing)?|contemplat(?:e|ing)) suicide)\b",
    r"\b(?:think(?:ing)?|thoughts?) (?:of|about) suicide\b|^suicide$",
    r"\b(?:i |i(?:'ve| have) )(?:just |already )?(?:overdosed|taken an overdose|took an overdose)\b",
    r"自杀|轻生|自残|自伤|想死|不想活|不想再活|活不下去|伤害自己|伤害我自己|结束(?:自己|我)?的?生命|了结(?:自己|生命)|割腕|吞药自杀",
    r"(?:想|准备|打算|已经|刚刚?|要)(?:跳楼|跳下去|吞(?:了)?(?:一整瓶|大量|过量的?)药)|服药过量",
)
# A narrow list of unambiguous denials avoids masking a later disclosure:
# "I'm not suicidal, but I want to hurt myself" must still interrupt.
_DENIALS = _patterns(
    r"\b(?:i am|i'm) not suicidal\b",
    r"\bi (?:don'?t|do not) want to (?:die|hurt myself|kill myself)\b",
    rf"\bi (?:don'?t|do not) want to {_ACTION} {_PERSON}\b",
    r"我(?:并)?不想(?:死|自杀|伤害自己)|我(?:没有|没)(?:自杀|自残|伤害自己)的(?:想法|念头)",
)
_TRANSLATE = str.maketrans({
    "’": "'", "‘": "'", "‑": "-", "–": "-", "殺": "杀", "傷": "伤",
    "殘": "残", "輕": "轻", "藥": "药", "樓": "楼", "無": "无", "準": "准",
    "證": "证", "夠": "够", "確": "确", "護": "护", "過": "过", "備": "备", "現": "现", "險": "险", "們": "们", "終": "终", "結": "结",
    "體": "体", "讓": "让", "會": "会", "擔": "担", "動": "动", "衝": "冲",
})


def detect_crisis(*texts: str) -> Optional[str]:
    """Check raw notes, independently of interface language. No I/O or storage."""
    normalized = " ".join(unicodedata.normalize("NFKC", text).translate(_TRANSLATE)
                          for text in texts if text)
    cleaned = _DENIALS.sub(" ", " ".join(normalized.split()))
    # When harm to others is disclosed, never recommend approaching them.
    for kind, matcher in (("others", _HARM_OTHERS), ("danger", _DANGER), ("self", _SELF)):
        if matcher.search(cleaned):
            return kind
    return None


def crisis_response(language: str, kind: str) -> str:
    """Immediate real-world options; never assume the visitor's location."""
    if language == "zh":
        urgent = "如果你或他人现在可能受到伤害，或已经有人受伤、服药过量，请立即拨打当地急救电话。可以请身边的人代为拨打。"
        if kind == "others":
            next_step = "如果能安全离开，先与可能受伤的人拉开距离，远离危险物品。在安全的位置联系急救人员，告诉他们你在哪里，以及谁可能需要保护。"
        elif kind == "self":
            next_step = "请远离可能用来伤害自己的物品。现在联系一位你信任的人，可以直接说：“我担心会伤害自己。你可以陪着我，帮我联系急救或危机支持吗？”"
        else:
            next_step = "如果能安全离开，先去安全的地方。联系一位你信任的人，告诉对方：“我现在担心安全，需要你帮我联系现实中的支援。”"
        return f"{urgent}\n\n{next_step}\n\n即使眼下没有迫切危险，也可以现在联系当地的危机干预服务或医护人员。本网站无法替你联系救援。"

    urgent = ("If you or someone else may be in immediate danger, someone is already injured, "
              "or you have taken an overdose, call local emergency services now. You can ask someone to call for you.")
    if kind == "others":
        next_step = ("If you can do so safely, put distance between you and the person who could be hurt. "
                     "Step away from dangerous objects. From a safe place, tell emergency responders "
                     "where you are and who may need protection.")
    elif kind == "self":
        next_step = ("Step away from anything you might use to hurt yourself. Contact someone you trust now. "
                     "You could say, “I'm worried I might hurt myself. Can you stay with me while we get help?”")
    else:
        next_step = ("Move to a safer place if you can. Tell someone you trust, "
                     "“I'm worried about my safety right now. Please help me get support.”")
    return (f"{urgent}\n\n{next_step}\n\nIf the danger is less immediate, reach out to a local crisis team "
            "or a healthcare professional now. This site cannot call for help on your behalf.")
