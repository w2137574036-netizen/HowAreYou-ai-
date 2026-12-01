"""Bilingual, input-grounded reflection content. IDs are stable across languages.

Only selections or explicitly recognized details determine the action pair.
Nothing in this module stores a reflection or calls a model.
"""

import re
from dataclasses import dataclass


OPTIONS = {
    "feeling": {
        "messy": "乱", "blocked": "堵", "tired": "累", "empty": "空",
        "afraid": "怕", "irritated": "烦", "hurt": "委屈", "unclear": "说不清",
        "overwhelmed": "应付不过来",
        "my own words": "用自己的话",
        "mixed feelings": "几种感受交织",
    },
    "source": {
        "body": "身体", "relationship": "关系", "task": "任务", "future": "未来",
        "past": "过去", "judgment": "评价", "loneliness": "孤独", "other": "其他", "not sure": "不确定",
    },
    "need": {
        "quiet down": "安静下来", "be understood": "被理解", "one small step": "拆小一步",
        "new angle": "换个角度", "words for someone": "说给别人听",
        "not sure": "还不确定",
    },
    "state": {
        "rumination": "反复内耗", "easily drained": "容易耗尽", "hard to start": "启动困难",
        "relationship sensitivity": "关系敏感", "sleep drag": "睡眠拖累", "scattered goals": "目标太散",
        "not sure": "还不确定",
    },
    "scene": {
        "alone": "独处时", "being judged": "被评价时", "before starting": "开始之前",
        "after finishing": "结束之后", "in groups": "人群里", "at night": "夜里",
        "not sure": "不确定",
    },
    "signal": {
        "chest tightens": "心口发紧", "scrolling away": "刷手机逃开", "thoughts get loud": "脑子变吵",
        "suddenly sleepy": "突然很困", "over-explaining": "想解释很多", "self-blame starts": "开始责备自己",
    },
    "support": {
        "make it smaller with me": "有人帮我拆小", "let me get quiet first": "先让我安静",
        "give me choices": "给我几个选择", "be more direct": "说得直接一点",
        "explain the mechanism": "把原因讲清", "give me order": "给我可执行顺序",
        "not sure": "还不确定",
    },
}


def label(field, value, lang):
    return OPTIONS[field].get(value, value) if lang == "zh" else value


def default_answers(mode):
    """New sessions start without inferred emotions, triggers, or signals."""
    return {"intensity": None, "detail": "", "feeling_word": ""}


def normalized_answers(mode, answers):
    """Missing inputs stay uncertain; never assign an unreported strength."""
    a = {**default_answers(mode), **answers}
    for field in ("source", "scene", "state", "need", "support"):
        a[field] = a.get(field) or "not sure"
    if not a.get("feeling") and mode == "light":
        a["feeling"] = "unclear"
    if a.get("feeling") == "my own words" and not a.get("feeling_word", "").strip():
        a["feeling"] = "unclear"
    return a


def _local(pair, lang):
    return pair[1] if lang == "zh" else pair[0]


HEADINGS = (
    ("What you may be feeling", "你可能正在感受什么"),
    ("What may be contributing to it", "哪些因素可能在起作用"),
    ("What you may need right now", "你此刻可能需要什么"),
    ("One thing you can do now", "现在可以做的一件事"),
    ("How to tell if it helped", "怎样知道它有没有帮到你"),
)

FEELINGS = {
    "messy": ("feeling pulled in several directions", "心里有几股感受搅在一起"),
    "blocked": ("frustration or a sense of being stuck", "卡住了，有点挫败"),
    "tired": ("weariness or low energy", "疲惫，提不起劲"),
    "empty": ("flatness or a sense of distance", "心里空落落的，像隔着一层"),
    "afraid": ("apprehension or fear", "忐忑或害怕"),
    "irritated": ("frustration or impatience", "烦躁或不耐烦"),
    "hurt": ("hurt or disappointment", "委屈或失望"),
    "unclear": ("a feeling that is still hard to name", "一时说不出名字的感受"),
    "mixed feelings": ("more than one feeling at the same time", "同时有几种不同的感受"),
    "overwhelmed": ("overload, as if too much needs attention at once", "不堪重负，太多事同时要你留心"),
}

STATE_FEELINGS = {
    "not sure": ("a feeling you are still getting to know", "一份还在慢慢辨认的感受"),
    "rumination": ("unease that lingers as a thought repeats", "一件事在脑中打转时挥不去的不安"),
    "easily drained": FEELINGS["tired"],
    "hard to start": ("hesitation or frustration", "迟疑或挫败"),
    "relationship sensitivity": ("feeling tender or unsettled about a connection", "对一段关系感到在意或不安"),
    "sleep drag": ("weariness or sluggishness", "疲惫或迟钝"),
    "scattered goals": FEELINGS["messy"],
}


@dataclass(frozen=True)
class Approach:
    # Each English/Chinese pair expresses the same idea.
    context: tuple
    mechanism: tuple
    first: tuple
    second: tuple
    check: tuple


APPROACHES = {
    "task": Approach(
        ("Thinking about the whole task at once can make even its first move hard to see.", "如果同时想着整件事，眼前能做的第一步可能反而不容易看见。"),
        ("An unfinished task can keep asking for attention when its stopping point is vague. A visible stopping point can make pausing easier.", "事情没有明确的停顿点时，注意力可能一直被它占着。预先定下停在哪里，可以让暂停容易一点。"),
        ("Write the task in one sentence. Circle one action that takes under five minutes. Do just that action, then stop there if you want.", "用一句话写下任务，圈出一个五分钟内能完成的动作。只做这一步，做到这里就可以停。"),
        ("Put one thing you will need for this task within reach. Leave a note beside it naming the next move, then take your hands off the task for a moment.", "把这件事需要的一样东西放到手边。在旁边留张纸条，写明下一个动作，写完就先停一下。"),
        ("Can you point to one thing you could do without having to plan the whole task again?", "你现在能指出一个可以直接做的动作吗？还需要把整件事从头再想一遍吗？"),
    ),
    "body": Approach(
        ("When energy is low, an ordinary demand can feel surprisingly costly. See whether that fits your experience today.", "体力不足时，平常轻松的事也可能变得费劲。可以对照一下今天的情况。"),
        ("Keeping up the usual pace can hide the point where effort first increases. A brief pause gives you something to compare it with.", "一直照原来的速度做事，可能不容易发现自己从什么时候开始吃力。短暂停一下，会多一个参照。"),
        ("Find a supported position, sitting or standing. Let one muscle group rest for a minute. Notice whether you would like to stay there a little longer.", "坐着或站着都可以，找个有支撑的位置。让一处肌肉休息一分钟，再看看自己想不想多待一会儿。"),
        ("Choose one nonessential demand you can postpone for ten minutes. Set it aside and use that time for a quiet break.", "挑一件可以推迟十分钟的小事，先把它放到一旁，把这段时间留给休息。"),
        ("Compare the effort of holding your shoulders up now with a minute ago. Easier, the same, or harder?", "和一分钟前相比，肩膀现在是松了一点、差不多，还是更费力？"),
    ),
    "sleep": Approach(
        ("Sleepiness can make it harder to hold a thought long enough to act on it.", "困倦时，一个念头可能还没来得及变成行动，就已经留不住了。"),
        ("Trying to work out what to do while drowsy can add decisions at the very moment you have less energy for them.", "正犯困时还要临时想下一步做什么，可能会在精力最少的时候增加负担。"),
        ("Choose one unfinished thing you are trying to keep in mind. Write a reminder of where to pick it up, then give yourself a minute with no next step to remember.", "选一件还在心里惦记的未完事项，写下以后从哪里接上，然后给自己一分钟，不用再记着下一步。"),
        ("Pick one routine decision you can spare yourself next time you feel sleepy, such as where your notes are. Put its answer somewhere easy to find.", "找一个下次犯困时可以省下的小决定，比如笔记放在哪里。把答案放在好找的位置。"),
        ("Does having the reminder make it any easier to put the unfinished thing down for a moment?", "把提醒记下来后，有没有更容易暂时放下那件还没做完的事？"),
    ),
    "relationship": Approach(
        ("In a relationship, what happened and what it seemed to mean can get tangled. The meaning may still be open.", "在一段关系里，发生的事和它在你心里的含义容易缠在一起。那个含义也许还没有定论。"),
        ("Two people can have different amounts of information about the same moment. That gap can linger even when you remember the moment clearly.", "两个人对同一件事了解的细节可能不同。即使你记得事情的经过，也可能还有些地方没有说清。"),
        ("Choose one moment that matters to you. Write what a camera could have captured in one line. On a second line, write what you would like the other person to understand.", "选一个你在意的瞬间，用一行写下摄像头能拍到的事实。另起一行，写下你希望对方理解的事。"),
        ("Draw two boxes on paper. Put one thing you know about the situation in the first. Put one thing you would like to clarify in the second. Keep this note private for now.", "在纸上画两个框。第一个写你确定的一件事，第二个写你还想弄清的一件事。写好先留给自己。"),
        ("Can you name one thing that matters to you without having to guess what someone else meant?", "现在能说出一件自己在意的事，而无需猜测对方的意思吗？"),
    ),
    "future": Approach(
        ("Several possible outcomes can compete for your attention when an answer is still out of reach.", "答案尚未明朗时，几种可能的结果会同时占用注意力。"),
        ("A worry can keep returning when there is no new information to act on. Knowing when new information might arrive gives it a place to wait.", "当下没有新信息可以据以行动时，同一个担心可能来回出现。记下何时可能有新消息，可以让担心先有个落点。"),
        ("Write one question about the future. Underline the part you can check today and write where you could check it. If none is checkable today, put a date beside the question and set it aside.", "写下关于未来的一个问题，划出今天可以核实的部分，记下去哪里查。如果今天无从核实，就在旁边写一个回来看它的日期，先放下。"),
        ("Fold a page in half. On one side write one choice you can make today. On the other write one outcome you have to wait for. Circle just the choice.", "把一张纸对折，一边写今天能做的一个选择，另一边写还得等待的一个结果。只圈出那个选择。"),
        ("Is it clearer which part of this question can wait until you know more?", "现在是否更清楚，哪部分可以等知道更多信息后再考虑？"),
    ),
    "past": Approach(
        ("Remembering something can bring back a feeling even when the event itself has ended.", "想起一件过去的事，当时的感受也可能跟着回来。"),
        ("Revisiting a memory can shift from noticing what happened to trying to change something that is already over. Notice which one your mind is doing.", "回想有时会从梳理经过变成反复设想怎么改变已经发生的事。可以留意自己的念头正停在哪一种。"),
        ("Without replaying the whole event, write a few words under two headings, “Then” and “Here today.” Put one present-day detail under the second heading and look for it around you.", "不用重演整件事。写下“那时”和“此刻”，各填几个字。在“此刻”一栏写下眼前能看到的一样东西，然后看它一眼。"),
        ("Say today's date quietly. Look for one detail around you that belongs to today. Describe its color or shape in a few words.", "轻声说出今天的日期，在身边找一个属于今天的细节，用几个字描述它的颜色或形状。"),
        ("Can you shift your attention to one detail in front of you for a few seconds?", "你能把注意力转到眼前的一个细节，停留几秒吗？"),
    ),
    "judgment": Approach(
        ("Having your work or behavior evaluated can draw attention toward how you come across. There may be less attention left for the exchange itself.", "受到评价时，注意力可能转向自己的表现，留给眼前交流的余地就少了一些。"),
        ("Trying to predict a reaction can make a guess feel like feedback. A word someone actually said offers a different kind of information.", "反复预测别人的反应，可能让猜测听起来像反馈。对方实际说过的话提供的是另一类信息。"),
        ("Write one piece of feedback you actually received, if there was one. Leave the line blank if there was none. On a second line, write the one point you wanted to convey.", "如果收到了反馈，就写下对方实际说过的一句话；如果没有，这行可以空着。另起一行，只写自己原本想表达的一个要点。"),
        ("Pick an object near you. Spend ten seconds describing one feature silently. Then write the first sentence you would like to say if you choose to speak.", "选身边一样东西，用十秒在心里描述它的一个特征。然后写下一句你愿意开口时可以说的话。"),
        ("Can you tell which part was feedback and which part is still a guess?", "现在能分清哪部分是收到的反馈，哪部分还只是猜测吗？"),
    ),
    "loneliness": Approach(
        ("Wanting contact and having little of the kind you want can leave a gap, even when people are nearby.", "想要的陪伴和实际感受到的陪伴之间可能有落差，即使身边有人也会这样。"),
        ("Company can mean several things, such as someone listening or simply sharing space. Different kinds of contact may meet different needs.", "陪伴可以是有人听你说，也可以只是待在一起。不同的联系能回应不同的需要。"),
        ("Choose a kind of company you would welcome for five minutes. Write a short invitation to someone you feel comfortable with. You can keep the draft.", "想想此刻愿意接受哪种五分钟的陪伴，给一个让你自在的人草拟一句邀请。写好可以先留着。"),
        ("Make a two-item list of places or people where contact feels comfortable. Circle the easier one and write down one way to reach it when you want to.", "列出两个能让你自在地与人接触的地点或人，圈出较容易接近的一个，写下需要时可以怎样联系。"),
        ("Can you name the kind of company you would welcome right now?", "现在能说出自己希望得到哪种陪伴吗？"),
    ),
    "rumination": Approach(
        ("Going over the same thought can keep its feeling present even when you have no new information.", "同一个念头来回出现，即使没有新的信息，与它相连的感受也可能一直在。"),
        ("The familiarity of a repeated thought can make it feel settled or true. Calling it a thought gives you a little room to decide what to do with it.", "一个念头想得多了，熟悉感可能让它显得像定论。把它认作一个念头，可以给自己留一点选择的余地。"),
        ("Write the recurring thought once. Put “I notice I'm thinking…” in front of it. Read the line once, set it down, and look at one object near you.", "把反复出现的那句话写一次，在前面加上“我注意到自己在想……”。读一遍，放下纸，看一眼身边的一样东西。"),
        ("Put a small dot on paper when the loop returns. Next to the dot, write one thing you can hear right now. Let that sound hold your attention for a few seconds.", "念头再次绕回来时，在纸上点一个点。旁边写下眼下听见的一种声音，把注意力放在声音上几秒钟。"),
        ("Could you shift attention away from the thought for a moment, even if it came back?", "即使念头又回来，你有没有一瞬间能把注意力移到别处？"),
    ),
    "group": Approach(
        ("In a group, several voices or cues can arrive at once. Keeping track of them may take more effort than you notice in the moment.", "在人群里，多种声音和信息可能同时出现，跟上它们也许比当下察觉到的更费神。"),
        ("Listening for everything at once can make it hard to tell which part of a conversation matters to you.", "同时留意所有人的动静，有时会让人难以听清自己真正关心的是哪一部分。"),
        ("For the next brief exchange, choose one voice to listen to. Silently repeat just the main point of one sentence. Give yourself time before deciding whether to reply.", "下一次简短交谈时，只挑一个人的声音听。在心里用几个字复述一句话的要点，再决定自己想不想回应。"),
        ("Write down one short phrase you can use in a group, such as “Give me a moment to think.” Say it once to yourself and leave it ready.", "写下一句在人群中用得上的短句，比如“给我一点时间想想”。自己轻声说一遍，留着需要时用。"),
        ("Was it possible to follow one voice or one idea for a moment?", "刚才有没有一小会儿，能跟上一个人的声音或一句话的意思？"),
    ),
    "goals": Approach(
        ("Switching between goals can use up the attention you need to choose one.", "在几个目标之间来回切换，可能用掉了做选择所需的注意力。"),
        ("A goal can keep pulling at you when you have nowhere to put it down. Recording where to pick it up later may free some attention.", "如果没处安放暂时顾不上的目标，它可能一直牵着注意力。记下以后从哪里接上，有时可以少挂心一点。"),
        ("Put your goals on separate lines. Put a dot beside the one that matters for the next ten minutes. Turn the page over and write only that line again.", "把几个目标分行写，给未来十分钟最需要关注的一行点个点。把纸翻过来，只抄下那一行。"),
        ("Make a “later” note. Move one goal into it and write when you will look at it again. Leave only today's focus in view.", "建一条“稍后再看”的备忘，把一个目标移进去，写好什么时候回来看。眼前只留今天想关注的事。"),
        ("Can you say what has your attention for the next ten minutes?", "你能说出接下来十分钟要把注意力放在哪里吗？"),
    ),
    "other": Approach(
        ("The source is still open. A change in what you noticed, just before the feeling shifted, may be a clue.", "来源还可以先留白。感受变化前，你的注意力落在了什么上面，也许是一条线索。"),
        ("A feeling can change faster than the words for it arrive. Comparing two nearby moments may reveal a difference that a single label misses.", "感受可能比描述它的词变得更快。对照相邻的两个瞬间，也许能发现一个词没有涵盖的差别。"),
        ("Pick the moment the feeling became noticeable. Write down where you were and one thing you noticed then. Leave any unknowns blank.", "选一个刚察觉到感受的瞬间，写下当时在哪里，以及你留意到的一件事。想不起的地方可以空着。"),
        ("Draw a short line from “a moment ago” to “now.” Put a mark where the feeling shifted, if it did. Write one word next to that mark.", "画一条从“刚才”到“现在”的短线。如果感受有变化，就在变化处做个记号，旁边写一个词。"),
        ("Can you identify a moment when the feeling was easier to notice?", "能不能指出一个你比较容易察觉到这份感受的瞬间？"),
    ),
}


STATE_APPROACH = {
    "not sure": "other",
    "rumination": "rumination", "easily drained": "body", "hard to start": "task",
    "relationship sensitivity": "relationship", "sleep drag": "sleep", "scattered goals": "goals",
}
SCENE_CLUES = {
    "not sure": ("You do not have to identify a cause yet. A single recent moment is enough to start noticing a pattern.", "现在不必确定原因。先留意最近一个具体瞬间就够了。"),
    "alone": ("When you're alone, it may be easier to notice a shift that was already there.", "独处时，也许更容易留意到原本就已出现的变化。"),
    "being judged": ("Being evaluated can make a shift in your feelings easier to notice.", "被评价时，感受上的变化可能更容易引起你的注意。"),
    "before starting": ("A transition into an activity can bring the feeling into focus.", "从准备转入行动的那一刻，感受可能变得格外清楚。"),
    "after finishing": ("The pause after something ends may give a feeling room to surface.", "一件事结束后空出来的片刻，可能让原先顾不上的感受浮现。"),
    "in groups": ("You noticed a pattern in groups. The number of cues around you may matter.", "你在身处人群时留意到这个模式。周围信息的多少也许有关系。"),
    "at night": ("At night, a quieter setting or a change of pace may make the feeling more noticeable.", "到了夜里，环境安静下来或节奏改变，也许会让这份感受更明显。"),
}
SCENE_ADAPTATIONS = {
    "not sure": ("Use the most recent moment you can remember; the cause can stay uncertain.", "从最近记得的一个瞬间开始，原因暂时不确定也没关系。"),
    "alone": ("For a moment on your own, a private note or a few words spoken softly to yourself will do.", "独处时，可以用一张只给自己看的纸条，也可以轻声说给自己听。"),
    "being judged": ("Use a single comment you actually heard as your reference, if there was one.", "如果当时听到了具体的反馈，可以只取其中一句当作参照。"),
    "before starting": ("If you use this before an activity, give the exercise a one-minute limit so the activity still has a clear beginning.", "如果在开始做事前使用这个办法，给练习留一分钟就好，让正事有个明确的起点。"),
    "after finishing": ("Use the first quiet minute after an activity ends, while the moment is still fresh.", "可以选在一件事做完后的第一个空当，趁那个瞬间还记得清楚。"),
    "in groups": ("Around others, try the shortest version silently during a natural pause. A single word can stand in for a written line.", "在人群中，可以趁交谈停顿时在心里做一个简短版本，用一个词代替写下完整的一行。"),
    "at night": ("If you use this at night, paper or a few silent words can keep you from having to turn on a screen.", "如果在夜里试，可以用纸笔或在心里默念，省去点亮屏幕这一步。"),
}

SIGNAL_CLUES = {
    "chest tightens": ("A change in physical tension can catch your attention before you have words for a feeling. The sensation alone leaves its cause open.", "有时会先察觉到身体变紧，稍后才有词形容感受。仅凭这一处感觉，还难以判断它从哪里来。"),
    "scrolling away": ("A change of focus can offer a quick break. Notice whether the feeling returns as soon as the scrolling stops.", "把注意力转到手机上也许能让人暂时歇一下。可以留意停下来后，原来的感受会不会马上回来。"),
    "thoughts get loud": ("Several thoughts arriving together can make any single one hard to follow.", "几个念头同时涌上来时，每一个都可能变得难以听清。"),
    "suddenly sleepy": ("A drop in alertness can make deciding what to do feel more effortful. The sleepiness itself is worth noticing.", "精神突然跟不上时，连决定下一步做什么都可能更费力。这阵困意本身也值得留意。"),
    "over-explaining": ("Trying to get every detail across can make it harder to notice the one part you most want heard.", "忙着把每个细节交代清楚时，最想让人听见的那一点反而容易被淹没。"),
    "self-blame starts": ("When attention shifts from what happened to what you should have done, the feeling can become harder to set down.", "注意力从事情经过转向“我当时应该怎么做”时，那份感受可能更难放下。"),
}

NEED_COPY = {
    "not sure": ("You can leave this open. One brief observation may be enough for now.", "可以先留白。此刻，简单留意一个细节也许就够了。"),
    "quiet down": ("A little less input may give you room to settle.", "也许可以先减少一点外界输入，让自己缓一缓。"),
    "be understood": ("It may help to have someone hear the part that matters to you before they offer a solution.", "也许你希望有人先听见你在意的部分，晚一点再谈办法。"),
    "one small step": ("A clear place to start and permission to stop after one move may be enough for now.", "此刻也许只需要知道第一步做什么，并允许自己做完就停。"),
    "new angle": ("It may help to separate what you know from what is still open to interpretation.", "也许需要把已经确定的事和还可以有其他解释的部分分开。"),
    "words for someone": ("You may need a short way to tell someone what is happening and what kind of response would help.", "你也许需要一句好开口的话，让别人知道发生了什么、怎样回应会有帮助。"),
    "make it smaller with me": ("One manageable piece and some company while you choose it may help.", "也许需要有人陪着，把眼前的事拆出一小块。"),
    "let me get quiet first": ("Space to settle before talking things through may help.", "也许需要先安静一会儿，等准备好了再开口。"),
    "give me choices": ("Having two workable options may make choosing easier. You can keep one in reserve.", "有两个可行选项，也许会更容易作决定。另一个可以留作备用。"),
    "be more direct": ("A short, plain instruction may cost less effort to take in right now.", "眼下，一句简明的指引或许更容易听进去。"),
    "explain the mechanism": ("Understanding how one moment leads to the next may make the pattern less bewildering.", "知道前后两个瞬间可能怎样相连，或许能减少一点困惑。"),
    "give me order": ("A short sequence with an obvious stopping point may give you some structure.", "也许需要一个很短的顺序，以及一个明确的停顿点。"),
}

# Only disambiguate an unspecified source using specific, first-person or
# first-hand phrases. Do not infer a cause from a name, isolated noun, or quote.
DETAIL_CUES = {
    "task": r"\bmy (?:assignment|essay|report|homework|project) is due\b|\bi have (?:an? |the )?(?:exam|deadline|assignment)\b|我(?:要交|得交|明天要考)|我的(?:作业|报告|论文)(?:快|明天|今天)?(?:到期|要交)",
    "body": r"\bi (?:barely slept|slept poorly|slept badly|missed sleep)\b|\bi feel physically exhausted\b|我(?:昨晚|昨天)?(?:没睡好|没睡够|几乎没睡|身体很累)",
    "rumination": r"\bi (?:keep replaying|keep going over|can't stop replaying)\b|我(?:一直|反复|总是)在?(?:回想|回放|琢磨)",
    "future": r"\bi am waiting (?:for results|to hear back)\b|\bi'm waiting (?:for results|to hear back)\b|我(?:正在|还在|在)等(?:结果|通知|回复)",
    "relationship": r"\bi (?:argued|had an argument) with\b|我(?:和|跟).{1,10}(?:吵了一架|吵架了|闹矛盾)",
    "loneliness": r"\bi feel lonely\b|我(?:感到|觉得|感觉)(?:很|有点)?孤独",
}
NEGATED_OR_REPORTED = re.compile(
    r"\b(?:not about|not because|doesn.t bother|don.t mind|no longer|used to|said|wrote|example|wish)\b|"
    r"不是因为|无关|以前|并不|不再|比如|举例|[“”「」‘’\"]", re.I,
)


def _detail_context(note):
    note = note.replace("’", "'")
    if NEGATED_OR_REPORTED.search(note):
        return "other"
    found = [key for key, pattern in DETAIL_CUES.items() if re.search(pattern, note, re.I)]
    if not found and re.search(r"\b(?:homework|presentation|essay|report).{0,45}\bdue\b|(?:数学作业|展示|报告).{0,12}(?:截止|要交)", note, re.I):
        return "task"
    return found[0] if len(found) == 1 else "other"


def _approach_key(mode, answers):
    if mode == "deep":
        if answers["state"] == "not sure":
            return _detail_context(answers.get("detail", ""))
        if answers["state"] == "relationship sensitivity":
            return {"being judged": "judgment", "in groups": "group"}.get(answers["scene"], "relationship")
        return STATE_APPROACH[answers["state"]]
    if answers["source"] in ("other", "not sure"):
        return _detail_context(answers.get("detail", ""))
    return answers["source"]


# A one-minute pause suited to the actual context.
PAUSES = {
    "task": ("Cover the task list for one minute. Rest your hands and look at one still object nearby until the minute is up.", "把任务清单盖住一分钟。双手放松，看一眼附近静止的东西，等这一分钟过去。"),
    "body": APPROACHES["body"].first,
    "sleep": APPROACHES["sleep"].first,
    "relationship": ("Give yourself a minute in which you do not have to reply. Set any draft aside, feel the support beneath you, and return to the conversation only when ready.", "给自己留一分钟不用回应的时间。把想说的话先放下，感受身体下方的支撑，等自己准备好再回到交流里。"),
    "future": ("Write the open question on a slip of paper. Fold it once and give yourself one quiet minute before opening it again.", "把没有答案的问题写在纸条上，对折起来。给自己留一分钟清静，再决定要不要打开。"),
    "past": APPROACHES["past"].second,
    "judgment": ("Take your eyes off any feedback for a moment. Pick a color and quietly find three things around you in that color.", "暂时把目光从反馈上移开。选一种颜色，在周围安静地找三样这种颜色的东西。"),
    "loneliness": ("Think of one place where company has felt comfortable, if one comes to mind. Picture one detail there for a moment. You can decide about contacting someone later.", "如果想得到，就想一个让你感到陪伴很自在的地方。安静地想象其中一个细节，稍后再决定要不要联系谁。"),
    "rumination": APPROACHES["rumination"].second,
    "goals": ("Turn the list of goals face down. Give yourself one minute without making a choice, noticing the contact of your feet or seat with its support.", "把目标清单翻过去。留出一分钟先不用做选择，只留意脚底或座椅给身体的支撑。"),
    "group": ("Choose one steady sound in the room. Follow it for a few seconds, letting the other voices stay in the background for this moment.", "在房间里找一种持续的声音，听几秒，暂时让其他声音退到背景里。"),
    "other": ("Pick one still object near you. Notice its edges, then its color. Spend half a minute looking at it before deciding what comes next.", "找一样静止的东西，先看它的轮廓，再看颜色。给自己半分钟只看着它，然后再决定接下来想做什么。"),
}


def _need(mode, a):
    return a["support"] if mode == "deep" else a["need"]


def _setting(mode, a, lang):
    field = "scene" if mode == "deep" else "source"
    return label(field, a[field], lang)


def feeling_name(a, lang):
    if a.get("feeling") == "my own words":
        return a.get("feeling_word", "").strip()
    if a.get("feeling"):
        return label("feeling", a["feeling"], lang)
    return label("state", a.get("state", "not sure"), lang)


def _specific_actions(key, note):
    """Use only explicit task objects/events, without assigning motives or a diagnosis."""
    if NEGATED_OR_REPORTED.search(note) or re.search(
        r"\b(?:don't have|do not have|already finished|already completed|not worried about)\b|"
        r"不(?:是|用|要).*?(?:作业|考试|报告)|已经(?:完成|交了)|没有(?:作业|考试)", note, re.I
    ):
        return None
    if key in ("task", "goals"):
        math = re.search(r"\bmath(?:s)? (?:homework|assignment|problem)|数学(?:作业|题)", note, re.I)
        presentation = re.search(r"\b(?:presentation|slides)\b|演示|展示|汇报|幻灯片", note, re.I)
        essay = re.search(r"\b(?:essays?|reports?|drafts?)\b|论文|作文|报告|草稿", note, re.I)
        exam = re.search(r"\b(?:exam|test|revision)\b|考试|复习", note, re.I)
        if math:
            first = ("Open the math homework. Read the first unanswered question and write down the given information. Stop there, or try just its first calculation for under five minutes.",
                     "打开数学作业，读第一道还没做的题，写下已知条件。到这里就可以停，或只试第一步计算，最多五分钟。")
            second = (("Open the presentation. Write its main message and three short headings on one slide. Leave the formatting for later.",
                       "打开要做的展示，在一页写出核心意思和三个简短标题。排版留到以后。") if presentation else
                      ("Mark one exact point in that question where you get stuck. Write a one-sentence question you could ask about it; no need to solve the rest now.",
                       "标出这道题里具体卡住的位置，把它写成一句可以请教的问题，现在不用做完其余部分。"))
            if presentation:
                first = (("For a start with a clear stopping point, use the math homework first; the presentation can wait for this one action. " + first[0]),
                         "先用数学作业找一个明确的停顿点，展示只暂放这一个动作的时间。" + first[1])
            return first, second
        if presentation:
            return (("Open the presentation. Write one sentence you want the audience to remember and three headings underneath. Stop before designing the slides.",
                     "打开展示文件，写一句希望听众记住的话，下面列三个标题。先停在这里，不用开始设计幻灯片。"),
                    ("Say the opening sentence once, quietly or in your head. Change just one word that is hard to say, then stop.",
                     "轻声或在心里说一遍开场的第一句，只改一个说起来别扭的词，然后停下。"))
        if essay:
            return (("Open the draft. Write one rough sentence stating its main point, then add one supporting fact you already know. Leave corrections for later and stop within five minutes.",
                     "打开草稿，先用一句粗略的话写出主旨，再补一个已经知道的依据。修改留到以后，五分钟内就停。"),
                    ("Look at the instructions and mark one requirement your draft still needs. Write a short heading for that part; you can leave the paragraph unwritten.",
                     "看一眼要求，标出草稿还缺的一项，为那一部分写一个小标题。正文可以先不写。"))
        if exam:
            return (("Open one topic from your revision materials. Cover the answer and recall one fact or try one question for two minutes. Check only that part, then pause.",
                     "打开复习材料中的一个小主题，遮住答案，用两分钟回忆一个知识点或试一道题。只核对这一部分，然后停一下。"),
                    ("Write down one topic you cannot yet explain. Find the page that covers it and mark that page as your next starting point.",
                     "写下一个还讲不清的知识点，找到资料里对应的一页，把这页标为下次的起点。"))
    if key == "relationship":
        if re.search(r"hasn.t (?:replied|responded)|no reply|left.{0,15}on read|没(?:有)?回(?:复|我)|已读不回", note, re.I):
            return (("Check only what you know: whether a reply has arrived. Write one thing you would need to know before deciding what the silence means. Choose a time to check again, then put the conversation away until then.",
                     "只确认已知事实：是否收到回复。写下判断沉默含义前还需要知道的一件事，定一个再查看的时间，然后暂时收起对话。"),
                    ("Write a brief follow-up asking about the practical matter you need answered. Keep it as a draft while you decide whether and when a message is needed.",
                     "针对实际需要答复的事写一条简短询问，先留作草稿，再决定是否需要发送、何时发送。"))
        if re.search(r"\b(?:argument|argued|fight)\b|吵架|争执|闹矛盾", note, re.I):
            return (("Write one sentence you remember from the disagreement. Under it, name one request or boundary you want to communicate. Keep the note private until you feel ready to use it.",
                     "写下争执中记得的一句话，下面写一个自己希望表达的请求或界限。先留给自己，准备好再决定怎么说。"),
                    ("Choose one part of the disagreement you can leave unresolved for now. Write when you would be willing to return to it, allowing yourself a pause first.",
                     "选出争执里一件暂时可以不解决的事，记下愿意何时再谈，先给自己一点暂停的空间。"))
    return None


def _action_pair(mode, a, lang):
    key = _approach_key(mode, a)
    approach = APPROACHES[key]
    need = _need(mode, a)
    first, second = approach.first, approach.second
    specific = _specific_actions(key, a.get("detail", ""))
    if specific:
        first, second = specific
    if need in ("quiet down", "let me get quiet first"):
        first = PAUSES[key]
        if first == second:
            second = approach.first
    elif need == "words for someone":
        first = (f"Try this as a private draft: “I'm feeling {feeling_name(a, 'en')}. Could you listen for a minute before offering advice?” Change any word that does not fit. You can leave it unsent.",
                 f"先写一条留给自己的草稿：“我现在有点{feeling_name(a, 'zh')}，你能先听我说一分钟，稍后再给建议吗？”改掉不贴切的词，写好不用马上发送。")
    elif need == "be understood":
        first = ("Write one sentence naming the part you wish someone understood. Read it back and circle the words you most want someone to hear.", "用一句话写下你最希望有人理解的那一部分。读一遍，圈出你最希望有人听到的几个字。")
    elif need == "new angle":
        first = ("Pick one thought about this moment. Write the words “One possible reading is” before it. Underneath, add one piece of information you would need to be more certain.", "挑出此刻的一个念头，在它前面写上“一种可能的解释是”。在下面写出一条能帮助自己判断的信息。")
    note = a.get("detail", "").strip()
    if note:
        if need == "be understood":
            first = ("Choose one part of the situation you described that you wish someone understood. Write a few words about why it matters to you, then circle the part you want heard first.", "从描述的事情里选出你最希望有人理解的一处，用几个字写下它为什么重要，再圈出最想先被听见的那一点。")
        elif need == "new angle":
            first = ("Take one sentence from your note. Mark what you could verify in it, then write one question about the part you are less sure of.", "从补充描述里挑一句话，标出可以核实的部分，再针对不太确定的部分写一个问题。")
        elif need == "words for someone":
            first = ("Choose one fact from the situation you described for a private message draft. Add one specific request, such as listening for a minute or helping choose a next step. Read it once before deciding whether to share.", "从描述的事情里选一个事实写进消息草稿，再加一个具体请求，比如先听一分钟或陪你选下一步。读一遍，再决定是否分享。")
    first_text = _local(first, lang)
    if need == "be more direct":
        # Keep one actionable instruction, rather than adding another explanation.
        first_text = re.split(r"(?<=[。.!?])\s*", first_text, maxsplit=1)[0]
    # Adapt the task itself, rather than just repeating the selected signal.
    signal = a.get("signal")
    if need not in ("quiet down", "let me get quiet first"):
        if signal == "scrolling away":
            first_text = _local(("Put the scrolling app out of sight for this one action. ", "先把正在刷的应用收起来，只留出做这一个动作的时间。"), lang) + first_text
        elif signal == "self-blame starts":
            first_text = _local(("Treat this as a trial, with no score or verdict about yourself. ", "把它当作一次尝试，不评分，也不据此评价自己。"), lang) + first_text
        elif signal == "chest tightens":
            first_text = _local(("Use a comfortable, supported position; stop the exercise if it feels uncomfortable. ", "先找个舒服、有支撑的位置；练习让你不舒服时就停。"), lang) + first_text
    if (a.get("intensity") or 0) >= 4 or a.get("feeling") == "tired" or signal == "suddenly sleepy":
        first_text += _local((" Start with only the first instruction for 30 seconds; the rest can wait.", "先只做第一条指引，试三十秒，后面的都可以等一等。"), lang)
    elif a.get("feeling") == "afraid":
        first_text += _local((" Keep it private for now; no sending or committing is needed.", "暂时只留给自己，不用发送或作出承诺。"), lang)
    elif a.get("feeling") == "irritated" and key == "relationship":
        first_text += _local((" Leave the draft unsent and return to it after a short pause.", "先不发送草稿，停一会儿再回来看。"), lang)
    if need == "give me order":
        first_text = _local(("Follow these instructions in order, stopping after the first useful change: ", "按下面的顺序做，出现一点有用的变化就可以停："), lang) + first_text
    elif need == "make it smaller with me":
        first_text += _local((" If company would help, ask someone you trust to stay with you for that one minute.", "如果有人陪着更容易，可以请一个信任的人只陪你这一分钟。"), lang)
    elif need == "give me choices":
        first_text = _local(("Choose one: do the action below now, or save its first instruction for later. Either choice is enough. ", "只选一种：现在做下面的动作，或把第一条指引记下来留待稍后。选好就够了。"), lang) + first_text
    if mode == "deep" and need != "be more direct":
        first_text += (" " if lang == "en" else "") + _local(SCENE_ADAPTATIONS[a["scene"]], lang)
    return first_text, _local(second, lang)


def _action(mode, a, lang, variant, next_step=False):
    first, second = _action_pair(mode, a, lang)
    return second if ((variant == "alternate") != next_step) else first


def _feeling(mode, a, lang):
    state = a.get("state")
    feeling = a.get("feeling")
    strength = (f"（{a['intensity']}/5）" if lang == "zh" else f" ({a['intensity']}/5)") if a.get("intensity") else ""
    if feeling == "my own words":
        word = a.get("feeling_word", "").strip()
        return (f"“{word}”是你给这份感受的名称{strength}。可以同时有几种感受，也可以随时改词。"
                if lang == "zh" else f"“{word}” is your word for this feeling{strength}. More than one feeling can fit; you can change the word at any time.")
    if feeling in (None, "unclear") and state in (None, "not sure"):
        return _local(("The feeling can stay unnamed. What do you notice about this moment?", "暂时不给感受命名也可以。此刻你留意到了什么？"), lang) + strength
    descriptor = _local(FEELINGS[feeling] if feeling else STATE_FEELINGS[state], lang)
    selected = label("feeling", feeling, lang) if feeling else ""
    if mode == "deep":
        state_word = label("state", state, lang)
        selected = f"{state_word} · {selected}" if selected else state_word
    if lang == "zh":
        return f"你选了“{selected}”{strength}。“{descriptor}”贴近吗？你可以保留自己的说法。"
    return f"You chose “{selected}”{strength}. Does “{descriptor}” fit? Keep your own wording if it feels closer."


def _evidence(mode, a, lang):
    scene = _setting(mode, a, lang)
    if a["scene" if mode == "deep" else "source"] == "not sure":
        return _local(("The context is still open. Think of one recent moment when you noticed a change; you do not need to decide what caused it.", "情境还可以先留白。回想最近察觉到变化的一个瞬间，不必急着确定原因。"), lang)
    if mode == "deep":
        clue = _local(SCENE_CLUES[a["scene"]], lang)
        text = f"你选的场景是“{scene}”。{clue}" if lang == "zh" else f"You marked “{scene}.” {clue}"
    else:
        text = f"你选的可能来源是“{scene}”。" if lang == "zh" else f"You marked “{scene}” as a possible source."
    note = a.get("detail", "").strip()
    if note and _specific_actions(_approach_key(mode, a), note):
        text += _local((" The situation you described gives us a concrete place to try the action below.", "你描述的事情提供了一个具体切入点，可以用下面的动作试一试。"), lang)
    context = _local(APPROACHES[_approach_key(mode, a)].context, lang)
    return text + (" " if lang != "zh" else "") + context


def reflection(mode, answers, lang, variant="default"):
    """Return the five ordered (heading, plain text) pairs in the requested language."""
    a = normalized_answers(mode, answers)
    key = _approach_key(mode, a)
    need = _need(mode, a)
    need_label = label("support" if mode == "deep" else "need", need, lang)
    need_copy = _local(NEED_COPY[need], lang)
    need_text = need_copy if need == "not sure" else (f"你选了“{need_label}”。{need_copy}" if lang == "zh" else f"You chose “{need_label}.” {need_copy}")
    if (a.get("intensity") or 0) >= 4:
        need_text += _local((" At this intensity, trying just the first part of the exercise is enough.", "以现在的强度，练习可以只试第一步。"), lang)
    check = _local(APPROACHES[key].check, lang)
    if variant != "alternate":
        if need in ("quiet down", "let me get quiet first"):
            check = _local(("After the pause, rate how much space you have to choose what comes next: none, a little, or enough for now.", "停一会儿后，看看自己还有多少余力决定接下来做什么：暂时没有、有一点，还是现在已经够用？"), lang)
        elif need in ("words for someone", "be understood"):
            check = _local(("Read the words back. Is there one line you would want the other person to remember?", "把写下的话读一遍。里面有没有一句，是你希望对方能记住的？"), lang)
        elif need == "new angle":
            check = _local(("Does the thought feel just as certain, a little less certain, or still hard to judge?", "这个念头给你的感觉是和刚才一样确定、没那么确定了，还是暂时难以判断？"), lang)
    signal = a.get("signal")
    contributing = _evidence(mode, a, lang)
    if signal:
        signal_label = label("signal", signal, lang)
        contributing += (f" 你留意到的信号是“{signal_label}”。"
                         if lang == "zh" else f" You noticed “{signal_label}.” ")
        contributing += _local(SIGNAL_CLUES[signal], lang)
    bodies = (_feeling(mode, a, lang), contributing, need_text, _action(mode, a, lang, variant), check)
    return [(_local(heading, lang), body) for heading, body in zip(HEADINGS, bodies)]


REQUESTS = {
    "not sure": ("Could you listen while I work out what would help?", "你能先听我说说，让我慢慢想清楚需要什么吗？"),
    "quiet down": ("Could we sit quietly together for a minute?", "能陪我安静地待一会儿吗？"),
    "be understood": ("Could you listen for a minute and tell me what you heard?", "你能听我说一会儿，再告诉我你听到的重点吗？"),
    "one small step": ("Could you help me pick one thing I can do in five minutes?", "你能陪我挑一件五分钟内能做的事吗？"),
    "new angle": ("Would you tell me one other way of looking at this?", "你愿意跟我说说，你还会怎样看这件事吗？"),
    "words for someone": ("Could I try putting it into words while you listen?", "你能先听听，让我试着把它说清楚吗？"),
    "give me choices": ("Could you offer two options and give me time to choose?", "你能给我两个选项，留一点时间让我自己选吗？"),
    "be more direct": ("Could you tell me the main point in one sentence?", "你能用一句话直接说说重点吗？"),
    "explain the mechanism": ("Could we walk through how one moment led to the next?", "你能陪我捋一下，事情是怎么一步步发展的吗？"),
    "give me order": ("Could we put the next two moves in order?", "你能和我一起把接下来的两个动作排个先后吗？"),
}
REQUESTS["make it smaller with me"] = REQUESTS["one small step"]
REQUESTS["let me get quiet first"] = REQUESTS["quiet down"]


def follow_up(mode, answers, lang, kind, variant="default"):
    """Each optional branch addresses a different question exactly once in the UI."""
    a = normalized_answers(mode, answers)
    approach = APPROACHES[_approach_key(mode, a)]
    if kind == "understand":
        return _local(approach.mechanism, lang)
    if kind == "action":
        return _action(mode, a, lang, variant, next_step=True)
    setting = _setting(mode, a, lang)
    if kind == "trigger":
        # The person supplies the event and thought; the app never fills in guesses.
        cue = label("signal", a["signal"], lang) if a.get("signal") else feeling_name(a, lang)
        if a.get("detail", "").strip():
            start = _local(("Take one moment from your note.", "从你补充的话里挑出一个瞬间。"), lang)
        else:
            start = _local((f"Think of one moment related to “{setting}.”", f"回想一个与“{setting}”有关的瞬间。"), lang)
        lines = (f"1. Write one thing that happened just before the shift.\n2. Note the first thought you remember, if any.\n3. Place “{cue}” before or after that thought. Leave the order uncertain if you cannot recall it.",
                 f"1. 写下感受变化前刚发生的一件事。\n2. 记下能想起的第一个念头；没有也可以。\n3. 看看“{cue}”出现在念头之前还是之后，记不清顺序就暂时不下结论。")
        return start + "\n" + _local(lines, lang)
    if kind == "express":
        feeling = a.get("feeling")
        if feeling:
            word = feeling_name(a, lang)
            intro = f"我现在的感受最接近“{word}”。" if lang == "zh" else f"The closest word for how I feel is “{word}.”"
        else:
            word = label("state", a["state"], lang)
            intro = f"我最近有个状态反复出现，我会用“{word}”来形容。" if lang == "zh" else f"I keep noticing a pattern I'd call “{word}.”"
        return intro + (" " if lang == "en" else "") + _local(REQUESTS[_need(mode, a)], lang)
    raise ValueError(f"Unknown follow-up: {kind}")


def summary(mode, answers, lang, completed=(), variant="default"):
    """Close on the user's own selection and one available action, without another prompt."""
    a = normalized_answers(mode, answers)
    field = "feeling" if mode == "light" else "state"
    word = feeling_name(a, lang) if a.get("feeling") else label(field, a[field], lang)
    setting = _setting(mode, a, lang)
    strength = f" ({a['intensity']}/5)" if a.get("intensity") else ""
    lead = (f"你记下的感受：{word}{strength}；情境：{setting}。可以留给自己的一个动作："
            if lang == "zh" else f"Feeling noted: {word}{strength}; context: {setting}. One optional action to keep: ")
    return lead + _action(mode, a, lang, variant, next_step="action" in completed)
