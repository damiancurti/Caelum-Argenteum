"""Run controlled 500-census Barracas trials. Never change the game or the checkpoint."""
import argparse
import io
from pathlib import Path
import sys
import zipfile

import psutil

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'assets' / name) for name in
                ('validation_siege_capacity', 'validation_siege_groups', 'generators')]
from prepare import native, CONFIG
import detail

MODES = ('base', 'tiers', 'select', 'no1133', 'hidden', 'notick', 'native',
         'nothermal', 'nomodels', 'nolamps', 'half', 'nosound', 'stats', 'sight', 'profile')


def swap(src, anchor, replacement):
    if src.count(anchor) != 1:
        raise ValueError(f"Expected one occurrence of {anchor!r}")
    return src.replace(anchor, replacement)


# Consecutive inclusive intervals. Sampling perception separately measures a nested cost.
SEAMS = (
    '        if(health>0 && ((CurSector!=null && CurSector.lightlevel<CaelumLightData.CLEAR_AIM)',
    '        if(VisualEvidence==null && !IsCaelumMassDiagnosticActor())',
    '        MigrateNativeFrozenDeathState();',
    '        CaelumAltitudeService.Update(self);',
    '        CaelumCommunication.Pulse(self);',
    '        CaelumCompanionMotion.Tick(self);',
    '        Super.Tick();\n        if(held &&',
    '        if(held && !sleeping && !bolasFreeze &&',
    '        CaelumThermalMotion.Physics(self,thermalBefore,',
    '        CaelumDemonService.UpdatePotions(self);',
    '        UpdateCombatHealthEffects();\n        //',
    '        UpdateActorOffensiveStatistics(true);\n        UpdateCombatResourceRecovery(sleeping);',
    '        UpdateCombatResourceRecovery(sleeping);',
    '        if (CombatLucidityPhysicalStunRemaining > 0.0)\n        {',
)
LABELS = ('clock', 'vision', 'presence', 'setup', 'breath', 'services', 'motion_setup',
          'native_states', 'post_native', 'thermal', 'contacts', 'health', 'offense',
          'resources', 'sample_ms', 'sample_calls')


def profile(body, read, z):
    path = 'caelum/actors/CaelumVisualPerception.zs'
    anchor = '    static Actor,bool,bool SampleCandidate(CaelumCombatActor observer)\n    {'
    timed = anchor + """
        double before=MSTimeF();
        Actor found;
        bool visible,contact;
        [found,visible,contact]=MeasuredCandidate(observer);
        if(observer!=null)
        {
            observer.Cost1136[14]+=MSTimeF()-before;
            observer.Cost1136[15]+=1;
        }
        return found,visible,contact;
    }
    static Actor,bool,bool MeasuredCandidate(CaelumCombatActor observer)
    {"""
    z.writestr(path, swap(read(path), anchor, timed))
    tick = '    override void Tick()\n    {'
    pre, code = body.split(tick)
    # Insert from the end so adjacent source lines remain identifiable.
    marks = [code.index(s) for s in SEAMS]
    if marks != sorted(set(marks)):
        raise ValueError(marks)
    for i, pos in reversed(list(enumerate(marks))):
        line = f'        stamp=MSTimeF();Cost1136[{i}]+=stamp-mark1136;mark1136=stamp;\n'
        code = code[:pos] + line + code[pos:]
    return (pre + '    transient double Cost1136[16];\n' + tick +
            '\n        double stamp=0,mark1136=MSTimeF();' + code)


def mark_costs(src):
    src = swap(src, 'int a = 0,', 'double cost[16]; int a = 0,')
    for key, actor in (('a++; sx', 'e.Body'), ('d++; sx', 'body')):
        src = swap(src, key, f'for(int j=0;j<16;j++)cost[j]+={actor}.Cost1136[j];' + key)
    return swap(src, 'Console.Printf("T985',
                'for(int j=0;j<16;j++)Console.Printf("COST1136 %d %d %d %.6f",index,start,j,cost[j]);\n'
                '        Console.Printf("T985')


def run(args, mode, repeat):
    game = args.game.resolve()
    output = args.output.resolve()
    actors = 'caelum/actors/CaelumCombatActor.zs'
    tiers = mode in ('tiers', 'select')
    tick = '    override void Tick()\n    {'
    if tiers:
        data = io.BytesIO()
        with native.FixtureArchive(data, 'w') as derived, zipfile.ZipFile(game) as source:
            classes = detail.write_tiers(derived, source)

    def patches(read, z):
        body = read(actors)
        if mode == 'profile':
            body = profile(body, read, z)
        if tiers:
            body = detail.tier_script(body)
            if mode == 'select':
                body = swap(body, '        TrialTier=tier;', '        TrialTier=tier; return;')
            with zipfile.ZipFile(data) as derived:
                for name in derived.namelist():
                    z.writestr(name, derived.read(name))
        if mode == 'no1133':
            p = 'caelum/world/CaelumScenery.zs'
            z.writestr(p, swap(read(p), 'if(sample.DuskHour>sample.DawnHour)',
                               'if(false && sample.DuskHour>sample.DawnHour)'))
            q = 'caelum/actors/CaelumVisualPerception.zs'
            z.writestr(q, swap(read(q), 'double light=CaelumLighting.Effective(observer,candidate);',
                               'double light=candidate.CurSector==null?0.:Clamp(double(candidate.CurSector.lightlevel),0.,255.);'))
            body = swap(body, 'if(health>0 && ((CurSector!=null && CurSector.lightlevel<CaelumLightData.CLEAR_AIM)',
                        'if(false && ((CurSector!=null && CurSector.lightlevel<CaelumLightData.CLEAR_AIM)')
            body = swap(body, '* CaelumLighting.Accuracy(self,Target)', '* 1.0')
        if mode in ('native', 'hidden', 'notick'):
            skip = {'native': 'if(level.MapName=="MAP03"){Super.Tick();return;}',
                    'hidden': 'bInvisible=true;', 'notick': 'if(level.MapName=="MAP03")return;'}
            body = swap(body, tick, tick+'\n        '+skip[mode])
        if mode == 'nothermal':
            body = body.replace('CaelumThermalRuntime.NPCStep(self);', '')
            body = swap(body, 'CaelumThermalMotion.Physics(self,thermalBefore,prePhysicsVelocity,thermalGrounded,thermalPropulsion,thermalSector,thermalSupport,thermalSupportHeight);', '')
        if mode == 'stats':
            body = swap(body, '        UpdateActorOffensiveStatistics(true);\n        UpdateCombatResourceRecovery(sleeping);', '')
        if mode == 'sight':
            q = 'caelum/actors/CaelumVisualPerception.zs'
            anchor = 'static Actor,bool,bool SampleCandidate(CaelumCombatActor observer)\n    {'
            z.writestr(q, swap(read(q), anchor, anchor+'\n        if(level.MapName=="MAP03")return null,false,false;'))
        if body != read(actors):
            z.writestr(actors, body)

    def observer(src):
        if mode == 'profile':
            return mark_costs(src)
        if not tiers:
            return src
        src = classes + src
        src = src.replace('int a = 0,', 'int tiers[5]; int a = 0,')
        src = src.replace('a++; sx', 'tiers[e.Body.TrialTier]++; a++; sx')
        src = src.replace('d++; sx', 'tiers[body.TrialTier]++; d++; sx')
        return src.replace('Console.Printf("T985',
                           'Console.Printf("TIERS %d %d %d %d %d",tiers[0],tiers[1],tiers[2],tiers[3],tiers[4]);Console.Printf("T985')

    command = {'nomodels': 'r_models false', 'nolamps': 'gl_lights false', 'half': 'vid_scalefactor 0.5'}.get(mode, '')
    native.run_case(game, mode, '500', repeat, output, 300, patches=patches,
                    observer=observer, render_commands=command, camera_order=[0, 1, 2],
                    sound=mode != 'nosound', expected_resolution='640 x 360' if mode == 'half' else '1280 x 720')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('engine', 'game', 'layer', 'fixtures', 'output'):
        parser.add_argument(field, type=Path)
    parser.add_argument('runs', nargs='+', help='mode:repeat with a fresh number per mode')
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
        if mode not in MODES:
            raise ValueError(mode)
        run(args, mode, int(repeat))


if __name__ == '__main__':
    main()
