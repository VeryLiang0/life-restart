"""根路由配置。"""
from django.contrib import admin
from django.urls import include, path

from game.views import admin_theme_switch

urlpatterns = [
    path("admin/theme/<str:theme>/", admin_theme_switch, name="admin_theme_switch"),
    path("admin/", admin.site.urls),
    path("", include("game.urls")),
]
