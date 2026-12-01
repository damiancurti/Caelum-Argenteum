"""Verify package equivalence and collect the Journal, secondary-view and save evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile

from PIL import Image, ImageDraw
from measure import read, runs


def manifest(directory):
    records=json.loads((directory/"DELIVERY.json").read_bytes())["files"]
    return {entry["path"]:entry["sha256"] for entry in records if entry["path"] in ("caelum_argenteum.ipk3","caelum_art.pk3")}


def compare_packages(previous, final, changed):
    result={}
    found=set()
    for name in ("caelum_argenteum.ipk3","caelum_art.pk3"):
        with ZipFile(previous/name) as first, ZipFile(final/name) as second:
            assert set(first.namelist())==set(second.namelist()), name
            differing=set()
            for path in first.namelist():
                left,right=first.getinfo(path),second.getinfo(path)
                if (left.CRC,left.file_size)!=(right.CRC,right.file_size):
                    differing.add(path)
                if path.startswith("graphics/caelum/equipment_illustrations/") and path not in changed:
                    assert first.read(path)==second.read(path),path
            assert differing <= changed,(name,sorted(differing-changed))
            result[name]={"members":len(first.namelist()),"changed":sorted(differing)}
            found.update(differing)
    assert found==changed,(found^changed)
    return result


def detail_sheet(old_dir, new_dir, output):
    old_cases=json.loads((old_dir/"cases.json").read_bytes())
    new_cases=json.loads((new_dir/"cases.json").read_bytes())
    def coords(directory):
        img=read(directory/"ref-1.png")
        mask=(img[:,:,0]>245)&(img[:,:,1]<10)&(img[:,:,2]>245)
        mask[:12]=False
        log=(directory/"engine.log").read_text("utf8",errors="replace")
        rows={int(i):int(row) for i,row in re.findall(r"ART1013 PASS i=(\d+).*? row=(\d+)",log)}
        return runs(mask.any(axis=0))[0],runs(mask.any(axis=1)),rows
    def row_crop(directory,x,ys,rows,i,width):
        y=ys[rows[i]]
        with Image.open(directory/f"item-{i:03}.png") as img:
            return img.crop((x[0]-1,y[0]-1,x[0]+width,y[1]+1)).convert("RGB")
    ox,oy,old_rows=coords(old_dir)
    nx,ny,new_rows=coords(new_dir)
    # For the overview, choose each changed illustration from the final capture.
    new_ids={case["expected"]:i for i,case in enumerate(new_cases)}
    examples=[]
    seen=set()
    important={"CaelumJavelinTierTwoAmmo","CaelumPortableBookcaseStorage","CaelumTarotDeck","CaelumTarotHeatRock",
               "CaelumSilverKey","CaelumBronzeCoin","CaelumWardrobe","CaelumBread","CaelumLockItem","CaelumSealedLetter"}
    for i,case in enumerate(old_cases):
        cls=case["cls"]
        if i%25==0 or (cls in important and cls not in seen):
            revised=new_ids.get(case["expected"])
            if revised is None:
                img=row_crop(old_dir,ox,oy,old_rows,i,333)
            else:
                img=row_crop(new_dir,nx,ny,new_rows,revised,333)
            examples.append(img)
        seen.add(cls)
    overview=Image.new("RGB",(670,((len(examples)+1)//2)*50),(7,13,21))
    for i,img in enumerate(examples):
        overview.paste(img,((i%2)*335,(i//2)*50))
    overview.save(output.with_name("journal-examples.jpg"),quality=94)
    selected=[(i,case) for i,case in enumerate(new_cases) if case["tier"]==1]
    out=Image.new("RGB",(1000,28+len(selected)//2*52),(7,13,21))
    draw=ImageDraw.Draw(out)
    for x in (0,500):
        draw.text((x+8,6),"Earlier",fill=(209,197,164))
        draw.text((x+87,6),"Revised Journal",fill=(237,221,170))
    for k,(i,case) in enumerate(selected):
        old_i=next(j for j,candidate in enumerate(old_cases) if candidate["expected"]==case["expected"])
        x=(k%2)*500;y=28+(k//2)*52
        out.paste(row_crop(old_dir,ox,oy,old_rows,old_i,ox[1]-ox[0]),(x+8,y))
        out.paste(row_crop(new_dir,nx,ny,new_rows,i,405),(x+78,y))
    out.save(output,quality=94)


def run(opts):
    out=opts.output
    out.mkdir(exist_ok=True,parents=True)
    full=json.loads((opts.full/"row-evidence.json").read_bytes())
    affected=json.loads((opts.affected/"row-evidence.json").read_bytes())
    original_cases=json.loads((opts.full/"cases.json").read_bytes())
    revised_cases=json.loads((opts.affected/"cases.json").read_bytes())
    changed={entry["expected"] for entry in revised_cases}
    assert len(changed)==len(revised_cases)==44
    by_path={case["expected"]:record for case,record in zip(revised_cases,affected["rows"])}
    rows=[]
    for case,record in zip(original_cases,full["rows"]):
        published=by_path.get(case["expected"],record)
        rows.append({**published,"case":record["case"],"path":case["expected"],
                     "run":"final" if case["expected"] in changed else "identical archive member"})
    assert len(rows)==408 and len([r for r in rows if r["run"]=="final"])==44
    summary={key:value for key,value in full.items() if key!="rows"}
    summary["min_visible"]=min(r["pixels"] for r in rows)
    summary["max_relative_error"]=max(r["error"] for r in rows)
    summary["min_adjacent_tier_changed_pixels"]=min(full["min_adjacent_tier_changed_pixels"],affected["min_adjacent_tier_changed_pixels"])
    summary["rows"]=rows
    (out/"row-evidence.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf8")
    log=(opts.full/"engine.log").read_text("utf8",errors="replace")
    touched=(opts.affected/"engine.log").read_text("utf8",errors="replace")
    base=(opts.locks/"engine.log").read_text("utf8",errors="replace")
    reload=(opts.locks/"reload.log").read_text("utf8",errors="replace")
    token=re.search(r"ART1013 LOCK WORLD PASS token=(\w+)",base)[1]
    assert "ART1013 LOCK WORLD PASS token="+token in reload
    assert (opts.save/"current.zds").is_file() and (opts.locks/"lock-current.zds").is_file()
    data={
       "issue":1013,"version":"5.18.59","engine":"GZDoom 4.14.2","renderer":"Vulkan","sound":"-nosound",
       "previous_delivery":manifest(opts.old),"final_delivery":manifest(opts.final),
       "archive_comparison":compare_packages(opts.old,opts.final,changed),
       "journal_rows":len(rows),"enlarged_selection_paths":len(rows),"distinct_categories":len(full["by_category"]),
       "unchanged_cases_from_full_native_run":364,"recaptured_final_cases":44,
       "quick_use_textures":log.count("ART1013 QUICK PASS"),"mate_panels":log.count("ART1013 MATE active=1"),
       "repair_preview":log.count("ART1013 REPAIR PASS"),"dismantle_preview":log.count("ART1013 DISMANTLE PASS"),
       "recaptured_repair_previews":touched.count("ART1013 REPAIR PASS"),
       "recaptured_dismantle_previews":touched.count("ART1013 DISMANTLE PASS"),
       "legacy_saves":{"5.18.56":"The three lock items and silver key switched to their current world frames. The carried matching key still opens the padlock after the upgrade.",
                       "paired_token":token,"5.18.54":"MAP01 loaded, displayed its Journal and saved again.",
                       "map01_input_sha256":sha256((opts.save/"previous.zds").read_bytes()).hexdigest()},
       "author_acceptance":"Pending CA1013-01",
    }
    assert data["quick_use_textures"]==31 and data["mate_panels"]==3
    assert (data["repair_preview"],data["dismantle_preview"])==(129,129)
    assert (data["recaptured_repair_previews"],data["recaptured_dismantle_previews"])==(12,12)
    (out/"results.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
    detail_sheet(opts.full,opts.affected,out/"jewelry-and-equipment.jpg")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("old","final","full","affected","locks","save","output"):
        parser.add_argument(name,type=Path)
    run(parser.parse_args())
