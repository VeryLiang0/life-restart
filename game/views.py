"""视图层：游客游玩、认证认领与上榜、开局、推进、结局、图鉴、存档、排行榜与后台换肤。"""
import json
import uuid

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Count, Max, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from game.ai_summary import (
    DEEPSEEK_BASE_URL,
    _extract_api_error,
    generate_life_summary,
    parse_llm_cookie,
    sanitize_llm_config,
)
from game.anime_match import match_anime_character
from game.engine import build_state, choose_life_option, create_life, step_life
from game.forms import LoginForm, RegisterForm, StartLifeForm
from game.models import Ending, EndingUnlock, Event, LifeArchive, Talent

RANK_LOGIN_REASON = "登录或注册后，本次游客期间的存档与结局图鉴会自动归入账号，已结算成绩立即参与排行榜。"


def _llm_config_from_request(request):
    """优先取表单隐藏字段里的 DeepSeek 配置，否则读取用户浏览器 Cookie（不落库）。"""
    if request.POST.get("ai_api_key"):
        cfg = sanitize_llm_config({
            "api_key": request.POST.get("ai_api_key"),
            "model": request.POST.get("ai_model"),
            "style": request.POST.get("ai_style"),
        })
        if cfg:
            return cfg
    return parse_llm_cookie(request.COOKIES.get("lr_ai_cfg", ""))


def _paginate(request, queryset, per_page=10):
    from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
    paginator = Paginator(queryset, per_page)
    try:
        return paginator.get_page(request.GET.get("page"))
    except (PageNotAnInteger, EmptyPage):
        return paginator.get_page(1)


def _safe_next(request, default):
    url = request.POST.get("next") or request.GET.get("next") or ""
    if url and url_has_allowed_host_and_scheme(
        url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return url
    return reverse(default) if default.startswith("game:") else default


def _get_guest_key(request, create=False):
    """获取当前匿名会话的游客标识；仅在真正产生游客数据时写入 Session。"""
    if request.user.is_authenticated:
        return ""
    key = request.session.get("guest_key", "")
    if not key and create:
        key = uuid.uuid4().hex
        request.session["guest_key"] = key
        request.session.modified = True
    return key


def _owned_archives(request):
    if request.user.is_authenticated:
        return LifeArchive.objects.filter(user=request.user)
    key = _get_guest_key(request)
    if not key:
        return LifeArchive.objects.none()
    return LifeArchive.objects.filter(user__isnull=True, guest_key=key)


def _can_access(request, archive):
    if request.user.is_authenticated:
        return archive.user_id == request.user.id
    key = _get_guest_key(request)
    return bool(key) and archive.user_id is None and archive.guest_key == key


def _accessible_archive(request, pk, **filters):
    archive = get_object_or_404(LifeArchive, pk=pk, **filters)
    if not _can_access(request, archive):
        raise Http404("存档不存在或不属于当前会话")
    return archive


def _claim_guest_archives(request, user):
    """把当前浏览器会话的游客存档绑定到登录/注册用户，并同步结局图鉴与排行榜。"""
    key = request.session.get("guest_key", "")
    if not key:
        return 0
    with transaction.atomic():
        archives = list(
            LifeArchive.objects.select_for_update().filter(user__isnull=True, guest_key=key)
        )
        for archive in archives:
            archive.user = user
            archive.guest_key = ""
            update_fields = ["user", "guest_key", "updated_at"]
            if archive.status == "finished":
                archive.is_public = True
                update_fields.append("is_public")
                if archive.ending_id:
                    EndingUnlock.objects.get_or_create(
                        user=user, ending_id=archive.ending_id, defaults={"archive": archive}
                    )
            archive.save(update_fields=update_fields)
    request.session.pop("guest_key", None)
    request.session.modified = True
    return len(archives)


def _notify_auth_success(request, action_text, claimed):
    if claimed:
        messages.success(
            request,
            f"{action_text}！已将本次游客期间的 {claimed} 局存档归入账号，已结算成绩与图鉴已同步到排行榜。",
        )
    else:
        messages.success(request, f"{action_text}！")


def home(request):
    my_qs = _owned_archives(request).select_related("ending")
    unlocked_count = (
        EndingUnlock.objects.filter(user=request.user).count()
        if request.user.is_authenticated
        else my_qs.filter(status="finished", ending__isnull=False)
        .values("ending_id").distinct().count()
    )
    context = {
        "talent_count": Talent.objects.count(),
        "event_count": Event.objects.count(),
        "ending_count": Ending.objects.count(),
        "hidden_count": Ending.objects.filter(hidden=True).count(),
        "my_runs": my_qs.count(),
        "my_unlocked": unlocked_count,
    }
    return render(request, "game/home.html", context)


def register_view(request):
    next_url = _safe_next(request, "game:start")
    if request.user.is_authenticated:
        return redirect(next_url)
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        claimed = _claim_guest_archives(request, user)
        _notify_auth_success(request, "注册成功，欢迎来到人生重开模拟器", claimed)
        return redirect(next_url)
    reason = RANK_LOGIN_REASON if request.GET.get("reason") == "rank" else ""
    return render(request, "game/register.html", {
        "form": LoginForm(), "reg_form": form, "auto_modal": True,
        "auto_tab": "register", "next": next_url, "login_reason": reason,
    })


def login_view(request):
    next_url = _safe_next(request, "game:home")
    if request.user.is_authenticated:
        return redirect(next_url)
    form = LoginForm(request, data=request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        claimed = _claim_guest_archives(request, form.get_user())
        _notify_auth_success(request, "登录成功，开始新的一局吧", claimed)
        return redirect(next_url)
    reason = RANK_LOGIN_REASON if request.GET.get("reason") == "rank" else ""
    auto_tab = "register" if request.GET.get("tab") == "register" else "login"
    return render(request, "game/login.html", {
        "form": form, "reg_form": RegisterForm(), "next": next_url,
        "auto_modal": True, "auto_tab": auto_tab, "login_reason": reason,
    })


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "已退出登录。")
    return redirect("game:home")


def start_life(request):
    form = StartLifeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        guest_key = _get_guest_key(request, create=True)
        archive = create_life(
            user=request.user if request.user.is_authenticated else None,
            nickname=form.cleaned_data["nickname"],
            talent_codes=form.cleaned_data["talents"],
            allocated=form.cleaned_data["allocated"],
            guest_key=guest_key,
        )
        if request.user.is_authenticated:
            messages.success(request, "新的人生已开启，在关键岔路口做出你的选择吧。")
        else:
            messages.info(request, "游客模式已开启：无需注册即可畅玩，达成结局后想上榜时再登录或注册。")
        return redirect("game:play", pk=archive.pk)
    talents = list(Talent.objects.all())
    return render(request, "game/start.html", {"form": form, "talents": talents})


def play(request, pk):
    archive = _accessible_archive(request, pk)
    if archive.status == "finished":
        return redirect("game:result", pk=pk)
    return render(request, "game/play.html", {
        "archive": archive,
        "recent_logs": list(reversed(archive.events_log or []))[:12],
    })


@require_POST
def step_life_view(request, pk):
    archive = _accessible_archive(request, pk)
    if archive.status != "running":
        return redirect("game:result", pk=pk)
    try:
        years = int(request.POST.get("years", 1))
    except ValueError:
        years = 1
    years = max(1, min(100, years))
    auto_choose = request.POST.get("auto_choose") == "1" or years >= 100
    if archive.pending_choice and not auto_choose:
        messages.info(request, "人生正停在岔路口，请先做出你的选择再继续前进。")
        return redirect("game:play", pk=pk)
    seed = request.POST.get("seed", "").strip()
    rng = None
    if seed:
        import random
        rng = random.Random(f"{seed}-{archive.pk}-{archive.age}")
    errs = []
    archive, new_logs, finished = step_life(
        archive, years=years, rng=rng, auto_choose=auto_choose,
        llm_config=_llm_config_from_request(request), error_sink=errs,
    )
    if finished:
        tip = "登录或注册即可将这局成绩推上排行榜。" if not request.user.is_authenticated else ""
        engine_name = "DeepSeek 人生传记" if archive.summary_source.startswith("DeepSeek") else "AI 人生总结"
        messages.success(request, f"本局人生落幕，最终结局：{archive.ending.name}。{engine_name}已生成。{tip}")
        if errs:
            messages.warning(request, f"DeepSeek 暂未调用成功（{errs[0]}），本次已用本地引擎兜底，可在下方修正后点「重新生成总结」。")
        return redirect("game:result", pk=pk)
    if archive.pending_choice:
        messages.info(request, f"在 {archive.age} 岁遇到了「{archive.pending_choice['title']}」，请做出你的选择。")
    return redirect("game:play", pk=pk)


@require_POST
def choose_view(request, pk):
    """提交玩家在岔路口选择的方向（POST option_key），随后返回推进页或结算页。"""
    archive = _accessible_archive(request, pk)
    option_key = request.POST.get("option_key", "").strip()
    errs = []
    try:
        archive, entry, finished = choose_life_option(
            archive, option_key, llm_config=_llm_config_from_request(request), error_sink=errs,
        )
    except ValueError as exc:
        messages.warning(request, str(exc))
        return redirect("game:play", pk=pk)
    if finished:
        tip = "登录或注册即可将这局成绩推上排行榜。" if not request.user.is_authenticated else ""
        engine_name = "DeepSeek 人生传记" if archive.summary_source.startswith("DeepSeek") else "AI 人生总结"
        messages.success(request, f"本局人生落幕，最终结局：{archive.ending.name}。{engine_name}已生成。{tip}")
        if errs:
            messages.warning(request, f"DeepSeek 暂未调用成功（{errs[0]}），本次已用本地引擎兜底，可在下方修正后点「重新生成总结」。")
        return redirect("game:result", pk=pk)
    messages.success(request, f"你选择了「{entry['option_label']}」，命运继续向前。")
    return redirect("game:play", pk=pk)


def result(request, pk):
    archive = _accessible_archive(request, pk)
    if archive.status != "finished":
        return redirect("game:play", pk=pk)
    anime_match = archive.anime_match or match_anime_character(
        archive, build_state(archive), archive.ending
    )
    return render(request, "game/result.html", {
        "archive": archive,
        "logs": archive.events_log or [],
        "key_logs": [e for e in (archive.events_log or []) if e.get("is_key")],
        "anime_match": anime_match,
        "claim_next": f"{reverse('game:result', args=[archive.pk])}?claim=1",
    })


@require_POST
def regenerate_summary(request, pk):
    archive = _accessible_archive(request, pk, status="finished")
    state = build_state(archive)
    errs = []
    llm_cfg = _llm_config_from_request(request)
    summary, source = generate_life_summary(archive, state, archive.ending, llm_config=llm_cfg, error_sink=errs)
    archive.summary = summary
    archive.summary_source = source
    archive.anime_match = match_anime_character(archive, state, archive.ending)
    archive.save(update_fields=["summary", "summary_source", "anime_match", "updated_at"])
    if errs:
        messages.warning(request, f"DeepSeek 调用未成功（{errs[0]}），本次已先用本地引擎生成。可回首页检查 API Key 与额度后再点「重新生成总结」。")
    elif source.startswith("DeepSeek"):
        messages.success(request, f"已由「{source}」重新生成人生总结与墓志铭。")
    else:
        messages.success(request, "已重新生成人生总结与相似动漫角色。")
    return redirect("game:result", pk=pk)


@require_POST
def deepseek_test(request):
    """测试用户填写的 DeepSeek API Key 是否可用；接口地址锁死官方域名，Key 不写入数据库。"""
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except Exception:
        return JsonResponse({"ok": False, "error": "请求格式不正确"}, status=400)
    cfg = sanitize_llm_config(data)
    if not cfg:
        return JsonResponse({"ok": False, "error": "API Key 格式不正确（需 10~150 位非空字符）"}, status=400)

    import requests
    model = cfg["model"]
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": "请只回复四个字：连接成功"}],
    }
    if model == "deepseek-reasoner":
        payload["max_tokens"] = 320
    else:
        payload["max_tokens"] = 30
        payload["temperature"] = 0.3
    try:
        resp = requests.post(
            f"{DEEPSEEK_BASE_URL}/chat/completions",
            headers={"Authorization": f"Bearer {cfg['api_key']}", "Content-Type": "application/json"},
            json=payload,
            timeout=25,
        )
        resp.raise_for_status()
        reply = resp.json()["choices"][0]["message"]["content"].strip()
        return JsonResponse({"ok": True, "reply": reply or "模型已正常响应", "model": model})
    except Exception as exc:
        return JsonResponse({"ok": False, "error": _extract_api_error(exc)})


@require_POST
def archive_publish(request, pk):
    """已登录玩家手动将某局已结算成绩发布到排行榜（游客需先登录/注册）。"""
    archive = _accessible_archive(request, pk, status="finished")
    if not request.user.is_authenticated:
        messages.info(request, "请先登录或注册，再将成绩发布到排行榜。")
        from urllib.parse import quote
        next_path = reverse("game:result", args=[pk])
        return redirect(f"{reverse('game:login')}?reason=rank&next={quote(next_path)}")
    archive.is_public = True
    archive.save(update_fields=["is_public", "updated_at"])
    if archive.ending_id:
        EndingUnlock.objects.get_or_create(
            user=request.user, ending_id=archive.ending_id, defaults={"archive": archive}
        )
    messages.success(request, "已发布到排行榜，快去排行榜看看名次吧！")
    return redirect("game:result", pk=pk)


def codex(request):
    """结局收集图鉴：游客按会话内已结算存档统计，登录后按账号图鉴统计。"""
    qs = Ending.objects.all().order_by("-priority", "code")
    rarity = request.GET.get("rarity", "").strip()
    category = request.GET.get("category", "").strip()
    q = request.GET.get("q", "").strip()
    if rarity:
        qs = qs.filter(rarity=rarity)
    if category:
        qs = qs.filter(category=category)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if request.user.is_authenticated:
        unlocked = set(EndingUnlock.objects.filter(user=request.user).values_list("ending_id", flat=True))
    else:
        unlocked = set(
            _owned_archives(request)
            .filter(status="finished", ending__isnull=False)
            .values_list("ending_id", flat=True)
            .distinct()
        )
    total = Ending.objects.count()
    page_obj = _paginate(request, qs, per_page=12)
    return render(request, "game/codex.html", {
        "page_obj": page_obj,
        "unlocked": unlocked,
        "completion": round(len(unlocked) / total * 100, 1) if total else 0,
        "unlocked_count": len(unlocked),
        "total": total,
        "categories": Ending.objects.values_list("category", flat=True).distinct().order_by("category"),
        "filters": {"rarity": rarity, "category": category, "q": q},
    })


def archives(request):
    """多周目存档列表：登录用户看账号存档，游客看当前会话存档；筛选分页保留条件。"""
    qs = _owned_archives(request).select_related("ending")
    status = request.GET.get("status", "").strip()
    rarity = request.GET.get("rarity", "").strip()
    q = request.GET.get("q", "").strip()
    if status:
        qs = qs.filter(status=status)
    if rarity:
        qs = qs.filter(ending__rarity=rarity)
    if q:
        qs = qs.filter(Q(nickname__icontains=q) | Q(ending__name__icontains=q))
    page_obj = _paginate(request, qs, per_page=10)
    return render(request, "game/archives.html", {
        "page_obj": page_obj,
        "filters": {"status": status, "rarity": rarity, "q": q},
    })


def archive_detail(request, pk):
    archive = _accessible_archive(request, pk)
    return render(request, "game/archive_detail.html", {
        "archive": archive,
        "logs": archive.events_log or [],
    })


@require_POST
def archive_delete(request, pk):
    """危险操作：仅允许 POST，且必须勾选确认；只能删自己或本会话的游客存档。"""
    archive = _accessible_archive(request, pk)
    if request.POST.get("confirm") != "on":
        messages.error(request, "删除前请先勾选确认框。")
        return redirect("game:archives")
    name = archive.nickname
    archive.delete()
    messages.success(request, f"存档「{name}」已删除。")
    return redirect("game:archives")


def leaderboard(request):
    """排行榜：公开可浏览；最长寿 / 最富有 / 结局收集度仅统计已认领并公开的成绩。"""
    board = request.GET.get("board", "longevity").strip()
    if board not in ("longevity", "wealth", "collection"):
        board = "longevity"
    rows = []
    if board == "longevity":
        data = (LifeArchive.objects.filter(status="finished", is_public=True, user__isnull=False)
                .values("user__username")
                .annotate(score=Max("age"), runs=Count("id"))
                .order_by("-score", "-runs"))
        for i, item in enumerate(data, 1):
            rows.append({"rank": i, "username": item["user__username"],
                         "score": f"{item['score']} 岁", "extra": f"共 {item['runs']} 局"})
    elif board == "wealth":
        data = (LifeArchive.objects.filter(status="finished", is_public=True, user__isnull=False)
                .values("user__username")
                .annotate(score=Max("money"), runs=Count("id"))
                .order_by("-score"))
        for i, item in enumerate(data, 1):
            rows.append({"rank": i, "username": item["user__username"],
                         "score": f"¥{item['score']:,}", "extra": f"共 {item['runs']} 局"})
    else:
        total = Ending.objects.count() or 1
        data = (User.objects.annotate(score=Count("unlocks", distinct=True),
                                      best_age=Max("archives__age"))
                .filter(score__gt=0).order_by("-score", "-best_age"))
        for i, item in enumerate(data, 1):
            rows.append({"rank": i, "username": item.username,
                         "score": f"{item.score} / {total}",
                         "extra": f"完成度 {round(item.score / total * 100, 1)}%"})
    page_obj = _paginate(request, rows, per_page=12)
    guest_unfinished = 0
    if not request.user.is_authenticated:
        guest_unfinished = _owned_archives(request).filter(status="finished", is_public=False).count()
    return render(request, "game/leaderboard.html", {
        "page_obj": page_obj, "board": board, "guest_pending_count": guest_unfinished,
        "login_reason": RANK_LOGIN_REASON,
    })


def admin_theme_switch(request, theme):
    """切换 simpleui 后台皮肤，写入 Cookie 并跳回后台。"""
    from django.conf import settings
    mapping = {key: css for key, _, css in settings.ADMIN_THEMES}
    if theme not in mapping:
        messages.error(request, "未知的后台皮肤。")
        return redirect("admin:index")
    resp = redirect(request.META.get("HTTP_REFERER") or reverse("admin:index"))
    resp.set_cookie("admin_skin", theme, max_age=365 * 24 * 3600, samesite="Lax")
    resp.set_cookie("theme", static(f"admin/simpleui-x/theme/{mapping[theme]}"),
                    max_age=365 * 24 * 3600, samesite="Lax")
    return resp


def healthz(request):
    """轻量健康检查端点：供云平台探活与外部监控使用，不触发任何写库操作。"""
    return JsonResponse({"status": "ok", "app": "life-restart"}, status=200)


def manifest_webmanifest(request):
    """PWA 清单：支持手机「添加到主屏幕」，名称与图标更加友好。"""
    payload = {
        "name": "人生重开模拟器 · 星轨人生",
        "short_name": "星轨人生",
        "description": "选天赋、分属性、在关键岔路口做自己的选择，重开一次独一无二的人生。",
        "start_url": "/",
        "scope": "/",
        "display": "standalone",
        "orientation": "portrait-primary",
        "background_color": "#0f1528",
        "theme_color": "#0f1528",
        "lang": "zh-CN",
        "icons": [
            {"src": static("game/icon-192.png"), "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": static("game/icon-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": static("game/icon-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    return JsonResponse(payload, content_type="application/manifest+json")


def csrf_failure(request, reason=""):
    """友好的 CSRF 失败页：引导用户刷新页面重新获取令牌或回到首页。"""
    return render(request, "csrf_403.html", {"reason": reason}, status=403)
