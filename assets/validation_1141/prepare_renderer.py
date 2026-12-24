"""Build an isolated city renderer with the project's verified #435 tool archives."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
LEGACY = HERE.parent/'validation_v5_12_7'
ROOT = HERE.parents[1]


def digest(p):
    with p.open('rb') as data:
        h = sha256()
        for chunk in iter(lambda: data.read(1 << 20), b''):
            h.update(chunk)
        return h.hexdigest()


def build(tools, destination, motor):
    # Never place the private build under the official launcher's integrity root.
    dest = destination.resolve()
    if dest == motor or motor in dest.parents:
        raise ValueError('Choose a new isolated build directory')
    spec = json.loads((LEGACY/'engine-timer-results.json').read_bytes())
    archives = [(tools/'compiler.7z', spec['msvcrt_provenance'])]
    archives.extend((tools[v['file']],v) for v in spec['tool_provenance'][1:])
    for path, item in archives:
        if digest(path) != item['sha256']:
            raise ValueError(f'Archive mismatch: {path}')
    dest.mkdir(parents=True, exist_ok=False)
    subprocess.run(['tar.exe','-xf',str(archives[0][0]),'-C',str(dest)],check=True)
    for path,_ in archives[1:]:
        with zipfile.ZipFile(path) as z:
            z.extractall(dest)
    source = dest/'gzdoom-g4.14.2'
    env = os.environ.copy()
    env['GIT_CEILING_DIRECTORIES'] = str(dest)
    compiler = dest/'mingw64/bin'
    env['PATH'] = os.pathsep.join([str(compiler),str(dest/'cmake-3.31.10-windows-x86_64/bin'),env['PATH']])
    for patch in (LEGACY/'engine_timer.patch',HERE/'city-render.patch'):
        subprocess.run(['git','apply','--no-index',str(patch)],cwd=source,env=env,check=True)
    output = dest/'native'
    cmake = str(dest/'cmake-3.31.10-windows-x86_64/bin/cmake.exe')
    lib = (source/'bin/windows').as_posix()
    subprocess.run([cmake,'-S',str(source),'-B',str(output),'-G','MinGW Makefiles',
                    '-DCMAKE_BUILD_TYPE=Release',f'-DZMUSIC_INCLUDE_DIR={lib}/zmusic/include',
                    f'-DZMUSIC_LIBRARIES={lib}/zmusic/64bit/zmusic.lib',f'-DVPX_INCLUDE_DIR={lib}/vpx/include',
                    f'-DVPX_LIBRARIES={lib}/vpx/lib/64/libvpx.lib','-DDYN_OPENAL=ON'],env=env,check=True)
    (source/'src/gitinfo.h').write_bytes(b'// 0\n#define GIT_DESCRIPTION "g4.14.2-ca1141"\n#define GIT_HASH "0"\n#define GIT_TIME ""\n')
    subprocess.run([cmake,'--build',str(output),'--parallel','12'],env=env,check=True)
    private = dest/'Motor'
    private.mkdir()
    files = [output/'gzdoom.exe']
    files.extend(compiler/name for name in ('libgcc_s_seh-1.dll','libstdc++-6.dll','libwinpthread-1.dll'))
    files.extend(motor/name for name in ('game_support.pk3','game_widescreen_gfx.pk3','gzdoom.pk3',
                                         'lights.pk3','brightmaps.pk3','openal32.dll','sndfile.dll','zmusic.dll'))
    for f in files:
        shutil.copyfile(f,private/f.name)
    print('Local review engine',private/'gzdoom.exe',digest(private/'gzdoom.exe'))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('archives','destination','motor'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    build(args.archives.resolve(),args.destination,args.motor.resolve())
