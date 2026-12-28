"""Bake topocentric samples with Astronomy Engine 2.1.19, used only by the offline generator."""
import json
import math
from pathlib import Path
import re
import astronomy as astro

HERE = Path(__file__).resolve().parent
DATES = [(1889,11,3), (1889,11,7), (1889,11,15), (1889,11,22), (1889,11,29),
         (1889,12,21), (1890,3,20), (1890,6,3), (1890,6,21), (1890,9,22), (1891,11,15)]
STEP = 5
RAD = math.pi/180


def horizon(body, time, site):
    eq = astro.Equator(body, time, site, True, True)
    h = astro.Horizon(time, site, eq.ra, eq.dec, astro.Refraction.Normal)
    return h.azimuth, h.altitude, eq.dist


def sample(time, site, eclipse):
    az, alt, distance = horizon(astro.Body.Sun,time,site)
    ma, mh, md = horizon(astro.Body.Moon,time,site)
    phase = astro.Illumination(astro.Body.Moon,time)
    # Direction of the projected Sun in the Moon's local horizontal tangent plane.
    sep = (az-ma)*RAD
    east = math.sin(sep)*math.cos(alt*RAD)
    up = math.sin(alt*RAD)*math.cos(mh*RAD)-math.cos(alt*RAD)*math.sin(mh*RAD)*math.cos(sep)
    roll = math.degrees(math.atan2(up,east))
    minutes = abs(time.ut-eclipse.peak.ut)*1440
    shadow = min(1,max(0,(eclipse.sd_partial-minutes)/(eclipse.sd_partial-eclipse.sd_total)))
    # Approximate lunar visual phase law (Krisciunas & Schaefer, 1991).
    angle = phase.phase_angle
    flux = 10**(-.4*(.026*angle+4e-9*angle**4))
    moon = 32*flux*max(0,math.sin(mh*RAD))*(1-shadow)
    return [az,alt,ma,mh,phase.phase_fraction,roll,moon,shadow,
            math.degrees(math.asin(695700/(distance*149597870.7))),
            math.degrees(math.asin(1737.4/(md*149597870.7)))]


def bake():
    source = (HERE.parents[1]/"src/caelum/world/CaelumClimateNormals.zs").read_text("utf8")
    lat,lon = [float(v) for v in re.findall(r"const double values\[\] = \{([-.\d]+)",source)[:2]]
    site = astro.Observer(lat,lon,0)
    eclipse = astro.SearchLunarEclipse(astro.Time.Make(1891,11,1,0,0,0))
    assert eclipse.kind == astro.EclipseKind.Total
    result = dict(step=STEP,site=[lat,lon],total=str(eclipse.peak),dates=[])
    for y,m,d in DATES:
        start = astro.Time.Make(y,m,d,3,0,0)
        rows = [sample(start.AddDays(i/1440),site,eclipse) for i in range(0,1441,STEP)]
        peak = max(r[1] for r in rows)
        for r in rows:
            # Normalize the direct component at each day's local solar transit.
            direct = math.sqrt(max(0,math.sin(r[1]*RAD))/math.sin(peak*RAD))
            twilight = min(1,max(0,(r[1]+6)/6))
            r.append(min(255,255*direct+32*twilight*(1-direct)))
        result['dates'].append([f"{d:02}/{m:02}/{y}",[[round(x,6) for x in r] for r in rows]])
        print(y,m,d,round(peak,2),round(max(r[6] for r in rows),2))
    assert max(r[7] for r in rows)==1
    assert max(r[6] for r in result['dates'][3][1])<.5
    (HERE/'ephemeris.json').write_bytes((json.dumps(result,separators=(',',':'))+'\n').encode())


if __name__ == '__main__':
    bake()
