"""应用路由。"""
from django.urls import path

from game import views

app_name = "game"
urlpatterns = [
    path("", views.home, name="home"),
    path("accounts/register/", views.register_view, name="register"),
    path("accounts/login/", views.login_view, name="login"),
    path("accounts/logout/", views.logout_view, name="logout"),
    path("start/", views.start_life, name="start"),
    path("play/<int:pk>/", views.play, name="play"),
    path("play/<int:pk>/step/", views.step_life_view, name="step"),
    path("play/<int:pk>/choose/", views.choose_view, name="choose"),
    path("result/<int:pk>/", views.result, name="result"),
    path("result/<int:pk>/regenerate/", views.regenerate_summary, name="regenerate"),
    path("ai/deepseek/test/", views.deepseek_test, name="deepseek_test"),
    path("result/<int:pk>/publish/", views.archive_publish, name="archive_publish"),
    path("codex/", views.codex, name="codex"),
    path("archives/", views.archives, name="archives"),
    path("archives/<int:pk>/", views.archive_detail, name="archive_detail"),
    path("archives/<int:pk>/delete/", views.archive_delete, name="archive_delete"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
]
