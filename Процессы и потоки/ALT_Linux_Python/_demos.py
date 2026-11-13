"""Сценарии демонстраций. Пользователь запускает нумерованные .py файлы."""
import argparse
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import time
from _common import (Demo, ROOT, title, read_status, status_fields, file_info,
                     list_fds, list_threads, run_tool)


def overview(d, args):
    title("Слайды 7–11. Процесс и его ресурсы")
    process, data = d.worker()
    d.pause()
    identity(d, process, data)
    memory(d, process)
    open_files(d, process, data)
    paths(d, process)
    title("Потоки")
    list_threads(process.pid)
    print("Потомок — отдельный процесс. У родительского Python обычно один поток.")
    d.pause()


def identity(d, process, data):
    title("PID, родитель, пользователь, состояние")
    status_fields(process.pid, ["Name", "Pid", "PPid", "Uid", "Gid", "State"])
    print("PID дочернего Python: {}".format(data["child_pid"]))
    run_tool(["pstree", "-p", str(process.pid)])
    d.pause()


def memory(d, process):
    title("Виртуальная и резидентная память")
    status_fields(process.pid, ["VmSize", "VmRSS"])
    print("Сравните с VIRT и RES в htop. Учитывайте единицы измерения.")
    print("VmSize не означает фактически занятую оперативную память.")
    d.pause()


def open_files(d, process, data):
    title("Открытые дескрипторы")
    list_fds(process.pid)
    print("Файл {} открыт через дескриптор {}.".format(data["file"], data["fd"]))
    print("Номер дескриптора берём из результата, а не предполагаем заранее.")
    d.pause()


def paths(d, process):
    title("Рабочий каталог и исполняемый файл")
    for name in ("cwd", "exe"):
        print("{}: {}".format(name, os.readlink("/proc/{}/{}".format(process.pid, name))))
    title("Команда запуска и аргументы")
    raw = Path("/proc/{}/cmdline".format(process.pid)).read_bytes()
    print(" ".join(os.fsdecode(item) for item in raw.split(b"\0") if item))
    d.pause()


def monitor(d, args):
    if args.auto:
        print("Интерактивный монитор пропущен в режиме --auto.")
        return
    tool = shutil.which("htop") or shutil.which("top")
    if tool is None:
        raise RuntimeError("Нет htop и top. См. README.txt.")
    name = Path(tool).name
    print("htop: F5 — дерево, H — потоки, F10 — выход. top: q — выход.")
    command = [tool]
    if args.pid is not None:
        if args.pid <= 0:
            raise RuntimeError("PID должен быть положительным числом.")
        command.extend(["-p", str(args.pid)])
    subprocess.run(command, check=False)


def tree(d, args):
    process, data = d.worker()
    identity(d, process, data)


def memory_only(d, args):
    process, _ = d.worker()
    memory(d, process)


def fds_only(d, args):
    process, data = d.worker()
    open_files(d, process, data)


def paths_only(d, args):
    process, _ = d.worker()
    paths(d, process)


def threads(d, args):
    title("Слайд 9. Один процесс и три потока")
    process, data = d.worker("threads")
    list_threads(process.pid)
    status_fields(process.pid, ["Threads"])
    print("Главный поток тоже учитывается. Ожидается: {}.".format(data["threads"]))
    print("Потоки ждут события. Этот пример не показывает ускорение вычислений.")
    d.pause()


def proc(d, args):
    process, _ = d.worker()
    title("Слайд 10. Паспорт процесса")
    status_fields(process.pid, ["Name", "State", "Pid", "PPid", "Uid", "Gid", "Threads"])
    d.pause()
    print("Объекты в /proc/PID:")
    print("  ".join(sorted(path.name for path in Path("/proc/{}".format(process.pid)).iterdir())))
    d.pause()
    print("/proc/self здесь относится к выполняющему этот код Python, PID={}.".format(os.getpid()))
    print(Path("/proc/self/status").read_text())
    d.pause()


def states(d, args):
    title("Слайд 11. Приостановка и продолжение")
    process, data = d.worker()
    print("До остановки:")
    status_fields(process.pid, ["Pid", "State"])
    d.pause()
    print("os.kill(pid, signal.SIGSTOP)")
    os.kill(process.pid, signal.SIGSTOP)
    time.sleep(0.1)
    status_fields(process.pid, ["State"])
    print("Ожидается T. Потомок {} не обязан останавливаться вместе с родителем.".format(data["child_pid"]))
    d.pause()
    print("os.kill(pid, signal.SIGCONT)")
    os.kill(process.pid, signal.SIGCONT)
    time.sleep(0.1)
    status_fields(process.pid, ["State"])
    print("Обычно S: родитель снова ждёт потомка. Сопоставьте с htop.")
    d.pause()


def job_control(d, args):
    title("Слайд 12. Управление заданиями в терминале")
    if args.auto or not sys.stdin.isatty():
        print("Для опыта нужен интерактивный терминал. Режим --auto пропускает его.")
        return
    if not shutil.which("bash"):
        raise RuntimeError("Для jobs/bg/fg нужен установленный Bash.")
    rc = d.folder / "lesson.bashrc"
    rc.write_text('''PS1='учебный-bash$ '
HISTFILE=/dev/null
set -m
_lesson_cleanup() {
    local pid
    for pid in $(jobs -p); do
        kill -CONT "$pid" 2>/dev/null
        kill -TERM "$pid" 2>/dev/null
        wait "$pid" 2>/dev/null
    done
    return 0
}
trap _lesson_cleanup EXIT
printf '\\nОткрыта отдельная учебная оболочка.\\n'
''', encoding="utf-8")
    print("Файл запуска написан на Python. jobs/bg/fg выполняет интерактивный Bash.")
    print("Введите по очереди:")
    print("  python3 -c 'import time; time.sleep(300)'")
    print("  Нажмите Ctrl+Z")
    print("  jobs -l\n  bg %1\n  jobs -l\n  fg %1")
    print("  Нажмите Ctrl+C\n  exit")
    print("Используйте фактический номер задания из jobs, если это не %1.", flush=True)
    # Bash получает терминал; пользователь управляет его настоящими заданиями.
    try:
        subprocess.run(["bash", "--noprofile", "--rcfile", str(rc), "-i"], check=False)
    except KeyboardInterrupt:
        print("Прерывание. При необходимости завершите учебный Bash командой exit.")


def terminate(d, args):
    title("Слайд 13. Сигнал TERM")
    process, _ = d.worker("sleep")
    status_fields(process.pid, ["Pid", "State"])
    d.pause()
    print("os.kill(pid, signal.SIGTERM)")
    os.kill(process.pid, signal.SIGTERM)
    code = process.wait(timeout=5)
    print("Код завершения: {}. На POSIX отрицательный код обозначает сигнал.".format(code))
    print("Ожидается -15 для SIGTERM. Процесс исчезнет из htop.")
    d.pause()


def users(d, args):
    import pwd
    import grp
    title("Слайды 14–18. Пользователь и группы")
    account = pwd.getpwuid(os.getuid())
    print("Пользователь: {}\nUID: {}\nОсновной GID: {}".format(account.pw_name, os.getuid(), os.getgid()))
    for gid in sorted(set([os.getgid()] + os.getgroups())):
        try:
            name = grp.getgrgid(gid).gr_name
        except KeyError:
            name = "имя не найдено"
        print("Группа {}: {}".format(gid, name))
    d.pause()
    print("Домашний каталог: {}\nОболочка: {}".format(account.pw_dir, account.pw_shell))
    print("pwd и grp используют настроенные источники учётных записей.")
    print("Служебные учётные записи не обязательно обозначают людей. root имеет UID 0.")
    d.pause()


def permissions(d, args):
    title("Слайды 19, 22–25. Права файла")
    path = d.report()
    print("Путь для файлового менеджера: {}".format(d.folder))
    file_info(path)
    d.pause()
    for mode, message in ((0o640, "Чтение для группы"), (0o660, "Запись для группы"), (0o640, "Вернули 640")):
        print("os.chmod(path, 0o{:03o}) — {}".format(mode, message))
        os.chmod(str(path), mode)
        file_info(path)
        d.pause()
    print("У каталога 700. Это показ битов файла, а не проверка доступа другого пользователя.")
    d.pause()


def symbolic(d, args):
    title("Слайд 23. Добавление и удаление отдельных разрешений")
    path = d.report()
    mode = stat.S_IMODE(path.stat().st_mode)
    print("Добавляем чтение группе: mode | stat.S_IRGRP")
    os.chmod(str(path), mode | stat.S_IRGRP)
    file_info(path)
    d.pause()
    os.chmod(str(path), 0o660)
    mode = stat.S_IMODE(path.stat().st_mode)
    print("Убираем запись группы: mode & ~stat.S_IWGRP")
    os.chmod(str(path), mode & ~stat.S_IWGRP)
    file_info(path)
    d.pause()
    script = d.folder / "hello.py"
    script.write_text('#!/usr/bin/env python3\nprint("Учебный Python-скрипт работает")\n', encoding="utf-8")
    os.chmod(str(script), 0o600)
    os.chmod(str(script), stat.S_IMODE(script.stat().st_mode) | stat.S_IXUSR)
    file_info(script)
    print("Запуск исполняемого Python-файла после добавления x:", flush=True)
    subprocess.run([str(script)], check=True)
    d.pause()


def directory(d, args):
    title("Слайд 21. Право прохода через каталог")
    folder = d.folder / "access-demo"
    folder.mkdir()
    path = folder / "item.txt"
    path.write_text("Пример\n", encoding="utf-8")
    try:
        os.chmod(str(folder), 0o600)
        print("Имена записей: {}".format(os.listdir(str(folder))))
        file_info(folder)
        d.pause()
        print("Пытаемся читать содержимое без x у каталога:")
        try:
            print(path.read_text(encoding="utf-8"))
            print("Чтение удалось: проверьте дополнительные привилегии и политики.")
        except PermissionError:
            print("Ожидаемый PermissionError: не хватает x для прохода.")
        d.pause()
    finally:
        os.chmod(str(folder), 0o700)
    print("Восстановили 700: " + path.read_text(encoding="utf-8").strip())
    d.pause()


def types(d, args):
    title("Слайд 19. Типы объектов")
    path = d.report()
    folder = d.folder / "directory"
    folder.mkdir()
    link = d.folder / "link.txt"
    link.symlink_to(path.name)
    for item in (path, folder, link):
        file_info(item)
    print("Первый символ: - обычный файл; d каталог; l символическая ссылка.")
    d.pause()


def owner(d, args):
    title("Слайд 23. Владелец и группа")
    path = d.report()
    file_info(path)
    print("os.chown(path, -1, os.getgid()) — назначить разрешённую основную группу")
    os.chown(str(path), -1, os.getgid())
    file_info(path)
    print("-1 сохраняет владельца. Другая группа должна быть разрешена пользователю.")
    print("Передача другому владельцу обычно требует администратора и здесь не выполняется.")
    d.pause()


def practice(d, args):
    title("Слайд 26. Практика")
    print("1. Пользователь и группы")
    users(d, args)
    print("2. Изменение прав файла с 600 на 640")
    path = d.report()
    file_info(path)
    d.pause()
    os.chmod(str(path), 0o640)
    file_info(path)
    d.pause()
    print("3. Запуск и завершение своего процесса")
    terminate(d, args)


FUNCTIONS = [overview, monitor, tree, memory_only, fds_only, paths_only, threads,
             proc, states, job_control, terminate, users, permissions, symbolic,
             directory, types, owner, practice]


def run_named(number, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--auto", action="store_true", help="без пауз для репетиции")
    if number == 2:
        parser.add_argument("--pid", type=int, help="показать выбранный PID")
    args = parser.parse_args()
    def interrupted(signum, frame):
        raise KeyboardInterrupt()
    old_term = signal.signal(signal.SIGTERM, interrupted)
    try:
        with Demo(auto=args.auto) as demo:
            FUNCTIONS[number - 1](demo, args)
    except (RuntimeError, OSError, subprocess.SubprocessError) as error:
        print("Ошибка: {}".format(error), file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nДемонстрация закончена; её ресурсы закрыты.")
        return 130
    finally:
        signal.signal(signal.SIGTERM, old_term)
    return 0
