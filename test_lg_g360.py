"""Offline tests. All records here are invented, not handset captures."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import lg_g360 as lg


class Phone:
    def __init__(self):
        self.charset = 'IRA'
        self.commands = []
        self.replies = {
            'AT': '', 'AT+CGMM': 'LG-G360', 'AT+CPBS?': '+CPBS: "ME", 2, 21',
            'AT+CPBR=1,20': '+CPBR: 3,"001",129,"0422"',
            'AT+CPBR=21,21': '+CPBR: 21,"+001",145,"0410"',
        }

    def write(self, payload):
        assert payload.endswith(b'\r')
        cmd = payload[:-1].decode('ascii')
        self.commands.append(cmd)
        if cmd in ('AT+CSCS="IRA"', 'AT+CSCS="UCS2"'):
            self.charset = cmd.split('"')[1]
            reply = ''
        elif cmd == 'AT+CSCS?':
            reply = '+CSCS: "' + self.charset + '"'
        else:
            reply = self.replies[cmd]
        self.lines = iter([payload + b'\r\n', reply.encode() + b'\r\n', b'OK\r\n'])
        return len(payload)

    def readline(self, *args):
        return next(self.lines, b'')


class Recovery(unittest.TestCase):
    def test_partial_lines_after_serial_timeout(self):
        phone = Phone()
        with patch.object(phone, 'readline', side_effect=[b'LG-', b'', b'G360\r\n', b'OK\r', b'\n']):
            self.assertEqual(lg.at(phone, 'AT+CGMM'), [b'LG-G360'])

    def test_sparse_storage_and_charset_restoration(self):
        phone = Phone()
        self.assertEqual(lg.read_book(phone), {3: ('Т', '001'), 21: ('А', '+001')})
        self.assertEqual(phone.charset, 'IRA')

    def test_other_model_or_sim_stops_before_charset_change(self):
        for query, answer in [('AT+CGMM', 'Other'), ('AT+CPBS?', '+CPBS: "SM",2,21')]:
            phone = Phone()
            phone.replies[query] = answer
            with self.assertRaises(RuntimeError):
                lg.read_book(phone)
            self.assertEqual(phone.commands[-1], query)

    def test_malformed_name_does_not_expose_raw_data(self):
        phone = Phone()
        phone.replies['AT+CPBR=1,20'] = '+CPBR: 3,"001",129,"DEAD"'
        with self.assertRaises(RuntimeError):
            lg.read_book(phone)
        self.assertEqual(phone.charset, 'IRA')

    def test_missing_duplicate_or_out_of_range(self):
        for row in ('', '+CPBR: 22,"001",129,"0422"',
                    '+CPBR: 3,"001",129,"0422"\r\n+CPBR: 3,"001",129,"0422"'):
            phone = Phone()
            phone.replies['AT+CPBR=1,20'] = row
            with self.assertRaises(RuntimeError):
                lg.read_book(phone)
            self.assertEqual(phone.charset, 'IRA')

    def test_output_is_private_and_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / 'contacts.txt').write_bytes(b'existing')
            with self.assertRaises(FileExistsError):
                lg.save({1: ('Test', '001')}, out)
            self.assertEqual((out / 'contacts.txt').read_bytes(), b'existing')
            self.assertFalse((out / 'contacts.vcf').exists())

    def test_vcard_preserves_duplicates_escaping_and_utf8_folding(self):
        with tempfile.TemporaryDirectory() as tmp:
            name = 'Ж' * 50 + ',;\\'
            lg.save({1: (name, '001'), 2: ('Test', '001')}, Path(tmp))
            path = Path(tmp) / 'contacts.vcf'
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            data = path.read_bytes()
            self.assertEqual(data.count(b'TEL;TYPE=VOICE:001\r\n'), 2)
            self.assertTrue(all(len(line) <= 75 for line in data.split(b'\r\n')))
            self.assertIn('FN:' + 'Ж' * 50 + '\\,\\;\\\\', data.decode().replace('\r\n ', ''))

    def test_disagreeing_reads_do_not_write(self):
        with patch.object(lg, 'read_book', side_effect=[{1: ('A', '001')}, {1: ('B', '001')}]):
            with self.assertRaises(RuntimeError):
                lg.read_twice(None)
