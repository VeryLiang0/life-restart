"""AI 人生总结：优先调用大模型 API（OpenAI 兼容协议），不可用时降级为本地生成引擎。"""
import random

from django.conf import settings

from game.models import ATTR_LABELS, Talent

ATTR_COMMENT = {
    "charm": ["眉眼在岁月里始终带着让人愿意靠近的温度", "外在的从容成了你最温柔的名片"],
    "intellect": ["遇事总多想一步，书页与逻辑陪你走过很多关口", "把好奇心守了一辈子，直到很老还在学新东西"],
    "constitution": ["身体底子扎实，陪你扛过不少熬夜与奔波", "步履一直稳健，连岁月都对你手下留情"],
    "family": ["身后始终有一盏灯、一桌热饭", "家人的牵挂是你敢往远处走的底气"],
    "happiness": ["你把寻常日子过出了亮色，笑意总比烦恼多一分", "心气明朗，风雨来时也愿意先泡一壶茶"],
    "luck": ["命运总在拐角处给你留了一扇半开的窗", "许多次差一点就错过，最后偏偏都赶上了"],
}

SYSTEM_PROMPT = (
    "你是一位温和而克制的中文传记作者。请根据给定的一局「人生重开模拟器」数据，"
    "现场写一篇 250~350 字的《人生总结 / 墓志铭》。要求：\n"
    "1. 必须引用至少 3 个给定事件的具体细节，并体现属性轨迹与关键转折；\n"
    "2. 语言有文学质感但不浮夸，有具体画面，不堆砌空洞形容词；\n"
    "3. 结尾用一两句墓志铭式的短句收束，呼应最终结局；\n"
    "4. 只输出正文，不要标题、Markdown 或解释。"
)


def _select_key_events(events_log, limit=6):
    """优先纳入玩家亲自做出的抉择，再用关键事件与普通事件补足不同人生阶段。"""
    choices = sorted(
        (e for e in events_log if e.get("type") == "choice"),
        key=lambda x: x.get("age", 0),
    )
    key = [e for e in events_log if e.get("type") == "event" and e.get("is_key")]
    normal = [e for e in events_log if e.get("type") == "event" and not e.get("is_key")]

    chosen = []
    # 1) 抉择最多保留 4 条并均匀抽样，避免一局几十次抉择只在总结里堆叠早期几条
    if len(choices) > 4:
        step = len(choices) / 4
        choices = [choices[int(i * step)] for i in range(4)]
    chosen.extend(choices)

    # 2) 用事件补足：优先关键事件，尽量覆盖不同年龄段
    used_bands = {min(4, e.get("age", 0) // 20) for e in chosen}
    for pool in (key, normal):
        for ev in sorted(pool, key=lambda x: x.get("age", 0)):
            if len(chosen) >= limit:
                break
            band = min(4, ev.get("age", 0) // 20)
            if band in used_bands:
                continue
            chosen.append(ev)
            used_bands.add(band)

    # 3) 阶段不够时按年龄补齐剩余事件
    if len(chosen) < limit:
        for ev in sorted(key + normal, key=lambda x: x.get("age", 0)):
            if len(chosen) >= limit:
                break
            if ev not in chosen:
                chosen.append(ev)
    return sorted(chosen[:limit], key=lambda x: x.get("age", 0))


def _local_summary(archive, state, ending):
    """离线本地生成引擎：基于真实属性轨迹与关键事件组织个性化传记文本。"""
    rnd = random.Random(f"{archive.pk}|{archive.nickname}|{archive.age}|{ending.code}")
    attrs = state["attrs"]
    initial = state["initial_attrs"]
    logs = archive.events_log or []
    key_events = _select_key_events(logs, limit=6)
    talent_names = [t.name for t in Talent.objects.filter(code__in=archive.talents)]
    talent_text = "、".join(talent_names[:3]) if talent_names else "未命名天赋"

    sorted_attrs = sorted(ATTR_LABELS.keys(), key=lambda k: attrs.get(k, 0), reverse=True)
    top1, top2 = sorted_attrs[0], sorted_attrs[1]
    deltas = {k: attrs.get(k, 0) - initial.get(k, 0) for k in ATTR_LABELS}
    biggest = max(deltas, key=lambda k: abs(deltas[k]))

    money = state["money"]
    if money >= 1000000:
        wealth = f"账面资产越过千万，钱对你早已不只是数字"
    elif money >= 200000:
        wealth = f"攒下了 {money:,} 元，足以把日子过得从容"
    elif money >= 0:
        wealth = f"离开时账上还有 {money:,} 元，不算富裕，却踏实"
    else:
        wealth = f"账上仍有 {abs(money):,} 元欠款，但债压不弯一个人的脊背"

    parts = [
        f"{archive.nickname}这一生，共走过 {archive.age} 个年头。"
        f"开局时带着「{talent_text}」来到人间，"
        f"从最初那张写满 {initial.get('family', 5)} 分家境的出生单起，"
        f"一步步把日子过成了自己的模样。"
    ]

    if key_events:
        chosen = key_events[:4]
        sentences = []
        for ev in chosen:
            lead = rnd.choice([
                f"{ev['age']} 岁那年，",
                f"到了 {ev['age']} 岁，",
                f"记忆翻到 {ev['age']} 岁那一页，",
                f"{ev['age']} 岁时，",
            ])
            sentences.append(f"{lead}{ev['title']}——{ev['description']}")
        parts.append("".join(sentences))
    else:
        parts.append("没有太多跌宕起伏，生日蜡烛、放学铃声与晚饭的热气，构成了一整本平实的年历。")

    change = "上升" if deltas[biggest] >= 0 else "回落"
    comment1 = rnd.choice(ATTR_COMMENT[top1])
    comment2 = rnd.choice(ATTR_COMMENT[top2])
    parts.append(
        f"回望属性轨迹，{ATTR_LABELS[top1]}（{attrs.get(top1, 0)}）与 {ATTR_LABELS[top2]}（{attrs.get(top2, 0)}）"
        f"最见分量：{comment1}；{comment2}。"
        f"变化最明显的是{ATTR_LABELS[biggest]}，一路{change}了 {abs(deltas[biggest])} 点，"
        f"而{wealth}。"
    )

    epigraphs = {
        "隐藏": "若真有重开按钮，你大概也会笑着按下，再去把那条没走过的路看一眼。",
        "稀有": "这一生不是被命运眷顾，而是你一次次把偶然接成了必然。",
        "普通": "来时无声，去时安然；不必轰轰烈烈，认真活过便是答案。",
    }
    ending_line = rnd.choice([
        f"最终结局「{ending.name}」：{ending.description}",
        f"故事的最后一页写着「{ending.name}」——{ending.description}",
    ])
    parts.append(f"{ending_line} {epigraphs.get(ending.rarity, epigraphs['普通'])}")
    return "\n\n".join(parts), "本地文本生成引擎（离线降级）"


def _call_llm(archive, state, ending):
    """调用 OpenAI 兼容 chat/completions 接口生成人生总结。"""
    import requests

    events_log = archive.events_log or []
    key_events = _select_key_events(events_log, limit=8)
    payload = {
        "model": settings.LIFE_AI_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"角色姓名：{archive.nickname}\n"
                    f"享年：{archive.age} 岁\n"
                    f"天赋：{'、'.join(archive.talent_names)}\n"
                    f"最终属性：{state['attrs']}\n"
                    f"初始属性：{state['initial_attrs']}\n"
                    f"资产：{state['money']} 元\n"
                    f"最终结局：{ending.name}（{ending.rarity}）——{ending.description}\n"
                    "代表性事件：\n"
                    + "\n".join(f"- {e.get('age')}岁：{e.get('title')}（{e.get('description')}）" for e in key_events)
                ),
            },
        ],
        "temperature": 0.85,
        "max_tokens": 700,
    }
    resp = requests.post(
        f"{settings.LIFE_AI_BASE_URL.rstrip('/')}/chat/completions",
        headers={"Authorization": f"Bearer {settings.LIFE_AI_API_KEY}"},
        json=payload,
        timeout=settings.LIFE_AI_TIMEOUT,
    )
    resp.raise_for_status()
    text = resp.json()["choices"][0]["message"]["content"].strip()
    if not text:
        raise ValueError("模型返回空内容")
    return text, f"大模型 API（{settings.LIFE_AI_MODEL}）"


def generate_life_summary(archive, state, ending):
    """生成人生总结；未配置 API Key 或请求异常时无缝降级到本地引擎。"""
    if settings.LIFE_AI_API_KEY:
        try:
            return _call_llm(archive, state, ending)
        except Exception:
            # 网络超时、额度不足或格式异常时，保证结算流程不被阻断
            pass
    return _local_summary(archive, state, ending)
