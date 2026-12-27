"""开局天赋库：14 项天赋，玩家任选 3 项。"""

TALENTS = [
    {
        "code": "t_beauty", "name": "天生丽质", "category": "外貌", "rarity": "普通",
        "description": "颜值 +3，快乐 +1。从小到大总有人忍不住多看你一眼。",
        "effects": {"attrs": {"charm": 3, "happiness": 1}, "money": 0, "tags": ["颜值出众"]},
    },
    {
        "code": "t_memory", "name": "过目不忘", "category": "智力", "rarity": "稀有",
        "description": "智力 +3。课本翻一遍就能背下来，考试从来不是难题。",
        "effects": {"attrs": {"intellect": 3}, "money": 0, "tags": ["学霸潜质"]},
    },
    {
        "code": "t_iron", "name": "钢筋铁骨", "category": "体质", "rarity": "普通",
        "description": "体质 +3。感冒都绕着你走，熬夜也能第二天满血复活。",
        "effects": {"attrs": {"constitution": 3}, "money": 0, "tags": ["体质过人"]},
    },
    {
        "code": "t_lucky", "name": "命中注定", "category": "运气", "rarity": "稀有",
        "description": "运气 +3。抽奖、摇号、赶公交，总差一点就赢的你这次总能赢。",
        "effects": {"attrs": {"luck": 3}, "money": 0, "tags": ["锦鲤"]},
    },
    {
        "code": "t_optimist", "name": "乐观开朗", "category": "心态", "rarity": "普通",
        "description": "快乐 +3，体质 +1。天塌下来也先睡一觉再说。",
        "effects": {"attrs": {"happiness": 3, "constitution": 1}, "money": 0, "tags": ["乐天派"]},
    },
    {
        "code": "t_family", "name": "书香门第", "category": "家境", "rarity": "稀有",
        "description": "家境 +3，智力 +1，开局资产 +5000 元。家里藏书比家具多。",
        "effects": {"attrs": {"family": 3, "intellect": 1}, "money": 5000, "tags": ["书香门第"]},
    },
    {
        "code": "t_business", "name": "商业嗅觉", "category": "智力", "rarity": "稀有",
        "description": "智力 +2，运气 +1。别人还在犹豫，你已经把第一笔订单谈下来了。",
        "effects": {"attrs": {"intellect": 2, "luck": 1}, "money": 0, "tags": ["商业头脑"]},
    },
    {
        "code": "t_sport", "name": "运动细胞", "category": "体质", "rarity": "普通",
        "description": "体质 +2，颜值 +1。操场上的风总是为你而吹。",
        "effects": {"attrs": {"constitution": 2, "charm": 1}, "money": 0, "tags": ["运动健将"]},
    },
    {
        "code": "t_social", "name": "社牛体质", "category": "外貌", "rarity": "普通",
        "description": "颜值 +2，快乐 +2。陌生电梯里也能和邻座聊成朋友。",
        "effects": {"attrs": {"charm": 2, "happiness": 2}, "money": 0, "tags": ["社交达人"]},
    },
    {
        "code": "t_early", "name": "早慧少年", "category": "智力", "rarity": "普通",
        "description": "智力 +2，快乐 -1。小小年纪就想明白了太多事。",
        "effects": {"attrs": {"intellect": 2, "happiness": -1}, "money": 0, "tags": ["早慧"]},
    },
    {
        "code": "t_poor", "name": "寒门傲骨", "category": "家境", "rarity": "普通",
        "description": "家境 -3，体质 +2，运气 -1。苦日子磨出一身韧劲。",
        "effects": {"attrs": {"family": -3, "constitution": 2, "luck": -1}, "money": -1000, "tags": ["寒门"]},
    },
    {
        "code": "t_zen", "name": "佛系心态", "category": "心态", "rarity": "普通",
        "description": "快乐 +2，运气 +1。不争不抢，反而常常被好运砸中。",
        "effects": {"attrs": {"happiness": 2, "luck": 1}, "money": 0, "tags": ["佛系"]},
    },
    {
        "code": "t_frail", "name": "体弱多病", "category": "体质", "rarity": "普通",
        "description": "体质 -3，智力 +2。医院陪床的时光里读完了不少书。",
        "effects": {"attrs": {"constitution": -3, "intellect": 2}, "money": 0, "tags": ["体弱"]},
    },
    {
        "code": "t_chosen", "name": "天选之子", "category": "传说", "rarity": "传说",
        "description": "运气 +2，颜值 +1，智力 +1。剧本好像提前替你写好了高光。",
        "effects": {"attrs": {"luck": 2, "charm": 1, "intellect": 1}, "money": 8000, "tags": ["天选之子"]},
    },
]
