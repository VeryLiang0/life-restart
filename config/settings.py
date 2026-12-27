"""人生重开模拟器 - Django 配置。"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-life-restart-dev-key-change-in-production-2026",
)
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

# 生产环境可通过 DJANGO_ALLOWED_HOSTS 指定域名（逗号分隔）；未配置时本地开发用白名单，
# 非 DEBUG 部署环境默认允许任意域名（云托管分配的域名事先未知）
_hosts_env = os.environ.get("DJANGO_ALLOWED_HOSTS", "").strip()
if _hosts_env:
    ALLOWED_HOSTS = ["*"] if _hosts_env == "*" else [h.strip() for h in _hosts_env.split(",") if h.strip()]
elif DEBUG:
    ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]
else:
    ALLOWED_HOSTS = ["*"]

# 反代 / 云托管通过 HTTPS 访问时，让 Django 正确识别协议
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# CSRF 可信来源：本地开发地址 + 云托管平台域名（通配子域），也可用环境变量显式覆盖。
# 托管网关会把请求 Host 改写成内网地址，若不在可信来源里，HTTPS 表单提交会被 CSRF 拦截。
_csrf_default = (
    "http://127.0.0.1:8000,http://localhost:8000,http://testserver,"
    "https://*.workbuddy.host,https://*.workbuddy.link,https://*.onrender.com,"
    "https://*.up.railway.app"
)
# Render 会自动注入 RENDER_EXTERNAL_HOSTNAME（形如 life-restart-xxxx.onrender.com）
_render_host = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
if _render_host:
    _csrf_default += f",https://{_render_host}"
# Railway 会自动注入 RAILWAY_PUBLIC_DOMAIN（形如 life-restart-production.up.railway.app）
_railway_host = os.environ.get("RAILWAY_PUBLIC_DOMAIN", "").strip()
if _railway_host:
    _csrf_default += f",https://{_railway_host}"
CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", _csrf_default).split(",")
    if o.strip()
]

INSTALLED_APPS = [
    # simpleui 必须放在 django.contrib.admin 之前，才能接管后台模板
    "simpleui",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "game.apps.GameConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "game.middleware.AdminSkinMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "game.context_processors.game_globals",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# SQLite 默认放在项目根目录；云托管挂载持久卷后可设置 DJANGO_DB_PATH（如 /data/db.sqlite3）
# 让存档数据在重启、休眠唤醒和重新部署后仍然保留。
DJANGO_DB_PATH = os.environ.get("DJANGO_DB_PATH", "").strip()

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DJANGO_DB_PATH or (BASE_DIR / "db.sqlite3"),
        # 多 worker / 多线程并发写入时最多等待 30 秒，减少 "database is locked" 报错
        "OPTIONS": {"timeout": 30},
    }
}
# 会话与 Cookie 基础安全项（HttpOnly 为 Django 默认开启）
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = False  # 前端模板通过隐藏字段提交 CSRF token，无需 JS 读取
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
if DJANGO_DB_PATH:
    # 持久卷目录可能尚不存在（首次部署），提前创建以免 SQLite 打开失败
    Path(DJANGO_DB_PATH).parent.mkdir(parents=True, exist_ok=True)

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# whitenoise 直接在应用进程内托管压缩后的静态文件，无需额外配置 Nginx
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "game:login"
LOGIN_REDIRECT_URL = "game:home"
LOGOUT_REDIRECT_URL = "game:home"
# CSRF 校验失败（如页面放置过久 token 过期）展示中文友好引导页，而不是默认英文报错
CSRF_FAILURE_VIEW = "game.views.csrf_failure"

# ---------- simpleui 后台皮肤与菜单 ----------
# simpleui 通过 SIMPLEUI_DEFAULT_THEME 指定 theme/*.css 文件名
SIMPLEUI_DEFAULT_THEME = os.environ.get("ADMIN_THEME", "simpleui.css")
SIMPLEUI_LOGO = None
SIMPLEUI_HOME_INFO = False
SIMPLEUI_ANALYSIS = False
SIMPLEUI_HOME_TITLE = "人生重开模拟器 · 后台管理"
SIMPLEUI_HOME_QUICK = False
# 可供后台切换的皮肤（key, 中文名, simpleui theme 目录下的 css 文件）
ADMIN_THEMES = [
    ("simpleui", "简约默认", "simpleui.css"),
    ("black", "暗夜黑", "black.css"),
    ("element", "元素蓝", "element.css"),
    ("ant.design", "蚂蚁设计", "ant.design.css"),
    ("layui", "layui 经典", "layui.css"),
    ("e-blue", "E蓝科技", "e-blue.css"),
    ("e-green", "E绿清新", "e-green.css"),
]
SIMPLEUI_CONFIG = {
    "system_keep": True,
    "dynamic": True,
    "menus": [
        {
            "name": "后台换肤 · 主题",
            "icon": "fa fa-palette",
            "models": [
                {"name": label, "icon": "fa fa-circle", "url": f"/admin/theme/{key}/"}
                for key, label, _ in ADMIN_THEMES
            ],
        },
        {
            "name": "人生重开 · 内容管理",
            "icon": "fa fa-book",
            "models": [
                {"name": "天赋库", "icon": "fa fa-magic", "url": "/admin/game/talent/"},
                {"name": "事件库", "icon": "fa fa-list-alt", "url": "/admin/game/event/"},
                {"name": "结局库", "icon": "fa fa-flag", "url": "/admin/game/ending/"},
                {"name": "人生存档", "icon": "fa fa-archive", "url": "/admin/game/lifearchive/"},
                {"name": "结局图鉴", "icon": "fa fa-trophy", "url": "/admin/game/endingunlock/"},
            ],
        }
    ],
}

# ---------- AI 人生总结接口（OpenAI 兼容协议） ----------
# 未配置 API Key 时自动使用本地文本生成引擎，保证离线可运行
LIFE_AI_API_KEY = os.environ.get("LIFE_AI_API_KEY", "")
LIFE_AI_BASE_URL = os.environ.get("LIFE_AI_BASE_URL", "https://api.openai.com/v1")
LIFE_AI_MODEL = os.environ.get("LIFE_AI_MODEL", "gpt-4o-mini")
LIFE_AI_TIMEOUT = float(os.environ.get("LIFE_AI_TIMEOUT", "20"))
