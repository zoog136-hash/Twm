from pathlib import Path
from collections import Counter
import json, os, sys, re, subprocess, zipfile
root=Path.cwd()
sys.path[:0]=[str(root/'tools/android'),str(root/'tools/boot')]
import published_startup as publish
import replay_published_startup as replay
import startup_ota as ota
import prepare_private_startup as prep
from build_startup_bakes import REQUIRED
tmp=Path(os.environ['RUNNER_TEMP'])
work=tmp/'world-tree-proof'
work.mkdir()
source=tmp/'source523'
bundle=tmp/'archive'
pin=bundle/'source523_seed.json'
engine=str(tmp/'Godot_v4.7.2-stable_linux.x86_64')
version=subprocess.check_output([engine,'--version'],text=True).strip()
commit="8c29037089f49c88b0eb6882759b8a7805379960"
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==commit
def note(*v):
    print('PLAY',*v,flush=True)
def run(*args,**kw):
    subprocess.run(args,timeout=1800,check=True,**kw)
def stamp(code):
    p=root/'export_presets.cfg'
    text=re.sub(r'^version/code=.*$',f'version/code={code}',p.read_text(),flags=re.M)
    p.write_text(re.sub(r'^version/name=.*$',f'version/name="523.{code}"',text,flags=re.M))
    g=root/'project.godot'
    text=re.sub(r'^config/version=.*\n','',g.read_text(),flags=re.M)
    g.write_text(text.replace('[application]\n',f'[application]\nconfig/version="523.{code}"\n',1))
    run('python3','tools/android/update_pack.py','build-info','--version-code',str(code),'--version-name',f'523.{code}','--commit',commit,'--godot-version',version)
def shell(path):
    tools=Path(os.environ['ANDROID_HOME'])/'build-tools/36.0.0'
    cert=subprocess.check_output([tools/'apksigner','verify','--print-certs',path],text=True)
    digest=re.findall(r'Signer #\d+ certificate SHA-256 digest: ([0-9a-f]{64})',cert)
    assert len(digest)==1
    run(tools/'zipalign','-c','-P','16','4',path)
    dest=work/path.stem
    dest.mkdir()
    run('unzip','-q',path,'assets/*','-d',dest)
    runtime=dest/'shell.pck'
    run(engine,'--headless','--path',root,'--script','tools/android/pack_shell.gd','--',dest/'assets',runtime)
    receipt=publish.read_apk_receipt(path,ota.sha256(path),ota.read_pack(runtime))
    note('signed',path.name,ota.sha256(path),digest,ota.sha256(runtime))
    return runtime,digest,receipt

import re
target=tmp/'target.pck'
target_feed=tmp/'target.json'
live=ota.official_identity(target_feed,target)
assert live['commit']=='8c7d51b3d5d35920036863cd2f1304ff3c9b3ce0'
runtime,signer,receipt=shell(tmp/'TWILIGHT.apk')
stage=work/'profile'
stage.mkdir()
env=dict(os.environ,XDG_DATA_HOME=str(stage/'data'),XDG_CONFIG_HOME=str(stage/'config'),XDG_CACHE_HOME=str(stage/'cache'))
Path(env['XDG_CACHE_HOME']).mkdir()
def setup_tests(rel):
    src=Path(rel)
    out=stage/rel
    if out.exists():return out
    out.parent.mkdir(exist_ok=True,parents=True)
    original=src.read_text()
    if src.name=='world_tree_craft_main_test.gd':
        original=original.replace('for i in 120:', '''var updater: Node=root.get_node("Updater")
\tck(updater.active.get("sha256")=="REPLACED","the public 1792 PCK is mounted on 1791")
\tfor i in 120:'''.replace('REPLACED',live['pck_sha256']))
        original=original.replace('var links:=LINKS.connected_crafts', '''var rule: Script=load("res://scripts/shop/market_removal_policy523.gd")
\tfor box: int in [361052,361142]:
\t\tvar choices: Array=rule._direct_contents(box)
\t\tvar ok: bool=choices.size()==(12 if box==361052 else 3) and rule.exempt(box)
\t\tfor entry: int in choices:
\t\t\tif not rule.exempt(entry):ok=false
\t\tprint("TREE ",box," ",choices.size()," ",ok)
\t\tck(ok,"all original choices remain available")
\tvar links:=LINKS.connected_crafts''')
    out.write_text(original.replace('res://tests/',str(stage/'tests')+'/'))
    for path in re.findall(r'res://(tests/[\w/]+\.gd)',original):
        if Path(path).exists():setup_tests(path)
    return out
entry=setup_tests('tests/world_tree_craft_main_test.gd')
msg=ota.run_startup_tool(engine,runtime,'stage_startup_ota',[target_feed,target],stage,env,700)
assert 'STARTUP_OTA_STAGED '+live['pck_sha256'] in msg
cmd=[engine,'--headless','--main-pack',runtime,'--script',entry,'--','--source523-pack='+str(source),'--pack='+str(source/'ui'),'--require-ticket-ui']
def actual():
    proc=subprocess.run(cmd,cwd=stage,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=730)
    lines=proc.stdout.splitlines()
    for l in lines:
        if l.startswith(('TREE ','WORLD_TREE_CRAFT','SHOP_LIST_BENCH ','ERROR:','SCRIPT ERROR:','SOURCE_INVENTORY_CONTROLS_FAIL')):note('1792',l[:330])
    note('actual result',proc.returncode)
    return not proc.returncode and any(l.startswith('WORLD_TREE_CRAFT_RESULT') and '"original_checked":true' in l for l in lines) and all('ERROR:' not in l for l in lines)
try:ok=actual()
except Exception as e:ok=False;note("world error",str(e)[:230])
import json, re, os, math, sys, subprocess, shutil, hashlib, statistics, tempfile
from pathlib import Path
from collections import defaultdict
here=Path(__file__).parent
base="8c29037089f49c88b0eb6882759b8a7805379960"
refs={"B":"54922bb8aa755c35c32c85a73f2f56057418e3ce"}

tmp=Path(os.environ['RUNNER_TEMP'])
work=Path(tempfile.mkdtemp(dir=tmp))
engine=tmp/'Godot_v4.7.2-stable_linux.x86_64'
pack=tmp/'source523'
root=work/'game'
def git(*args):
    return subprocess.check_output(['git',*args])
assert git('rev-parse','HEAD').decode().strip()==base
print('PLAY environment',base,os.environ['GITHUB_RUN_ID'],os.environ['RUNNER_OS'],os.environ['RUNNER_ARCH'],subprocess.check_output([engine,'--version'],text=True).strip())
def launch(name,options):
    profile=work/name
    assert not profile.exists()
    env=dict(os.environ,XDG_DATA_HOME=str(profile/'data'),XDG_CONFIG_HOME=str(profile/'config'),XDG_CACHE_HOME=str(profile/'cache'))
    p=subprocess.run([engine,'--headless','--path',root,*options],cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=680)
    lines=p.stdout.splitlines()
    errors=[s for s in lines if 'SCRIPT ERROR' in s or 'Parse Error' in s or s.startswith('ERROR:')]
    if p.returncode or errors:
        print('PLAY errors',name,p.returncode,len(errors))
        for s in errors[:12]+lines[-10:]:print('PLAY diagnostic',s[:350])
    assert p.returncode==0 and not errors,name
    return lines
subprocess.run(['python3','tools/ci_core.py','--stage',root,'--prepare-only','--godot',engine,'--logs',work/'logs'],check=True)
launch('import',['--editor','--import','--quit'])
changed=set()
for tag,sha in refs.items():
    if sha!=base:
        subprocess.run(['git','fetch','--depth=1','--no-tags','--filter=blob:none','origin',sha],check=True)
        diff=git('diff','--name-only',base,sha).decode().splitlines()
        print('PLAY revision',tag,sha,diff)
        assert all(p.endswith('.gd') and p.startswith(('scripts/','tests/')) for p in diff)
        changed.update(diff)
for path in changed:
    (root/path).parent.mkdir(exist_ok=True,parents=True)
    (root/path).write_bytes(git('show',refs['B']+':'+path))
def patch(path,old,new,all_matches=False):
    p=root/path
    s=p.read_text()
    assert s.count(old)==1 or (all_matches and old in s), (old,s.count(old))
    p.write_text(s.replace(old,new))
shop='tests/merchant_cart_weight_main_test.gd'
cards='tests/card_gacha_fusion_shortcut_main_test.gd'
def include(test):
    p=root/test
    p.parent.mkdir(exist_ok=True,parents=True)
    if p.is_file():return
    shutil.copyfile(test,p)
    for rel in re.findall(r'res://(tests/[A-Za-z_0-9/]+\.gd)',p.read_text()):
        if Path(rel).is_file():include(rel)
def stats(values):
    v=sorted(values)
    return [len(v),round(statistics.mean(v)/1000,2),round(statistics.median(v)/1000,2),round(v[math.ceil(len(v)*.95)-1]/1000,2),round(max(v)/1000,2),sum(x>16000 for x in v),sum(x>50000 for x in v)]

failed=[]
for name,path,extra in [('graph','tests/gacha_craft_graph_cache_test.gd',[]),('skill','tests/card_gacha_pack_flip_test.gd',[]),('world','tests/world_tree_craft_main_test.gd',['--require-ticket-ui']),('idle','tests/drop_idle_prewarm_main_test.gd',[])]:
    include(path)
include('tests/gacha_craft_graph_cache_test.gd')
patch("scripts/ui/original_ui/source_main_card_gacha_window.gd","func _spec() -> Dictionary:","## Each skill cell uses the same six authored slots for its result grade.\n## Share the binding plan only while binding this page. Relative paths are\n## projected into each cell's own chain, never another cell's renderer.\nvar _skill_reel_plans: Dictionary={}\n\nfunc _bind_indexed(member: String, key: String, chain: Array, rules: Dictionary, out: Dictionary, list_key: String) -> Dictionary:\n\tif member==ROOT and category==SKILL_CATEGORY and key.is_empty() and list_key.is_empty() and _pack!=null and _pack.get(\"manifest_sha256\")==PackVersion.EXPECTED_SHA256:\n\t\tvar previous: Dictionary=_skill_reel_plans\n\t\t_skill_reel_plans={}\n\t\tvar node: String=str(_card_set()[0])\n\t\tvar grades: Dictionary={}\n\t\tfor pair: Array in page_cells():\n\t\t\tvar card: Dictionary=results[int(pair[0])]\n\t\t\tvar grade: int=int(card.get(\"grade_id\",1))\n\t\t\tif not grades.has(grade):grades[grade]={}\n\t\t\tvar suffix: String=\"%s/Card_%02d/%s\" % [node,int(pair[1]),SkillCard.REEL_HOST]\n\t\t\t_skill_reel_plans[suffix]=grades[grade]\n\t\tvar page_binding: Dictionary=super._bind_indexed(member,key,chain,rules,out,list_key)\n\t\t_skill_reel_plans=previous\n\t\treturn page_binding\n\tif member==SkillCard.FUSION_REEL and not _skill_reel_plans.is_empty():\n\t\tfor suffix: String in _skill_reel_plans:\n\t\t\tif not key.ends_with(\"/\"+suffix):continue\n\t\t\tvar plan: Dictionary=_skill_reel_plans[suffix]\n\t\t\tif plan.is_empty():\n\t\t\t\tvar local: Dictionary={}\n\t\t\t\tplan[\"bound\"]=super._bind_indexed(member,key,[],rules,local,list_key)\n\t\t\t\tvar paths: Dictionary={}\n\t\t\t\tfor path: String in local:paths[path.substr(key.length())]=local[path]\n\t\t\t\tplan[\"paths\"]=paths\n\t\t\tfor tail: String in plan.paths:\n\t\t\t\tvar entry: Dictionary=plan.paths[tail]\n\t\t\t\tout[key+tail]={\"chain\":chain+entry.chain,\"offset\":entry.offset,\"kind\":entry.kind,\"member\":entry.member}\n\t\t\treturn plan.bound.duplicate(true)\n\treturn super._bind_indexed(member,key,chain,rules,out,list_key)\n\nfunc _spec() -> Dictionary:")
patch("scripts/ui/original_ui/source_main_skill_card_window.gd","var target: Dictionary=window._locate(root,out,key)","# This icon is below the particular reel we resolved above. Keep the\n\t\t# suffix lookup for packs that nest it below an extra authored node.\n\t\tvar path: String=located.key+key.substr((prefix+REEL_HOST).length())\n\t\tvar target: Dictionary=window._locate(root,{path:out[path]} if out.has(path) else out,key)")
patch("tests/card_gacha_pack_flip_test.gd","\t\tcheck(window.is_open() and window.pages()==2 and window.last_result.filled.shown==10,\"ten skill slots fit on the first page\")\n\t\twindow.open_all()","\t\tcheck(window.is_open() and window.pages()==2 and window.last_result.filled.shown==10,\"ten skill slots fit on the first page\")\n\t\twindow.open_all()\n\t\tcheck(window._skill_reel_plans.is_empty(),\"reel binding plans end with staging\")\n\t\tvar owners: Dictionary={}\n\t\tfor pair: Array in window.page_cells():\n\t\t\tvar prefix: String=\"%s/Card_%02d/Card_Roultte/\" % [str(window._card_set()[0]),int(pair[1])]\n\t\t\tfor n: int in range(1,7):\n\t\t\t\tvar suffix: String=prefix+\"Fx_Skill_Roultte/Panel/Change_Slot_Skill_%d/Panel/Panel_Slot/Common_Slot/Sp_IconSample\" % n\n\t\t\t\tvar located: Dictionary=window._locate(window._scene,window._out,suffix)\n\t\t\t\tif not check(located.get(\"ok\",false),\"each open skill reel projects every original slot\"):continue\n\t\t\t\towners[located.player.get_instance_id()]=true\n\t\tcheck(owners.size()==60,\"the ten reels own sixty distinct projected slots\")")
patch("scripts/resources/current523_gacha_craft_data.gd","var builder: Dictionary = _builder(gacha_craft_id)","var builder: Dictionary\n\t# A player can earn the book before its idle graph has finished.\n\t# Continue the exact, private builder for this archive and ID. Partial\n\t# freezes are post-order, so _keep safely skips completed subtrees.\n\tif not _pending.is_empty() and int(_pending.id)==gacha_craft_id and not str(_pending.key).is_empty() and str(_pending.key)==SOURCE.verified_key():\n\t\tbuilder=_pending\n\t\t_pending={}\n\telse:\n\t\tbuilder=_builder(gacha_craft_id)")
patch("scripts/resources/current523_gacha_craft_data.gd","if not _pending.has(\"freeze\"): _pending[\"freeze\"] = [[_pending.result, 0]]","# Keep one values array per active dictionary. Rebuilding it for\n\t# every field made a wide ItemClass row quadratic to freeze.\n\tif not _pending.has(\"freeze\"): _pending[\"freeze\"] = [[_pending.result, 0, _pending.result.values()]]")
patch("scripts/resources/current523_gacha_craft_data.gd","var values: Array = container.values() if container is Dictionary else container","var values: Array = frame[2]")
patch("scripts/resources/current523_gacha_craft_data.gd","stack.append([child, 0])","stack.append([child, 0, child.values() if child is Dictionary else child])")
patch("tests/gacha_craft_graph_cache_test.gd","\t# The warm-up: bounded slices, then the entry reads the kept graph.","\t# A real acquisition may request the exact graph during construction\n\t# or halfway through the post-order freeze. It must finish that builder\n\t# without publishing any of its still-mutable children.\n\tfor freezing: bool in [false,true]:\n\t\t_reset()\n\t\tcheck(not GRAPHS.build_step(id,0), \"single unit leaves the book unfinished\")\n\t\tif freezing:\n\t\t\tvar limit: int = 10000\n\t\t\twhile not GRAPHS._pending.has(\"freeze\") and limit > 0:\n\t\t\t\tGRAPHS.build_step(id,0)\n\t\t\t\tlimit -= 1\n\t\t\tif not check(limit > 0, \"reached sliced freeze\"): _finish(); return\n\t\tvar partial: Array = GRAPHS._pending.result.groups\n\t\tcheck(GRAPHS.cached_graph(id) == null, \"partial graph stays private\")\n\t\tvar acquired: Dictionary = GRAPHS.describe(id)\n\t\tcheck(GRAPHS._pending.is_empty() and is_same(acquired.groups,partial), \"a synchronous drop continues its own builder\")\n\t\tcheck(partial.is_read_only() and partial[0].outputs.is_read_only() and var_to_bytes(acquired) == var_to_bytes(reference), \"the interrupted graph is frozen and byte-identical\")\n\t_reset()\n\tGRAPHS.build_step(id,0)\n\tvar other: Array = GRAPHS._pending.result.groups\n\tGRAPHS._pending.key = \"different\"\n\tvar untouched: Dictionary = GRAPHS.describe(id)\n\tcheck(not is_same(other,untouched.groups) and var_to_bytes(untouched) == var_to_bytes(reference), \"never continue a builder from a different archive\")\n\t# The warm-up: bounded slices, then the entry reads the kept graph.")
for name,path,extra in [('graph','tests/gacha_craft_graph_cache_test.gd',[]),('skill','tests/card_gacha_pack_flip_test.gd',[]),('world','tests/world_tree_craft_main_test.gd',['--require-ticket-ui']),('idle','tests/drop_idle_prewarm_main_test.gd',[])]:
    print("PLAY running",name)
    try:
        lines=launch(name,['--script','res://'+path,'--','--source523-pack='+str(pack),'--pack='+str(pack/'ui')]+extra)
        for l in lines:
            if '_RESULT ' in l or 'SHOP_LIST_BENCH ' in l:print("PLAY check",name,l[:480])
    except Exception as err:failed.append(name)
print('PLAY failed',failed,'live',ok)
assert not failed and ok
