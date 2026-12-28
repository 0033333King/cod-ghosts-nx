"""Archive one local Switch launch without modifying the card or collecting game files."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
STAMP = re.compile(rb'Ghosts RU TU0 Switch diagnostic ([a-f0-9]{12}) (boot-[0-9]+)\b')
RENU = re.compile(r'renut_([0-9]+)\.log$', re.I)
NRO = 'cod-ghosts-nx'


def version(data):
    match = STAMP.search(data)
    if not match:
        return None
    return tuple(value.decode() for value in match.groups())


def directory(path):
    for candidate in (path/'switch'/NRO/'logs', path/'logs', path):
        if (candidate/'rex/ghosts_boot.log').is_file() or (candidate/'ghosts_boot.log').is_file():
            return candidate
    raise FileNotFoundError(f'В {path} не найден ghosts_boot.log')


def read_session(path):
    folder = directory(path)
    rex = folder/'rex' if (folder/'rex/ghosts_boot.log').is_file() else folder
    boot = (rex/'ghosts_boot.log').read_bytes()
    build = version(boot)
    if not build:
        raise ValueError('В ghosts_boot.log нет метки версии. Проверьте начало журнала.')
    files = {'ghosts_boot.log': boot}
    for name in ('rex_crash.log', 'rex_stderr.log'):
        if (rex/name).is_file():
            files[name] = (rex/name).read_bytes()
    # Timestamps from a console can run behind the PC clock. Prefer its
    # monotonically numbered session with the same version AND cpu.o stamp.
    logs = [(int(m[1]), p) for p in folder.iterdir() if (m := RENU.fullmatch(p.name))]
    for _, p in sorted(logs, reverse=True):
        data = p.read_bytes()
        if version(data) == build:
            files[p.name] = data
            break
    # banjo_profiler.log is append-only. A build may have several launches.
    # Require the per-run tick as well as the build stamp and only copy this run.
    profile = rex/'banjo_profiler.log'
    tokens = [line for line in boot.splitlines() if line.startswith(b'[TU0 session] ')
              and version(line) == build and re.search(rb' [0-9a-f]{16}$', line)]
    if tokens and profile.is_file():
        marker = tokens[-1]
        data = profile.read_bytes()
        pos = data.rfind(marker)
        if pos >= 0 and data[pos:].splitlines()[0] == marker:
            session = data[pos:].split(b'\n[TU0 session] ', 1)[0]
            files[profile.name] = session
    if (rex/'ghosts_boot.log').read_bytes() != boot:
        raise RuntimeError('Во время чтения изменился журнал. Дождитесь окончания запуска.')
    return build, files


def crash_delta(data, previous, build):
    # Keep only complete known prefixes. A reset or rotation must never remove
    # the start of a different report. Filter historical builds independently.
    offset = max((len(p) for p in previous if p and data.startswith(p)), default=0)
    tail = data[offset:]
    blocks = re.split(rb'(?m)(?=^==== )', tail)
    return b''.join(block for block in blocks if version(block) == build)


def local_image(build):
    root = ROOT/'out/arm-sdk'
    for folder in (root, root/('saved-'+build[1])):
        base = folder/NRO
        image = base.with_suffix('.nro')
        if image.is_file() and base.with_suffix('.elf').is_file() and version(image.read_bytes()) == build:
            return base


def addresses(delta):
    lines = re.findall(rb'(?m)^(?:pc [^\r\n]*?= |  #\d+ )image\+0x([a-fA-F0-9]+)', delta)
    return list(dict.fromkeys(int(n, 16) for n in lines))


def stalled_threads(data):
    """Use only the sampled PC/LR, frames and stack in the local module."""
    offsets = {}
    report = []
    for line in data.decode('utf-8', errors='replace').splitlines():
        if line.startswith(('[stall] boot wait ', '[stall] TU0 scene ')) or 'guest waits blocked now' in line or ' waits on ' in line:
            report.append(line)
        if line.startswith('[stall]   ') and '; pc ' in line:
            report.append(line.split('; stack', 1)[0])
            for value in re.findall(r' \+0x([a-fA-F0-9]{1,8})\b', ' '+line.split('; pc ', 1)[1]):
                offsets[int(value, 16)] = None
    return report, list(offsets)[:1100]


def symbolize(base, offsets):
    tool = Path(os.environ['DEVKITA64'])/'bin/aarch64-none-elf-addr2line.exe'
    args = [tool, '-f', '-C', '-e', base.with_suffix('.elf'), *map(hex, offsets)]
    output = subprocess.check_output(args, encoding='utf-8', errors='replace').splitlines()
    if len(output) != 2 * len(offsets):
        raise RuntimeError('Некорректное число адресов в выводе addr2line')
    return [f'image+0x{pc:X}  {output[2*i]}  {output[2*i+1]}' for i, pc in enumerate(offsets)]


def archive(path, target, symbols=True):
    build, files = read_session(path)
    stamp, tag = build
    fingerprint = hashlib.sha256()
    for name, data in sorted(files.items()):
        fingerprint.update(name.encode()+b'\0'+hashlib.sha256(data).digest())
    dest = target/(tag+'-'+fingerprint.hexdigest()[:16])
    if (dest/'report.txt').exists():
        return dest, False
    previous = sorted(target.glob('*/rex_crash.log')) + sorted(target.parent.glob('boot-*-logs/rex_crash.log'))
    crash = files.get('rex_crash.log', b'')
    delta = crash_delta(crash, (p.read_bytes() for p in previous if p.parent != dest), build)
    dest.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (dest/name).write_bytes(data)
    (dest/'crash-delta.log').write_bytes(delta)
    boot = files['ghosts_boot.log'].decode('utf-8', errors='replace').splitlines()
    renut = next((name for name in files if RENU.fullmatch(name)), None)
    report = [f'{tag}  {stamp}', f'Последняя запись запуска  {boot[-1]}',
              f'Журнал Renut  {renut or "совпадающая версия не найдена"}']
    report.extend(line for line in boot if line.startswith(('TU0 profile', 'TU0 jump', 'TU0 Com_Error', 'TU0 menu:', 'TU0 launch error',
                                              'TU0 stage:', 'TU0 swap:', 'TU0 notify:',
                                              'TU0 fence:', 'TU0 render:', 'TU0 lists:', 'TU0 input:', 'TU0 pace:', 'boot wait ')))
    if renut:
        lines = files[renut].decode('utf-8', errors='replace').splitlines()
        markers = ('TU0 display:', 'TU0 menu:', 'game menu buttons:', 'menu shortcut: the game menu', 'game menu: open',
                   'game menu: frame ', '[net] offline socket: created', '[net] offline socket: bound',
                   '[net] offline socket: non-blocking', 'TU0 draw input:', 'missing-input stream on vertex buffer')
        report.extend(line for line in lines if any(m in line for m in markers))
        report.append('Последняя строка Renut  '+lines[-1])
    report.extend(re.findall(r'(?m)^==== [^\r\n]*', delta.decode('utf-8', errors='replace')))
    if not delta:
        report.append('Новых записей аварии этой сборки нет.')
    events, sampled = stalled_threads(files.get('banjo_profiler.log', b''))
    report.extend(events)
    offsets = list(dict.fromkeys(addresses(delta)+sampled))
    if offsets and symbols:
        base = local_image(build)
        if base:
            report.extend(symbolize(base, offsets))
        else:
            report.append('Не найдена локальная сборка для расшифровки стека.')
    temp = dest/'report.tmp'
    temp.write_text('\n'.join(report)+'\n', encoding='utf-8')
    temp.replace(dest/'report.txt')
    return dest, True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', nargs='?', type=Path, default=Path('F:/'))
    args = parser.parse_args()
    dest, fresh = archive(args.source.resolve(), ROOT/'out/ghosts-runs')
    print('Сохранено' if fresh else 'Уже обработано', dest)
    print((dest/'report.txt').read_text(encoding='utf-8'))


if __name__ == '__main__':
    main()
