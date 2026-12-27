"""人生模拟核心引擎：开局、逐年推进、条件匹配、结局判定与图鉴解锁。"""
import random
from django.utils import timezone

from game.models import ATTR_KEYS, Ending, EndingUnlock, Event, LifeArchive, Talent
from game.ai_summary import generate_life_summary
from game.anime_match import match_anime_character
from game.data.choices import CHOICES

# 触发随机岔路的概率（在满足冷却与条件时），以及距上次抉择的最小间隔年数
RANDOM_CROSSROAD_PROB = 0.20
CROSSROAD_COOLDOWN_YEARS = 3

BASE_ATTR = 5
TOTAL_POINTS = 20
MAX_POINT_PER_ATTR = 10
MAX_AGE = 100
ATTR_CEIL = 30


def clamp_attrs(attrs):
    """将属性限制在 0~30 的整数区间。"""
    return {k: max(0, min(ATTR_CEIL, int(attrs.get(k, 0)))) for k in ATTR_KEYS}


def build_state(archive):
    """把存档转换为条件判定所需的纯字典状态。"""
    tags = set(archive.talent_tags or [])
    codes = set()
    chosen_labels = []
    key_events = 0
    for item in archive.events_log or []:
        for tag in item.get("tags", []):
            tags.add(tag)
        if item.get("code"):
            codes.add(item["code"])
        if item.get("type") == "choice" and item.get("option_label"):
            chosen_labels.append(str(item["option_label"]))
        if item.get("is_key"):
            key_events += 1
    return {
        "attrs": clamp_attrs(archive.attrs),
        "initial_attrs": clamp_attrs(archive.initial_attrs),
        "money": int(archive.money),
        "age": int(archive.age),
        "tags": tags,
        "event_codes": codes,
        "chosen_labels": chosen_labels,
        "key_events": key_events,
    }


def check_condition(cond, state):
    """统一的条件匹配器：事件与结局共用。"""
    cond = cond or {}
    attrs = state["attrs"]
    initial = state["initial_attrs"]
    for attr, val in cond.get("min_attrs", {}).items():
        if attrs.get(attr, 0) < val:
            return False
    for attr, val in cond.get("max_attrs", {}).items():
        if attrs.get(attr, 0) > val:
            return False
    if "min_money" in cond and state["money"] < cond["min_money"]:
        return False
    if "max_money" in cond and state["money"] > cond["max_money"]:
        return False
    if "min_age" in cond and state["age"] < cond["min_age"]:
        return False
    if "max_age" in cond and state["age"] > cond["max_age"]:
        return False
    if "min_initial_family" in cond and initial.get("family", 0) < cond["min_initial_family"]:
        return False
    if "max_initial_family" in cond and initial.get("family", 0) > cond["max_initial_family"]:
        return False
    if "min_key_events" in cond and state["key_events"] < cond["min_key_events"]:
        return False
    tags = state["tags"]
    if not set(cond.get("requires_tags", [])).issubset(tags):
        return False
    if cond.get("requires_any_tags") and not (set(cond["requires_any_tags"]) & tags):
        return False
    labels = state.get("chosen_labels", [])
    if cond.get("choice_keywords"):
        kws = cond["choice_keywords"]
        if not any(kw in label for label in labels for kw in kws):
            return False
    for group in cond.get("all_choice_keywords", []):
        g_kws = [group] if isinstance(group, str) else list(group)
        if not any(kw in label for label in labels for kw in g_kws):
            return False
    if set(cond.get("forbid_tags", [])).intersection(tags):
        return False
    codes = state["event_codes"]
    if not set(cond.get("requires_event_codes", [])).issubset(codes):
        return False
    if set(cond.get("forbid_event_codes", [])).intersection(codes):
        return False
    return True


def validate_start_params(talent_codes, allocated):
    """校验开局参数：恰好 3 项天赋、属性点合计 20、单项不超过 10。"""
    errors = []
    if len(set(talent_codes)) != 3:
        errors.append("请选择恰好 3 项不同的天赋。")
    valid_codes = set(Talent.objects.values_list("code", flat=True))
    if any(code not in valid_codes for code in talent_codes):
        errors.append("包含不存在的天赋。")
    total = 0
    for key in ATTR_KEYS:
        try:
            val = int(allocated.get(key, 0))
        except (TypeError, ValueError):
            errors.append("属性点必须为整数。")
            break
        if val < 0 or val > MAX_POINT_PER_ATTR:
            errors.append("单项属性加点需在 0~10 之间。")
            break
        total += val
    if total != TOTAL_POINTS:
        errors.append(f"属性点合计必须为 {TOTAL_POINTS} 点，当前为 {total} 点。")
    return errors


def create_life(user, nickname, talent_codes, allocated, guest_key=""):
    """根据天赋和属性分配创建一局新人生（user 为空时表示游客会话游玩）。"""
    talents = list(Talent.objects.filter(code__in=talent_codes))
    attrs = {key: BASE_ATTR + int(allocated.get(key, 0)) for key in ATTR_KEYS}
    talent_tags = []
    talents_money = 0
    talent_names = []
    for talent in talents:
        effects = talent.effects or {}
        for key, delta in effects.get("attrs", {}).items():
            if key in attrs:
                attrs[key] += int(delta)
        talents_money += int(effects.get("money", 0))
        talent_tags.extend(effects.get("tags", []))
        talent_names.append(talent.name)
    attrs = clamp_attrs(attrs)
    money = attrs["family"] * 500 + 1000 + talents_money
    nickname = (nickname or "").strip()[:30] or "无名氏"
    log = [{
        "age": 0,
        "type": "start",
        "code": "start",
        "title": "人生开局",
        "description": f"姓名：{nickname}；天赋：{'、'.join(talent_names)}；初始属性点数分配完毕，故事开始。",
        "effects": {},
        "tags": talent_tags,
        "is_key": True,
    }]
    return LifeArchive.objects.create(
        user=user,
        guest_key=guest_key or "",
        nickname=nickname,
        talents=talent_codes,
        talent_tags=talent_tags,
        initial_attrs=attrs,
        attrs=attrs,
        money=money,
        age=0,
        events_log=log,
        is_public=bool(user),
    )


def _apply_effects(archive, effects, log_entry):
    attrs = clamp_attrs(archive.attrs)
    for key, delta in (effects or {}).get("attrs", {}).items():
        if key in attrs:
            attrs[key] += int(delta)
    archive.attrs = clamp_attrs(attrs)
    archive.money = int(archive.money) + int((effects or {}).get("money", 0))
    log_entry["effects"] = effects or {}
    log_entry["tags"] = list((effects or {}).get("tags", []))
    return log_entry


def _pick_event(archive, state, pool, rng):
    """按权重从候选事件池中抽取一条。"""
    candidates = [
        ev for ev in pool
        if ev.min_age <= state["age"] <= ev.max_age
        and check_condition(ev.condition, state)
    ]
    if not candidates:
        return None
    weights = [max(1, int(ev.weight)) for ev in candidates]
    return rng.choices(candidates, weights=weights, k=1)[0]


def _passive_aging(archive, state, rng):
    """随年龄增长的自然属性衰减，让体质与寿命存在真实压力。"""
    deltas = {}
    age = state["age"]
    if age >= 55 and rng.random() < 0.45:
        deltas["constitution"] = -1
    if age >= 70 and rng.random() < 0.35:
        deltas["constitution"] = -1
    if age >= 65 and rng.random() < 0.20:
        deltas["happiness"] = -1
    if age >= 80 and rng.random() < 0.30:
        deltas["charm"] = -1
    if deltas:
        attrs = clamp_attrs(archive.attrs)
        for key, delta in deltas.items():
            attrs[key] += delta
        archive.attrs = clamp_attrs(attrs)


def determine_ending(archive):
    """按优先级从结局库选出第一个满足条件的结局，兜底「平凡一生」。"""
    state = build_state(archive)
    for ending in Ending.objects.all().order_by("-priority", "code"):
        if check_condition(ending.condition, state):
            return ending
    return Ending.objects.get(code="d_ordinary")


def finalize_archive(archive, llm_config=None, error_sink=None):
    """结束本局：判定结局、生成 AI 人生总结、写入结局图鉴。"""
    ending = determine_ending(archive)
    archive.ending = ending
    archive.status = "finished"
    archive.finished_at = timezone.now()
    state = build_state(archive)
    summary, source = generate_life_summary(archive, state, ending, llm_config=llm_config, error_sink=error_sink)
    archive.summary = summary
    archive.summary_source = source
    archive.anime_match = match_anime_character(archive, state, ending)
    archive.save()
    if archive.user_id:
        EndingUnlock.objects.get_or_create(
            user_id=archive.user_id,
            ending=ending,
            defaults={"archive": archive},
        )
    return archive, ending


def _eligible_choice_options(choice_def, state):
    """按当前状态筛选该岔路可选的方向，至少保留无条件选项兜底。"""
    options = [opt for opt in choice_def["options"] if check_condition(opt.get("condition"), state)]
    if len(options) < 2:
        options = [opt for opt in choice_def["options"] if not opt.get("condition")]
    return options


def _build_pending_choice(choice_def, archive, state):
    """生成可持久化到存档 pending_choice 字段的岔路快照（含筛选后的选项）。"""
    options = []
    for opt in _eligible_choice_options(choice_def, state):
        options.append({
            "key": opt["key"],
            "label": opt["label"],
            "desc": opt["desc"],
            "effects": opt["effects"],
            "result_desc": opt.get("result_desc") or opt["desc"],
        })
    return {
        "code": choice_def["code"],
        "age": int(archive.age),
        "title": choice_def["title"],
        "description": choice_def["description"],
        "options": options,
    }


def _pick_crossroad(archive, state, rng):
    """检查当前年龄是否触发固定或随机岔路，触发则返回岔路定义，否则返回 None。"""
    logs = archive.events_log or []
    used_codes = {item.get("choice_code") for item in logs if item.get("choice_code")}
    age = state["age"]

    fixed = [
        item for item in CHOICES
        if item["fixed_age"] == age and item["code"] not in used_codes
        and check_condition(item["condition"], state)
    ]
    if fixed:
        return fixed[0]

    choice_ages = [item.get("age", 0) for item in logs if item.get("type") == "choice"]
    last_age = max(choice_ages) if choice_ages else -10
    if age - last_age < CROSSROAD_COOLDOWN_YEARS:
        return None
    if rng.random() >= RANDOM_CROSSROAD_PROB:
        return None

    pool = [
        item for item in CHOICES
        if item["fixed_age"] is None and item["code"] not in used_codes
        and item["min_age"] <= age <= item["max_age"]
        and check_condition(item["condition"], state)
    ]
    if not pool:
        return None
    weights = [max(1, int(item.get("weight", 10))) for item in pool]
    return rng.choices(pool, weights=weights, k=1)[0]


def _auto_pick_option(options, rng):
    """自动抉择策略（供「一键走完」使用）：偏向当前优势属性与幸福/体质收益。"""
    best = options[0]
    best_score = None
    for opt in options:
        effects = opt.get("effects", {})
        score = 5.0
        for key, val in (effects.get("attrs") or {}).items():
            weight = 1.15 if key in ("happiness", "constitution") else 0.85
            score += int(val) * weight
        money = int(effects.get("money", 0))
        score += money / 25000.0 if money > 0 else money / 50000.0
        score += rng.random() * 4.0
        if best_score is None or score > best_score:
            best, best_score = opt, score
    return best


def _apply_choice_option(archive, pending, option):
    """把玩家选中的方向写入属性、资产、标签与人生轨迹（type='choice'）。"""
    effects = option.get("effects", {})
    label = option["label"]
    entry = {
        "age": int(archive.age),
        "type": "choice",
        "code": f"ch_{pending['code']}",
        "choice_code": pending["code"],
        "title": f"{pending['title']} · 你选择了「{label}」",
        "option_label": label,
        "description": option.get("result_desc") or option.get("desc", ""),
        "category": "人生抉择",
        "is_key": True,
        "is_terminal": False,
    }
    _apply_effects(archive, effects, entry)
    archive.events_log.append(entry)
    archive.pending_choice = {}
    return entry


def choose_life_option(archive, option_key, rng=None, llm_config=None, error_sink=None):
    """玩家确认某个人生岔路选项：结算效果、记录抉择日志，返回 (archive, log_entry, finished)。"""
    rng = rng or random
    if archive.status != "running" or not archive.pending_choice:
        raise ValueError("当前存档没有待抉择的人生岔路。")
    pending = archive.pending_choice
    options = pending.get("options") or []
    if not options:
        archive.pending_choice = {}
        archive.save(update_fields=["pending_choice", "updated_at"])
        raise ValueError("当前岔路没有可选项，已自动跳过。")
    if option_key == "auto":
        chosen = _auto_pick_option(options, rng)
    else:
        chosen = next((opt for opt in options if opt.get("key") == option_key), None)
        if chosen is None:
            raise ValueError("请选择一个有效的人生选项。")

    entry = _apply_choice_option(archive, pending, chosen)
    if archive.attrs.get("constitution", 0) <= 0:
        finalize_archive(archive, llm_config=llm_config, error_sink=error_sink)
        return archive, entry, True
    archive.save()
    return archive, entry, False


def step_life(archive, years=1, rng=None, auto_choose=False, llm_config=None, error_sink=None):
    """推进若干年（默认 1 年）。遇到人生岔路时暂停交由玩家选择（auto_choose=True 时自动抉择）。"""
    rng = rng or random
    all_events = list(Event.objects.all())
    triggered = {item.get("code") for item in (archive.events_log or []) if item.get("code")}
    new_logs = []
    finished = False

    for _ in range(max(1, int(years))):
        if archive.status != "running":
            break

        # 若存档已停在岔路口：自动模式先替玩家做出选择，手动模式立即停下等待选择
        if archive.pending_choice:
            if not auto_choose:
                break
            auto_entry = _apply_choice_option(archive, archive.pending_choice, _auto_pick_option(
                archive.pending_choice["options"], rng
            ))
            new_logs.append(auto_entry)
            if archive.attrs.get("constitution", 0) <= 0:
                finalize_archive(archive, llm_config=llm_config, error_sink=error_sink)
                finished = True
                break

        next_age = archive.age + 1
        if next_age > MAX_AGE:
            next_age = MAX_AGE
        archive.age = next_age
        state = build_state(archive)
        _passive_aging(archive, state, rng)
        state = build_state(archive)

        # 1) 固定年龄里程碑事件优先触发（未读全日制大学者跳过「大学毕业」里程碑）
        milestones = [ev for ev in all_events
                      if ev.fixed_age == next_age and ev.code not in triggered
                      and not (ev.code == "m_graduation" and "未读全日制大学" in state["tags"])]
        # 2) 普通随机事件（每年最多 1 条，里程碑年不叠加随机事件）
        chosen = []
        if milestones:
            chosen.extend(milestones)
        else:
            pool = [ev for ev in all_events
                    if ev.fixed_age is None and (not ev.once or ev.code not in triggered)]
            ev = _pick_event(archive, state, pool, rng)
            if ev:
                chosen.append(ev)

        terminal = False
        for ev in chosen:
            entry = {
                "age": next_age,
                "type": "event",
                "code": ev.code,
                "title": ev.title,
                "description": ev.description,
                "category": ev.category,
                "is_key": ev.is_key,
                "is_terminal": ev.is_terminal,
            }
            _apply_effects(archive, ev.effects, entry)
            triggered.add(ev.code)
            archive.events_log.append(entry)
            new_logs.append(entry)
            if ev.is_terminal:
                terminal = True
            state = build_state(archive)

        dead = terminal or archive.attrs.get("constitution", 0) <= 0 or next_age >= MAX_AGE
        if dead:
            finalize_archive(archive, llm_config=llm_config, error_sink=error_sink)
            finished = True
            break

        # 3) 人生岔路：关键年龄或条件随机触发，交由玩家选择方向
        crossroad = _pick_crossroad(archive, state, rng)
        if crossroad:
            pending = _build_pending_choice(crossroad, archive, state)
            if pending["options"]:
                if auto_choose:
                    auto_entry = _apply_choice_option(archive, pending, _auto_pick_option(pending["options"], rng))
                    new_logs.append(auto_entry)
                    if archive.attrs.get("constitution", 0) <= 0:
                        finalize_archive(archive, llm_config=llm_config, error_sink=error_sink)
                        finished = True
                        break
                else:
                    archive.pending_choice = pending
                    archive.save()
                    break

        archive.save()
    return archive, new_logs, finished
