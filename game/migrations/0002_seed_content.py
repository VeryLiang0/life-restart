"""内置内容库数据迁移：执行 migrate 后自动拥有天赋、事件与结局数据。"""
from django.db import migrations

from game.data.endings import ENDINGS
from game.data.events import EVENTS
from game.data.talents import TALENTS


def seed(apps, schema_editor):
    Talent = apps.get_model("game", "Talent")
    Event = apps.get_model("game", "Event")
    Ending = apps.get_model("game", "Ending")
    for idx, item in enumerate(TALENTS):
        Talent.objects.update_or_create(code=item["code"], defaults={**item, "sort_order": idx})
    for item in EVENTS:
        Event.objects.update_or_create(code=item["code"], defaults=item)
    for item in ENDINGS:
        Ending.objects.update_or_create(code=item["code"], defaults=item)


def unseed(apps, schema_editor):
    apps.get_model("game", "Ending").objects.all().delete()
    apps.get_model("game", "Event").objects.all().delete()
    apps.get_model("game", "Talent").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("game", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
