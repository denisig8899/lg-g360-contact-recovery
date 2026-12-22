"""Export LG-G360 internal phonebook entries on Linux. See README for scope."""
import argparse
import os
import re
import sys
import tempfile
import time
from pathlib import Path

import serial


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def at(port, cmd):
    port.write(cmd.encode('ascii') + b'\r')
    end = time.monotonic() + 7
    lines = []
    pending = b''
    while time.monotonic() < end:
        # A serial timeout can return part of a line, even in the middle of OK.
        pending += port.readline(4096)
        require(len(pending) <= 4096, 'Oversized serial response line')
        if not pending.endswith(b'\n'):
            continue
        line = pending.strip()
        pending = b''
        if not line or line == cmd.encode('ascii'):
            continue
        if line == b'OK':
            return lines
        require(not line.startswith((b'ERROR', b'+CME ERROR', b'+CMS ERROR')),
                'Phone rejected ' + cmd)
        lines.append(line)
    raise RuntimeError('No complete reply to ' + cmd + '. Check COM mode.')


def one(port, cmd, pattern):
    lines = at(port, cmd)
    match = re.fullmatch(pattern, lines[0]) if len(lines) == 1 else None
    require(match, 'Unexpected reply to ' + cmd)
    return match.groups()


def read_book(port):
    at(port, 'AT')
    one(port, 'AT+CGMM', rb'LG-G360')
    memory = rb'\+CPBS:\s*"ME",\s*(\d+),\s*(\d+)'
    state = one(port, 'AT+CPBS?', memory)
    used, capacity = map(int, state)
    require(0 < used <= capacity <= 5000, 'Empty or unsupported ME storage size')
    charset = rb'\+CSCS:\s*"(IRA|UCS2)"'
    original, = one(port, 'AT+CSCS?', charset)
    book = {}
    try:
        if original == b'IRA':
            at(port, 'AT+CSCS="UCS2"')
        require(one(port, 'AT+CSCS?', charset) == (b'UCS2',), 'UCS2 unavailable')
        for start in range(1, capacity + 1, 20):
            last = min(start + 19, capacity)
            for row in at(port, f'AT+CPBR={start},{last}'):
                match = re.fullmatch(
                    rb'\+CPBR:\s*(\d+),\s*"(\+?\d+)",\s*(129|145),\s*"([a-fA-F0-9]+)"', row)
                require(match, 'Unsupported CPBR format')
                slot, number, kind, field = (x.decode('ascii') for x in match.groups())
                slot = int(slot)
                require(start <= slot <= last and slot not in book, 'Duplicate or out-of-range slot')
                try:
                    name = bytes.fromhex(field).decode('utf-16-be').strip()
                except ValueError:
                    raise RuntimeError('Invalid UCS2 name') from None
                require(name and name.isprintable(), 'Empty or non-printable name')
                if kind == '145':
                    number = '+' + number.lstrip('+')
                book[slot] = (name, number)
        require(one(port, 'AT+CPBS?', memory) == state, 'Phonebook size changed')
        require(len(book) == used, 'Entry count mismatch')
        return book
    finally:
        if original == b'IRA':
            at(port, 'AT+CSCS="IRA"')
        require(one(port, 'AT+CSCS?', charset) == (original,), 'Check original charset with AT+CSCS?')


def fold(line):
    part = ''
    for char in line:
        if len((part + char).encode('utf-8')) > 75:
            yield part
            part = ' '
        part += char
    yield part


def read_twice(port):
    first = read_book(port)
    require(first == read_book(port), 'Phonebook reads differ')
    return first


def save(book, out=Path('.')):
    cards, text = [], []
    for slot in sorted(book):
        name, number = book[slot]
        text.append(name + ' — ' + number)
        n = name.replace('\\', '\\\\').replace(',', '\\,').replace(';', '\\;')
        for line in ('BEGIN:VCARD', 'VERSION:3.0', 'N:;' + n + ';;;', 'FN:' + n,
                     'TEL;TYPE=VOICE:' + number, 'END:VCARD'):
            cards.extend(fold(line))
    # Stage complete files privately. Hard links refuse even dangling symlinks.
    paths = (out / 'contacts.vcf', out / 'contacts.txt')
    if any(os.path.lexists(p) for p in paths):
        raise FileExistsError('Use a new private output directory')
    with tempfile.TemporaryDirectory(dir=out) as staging:
        for path, lines in zip(paths, (cards, text)):
            tmp = Path(staging) / path.name
            with tmp.open('xb') as f:
                os.fchmod(f.fileno(), 0o600)
                f.write(('\r\n'.join(lines) + '\r\n').encode('utf-8'))
        for path in paths:
            os.link(Path(staging) / path.name, path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('port', type=Path, help='Identified LG-G360 COM port, e.g. /dev/ttyACM0')
    parser.add_argument('-o', '--output', type=Path, required=True, help='New private directory')
    args = parser.parse_args()
    device = args.port.resolve(strict=True)
    require(re.fullmatch(r'/dev/ttyACM\d+', str(device)) and device.is_char_device(),
            'Expected a Linux ttyACM device')
    usb = (Path('/sys/class/tty') / device.name / 'device').resolve(strict=True).parent
    ids = tuple((usb / k).read_text().strip() for k in ('idVendor', 'idProduct'))
    require(ids == ('1004', '6000'), 'Unexpected USB ID')
    require(not os.path.lexists(args.output), 'Choose a new output directory')
    with serial.Serial(str(device), 115200, timeout=1, write_timeout=2,
                       exclusive=True, rtscts=True) as port:
        book = read_twice(port)
    args.output.mkdir(mode=0o700)
    save(book, args.output)
    print('Exported entries:', len(book))


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, ValueError, OSError) as exc:
        print('Export stopped:', exc, file=sys.stderr)
        sys.exit(1)
