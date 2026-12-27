"""根路由配置。"""
from django.contrib import admin
from django.urls import include, path

from game import views
from game.views import admin_theme_switch

urlpatterns = [
    path("healthz", views.healthz, name="healthz"),
    path("manifest.webmanifest", views.manifest_webmanifest, name="webmanifest"),
    path("admin/theme/<str:theme>/", admin_theme_switch, name="admin_theme_switch"),
    path("admin/", admin.site.urls),
    path("", include("game.urls")),
]
