from django.apps import AppConfig


class GameConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "game"
    verbose_name = "人生重开模拟器"

    def ready(self):
        # SQLite 开启 WAL 模式：读操作不阻塞写操作，配合 settings 的 timeout=30
        # 降低多 worker / 多线程并发游玩时的 "database is locked" 概率。
        from django.db.backends.signals import connection_created

        def enable_sqlite_wal(sender, connection, **kwargs):
            if connection.vendor == "sqlite":
                with connection.cursor() as cursor:
                    cursor.execute("PRAGMA journal_mode=WAL;")

        connection_created.connect(
            enable_sqlite_wal, dispatch_uid="life_restart_sqlite_wal", weak=False
        )
