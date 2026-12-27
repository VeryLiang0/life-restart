"""后台皮肤切换中间件：按 Cookie 为当前请求设置 simpleui 主题文件。"""
from django.conf import settings

THEME_FILES = {key: css for key, _, css in getattr(settings, "ADMIN_THEMES", [])}


class AdminSkinMiddleware:
    """读取 admin_skin Cookie，在请求粒度切换 simpleui 后台皮肤。

    simpleui 模板通过 SIMPLEUI_DEFAULT_THEME 拼接 theme/*.css 路径；
    这里在请求开始时按 Cookie 覆盖，请求结束后恢复默认，避免皮肤串台。
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        skin = request.COOKIES.get("admin_skin")
        css = THEME_FILES.get(skin, settings.SIMPLEUI_DEFAULT_THEME)
        settings.SIMPLEUI_DEFAULT_THEME = css
        try:
            return self.get_response(request)
        finally:
            settings.SIMPLEUI_DEFAULT_THEME = THEME_FILES.get("simpleui", "simpleui.css")
