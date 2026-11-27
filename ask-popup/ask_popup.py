"""Claude Code가 질문하면 화면 오른쪽 아래, 다른 창들 위에 창을 띄워 답을 받는다.

  pre   : PreToolUse(AskUserQuestion). 창에서 고른 답을 Claude에게 넘긴다.
          자리 비움이면 창 없이 평소처럼 앱(터미널·폰)에서 답한다.
  stop  : Stop(asyncRewake). 답이 질문으로 끝나면 그 답을 창으로 보여 주고,
          창에서 답하면 exit 2로 Claude를 깨운다.
  close : UserPromptSubmit. 앱에서 먼저 답하면 떠 있던 stop 창을 닫는다.

창에서 '앱에서 답할게요'를 누르거나 시간이 지나면 평소처럼 앱에서 답하면 된다.
끄기: 이 파일과 같은 폴더에 ask_popup.off 파일을 만들면 아무 것도 안 띄운다.
설정은 아래 '설정' 묶음에서 바꾼다.
"""
import sys as _s; _s.stdout.reconfigure(encoding="utf-8"); _s.stderr.reconfigure(encoding="utf-8")
import ctypes, json, os, re, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
# ---- 설정 ----
WAIT_SEC = 25 * 60          # 창이 스스로 닫히는 시간 (훅 timeout보다 짧게)
SKIP_CWD = []               # 이 글자가 작업 폴더 경로에 들어 있으면 띄우지 않음. 예: ["scheduled-jobs"]
IDLE_SKIP = 120             # pre: 컴 입력이 이만큼(초) 없었으면 창 없이 앱으로
AWAY_SEC = 180              # pre: 창이 떠 있는 동안 입력이 이만큼 없으면 닫고 앱으로
SKIP_FRONT = set()          # 이 프로그램이 맨 앞이면 거기서 바로 답하므로 창을 띄우지 않음(소문자 exe 이름). 예: {"windowsterminal.exe", "code.exe"}
FOCUS_APP = ""              # '앱에서 답할게요'를 누르면 앞으로 가져올 프로그램(프로세스 이름, .exe 빼고). 예: "WindowsTerminal". 비우면 창만 닫음
ATTACH_DIR = os.path.join(os.path.expanduser("~"), ".claude", "ask_popup_attachments")   # 창에 붙여 넣은 사진을 저장할 폴더
# --------------

UI = os.path.join(HERE, "ask_popup_ui.ps1")            # 예전 창(IE). WebView2판을 못 띄울 때만 쓴다
UI_WV = os.path.join(HERE, "ask_popup_wv.ps1")         # 창 전체가 HTML 한 장(ask_ui.html)인 WebView2판
LOG = os.path.join(tempfile.gettempdir(), "claude_ask_popup.log")

data = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
mode = sys.argv[1] if len(sys.argv) > 1 else "pre"
PIDFILE = os.path.join(tempfile.gettempdir(), f"claude_ask_popup_{data.get('session_id', 'x')}.pid")
def log(m):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%H:%M:%S") + " hook " + m + "\n")


def close_running():
    """이 세션에 떠 있는 stop 창을 닫는다."""
    try:
        pid = int(open(PIDFILE).read().strip())
        os.remove(PIDFILE)
    except (OSError, ValueError):
        return
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, creationflags=0x08000000)
    log(f"{mode} closed popup pid={pid}")


if mode == "close":
    close_running()
    sys.exit(0)

if os.path.exists(os.path.join(HERE, "ask_popup.off")):
    sys.exit(0)
if any(s in data.get("cwd", "") for s in SKIP_CWD):
    sys.exit(0)


def idle_sec():
    class LII(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_uint), ("dwTime", ctypes.c_uint)]
    li = LII(); li.cbSize = ctypes.sizeof(LII)
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li)):
        return 0
    return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000


def project_name(cwd=None):
    """누가 물었는지: 작업 폴더가 든 git 저장소 이름, 아니면 폴더 이름."""
    cwd = (data.get("cwd", "") if cwd is None else cwd).rstrip("\\/")
    d = cwd
    while d:
        g = os.path.join(d, ".git")
        if os.path.isdir(g):
            return os.path.basename(d)
        if os.path.isfile(g):                     # git worktree: .git 파일이 원래 저장소를 가리킨다
            try:
                with open(g, encoding="utf-8") as f:
                    m = re.match(r"gitdir:\s*(.+)", f.read().strip())
                if m:
                    gd = m.group(1).replace("\\", "/")
                    k = gd.lower().rfind("/.git/")
                    if k > 0:
                        return os.path.basename(gd[:k])
            except OSError:
                pass
            return os.path.basename(d)
        up = os.path.dirname(d)
        if up == d:
            break
        d = up
    return os.path.basename(cwd) or "Claude"


AV_COLORS = ["#f6e3a1", "#a8d8ea", "#c3e6a5", "#f7c5a8", "#d5c3f0", "#f4b6c2"]


def asker_color(cwd=None):
    """아바타 색: 이름으로 정한 색."""
    name = project_name(cwd)
    return AV_COLORS[sum(map(ord, name)) % len(AV_COLORS)]


def front_exe():
    """맨 앞 창의 실행 파일 이름(소문자). 알 수 없으면 ''."""
    try:
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        h = u.GetForegroundWindow()
        if not h:
            return ""
        pid = ctypes.c_ulong(0)
        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if not pid.value:
            return ""
        k.OpenProcess.restype = ctypes.c_void_p
        ph = k.OpenProcess(0x1000, False, pid.value)          # PROCESS_QUERY_LIMITED_INFORMATION
        if not ph:
            return ""
        try:
            buf = ctypes.create_unicode_buffer(1024)
            n = ctypes.c_ulong(len(buf))
            if not k.QueryFullProcessImageNameW(ctypes.c_void_p(ph), 0, buf, ctypes.byref(n)):
                return ""
            return os.path.basename(buf.value).lower()
        finally:
            k.CloseHandle(ctypes.c_void_p(ph))
    except Exception:
        return ""


def ui_page(spec):
    """WebView2판 창 HTML 한 장: ask_ui.html에 spec(본문·질문은 HTML로 바꿔서)을 넣는다."""
    import ask_md
    d = {k: spec.get(k) for k in ("mode", "who", "color", "test", "_test") if spec.get(k) is not None}
    if spec.get("mode") == "text":
        d["html"] = ask_md.to_html(spec.get("text") or "")
        d["bottom"] = True
    else:
        d["questions"] = [{"question": q.get("question") or "", "header": q.get("header") or "",
                           "multiSelect": bool(q.get("multiSelect")),
                           "html": ask_md.to_html(q.get("question") or ""),
                           "options": [{"label": o.get("label") or "",
                                        "dhtml": ask_md.inline(o.get("description") or "")}
                                       for o in q.get("options") or []]}
                          for q in spec.get("questions") or []]
    js = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    with open(os.path.join(HERE, "ask_ui.html"), encoding="utf-8") as f:
        return f.read().replace("__SPEC__", js)


def ui_spec(spec):
    """창에 넘길 spec: 마크다운을 HTML(본문)과 기호 뺀 글(라벨)로 바꿔 붙인다. 보드에는 원래 spec이 간다."""
    try:
        import ask_md
    except Exception as e:
        log(f"{mode} ask_md import {e!r}")
        return spec
    try:
        out = dict(spec)
        try:
            out["page"] = ui_page(spec)
        except Exception as e:
            log(f"{mode} ui_page {e!r}")
        if spec.get("mode") == "text" and spec.get("text"):
            out["html"] = ask_md.page(spec["text"])
        if spec.get("questions"):
            qs = []
            for q in spec["questions"]:
                q = dict(q)
                t = q.get("question") or ""
                if ask_md.has_blocks(t):
                    q["_html"] = ask_md.page(t, bg="#1e1e1e", font_px=16, pad="0", bold=True)
                else:
                    q["_plain"] = ask_md.plain(t)
                q["options"] = [dict(o, _plain=ask_md.plain(o.get("description") or "")) for o in q.get("options") or []]
                qs.append(q)
            out["questions"] = qs
        return out
    except Exception as e:
        log(f"{mode} ask_md {e!r}")
        return spec


def show(spec, away=True):
    """WinForms 창을 띄우고 답(dict) 또는 None을 돌려준다."""
    if away:
        idle = idle_sec()
        if idle > IDLE_SKIP:
            log(f"{mode} skip (자리 비움 {int(idle)}초)")
            return None
    fx = front_exe()
    if fx in SKIP_FRONT:
        log(f"{mode} skip (맨 앞 {fx})")
        return None
    who = project_name()
    spec = {"title": f"{who} · 질문", "who": who, "color": asker_color(), "wait_sec": WAIT_SEC,
            "away_sec": AWAY_SEC if away else 0, "focus_app": FOCUS_APP, "attach_dir": ATTACH_DIR, **spec}
    d = tempfile.mkdtemp(prefix="claude_ask_")
    sp, op = os.path.join(d, "spec.json"), os.path.join(d, "out.json")
    uspec = ui_spec(spec)
    with open(sp, "w", encoding="utf-8") as f:
        json.dump(uspec, f, ensure_ascii=False)
    log(f"{mode} start")
    p = None
    uis = [UI]
    if uspec.get("page") and os.path.exists(UI_WV) and os.path.isdir(os.path.join(HERE, "wv2")):
        uis = [UI_WV, UI]
    try:
        end = time.time() + WAIT_SEC + 60
        for ui in uis:
            p = subprocess.Popen(["powershell.exe", "-NoProfile", "-STA", "-ExecutionPolicy", "Bypass",
                                  "-WindowStyle", "Hidden", "-File", ui, sp, op],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                 creationflags=0x08000000)   # CREATE_NO_WINDOW: 콘솔 창이 번쩍 뜨지 않게
            if mode == "stop":
                with open(PIDFILE, "w") as f:
                    f.write(str(p.pid))
            while p.poll() is None and time.time() < end:
                time.sleep(0.5)
            if p.poll() is None:
                p.kill()
            err = p.stderr.read() if p.stderr else b""
            log(f"{mode} ui {os.path.basename(ui)} exit={p.returncode} out={os.path.exists(op)} "
                f"err={err.decode('utf-8','replace')[:300]!r}")
            if p.returncode != 3 or os.path.exists(op):
                break                                # 3 = WebView2를 못 띄움 → 예전 창으로 다시
        if os.path.exists(op):
            with open(op, encoding="utf-8-sig") as f:
                got = json.load(f)
            return got
    except Exception as e:
        log(f"{mode} exception {e!r}")
    finally:
        if mode == "stop":
            try:
                if open(PIDFILE).read().strip() == str(p.pid):
                    os.remove(PIDFILE)
            except (OSError, NameError, AttributeError):
                pass
        for x in (sp, op):
            try: os.remove(x)
            except OSError: pass
        try: os.rmdir(d)
        except OSError: pass
    return None


QUESTION_END = re.compile(r"(\?|까요|할래요|될까요|주세요|알려 ?주)[.!~\s*_`)\]]*$")


def is_question(text):
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    return any(QUESTION_END.search(l) for l in lines[-3:])


if mode == "pre":
    if data.get("tool_name") != "AskUserQuestion":
        sys.exit(0)
    ti = data.get("tool_input") or {}
    qs = ti.get("questions") or []
    if not qs:
        sys.exit(0)
    answers = (show({"mode": "questions", "questions": qs}) or {}).get("answers")
    if not answers:
        sys.exit(0)                          # 앱에서 평소처럼
    sys.stdout.write(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "allow",
        "permissionDecisionReason": "팝업 창에서 답함",
        "updatedInput": {**ti, "answers": answers},
    }}, ensure_ascii=False))
    sys.exit(0)

elif mode == "stop":
    m = data.get("last_assistant_message") or ""
    text = m if isinstance(m, str) else json.dumps(m, ensure_ascii=False)
    if not text or not is_question(text):
        log(f"stop skip (질문 아님) tail={text.strip()[-60:]!r}")
        sys.exit(0)
    close_running()                          # 이전 창이 남아 있으면 닫기
    shown = text.strip()
    if len(shown) > 3000:
        shown = shown[-3000:]
        nl = shown.find(chr(10))
        # 표·코드 블록 줄이 중간에서 잘리지 않게 첫 줄바꿈 뒤부터 보여 준다
        shown = ("…" + chr(10) + shown[nl + 1:]) if 0 <= nl < 400 else ("…" + shown)
    got = show({"mode": "text", "text": shown}, away=False) or {}
    answer = got.get("answer")
    if not answer:
        sys.exit(0)
    log("stop rewake")
    sys.stderr.write(f"사용자가 팝업 창에서 답함: {answer}")
    sys.exit(2)
