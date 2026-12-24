"""Native MAP01 water checks with the real GZDoom actor, inventory and ship classes."""
import argparse
from pathlib import Path
import re
import struct
import shutil
import sys
import time
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'assets/validation_urban_door_visibility'),
                str(ROOT / 'assets/validation_v5_18_30')]
from check_street_views import run_private
from native_window import keep_display_on, release_display


def salt_map(data):
    # Only change the water metadata in the temporary copy of this UDMF.
    n, offset = struct.unpack_from('<ii', data, 4)
    if n != 3 or data[12:18] != b'namesp' or data[offset+24:offset+31] != b'TEXTMAP':
        raise ValueError("MAP01 container changed")
    text = data[12:offset]
    new = text.replace(b'user_ca_potable_water=1;', b'user_ca_water_quality=2;')
    if len(new) != len(text) or new == text:
        raise ValueError("MAP01 quality keys changed")
    return data[:12] + new + data[offset:]


def records(log):
    rows = {}
    for line in log.splitlines():
        if not line.startswith("HYDRO "):
            continue
        words = line.split()
        key = (words[1], *(int(w) for w in words[2:] if '=' not in w))
        rows[key] = {w.split('=')[0]: float(w.split('=')[1]) for w in words if '=' in w}
    return rows


def check(r, salt):
    rho = r['POOL',]['rho']
    assert rho == (1025 if salt else 1000)
    assert r['IMPULSE', 0]['vz'] > 0 > r['IMPULSE', 1]['vz']
    assert r['IMPULSE', 2]['vz'] < 0
    assert r['AIR', 175]['air'] < r['AIR', 0]['air']
    assert r['AIR', 350]['air'] > r['AIR', 175]['air']
    end = [r['BODY', 1050, j] for j in range(8)]
    assert end[1]['z'] > -10 and end[2]['z'] <= -255
    assert abs(end[1]['z'] - end[3]['z']) < 0.1
    assert r['CORPSES', 35] == r['CORPSES', 1050]
    assert r['CORPSES', 35]['full'] > 0 == r['CORPSES', 35]['empty']
    assert end[4]['corpse'] and end[5]['corpse']
    assert end[4]['z'] > -96 > end[5]['z']
    assert end[6]['z'] == end[7]['z'] == -96
    vessels = [r['HULL', 1050, i] for i in range(4)]
    for ship in vessels[:3]:
        assert abs(ship['water']*rho / ship['kg'] - 1) < 0.01, ship
        assert abs(ship['vz']) < 0.02, ship
    assert vessels[3]['water']*rho < vessels[3]['kg']
    assert vessels[3]['draft'] > 62/32 > vessels[2]['draft'] > vessels[1]['draft'] > vessels[0]['draft']


def run(engine, game, out, salt, restore=None):
    out.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(out/'probe.pk3', 'x') as overlay:
        overlay.writestr('ZSCRIPT', (HERE/'pool.zs').read_bytes())
        overlay.writestr('MAPINFO', 'gameinfo { AddEventHandlers="CA1135Pool" }\n')
        if salt:
            with zipfile.ZipFile(game) as base:
                overlay.writestr('maps/MAP01.wad', salt_map(base.read("maps/MAP01.wad")))
    config = out/'native.ini'
    config.write_text("""[GlobalSettings]
vid_vsync=false
vid_maxfps=0
cl_capfps=false
vid_preferbackend=1
r_models=true
vid_fullscreen=false
vid_activeinbackground=true
vid_lowerinbackground=false
i_pauseinbackground=false
win_w=1296
win_h=759
vid_defwidth=1280
vid_defheight=720
snd_mastervolume=0.05
use_mouse=false
show_messages=false
""")
    commands = out/'run.cfg'
    if restore:
        shutil.copyfile(restore, out/'underwater.zds')
        entry = ['-loadgame', 'underwater.zds']
        commands.write_text("wait 110; quit\n")
    else:
        entry = ['+map', 'MAP01']
        save = "wait 150; save submerged; wait 1010" if not salt else "wait 1160"
        commands.write_text(f"con_notifytime 0; show_messages 0; {save}; quit\n")
    log = out/'engine.log'
    cmd = [str(engine), '-iwad', str(game), '-file', str(out/'probe.pk3'), '-noautoload',
           '-nomouse', '-rngseed', '428', '-window', '-width', '1280', '-height', '720',
           '-config', str(config), '-savedir', str(out), '+logfile', str(log), *entry, '+exec', str(commands)]
    keep_display_on()
    try:
        rc = run_private(cmd, out, log, time.monotonic()+120)
    finally:
        release_display()
    text = (out/'process.log').read_text(errors='replace')
    if restore:
        if rc or "HYDRO HULL 140 3" not in text:
            raise RuntimeError(text[-1500:])
        return records(text)
    if rc or 'HYDRO HULL 1050 3' not in text or re.search('VM execution aborted|Script error', text):
        raise RuntimeError(text[-1750:])
    result = records(text)
    check(result, salt)
    print("PASS", out.name, result['POOL',], [result['HULL', 1050, i]['draft'] for i in range(4)])
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ['engine', 'game', 'out']:
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    fresh, sea = [run(args.engine.resolve(), args.game.resolve(), args.out.resolve()/label, salted)
                  for label, salted in [('fresh', False), ('salt', True)]]
    for i in range(3):
        assert sea['HULL', 1050, i]['draft'] < fresh['HULL', 1050, i]['draft']
    assert sea['IMPULSE', 0]['vz'] > fresh['IMPULSE', 0]['vz']
    restored = run(args.engine.resolve(), args.game.resolve(), args.out.resolve()/'restored',
                   False, args.out.resolve()/'fresh/submerged.zds')
    for key in ([('BODY', 140, j) for j in range(8)] + [('HULL', 140, i) for i in range(4)]
                + [('AIR', 140), ('CORPSES', 140)]):
        assert fresh[key] == restored[key], (key, fresh[key], restored[key])
    print('PASS save/load match at +140 tics')
