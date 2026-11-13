#!/usr/bin/env python3
"""Репетиционная проверка неинтерактивных шагов: python3 validate_on_linux.py."""
from pathlib import Path
import os
import subprocess
import sys


def main():
    if not sys.platform.startswith("linux") or os.geteuid() == 0:
        print("Запустите на ALT Linux обычным пользователем, без sudo.")
        return 1
    folder = Path(__file__).resolve().parent
    failed = []
    for path in sorted(folder.glob("[0-9][0-9]_*.py")):
        command = [sys.executable, str(path)]
        if not path.name.startswith("00_"):
            command.append("--auto")
        print("\nПроверка:", path.name, flush=True)
        child = subprocess.Popen(command)
        try:
            code = child.wait(timeout=20)
        except subprocess.TimeoutExpired:
            child.terminate()
            try:
                child.wait(timeout=7)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()
            code = 1
        if code:
            failed.append(path.name)
    print("\nПроверка htop и терминального jobs/bg/fg проводится вручную.")
    if failed:
        print("Ошибки:", ", ".join(failed))
        return 1
    print("Неинтерактивные шаги пройдены.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
