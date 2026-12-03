"""Scan skill folders, merge catalog.json (categories + Chinese one-liners) and write data.json for the window.
扫描技能目录，合并 catalog.json 的分类和中文说明，生成 data.json 供界面读取。

- Runs when you click Refresh in the window (and once on the very first start).
- Skill folders: set in the window (⚙ Settings), saved to settings.json (local, not shipped).
- Tools (non-skill programs / repos): added in ⚙ Settings, saved to tools.json (local, not shipped).
- Samples: put <skill-name>.mp4 / .webm / .gif / .png into the samples folder.
- Galleries: put several pictures into samples/<skill-name>/ (optional captions.json) to browse them one by one.
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(HERE, "settings.json")
TOOLS = os.path.join(HERE, "tools.json")
DATA = os.path.join(HERE, "data.json")
VERSION = "1.1"
GALLERY_EXT = (".png", ".jpg", ".jpeg", ".gif")
SAMPLE_EXT = (".mp4", ".webm", ".gif", ".png", ".jpg")
VIDEO_GROUP = "做视频"
TOOL_GROUP, TOOL_GROUP_EN = "AI 视频工具（非技能）", "AI video tools (not skills)"


def default_dirs():
    """No settings yet: use the usual Claude / Codex / agents skill folders that exist."""
    home = os.path.expanduser("~")
    cands = [os.path.join(home, ".claude", "skills"),
             os.path.join(home, ".codex", "skills"),
             os.path.join(home, ".agents", "skills")]
    return [d for d in cands if os.path.isdir(d)] or [cands[0]]


def _read_json(p, default):
    try:
        with open(p, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _write_json(p, obj):
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


MAX_DEPTH = 6


def load_settings():
    s = _read_json(SETTINGS, {})
    if not isinstance(s, dict):
        s = {}
    dirs = [d for d in s.get("skillDirs", []) if isinstance(d, str) and d.strip()]
    try:
        depth = max(1, min(MAX_DEPTH, int(s.get("scanDepth", 1))))
    except (TypeError, ValueError):
        depth = 1
    return {"skillDirs": dirs or default_dirs(), "scanDepth": depth}


def save_settings(s):
    cur = _read_json(SETTINGS, {})
    cur = cur if isinstance(cur, dict) else {}
    cur.update({k: v for k, v in s.items() if k in ("skillDirs", "scanDepth")})
    _write_json(SETTINGS, cur)


SKIP_DIRS = {"node_modules", "__pycache__", "venv", ".venv", "dist", "build"}


def walk_skills(root, depth):
    """Yield skill folders (folders containing SKILL.md) under root, at most `depth` levels down.
    depth 1 = only the direct sub-folders (the usual layout). A skill folder is not searched further."""
    seen = set()
    level = [root]
    for _ in range(depth):
        nxt = []
        for parent in level:
            try:
                names = sorted(os.listdir(parent), key=str.lower)
            except OSError:
                continue
            for n in names:
                d = os.path.join(parent, n)
                if n.startswith(".") or n in SKIP_DIRS or not os.path.isdir(d):
                    continue
                real = os.path.normcase(os.path.realpath(d))
                if real in seen:  # links pointing back up / twice to the same place
                    continue
                seen.add(real)
                if os.path.isfile(os.path.join(d, "SKILL.md")):
                    yield d
                else:
                    nxt.append(d)
        level = nxt


def load_tools():
    """Flat list of tools. Also accepts the older {categories:[{cat, items}]} layout."""
    t = _read_json(TOOLS, {})
    if not isinstance(t, dict):
        return []
    if "items" in t:
        return [x for x in t["items"] if isinstance(x, dict)]
    out = []
    for c in t.get("categories", []):
        for x in c.get("items", []):
            out.append({**x, "cat": c.get("cat", ""), "cat_en": c.get("cat_en", "")})
    return out


def save_tools(items):
    _write_json(TOOLS, {"items": items})


def _read_text(p):
    raw = open(p, "rb").read()
    for enc in ("utf-8-sig", "utf-16", "gbk"):
        if enc == "utf-16" and not raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
            continue
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", errors="replace")


def _yaml_value(lines, i, first):
    """Read the value of a top-level YAML key that starts on line i (first = text after 'key:').
    Handles plain, 'single', "double" quoted and |/> block scalars, including multi-line ones."""
    first = first.strip()
    if first[:1] in ("|", ">"):  # block scalar: following indented lines
        out = []
        for ln in lines[i + 1:]:
            if ln.strip() and not ln[:1].isspace():
                break
            out.append(ln.strip())
        return " ".join(x for x in out if x)
    if first[:1] in ('"', "'"):  # quoted, may span lines
        q = first[0]
        buf = first[1:]
        j = i
        while True:
            k = 0
            while True:  # find the closing quote (skip escaped ones)
                k = buf.find(q, k)
                if k < 0:
                    break
                if q == "'" and buf[k + 1:k + 2] == "'":
                    k += 2
                    continue
                if q == '"' and k > 0 and buf[k - 1] == "\\":
                    k += 1
                    continue
                break
            if k >= 0 or j + 1 >= len(lines):
                s = buf[:k] if k >= 0 else buf
                break
            j += 1
            buf += " " + lines[j].strip()
        if q == "'":
            return s.replace("''", "'")
        return s.replace('\\"', '"').replace("\\n", " ").replace("\\t", " ").replace("\\\\", "\\")
    out = [first]  # plain scalar, continuation lines are indented
    for ln in lines[i + 1:]:
        if not ln.strip() or not ln[:1].isspace():
            break
        out.append(ln.strip())
    return " ".join(x for x in out if x)


def read_desc(skill_dir):
    """Return the description from SKILL.md; None when there is no SKILL.md.
    Reads the front-matter `description` (any YAML scalar style, UTF-8/UTF-16/GBK files);
    without one, falls back to the first plain paragraph of the body."""
    p = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(p):
        return None
    try:
        t = _read_text(p).replace("\r\n", "\n").replace("\r", "\n").lstrip("﻿")
    except OSError:
        return None
    lines = t.split("\n")
    body_start = 0
    desc = ""
    if lines and lines[0].strip() == "---":
        end = next((k for k in range(1, len(lines)) if lines[k].strip() in ("---", "...")), None)
        fm = lines[1:end] if end else lines[1:]
        body_start = (end + 1) if end else len(lines)
        for i, ln in enumerate(fm):
            m = re.match(r"^description\s*:(.*)$", ln)
            if m:
                desc = _yaml_value(fm, i, m.group(1))
                break
    if not desc:
        body = "\n".join(lines[body_start:])
        para = next((x.strip() for x in re.split(r"\n\s*\n", body)
                     if x.strip() and not x.strip().startswith(("#", "```", "|", "<", "---", "!["))), "")
        desc = para
    # light markdown cleanup (keep underscores inside names such as skill_name)
    desc = desc.replace("`", "")
    desc = re.sub(r"\*\*(.+?)\*\*", r"\1", desc)
    desc = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", desc)
    return re.sub(r"\s+", " ", desc).strip()[:1200]


def merge_catalog(base, local):
    """catalog.local.json (personal, not shipped) wins: its skills move to its categories, new groups/categories are added."""
    if not isinstance(local, dict) or not local.get("groups"):
        return base
    groups = [{**g, "categories": [{**c, "items": list(c["items"])} for c in g["categories"]]} for g in base.get("groups", [])]
    local_names = {it[0] for g in local["groups"] for c in g.get("categories", []) for it in c.get("items", []) if it}
    for g in groups:  # drop overridden skills from the shipped catalog
        for c in g["categories"]:
            c["items"] = [it for it in c["items"] if it[0] not in local_names]
    for lg in local["groups"]:
        g = next((x for x in groups if x["group"] == lg.get("group")), None)
        if g is None:
            g = {"group": lg.get("group", "我的分类"), "group_en": lg.get("group_en", lg.get("group", "My groups")), "categories": []}
            groups.append(g)
        for lc in lg.get("categories", []):
            c = next((x for x in g["categories"] if x["cat"] == lc.get("cat")), None)
            if c is None:
                c = {"cat": lc.get("cat", "我的技能"), "cat_en": lc.get("cat_en", lc.get("cat", "My skills")), "items": []}
                g["categories"].append(c)
            c["items"].extend([list(it[:2]) for it in lc.get("items", []) if it and len(it) >= 2])
    return {"groups": groups}


# Keyword rules for filing new skills: (group, category, weight, keywords). Matched on the skill name + English description.
AUTO_RULES = [
    ("做视频", "片头标题模板（HyperFrames 现成块）", 3, ["title card", "headline", "logo reveal", "logo sting", "hyperframes block", "intro title", "opener"]),
    ("做视频", "Remotion 工具", 3, ["remotion"]),
    ("做视频", "HyperFrames 工具", 3, ["hyperframes"]),
    ("做视频", "文字动效与字幕", 2, ["caption", "subtitle", "kinetic typography", "kinetic type", "lyric", "text animation", "karaoke"]),
    ("做视频", "音效、配音与素材", 2, ["sound effect", "sfx", "audio", "voiceover", "voice-over", "voice", "music", "tts", "narration", "bgm", "stock footage", "b-roll"]),
    ("做视频", "转场与镜头运动", 2, ["transition", "camera move", "camera", "zoom", "pan ", "keyframe", "seam", "cut "]),
    ("做视频", "动画手感与原理", 2, ["animation", "animate", "motion", "easing", "spring", "gsap", "lottie", "framer motion"]),
    ("做视频", "成片流程（从需求到出片）", 1, ["video", "explainer", "promo", "reel", "short-form", "film", "storyboard", "youtube", "tiktok", "render", "slideshow", "trailer"]),
    ("绘画", "AI 生图与提示词", 3, ["image generation", "generate image", "gpt image", "gpt-image", "text-to-image", "imagegen", "img2img"]),
    ("绘画", "二次元作画与插画", 3, ["anime", "manga", "illustration", "drawing"]),
    ("设计", "视觉设计", 2, ["color", "colour", "palette", "typography", "font", "layout", "grid", "spacing", "icon", "visual", "brand", "theme", "dark mode", "landing page", "website design"]),
    ("设计", "交互设计", 2, ["interaction", "form", "navigation", "gesture", "onboarding", "loading state", "feedback", "component", "button", "modal", "ux", "ui "]),
    ("设计", "用户研究", 2, ["user research", "interview", "persona", "survey", "usability", "journey map", "a/b", "experiment"]),
    ("设计", "设计评审与审计", 2, ["critique", "audit", "heuristic", "accessibility", "wcag", "design review"]),
    ("设计", "设计策略与协作", 1, ["design system", "stakeholder", "design brief", "strategy", "roadmap", "workshop"]),
    ("其他", "编程开发", 1, ["code", "coding", "test", "bug", "debug", "refactor", "git", "api", "typescript", "javascript", "python", "deploy", "commit", "lint", "repository", "database", "sql"]),
    ("其他", "写作、思考与规划", 1, ["write", "writing", "plan", "research", "spec", "document", "summar", "notes", "brainstorm", "essay", "article"]),
    ("其他", "AI 协作", 1, ["agent", "subagent", "handoff", "skill", "mcp", "prompt", "claude", "codex"]),
]
FALLBACK = ("其他", "AI 协作")


def auto_category(name, desc, groups):
    """Return the category dict (inside `groups`) that best fits a new skill, by weighted keyword hits."""
    text = " " + (name.replace("-", " ").replace("_", " ") + " " + (desc or "")).lower() + " "
    best, best_score = None, 0
    for g, c, w, words in AUTO_RULES:
        score = sum(w * (2 if k in name.lower() else 1) for k in words if k in text)
        if score > best_score:
            best, best_score = (g, c), score
    g_name, c_name = best or FALLBACK
    for g in groups:
        if g["group"] == g_name:
            for c in g["categories"]:
                if c["cat"] == c_name:
                    return c
    return None


def is_link(p):
    """Symlink or Windows junction (directory link)."""
    return os.path.islink(p) or (hasattr(os.path, "isjunction") and os.path.isjunction(p))


def find_sample(name):
    sd = os.path.join(HERE, "samples")
    for ext in SAMPLE_EXT:
        if os.path.isfile(os.path.join(sd, name + ext)):
            return "samples/" + name + ext
    return None


def find_gallery(name):
    """samples/<name>/*.png|jpg|gif, in file-name order. captions.json (optional):
    {"file.png": ["中文名", "English name", "中文介绍", "English description"]} (the last two may be left out)."""
    gd = os.path.join(HERE, "samples", name)
    if not re.fullmatch(r"\w[\w\-]*", name, re.A) or not os.path.isdir(gd):
        s = find_sample(name)  # a single picture is a gallery of one
        return [{"src": s, "zh": name, "en": name, "dzh": "", "den": ""}] if s and s.endswith((".png", ".jpg")) else []
    caps = _read_json(os.path.join(gd, "captions.json"), {})
    caps = caps if isinstance(caps, dict) else {}
    out = []
    for f in sorted(os.listdir(gd), key=str.lower):
        if not f.lower().endswith(GALLERY_EXT) or not re.fullmatch(r"\w[\w.\-]*", f, re.A):
            continue
        c = caps.get(f)
        c = [str(x) for x in c] if isinstance(c, list) and c else [str(c)] if isinstance(c, str) else []
        label = re.sub(r"^\d+[-_]", "", os.path.splitext(f)[0]).replace("-", " ").replace("_", " ")
        out.append({"src": f"samples/{name}/{f}", "zh": c[0] if c else label, "en": c[1] if len(c) > 1 else label,
                    "dzh": c[2] if len(c) > 2 else "", "den": c[3] if len(c) > 3 else ""})
    return out


def main():
    catalog = merge_catalog(_read_json(os.path.join(HERE, "catalog.json"), {"groups": []}),
                            _read_json(os.path.join(HERE, "catalog.local.json"), {"groups": []}))
    st = load_settings()
    dirs, depth = st["skillDirs"], st["scanDepth"]
    on_disk, missing = {}, []
    for root in dirs:
        if not os.path.isdir(root):
            missing.append(root)
            continue
        for d in walk_skills(root, depth):
            n = os.path.basename(d)
            if n in on_disk:
                continue  # same name twice: the upper folder (or the shallower one) wins
            desc = read_desc(d)
            if desc is None:  # not a skill (no SKILL.md)
                continue
            on_disk[n] = {"path": d, "en": desc, "link": os.path.realpath(d) if is_link(d) else None}
    on_disk = dict(sorted(on_disk.items(), key=lambda kv: kv[0].lower()))

    seen = set()
    groups = []
    for g in catalog.get("groups", []):  # keep empty categories for now: auto-classified skills may land in them
        cats = []
        for c in g["categories"]:
            items = []
            for name, zh in c["items"]:
                if name not in on_disk or name in seen:
                    continue
                seen.add(name)
                items.append({"name": name, "zh": zh, "en": on_disk[name]["en"],
                              "path": on_disk[name]["path"], "link": on_disk[name]["link"], "sample": find_sample(name),
                              "gallery": find_gallery(name)})
            cats.append({"cat": c["cat"], "cat_en": c.get("cat_en", c["cat"]), "items": items})
        groups.append({"group": g["group"], "group_en": g.get("group_en", g["group"]), "categories": cats})

    # New skills (not in any catalog): the program files them by keywords; the AI adds Chinese text later (AGENTS.md)
    auto = []
    for n in [x for x in on_disk if x not in seen]:
        dest = auto_category(n, on_disk[n]["en"], groups)
        if dest:
            dest["items"].append({"name": n, "zh": "", "en": on_disk[n]["en"], "path": on_disk[n]["path"],
                                  "link": on_disk[n]["link"], "sample": find_sample(n), "gallery": find_gallery(n), "auto": True})
            seen.add(n)
            auto.append(n)
    for g in groups:
        g["categories"] = [c for c in g["categories"] if c["items"]]
    groups = [g for g in groups if g["categories"]]

    # Tools group: tools whose folder exists, grouped by their category, placed after the video group
    tcats = {}
    for t in load_tools():
        if not t.get("name") or not os.path.isdir(t.get("path", "")):
            continue
        cat = t.get("cat") or "我的工具"
        c = tcats.setdefault(cat, {"cat": cat, "cat_en": t.get("cat_en") or ("My tools" if cat == "我的工具" else cat), "items": []})
        c["items"].append({"kind": "tool", "name": t["name"], "zh": t.get("zh", ""), "en": t.get("en", "") or t.get("zh", ""),
                           "path": t["path"], "sample": find_sample("tool-" + t["name"]),
                           "skills": [s for s in t.get("skills", []) if s in on_disk]})
    if tcats:
        at = next((i + 1 for i, g in enumerate(groups) if g["group"] == VIDEO_GROUP), len(groups))
        groups.insert(at, {"group": TOOL_GROUP, "group_en": TOOL_GROUP_EN, "kind": "tool", "categories": list(tcats.values())})

    new = [n for n in on_disk if n not in seen]
    if new:
        groups.insert(0, {"group": "新技能·待整理", "group_en": "New · unsorted", "categories": [{
            "cat": "还没分类和翻译", "cat_en": "Not categorised yet", "items": [
                {"name": n, "zh": "", "en": on_disk[n]["en"], "path": on_disk[n]["path"], "link": on_disk[n]["link"],
                 "sample": find_sample(n), "gallery": find_gallery(n)} for n in new]}]})

    no_zh = sum(1 for g in groups if g.get("kind") != "tool" for c in g["categories"] for it in c["items"] if not it.get("zh"))
    _write_json(DATA, {"total": len(on_disk), "dirs": dirs, "missing": missing, "groups": groups,
                       "appDir": HERE, "version": VERSION, "noZh": no_zh, "auto": auto})
    return {"total": len(on_disk), "classified": len(seen) - len(auto), "auto": auto, "new": new, "noZh": no_zh, "missing": missing}


if __name__ == "__main__":
    r = main()
    print(f"skills {r['total']}, categorised {r['classified']}, new {len(r['new'])}")
