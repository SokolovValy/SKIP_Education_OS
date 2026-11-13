"""Учебный процесс для запуска из нумерованных примеров."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time


class Stopped(Exception):
    pass


def publish(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data), encoding="utf-8")
    temporary.replace(path)


def main():
    mode, ready_name, filename = sys.argv[1:4]
    ready = Path(ready_name)
    if mode == "sleep":
        publish(ready, {"pid": os.getpid()})
        time.sleep(600)
        return

    def on_term(signum, frame):
        raise Stopped()

    signal.signal(signal.SIGTERM, on_term)
    child = None
    opened = None
    stop = threading.Event()
    threads = []
    try:
        if mode == "threads":
            threads = [threading.Thread(target=stop.wait, args=(120,), name="worker-{}".format(n))
                       for n in (1, 2)]
            for thread in threads:
                thread.start()
            publish(ready, {"pid": os.getpid(), "threads": threading.active_count()})
            for thread in threads:
                thread.join()
        elif mode == "process":
            opened = open(filename, "r", encoding="utf-8")
            child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"])
            publish(ready, {"pid": os.getpid(), "child_pid": child.pid,
                            "fd": opened.fileno(), "file": filename})
            child.wait()
        else:
            raise ValueError("Неизвестный режим: " + mode)
    except Stopped:
        pass
    finally:
        stop.set()
        for thread in threads:
            thread.join()
        if child is not None and child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
        if opened is not None:
            opened.close()


if __name__ == "__main__":
    main()
