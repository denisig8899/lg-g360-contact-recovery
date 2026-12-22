---
name: Phone compatibility / Совместимость телефона
about: Report a model without publishing contacts / Сообщить о модели без личных данных
title: '[Compatibility] '
---

**Do not attach files, raw logs, or contact data. Не прикладывайте файлы, логи и контакты.**
No IMEI, serial numbers, SIM identifiers, phone numbers, names or encoded data. Never paste the output of a range read (`AT+CPBR=1,20`, etc.).
Не указывайте IMEI, серийные номера, идентификаторы SIM, телефоны или имена даже в кодировке. Не публикуйте ответы на чтение записей.

- Exact model / Модель:
- OS and firmware version, if known / ОС и версия прошивки:
- USB menu, starting selection and keys / Меню USB, начальный пункт и кнопки:
- USB VID:PID, interface count / USB ID, число интерфейсов:
- Port type only / Тип порта (ttyACM, ttyUSB, COM):
- `AT` → OK, ERROR or timeout / ответ или тайм-аут:
- `AT+CPBS?` → storage code only / только код памяти (ME, SM, …):
- `AT+CPBR=?` → supported index range only / только диапазон позиций:
- `AT+CSCS=?` → charset names only / только названия кодировок:
- What was verified on real hardware? / Что проверили на самом телефоне?

Leave unknown fields blank. Do not send commands to an unidentified serial interface.
Неизвестные поля оставьте пустыми. Не отправляйте команды в неопознанный порт.
