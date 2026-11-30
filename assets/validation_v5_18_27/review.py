"""Open the animal exhibits, using the game assets and a dedicated review profile."""
import ctypes
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from exhibit import ANIMALS, COUNT, OUT, ROOT, build

def play(game, qa=False, initial=0):
    folder=OUT / ('prueba' if qa else 'visita')
    folder.mkdir(exist_ok=True)
    engine=os.environ.get('GZDOOM_EXE',r'C:\Program Files (x86)\GZDoom\gzdoom.exe')
    cfg=folder/'controles.cfg'
    commands=['r_drawplayersprites false','screenblocks 12','snd_mastervolume 0',
              'crosshair 0','con_notifytime 0','vid_fps 0','bind q quit', 'bind f "netevent fauna_giro 1"', 'bind l "netevent fauna_giro 2"', 'bind t "netevent fauna_giro 0"',
              *(f'bind {key} "netevent fauna_ver {i}"' for i,key in enumerate(["0","1","2","3","4","5","6","7","8","9","f10","f11","f12"][:COUNT+1]))]
    seq=['wait 60',f'netevent fauna_ver {initial}']
    if qa:
        for i in range(COUNT+1):
            if i:seq.append(f'netevent fauna_ver {i}')
            seq.extend(['wait 6',f'screenshot vista{i}.png','wait 3'])
        for i in (4,6,*range(7,COUNT+1)):
            seq.append(f'netevent fauna_ver {i}')
            for angle in range(3):
                seq.extend([f'netevent fauna_giro {angle}','wait 8',f'screenshot animal{i}-{angle}.png','wait 2'])
        seq+=['quit']
    cfg.write_text('\n'.join([*commands,'; '.join(seq)])+'\n','utf8')
    ini=folder/'galeria.ini'
    if not ini.exists():
        ini.write_text('[GlobalSettings]\nvid_fullscreen=false\nvid_preferbackend=1\nvid_activeinbackground=true\ni_pauseinbackground=false\nlanguage=es\nsnd_mastervolume=0\n','utf8')
    log=folder/('motor-'+str(time.time_ns())+'.log')
    args=[engine,'-noautoload','-nosound','-window','-width','1280','-height','720','-config',str(ini),'-savedir',str(folder),
          '-iwad',str(game),'-file',str(OUT/'faunario.pk3'),'+logfile',str(log),'+map','FAUNARIO','+exec',str(cfg)]
    with (folder/'consola.log').open('wb') as output:
        proc=subprocess.Popen(args,cwd=folder,stdout=output,stderr=output)
        until=time.monotonic()+100
        while proc.poll() is None:
            if qa:
                contents=log.read_text('utf8',errors='replace') if log.exists() else ''
                if any(x in contents for x in ('Script error','VM execution aborted','Execution could not continue','Fatal error')) or time.monotonic()>until:
                    proc.terminate()
                    break
            time.sleep(.35)
        status=proc.wait()
    if qa:
        report=log.read_text('utf8',errors='replace')
        views=re.findall(r'FAUNARIO view=(\d+) exhibits=(\d+)',report)
        shots=[f'vista{i}.png' for i in range(COUNT+1)]+[f'animal{i}-{angle}.png' for i in (4,6,*range(7,COUNT+1)) for angle in range(3)]
        fresh=all(f'Captured {shot}' in report and (folder/shot).is_file() for shot in shots)
        if status or not fresh or views!=[(str(i),str(COUNT)) for i in [*range(COUNT+1),*(k for k in (4,6,*range(7,COUNT+1)) for _ in range(4))]]:
            raise RuntimeError(f'{log}: {views}\n{report[-1400:]}')
        print('Verificadas la sala, todas las vistas y los ángulos frontal, lateral y de tres cuartos.',flush=True)
    elif status:
        print(f'GZDoom terminó con código {status}. Registro: {log}',flush=True)

def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game',type=Path)
    parser.add_argument('--prueba',action='store_true')
    parser.add_argument('--animal',type=int,choices=range(COUNT+1),default=0)
    args=parser.parse_args()
    version=re.search(r'Current release:\s*(\d+\.\d+\.\d+[a-z]?)',(ROOT/'README.md').read_text('utf8'))[1]
    game=(args.game or ROOT/f'build/CaelumArgenteum-{version}-animales/caelum_argenteum.ipk3').resolve()
    if not game.is_file() and not args.game:
        subprocess.run([sys.executable,str(ROOT/'build_release.py'),'--output',str(game.parent)],check=True)
    build(game)
    if args.prueba:
        play(game,True)
        return
    wake=ctypes.windll.kernel32.SetThreadExecutionState
    wake.argtypes=[ctypes.c_uint];wake.restype=ctypes.c_uint
    wake(0x80000001)
    try:
        print('CAELUM ARGENTEUM · GALERÍA DE ANIMALES\n',flush=True)
        print('0  Sala completa')
        for i,(name,*_) in enumerate(ANIMALS,1):
            print(f'{i}  {name}')
        print('\nEn el juego podés caminar, usar 0–9 o F10–F12 para acercarte y pulsar Q para volver acá.\nAudio apagado.',flush=True)
        print('F = frente   L = lateral   T = tres cuartos',flush=True)
        play(game,initial=args.animal)
        while True:
            try:
                cmd=input('\nEnter para reabrir, 1–12 para elegir un animal, o salir > ').strip().lower()
            except (EOFError,KeyboardInterrupt):
                break
            if cmd in ('q','salir'):
                break
            if cmd=='' or cmd in {str(i) for i in range(COUNT+1)}:
                play(game,initial=int(cmd or '0'))
            else:
                print('Usá un número de 0 a 12, Enter o salir.')
    finally:
        wake(0x80000000)
if __name__=='__main__':
    main()
