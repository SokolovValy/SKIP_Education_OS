#!/usr/bin/env python3
"""Меню примеров. python3 start.py --list выводит список."""
import argparse
from pathlib import Path
import subprocess
import sys

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    folder = Path(__file__).resolve().parent
    files = sorted(folder.glob("[0-9][0-9]_*.py"))
    while True:
        print("\nПримеры ALT Linux на Python")
        for number, path in enumerate(files, 1):
            print("{:2d}  {}".format(number, path.name))
        if args.list:
            return 0
        try:
            choice = input("0 — выход. Номер примера: ").strip()
        except (EOFError, KeyboardInterrupt):
            return 0
        if choice == "0":
            return 0
        if not choice.isdigit() or not (1 <= int(choice) <= len(files)):
            continue
        try:
            subprocess.run([sys.executable, str(files[int(choice)-1])], check=False)
        except KeyboardInterrupt:
            print("\nВозврат в меню.")

if __name__ == "__main__":
    raise SystemExit(main())
