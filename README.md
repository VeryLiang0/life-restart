# 人生重开模拟器（Python Web 开发期末综合实践）

基于 **Django 5.2 + SQLite + django-simpleui** 的网页版人生重开模拟器，对应《期末综合大作业任务书》选题二。

## 快速运行

```bash
pip install -r requirements.txt
python manage.py migrate          # 自动通过数据迁移导入内容库
python manage.py createsuperuser  # 创建后台管理员账号
python manage.py runserver 127.0.0.1:8000
```

- 前台首页：<http://127.0.0.1:8000/>
- 后台管理：<http://127.0.0.1:8000/admin/>（已集成 simpleui，支持 7 套皮肤切换）

如需重新同步内置内容：`python manage.py seed_content`（幂等）。

## 游客模式与上榜机制

- **游客直接玩**：无需注册登录即可访问「开启新人生 / 我的存档 / 结局图鉴 / 排行榜」，完整体验开局、逐年推进、结局结算、AI 总结与相似动漫角色匹配。游客存档归属由浏览器 Session 中的 `guest_key`（UUID）标识，其他会话无法访问或删除。
- **上榜时再登录/注册**：游客结算页会显示「想让你这一世登上排行榜？」引导卡片，点击「登录账号上榜」或「注册新账号上榜」自动弹出对应页签的登录窗口（也可先浏览公开的排行榜）。
- **自动认领与合并**：认证成功后，`_claim_guest_archives` 在同一事务内将当前会话全部游客存档绑定到该账号、已结算存档置 `is_public=True`、结局图鉴 `EndingUnlock.get_or_create` 合并去重，再跳回原来的结算页；成绩立即进入最长寿 / 最富有 / 结局收集度榜单。
- 数据模型：`LifeArchive.user` 允许为空，`LifeArchive.guest_key` 记录游客会话标识（迁移 `0004`）。

## 前台个性化外观（新增）
- **6 套前台主题皮肤**：星轨深蓝、樱花粉语、薄荷森野、赛博霓虹、落日暖阳、水墨宣纸（3 暗色 + 3 亮色），点击顶部「🎨 个性装扮」或首页快捷换肤胶囊实时切换；支持链接参数 `?theme=sakura` 分享指定皮肤。
- **丰富自定义项**：主题强调色覆盖、主题专属粒子画布（星辰/花瓣/萤火/霓虹雨/暖尘/墨点）或极光流光背景、背景网格开关、圆角风格（圆润/适中/硬朗）、卡片悬浮微动效开关。
- **我的专属铭牌**：自定义头像徽章、昵称与个性签名，实时同步到导航栏与首页铭牌卡。
- **视觉与交互升级**：六维属性专属配色与图标、时间轴卡片与分类图标徽章、按钮点击涟漪、岔路键盘快捷键（1~4 / A~D）、结局页礼花庆祝。
- 全部配置保存在浏览器 `localStorage`（键 `lr_ui_v1`），游客与登录用户均可免刷新使用。

## 我的人生我做主：岔路抉择机制

- **岔路内容库**：`game/data/choices.py` 内置 **32 个人生岔路**（22 个固定年龄关键节点 + 10 个按属性/资产条件触发的随机岔路），涵盖兴趣启蒙、校园冲突、中考志愿、青春告白、专业方向、毕业去向、买房婚姻、职业转型、健康管理、退休心愿等。
- **遇岔即停**：`step_life` 在每年事件结算后检查岔路，命中则将带快照的待选岔路写入 `LifeArchive.pending_choice`（迁移 `0005`）并暂停推进。「推进一年」「快进 5 年」遇到岔路即停下，页面上方出现金色高亮抉择卡片，也可通过 `archive.pending_choice` 随时继续。
- **放心凭心意选（数值收益隐藏）**：抉择选项卡片与历史抉择轨迹均不显示属性、资产增减与标签数值预览，避免玩家算计数值；部分高价值方向仍按智力或资金门槛条件解锁（如少儿编程需资金 ≥6000、出国留学需资产门槛）。`choose_life_option` 校验选项后在幕后照常结算属性/资产/标签效果、追加 `type='choice'`（标注「我的抉择」）轨迹并清空 `pending_choice`，标签与属性继续驱动后续事件和不同结局的判定。
- **影响后续与结局**：选项标签写入 `tags`，参与后续事件与结局条件匹配；未读全日制大学标签会跳过「大学毕业」里程碑；AI 人生总结优先引用你的抉择记录，相似动漫角色匹配也基于包含抉择经历的事件日志。
- **一键走完**：仍支持一键结算——由 `_auto_pick_option` 按当前优势属性自动完成剩余岔路抉择后走到结局。

## AI 人生总结配置

默认使用内置**本地文本生成引擎**，离线即可根据属性轨迹与关键事件生成个性化总结 / 墓志铭。

### 玩家自助接入 DeepSeek（推荐，主界面直接填 Key）
首页新增「DeepSeek 大模型对接」面板：玩家粘贴自己的 DeepSeek API Key，可选 `deepseek-chat`（V3）或 `deepseek-reasoner`（R1），并提供 5 种文风（温柔传记 / 犀利吐槽 / 武侠评书 / 史记列传 / 赛博档案）与「测试连接」按钮。
- **隐私与存储**：Key 仅保存在玩家自己浏览器的 `localStorage` 与 Cookie（`lr_ai_cfg`）中，**不写入业务数据库**；服务端在结算或「重新生成总结」时从 Cookie/隐藏表单字段读取，通过 HTTPS 调用官方 `https://api.deepseek.com/chat/completions`（域名写死防 SSRF）。
- **可靠性**：请求超时、401 鉴权失败、402 欠费或 429 限流时自动降级本地引擎，并在页面明确提示具体原因。

### 服务器环境变量方式（可选）
如需在服务端统一配置 OpenAI 兼容接口，设置环境变量后重启服务：

```bash
export LIFE_AI_API_KEY="sk-..."
export LIFE_AI_BASE_URL="https://api.deepseek.com/v1"
export LIFE_AI_MODEL="deepseek-chat"
```

玩家侧配置的 DeepSeek 优先级高于服务端环境变量；两者都失败时自动降级到本地引擎，不影响结局结算。

## 与你人生经历相似的名人（二次元角色）

结局页的 AI 人生总结区会自动附加一块「与你人生经历相似的名人」卡片，人物池共 **62 位动漫番剧角色、覆盖 34 部作品**（全部为二次元角色，无现实人物）。匹配由 `game/anime_match.py` 完成，综合三层信号：

1. **结局亲和**：`ENDING_AFFINITY` 将 42 个结局映射到气质最贴合的角色；
2. **经历关键词**：按关键词区分度加权，从真实事件日志中挑选证据并生成引用具体年龄与事件标题的相似理由；
3. **属性与阶段画像**：六维属性点积 + 资产/寿命阶段修正，并为备选角色优先选取不同番剧。

结果随结算写入 `LifeArchive.anime_match`，点击「重新生成总结」会同步刷新；无需配置 API Key 即可使用。

## 内容规模

| 内容 | 数量 | 说明 |
|---|---|---|
| 天赋 | 14 | 开局任选 3 项 |
| 属性 | 6 | 颜值 / 智力 / 体质 / 家境 / 快乐 / 运气，分配 20 点 |
| 事件 | 152 | 含 10 条固定年龄里程碑、条件奇遇、4 条致命事件 |
| 人生岔路 | 32 | 22 个固定年龄节点 + 10 个条件随机岔路，全部由玩家做选择 |
| 结局 | 79 | 普通 33 / 稀有 32 / 隐藏 14（支持抉择文案关键词、多标签组合判定，经 1000 局模拟校准优先级） |

## 功能与共同要求对照

| 要求 | 实现位置 |
|---|---|
| 开局系统（天赋 + 属性点） | `game/forms.py`、`game/engine.py:create_life`、`templates/game/start.html` |
| 人生推进（逐年、随机事件） | `game/engine.py:step_life`、`game/data/events.py` |
| 人生岔路自主抉择（暂停/选项门槛/抉择轨迹） | `game/data/choices.py`、`game/engine.py:choose_life_option`、`game/views.py:choose_view`、`templates/game/play.html` |
| 结局系统（属性/事件判定，含隐藏） | `game/engine.py:determine_ending`、`game/data/endings.py` |
| 图鉴与多周目存档 | `game/views.py:codex/archives`、`game/models.py` |
| 游客模式 + 上榜时登录/注册自动弹窗认领 | `game/views.py:_claim_guest_archives / _accessible_archive`、`templates/game/base.html` 登录弹窗 |
| 排行榜（最长寿/最富有/收集度） | `game/views.py:leaderboard`（公开可浏览，仅统计已认领且 `is_public=True` 的成绩） |
| AI 人生总结（必做） | `game/ai_summary.py`、`game/anime_match.py`（相似动漫角色） |
| 与你人生经历相似的名人 | `game/anime_match.py`、`templates/game/result.html` |
| 后台管理 + 后台换肤 | `game/admin.py`、`config/settings.py`、`game/middleware.py` |
| 列表分页筛选（翻页条件不丢） | `game/templatetags/game_tags.py:page_url` |
| 页面美化 | `game/static/game/style.css`、`game/static/game/app.js` |
| 删除等危险操作 POST + 确认 | `game/views.py:archive_delete`（`@require_POST` + 确认勾选 + JS 二次确认） |

## 测试

```bash
python manage.py test game -v 1
```

## 部署为独立在线网站

项目已内置生产部署配置，可直接托管为独立在线站点：

- **启动脚本 `start.sh`**：依次执行数据库迁移、导入内容库、导入演示账号展示存档、收集静态文件，再用 Gunicorn 监听 `0.0.0.0:$PORT`（未安装 Gunicorn 时自动降级为 `runserver`）。
- **静态文件**：使用 Whitenoise 在应用进程内托管，无需额外配置 Nginx。
- **Render 一键部署**：`render.yaml`（Blueprint）或 `Procfile`，在 Render 控制台选择 New → Blueprint 并指向本仓库即可；免费套餐磁盘为临时盘，重新部署会重置为初始演示数据，长期保存请挂载持久磁盘或改用 PostgreSQL。
- **Railway 部署**：`railway.json` 已指定 RAILPACK 构建与 `sh start.sh` 启动命令，`.python-version` 固定 Python 3.12。当前 Railway 服务已挂载 0.5 GB 持久卷到 `/data` 并设置 `DJANGO_DB_PATH=/data/db.sqlite3`，SQLite 存档在重启、休眠唤醒和重新部署后都会保留。推送新提交后如未自动部署，在项目目录执行 `railway up` 即可。
- **环境变量**：
  - `DJANGO_DEBUG`：生产环境设为 `0`
  - `DJANGO_SECRET_KEY`：生产环境务必改为随机长字符串
  - `DJANGO_ALLOWED_HOSTS`：允许访问的域名，逗号分隔（非 DEBUG 时默认 `*`）
  - `DJANGO_CSRF_TRUSTED_ORIGINS`：额外可信来源（默认已包含本地地址与 `*.workbuddy.host` / `*.workbuddy.link` / `*.onrender.com` / `*.up.railway.app` 等托管域名）
  - `DJANGO_DB_PATH`：SQLite 数据库路径，默认项目根目录 `db.sqlite3`；挂载持久卷时设为 `/data/db.sqlite3`
  - 可选大模型：`LIFE_AI_API_KEY`、`LIFE_AI_BASE_URL`、`LIFE_AI_MODEL`
- **演示账号**：`demo` / `DemoPass123!`（内置林星河、苏晚、林见深等 4 局展示存档，初始排行榜与图鉴即可浏览）。
- **线上地址**：
  - 最短好记入口（自动跳转直达游戏）：<https://veryliang0.github.io>
  - Railway 短域名（公开直链，无需分享码）：<https://life-restart.up.railway.app>
  - 平台托管预览（需带分享码）：<https://life-restart-36719.app.workbuddy.host/?sharecode=FOSGXW7ATX>
- **GitHub 仓库**：<https://github.com/VeryLiang0/life-restart>
- **克隆后本地启动**：

```bash
git clone https://github.com/VeryLiang0/life-restart.git
cd life-restart
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_content
python manage.py seed_demo
python manage.py runserver
```

### 本地生产模式试跑

```bash
DJANGO_DEBUG=0 DJANGO_ALLOWED_HOSTS='*' sh start.sh
```

Windows 下可用 Git Bash 执行以上命令；也可以逐条执行对应的管理命令演示生产模式。

## 目录结构

```
life_restart/
├── config/                # Django 配置（settings / urls / wsgi / asgi）
├── game/
│   ├── data/              # 天赋、事件、结局、人生岔路内容库
│   ├── fixtures/          # 演示账号与展示存档 fixture
│   ├── management/commands/  # seed_content / seed_demo
│   ├── migrations/        # 含内容库数据迁移
│   ├── static/game/       # style.css（6 套主题）与 app.js（个性化系统）
│   ├── templates/game/    # 首页、开局、推进、结算、图鉴、存档、榜单、登录/注册
│   ├── engine.py          # 人生推进、岔路暂停与结算、结局判定
│   ├── anime_match.py     # 62 位动漫角色相似度匹配
│   ├── ai_summary.py      # AI 人生总结（大模型 + 本地降级引擎）
│   └── tests.py           # 14 项自动化测试
├── templates/admin/       # simpleui 后台基础模板
├── start.sh               # 生产启动脚本
├── render.yaml / railway.json / Procfile / .python-version  # 云托管部署配置
└── requirements.txt
```
