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

DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_ALLOWED_HOSTS = {"api.deepseek.com"}
DEEPSEEK_MODELS = ("deepseek-chat", "deepseek-reasoner")

# 5 种可选文风：让同一个结局在不同文风下读出新味道
STYLE_PROMPTS = {
    "warm": ("温柔传记",
             "你是一位温和而克制的中文传记作者。请根据给定的一局人生数据写一篇 280~380 字的《人生总结 / 墓志铭》。"
             "要求：1) 必须引用至少 3 个给定事件的具体细节和玩家做过的关键抉择，体现属性变化与人生转折；"
             "2) 语言温暖有画面感，不堆砌空洞形容词；3) 结尾用一两句墓志铭式的短句收束并呼应最终结局；"
             "4) 只输出正文，不要标题、Markdown 符号或解释。"),
    "witty": ("犀利吐槽",
              "你是一位嘴很毒但心地善良的中文「人间观察家」脱口秀编剧。请根据给定的人生数据写一篇 280~380 字的幽默吐槽风人生总结。"
              "要求：1) 必须抓住至少 3 件真实发生的事件或玩家的具体选择来抖机灵、造梗（比如属性点分配、职业变迁、资产数字或早年决定），不能空泛；"
              "2) 幽默犀利、让人会心一笑，但不恶毒、不歧视、不涉政；3) 结尾写一句又损又温柔的墓志铭收束，并巧妙点出最终结局名称；"
              "4) 只输出正文，不要标题、Markdown 或解释。"),
    "wuxia": ("武侠评书",
              "你是一位在茶楼里说书三十年的老评书人，擅长把普通人的一辈子讲成江湖外传。请根据给定的人生数据写一篇 280~380 字的武侠评书风人生传记。"
              "要求：1) 用说书人的口吻（如「话说」「常言道」「正所谓」等，自然使用不生硬），把上学、工作、婚姻、投资、健康等真实事件比作江湖历练与侠客抉择；"
              "2) 必须嵌入至少 3 个真实事件与玩家抉择的细节，不得编造与数据矛盾的重大经历；3) 结尾以四句或两句定场诗式的墓志铭收束，暗合最终结局名称；"
              "4) 只输出正文，不要标题、Markdown 或解释。"),
    "epic": ("史记列传",
             "你是一位精通《史记》笔法的史官。请用典雅凝练的文言文夹白话的纪传体文风，为给定的人生写一篇 280~380 字的「某某列传」。"
             "要求：1) 以类似「某某者，某处人也」或人物生平起笔的史传笔法叙述，必须准确引用至少 3 个真实事件与关键年龄、抉择及结局；"
             "2) 文末另起一段以「太史公曰：」或「史臣曰：」作简短而深刻的点评，点出最终结局名；"
             "3) 只输出正文，不要标题、Markdown 或解释。"),
    "cyber": ("赛博档案",
              "你是一座未来城市数据中心里的「人生档案 AI」。请根据给定的人生数据，写一篇 280~380 字的赛博朋克风人生归档报告。"
              "要求：1) 把人生比喻为一段可读取的神经记忆数据或文明沙盒模拟记录，必须嵌入至少 3 个真实事件、年龄节点与最终属性的细节；"
              "2) 文风冷静中带一点机器觉醒般的诗意，可以有简洁的分段（纯文本换行即可），不要 Markdown 列表或代码块符号；"
              "3) 结尾以「档案封存词 / 墓志铭」的形式呼应最终结局名称；4) 只输出正文。"),
}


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


def sanitize_llm_config(raw):
    """清洗用户提交的 DeepSeek 配置：只保留合法字段，模型与文风走白名单。"""
    if not isinstance(raw, dict):
        return None
    key = str(raw.get("api_key") or "").strip()
    if not (10 <= len(key) <= 150) or any(ch.isspace() for ch in key):
        return None
    model = str(raw.get("model") or "deepseek-chat").strip()
    if model not in DEEPSEEK_MODELS:
        model = "deepseek-chat"
    style = str(raw.get("style") or "warm").strip()
    if style not in STYLE_PROMPTS:
        style = "warm"
    return {"api_key": key, "model": model, "style": style}


def parse_llm_cookie(raw_cookie):
    """从浏览器 Cookie 中解析用户本地保存的 DeepSeek 配置（Key 不落业务数据库）。"""
    if not raw_cookie:
        return None
    import json
    from urllib.parse import unquote
    text = unquote(raw_cookie)
    for candidate in (text, raw_cookie):
        try:
            data = json.loads(candidate)
            cfg = sanitize_llm_config(data)
            if cfg:
                return cfg
        except Exception:
            continue
    return None


def _build_llm_user_content(archive, state, ending):
    key_events = _select_key_events(archive.events_log or [], limit=8)
    labeled_attrs = {ATTR_LABELS.get(k, k): v for k, v in state["attrs"].items()}
    labeled_init = {ATTR_LABELS.get(k, k): v for k, v in state["initial_attrs"].items()}
    return (
        f"角色姓名：{archive.nickname}\n"
        f"享年：{archive.age} 岁\n"
        f"天赋：{'、'.join(archive.talent_names)}\n"
        f"初始属性：{labeled_init}\n"
        f"最终属性：{labeled_attrs}\n"
        f"最终资产：{state['money']} 元\n"
        f"最终结局：{ending.name}（{ending.rarity}，{ending.category}类）——{ending.description}\n"
        "本局代表性事件与玩家亲自做出的抉择：\n"
        + "\n".join(
            f"- {e.get('age')}岁【{'抉择' if e.get('type') == 'choice' else '事件'}】{e.get('title')}：{e.get('description')}"
            for e in key_events
        )
    )


def _extract_api_error(exc):
    """把 DeepSeek 请求异常转成玩家能看懂的一行原因。"""
    import requests
    if isinstance(exc, requests.Timeout):
        return "DeepSeek 响应超时（可能正值高峰），请稍后重试"
    if isinstance(exc, requests.HTTPError) and exc.response is not None:
        code = exc.response.status_code
        msg = ""
        try:
            msg = (exc.response.json().get("error") or {}).get("message", "")
        except Exception:
            pass
        if code == 401:
            return "API Key 无效或已过期（401）"
        if code == 402:
            return "DeepSeek 账户余额不足（402），请到平台充值或检查赠送额度"
        if code == 429:
            return "请求过于频繁（429 限流），稍等几秒再试"
        return f"DeepSeek 返回错误 HTTP {code}{('：' + msg[:80]) if msg else ''}"
    return f"网络请求异常：{str(exc)[:80]}"


def _call_deepseek(archive, state, ending, llm_cfg):
    """使用用户自己提供的 DeepSeek API Key 调用官方 chat/completions 接口。"""
    import requests

    cfg = sanitize_llm_config(llm_cfg)
    if not cfg:
        raise ValueError("DeepSeek API Key 格式不正确")
    style_label, system_prompt = STYLE_PROMPTS[cfg["style"]]
    model = cfg["model"]
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": _build_llm_user_content(archive, state, ending)},
        ],
    }
    if model == "deepseek-reasoner":
        # R1 推理模型不支持自定义 temperature 参数，且思考过程占用 token，需预留更大额度
        payload["max_tokens"] = 1600
    else:
        payload["temperature"] = 0.95
        payload["max_tokens"] = 900

    timeout = min(35.0, max(28.0, float(getattr(settings, "LIFE_AI_TIMEOUT", 20))))
    resp = requests.post(
        f"{DEEPSEEK_BASE_URL}/chat/completions",
        headers={"Authorization": f"Bearer {cfg['api_key']}", "Content-Type": "application/json"},
        json=payload,
        timeout=timeout,
    )
    resp.raise_for_status()
    text = resp.json()["choices"][0]["message"]["content"].strip()
    if not text:
        raise ValueError("模型返回了空文本")
    return text, f"DeepSeek {model} · {style_label}"


def generate_life_summary(archive, state, ending, llm_config=None, error_sink=None):
    """生成人生总结：优先用户传入的 DeepSeek 配置，其次服务端环境变量，最后本地引擎兜底。"""
    if llm_config and llm_config.get("api_key"):
        try:
            return _call_deepseek(archive, state, ending, llm_config)
        except Exception as exc:
            if isinstance(error_sink, list):
                error_sink.append(_extract_api_error(exc))
            # 大模型调用失败不阻断结算流程，回退本地引擎
    elif settings.LIFE_AI_API_KEY:
        try:
            return _call_llm(archive, state, ending)
        except Exception as exc:
            if isinstance(error_sink, list):
                error_sink.append(_extract_api_error(exc))
    return _local_summary(archive, state, ending)
