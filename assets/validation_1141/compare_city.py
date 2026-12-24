"""Compare one control or candidate per GZDoom session using the #1139 fixtures."""
import argparse
from pathlib import Path
import sys
import zipfile
import psutil

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'assets/validation_siege_capacity'))
from prepare import native, CONFIG

FILES = {
    'view': ['player/CaelumPlayer', 'actors/CaelumPopulationState'],
    'routes': ['world/CaelumBarracasMarch', 'world/CaelumPortDefender'],
    'state': ['survival/CaelumAltitudeService', 'survival/CaelumBreathing'],
    'ambient': ['survival/CaelumThermalEnvironment'],
}
OPTIONS = {'base':0, 'view':1, 'lod':2, 'render':3, 'full':3, 'logic':0,
           'routes':0, 'state':0, 'ambient':0, 'combined':1}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('engine', 'game', 'layer', 'fixtures', 'detail', 'output'):
        parser.add_argument(name, type=Path)
    parser.add_argument('runs', nargs='+', help='mode:repeat')
    parser.add_argument('--official',action='store_true')
    parser.add_argument('--capture',action='store_true')
    parser.add_argument('--inspect',action='store_true',help='Close the opening notice and dump individual outcomes after timing')
    parser.add_argument('--timers', action='store_true', help='Collect nested script costs separately from FPS')
    parser.add_argument('--audit-wind',action='store_true',help='Independently check each cached wind result')
    args = parser.parse_args()
    if args.timers:
        sys.path[:0] = [str(ROOT/'assets'/sub) for sub in ('validation_1139','validation_siege_stalls')]
        import probe
        probe.SCOPES['world/CaelumBarracasMarch'] = ['Destination']
        import timers1040
        scopes = [(source,method) for source,methods in probe.SCOPES.items() for method in methods]
        scopes.append(('survival/CaelumThermalEnvironment','WindBlocked','CaelumThermalShelter'))
    native.CONFIG = CONFIG
    native.ENGINE = args.engine.resolve()
    native.DEFAULT_LAYER = args.layer.resolve()
    native.FIXTURES = args.fixtures.resolve()
    native.CASES['500'] = '500'
    names = {native.ENGINE.name.lower(), 'gzdoom.exe', 'caelum argenteum.exe'}
    native.active_engines = lambda: {p.info['pid'] for p in psutil.process_iter(['name', 'pid'])
                                     if (p.info['name'] or '').lower() in names}
    for case in args.runs:
        mode,index = case.split(':')
        mask = OPTIONS[mode]
        keys = [] if args.official and mode=='base' else ['view']
        if mode in ('full', 'logic', 'combined'):
            keys = list(FILES)
        elif mode in ('routes','state','ambient'):
            keys.append(mode)

        if args.timers:
            current_scopes = scopes.copy()
            if 'ambient' in keys:
                current_scopes.append(('survival/CaelumThermalEnvironment','TraceWind','CaelumThermalShelter'))

        def overlay(read, archive):
            scripts = {}
            for key in keys:
                for script in FILES[key]:
                    name = 'caelum/'+script+'.zs'
                    scripts[name] = (ROOT/'src'/name).read_text(encoding='utf8') if args.timers else (ROOT/'src'/name).read_bytes()
            if args.audit_wind:
                key = 'caelum/survival/CaelumThermalEnvironment.zs'
                raw = scripts[key]
                if isinstance(raw,bytes):
                    raw = raw.decode('utf8')
                guard = 'WindOrigins[slot]==point)return WindResults[slot];'
                assert raw.count(guard)==1
                raw = raw.replace('transient bool StreetWind;', 'transient bool StreetWind; transient int WindProof;')
                scripts[key] = raw.replace(guard, 'WindOrigins[slot]==point){WindProof++;'
                    'if(CaelumThermalShelter.TraceWind(body)!=WindResults[slot])Console.Printf("WIND1141 DIVERGED");'
                    'return WindResults[slot];}')
            if args.timers:
                folder = args.output / f'{mode}-500-r{index}'
                timers1040.SCOPES = current_scopes
                key = 'caelum/actors/CaelumPopulationState.zs'
                if key not in scripts:
                    scripts[key] = read(key)
                timers1040.instrument_all(scripts,read,0,2147483647,folder,counters=False)
            for name, script in scripts.items():
                archive.writestr(name, script)
            if args.detail.is_file():
                with zipfile.ZipFile(args.detail) as detail:
                    for entry in detail.namelist():
                        archive.writestr(entry, detail.read(entry))

        def observer(src):
            if args.timers:
                count = len(current_scopes)
                marker = 'Console.Printf("T985'
                assert src.count(marker) == 1
                src = src.replace(marker, f'for(int j=0;j<{count};j++)Console.Printf("COST1139 %d %d %d %d %.6f",'
                                  'index,start,j,p.Times1040[j],p.Ms1040[j]);\n        '+marker)
            if not args.inspect:
                return src
            probe = Path(__file__).with_name('inspect.zs').read_text(encoding='utf8')
            if args.audit_wind:
                marker = 'let port=CaelumPortSiege.Get();'
                assert probe.count(marker)==1
                probe = probe.replace(marker,'Console.Printf("WIND1141 CHECKED %d",CaelumThermalWorld.Get().WindProof);'+marker)
            start = '    override void WorldTick()'
            assert src.count(start)==1 and src.count('        if (index >= 3) return;')==1
            # The old downward camera clips into the player's hair. Move only the
            # detached inspection camera sideways before choosing local floor Z.
            src = src.replace('let sec = level.PointInSector(pos.XY);',
                              'if(mode==1)pos.X+=2*user.Radius; let sec = level.PointInSector(pos.XY);')
            return src.replace(start,probe+'\n'+start).replace(
                '        if (index >= 3) return;', '''        if (index==3 && step==0)Dump1141();
        if (index >= 3) return;''')

        command = '' if args.official else f'ca_citymask {mask}; ca_cityreport true'
        if args.inspect:
            command += ('; ' if command else '') + 'con_notifytime 0'
        native.run_case(args.game.resolve(), mode, '500', int(index), args.output.resolve(), 300,
                        patches=overlay, observer=observer, render_commands=command,
                        camera_order=[0,1,2], sound=True, renderer_samples=True, camera_captures=args.capture)


if __name__ == '__main__':
    main()
