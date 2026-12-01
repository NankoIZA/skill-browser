"""Scan skill folders, merge catalog.json (categories + Chinese one-liners) and write data.json for the window.
扫描技能目录，合并 catalog.json 的分类和中文说明，生成 data.json 供界面读取。

- Runs when you click Refresh in the window (and once on the very first start).
- Skill folders: set in the window (⚙ Settings), saved to settings.json (local, not shipped).
- Tools (non-skill programs / repos): added in ⚙ Settings, saved to tools.json (local, not shipped).
- Samples: put <skill-name>.mp4 / .webm / .gif / .png into the samples folder.
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SETTINGS = os.path.join(HERE, "settings.json")
TOOLS = os.path.join(HERE, "tools.json")
DATA = os.path.join(HERE, "data.json")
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


def load_settings():
    s = _read_json(SETTINGS, {})
    dirs = [d for d in s.get("skillDirs", []) if isinstance(d, str) and d.strip()] if isinstance(s, dict) else []
    return {"skillDirs": dirs or default_dirs()}


def save_settings(s):
    _write_json(SETTINGS, s)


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


def read_desc(skill_dir):
    """Return the description from SKILL.md front matter; None when there is no SKILL.md."""
    p = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(p):
        return None
    try:
        t = open(p, encoding="utf-8-sig", errors="replace").read().replace("\r\n", "\n")
    except OSError:
        return None
    m = re.match(r"^---[ \t]*\n(.*?)\n---", t, re.S)
    fm = m.group(1) if m else ""
    d = re.search(r"^description:[ \t]*(.*?)(?=^[\w-]+:|\Z)", fm, re.S | re.M)
    if not d:
        # no description field: fall back to the first plain paragraph of the body
        body = t[m.end():] if m else t
        para = next((x.strip() for x in body.split("\n\n") if x.strip() and not x.strip().startswith(("#", "```", "|", "<"))), "")
        return re.sub(r"\s+", " ", para)[:300]
    desc = d.group(1).strip()
    desc = re.sub(r"^[|>][-+]?\s*", "", desc)
    desc = re.sub(r"\s+", " ", desc).strip().strip("'\"")
    return desc


def is_link(p):
    """Symlink or Windows junction (directory link)."""
    return os.path.islink(p) or (hasattr(os.path, "isjunction") and os.path.isjunction(p))


def find_sample(name):
    sd = os.path.join(HERE, "samples")
    for ext in SAMPLE_EXT:
        if os.path.isfile(os.path.join(sd, name + ext)):
            return "samples/" + name + ext
    return None


def main():
    catalog = _read_json(os.path.join(HERE, "catalog.json"), {"groups": []})
    dirs = load_settings()["skillDirs"]
    on_disk, missing = {}, []
    for root in dirs:
        if not os.path.isdir(root):
            missing.append(root)
            continue
        try:
            names = sorted(os.listdir(root))
        except OSError:
            missing.append(root)
            continue
        for n in names:
            d = os.path.join(root, n)
            if n.startswith(".") or n in on_disk or not os.path.isdir(d):
                continue  # same name in two folders: the upper folder wins
            desc = read_desc(d)
            if desc is None:  # not a skill (no SKILL.md)
                continue
            on_disk[n] = {"path": d, "en": desc, "link": os.path.realpath(d) if is_link(d) else None}
    on_disk = dict(sorted(on_disk.items(), key=lambda kv: kv[0].lower()))

    seen = set()
    groups = []
    for g in catalog.get("groups", []):
        cats = []
        for c in g["categories"]:
            items = []
            for name, zh in c["items"]:
                if name not in on_disk or name in seen:
                    continue
                seen.add(name)
                items.append({"name": name, "zh": zh, "en": on_disk[name]["en"],
                              "path": on_disk[name]["path"], "link": on_disk[name]["link"], "sample": find_sample(name)})
            if items:
                cats.append({"cat": c["cat"], "cat_en": c.get("cat_en", c["cat"]), "items": items})
        if cats:
            groups.append({"group": g["group"], "group_en": g.get("group_en", g["group"]), "categories": cats})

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
                 "sample": find_sample(n)} for n in new]}]})

    _write_json(DATA, {"total": len(on_disk), "dirs": dirs, "missing": missing, "groups": groups})
    return {"total": len(on_disk), "classified": len(seen), "new": new, "missing": missing}


if __name__ == "__main__":
    r = main()
    print(f"skills {r['total']}, categorised {r['classified']}, new {len(r['new'])}")
