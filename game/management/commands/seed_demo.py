"""导入演示账号与内置展示存档（幂等）：仅在库中没有 demo 的存档时执行一次。"""
from django.core.management import call_command
from django.core.management.base import BaseCommand

from game.models import LifeArchive


class Command(BaseCommand):
    help = "导入演示账号 demo 及其展示存档（用于线上首次部署即拥有排行榜与图鉴内容）"

    def handle(self, *args, **options):
        if LifeArchive.objects.filter(user__username="demo").exists():
            self.stdout.write("演示账号数据已存在，跳过导入")
            return
        call_command("loaddata", "demo_showcase", verbosity=0)
        count = LifeArchive.objects.filter(user__username="demo").count()
        self.stdout.write(self.style.SUCCESS(f"演示账号 demo 就绪，展示存档 {count} 局"))
