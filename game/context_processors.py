"""模板全局上下文。"""
from django.conf import settings

from game.models import ATTR_LABELS


def game_globals(request):
    return {
        "ATTR_LABELS": ATTR_LABELS,
        "ADMIN_THEMES": getattr(settings, "ADMIN_THEMES", []),
        "current_skin": request.COOKIES.get("admin_skin", settings.SIMPLEUI_DEFAULT_THEME),
        "ai_enabled": bool(getattr(settings, "LIFE_AI_API_KEY", "")),
    }
