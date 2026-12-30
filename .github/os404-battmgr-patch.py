#!/usr/bin/env python3
"""Patch UniXNU-sheng for the OS4.0.4.0.XNXCNXM ADSP battmgr property table.

Upstream calibrates the board property IDs against the OS3.0.305/306 and
OS4.0.2x line. Issue #259 (read-only objdump on the stock
qti_battery_charger.ko) shows that on OS4.0.4.0.XNXCNXM every property from
0xa5 up shifts by one:

    slave_authentic   0xa5 -> 0xa6   (both ShengBattmgr.c and ShengChargeAuth.c)
    fg2_rm            0xa6 -> 0xa7
    fg2_fcc           0xa7 -> 0xa8
    keyboard_plugin   0xe4 -> 0xe5

Symptoms when the table is wrong on a 4.0.4 base: the second fuel gauge reads
nothing (percentage roughly half, no time estimate, "Maximum Capacity: —",
"Condition: Service Recommended"), the slave cell never reads as authenticated
so the charger stays at the low-voltage tail, and a newly attached USB-C
charger is not detected while the keyboard cover is on.

Usage: os404-battmgr-patch.py <device-repo-root>
"""
import sys
import pathlib

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'device')

EDITS = [
    ('package/ShengBattmgr.c', [
        ('[BmSlaveAuthentic] = {SHENG_BATTMGR_OP_BOARD_GET, 0xa5, 1}',
         '[BmSlaveAuthentic] = {SHENG_BATTMGR_OP_BOARD_GET, 0xa6, 1}'),
        ('[BmGauge2Remaining] = {SHENG_BATTMGR_OP_BOARD_GET, 0xa6, 0}',
         '[BmGauge2Remaining] = {SHENG_BATTMGR_OP_BOARD_GET, 0xa7, 0}'),
        ('[BmGauge2Full] = {SHENG_BATTMGR_OP_BOARD_GET, 0xa7, 0}',
         '[BmGauge2Full] = {SHENG_BATTMGR_OP_BOARD_GET, 0xa8, 0}'),
    ]),
    ('package/ShengBattmgr.h', [
        ('#define SHENG_BATTMGR_KEYBOARD_PLUGIN 0xe4u',
         '#define SHENG_BATTMGR_KEYBOARD_PLUGIN 0xe5u'),
    ]),
    ('package/ShengChargeAuth.c', [
        ('SlaveAuthentic = 0xa5,',
         'SlaveAuthentic = 0xa6,'),
    ]),
]


def apply(path, mapping):
    text = path.read_text()
    for old, new in mapping:
        hits = text.count(old)
        if hits != 1:
            raise SystemExit(f'{path}: expected exactly one match for {old!r}, got {hits}')
        text = text.replace(old, new)
    path.write_text(text)
    for old, new in mapping:
        print(f'{path.name}: {old} -> {new}')


for rel, mapping in EDITS:
    target = root / rel
    if not target.exists():
        raise SystemExit(f'missing {target}')
    apply(target, mapping)

print('--- patched table ---')
for line in (root / 'package/ShengBattmgr.c').read_text().split('\n'):
    if 'BmGauge2' in line or 'BmSlaveAuthentic' in line:
        print(line.strip())
for line in (root / 'package/ShengBattmgr.h').read_text().split('\n'):
    if 'SHENG_BATTMGR_KEYBOARD_PLUGIN' in line:
        print(line.strip())
for line in (root / 'package/ShengChargeAuth.c').read_text().split('\n'):
    if 'SlaveAuthentic' in line:
        print(line.strip())
