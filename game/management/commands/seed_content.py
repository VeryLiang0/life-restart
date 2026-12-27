"""导入/更新内置天赋、事件与结局数据（幂等）。"""
from django.core.management.base import BaseCommand

from game.data.endings import ENDINGS
from game.data.events import EVENTS
from game.data.talents import TALENTS
from game.models import Ending, Event, Talent


class Command(BaseCommand):
    help = "导入或更新内置天赋、事件与结局内容库"

    def handle(self, *args, **options):
        for idx, item in enumerate(TALENTS):
            Talent.objects.update_or_create(code=item["code"], defaults={**item, "sort_order": idx})
        for item in EVENTS:
            Event.objects.update_or_create(code=item["code"], defaults=item)
        for item in ENDINGS:
            Ending.objects.update_or_create(code=item["code"], defaults=item)
        self.stdout.write(self.style.SUCCESS(
            f"内容库就绪：天赋 {len(TALENTS)} 项，事件 {len(EVENTS)} 条，结局 {len(ENDINGS)} 个"
        ))
