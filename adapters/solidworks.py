"""Run the corpus on SOLIDWORKS: python adapters/solidworks.py [--python PATH/python.exe] [--out FILE]
    [--only PREFIX] [--ids FILE] [--merge] [--missing] [--stages] [--timeout 120] [--memory 4096]

Windows only. Needs SOLIDWORKS (it is started if none is running; a running one is used, and
it must have no document open) and, for the worker, a Python with pywin32: by default the one
running this script. One worker process, adapters/solidworks_worker.py, drives SOLIDWORKS
through its COM API and is handed each item's id and build recipe and nothing else
(adapters/README.md). Each item is built in a new part document, closed without saving.

During the run the SOLIDWORKS window is minimized and SOLIDWORKS is told a command is in
progress (it redraws nothing); both are put back at the end, or at the start of the next run if
this one was killed. The few SOLIDWORKS options the worker sets for a command (STL export and
import, Input dimension value) are put back as soon as the command is done.

An item that gets no answer in --timeout seconds is recorded as a timeout; the worker and
SOLIDWORKS are then killed and started again. SOLIDWORKS is also closed and started again between
items once its private memory passes --memory MB. Neither is done to a SOLIDWORKS that holds a
document this adapter did not open: the run stops instead (the worker checks before every item).
If SOLIDWORKS quits during an item, the item is recorded as a crash and SOLIDWORKS is started
again; if it quits between items, it is started again and the next item runs as usual.
Dialogs are never clicked, but for one: when the monitors' scaling differs, SOLIDWORKS 2027 asks at
every start where its window should go ("SOLIDWORKS Design"), and the adapter answers "Keep the
current layout", which changes nothing, so that a restart does not stop the run. Any other dialog
still up when an item times out is named in its message, with the text it shows (read, not
answered), and the run stops after three; one that SOLIDWORKS opens as it starts stops the run,
and is left for whoever is at the machine.
"""
import argparse
import json
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORKER = os.path.join(ROOT, "adapters", "solidworks_worker.py")
sys.path.insert(0, os.path.join(ROOT, "adapters"))
import _run  # noqa: E402

TMP = tempfile.gettempdir()
SETTINGS = os.path.join(TMP, "cadexact-solidworks-settings.json")   # the window state to put back
OWN = os.path.join(TMP, "cadexact-solidworks-own.json")             # the documents the worker has open
LOG = os.path.join(TMP, "cadexact-solidworks-worker.log")
# windows that are not dialogs: tooltips, menus, shadows, IME, balloon tips, a hidden browser window
HARMLESS = {"tooltips_class32", "SysShadow", "#32768", "IME", "MSCTFIME UI", "swBalloonTip", "Internet Explorer_Hidden"}
MAX_DIALOGS = 3


class Stop(Exception):
    """The run cannot go on safely: it stops, and nothing is clicked or closed."""


PATH = re.compile(r"""(?:[A-Za-z]:|\\\\[^\\/\s"'<>|;,]+)[\\/](?:[^\s"'<>|;,]*[\\/])?([^\\/\s"'<>|;,]*)""")


def scrub(text, env=None):
    """A message fit to publish: a Windows path keeps only its last part, and the user, domain and machine names
    are replaced."""
    env = os.environ if env is None else env
    text = PATH.sub(r"\1", str(text))
    for var in ("USERPROFILE", "USERNAME", "USERDOMAIN", "COMPUTERNAME"):
        v = env.get(var)
        if v and len(v) > 2:
            text = re.sub(r"(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(v), "<%s>" % var.lower(), text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip()


# ------------------------------------------------------------------ the SOLIDWORKS process (Windows API)
def _kernel32():
    import ctypes
    return ctypes.WinDLL("kernel32", use_last_error=True)


def alive(pid):
    k = _kernel32()
    h = k.OpenProcess(0x00100000 | 0x1000, False, pid)        # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    try:
        return k.WaitForSingleObject(h, 0) == 0x102            # WAIT_TIMEOUT: still running
    finally:
        k.CloseHandle(h)


def private_mb(pid):
    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + \
                   [(n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                                                   "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                                                   "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage",
                                                   "PrivateUsage")]
    k = _kernel32()
    h = k.OpenProcess(0x1000, False, pid)
    if not h:
        return 0
    try:
        pmc = PMC()
        pmc.cb = ctypes.sizeof(PMC)
        if not k.K32GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb):
            return 0
        return pmc.PrivateUsage // 2 ** 20
    finally:
        k.CloseHandle(h)


DIALOG_WORDS = r"""
Add-Type -AssemblyName UIAutomationClient
$e = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]%d)
$t = [System.Windows.Automation.ControlType]::Text
$e.FindAll([System.Windows.Automation.TreeScope]::Descendants,
  (New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, $t))) |
  ForEach-Object { $_.Current.Name }
"""


def dialog_words(hwnd):
    """The text a dialog shows (its Text elements, read through UI Automation; nothing is clicked or sent to it)."""
    try:
        p = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", DIALOG_WORDS % hwnd],
                           capture_output=True, text=True, timeout=30,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return " ".join(x.strip() for x in p.stdout.splitlines() if x.strip())
    except Exception:
        return ""


def dialogs(pid, hwnds=None):
    """Visible top-level windows of SOLIDWORKS other than its main window: dialogs (and, into hwnds, their
    handles by name)."""
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _):
        p = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u.IsWindowVisible(h):
            c, t = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(512)
            u.GetClassNameW(h, c, 256)
            u.GetWindowTextW(h, t, 512)
            if c.value not in HARMLESS and (c.value == "#32770" or not t.value.startswith("SOLIDWORKS")):
                found.append("%r" % t.value)
                if hwnds is not None:
                    hwnds.setdefault("%r" % t.value, h)
        return True
    u.EnumWindows(cb, 0)
    return found


LAYOUT_TITLE, LAYOUT_ANSWER = "SOLIDWORKS Design", "Keep the current layout"


def _image(u, h):
    """The program file name of the process that owns window h, lower case."""
    import ctypes
    from ctypes import wintypes
    p = wintypes.DWORD()
    u.GetWindowThreadProcessId(h, ctypes.byref(p))
    k = _kernel32()
    hp = k.OpenProcess(0x1000, False, p.value)                 # PROCESS_QUERY_LIMITED_INFORMATION
    if not hp:
        return p.value, ""
    try:
        buf, n = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        ok = k.QueryFullProcessImageNameW(hp, 0, buf, ctypes.byref(n))
        return p.value, os.path.basename(buf.value).lower() if ok else ""
    finally:
        k.CloseHandle(hp)


def answer_layout(pid=None):
    """Answer "Keep the current layout" to the question SOLIDWORKS 2027 asks as it starts when the monitors'
    scaling differs. Only a dialog of that title, in a SOLIDWORKS process (pid, or any SLDWORKS.exe), and only
    the button of that text. True once the dialog is gone after being answered."""
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL("user32", use_last_error=True)
    u.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
                                      wintypes.UINT, wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
    u.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    found = []

    def text(h, n=512):
        b = ctypes.create_unicode_buffer(n)
        u.GetWindowTextW(h, b, n)
        return b.value

    def cls(h):
        b = ctypes.create_unicode_buffer(256)
        u.GetClassNameW(h, b, 256)
        return b.value

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def top(h, _):
        if u.IsWindowVisible(h) and cls(h) == "#32770" and text(h) == LAYOUT_TITLE:
            owner, image = _image(u, h)
            if (owner == pid) if pid else (image == "sldworks.exe"):
                buttons = []

                @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
                def child(c, _):
                    if cls(c) == "Button" and text(c) == LAYOUT_ANSWER:
                        buttons.append(c)
                    return True
                u.EnumChildWindows(h, child, 0)
                if len(buttons) == 1:
                    found.append((h, buttons[0]))
        return True
    u.EnumWindows(top, 0)
    for dlg, btn in found:
        def gone(seconds):
            t0 = time.time()
            while u.IsWindow(dlg) and u.IsWindowVisible(dlg) and time.time() - t0 < seconds:
                time.sleep(0.25)
            return not (u.IsWindow(dlg) and u.IsWindowVisible(dlg))
        # the button's click as its dialog hears it (no focus needed), then the click itself if that was not enough
        u.PostMessageW(dlg, 0x0111, u.GetDlgCtrlID(btn) & 0xFFFF, btn)          # WM_COMMAND, BN_CLICKED
        if not gone(10):
            res = ctypes.c_size_t()
            u.SendMessageTimeoutW(btn, 0x00F5, 0, 0, 0x0002, 5000, ctypes.byref(res))   # BM_CLICK, abort if hung
            if not gone(10):
                continue
        print("SOLIDWORKS asked where its window should go (the monitors' scaling differs): answered %r"
              % LAYOUT_ANSWER, flush=True)
        return True
    return False


def kill(pid):
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, text=True)


def wait_gone(pid, seconds):
    t0 = time.time()
    while alive(pid) and time.time() - t0 < seconds:
        time.sleep(1)
    return not alive(pid)


def read_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            v = json.load(f)
        return v if isinstance(v, type(default)) else default
    except (OSError, ValueError):
        return default


# ------------------------------------------------------------------ the worker
class Worker:
    def __init__(self, python):
        self.python, self.proc, self.pid, self.version, self.progid = python, None, None, None, None

    def start(self, start_sw):
        self.q = queue.Queue()
        with open(LOG, "w") as log:
            self.proc = subprocess.Popen([self.python, "-u", WORKER], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                         stderr=log, text=True, encoding="utf-8", bufsize=1,
                                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

        def read(p, q):
            for line in p.stdout:
                q.put(line)
            q.put(None)
        threading.Thread(target=read, args=(self.proc, self.q), daemon=True).start()
        # documents a worker that died left open, in the SOLIDWORKS it named: the new worker closes them
        hello = {"cmd": "hello", "start": start_sw, "own_file": OWN, "adopt": read_json(OWN, {})}
        if self.progid:
            hello["progid"] = self.progid             # the same SOLIDWORKS again after a restart
        ans = self.ask(hello, 900, watch=answer_layout)   # a SOLIDWORKS it starts waits on that question
        if not ans or not ans.get("ok"):
            raise Stop("the worker could not reach SOLIDWORKS: %s" % ((ans or {}).get("error") or tail()))
        self.pid, self.version, self.progid = ans["pid"], ans["version"], ans["progid"]
        return ans

    def ask(self, obj, timeout, watch=None):
        """Send one line and wait for the answer: the answer, None after `timeout` s, or {"dead": ...} if the
        worker ended."""
        try:
            self.proc.stdin.write(json.dumps(obj) + "\n")
            self.proc.stdin.flush()
        except OSError:
            return {"dead": "the worker ended (exit %s): %s" % (self.proc.wait(), tail())}
        t0 = time.time()
        while True:
            try:
                line = self.q.get(timeout=1)
            except queue.Empty:
                if watch:
                    watch()
                if time.time() - t0 > timeout:
                    return None
                continue
            if line is None:
                return {"dead": "the worker ended (exit %s): %s" % (self.proc.wait(), tail())}
            return json.loads(line)

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.stdin.write(json.dumps({"cmd": "quit"}) + "\n")
                self.proc.stdin.flush()
                self.proc.wait(30)
            except Exception:
                self.kill()

    def kill(self):
        """The worker and what it started (a virtual environment's python.exe starts the real one)."""
        if self.proc and self.proc.poll() is None:
            kill(self.proc.pid)
            self.proc.wait()


def tail():
    try:
        with open(LOG, errors="replace") as f:
            return f.read()[-300:].strip()
    except OSError:
        return ""


def docs_now(python):
    """The documents open in SOLIDWORKS, asked from a process of its own; None if SOLIDWORKS does not answer."""
    try:
        p = subprocess.run([python, WORKER, "--docs"], capture_output=True, text=True, timeout=20,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return json.loads(p.stdout.strip().splitlines()[-1])
    except Exception:
        return None


class Runner:
    def __init__(self, opts):
        self.opts = opts
        self.w = Worker(opts.python)
        self.saved = None
        self.dialog_events = 0
        self.stopped = None

    def open(self, start_sw):
        ans = self.w.start(start_sw)
        if ans["docs"]:
            raise Stop("SOLIDWORKS has documents open; this adapter runs only in a SOLIDWORKS with none")
        answer_layout(self.w.pid)                         # a running SOLIDWORKS may still be waiting on it
        d = dialogs(self.w.pid)
        if d:
            raise Stop("SOLIDWORKS shows a dialog (left alone): %s" % ", ".join(d))
        s = self.w.ask({"cmd": "setup"}, 120)
        if not s or not s.get("ok"):
            raise Stop("SOLIDWORKS did not take the run's settings: %s" % (s or {}).get("error"))
        if self.saved is None:
            # the window state before this run; a run that was killed left it in the file, and it is still the one
            self.saved = read_json(SETTINGS, {}) or s["saved"]
            with open(SETTINGS, "w", encoding="utf-8") as f:
                json.dump(self.saved, f)

    def restart(self, hung):
        """Kill (hung) or close SOLIDWORKS and start it again, with a new worker."""
        pid = self.w.pid
        if hung:
            self.w.kill()
            docs, own = docs_now(self.opts.python), read_json(OWN, {}).get("titles", [])
            if docs and [d for d in docs if d not in own]:
                raise Stop("SOLIDWORKS holds documents this adapter did not open; it was not killed")
            kill(pid)
        else:
            ans = self.w.ask({"cmd": "exit_sw"}, 180)
            if not ans or not ans.get("ok"):
                raise Stop("SOLIDWORKS could not be closed for a restart: %s" % (ans or {}).get("error"))
            self.w.stop()
        if not wait_gone(pid, 180):
            kill(pid)
            if not wait_gone(pid, 60):
                raise Stop("SOLIDWORKS did not close")
        self.open(True)

    def observe(self, it):
        if self.stopped:
            raise Stop(self.stopped)
        try:
            return self._observe(it)
        except Stop as e:
            self.stopped = str(e)
            raise

    def _observe(self, it, again=False):
        if private_mb(self.w.pid) > self.opts.memory:
            self.restart(False)
        seen = {}

        def watch():
            hwnds = {}
            for d in dialogs(self.w.pid, hwnds):
                if d not in seen:
                    words = dialog_words(hwnds[d]) if d in hwnds else ""
                    seen[d] = "%s: %s" % (d, words) if words else d
        job = {"id": it["id"], "build": it["build"], "stages": bool(self.opts.stages)}
        t0 = time.perf_counter()
        ans = self.w.ask(job, self.opts.timeout, watch)
        secs = round(time.perf_counter() - t0, 3)
        if ans is None:
            obs = {"id": it["id"], "status": "timeout", "message": "no answer in %d s" % self.opts.timeout}
            if seen:
                self.dialog_events += 1
                obs["message"] += "; SOLIDWORKS was showing a dialog (not clicked): %s" % ", ".join(seen.values())
            self.recover(lambda: self.restart(True))
            if self.dialog_events >= MAX_DIALOGS and not self.stopped:
                self.stopped = "SOLIDWORKS showed dialogs in %d items" % self.dialog_events
        elif "dead" in ans:
            obs = {"id": it["id"], "status": "crash", "message": ans["dead"][-400:]}
            self.w.kill()
            self.recover(lambda: self.open(not alive(self.w.pid)))
        elif "stop" in ans:
            raise Stop(ans["stop"])
        elif "status" not in ans:
            if not ans.get("sw_dead") or again:
                raise Stop("the worker failed: %s" % ans.get("error"))
            # SOLIDWORKS quit after the last item was recorded, before this one began: it is started again and the
            # item asked again
            self.w.kill()
            self.restart(True) if alive(self.w.pid) else self.open(True)
            return self._observe(it, True)
        else:
            obs = ans
            if obs.pop("sw_dead", False):
                self.w.kill()
                self.recover(lambda: self.restart(True) if alive(self.w.pid) else self.open(True))
        if "message" in obs:
            obs["message"] = scrub(obs["message"])[:600]
        obs["seconds"] = secs
        obs.update(adapter="solidworks", version=self.w.version)
        return obs

    def recover(self, how):
        """Get SOLIDWORKS and the worker going again after an item. If that cannot be done safely the item is
        still recorded, and the run stops before the next one."""
        try:
            how()
        except Stop as e:
            self.stopped = str(e)

    def close(self):
        if self.saved is not None and self.w.proc and self.w.proc.poll() is None:
            ans = self.w.ask({"cmd": "restore", "saved": self.saved}, 120)
            if ans and ans.get("ok") and os.path.exists(SETTINGS):
                os.remove(SETTINGS)
        self.w.stop()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--python", default=sys.executable, help="a Python with pywin32, for the worker")
    ap.add_argument("--items", default=os.path.join(ROOT, "corpus", "items.jsonl"))
    ap.add_argument("--out")
    _run.add_arguments(ap)
    ap.add_argument("--stages", action="store_true", help="also record the total volume after every step")
    ap.add_argument("--timeout", type=int, default=120, help="seconds an item may take")
    ap.add_argument("--memory", type=int, default=4096, help="restart SOLIDWORKS past this private memory (MB)")
    opts = ap.parse_args()
    opts.jobs = 1                                   # one SOLIDWORKS session, one item at a time
    with open(opts.items, encoding="utf-8") as f:
        items = [json.loads(l) for l in f]
    order = [i["id"] for i in items]
    items = _run.select(items, opts)
    r = Runner(opts)
    try:
        r.open(True)
        out = opts.out or os.path.join(ROOT, "results", "solidworks-%s.jsonl" % r.w.version)
        print("solidworks %s -> %s (%d items)" % (r.w.version, out, len(items)), flush=True)
        results, ran = _run.run(items, order, out, r.observe, opts)
        if r.stopped:                               # after the last item: the results are whole
            print("STOP after the last item: %s" % r.stopped, flush=True)
    except Stop as e:
        print("STOP: %s (what was done is kept in the .partial file: run again with --missing)" % e, flush=True)
        return 2
    except KeyboardInterrupt:
        print("interrupted (what was done is kept in the .partial file: run again with --missing)", flush=True)
        return 130
    finally:
        r.close()
    counts = {}
    for x in results:
        counts[x["status"]] = counts.get(x["status"], 0) + 1
    print("solidworks %s: ran %d, %d items -> %s  %s" % (r.w.version, ran, len(results), out, counts))
    return 2 if r.stopped else 0


if __name__ == "__main__":
    sys.exit(main())
