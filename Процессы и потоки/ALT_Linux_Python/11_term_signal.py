#!/usr/bin/env python3
"""Слайды 13. Завершение через SIGTERM.

Запуск: python3 11_term_signal.py
Общие функции находятся в файлах _common.py и _demos.py рядом.
"""
from _demos import run_named

if __name__ == "__main__":
    raise SystemExit(run_named(11, 'Завершение через SIGTERM'))
