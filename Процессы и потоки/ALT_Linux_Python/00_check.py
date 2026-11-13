#!/usr/bin/env python3
"""Проверка Python и программ перед занятием."""
import argparse
from pathlib import Path
import shutil
import sys

def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print("Python:", sys.version.split()[0])
    ok = (sys.version_info >= (3, 8) and sys.platform.startswith("linux")
          and Path("/proc/self/status").exists())
    print("Linux:", sys.platform.startswith("linux"))
    print("/proc:", Path("/proc/self/status").exists())
    for name in ("htop", "top", "pstree", "bash", "python3"):
        print("{}: {}".format(name, shutil.which(name) or "не найдено"))
    print("Дополнительные Python-пакеты не нужны. Минимальная версия: Python 3.8.")
    print("Для htop и pstree администратор может установить пакеты htop и psmisc")
    print("через штатный менеджер пакетов ALT Linux. Скрипт сам ничего не устанавливает.")
    if not ok:
        print("Для демонстраций требуется ALT Linux и Python 3.8 или новее.")
    return 0 if ok else 1

if __name__ == "__main__":
    raise SystemExit(main())
