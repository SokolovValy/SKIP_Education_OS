"""Общие функции демонстраций. Только стандартная библиотека Python 3."""
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent


def require_linux():
    if not sys.platform.startswith("linux") or not Path("/proc/self/status").exists():
        raise RuntimeError("Запускайте этот пример в ALT Linux с доступным /proc.")
    if os.geteuid() == 0:
        raise RuntimeError("Запускайте учебный пример обычным пользователем, без sudo.")


def title(text):
    print("\n=== " + text + " ===", flush=True)


def read_status(pid):
    return parse_status(Path("/proc/{}/status".format(pid)).read_text())


def parse_status(text):
    return dict(line.split(":", 1) for line in text.splitlines() if ":" in line)


def status_fields(pid, fields):
    data = read_status(pid)
    for key in fields:
        print("{}: {}".format(key, data.get(key, "нет поля").strip()))


def file_info(path):
    data = path.lstat()
    mode = stat.S_IMODE(data.st_mode)
    print("{}  {:03o}  uid={} gid={}  {}".format(
        stat.filemode(data.st_mode), mode, data.st_uid, data.st_gid, path))


def run_tool(argv):
    if not shutil.which(argv[0]):
        print("Утилита {} не установлена. См. README.txt.".format(argv[0]))
        return
    print("$ " + " ".join(str(x) for x in argv), flush=True)
    subprocess.run(argv, check=False)


def list_fds(pid):
    folder = Path("/proc/{}/fd".format(pid))
    for path in sorted(folder.iterdir(), key=lambda p: int(p.name)):
        try:
            print("{}: {}".format(path.name, os.readlink(str(path))))
        except OSError as error:
            print("{}: {}".format(path.name, error))


def list_threads(pid):
    print("PID       TID       Имя")
    for task in sorted(Path("/proc/{}/task".format(pid)).iterdir(), key=lambda p: int(p.name)):
        try:
            name = (task / "comm").read_text().strip()
            print("{:<10}{:<10}{}".format(pid, task.name, name))
        except FileNotFoundError:
            pass


class Demo:
    def __init__(self, auto=False):
        self.auto = auto
        self.children = []
        self.temp = None

    def __enter__(self):
        require_linux()
        self.temp = tempfile.TemporaryDirectory(prefix="alt-lesson-python-")
        self.folder = Path(self.temp.name)
        return self

    def pause(self, text="Enter — следующий шаг; Ctrl+C — закончить: "):
        if not self.auto and sys.stdin.isatty():
            input(text)

    def worker(self, mode="process"):
        token = str(len(self.children))
        ready = self.folder / ("ready-" + token + ".json")
        datafile = self.folder / "open-file.txt"
        datafile.write_text("Файл для показа открытого дескриптора\n", encoding="utf-8")
        process = subprocess.Popen(
            [sys.executable, str(ROOT / "_worker.py"), mode,
             str(ready), str(datafile)], cwd=str(self.folder),
            stdin=subprocess.DEVNULL, start_new_session=True)
        self.children.append(process)
        for _ in range(200):
            if ready.exists():
                data = json.loads(ready.read_text(encoding="utf-8"))
                print("PID учебного Python: {}".format(process.pid))
                print("Во втором терминале: python3 02_htop.py --pid {}".format(process.pid))
                return process, data
            if process.poll() is not None:
                raise RuntimeError("Учебный процесс завершился до готовности.")
            time.sleep(0.025)
        raise RuntimeError("Не удалось дождаться готовности учебного процесса.")

    def report(self):
        path = self.folder / "report.txt"
        path.write_text("Учебный отчёт\n", encoding="utf-8")
        path.chmod(0o600)
        return path

    def stop(self, child):
        if child.poll() is None:
            try:
                os.kill(child.pid, signal.SIGCONT)
                child.terminate()
            except ProcessLookupError:
                child.wait()
                return
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()

    def __exit__(self, *args):
        for child in reversed(self.children):
            self.stop(child)
        if self.temp is not None:
            for parent, dirs, _ in os.walk(self.folder):
                os.chmod(parent, 0o700)
                for item in dirs:
                    path = Path(parent) / item
                    if not path.is_symlink():
                        path.chmod(0o700)
            self.temp.cleanup()
