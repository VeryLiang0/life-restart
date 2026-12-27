"""模板标签：保留筛选条件的分页链接、属性中文名。"""
from django import template
from django.utils.http import urlencode

register = template.Library()


@register.simple_tag(takes_context=True)
def page_url(context, page):
    """复制当前 GET 参数并覆盖 page，保证翻页条件不丢失。"""
    request = context["request"]
    params = request.GET.copy()
    params["page"] = page
    return f"{request.path}?{params.urlencode()}"


@register.filter
def bound_field(form, name):
    """取表单的 BoundField，保证模板里能拿到字段初始值/上次提交值。"""
    return form[name]


@register.filter
def attr_label(key):
    from game.models import ATTR_LABELS
    return ATTR_LABELS.get(key, key)


@register.filter
def attr_icon(key):
    """六维属性小图标，用于属性面板视觉区分。"""
    return {
        "charm": "🌸", "intellect": "🧠", "constitution": "💪",
        "family": "🏠", "happiness": "☀️", "luck": "🍀",
    }.get(key, "✦")


@register.filter
def cat_icon(category):
    """事件分类小图标，让时间轴更直观。"""
    return {
        "童年": "🧸", "里程碑": "🏁", "求学": "📚", "奇遇": "✨",
        "意外": "⚡", "大学": "🎓", "职场": "💼", "家庭": "🏡",
        "生活": "☕", "健康": "🌿", "老年": "🍵", "寿终": "🕯️",
    }.get(category, "🌙")


@register.filter
def get_item(mapping, key):
    if isinstance(mapping, dict):
        return mapping.get(key, 0)
    return 0
