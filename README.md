# Skill Browser · 技能速览

[简体中文](#简体中文) · [English](#english)

**Every AI skill on your computer, one drag away from the chat.**
A small Windows window that lists all your Claude Code / Codex agent skills (`SKILL.md` folders), sorted by what they do — drag one into your AI chat box and the AI uses it.

![Skill Browser](docs/screenshot.png)

---

## 简体中文

**把电脑里所有 AI 技能摆在手边，想用哪个，拖进对话框就行。**

用 Claude Code、Codex 这类 AI 做视频、做设计时，技能（skill）越装越多，几百个英文名字根本记不住，想用哪个还得去翻文件夹。技能速览是一个停靠在屏幕右侧的小窗口：自动读取电脑里的技能，按功能分好类，每个配一句中文说明，还能看动效样片。想用哪个，按住拖进 AI 对话框就行。

### 功能
- **一眼看全**：自动扫描技能目录（可设置多个），按“做视频 / 绘画 / 设计 / 其他”等分组；小分类可折叠，顶部分组可拖拽排序，支持搜索。
- **一句中文说明**：每个技能配一句简短说明；点开看完整说明和所在位置。
- **动效样片**：有样片的技能卡片带橙色“▶ 样片”标记，点开自动循环播放。
- **拖进对话框**：按住卡片拖进 AI 对话框，插入 `【技能:名字】` 短标记（可切换成“带说明”格式）。
- **本次清单**：点卡片右上角 + 收集多个技能，用“⇢ 拖全部”一次拖进去。
- **已用勾选**：卡片右下角打勾，记录这个工程用了哪些技能；顶部“✓ 已用”一键筛出。
- **AI 视频工具（非技能）**：在设置里把 ComfyUI、three.js 这类程序或源码文件夹加进来，并标注能搭配哪些技能。
- **自动归类**：新技能按关键词自动放进最相近的分类；中文说明可以一键交给你的 AI 补。
- **右键菜单**：查看详情、复制拖入文字、加入清单、标记已用、**改分类 / 说明**、打开所在文件夹、隐藏（可在设置里恢复）、删除。
  - 删除普通技能文件夹：移到回收站，可还原。
  - 删除“链接”技能：可选“只删除链接”（推荐，真正的文件夹保留）或“连同真正的文件夹一起删除”（真正的文件夹进回收站）。
  - 删除工具：只从列表移除，不动电脑上的文件。
- **简体中文 / English** 界面切换。
- **只在点“⟳ 刷新技能”时才重新扫描**；只在本机运行，不联网、不上传。

### 1.1 更新
- **多图预览**：绘画类技能的“预览样片”改为“预览图片”，一个技能有多少种风格就能放多少张样图。左右翻页（也可按 ← →）、缩略图、点击看大图，每张带风格名称和画风介绍。
- 新增 **“绘画”** 大分类（AI 生图与提示词、二次元作画与插画）。
- 样图放在 `samples\技能名\`，可选 `captions.json` 写风格名和画风介绍，做法见 `AGENTS.md` 任务 C。仓库不附带第三方技能的样图。

![多图预览](docs/gallery.png)

### 安装与打开
1. 安装 **Python 3**（[python.org](https://www.python.org/downloads/)，安装时勾选 **Add python.exe to PATH**）。
2. 下载本仓库（绿色 **Code → Download ZIP**），解压到任意文件夹。
3. 双击 **`start.bat`** 打开。想要桌面图标，双击 **`create-shortcut.bat`**。
4. 第一次打开后点右上角 **⚙**，确认或选择你的技能文件夹（默认会自动找 `C:\Users\你的用户名\.claude\skills`、`.codex\skills`、`.agents\skills`）。
5. **分类**：程序会把你的技能自动归进“做视频 / 绘画 / 设计 / 其他”等分类。作者已整理过的技能自带中文说明，其余新技能先按关键词放进最相近的分类，卡片上标着“自动归类”。首次安装后，以及以后扫描到新技能时，窗口顶部会提示“有 N 个技能还没有中文说明”。点 **复制给 AI 的整理指令**，粘贴给你的 AI，它会按 `AGENTS.md` 补上中文说明并确认分类。单个技能也可以**右键 → 改分类 / 说明…**手动调整。

需要 Windows 10/11，以及 Edge 或 Chrome（都没有时用默认浏览器打开）。

### 拖进对话框
- Claude 桌面版、Codex：直接拖进输入框。
- Antigravity / VS Code 一类编辑器：拖的时候按住 **Shift** 再松手；或者在卡片上**右键 → 复制拖入文字**，再到对话框 Ctrl+V。

### 交给你自己的 AI，想怎么改就怎么改
整个程序只有几个文件（`index.html` 界面、`server.py` 本地小服务、`build.py` 扫描、`catalog.json` 分类和中文说明），很适合直接交给你的 AI 改。把这个文件夹交给 Claude Code、Codex 等，然后说，例如：
- “给技能速览加一个 ⭐ 收藏分组，卡片可以一键收藏。”
- “按 AGENTS.md，把我新装的技能补上中文说明和分类。”
- “把界面改成深色主题。”

### 没有样片？让 AI 现做一段
样片就是放在 `samples` 文件夹里的 `技能名.mp4`（或 `.webm` / `.gif` / `.png`）。没有样片的技能，可以让你的 AI 用这个技能做一段 3–5 秒的示范动画，导出成 `samples/技能名.mp4`，然后在窗口里点“⟳ 刷新技能”，卡片就会出现“▶ 样片”。HyperFrames 模板类技能也可以用 `make-samples.ps1` 自动渲染。

### 常见问题
- **双击 start.bat 没反应**：公司电脑可能禁止运行 PowerShell 脚本。可以在终端里运行 `python server.py`，再用浏览器打开 `http://127.0.0.1:17654/`。
- **提示需要 Python**：按上面第 1 步安装，并确认勾选了 Add to PATH。
- **开着代理（Clash 等）**：不影响，本机请求不会走代理。
- **端口被占用 / 想同时开两份**：会自动换到下一个空闲端口（17654–17673）。
- **窗口顶部出现红条“后台服务已停止”**：窗口闲置太久，关掉窗口重新打开即可。
- **技能没出现 / 不全**（比如装在 Claude 插件里、藏得比较深）：在 ⚙ 里把“扫描深度”调成“往下 3 层”或“往下 6 层”，再点“保存并刷新”。也可以把这个文件夹交给你的 AI，说“按 AGENTS.md 帮我找全技能目录”，它会搜索所有 `SKILL.md`，把技能目录写进 `settings.json`。
- **没有中文说明、说明读不出来**：内置的分类和中文说明来自作者自己的技能，其他技能会出现在“新技能·待整理”。把文件夹交给你的 AI，说“按 AGENTS.md 帮我把待整理的技能补上中文说明和分类”。它会读每个技能的 `SKILL.md`，写进你自己的 `catalog.local.json`，以后更新程序也不会被覆盖。

### 隐私与安全
- 只在本机运行，不联网、不上传任何东西。
- 后台小服务只监听 `127.0.0.1`，每次启动生成随机口令，并拒绝来自其他网页的请求。
- 你的设置保存在本机：`settings.json`（技能目录）、`tools.json`（工具）、`data.json`（扫描结果）、`removed-links.json`（删除过的链接记录）、`catalog.local.json`（你自己补充的说明）、`ui-state.json`（窗口状态：清单、勾选、顺序、语言等，换端口也不丢），都不在仓库里。

---

## English

**Every AI skill on your computer, one drag away from the chat.**

When you make videos or designs with AI agents such as Claude Code or Codex, skills pile up — hundreds of names you can't remember, buried in folders. Skill Browser is a small window docked on the right of your screen: it reads all your skills, groups them by what they do, shows a one-line description and sample clips, and lets you **drag a skill straight into the AI chat box**.

### Features
- **See everything**: scans your skill folders (several allowed) and groups them; collapsible categories, drag-to-reorder groups, search.
- **One-line descriptions**; open a skill for its full description and location.
- **Sample clips**: cards with a sample show an orange "▶ Sample" tag and play it on open.
- **Drag into the chat**: drops a short `[Skill: name]` tag (or a detailed form).
- **List**: click + on cards to collect several, then "⇢ Drag all" at once.
- **Used ticks**: mark which skills a project used; "✓ Used" filters them.
- **AI video tools (not skills)**: add programs or source folders such as ComfyUI or three.js in Settings, with the skills that pair with each.
- **Auto categories**: new skills are filed by keywords into the closest category; hand the Chinese descriptions to your AI with one click.
- **Right-click menu**: details, copy drop text, add to list, mark used, **change category / description**, show in folder, hide (restore in Settings), delete.
  - Plain skill folders go to the Recycle Bin.
  - Linked skills: delete the link only (recommended) or the link and the real folder (Recycle Bin).
  - Tools are only removed from the list, never deleted from disk.
- **简体中文 / English** UI.
- Rescans only when you click **⟳ Refresh**; runs locally, nothing is uploaded.

### New in 1.1
- **Picture galleries**: drawing skills show preview pictures instead of a clip — one per style, with arrows (or ← →), thumbnails, style names and notes, and a full-window view.
- New **Drawing & Image Gen** group.
- Put pictures in `samples\<skill-name>\` (optional `captions.json`); see task C in `AGENTS.md`. Pictures of third-party skills are not shipped.

### Install & open
1. Install **Python 3** from [python.org](https://www.python.org/downloads/) and tick **Add python.exe to PATH**.
2. Download this repository (**Code → Download ZIP**) and unzip it anywhere.
3. Double-click **`start.bat`**. For a desktop icon, double-click **`create-shortcut.bat`**.
4. On first run click **⚙** and check your skill folder(s). By default it looks in `C:\Users\<you>\.claude\skills`, `.codex\skills` and `.agents\skills`.
5. **Categories**: skills the author already sorted come with categories and Chinese descriptions; any other skill is filed into the closest category by keywords (marked "auto"). After the first install — and whenever new skills are found — a bar at the top says how many skills still lack a Chinese description; click **Copy the instruction for your AI** and paste it to your AI, which fills them in following `AGENTS.md`. You can also **right-click a skill → Change category / description…**.

Needs Windows 10/11 and Edge or Chrome (otherwise your default browser is used).

### Dragging into chat apps
- Claude desktop, Codex: drag into the input box.
- Antigravity / VS Code-based editors: hold **Shift** before releasing, or **right-click → Copy drop text** and press Ctrl+V in the chat.

### Hand it to your own AI and change anything
The whole app is a handful of files (`index.html` UI, `server.py` local helper, `build.py` scanner, `catalog.json` categories and descriptions). Give the folder to Claude Code, Codex or another agent and ask, for example:
- "Add a ⭐ Favourites group with one-click starring."
- "Follow AGENTS.md and write descriptions and categories for my new skills."
- "Give it a dark theme."

### No sample? Let your AI make one
A sample is just `samples/<skill-name>.mp4` (or `.webm` / `.gif` / `.png`). Ask your AI to make a 3–5 second demo with that skill and export it there, then click ⟳ Refresh. HyperFrames block skills can also be rendered with `make-samples.ps1`.

### Troubleshooting
- **start.bat does nothing**: your PC may block PowerShell scripts. Run `python server.py` in a terminal and open `http://127.0.0.1:17654/`.
- **"Python 3 is required"**: install it as in step 1 with Add to PATH ticked.
- **Using a proxy (Clash etc.)**: fine — local requests bypass it.
- **Port busy / two copies**: it moves to the next free port (17654–17673) automatically.
- **Red bar "background helper has stopped"**: the window sat idle too long; close and reopen it.
- **Skills missing** (e.g. deep inside Claude plugins): in ⚙ set "Scan depth" to 3 or 6 levels and Save & refresh. Or give this folder to your AI and say "follow AGENTS.md to find all my skill folders" — it searches for every `SKILL.md` and writes the folders into `settings.json`.
- **No description / unreadable description**: built-in categories cover the author's own skills; others appear under "New · unsorted". Ask your AI to "follow AGENTS.md and write descriptions and categories for the unsorted skills" — it writes them into your own `catalog.local.json`, which updates never overwrite.

### Privacy & security
- Runs only on your machine; nothing is uploaded.
- The helper listens on `127.0.0.1` only, uses a fresh random token per session and refuses requests from other web pages.
- Your settings stay local: `settings.json`, `tools.json`, `data.json`, `removed-links.json`, `catalog.local.json`, `ui-state.json` (window state, kept across port changes) — none of them are in the repository.

---

## License
MIT — see [LICENSE](LICENSE). Sample clips are rendered from HyperFrames blocks (Apache-2.0); see [NOTICE.md](NOTICE.md).
