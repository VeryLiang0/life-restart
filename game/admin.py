"""Django Admin 后台配置（支持 simpleui 换肤与分页筛选）。"""
from django.contrib import admin

from game.models import Ending, EndingUnlock, Event, LifeArchive, Talent

admin.site.site_header = "人生重开模拟器 · 后台管理"
admin.site.site_title = "人生重开模拟器"
admin.site.index_title = "内容库与存档管理"


@admin.register(Talent)
class TalentAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "category", "rarity", "sort_order")
    list_filter = ("category", "rarity")
    search_fields = ("code", "name", "description")
    list_per_page = 15


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "category", "min_age", "max_age", "weight", "is_key", "is_terminal")
    list_filter = ("category", "is_key", "is_terminal")
    search_fields = ("code", "title", "description")
    list_per_page = 20


@admin.register(Ending)
class EndingAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "category", "rarity", "hidden", "priority", "score")
    list_filter = ("category", "rarity", "hidden")
    search_fields = ("code", "name", "description")
    list_per_page = 20


@admin.register(LifeArchive)
class LifeArchiveAdmin(admin.ModelAdmin):
    list_display = ("nickname", "user", "is_guest", "age", "money", "status", "is_public", "ending", "created_at")
    list_filter = ("status", "ending__rarity", "is_public")

    @admin.display(boolean=True, description="游客局")
    def is_guest(self, obj):
        return obj.user_id is None

    search_fields = ("nickname", "user__username", "summary")
    list_per_page = 20
    readonly_fields = ("events_log", "summary", "summary_source", "anime_match", "guest_key")


@admin.register(EndingUnlock)
class EndingUnlockAdmin(admin.ModelAdmin):
    list_display = ("user", "ending", "archive", "unlocked_at")
    list_filter = ("ending__rarity", "ending__category")
    search_fields = ("user__username", "ending__name")
    list_per_page = 20
