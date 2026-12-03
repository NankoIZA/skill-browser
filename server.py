"""Skill Browser local helper / 技能速览本地小服务

Only listens on 127.0.0.1. Security:
- every /api call except /api/ping needs the per-session token (injected into index.html when it is served),
- requests whose Host / Origin is not this local address are refused (blocks other web pages and DNS rebinding),
- only the app's own files are served (no directory listing, no settings / tools files).
Exits by itself when the window has not pinged for IDLE_EXIT seconds.

Usage: python server.py [--port 17654]
"""
import hashlib, json, os, re, secrets, subprocess, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build  # noqa: E402

PORT = 17654
if "--port" in sys.argv:
    PORT = int(sys.argv[sys.argv.index("--port") + 1])
IDLE_EXIT = 300
TOKEN = secrets.token_urlsafe(24)
APP_ID = hashlib.sha1(HERE.rstrip("\\/").lower().encode("utf-8")).hexdigest()[:12]


def code_id():
    """Fingerprint of the code this process runs; launch.ps1 computes the same from disk and replaces a stale helper."""
    h = hashlib.sha1()
    for n in ("server.py", "build.py"):
        with open(os.path.join(HERE, n), "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:12]


CODE_ID = code_id()
RUN_ID = secrets.token_hex(6)  # not a secret: lets an open window notice that the helper was replaced
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
ALLOWED_ORIGINS = {f"http://{h}" for h in ALLOWED_HOSTS}
STATIC = {"/": "index.html", "/index.html": "index.html"}
SAMPLE_RE = re.compile(r"^/samples/(?:\w[\w\-]*/)?\w[\w.\-]*\.(mp4|webm|gif|png|jpe?g)$", re.A)
TYPES = {".html": "text/html; charset=utf-8", ".mp4": "video/mp4", ".webm": "video/webm",
         ".gif": "image/gif", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}
last_ping = time.time()
lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    # ---------- helpers ----------
    def _send(self, code, body=b"", ctype="text/plain; charset=utf-8", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 1_000_000:
            return {}
        return json.loads(self.rfile.read(n).decode("utf-8") or "{}") if n else {}

    def _guard(self, need_token):
        """Refuse anything that does not come from our own window."""
        if self.headers.get("Host", "") not in ALLOWED_HOSTS:
            self._send(403, b"forbidden host")
            return False
        origin = self.headers.get("Origin")
        if origin and origin not in ALLOWED_ORIGINS:
            self._send(403, b"forbidden origin")
            return False
        if self.headers.get("Sec-Fetch-Site") == "cross-site":
            self._send(403, b"forbidden")
            return False
        if need_token and not secrets.compare_digest(self.headers.get("X-SB-Token", ""), TOKEN):
            self._send(403, b"bad token")
            return False
        return True

    def _file(self, rel, inject=False):
        p = os.path.join(HERE, *rel.split("/"))
        if not os.path.isfile(p):
            return self._send(404, b"not found")
        data = open(p, "rb").read()
        if inject:
            data = data.replace(b"__SB_TOKEN__", TOKEN.encode("ascii"))
        self._send(200, data, TYPES.get(os.path.splitext(p)[1].lower(), "application/octet-stream"),
                   {"Content-Security-Policy": "frame-ancestors 'none'"} if inject else None)

    # ---------- routes ----------
    def do_GET(self):
        global last_ping
        path = self.path.split("?")[0]
        if path == "/api/ping":
            if not self._guard(False):
                return
            last_ping = time.time()
            return self._json({"app": "skill-browser", "id": APP_ID, "code": CODE_ID, "run": RUN_ID})
        if path.startswith("/api/"):
            if not self._guard(True):
                return
            last_ping = time.time()
            if path == "/api/data":
                p = os.path.join(HERE, "data.json")
                if not os.path.isfile(p):
                    with lock:
                        build.main()
                return self._send(200, open(p, "rb").read(), "application/json; charset=utf-8")
            if path == "/api/settings":
                s = build.load_settings()
                return self._json({"ok": True, "skillDirs": s["skillDirs"], "scanDepth": s["scanDepth"],
                                   "exists": [os.path.isdir(d) for d in s["skillDirs"]]})
            if path == "/api/state":
                return self._json({"ok": True, "state": load_state()})
            if path == "/api/tools":
                return self._json({"ok": True, "items": build.load_tools()})
            return self._send(404, b"not found")
        if not self._guard(False):
            return
        if path in STATIC:
            return self._file(STATIC[path], inject=True)
        if SAMPLE_RE.match(path):
            return self._file(path.lstrip("/"))
        return self._send(404, b"not found")

    def do_HEAD(self):
        self.do_GET()

    def do_POST(self):
        global last_ping
        if not self._guard(True):
            return
        last_ping = time.time()
        path = self.path.split("?")[0]
        try:
            if path == "/api/rebuild":
                with lock:
                    r = build.main()
                return self._json({"ok": True, **r})
            if path == "/api/state":
                body = self._body()
                with lock:
                    st = load_state()
                    for k, v in (body.get("set") or {}).items():
                        if k in STATE_KEYS:
                            st[k] = v
                    build._write_json(STATE_FILE, st)
                return self._json({"ok": True})
            if path == "/api/settings":
                body = self._body()
                try:
                    depth = max(1, min(build.MAX_DEPTH, int(body.get("scanDepth", 1))))
                except (TypeError, ValueError):
                    depth = 1
                dirs = [norm(d) for d in body.get("skillDirs", []) if isinstance(d, str) and d.strip()]
                if not dirs:
                    return self._json({"ok": False, "error": "至少填一个目录 / Add at least one folder"}, 400)
                bad = [d for d in dirs if not os.path.isdir(d)]
                if bad:
                    return self._json({"ok": False, "error": "找不到目录 / Folder not found: " + "; ".join(bad)}, 400)
                with lock:
                    build.save_settings({"skillDirs": dirs, "scanDepth": depth})
                    r = build.main()
                return self._json({"ok": True, **r})
            if path == "/api/tools":
                items = []
                for t in self._body().get("items", []):
                    if not isinstance(t, dict) or not str(t.get("name", "")).strip():
                        continue
                    items.append({
                        "name": str(t["name"]).strip()[:80],
                        "path": norm(str(t.get("path", ""))),
                        "cat": str(t.get("cat", "")).strip()[:60],
                        "cat_en": str(t.get("cat_en", "")).strip()[:60],
                        "zh": str(t.get("zh", "")).strip()[:300],
                        "en": str(t.get("en", "")).strip()[:300],
                        "skills": [str(s).strip() for s in t.get("skills", []) if str(s).strip()][:100],
                    })
                with lock:
                    build.save_tools(items)
                    r = build.main()
                return self._json({"ok": True, **r})
            if path == "/api/pickdir":
                return self._json({"ok": True, "path": pick_dir(self._body().get("start") or "")})
            if path == "/api/reveal":
                p = known_path(self._body().get("path", ""))
                if not p:
                    return self._json({"ok": False, "error": "unknown path"}, 400)
                subprocess.Popen(["explorer", "/select,", p])
                return self._json({"ok": True})
            if path == "/api/classify":
                b = self._body()
                name = str(b.get("name", "")).strip()
                group, cat = str(b.get("group", "")).strip()[:40], str(b.get("cat", "")).strip()[:60]
                zh = str(b.get("zh", "")).strip()[:120]
                if not name or not group or not cat:
                    return self._json({"ok": False, "error": "缺少技能名或分类 / Missing skill or category"}, 400)
                if not any(it.get("name") == name and it.get("kind") != "tool" for it in _items()):
                    return self._json({"ok": False, "error": "找不到这个技能 / Skill not found"}, 400)
                with lock:
                    classify(name, group, str(b.get("group_en", "")).strip()[:40], cat, str(b.get("cat_en", "")).strip()[:60], zh)
                    r = build.main()
                return self._json({"ok": True, **r})
            if path == "/api/delete":
                body = self._body()
                name = str(body.get("name", ""))
                both = body.get("mode") == "both"
                with lock:
                    target = deletable_skill(name)
                    if not target:
                        return self._json({"ok": False, "error": "找不到这个技能 / Skill not found"}, 400)
                    how = remove_skill(target, both)
                    r = build.main()
                return self._json({"ok": True, "how": how, **r})
        except Exception as e:  # tell the page instead of dying
            return self._json({"ok": False, "error": str(e)}, 500)
        return self._send(404, b"not found")


def norm(p):
    p = p.strip().strip('"')
    return os.path.normpath(os.path.expandvars(os.path.expanduser(p))) if p else ""


def pick_dir(start):
    """Native folder picker, run in its own process so the server never blocks on Tk."""
    code = ("import tkinter as t,tkinter.filedialog as f,sys;r=t.Tk();r.withdraw();r.attributes('-topmost',1);"
            "p=f.askdirectory(title='Skill folder',initialdir=sys.argv[1] or None,parent=r);"
            "sys.stdout.buffer.write((p or '').encode('utf-8'))")
    exe = sys.executable
    if exe.lower().endswith("pythonw.exe"):
        exe = exe[:-len("pythonw.exe")] + "python.exe"
    out = subprocess.run([exe, "-I", "-c", code, start], capture_output=True, timeout=600,
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.decode("utf-8")
    return os.path.normpath(out) if out else ""


def _items():
    try:
        d = json.load(open(os.path.join(HERE, "data.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [it for g in d.get("groups", []) for c in g["categories"] for it in c["items"]]


def known_path(p):
    """Only paths that the window actually shows (skills and tools) may be opened."""
    p = os.path.normcase(os.path.normpath(p or ""))
    for it in _items():
        if os.path.normcase(os.path.normpath(it.get("path", ""))) == p and os.path.exists(it["path"]):
            return it["path"]
    return None


def deletable_skill(name):
    """A skill folder found by the last scan, inside one of the configured skill folders (never a root itself)."""
    roots = [os.path.normcase(os.path.normpath(r)) for r in build.load_settings()["skillDirs"]]
    for it in _items():
        if it.get("kind") == "tool" or it.get("name") != name:
            continue
        p = os.path.normpath(it["path"])
        pc = os.path.normcase(p)
        inside = any(pc.startswith(r.rstrip("\\/") + os.sep) for r in roots)
        if inside and pc not in roots and os.path.basename(p) == name and os.path.isfile(os.path.join(p, "SKILL.md")):
            return p
    return None


LOCAL_CATALOG = os.path.join(HERE, "catalog.local.json")


def classify(name, group, group_en, cat, cat_en, zh):
    """Move one skill to group/cat (and set its Chinese line) in catalog.local.json — the user's own file."""
    local = build._read_json(LOCAL_CATALOG, {"groups": []})
    if not isinstance(local, dict) or not isinstance(local.get("groups"), list):
        local = {"groups": []}
    for g in local["groups"]:  # remove any earlier personal entry for this skill
        for c in g.get("categories", []):
            c["items"] = [it for it in c.get("items", []) if it and it[0] != name]
        g["categories"] = [c for c in g.get("categories", []) if c.get("items")]
    local["groups"] = [g for g in local["groups"] if g.get("categories")]
    # English names: from the request, else from the shipped catalog, else the Chinese name
    base = build._read_json(os.path.join(HERE, "catalog.json"), {"groups": []})
    bg = next((g for g in base.get("groups", []) if g.get("group") == group), {})
    bc = next((c for c in bg.get("categories", []) if c.get("cat") == cat), {})
    g = next((x for x in local["groups"] if x.get("group") == group), None)
    if g is None:
        g = {"group": group, "group_en": group_en or bg.get("group_en") or group, "categories": []}
        local["groups"].append(g)
    c = next((x for x in g["categories"] if x.get("cat") == cat), None)
    if c is None:
        c = {"cat": cat, "cat_en": cat_en or bc.get("cat_en") or cat, "items": []}
        g["categories"].append(c)
    c["items"].append([name, zh])
    build._write_json(LOCAL_CATALOG, local)


# ---------- window state (list, ticks, folds, order, language…) kept in a file, so it survives port changes ----------
STATE_FILE = os.path.join(HERE, "ui-state.json")
STATE_KEYS = {"skillBag", "usedSkills", "folded", "hiddenItems", "groupOrder", "lang", "dropFmt"}


def load_state():
    s = build._read_json(STATE_FILE, {})
    return {k: v for k, v in s.items() if k in STATE_KEYS} if isinstance(s, dict) else {}


def unsafe_target_reason(target):
    """Refuse to recycle a link target that does not look like a single skill folder."""
    t = os.path.normcase(os.path.normpath(target))
    home = os.path.normcase(os.path.expanduser("~"))
    roots = {os.path.normcase(os.path.normpath(r)) for r in build.load_settings()["skillDirs"]}
    if not os.path.isdir(target):
        return "真正的文件夹不存在 / The real folder does not exist"
    if not os.path.isfile(os.path.join(target, "SKILL.md")):
        return "真正的文件夹里没有 SKILL.md，不像单个技能，已拒绝 / The real folder has no SKILL.md, refused"
    drive, rest = os.path.splitdrive(t)
    if len([x for x in rest.split(os.sep) if x]) < 2 or t == home or t in roots or t == os.path.normcase(HERE) \
            or os.path.normcase(HERE).startswith(t + os.sep):
        return "真正的文件夹位置太靠上层，已拒绝 / The real folder is too high up, refused"
    return None


def remove_skill(p, both=False):
    """Links: remove only the link (default), or with both=True also send the real folder to the Recycle Bin.
    Real folders: Recycle Bin."""
    if build.is_link(p):
        target = os.path.realpath(p)
        if both:
            why = unsafe_target_reason(target)
            if why:
                raise OSError(why)
            recycle(target)  # real folder first (undoable); then the now-dangling link
        os.rmdir(p)  # removes the link itself, never the target's content
        log = os.path.join(HERE, "removed-links.json")
        entries = build._read_json(log, [])
        entries.append({"link": p, "target": target, "targetRecycled": bool(both), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
        build._write_json(log, entries)
        return "both" if both else "link"
    recycle(p)
    return "recycle"


def recycle(p):
    """Send a folder to the Windows Recycle Bin (undoable)."""
    import ctypes
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                    ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
    FO_DELETE, FOF_SILENT, FOF_NOCONFIRMATION, FOF_ALLOWUNDO, FOF_NOERRORUI = 3, 0x4, 0x10, 0x40, 0x400
    op = SHFILEOPSTRUCTW(None, FO_DELETE, os.path.abspath(p) + "\0", None,
                         FOF_SILENT | FOF_NOCONFIRMATION | FOF_ALLOWUNDO | FOF_NOERRORUI, False, None, None)
    rc = ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op))
    if rc != 0 or op.fAnyOperationsAborted or os.path.exists(p):
        raise OSError(f"移到回收站失败 / Could not move to Recycle Bin (code {rc})")


def watchdog(srv):
    while True:
        time.sleep(15)
        if time.time() - last_ping > IDLE_EXIT:
            srv.shutdown()
            return


def main():
    # Listen first so the launcher sees us at once; the first scan happens on the first /api/data call.
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=watchdog, args=(srv,), daemon=True).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
