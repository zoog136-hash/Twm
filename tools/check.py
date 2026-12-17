import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='778d0369ef36cea22129429c117dacc3117c1a4d'

def test(tag,case,marker,args=None,alias=None):
    root=stages[tag]
    name=alias or case
    if args is None:args=json.loads(Path('tools/ci_source523_pack_checks.json').read_bytes())['checks'].get(case,{}).get('args',[])
    path=root/'tests'/(case+'.gd')
    if not path.exists():shutil.copyfile(work/(tag+'-ref')/'tests'/(case+'.gd'),path)
    from re import findall
    todo=[path]
    while todo:
        f=todo.pop()
        for rel in findall(r'res://(tests/[A-Za-z_0-9/]+\.gd)',f.read_text()):
            other=root/rel
            src=work/(tag+'-ref')/rel
            if not other.exists() and src.is_file():
                other.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(src,other)
                todo.append(other)
    ok,lines=launch(name,root,cli(case)+args,work/('session-'+tag+'-'+name))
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


pinned['stone']='a25ccaaa7bfbb14981e89d45a1b43c6bf8da5898'
stage('stone')
src=work/'stone-ref'
installed=pack/'ui'/'original_ui.json'
assert hashlib.sha256(installed.read_bytes()).hexdigest()=='5cfa18bb592e9aeacbf1a2ea2a6a79e706c006c4b6318a9b10cf38da980b5be2'
old=json.loads(installed.read_bytes())
entries=temp/'entries.txt'
entries.write_text('\n'.join(old['entries'])+'\n')
private=temp/'extended'
subprocess.run([sys.executable,'-c',"import json, sys\nfrom pathlib import Path\nfrom tempfile import TemporaryDirectory\nsys.path.insert(0, \"tools/ui\")\nfrom build_client523_main_ui_pack import build\nindex, installed, output = map(Path, sys.argv[1:])\nold = json.loads(installed.read_bytes())\nwith TemporaryDirectory() as entries_only:\n    receipt = build(index, output, repo=Path(entries_only), extra_members=old[\"entries\"])\nassert receipt[\"blockers\"] == 0\nnew = json.loads((output / \"original_ui.json\").read_bytes())\nfor key in (\"files\", \"atlases\"):\n    assert all(new[key].get(k) == v for k, v in old[key].items())\nextra = {\"UI/DominationStone/DominationStone_\" + k + \".csb\"\n         for k in (\"Tab_Dismantle\", \"DismantleBox\")}\nfor key in (\"scenes\", \"files\"):\n    assert set(new[key]) == set(old[key]) | extra",temp/'restored.json',installed,private],check=True,cwd=src)
new=json.loads((private/'original_ui.json').read_bytes())
sig=hashlib.sha256((private/'original_ui.json').read_bytes()).hexdigest()
print('PLAY BUILD',sig,[(k,len(old[k]),len(new[k]),len(set(old[k])-set(new[k]))) for k in ['scenes','files','atlases']],flush=True)
print('PLAY added',sorted(set(new['files'])-set(old['files']))[:10],flush=True)
for k in ['files','atlases']:
    assert all(new[k].get(name)==v for name,v in old[k].items())
assert not set(old['scenes'])-set(new['scenes'])
assert all('UI/DominationStone/'+name+'.csb' in new['scenes'] for name in ['DominationStone_Tab_Dismantle','DominationStone_DismantleBox'])
os.environ["TWILIGHT_DISPOSABLE_DOMINATION_TEST"]="1"
ok=test("stone","domination_stone_test","DOMINATION_STONE_RESULT",[])
ok=test("stone","original_ui_domination_inventory_test","ORIGINAL_UI_DOMINATION_INVENTORY_RESULT",[]) and ok
def cli(case):return ['--fixed-fps','60','--script','res://tests/'+case+'.gd','--','--source523-pack='+str(pack),'--pack='+str(private),'--from-map']
ok=test("stone","domination_dismantle_main_test","DOMINATION_DISMANTLE_RESULT",["--source-ui="+str(private),"--source-ui-sha256="+sig]) and ok
pinned["trial"]="d502de929972f0299017ac80fea16764ec83b2a0"
stage("trial")
def cli(case):return ['--script','res://tests/'+case+'.gd','--','--source523-pack='+str(pack),'--pack='+str(pack/'ui')]
ok=test("trial","card_collection_incremental_test","CARD_COLLECTION_INCREMENTAL_RESULT",[]) and ok
ok=test("trial","source523_ticket_hud_publish_test","SOURCE523_TICKET_HUD_PUBLISH_RESULT",[]) and ok
ok=test("trial","card_gacha_fusion_shortcut_main_test","GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick"]) and ok
ok=test("trial","card_gacha_fusion_shortcut_main_test","GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick","--block-retry"],"blocked") and ok
assert ok
