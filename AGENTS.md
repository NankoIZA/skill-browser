# AGENTS.md — 给 AI 助手的说明 / Notes for AI agents

这是「技能速览 Skill Browser」：一个本地小窗口，列出电脑上的 AI 技能（带 `SKILL.md` 的文件夹）。用户把这个文件夹交给你时，通常想让你做下面几件事之一。**只改这里列出的本地文件，不要修改任何技能文件夹本身。**

## 文件
- `index.html` 界面；`server.py` 本地小服务；`build.py` 扫描技能并生成 `data.json`。
- `catalog.json`：随程序发布的分类和中文一句话说明（会被更新覆盖，**不要改它**）。
- `catalog.local.json`：用户自己的补充分类和说明（不会被更新覆盖，**你写这个**）。格式和 `catalog.json` 一样。
- `settings.json`：技能目录列表和扫描深度 `{"skillDirs": ["...", "..."], "scanDepth": 1}`（深度 1–6，默认 1 = 只看下一层）。
- `ui-state.json`：窗口状态（清单、已用、折叠、隐藏、顺序、语言），由程序自己维护，不要手改。
- `data.json`：扫描结果（只读参考，点“⟳ 刷新技能”或运行 `python build.py` 会重新生成）。
- 所有 JSON 用 UTF-8 无 BOM 保存；写完用 `python -c "import json;json.load(open('文件',encoding='utf-8'))"` 校验。

## 任务 A：找全技能目录（技能显示不全时）
1. 在用户目录里搜索所有 `SKILL.md`，重点看 `%USERPROFILE%\.claude`（包括 `plugins\**\skills\`）、`.codex`、`.agents`、`.gemini`，以及用户提到的其他位置；跳过 `node_modules`、`.git`。
2. 每个 `SKILL.md` 所在文件夹是一个技能；把这些技能文件夹的**上一级目录**去重后写进 `settings.json` 的 `skillDirs`（常用的放前面，同名技能以靠前的目录为准）。如果只想填一个总目录（比如 `.claude\plugins`），可以同时把 `"scanDepth"` 设为 3 或 6，程序会往下多找几层（也可以在窗口 ⚙ 设置里选“扫描深度”）。
3. 运行 `python build.py`，告诉用户找到了多少个技能，并提醒在窗口里点“⟳ 刷新技能”。

## 任务 B：补中文说明和分类（首次安装后做一次；以后窗口提示“有 N 个技能还没有中文说明”时再做）
程序会先按关键词把新技能放进最相近的分类（`data.json` 里这些技能带 `"auto": true`，`zh` 为空），你负责写中文说明并确认分类是否合适。
1. 打开 `data.json`，找出所有 `zh` 为空的技能（包括 `"auto": true` 的和“新技能·待整理”里的），以及 `en` 说明为空或明显读错的技能。
2. 逐个读它的 `SKILL.md`，写一句**中文说明（不超过 30 个字，说清楚它能做什么）**。
3. 写进 `catalog.local.json`：尽量放进 `catalog.json` 里已有的分组和分类（`group`/`cat` 名称写得一模一样就会合并）；没有合适的就新建分类，并填好英文名 `group_en` / `cat_en`。格式：
   ```json
   {"groups": [
     {"group": "做视频", "group_en": "Video", "categories": [
       {"cat": "文字动效与字幕", "cat_en": "Kinetic type & captions", "items": [
         ["skill-name", "一句中文说明"]
       ]}
     ]}
   ]}
   ```
4. 运行 `python build.py` 确认“待整理”里的技能都归好类了，提醒用户点“⟳ 刷新技能”。

## 任务 C：做样片
样片是 `samples\技能名.mp4`（或 `.webm` / `.gif` / `.png`）：960×540、3–6 秒、无声音、不超过 2MB。用这个技能本身做一段最能体现效果的示范；没有画面的技能做一张带小动效的说明卡。HyperFrames 片头模板类技能可以用 `make-samples.ps1`。做完提醒用户点“⟳ 刷新技能”。

**多图（绘画、生图类技能）**：放进 `samples\技能名\`，一种风格一张，`01-名称.jpg` 这样编号（文件名只用英文、数字、`-`、`_`、`.`），长边不超过 1280px。可选 `captions.json`：`{"01-ink.jpg": ["水墨", "Ink", "一两句画风介绍", "Short style note"]}`，后两项可省略。有这个文件夹时，详情里显示图片而不是样片。

## 任务 D：加功能或改界面
可以直接改 `index.html` / `server.py` / `build.py`。注意：
- `launch.ps1`、`*.bat` 保持纯英文字符（Windows PowerShell 5.1 读不带 BOM 的中文会出错）。
- 不要削弱 `server.py` 的安全检查（每次启动的随机口令、Host/Origin 检查、只开放程序自己的文件）。
- 改完运行一遍，确认窗口能打开、能刷新。

---
English summary: edit only `settings.json` (skill folders), `catalog.local.json` (your categories/descriptions — never edit the shipped `catalog.json`), `samples\` (clips) or the app code; never touch skill folders. Find all `SKILL.md` (incl. `.claude\plugins\**\skills`), put their parent folders into `settings.json`; for skills under "新技能·待整理" read `SKILL.md` and add a ≤30-character Chinese one-liner to `catalog.local.json`; then run `python build.py`.
