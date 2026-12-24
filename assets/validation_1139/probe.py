"""Private 500-body Barracas controls, using the #1136 replay and renderer timing layer."""
import argparse
import sys
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'assets' / folder) for folder in
                ('validation_siege_capacity', 'validation_1136', 'validation_siege_stalls', 'generators')]
from prepare import native, CONFIG
from ablate import swap

RENDER = {
    'base': '',
    'sprites': 'r_sprite_distance_cull 1024',
    'lines': 'r_line_distance_cull 1024',
    'shadow': 'r_actorspriteshadow 0',
    'thread': 'gl_multithread false',
    'models': 'r_models false',
    'costs': '', 'threshold': '', 'back': '',
    'fronts': '', 'doors': '', 'work': '', 'signs': '', 'static': '',
    'pitch': '', 'reverse': '', 'render': '',
}


# Reuse the project's isolated method instrumentation. These timings are inclusive.
SCOPES = {
    'survival/CaelumThermalRuntime': ['NPCStep'],
    'survival/CaelumThermalMotion': ['Physics', 'Path'],
    'survival/CaelumThermalEnvironment': ['Sample'],
    'survival/CaelumThermalService': ['Advance', 'Integrate'],
    'survival/CaelumThermalBody': ['Refresh'],
    'survival/CaelumAltitudeService': ['Update'],
    'survival/CaelumBreathing': ['UpdateSound', 'ActorFactor'],
    'actors/CaelumCombatActor': ['CollidedWith', 'ThermalTryMove', 'ResourceRecoveryActive',
                                 'UpdateCombatHealthEffects', 'UpdateActorOffensiveStatistics',
                                 'UpdateCombatResourceRecovery'],
    'actors/CaelumCommunication': ['Pulse'],
    'actors/CaelumVisualPerception': ['Acquire', 'SampleSight'],
    'world/CaelumPortSiege': ['Tick', 'Pulse', 'WalkTo'],
    'world/CaelumPortDefender': ['AdvanceDeployment'],
    'world/CaelumFormation': ['RememberRoute', 'Refresh', 'Follow', 'Layout'],
    'world/CaelumWorldClock': ['AdvanceOnMap'],
}


def timed_scripts(read, folder):
    import timers1040
    population = 'caelum/actors/CaelumPopulationState.zs'
    scripts = {population: read(population)}
    timers1040.SCOPES = [(source, method) for source, methods in SCOPES.items() for method in methods]
    timers1040.instrument_all(scripts, read, 0, 2147483647, folder, counters=False)
    return scripts


def execute(args, mode, repeat):
    pitches = (0, 46, 47, 89) if mode in ('pitch', 'reverse') else ()
    if mode in ('threshold', 'back'):
        pitches = (40, 41, 42)
    groups = {'fronts': 'CA454Facade31800', 'doors': 'CaelumHouseDoorVisual',
              'work': 'CaelumCraftingStation', 'signs': 'CaelumShopSign'}
    hide = list(groups.values()) if mode == 'static' else ([groups[mode]] if mode in groups else [])
    views = native.VIEWS
    if pitches:
        native.VIEWS = tuple('down_'+str(angle) for angle in pitches)
    order = list(range(len(pitches))) if pitches else [0, 1, 2]
    if mode in ('reverse', 'back'):
        order.reverse()

    def patches(read, archive):
        if mode == 'costs':
            folder = args.output / f'{mode}-500-r{repeat}'
            for path, script in timed_scripts(read, folder).items():
                archive.writestr(path, script)

    def observe(src):
        if hide:
            # A single bounded diagnostic pass per named category, before any timed window.
            trial = 'Age++;\n        if(Age==1){'
            for group in hide:
                trial += ('{let it=ThinkerIterator.Create("'+group+'");int count=0; Actor item;'
                          'while((item=Actor(it.Next()))!=null){item.bInvisible=true; count++;}'
                          'Console.Printf("MASK1139 '+group+' %d",count);}')
            src = swap(src, 'Age++;', trial+'}')

        if mode == 'costs':
            count = sum(map(len, SCOPES.values()))
            src = swap(src, 'Console.Printf("T985',
                       f'for(int j=0;j<{count};j++)Console.Printf("COST1139 %d %d %d %d %.6f",'
                       'index,start,j,p.Times1040[j],p.Ms1040[j]);\n        Console.Printf("T985')
        if pitches:
            src = swap(src, 'if (mode == 2)', 'if (mode == -1)')
            src = swap(src, 'View.Pitch = mode == 1 ? 89 : 0;',
                       'static const int tilt[] = {'+','.join(map(str, pitches))+'}; View.Pitch=tilt[mode];')
        return src

    if mode not in RENDER:
        raise ValueError(mode)
    command = RENDER[mode]
    try:
        native.run_case(args.game.resolve(), mode, '500', repeat, args.output.resolve(), 300,
                        patches=patches, observer=observe, render_commands=command,
                        camera_order=order, sound=True,
                        renderer_samples=bool(pitches or hide) or mode in ('render', 'models'))
    finally:
        native.VIEWS = views


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('engine', 'game', 'layer', 'fixtures', 'output'):
        parser.add_argument(name, type=Path)
    parser.add_argument('runs', nargs='+', help='mode:repeat')
    args = parser.parse_args()
    native.CONFIG = CONFIG
    native.ENGINE = args.engine.resolve()
    native.DEFAULT_LAYER = args.layer.resolve()
    native.FIXTURES = args.fixtures.resolve()
    native.CASES['500'] = '500'
    names = {native.ENGINE.name.lower(), 'gzdoom.exe', 'caelum argenteum.exe'}
    native.active_engines = lambda: {p.info['pid'] for p in psutil.process_iter(['name', 'pid'])
                                     if (p.info['name'] or '').lower() in names}
    for item in args.runs:
        mode, repeat = item.split(':')
        execute(args, mode, int(repeat))


if __name__ == '__main__':
    main()
