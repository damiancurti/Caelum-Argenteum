"""Replay unmodified and disconnected-sector maps. Each layout has its own save."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import zipfile

import psutil
from probe import native, CONFIG
from prepare import prepare


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('engine', 'game', 'layer', 'fixtures', 'output'):
        parser.add_argument(key, type=Path)
    parser.add_argument('runs', nargs='+', help='original:peace:1 or split:500:1')
    args = parser.parse_args()
    game, output = args.game.resolve(), args.output.resolve()
    native.CONFIG = CONFIG
    native.ENGINE = args.engine.resolve()
    native.DEFAULT_LAYER = args.layer.resolve()
    native.CASES['500'] = '500'
    names = {native.ENGINE.name.lower(), 'gzdoom.exe', 'caelum argenteum.exe'}
    native.active_engines = lambda: {p.info['pid'] for p in psutil.process_iter(['name', 'pid'])
                                     if (p.info['name'] or '').lower() in names}
    variant = (output/'split.wad').read_bytes()
    report = json.loads((output/'partition.json').read_bytes())
    assert report['variant_sha256'] == sha256(variant).hexdigest()
    with zipfile.ZipFile(game) as base:
        assert report['original_sha256'] == sha256(base.read('maps/MAP03.wad')).hexdigest()

    def inject(read, archive):
        archive.writestr('maps/MAP03.wad', variant)

    admissions = native.write_admissions

    def prepare_split(read, archive, a, d):
        admissions(read, archive, a, d)
        inject(read, archive)

    for command in args.runs:
        mode, case, repeat = command.split(':')
        assert mode in ('original', 'split') and case in ('peace', '500')
        split = mode == 'split'
        native.FIXTURES = (output/'saves') if split else args.fixtures.resolve()
        if split and case == '500' and not (native.FIXTURES/'500/mature.zds').is_file():
            # Never try to load a save into a map with different sector indices.
            native.write_admissions = prepare_split
            try:
                prepare(game, native.FIXTURES, 500)
            finally:
                native.write_admissions = admissions
        native.run_case(game, mode, case, int(repeat), output, 300, patches=inject if split else None,
                        sound=True, renderer_samples=True)


if __name__ == '__main__':
    main()
