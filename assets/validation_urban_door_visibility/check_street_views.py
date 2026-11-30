"""Take reproducible residential street-level screenshots in a private Windows desktop."""
import argparse
import json
import ctypes
from ctypes import wintypes
import os
import math
import msvcrt
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import zipfile

ENGINE=Path(os.environ.get("GZDOOM_EXE",r"C:\Program Files (x86)\GZDoom\gzdoom.exe"))
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'assets/validation_v5_18_29'))
from check_urban_houses import textmap, things


class Startup(ctypes.Structure):
    _fields_=[('cb',wintypes.DWORD),('lpReserved',wintypes.LPWSTR),('lpDesktop',wintypes.LPWSTR),('lpTitle',wintypes.LPWSTR),
              *((n,wintypes.DWORD) for n in ('dwX','dwY','dwXSize','dwYSize','dwXCountChars','dwYCountChars','dwFillAttribute','dwFlags')),
              ('wShowWindow',wintypes.WORD),('cbReserved2',wintypes.WORD),('lpReserved2',ctypes.c_void_p),
              ('hStdInput',wintypes.HANDLE),('hStdOutput',wintypes.HANDLE),('hStdError',wintypes.HANDLE)]


class ProcessInfo(ctypes.Structure):
    _fields_=[('hProcess',wintypes.HANDLE),('hThread',wintypes.HANDLE),('processID',wintypes.DWORD),('threadID',wintypes.DWORD)]


def run_private(command,out,log,deadline):
    user=ctypes.WinDLL("user32",use_last_error=True)
    user.CreateDesktopW.argtypes=[wintypes.LPCWSTR,wintypes.LPCWSTR,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p]
    user.CreateDesktopW.restype=wintypes.HANDLE
    user.CloseDesktop.argtypes=[wintypes.HANDLE];user.CloseDesktop.restype=wintypes.BOOL
    handle=user.CreateDesktopW("CaelumUrbanDoorQA",None,None,0,0x10000000,None)
    if not handle:raise ctypes.WinError(ctypes.get_last_error())
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateProcessW.argtypes=[wintypes.LPCWSTR,wintypes.LPWSTR,ctypes.c_void_p,ctypes.c_void_p,wintypes.BOOL,
                                    wintypes.DWORD,ctypes.c_void_p,wintypes.LPCWSTR,ctypes.POINTER(Startup),ctypes.POINTER(ProcessInfo)]
    kernel.CreateProcessW.restype=wintypes.BOOL
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    kernel.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
    kernel.GetExitCodeProcess.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]
    kernel.TerminateProcess.argtypes=[wintypes.HANDLE,wintypes.UINT]
    info=ProcessInfo();startup=Startup();startup.cb=ctypes.sizeof(startup)
    startup.lpDesktop=r"winsta0\CaelumUrbanDoorQA";startup.dwFlags=0x101;startup.wShowWindow=4
    try:
        with (out/'process.log').open('wb') as stream,open(os.devnull,'rb') as stdin:
            for st in (stream,stdin):os.set_handle_inheritable(msvcrt.get_osfhandle(st.fileno()),True)
            startup.hStdInput=msvcrt.get_osfhandle(stdin.fileno())
            startup.hStdOutput=startup.hStdError=msvcrt.get_osfhandle(stream.fileno())
            cmd=ctypes.create_unicode_buffer(subprocess.list2cmdline(command))
            if not kernel.CreateProcessW(None,cmd,None,None,True,0x08000000,None,str(out),ctypes.byref(startup),ctypes.byref(info)):
                raise ctypes.WinError(ctypes.get_last_error())
            while kernel.WaitForSingleObject(info.hProcess,200)==258:
                tail=log.read_text('utf8',errors='replace')[-3000:] if log.exists() else ''
                if any(t in tail for t in ('Execution could not continue','VM execution aborted','Script error','CA956 FAIL')) or time.monotonic()>deadline:
                    kernel.TerminateProcess(info.hProcess,2);kernel.WaitForSingleObject(info.hProcess,10000);break
            result=wintypes.DWORD();kernel.GetExitCodeProcess(info.hProcess,ctypes.byref(result));return result.value
    finally:
        if info.hThread:kernel.CloseHandle(info.hThread)
        if info.hProcess:kernel.CloseHandle(info.hProcess)
        user.CloseDesktop(handle)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path);parser.add_argument("out",type=Path)
    parser.add_argument("map",help="MAP03, CABAIRES, CABARRAS, CABAPLAN or a numbered atlas city")
    parser.add_argument("--view",action="append",default=[],help="unit,distance,angle from outward normal")
    parser.add_argument("--point",action="append",default=[],help="x,y,view angle for a street position without a portal")
    parser.add_argument("--roundtrip",type=int,action="append",default=[],help="House to enter and leave with native Use")
    parser.add_argument("--save",action="store_true",help="Keep a real checkpoint in the private output folder")
    parser.add_argument("--load-save",type=Path,help="Start with the specified native checkpoint")
    parser.add_argument("--overlay",action="append",type=Path,default=[])
    args=parser.parse_args();out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
    fixture=out/"capture.pk3"
    with zipfile.ZipFile(fixture,"w") as package:
        package.writestr("ZSCRIPT",'version "4.14.2"\n'+Path(__file__).with_name("street_view.zs").read_text("utf8"))
        package.writestr("MAPINFO",'gameinfo { AddEventHandlers="CA956StreetView" }\n')
    config=out/"private.ini";log=out/"engine.log";cfg=out/"commands.cfg"
    config.write_text("[GlobalSettings]\nvid_fullscreen=false\ni_pauseinbackground=false\nvid_activeinbackground=true\nvid_lowerinbackground=false\nsnd_mastervolume=0\nvid_preferbackend=1\nvid_vsync=false\nvid_maxfps=60\n")
    commands=["screenblocks 12","r_drawplayersprites false","crosshair 0","con_notifytime 0","vid_fps false","wait 150"]
    names=[]
    for mode,shots in (("view",args.view),("point",args.point)):
        for shot in shots:
            xyz=[int(a) for a in shot.split(",")]
            if len(xyz)!=3:raise ValueError(shot)
            stem=f"{mode}-"+"-".join(map(str,xyz));names.append(stem+".png")
            commands += [f"netevent door956_{mode} "+" ".join(map(str,xyz)), "wait 10", f"screenshot {stem}.png", "wait 5"]
    tail="save checkpoint; wait 15; quit" if args.save else "quit"
    maps=json.loads((ROOT/"assets/campaign/ATLAS_LAYOUTS.json").read_bytes())
    atlas=0 if args.map=="MAP03" else 84 if args.map=="CABAIRES" else maps[args.map]["sheet"]
    for i in reversed(range(len(args.roundtrip))):
        unit=args.roundtrip[i]
        steps=[]
        for inside in (0,1):
            steps += [f"netevent door956_aim {unit} {inside} {atlas}","wait 5","+use","wait 4","-use","wait 145",
                      f"netevent door956_arrival {unit} {1-inside} {atlas}","wait 8"]
        (out/f"travel-{i}.cfg").write_text("; ".join(steps+[tail])+"\n")
        tail=f"exec travel-{i}.cfg"
    commands.append(tail);cfg.write_text("; ".join(commands)+"\n")
    entry=["+map",args.map]
    if args.load_save:
        shutil.copyfile(args.load_save,out/"input.zds");entry=["-loadgame","input.zds"]
    command=[str(ENGINE),"-nosound","-noautoload","-iwad",str(args.game.resolve()),"-file",
             *[str(p.resolve()) for p in args.overlay],str(fixture),"-config",str(config),"-savedir",str(out),
             "-shotdir",str(out),"-window","-width","960","-height","540","+logfile",str(log),*entry,"+exec",str(cfg)]
    code=run_private(command,out,log,time.monotonic()+150+50*len(args.roundtrip))
    missing=[n for n in names if not (out/n).is_file()]
    if code or missing:raise RuntimeError(f"Engine exit {code}, missing {missing}; see {log}")
    observed=re.findall(r"^CA956 ARRIVAL (\w+) (\d+) ([01]) ([-.\d]+) ([-.\d]+)$",log.read_text(errors="replace"),re.M)
    if [(int(u),int(k)) for _,u,k,_,_ in observed]!=[(u,k) for u in args.roundtrip for k in (1,0)]:
        raise ValueError(f"Incomplete native arrival sequence: {observed}")
    for name,unit,inside,x,y in observed:
        member=f"maps/{name}.wad"; wad=None
        for path in (args.game,*args.overlay):
            with zipfile.ZipFile(path) as z:
                if member in z.namelist():wad=z.read(member)
        entry_id=0 if int(inside) else int(unit)+(16 if atlas else 1)
        candidates=[r for r in things(textmap(wad)) if r['type']==1 and r['arg0']==entry_id]
        if not any(math.dist((float(x),float(y)),(r['x'],r['y']))<=3 for r in candidates):
            raise ValueError(f"Wrong native arrival point in {name} at {(x,y)}, entry {entry_id}")
    print(f"{args.map}: {len(names)} muted captures and {len(observed)//2} native door round trips.")


if __name__=="__main__":main()

