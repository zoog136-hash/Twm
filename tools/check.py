import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='b1d084aedf3944037bc7b2179fec0a58b9d53a64'

def test(tag,case,marker,args=None,alias=None):
    root=stages[tag]
    name=alias or case
    if args is None:args=json.loads(Path('tools/ci_source523_pack_checks.json').read_bytes())['checks'].get(case,{}).get('args',[])
    path=root/'tests'/(case+'.gd')
    if not path.exists():shutil.copyfile(work/(tag+'-ref')/'tests'/(case+'.gd'),path)
    from re import findall
    scanned={path}
    todo=[path]
    while todo:
        f=todo.pop()
        for rel in findall(r'res://(tests/[A-Za-z_0-9/]+\.gd)',f.read_text()):
            other=root/rel
            src=work/(tag+'-ref')/rel
            if src.is_file() and other not in scanned:
                other.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(src,other)
                scanned.add(other)
                todo.append(other)
    try:ok,lines=launch(name,root,cli(case)+args,work/('session-'+tag+'-'+name))
    except subprocess.TimeoutExpired as err:
        print("PLAY timeout",name,flush=True)
        ok=False
        lines=(err.output or b'').decode('utf-8','ignore').splitlines()
    good=False
    if not ok:print("PLAY exit",case,[s[:210] for s in lines if "ERROR" in s][:5],flush=True)
    for line in lines:
        if line.startswith(marker) and 'skip_reason' not in line:
            good=True
            if marker.startswith("AUTO_HUNT_PROFILE"):
                import json as js
                report=js.loads(line.split(" ",1)[1]).get("report",{})
                print("PLAY hunt",tag,str(report)[:720],list(report.keys()),flush=True)
        if line.startswith((marker,'AUTO_ROUTE_BENCH ','PLAY_','BODY_','SCENE_','ERROR:','SCRIPT ERROR')) or '_FAIL' in line:
            print('PLAY',tag,name,line[:950],flush=True)
    print('PLAY result',tag,name,good,ok,flush=True)
    return good and ok


pinned["trial"]="b1d084aedf3944037bc7b2179fec0a58b9d53a64"
stage('base')
src=(work/'base-ref'/'tests/benchmark_first_kill_drops.gd').read_text()
prefix=src[:src.index('\tvar killed: Dictionary')].replace('var entered: Variant','world.rng.seed=1783\n\tseed(1783)\n\tvar entered: Variant')
ok=[]
(stages["base"]/"tests/decorground.gd").write_text(prefix+"\tvar field:Variant=world.field_map\n\tvar near:Dictionary={}\n\tvar blocked:Dictionary={}\n\tvar totals:Dictionary={}\n\tfor cell:Vector2i in [Vector2i(33336,32683),Vector2i(33439,32522),Vector2i(33241,32255),Vector2i(33175,32511)]:\n\t\tvar point:Vector2=field.coordinates.to_world(Vector2(cell))\n\t\tvar across:Vector2=field.coordinates.to_world(Vector2(cell+Vector2i.RIGHT))\n\t\tvar start:Vector2=field.coordinates.to_world(Vector2(cell+Vector2i.LEFT))\n\t\tprint(\"PLAY_CLEAR \",cell,\" \",field.walkable(point),\" manual=\",field.line_clear(start,across),\" path=\",field.path(start,across).size(),\" direct=\",field._new_path_navigator().can_step(cell-field.coordinates.origin,2))\n\tfor origin:Vector2i in field._source_chunks:\n\t\tif not field._source_chunks.has(origin):continue\n\t\tvar row:Dictionary=field._raw.read_member(field._source_chunks[origin])\n\t\tif row.is_empty():continue\n\t\tvar obj:PackedByteArray=row.sections.objects\n\t\tvar a:PackedByteArray=row.sections.attributes\n\t\tvar f:PackedByteArray=row.sections.floor\n\t\tvar cells:Dictionary={}\n\t\tvar cover:PackedByteArray=row.sections.covers\n\t\tfor j in cover.decode_u16(0):\n\t\t\tvar ix:=2+j*6\n\t\t\tvar p:=int(cover[ix]/2)+cover[ix+1]*64\n\t\t\tcells.get_or_add(p,[]).append([0,-1,cover.decode_u32(ix+2)>>8])\n\t\tvar off:=4\n\t\tfor j in obj.decode_u32(0):\n\t\t\tvar num:=obj.decode_u16(off+2)\n\t\t\toff+=4\n\t\t\tfor part in num:\n\t\t\t\tvar idx:=int(obj[off]/2)+obj[off+1]*64\n\t\t\t\tcells.get_or_add(idx,[]).append([num,obj[off+2],obj.decode_u32(off+3)>>8])\n\t\t\t\toff+=7\n\t\tfor y in range(1,63):\n\t\t\tfor x in range(1,63):\n\t\t\t\tvar at:=x+y*64\n\t\t\t\tvar both:=a.decode_u32(at*4)\n\t\t\t\tif (both&65537)==0:continue\n\t\t\t\tif f.decode_u32(at*8)==4294967295 or f.decode_u32(at*8+4)==4294967295:continue\n\t\t\t\tvar surrounded:=true\n\t\t\t\tfor shift in [-65,-64,-63,-1,1,63,64,65]:\n\t\t\t\t\tif (a.decode_u32((at+shift)*4)&65537)!=0:\n\t\t\t\t\t\tsurrounded=false\n\t\t\t\t\t\tbreak\n\t\t\t\tif not surrounded:continue\n\t\t\t\tvar here:=origin+Vector2i(x,y)\n\t\t\t\tvar terrain:=f.decode_u32(at*8)>>8\n\t\t\t\tvar spread:=0\n\t\t\t\tfor diff in [-65,-64,-63,-1,1,63,64,65]:\n\t\t\t\t\tif (f.decode_u32((at+diff)*8)>>8)==terrain:spread+=1\n\t\t\t\tvar pieces_at:Array=cells.get(at,[])\n\t\t\t\tif here in [Vector2i(33086,32304),Vector2i(33091,32272)] or (spread==8 and pieces_at.size()>0 and pieces_at.size()<=2):\n\t\t\t\t\tprint(\"PLAY_FOOTPRINT \",here,\" \",spread,\" \",both,\" \",pieces_at.slice(0,6),\" \",terrain,\" \",f.decode_u32(at*8+4)>>8)\n\t\t\t\tvar pieces:Array=cells.get(at,[])\n\t\t\t\tvar key:=str([both,pieces.size(),pieces[0] if not pieces.is_empty() else [],f.decode_u32(at*8)>>8])\n\t\t\t\tvar counts:Array=totals.get_or_add(key,[0,0,0])\n\t\t\t\tcounts[0]+=1\n\t\t\t\tif (both&262148)>0:counts[1]+=1\n\t\t\t\telse:counts[2]+=1\n\t\t\t\tif not blocked.has(key):blocked[key]=origin+Vector2i(x,y)\n\tvar keys:Array=totals.keys()\n\tkeys.sort_custom(func(l,r):return totals[l][0]>totals[r][0])\n\tfor k in keys.slice(0,12):\n\t\tvar src:Vector2i=blocked[k]\n\t\tprint(\"PLAY_ISLAND \",src,\" \",k,\" \",totals[k],\" \",field.source_cell_info(src).status)\n\tprint(\"ISLAND_DONE \",totals.size())\n\tworld.queue_free()\n\tawait process_frame\n\tquit(0)\n")
ok=test("base","decorground","ISLAND_DONE",["--phone=1","--mode=stay","--idle=240","--twilight-cooked-actors="+str(pack/"cooked")])
print("PAIR_JOB",ok)
assert ok