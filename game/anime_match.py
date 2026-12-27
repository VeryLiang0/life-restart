"""「与你人生经历相似的名人」匹配引擎。

人物池中的角色全部出自动漫番剧（不含现实人物），依据玩家真实的人生事件、
天赋标签、六维属性、资产与最终结局进行综合打分，输出 1 位主匹配角色与
2 位备选角色，并生成引用真实经历的相似理由。
"""
import hashlib

from game.ai_summary import _select_key_events
from game.models import ATTR_LABELS, Talent


def C(code, name, anime, epithet, icon, keywords, attrs, story,
      wealth="any", age_bias="any", quote=""):
    return {
        "code": code, "name": name, "anime": anime, "epithet": epithet,
        "icon": icon, "keywords": keywords, "attrs": attrs, "story": story,
        "wealth": wealth, "age_bias": age_bias, "quote": quote,
    }


# 角色池：全部为二次元动漫番剧人物
ANIME_CHARACTERS = [
    C("naruto", "漩涡鸣人", "火影忍者", "永不认输的吊车尾", "🍥",
      ["孤儿", "孤独", "逆袭", "羁绊", "伙伴", "火影", "不被看好", "坚持", "努力", "村", "忍者", "毕业"],
      {"charm": 1, "constitution": 2, "happiness": 2, "luck": 1},
      "自幼失去父母、被村子冷落，却凭一股不肯认输的劲头一步步成为火影。",
      quote="说到做到，这就是我的忍道"),
    C("sasuke", "宇智波佐助", "火影忍者", "背负宿命的天才", "⚡",
      ["天才", "复仇", "家族", "背负", "孤独", "天赋", "决裂", "远行", "修炼", "傲"],
      {"charm": 2, "intellect": 2, "constitution": 1, "family": -1, "happiness": -1},
      "天赋卓绝却一夜失去家族，在复仇与自我之间反复抉择、独自远行。",
      quote="我要走自己的路"),
    C("kakashi", "旗木卡卡西", "火影忍者", "沉静的引路人", "📖",
      ["老师", "指导", "失去", "责任", "冷静", "读书", "书", "遗憾", "教导", "学生"],
      {"intellect": 2, "constitution": 1, "family": -1, "happiness": 1},
      "经历挚友与恩师的接连离去，把伤痛收进沉默里，转而守护下一代。",
      quote="在忍者世界里，不遵守规则的是废物，但不懂得珍惜同伴的连废物都不如"),
    C("luffy", "蒙奇·D·路飞", "海贼王", "奔向自由的船长", "🏴‍☠️",
      ["冒险", "自由", "航海", "出海", "船长", "伙伴", "宴会", "梦想", "旅行", "远方", "乐观", "热血"],
      {"charm": 2, "constitution": 2, "happiness": 2, "family": 1, "luck": 1},
      "为了自由与伙伴扬帆起航，一路把不可能的航路走成传说。",
      quote="我是要成为海贼王的男人"),
    C("zoro", "罗罗诺亚·索隆", "海贼王", "以意志磨剑的人", "⚔️",
      ["锻炼", "训练", "挑战", "受伤", "伤病", "意志", "剑", "目标", "磨炼", "坚持", "比赛"],
      {"constitution": 3, "charm": 1, "happiness": -1, "luck": -1},
      "从屡败屡战的少年剑士起步，用近乎自虐的磨炼把每一次重伤变成台阶。",
      quote="我不想再输了，不管再怎么痛苦"),
    C("nami", "娜美", "海贼王", "把日子算得清清楚楚的航海士", "🧭",
      ["攒钱", "理财", "钱", "财富", "资产", "账", "经商", "生意", "家境", "负债", "购物", "航海", "地图"],
      {"intellect": 2, "family": 1, "luck": 1, "money": 2},
      "从贫瘠的小岛走出，靠精打细算与过硬的航海本领守住全船的方向盘。",
      quote="我最喜欢钱和橘子了"),
    C("ace", "波特卡斯·D·艾斯", "海贼王", "短暂而炽烈的火焰", "🔥",
      ["身世", "火焰", "早逝", "短暂", "守护", "弟弟", "火焰", "保护", "告别", "燃", "命运"],
      {"charm": 2, "constitution": 1, "happiness": 2, "family": -1, "luck": -1},
      "背负不该由自己承担的身世，用滚烫而短暂的一生护住了身边人。",
      quote="我不会被任何人打倒，更不会就这样死去"),
    C("law", "特拉法尔加·罗", "海贼王", "冷静布局的医者", "🩺",
      ["医生", "医学", "手术", "治疗", "疾病", "医院", "谋略", "布局", "冷静", "计划", "理性"],
      {"intellect": 3, "charm": 1, "happiness": -1, "constitution": 1},
      "少年时经历变故后苦修医术，以冷静的头脑与精密的谋略周旋于风暴之间。",
      quote="命运这种东西，自己决定就好"),
    C("eren", "艾伦·耶格尔", "进击的巨人", "追逐自由的执念者", "🗡️",
      ["自由", "围墙", "执念", "牺牲", "巨人", "战斗", "复仇", "命运", "抗争", "革命", "调查"],
      {"constitution": 2, "charm": 1, "happiness": -1, "luck": -1},
      "自幼渴望墙外的自由，把一生押在一次次抗争与无法回头的抉择上。",
      quote="不自由，毋宁死"),
    C("mikasa", "三笠·阿克曼", "进击的巨人", "以守护为信仰的人", "🧣",
      ["守护", "保护", "羁绊", "围巾", "家人", "可靠", "坚韧", "失而复得", "战斗", "陪伴"],
      {"constitution": 3, "charm": 1, "family": -1, "happiness": -1},
      "在冰雪与失去中长大，把「守护重要的人」当作自己唯一而 最坚定的信念。",
      quote="这个世界是残酷的，但也正因如此才值得守护"),
    C("levi", "利威尔·阿克曼", "进击的巨人", "从暗巷走出的最强士兵", "🧹",
      ["底层", "贫民", "打扫", "洁癖", "最强", "不屈", "坚韧", "牺牲", "懂事", "出身", "兵长"],
      {"constitution": 3, "intellect": 1, "charm": -1, "family": -2, "happiness": -1},
      "从地下街的孤儿成长为人类最强，用冷硬的外壳包住对同伴的珍重。",
      quote="这只是我自己的选择，没有任何人能替我决定"),
    C("tanjiro", "灶门炭治郎", "鬼灭之刃", "温柔而坚韧的长兄", "🌿",
      ["家人", "保护", "温柔", "逆境", "卖炭", "妹妹", "善意", "坚持", "奋斗", "照顾", "苦难", "嗅觉"],
      {"constitution": 2, "family": 3, "happiness": 2, "charm": 1, "luck": -1},
      "一夜之间痛失至亲、妹妹化作异类，仍带着永不熄灭的温柔一路向前。",
      quote="无论发生什么，我都不会舍弃家人"),
    C("zenitsu", "我妻善逸", "鬼灭之刃", "胆小却一鸣惊人的人", "⚡",
      ["胆小", "害怕", "恐惧", "专一", "潜力", "一鸣惊人", "紧张", "睡觉", "天赋", "爆发"],
      {"constitution": 1, "charm": 1, "happiness": 1, "luck": 2, "intellect": -1},
      "总在害怕与退缩，却在关键时刻被逼出连自己都惊讶的天赋与决意。",
      quote="我明明一直都想成为能被别人依靠的人啊"),
    C("giyuu", "富冈义勇", "鬼灭之刃", "沉默孤高的剑士", "🌊",
      ["沉默", "孤高", "寡言", "误会", "克制", "职责", "冷静", "独来独往", "水"],
      {"constitution": 2, "charm": -1, "intellect": 1, "happiness": -1, "family": -1},
      "不善言辞、常年独行，把难以开口的守护全部放进沉默的行动里。",
      quote="我并没有被讨厌，只是不擅长说话而已"),
    C("sakuragi", "樱木花道", "灌篮高手", "从零起步的热血逆袭者", "🏀",
      ["逆袭", "热血", "从零开始", "天才", "篮", "运动", "体育", "被拒绝", "笨蛋", "成长", "反弹", "社团"],
      {"constitution": 3, "charm": 1, "happiness": 2, "intellect": -2, "luck": 1},
      "因失恋误打误撞进了篮球队，从门外汉一路拼成能决定胜负的篮板王。",
      quote="我可是天才啊"),
    C("rukawa", "流川枫", "灌篮高手", "冷峻专注的天才", "🏀",
      ["天才", "专注", "沉默", "冷", "技术", "球", "练习", "追求", "实力", "孤高"],
      {"charm": 2, "constitution": 2, "happiness": -1, "intellect": 1},
      "沉默寡言、球风锋利，把所有注意力都交给磨练技术与更强的对手。",
      quote="我还要变得更强"),
    C("mitsui", "三井寿", "灌篮高手", "浪子回头的执念者", "🔥",
      ["伤病", "受伤", "放弃", "后悔", "浪子回头", "执念", "重返", "悔悟", "三分", "球队", "低谷"],
      {"charm": 2, "constitution": -1, "happiness": -1, "luck": -1},
      "因伤一度背离球场、虚度光阴，最终含泪归队，把最滚烫的几年补了回来。",
      quote="我好想打篮球……"),
    C("gintoki", "坂田银时", "银魂", "用松弛守住重要之物的人", "🍡",
      ["甜食", "糖", "散漫", "打工", "守护", "曾经", "战士", "茶馆", "懒", "义气", "债", "日常"],
      {"charm": 1, "happiness": 2, "constitution": 1, "intellect": 1, "money": -1},
      "战后开了间不起眼的小店，看似懒散贪甜，关键时刻却从不退让半步。",
      quote="不管什么时候，都要抬头挺胸地活下去"),
    C("kagura", "神乐", "银魂", "元气直率的异乡少女", "🍤",
      ["元气", "吃货", "直率", "吵闹", "异乡", "打工", "开朗", "搞笑", "力气", "妹妹", "兄"],
      {"charm": 2, "constitution": 2, "happiness": 2, "family": 1},
      "离开故土独自打工养家，嗓门最大、胃口最好，也最不肯让伙伴受委屈。",
      quote="谁敢动我的人试试看"),
    C("nobita", "野比大雄", "哆啦A梦", "平凡却不肯认输的普通人", "🔔",
      ["平凡", "普通", "运气差", "倒霉", "善良", "哭", "考试", "不及格", "生长", "依赖", "成长", "搬"],
      {"luck": -2, "intellect": -1, "family": 2, "happiness": 1, "constitution": -1},
      "成绩总垫底、麻烦总缠身，却凭着善良与一点点鼓起的勇气一次次过关。",
      quote="如果有哆啦A梦在就好了"),
    C("shizuka", "源静香", "哆啦A梦", "温柔明亮的优等生", "🛁",
      ["温柔", "善良", "优等生", "成绩", "学习", "料理", "钢琴", "家庭", "照顾", "干净"],
      {"charm": 2, "intellect": 2, "family": 2, "happiness": 2},
      "功课好、心地软，总在朋友迷失时递上一句安静而坚定的鼓励。",
      quote="大家都要好好的呀"),
    C("maruko", "樱桃子", "樱桃小丸子", "把寻常日子过成喜剧的人", "🍒",
      ["日常", "平凡", "乐观", "家庭", "搞笑", "吐槽", "偷懒", "作业", "奶奶", "同学", "小确幸"],
      {"happiness": 3, "family": 2, "charm": 1, "luck": 1, "intellect": -1},
      "不聪明也不出众，却用一身松弛的乐观把家里每一顿饭都过成了名场面。",
      quote="人生嘛，开心最重要"),
    C("shinchan", "野原新之助", "蜡笔小新", "把童真活成暴击的人", "🥐",
      ["童真", "快乐", "家庭", "爸爸", "妈妈", "无厘头", "搞笑", "幼儿园", "动感", "直白"],
      {"happiness": 3, "charm": 1, "family": 2, "intellect": -1},
      "五岁的脑袋里装着全世界的歪理，却总在关键时刻把一家人重新黏在一起。",
      quote="动感光波，哔哔哔"),
    C("conan", "江户川柯南", "名侦探柯南", "追问真相的少年侦探", "🔍",
      ["推理", "真相", "侦探", "案件", "线索", "智力", "调查", "证据", "破案", "谜", "科学"],
      {"intellect": 3, "charm": 1, "constitution": 1, "luck": 1},
      "一夜之间变回小学生，却从未放下对真相的执拗与对身边人的守护。",
      quote="真相只有一个"),
    C("haibara", "灰原哀", "名侦探柯南", "背负往事的冷静少女", "🧪",
      ["科学", "药剂", "实验", "理性", "冷静", "过去", "背负", "逃避", "逃亡", "毒", "研究", "孤独"],
      {"intellect": 3, "charm": 1, "family": -2, "happiness": -1, "luck": -1},
      "从黑暗组织里逃离，带着无法抹去的过去，在冷静与戒备里慢慢学会信任。",
      quote="人不是靠理由活着的，是靠直觉"),
    C("ran", "毛利兰", "名侦探柯南", "温柔而坚韧的守护者", "🥋",
      ["空手道", "保护", "温柔", "坚韧", "等待", "照顾", "料理", "正义", "勇气", "陪伴"],
      {"constitution": 2, "charm": 2, "family": 2, "happiness": 1},
      "一边操持家务、一边用空手道护住身边的人，温柔从来不等于软弱。",
      quote="勇气，是恐惧时也依然向前迈步"),
    C("edward", "爱德华·艾尔利克", "钢之炼金术师", "为代价付出全部的人", "⚗️",
      ["代价", "失去", "炼金", "实验", "复原", "执念", "旅途", "旅行", "赔偿", "弟弟", "机械", "禁忌"],
      {"intellect": 2, "constitution": 1, "family": 2, "happiness": -1, "luck": -1},
      "因一次禁忌实验付出惨痛代价，兄弟俩用漫长旅途去赎回那个不该触碰的愿望。",
      quote="不付出代价，什么都得不到"),
    C("homura", "晓美焰", "魔法少女小圆", "把执念熬成轮回的人", "⏳",
      ["轮回", "执念", "守护", "时间", "重复", "拯救", "孤独", "日记", "愿望", "等待"],
      {"intellect": 2, "constitution": 2, "happiness": -2, "family": -1, "luck": -1},
      "为救下唯一的朋友，把一次次失败的时间线全部背在自己身上，反复重来。",
      quote="这次一定能保护好你"),
    C("madoka", "鹿目圆", "魔法少女小圆", "温柔到愿意许下牺牲的人", "🎀",
      ["温柔", "牺牲", "愿望", "魔法", "守护", "平凡", "善良", "抉择", "同学", "家人"],
      {"charm": 2, "family": 2, "happiness": 2, "luck": 1, "constitution": -1},
      "从觉得自己一无是处的普通少女，走到愿意为所有人许下最沉重愿望的那一步。",
      quote="我想成为能帮上别人的人"),
    C("yui", "平泽唯", "轻音少女", "把快乐弹成旋律的人", "🎸",
      ["音乐", "乐队", "吉他", "唱歌", "天然", "快乐", "吃", "茶", "放学", "社团", "悠闲", "懒"],
      {"happiness": 3, "charm": 2, "intellect": -1, "luck": 1, "family": 1},
      "有点天然呆、一紧张就慌，却凭一腔喜欢把放学后的琴声变成了青春本身。",
      quote="只要大家在一起，就很快乐啦"),
    C("kessoku_bocchi", "后藤一里", "孤独摇滚！", "社恐鼓手的上场时刻", "🥁",
      ["社恐", "内向", "孤独", "紧张", "宅", "网络", "练习", "鼓", "突破", "自卑", "舞台", "朋友"],
      {"happiness": 1, "intellect": 1, "charm": -1, "luck": 1, "constitution": -1},
      "连点餐都要在心里排练百遍，却在鼓凳上敲出了让整支乐队发光的节拍。",
      quote="我……我也想和大家一起站上舞台"),
    C("frieren", "芙莉莲", "葬送的芙莉莲", "在漫长时光里学会惜别的人", "✨",
      ["长寿", "时间", "回忆", "离别", "魔法", "旅行", "纪念", "告别", "缓慢", "理解", "百年"],
      {"intellect": 2, "age": 2, "happiness": 1, "charm": 1, "constitution": 1},
      "寿命长得几乎感觉不到岁月，直到送别同行者之后，才慢慢读懂每一段短暂陪伴的分量。",
      quote="明明知道会分别，还是愿意一起走一程"),
    C("himmel", "辛美尔", "葬送的芙莉莲", "把一生过成温柔传说的人", "🗡️",
      ["温柔", "守护", "冒险", "英雄", "短暂", "告别", "约定的", "纪念", "花", "仪式"],
      {"charm": 3, "constitution": 2, "happiness": 2, "family": 1},
      "作为勇者走完短暂而耀眼的一生，连分别都提前留好了让后人微笑的礼物。",
      quote="能与你一同冒险，是我这一生最幸运的事"),
    C("denji", "电次", "电锯人", "愿望朴素却命运弄人的人", "🪚",
      ["贫穷", "打工", "欠债", "饥饿", "愿望", "朴素", "命运", "被利用", "底层", "申请", "电锯", "买"],
      {"money": -2, "family": -2, "constitution": 2, "happiness": 1, "luck": -2},
      "从小被债务与饥饿追着跑，想要的不过是安稳吃顿好饭，却一头撞进命运的漩涡。",
      quote="我只是想吃饱饭、睡个好觉而已"),
    C("mob", "影山茂夫", "灵能百分百", "把压抑练成温柔的人", "🧠",
      ["压抑", "内向", "爆发", "能力", "自卑", "成长", "不擅长", "情绪", "控制", "超能力", "笨拙"],
      {"intellect": 1, "happiness": 1, "charm": -1, "constitution": 1, "family": 1},
      "平凡得几乎透明，却在情绪临界点爆发出惊人力量，最终学会与普通的自己和解。",
      quote="就算没有能力，我也还是我"),
    C("reigen", "灵幻新隆", "灵能百分百", "通透圆滑的人间师匠", "🕶️",
      ["处世", "人情", "经营", "话术", "通透", "师匠", "导师", "生意", "圆滑", "咨询", "处世"],
      {"charm": 2, "intellect": 2, "family": 1, "happiness": 1, "luck": 1},
      "没有超能力却最懂人心，靠一身市井智慧把迷路的少年一点点领回人间。",
      quote="人啊，比灵可难搞多了"),
    C("saitama", "埼玉", "一拳超人", "把平凡坚持到极致的人", "🦲",
      ["训练", "坚持", "平凡", "无聊", "无敌", "脱发", "锻炼", "一日", "强大", "低调", "超市", "打折"],
      {"constitution": 3, "happiness": 1, "charm": -1, "intellect": 1, "luck": 1},
      "日复一日枯燥地俯卧撑与跑步，强到无可匹敌之后，最大的烦恼却变成了无聊。",
      quote="我只是一个兴趣使然的英雄"),
    C("kumagawa", "藏原走", "强风吹拂", "在奔跑里找到同伴的人", "🏃",
      ["跑步", "奔跑", "长跑", "速度", "天赋", "孤独", "队伍", "接力", "大学", "箱子", "宿舍"],
      {"constitution": 3, "charm": 1, "happiness": 1, "family": -1, "luck": 1},
      "曾把速度当成逃避世界的工具，直到被一群怪人拉进队伍，学会为彼此而跑。",
      quote="明明这么痛苦，为什么还是忍不住要跑步"),
    C("gouri", "清濑灰二", "强风吹拂", "带着病弱之身托起梦想的人", "🏃",
      ["组织", "带领", "梦想", "病弱", "包容", "耐力", "队长", "集结", "坚持", "照顾", "队伍"],
      {"intellect": 2, "constitution": -1, "charm": 2, "family": 1, "happiness": 2},
      "腿伤缠身却把十个性格各异的人聚成一支队伍，用最温柔的执念撑起一个约定。",
      quote="我想和大家一起跑到终点"),
    C("hinata", "日向翔阳", "排球少年!!", "个子小却跳得最高的人", "🏐",
      ["个子", "矮", "弹跳", "努力", "热血", "追赶", "天才", "排球", "比赛", "练习", "俱乐部"],
      {"constitution": 2, "happiness": 2, "charm": 1, "intellect": -1, "luck": 1},
      "身高不占优势、起步也晚，却靠一次次多跑一步把自己练成赛场上最亮眼的跳跃。",
      quote="我还要再跳得更高一点"),
    C("kageyama", "影山飞雄", "排球少年!!", "从独走走向配合的天才", "🏐",
      ["天才", "精准", "孤高", "配合", "托球", "掌控", "严格", "练习", "队友", "成长"],
      {"intellect": 2, "constitution": 2, "charm": 1, "happiness": -1},
      "技术精准得近乎冷酷，曾把所有人甩在身后，后来才懂得把传球交托给同伴。",
      quote="别以为我会让球落到地上"),
    C("kousei", "有马公生", "四月是你的谎言", "从停摆的琴键上回来的人", "🎹",
      ["钢琴", "音乐", "创伤", "母亲", "停摆", "重建", "演奏", "听不见", "考试", "低谷", "回归"],
      {"intellect": 1, "charm": 1, "happiness": -1, "family": -1, "luck": -1},
      "因至亲离世而听不见琴声，在有人强行把他拉回舞台之后，重新学会为自己弹奏。",
      quote="我……还想再弹一次钢琴"),
    C("kaori", "宫园薰", "四月是你的谎言", "把自由活得滚烫的人", "🌸",
      ["自由", "开朗", "小提琴", "病", "病痛", "谎言", "笑容", "勇敢", "舞台", "告白", "短暂"],
      {"charm": 3, "happiness": 2, "constitution": -2, "luck": -1},
      "笑得最肆意、拉琴最不羁，却把最沉的病痛与心意悄悄藏到了最后一刻。",
      quote="我啊，是很任性的人哦"),
    C("tomoya", "冈崎朋也", "CLANNAD", "从叛逆走到承担的人", "🌸",
      ["叛逆", "家庭", "责任", "父亲", "成长", "工作", "照顾", "女儿", "街道", "樱花", "和解"],
      {"family": 3, "charm": 1, "happiness": 1, "constitution": 1, "intellect": 1},
      "曾以为自己只会一路荒废下去，直到被家人与小镇一点点拉回，学会扛起生活。",
      quote="能和你相遇，真好"),
    C("anya", "阿尼亚·福杰", "间谍过家家", "守着秘密渴望被爱的小孩", "🌟",
      ["秘密", "读心", "学校", "考试", "家庭", "隐瞒", "乖", "星星", "愿望", "测试", "伪装"],
      {"luck": 2, "family": 2, "happiness": 2, "intellect": 1, "charm": 1},
      "带着不能说出口的能力与任务，在临时拼凑的家庭里第一次尝到被认真爱着的感觉。",
      quote="哇库哇库！"),
    C("loyde", "劳埃德·福杰", "间谍过家家", "以伪装守住日常的人", "🕵️",
      ["伪装", "间谍", "任务", "理性", "计划", "家庭", "身份", "工作能力", "精英", "保密", "冷静"],
      {"intellect": 3, "charm": 2, "family": 2, "constitution": 1, "luck": 1},
      "在多重身份之间游刃有余的王牌间谍，却为了守护一段假戏真做的家庭学着做父亲。",
      quote="任务与国际局势，都比不上家人的晚餐"),
    C("maomao", "猫猫", "药屋少女的呢喃", "低调好奇的药学少女", "🌿",
      ["药学", "药", "医", "好奇", "推理", "试验", "毒", "冷静", "研究", "低调", "后宫", "化验"],
      {"intellect": 3, "charm": 1, "constitution": 1, "family": 1, "happiness": 1},
      "只爱摆弄药材与化验罐，却凭一身本事和从不凑热闹的清醒屡屡解开谜团。",
      quote="我只对药感兴趣，别的都与我无关"),
    C("l_lawliet", "L", "死亡笔记", "以推理为生的孤高头脑", "🍬",
      ["推理", "智力", "逻辑", "谜题", "真相", "孤高", "怪癖", "甜食", "坐", "调查", "博弈"],
      {"intellect": 3, "charm": -1, "happiness": -1, "family": -2, "luck": 1},
      "嗜甜、姿态古怪、几乎不眠不休，把全部生命都押在与另一个天才的智力对弈上。",
      quote="正义必胜，因为胜利者即为正义"),
    C("light", "夜神月", "死亡笔记", "以天才之姿走向偏执的人", "📓",
      ["正义", "野心", "天才", "笔记", "偏执", "审判", "优等生", "计划", "权力", "自命"],
      {"intellect": 3, "charm": 2, "happiness": -1, "luck": 2, "family": 1},
      "成绩与外貌皆出众的少年，自认背负正义，一步步被自己设计的秩序吞没。",
      quote="我要创造一个没有犯罪的世界"),
    C("gojo", "五条悟", "咒术回战", "把自由活成最强的人", "🕶️",
      ["最强", "天才", "自由", "实力", "自信", "老师", "指导", "玩世不恭", "特权", "孤独", "封印"],
      {"charm": 3, "intellect": 2, "constitution": 2, "luck": 2, "family": 1},
      "生来站在顶点、行事肆意张扬，却甘愿把最重的学生与未来扛在自己肩上。",
      quote="我是最强，所以没关系"),
    C("isagi", "洁世一", "蓝色监狱", "在竞争里不断进化的人", "⚽",
      ["竞争", "进化", "自我", "进球", "前锋", "觉醒", "训练", "淘汰", "配合", "目标", "赛场"],
      {"constitution": 2, "intellect": 2, "charm": 1, "happiness": 1, "luck": 1},
      "从无名替补起步，在一次次被淘汰的危机中重新定义自己的武器与站位。",
      quote="我要成为世界第一的前锋"),
    C("takumi", "藤原拓海", "头文字D", "沉默里练出天赋的少年", "🚗",
      ["驾驶", "车", "山路", "送豆腐", "沉默", "天赋", "少年", "咖啡", "熬夜", "练习", "低调"],
      {"intellect": 1, "constitution": 1, "charm": 1, "happiness": 1, "family": 1},
      "每天凌晨替家里送豆腐，在无人注意的盘山公路上，把日复一日的重复 磨成了传说。",
      quote="我没什么特别的，只是刚好很会开这条路而已"),
    C("mitsuha", "宫水三叶", "你的名字。", "在命运交错里温柔相望的人", "☄️",
      ["小镇", "命运", "相遇", "交换", "彗星", "温柔", "神社", "绳", "单车", "等待", "乡"],
      {"charm": 2, "family": 2, "happiness": 1, "luck": 2, "intellect": 1},
      "困在小镇与约定之间，与素未谋面的人共享身体，凭一根红绳穿越时间去找寻彼此。",
      quote="哪怕忘了名字，我也一定会认出你"),
    C("taki", "立花泷", "你的名字。", "被命运推着奔赴的人", "🌆",
      ["东京", "城市", "少年", "相遇", "记忆", "寻找", "命运", "爬", "楼梯", "约定", "时"],
      {"charm": 2, "intellect": 1, "constitution": 1, "luck": 2, "family": 1},
      "在都市里按部就班长大的少年，因一场离奇的身体互换，学会为素未谋面的人拼命奔跑。",
      quote="我一定要再见到她"),
    C("natsume", "夏目贵志", "夏目友人帐", "把孤独过成温柔的人", "🍃",
      ["孤独", "温柔", "妖怪", "山", "乡下", "治愈", "独处", "猫", "归还", "名字", "善意", "安静"],
      {"happiness": 2, "family": 1, "charm": 1, "intellect": 1, "constitution": -1},
      "自幼能看见妖怪、在亲戚间辗转，却把疏离长成了对万物的温柔与善意。",
      quote="我想把温柔，一点点还回去"),
    C("nyanko", "猫咪老师", "夏目友人帐", "陪人走过长路的伙伴", "🐱",
      ["猫", "狗", "宠物", "陪伴", "散步", "吃", "酒", "自在", "悠闲", "守护", "阳光"],
      {"happiness": 3, "luck": 2, "constitution": 1, "charm": 1},
      "看似贪吃爱闹的胖猫，却在每一次重要时刻都稳稳站在少年身侧。",
      quote="我可只是为了好吃的才留下来哦"),
    C("doraemon", "哆啦A梦", "哆啦A梦", "从未来赶来陪伴的人", "🔵",
      ["未来", "时空", "道具", "机器", "穿越", "帮助", "陪伴", "四次元", "秘密", "时光机"],
      {"family": 3, "happiness": 2, "luck": 2, "intellect": 1},
      "从二十二世纪坐时光机回来，把一整个抽屉的奇迹都用来守护一个总出差错的少年。",
      quote="大雄，我永远都会陪着你"),
    C("ai", "星野爱", "【我推的孩子】", "把星光藏进秘密的人", "⭐",
      ["明星", "偶像", "舞台", "演出", "粉丝", "人气", "颜值", "舞蹈", "歌唱", "秘密", "孩子"],
      {"charm": 3, "happiness": 1, "family": 2, "luck": 1, "constitution": -1},
      "站上万人瞩目的舞台，把最耀眼的笑容与最沉的秘密一并背在身上。",
      quote="我可是要成为让大家幸福的第一名偶像哦"),
    C("shinji", "碇真嗣", "新世纪福音战士", "在逃避与承担之间长大的人", "🟦",
      ["逃避", "父亲", "责任", "内向", "害怕", "驾驶", "自我", "和解", "沉默", "创伤", "孤独"],
      {"happiness": -2, "charm": 1, "intellect": 1, "family": -2, "constitution": 1},
      "总想转身逃开，却一次次被推回驾驶舱，学着直面自己与世界的不完美。",
      quote="不能逃避"),
    C("asuka", "明日香", "新世纪福音战士", "以骄傲掩盖伤口的天才", "🟥",
      ["天才", "骄傲", "好胜", "天赋", "创伤", "母亲", "实力", "不服输", "独立", "德国"],
      {"charm": 2, "intellect": 2, "constitution": 1, "family": -2, "happiness": -1},
      "以天才与傲气武装自己，直到被击碎后才慢慢学会承认那个需要被爱的自己。",
      quote="我才不会输给任何人"),
    C("kaito", "黑羽快斗", "魔术快斗", "在月色下改写规则的怪盗", "🃏",
      ["魔术", "神秘", "怪盗", "易容", "预告", "宝物", "身份", "双重", "自由", "机智", "传说"],
      {"charm": 3, "intellect": 2, "luck": 2, "family": 1, "happiness": 1},
      "白天是普通高中生，夜里化身怪盗基德，用华丽的手法在规则之外来去自如。",
      quote="怪盗基德，请多指教"),
    C("kurumi", "时崎狂三", "约会大作战", "把时间当成筹码的人", "🕰️",
      ["时间", "轮回", "影子", "分身", "秘密", "代价", "执念", "反转", "时钟", "重启"],
      {"intellect": 2, "charm": 2, "happiness": -1, "luck": 1, "constitution": 1},
      "背负着漫长的时光与影子，把每一次选择都当作可以重新洗牌的筹码。",
      quote="如果时间可以重来，我一定会……"),
]

# 结局 -> 最契合的动漫角色（按契合度排序）；用于让「人生收束」成为匹配主锚点
ENDING_AFFINITY = {
    "d_nobel": ["l_lawliet", "conan", "maomao", "edward", "law"],
    "d_scholar": ["maomao", "l_lawliet", "conan", "edward", "law"],
    "d_ai_pioneer": ["conan", "l_lawliet", "maomao", "law", "light"],
    "d_astronaut": ["frieren", "himmel", "taki", "mitsuha", "gojo"],
    "d_hero": ["naruto", "himmel", "tanjiro", "ran", "saitama"],
    "d_olympic": ["sakuragi", "hinata", "kumagawa", "zoro", "isagi"],
    "d_star": ["ai", "yui", "kaori", "kagura", "sakuragi"],
    "d_writer": ["kaori", "kousei", "madoka", "frieren", "natsume"],
    "d_judge": ["l_lawliet", "gojo", "conan", "edward", "kakashi"],
    "d_billionaire": ["nami", "loyde", "reigen", "light", "isagi"],
    "d_tycoon": ["nami", "loyde", "reigen", "light", "isagi"],
    "d_selfmade": ["nami", "saitama", "denji", "mitsui", "naruto"],
    "d_smallrich": ["nami", "gintoki", "maruko", "reigen", "shinchan"],
    "d_debt": ["denji", "edward", "gintoki", "mitsui", "nobita"],
    "d_entrepreneur": ["naruto", "loyde", "reigen", "sakuragi", "denji"],
    "d_manager": ["loyde", "gouri", "levi", "kakashi", "isagi"],
    "d_public": ["naruto", "kakashi", "takumi", "maomao", "mob"],
    "d_clerk": ["gintoki", "loyde", "saitama", "tomoya", "takumi"],
    "d_globetrotter": ["luffy", "frieren", "nami", "himmel", "tanjiro"],
    "d_hermit": ["natsume", "frieren", "saitama", "gintoki", "mob"],
    "d_petmaster": ["nyanko", "natsume", "anya", "maruko", "yui"],
    "d_philanthropist": ["madoka", "tanjiro", "gintoki", "himmel", "maomao"],
    "d_family": ["tomoya", "tanjiro", "maruko", "shinchan", "anya"],
    "d_parent": ["tomoya", "tanjiro", "ran", "mikasa", "madoka"],
    "d_centenarian": ["frieren", "gouri", "natsume", "nyanko", "levi"],
    "d_longevity": ["frieren", "levi", "saitama", "gouri", "natsume"],
    "d_healthy_old": ["levi", "saitama", "zoro", "gouri", "tanjiro"],
    "d_peaceful": ["frieren", "natsume", "himmel", "maruko", "madoka"],
    "d_zen_life": ["gintoki", "saitama", "natsume", "luffy", "yui"],
    "d_lonely": ["sasuke", "giyuu", "shinji", "homura", "levi"],
    "d_ordinary": ["maruko", "nobita", "shinchan", "tomoya", "yui"],
    "d_early": ["ace", "kaori", "himmel", "edward", "madoka"],
    "d_accident": ["denji", "edward", "ace", "light", "kousei"],
    "d_illness": ["kaori", "gouri", "edward", "madoka", "denji"],
    "h_chosen": ["gojo", "naruto", "luffy", "himmel", "kaito"],
    "h_koi": ["gojo", "anya", "nobita", "luffy", "denji"],
    "h_mirror": ["kaito", "kurumi", "sasuke", "shinji", "homura"],
    "h_polymath": ["maomao", "isagi", "luffy", "gintoki", "loyde"],
    "h_portal": ["doraemon", "taki", "mitsuha", "kurumi", "kaito"],
    "h_restart": ["doraemon", "homura", "kurumi", "taki", "naruto"],
    "h_star": ["frieren", "himmel", "asuka", "gojo", "ai"],
    "h_urban": ["kaito", "saitama", "gintoki", "denji", "gojo"],
}

# 补充与游戏内关键事件直接对应的检索词，提升「经历相似」证据的命中率
EXTRA_KEYWORDS = {
    "l_lawliet": ["论文", "竞赛", "悬案", "答辩", "考研", "顶会", "开源"],
    "conan": ["悬案", "竞赛", "推理", "真相", "证据", "答辩"],
    "maomao": ["论文", "实验", "悬案", "答辩", "考研", "研究"],
    "edward": ["医院", "重病", "贷款", "代价", "失去"],
    "law": ["医院", "手术", "论文", "答辩"],
    "kakashi": ["老师", "带队", "答辩", "退休"],
    "naruto": ["创业", "贵人", "竞赛", "国奖", "毕业"],
    "loyde": ["Offer", "创业", "期权", "上市", "转型", "裁员"],
    "reigen": ["创业", "贵人", "转型", "中年危机", "裁员"],
    "isagi": ["竞赛", "国奖", "Offer", "创业", "转型"],
    "gintoki": ["便利店", "打工", "退休", "中年危机", "小富"],
    "tanjiro": ["父母", "医院", "孩子", "婚姻", "守护", "重病"],
    "ran": ["父母", "医院", "孩子", "婚姻", "保护"],
    "mikasa": ["父母", "医院", "老伴", "守护", "保护"],
    "tomoya": ["婚姻", "孩子", "父母", "买房", "房贷", "老伴"],
    "madoka": ["孩子", "婚姻", "资助", "医院", "保护"],
    "natsume": ["山间", "隐士", "独处", "老伴", "回忆录"],
    "ai": ["星探", "街头唱歌", "爆火", "明星", "舞台"],
    "yui": ["唱歌", "星探", "社团", "乐队", "快乐"],
    "kaori": ["唱歌", "医院", "重病", "故事爆火", "回忆录"],
    "kousei": ["钢琴", "音乐", "母亲", "医院", "回忆录"],
    "frieren": ["退休", "八十大寿", "百岁", "回忆录", "老伴", "长命"],
    "nami": ["买房", "股票", "期权", "贷款", "资产", "大涨", "还清"],
    "denji": ["负债", "贷款", "打工", "便利店", "裁员", "债务"],
    "doraemon": ["进度条", "重开", "不合逻辑", "衣柜", "镜子"],
    "kaito": ["镜子", "衣柜", "传说", "不合逻辑", "真迹"],
    "kurumi": ["进度条", "重开", "镜子", "不合逻辑", "时间"],
    "taki": ["进度条", "镜子", "重开", "不合逻辑"],
    "mitsuha": ["镜子", "衣柜", "进度条", "不合逻辑"],
    "gojo": ["天选", "国奖", "竞赛", "传说", "头条"],
    "saitama": ["退休", "买房", "光荣退休", "中年危机"],
}
for _char in ANIME_CHARACTERS:
    _char["keywords"].extend(EXTRA_KEYWORDS.get(_char["code"], []))


def _jitter(archive, code):
    raw = hashlib.md5(f"{archive.pk}|{archive.nickname}|{code}".encode("utf-8")).hexdigest()
    return int(raw[:2], 16) / 255.0 * 1.2


def _score_character(char, archive, state, ending, events, life_text, key_text, talent_text, tag_text):
    """计算单个角色与这局人生的相似度得分及命中的经历证据。"""
    score = 0.0
    hits = []  # (权重, 年龄, 事件标题)

    # 结局是人生收束的主锚点：优先匹配与该结局气质最贴合的角色
    affinity = ENDING_AFFINITY.get(ending.code, [])
    if char["code"] in affinity:
        idx = affinity.index(char["code"])
        score += 14.0 if idx < 2 else 9.0 if idx < 4 else 6.0

    # 事件关键词按区分度加权：长词更有辨识度，泛词不喧宾夺主
    kw_score = 0.0
    for kw in char["keywords"]:
        kw = kw.strip()
        if not kw or len(kw) < 2 or " " in kw:
            continue
        specificity = 1.2 if len(kw) == 2 else 2.0 if len(kw) == 3 else 3.0
        matched_events = [e for e in events if kw in e["text"]]
        if matched_events:
            best = max(matched_events, key=lambda e: (e["is_key"], len(kw), -e["age"]))
            gain = specificity * (1.35 if best["is_key"] else 0.9)
            kw_score += gain
            hits.append((gain, best["age"], best["title"]))
        elif kw in key_text:
            kw_score += specificity * 0.6
        elif kw in talent_text or kw in tag_text:
            kw_score += specificity * 0.8
    score += min(11.0, kw_score)

    # 六维属性画像：与角色偏好做点积，突出项给更高权重
    attrs = state["attrs"]
    attr_score = 0.0
    for key, weight in char["attrs"].items():
        if key in attrs:
            attr_score += weight * ((attrs[key] - 15) / 10.0) * 2.2
    score += max(-6.0, min(9.0, attr_score))

    # 资产与寿命阶段
    if char["wealth"] == "rich" and state["money"] >= 200000:
        score += 3.0
    elif char["wealth"] == "poor" and state["money"] <= 30000:
        score += 2.6
    if char["age_bias"] == "long" and state["age"] >= 75:
        score += 2.5
    elif char["age_bias"] == "short" and state["age"] <= 45:
        score += 2.0

    score += _jitter(archive, char["code"])
    return score, hits


def _build_entry(char, archive, state, ending, evidence, similarity):
    sorted_attrs = sorted(ATTR_LABELS.keys(), key=lambda k: state["attrs"].get(k, 0), reverse=True)
    top1, top2 = sorted_attrs[0], sorted_attrs[1]
    a1, a2 = state["attrs"].get(top1, 0), state["attrs"].get(top2, 0)

    if evidence:
        e1 = evidence[0]
        if len(evidence) > 1:
            e2 = evidence[1]
            life_part = f"{e1['age']} 岁的「{e1['title']}」与 {e2['age']} 岁的「{e2['title']}」，"
        else:
            life_part = f"{e1['age']} 岁那年的「{e1['title']}」，"
        if evidence[0].get("matched"):
            life_part += f"和 {char['name']}「{char['story']}」的经历遥相呼应；"
        else:
            life_part += f"勾勒出这条轨迹，与 {char['name']}「{char['story']}」的气质相映；"
    else:
        life_part = (
            f"你这一生的气质，与 {char['name']}「{char['story']}」的轨迹遥相呼应；"
        )

    reason = (
        f"{life_part}"
        f"最终以「{ending.name}」收束，{ATTR_LABELS[top1]} {a1}、{ATTR_LABELS[top2]} {a2}，"
        f"综合匹配度 {similarity}%。"
    )
    return {
        "code": char["code"],
        "name": char["name"],
        "anime": char["anime"],
        "epithet": char["epithet"],
        "icon": char["icon"],
        "story": char["story"],
        "quote": char["quote"],
        "similarity": similarity,
        "reason": reason,
        "evidence": [f"{e['age']}岁 · {e['title']}" for e in evidence[:3]],
    }


def match_anime_character(archive, state, ending):
    """返回 {'primary': {...}, 'alternates': [...]}，人物全部来自动漫番剧。"""
    logs = archive.events_log or []
    events = [
        {
            "age": int(e.get("age", 0)),
            "title": e.get("title", ""),
            "text": f"{e.get('title', '')} {e.get('description', '')}",
            "is_key": bool(e.get("is_key")),
        }
        for e in logs if e.get("type") == "event"
    ]
    life_text = " ".join(e["text"] for e in events)
    key_text = " ".join(e["text"] for e in events if e["is_key"])
    talent_text = " ".join(Talent.objects.filter(code__in=archive.talents).values_list("name", flat=True))
    tag_text = " ".join(state["tags"])

    ranked = []
    for char in ANIME_CHARACTERS:
        score, hits = _score_character(
            char, archive, state, ending, events, life_text, key_text, talent_text, tag_text
        )
        ranked.append((score, char, hits))

    ranked.sort(key=lambda row: row[0], reverse=True)

    def _entry_for(score, char, hits, cap):
        similarity = min(96, max(64, round(58 + score * 0.95)))
        if hits:
            # 取关键词区分度最高、且不重复的经历作为证据
            seen, evidence = set(), []
            for _, age, title in sorted(hits, key=lambda h: (-h[0], h[1])):
                if title not in seen:
                    seen.add(title)
                    evidence.append({"age": age, "title": title, "matched": True})
            evidence = evidence[:3]
        else:
            evidence = _select_key_events(logs, limit=3)
            evidence = [{"age": e.get("age", 0), "title": e.get("title", ""),
                         "matched": False} for e in evidence]
        return _build_entry(char, archive, state, ending, evidence, min(similarity, cap))

    primary_score, primary_char, primary_hits = ranked[0]
    primary = _entry_for(primary_score, primary_char, primary_hits, 96)

    # 备选尽量来自不同番剧，避免三个位置被同一部作品占满
    alternates, used_anime = [], {primary_char["anime"]}
    for score, char, hits in ranked[1:]:
        if char["anime"] in used_anime:
            continue
        alternates.append(_entry_for(score, char, hits, primary["similarity"] - 1))
        used_anime.add(char["anime"])
        if len(alternates) == 2:
            break
    return {"primary": primary, "alternates": alternates}
