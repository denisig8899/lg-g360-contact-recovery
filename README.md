[Инструкция на русском](README.ru.md) · [Python script](lg_g360.py) · [MIT license](LICENSE)

# LG-G360: recover contacts over USB with a broken screen

Export names and phone numbers from an LG-G360 flip phone to **vCard 3.0 and UTF-8 text** on Linux. We recovered all 72 entries reported by the handset, including Cyrillic names and repeated numbers, without a display, SIM, donor phone, flash dump or LG software.

**A serial port can appear even in the wrong mode.** On our phone, moving down once from the first USB menu item selected **COM Port**. Moving down twice selected **Java Connection**. Both showed up as `1004:6000` and `/dev/ttyACM0`, but only COM answered `AT` with `OK`.

## Contact recovery for other feature phones

**Have a Nokia, Samsung, Philips, Fly, Alcatel or another LG with a broken screen?** [Request support for your model](https://github.com/denisig8899/lg-g360-contact-recovery/issues/new?template=compatibility.md) or [check AT command support](#could-another-phone-work). To request support, just name the brand and exact model. No commands or logs are required.

The exporter supports **LG-G360 only**. Other models are candidates for testing if they expose phonebook access over a USB serial port. Do not try the LG button sequence on them or post personal data.

## What happened

The display ribbon had torn. The original board and keypad still worked, but neither Windows nor Linux initially detected a USB device. Bluetooth discovery did not find the phone. A new directory appeared on a spare microSD after boot, but the phone did not automatically export contacts.

The computer first detected the phone after two Down presses. The port was silent. A photo and kernel logs from another owner helped us distinguish the modes.[1][2] We reconnected the cable and pressed Down **once** instead. This time the modem replied. We never established why the earlier connection attempts failed.

## Select COM Port without a display

Only use this on your own phone or with permission. It does not bypass a lock. Do not power a damaged battery or a board with exposed conductors that could short. No disassembly is required.

1. Test the micro-USB cable **and port** with a known data device. Charging alone is not a test. We used an e-reader.
2. Start the LG with USB disconnected. Allow about a minute for boot. Our phone vibrated once. A 4 GB FAT32 microSD was present during the successful attempt; we do not know whether it mattered. The contacts came from internal memory.
3. Connect the running phone to USB and wait about five seconds. For a retry, disconnect the cable for five seconds first, leaving the phone on.
4. In the menu photo, **Removable Storage** is initially highlighted, followed by **COM Port** and **Java Connection**. The left soft key is labelled OK.[2] **Only from that first selection**, press Down once, then confirm with OK. We did not record whether the successful attempt used the centre key or the left soft key.
5. Stop if a PIN, clock prompt or other dialog may be open. Do not repeatedly confirm unknown prompts. Do not use this key sequence on other models.

### Linux checks

Optionally start `udevadm monitor --kernel --subsystem-match=usb --subsystem-match=tty` before connecting (Ctrl+C to stop). Check the port number after choosing the mode:

```sh
lsusb -d 1004:6000
ls -l /dev/ttyACM*
```

On our unit, `sudo lsusb -v -d 1004:6000` showed:

| USB mode | Interfaces | iManufacturer / iProduct indices | Response |
| --- | ---: | --- | --- |
| COM Port | 3 | 4 / 5 | `AT` → `OK`, `AT+CGMM` → `LG-G360` |
| Java Connection | 2 | 3 / 4 | Gammu detected a port, but `AT` timed out |

Treat these descriptor indices as firmware-specific clues. If the port is silent, check the USB mode and close other serial applications. If nothing enumerates, check boot state, timing and the data cable first.

## Export on Ubuntu

Use **Code → Download ZIP**, extract it and open a terminal in the extracted directory. Alternatively, download just [lg_g360.py](lg_g360.py) using **Download raw file**. Use Linux with Python 3.9+ and pySerial 3.5. Install missing packages on Ubuntu:

```sh
sudo apt install python3-serial usbutils
```

Replace `ttyACM0` below with the port you identified. If access is denied, check the group shown by `ls -l /dev/ttyACM0`. Run as a user with serial access; do not make the port world-writable.

```sh
/usr/bin/python3 lg_g360.py /dev/ttyACM0 -o "$HOME/lg-contacts"
```

Choose a **new directory outside the repository** on a local Linux filesystem that supports hard links. The script refuses an existing output path. After two matching reads it creates a private folder with:

- `contacts.txt` — inspect spelling, short numbers and international prefixes here first.
- `contacts.vcf` — import this file into your contacts app. Repeated numbers are kept.

If writing fails, check for a partial set of files and use a different directory on retry. **Keep the cable connected** until the script exits. It temporarily changes the serial character set, not the phonebook. It attempts to restore the previous setting even on error, but cannot do so after a physical disconnect.

## What the script verifies

- It checks the USB ID and exact model on an explicitly selected `ttyACM` port (115200, 8N1, RTS/CTS). It never scans other ports or sends contact write/delete commands.
- `AT+CPBS?` reported `+CPBS: "ME", 72, 1000`. The reader checks all 1,000 slots in groups of 20 because positions can be sparse. It stops on other stores, including SIM (`SM`).
- Our serial character set started as `IRA`. In `UCS2` mode, names arrived as hex UTF-16BE, numbers as plain digits. The parser expects the observed four fields, printable nonempty names and number types 129 or 145. Different firmware may return unsupported rows. Secondary numbers, photos and email were not verified.
- Each read checks the occupied count and distinct slot numbers. The two reads must agree by slot, name and number. Our 72 entries contained 69 distinct numbers. We parsed the original VCF back and compared all name/number pairs.

The original hardware recovery used separate scripts. This combined reader and file writer were tested offline against both saved exchanges and reproduced the original VCF and TXT byte for byte. The published build was not rerun on the handset. The repository contains synthetic tests only. Run them with `/usr/bin/python3 -m unittest -v`.

## Could another phone work?

**Only LG-G360 is verified.** The underlying AT commands are specified by 3GPP TS 27.007 (§5.5, §8.11, §8.12).[3] A shared chipset, brand or USB ID does not imply phonebook access.

For another model, consult its manual first. Only on a positively identified, documented AT interface, check these queries in a serial terminal without requesting any entries:

- `AT` and `AT+CGMM`: does it answer `OK` and identify the expected model?
- `AT+CPBS?` and `AT+CPBS=?`: which store is selected, and is `ME` available?
- `AT+CPBR=?`: does it advertise a slot range? Keep the question mark; a numeric range would request private records.
- `AT+CSCS=?`: is `UCS2` listed?

Even if all succeed, the port settings, first index, name encoding, number format and optional fields can differ. Keep the LG model check in place. A different handset needs a separately tested profile. [Report compatibility on GitHub](https://github.com/denisig8899/lg-g360-contact-recovery/issues/new?template=compatibility.md).

**Never post your exports, raw serial logs, IMEI, serial numbers or encoded contact data.** Hexadecimal names are reversible. The issue template asks only for non-personal diagnostics.

## Sources

[1] https://github.com/ilyakurdyukov/mediatek_flash/issues/3

[2] https://github.com/user-attachments/assets/b39e711e-d65c-4d9c-b60d-dc24f494ccc6

[3] https://www.etsi.org/deliver/etsi_ts/127000_127099/127007/17.08.00_60/ts_127007v170800p.pdf
