# 拼音小练 · 一年级拼音全量巩固（NAS 自建版）

跑在家用 NAS 上的小网页应用，给一年级孩子巩固**全部拼音**：23 个声母、24 个韵母、16 个整体认读音节，再加 130 个拼读词。孩子读一题，家长点一下「秒答 / 想一会 / 错」，应用自动朗读正确读音并记录结果；统计页能看每日秒答率、全部拼音掌握图、重点项过关状态、热力图和错题，还能导出 CSV。

## 24 天安排

| 天 | 内容 | 题数 |
|---|---|---|
| 1 | 基线测试：24 个韵母 + 16 个整体认读音节 | 40（可分两次做） |
| 2–23 | 混合练习，每天固定配比（见下） | 18 |
| 24 | 后测：与基线同题同序，直接对比 | 40 |

每天 18 题的配比：

- 1 个重点韵母（ie / üe / er 轮转）
- 2 个重点整体认读音节（ye / yue / yuan / yin / yun / ying 轮转）
- 3 个韵母 + 3 个声母 + 2 个整体认读音节（按顺序轮转，22 天内每个约出现 3 次）
- 3 个重点词 + 4 个其他拼读词

设计思路：整体认读音节是对应韵母的「独立形态」（ie→ye、üe→yue、üan→yuan、in→yin、ün→yun、ing→ying），所以重点项每天和它们的词一起出现、成对练；其他拼音按顺序轮转保证全覆盖。

## 部署（Docker）

### 方式一：从 GitHub 拉取（推荐）

```bash
# NAS 上，选一个目录
git clone https://github.com/<你的账号>/pinyin-practice.git
cd pinyin-practice
docker compose up -d --build
```

以后更新：

```bash
cd pinyin-practice && git pull && docker compose up -d --build
```

- 公开仓库最省事。如果用私有仓库，NAS 上需要配置 deploy key（SSH）或访问 token。
- 更新代码不会动 `db/pinyin.db`，记录保留。

### 方式二：直接传 zip

解压到 NAS 任意目录，在该目录执行 `docker compose up -d --build`。

### 通用说明

- 首次构建会拉取 `python:3.12-slim` 并安装依赖，约 1–3 分钟；x86 / ARM 的 NAS 都可以。
- 飞牛 fnOS / 群晖也可以用 Docker 图形界面的「Compose / 项目」功能，选择 `docker-compose.yml` 所在目录。
- 改端口：编辑 `docker-compose.yml`，把 `"${PORT:-8000}:8000"` 前面那个 8000 改掉。
- 健康检查每 30 秒访问一次 `/api/plan`，容器状态显示 healthy 即正常。

## 日常使用

- 打开 `http://<NAS 的 IP>:8000`，自动定位到第一个没练完的天；顶部 1–24 可以手动切换。
- 孩子读完一题，你点一下：**秒答**（不用想就读对）/ **想一会**（犹豫或提示后读对）/ **错**。
- 点完会朗读正确读音，1.5 秒后自动下一题；点一下题卡可以立即跳过。
- 题卡右上角「🔊 听一听」可以先听示范。
- 右上角两个开关：「汉字」显示/隐藏题卡上的汉字（默认隐藏，避免看字猜音）；「读音」开/关答完自动朗读。
- 当天做完出现小结页，错的题可以补一句「读成了什么」。
- 「再练一遍」会覆盖本题的最新结果，首次结果仍保留在统计里。
- iPad：Safari 打开后「分享 → 添加到主屏幕」，用起来就像一个独立 App。

### 关于朗读

- **有读音文件的拼音优先播放文件**（`db/audio/<拼音>.mp3`），没有的才用设备自带的中文语音。
- 设备语音是按「朗读用字」发音的，像 f d t n l r c、e ei er ong、ri ci 这些**没有一声常用字**的拼音，设备语音读出来声调会偏——所以基础拼音（63 个）都用读音文件，拼读词仍按汉字用设备语音读。
- 读音文件是真人录音（来源 du.hanyupinyin.cn，仅供个人学习），**不进 git**（`db/` 整体被忽略）。首次部署二选一：
  - 把 zip 里已经下载好的 `db/audio/` 目录一起传到 NAS；
  - 或容器启动后执行 `docker compose exec pinyin python tools/fetch_audio.py` 自动下载 63 条。
- 文件名 = 拼音，ü 写作 v（`üe` → `ve.mp3`），整体认读音节不带后缀（`ri.mp3`）。支持 mp3 / m4a / wav / ogg。想换成自己或老师录的音，同名文件放进 `db/audio/` 覆盖即可，刷新页面生效。
- 如果某个设备既没有读音文件也没有中文语音，题卡仍会显示「读作 xx」的文字，可以由家长示范。

## 数据

- 全部记录在 `./db/pinyin.db`，读音文件在 `./db/audio/`（都挂载到容器 `/data`，都不进 git）。备份就是备份这个 `db/` 目录。
- 统计页底部「导出 CSV」可以直接用 Excel 打开（带 BOM，中文不乱码）。
- 「清空全部记录」会删除所有结果，题库不受影响。

## 调整题库

`tools/build_items.py` 是题库生成器（24 天安排、词表、朗读用字都在里面）。改完后运行：

```bash
python tools/build_items.py     # 重新生成 data/items.json 与 data/plan.json
```

然后删掉 `db/pinyin.db` 再 `docker compose up -d --build`（会清空记录，先备份）。

`data/items.json` 只在数据库为空时导入。字段：`pinyin` 大字显示的拼音、`char` 汉字、`emoji` 提示图、`group` 统计分组、`kind` base（单独拼音）/ word（拼读词）、`speak` 朗读用字、`final` / `init` 词的韵母 / 声母。

## 不用 Docker，本地跑

```bash
pip install -r requirements.txt
python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

## 技术栈

FastAPI + SQLite（单文件后端 `app.py`），前端是一个自包含的 `static/index.html`（原生 JS，无外部依赖，断网也能用）。
