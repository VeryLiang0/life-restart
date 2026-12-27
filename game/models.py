"""核心数据模型：天赋、事件、结局、人生存档、结局解锁。"""
from django.contrib.auth.models import User
from django.db import models

ATTR_LABELS = {
    "charm": "颜值",
    "intellect": "智力",
    "constitution": "体质",
    "family": "家境",
    "happiness": "快乐",
    "luck": "运气",
}
ATTR_KEYS = list(ATTR_LABELS.keys())


class Talent(models.Model):
    """开局可选天赋（至少 6 项，实际内置 12 项，任选 3 项）。"""

    RARITY_CHOICES = [("普通", "普通"), ("稀有", "稀有"), ("传说", "传说")]
    code = models.CharField("编码", max_length=40, unique=True)
    name = models.CharField("名称", max_length=30)
    description = models.TextField("描述")
    category = models.CharField("类别", max_length=20, default="综合")
    rarity = models.CharField("稀有度", max_length=10, choices=RARITY_CHOICES, default="普通")
    effects = models.JSONField("效果", default=dict, help_text='{"attrs":{...},"money":0,"tags":[]}')
    sort_order = models.PositiveIntegerField("排序", default=0)

    class Meta:
        verbose_name = "天赋"
        verbose_name_plural = "天赋库"
        ordering = ["sort_order", "code"]

    def __str__(self):
        return f"{self.name}（{self.rarity}）"


class Event(models.Model):
    """逐年推进时按年龄、属性与标签条件加权抽取的人生事件。"""

    code = models.CharField("编码", max_length=50, unique=True)
    title = models.CharField("标题", max_length=60)
    description = models.TextField("事件描述")
    category = models.CharField("类别", max_length=20, default="日常")
    min_age = models.PositiveSmallIntegerField("最小年龄", default=0)
    max_age = models.PositiveSmallIntegerField("最大年龄", default=100)
    weight = models.PositiveSmallIntegerField("权重", default=10)
    fixed_age = models.PositiveSmallIntegerField("固定年龄", null=True, blank=True,
                                                 help_text="填写后仅在指定年龄触发（里程碑事件）")
    once = models.BooleanField("仅触发一次", default=True)
    effects = models.JSONField("属性影响", default=dict, help_text='{"attrs":{...},"money":0,"tags":[]}')
    condition = models.JSONField("触发条件", default=dict,
                                 help_text='{"min_attrs":{},"max_attrs":{},"min_money":0,"max_money":0,"requires_tags":[],"forbid_tags":[]}')
    is_key = models.BooleanField("关键事件", default=False, help_text="AI 人生总结优先引用")
    is_terminal = models.BooleanField("致命事件", default=False, help_text="触发后直接结束本局")

    class Meta:
        verbose_name = "事件"
        verbose_name_plural = "事件库"
        ordering = ["min_age", "code"]

    def __str__(self):
        return f"[{self.min_age}-{self.max_age}岁] {self.title}"


class Ending(models.Model):
    """结局定义：按优先级与条件判定，包含普通、稀有与隐藏结局。"""

    RARITY_CHOICES = [("普通", "普通"), ("稀有", "稀有"), ("隐藏", "隐藏")]
    code = models.CharField("编码", max_length=50, unique=True)
    name = models.CharField("名称", max_length=40)
    description = models.TextField("结局描述")
    category = models.CharField("类别", max_length=20, default="人生")
    rarity = models.CharField("稀有度", max_length=10, choices=RARITY_CHOICES, default="普通")
    hidden = models.BooleanField("隐藏结局", default=False)
    condition = models.JSONField("判定条件", default=dict,
                                 help_text='支持 min_attrs/max_attrs/min_money/max_money/min_age/max_age、requires_tags、requires_any_tags（任一标签）、choice_keywords（抉择文案关键词）、requires_event_codes')
    priority = models.PositiveIntegerField("优先级", default=10, help_text="数值越大越优先")
    score = models.PositiveIntegerField("结局分值", default=10)
    icon = models.CharField("图标", max_length=10, default="✦")

    class Meta:
        verbose_name = "结局"
        verbose_name_plural = "结局库"
        ordering = ["-priority", "code"]

    def __str__(self):
        return f"{self.icon} {self.name}（{self.rarity}）"


class LifeArchive(models.Model):
    """一局人生存档：保存属性轨迹、事件日志、结局与 AI 人生总结。"""

    STATUS_CHOICES = [("running", "进行中"), ("finished", "已结束")]
    user = models.ForeignKey(User, null=True, blank=True, on_delete=models.CASCADE,
                             related_name="archives", verbose_name="玩家",
                             help_text="游客游玩时为空，登录/注册上榜后自动绑定账号")
    guest_key = models.CharField("游客会话标识", max_length=40, blank=True, default="", db_index=True)
    nickname = models.CharField("角色姓名", max_length=30, default="无名氏")
    talents = models.JSONField("已选天赋", default=list)
    talent_tags = models.JSONField("天赋标签", default=list)
    initial_attrs = models.JSONField("初始属性", default=dict)
    attrs = models.JSONField("当前属性", default=dict)
    money = models.IntegerField("资产（元）", default=0)
    age = models.PositiveSmallIntegerField("当前年龄", default=0)
    status = models.CharField("状态", max_length=10, choices=STATUS_CHOICES, default="running")
    ending = models.ForeignKey(Ending, null=True, blank=True, on_delete=models.SET_NULL,
                               related_name="archives", verbose_name="最终结局")
    events_log = models.JSONField("人生轨迹", default=list)
    pending_choice = models.JSONField("待抉择的人生岔路", default=dict, blank=True,
                                      help_text="非空表示人生正停在岔路口，需玩家做出选择后再继续")
    summary = models.TextField("AI 人生总结", blank=True, default="")
    summary_source = models.CharField("总结来源", max_length=40, blank=True, default="")
    anime_match = models.JSONField("与你人生经历相似的动漫角色", default=dict, blank=True,
                                   help_text="AI 总结附带的二次元相似人物匹配结果")
    is_public = models.BooleanField("参与排行榜", default=True,
                                    help_text="游客存档默认不上榜，登录/注册认领后自动开启")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)
    finished_at = models.DateTimeField("结束时间", null=True, blank=True)

    class Meta:
        verbose_name = "人生存档"
        verbose_name_plural = "人生存档"
        ordering = ["-created_at"]

    @property
    def talent_names(self):
        """已选天赋的中文名称列表（按选择顺序），避免前端直接暴露 t_xxx 编码。"""
        codes = list(self.talents or [])
        if not codes:
            return []
        name_map = dict(Talent.objects.filter(code__in=codes).values_list("code", "name"))
        return [name_map.get(code, code) for code in codes]

    @property
    def choice_count(self):
        """本局玩家已亲自做出的人生抉择次数。"""
        return sum(1 for item in (self.events_log or []) if item.get("type") == "choice")

    def __str__(self):
        return f"{self.nickname} · {self.age}岁 · {self.get_status_display()}"


class EndingUnlock(models.Model):
    """玩家结局收集图鉴（用户 + 结局 唯一）。"""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="unlocks", verbose_name="玩家")
    ending = models.ForeignKey(Ending, on_delete=models.CASCADE, related_name="unlocks", verbose_name="结局")
    archive = models.ForeignKey(LifeArchive, null=True, blank=True, on_delete=models.SET_NULL,
                                verbose_name="首次解锁存档")
    unlocked_at = models.DateTimeField("解锁时间", auto_now_add=True)

    class Meta:
        verbose_name = "结局解锁"
        verbose_name_plural = "结局图鉴"
        unique_together = ("user", "ending")
        ordering = ["-unlocked_at"]

    def __str__(self):
        return f"{self.user.username} - {self.ending.name}"
