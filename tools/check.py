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


def combine(src):
    base='b1d084aedf3944037bc7b2179fec0a58b9d53a64'
    refs={"1864":"ffcce20b0589c142fe12be08386d2a9eadeb389c","1865":"b9fef9cb4e79a74cb78c2466490d79c667a268b3","1866":"940414f450dbd65954a5a91fa118683463cfe408","1867":"ce772e9ca581da25bad75fb6ea6cc99d02e998fc"}
    wanted={"1864":{"scripts/skills/skill_service.gd":"127c33b99f4b3dc9ee12d66eae6d0fbf02d89290","scripts/ui/original_ui/source_main_skill_detail.gd":"4d1c02be9d9a87d6f8df63b0ccffb15cbf60682d","scripts/ui/original_ui/source_main_skill_window.gd":"7a72fe40516e85fc31d4b7cec61f88208207701c","scripts/ui/renewal_skills.gd":"0427b6f6f57472ee7f8792fc0a82c4c543b34c2f","scripts/world.gd":"f78c4224a78b1377573db938802cb29c786eb58f","tests/village_support_main_test.gd":"5191751e059e47c4e42a8cda5fa31c479fb91f16"},"1865":{"scripts/loot/box_open_quantity.gd":"90438dd189def10d1b438469c86840a59cf9d498","scripts/loot/carried_weight523.gd":"363827923bead33f3de4f5c549439b376374e03b","scripts/shop/shop_box_quantity.gd":"f243d61250e826d86cd60e6f35e97643d02527ef","tests/bag_box_quantity_main_test.gd":"d9b7d17471404421d277d1fc27849afbe4ebf9b3","tests/shop_bag_openings_main_test.gd":"c041ac6bdb4f4c80b349459cc41b800c8a73b7c0","tests/shop_original_rules523_main_test.gd":"9f3278e201d0b274117b2ef2e529c68f01cef55d","tests/source523_cash_box_open_test.gd":"8c42c396026a6fcdd5829a0602efab31666f5e9e"},"1866":{"scripts/animation/original_source_preview.gd":"ca9c4249a2324b67dbf6f98df27f18dfcc2ff59b","scripts/monster.gd":"799a34d12a94aebd5910300b2050fb3c4057ed7c","scripts/monsters/current523_source_bank_view.gd":"c5e1d4b68a8f8cdfe034231045487c78cd6e8808","tests/monster_ground_main_test.gd":"1a92bad45385023aba3cfaa48625e25861a091c2","tests/town_npc_far_tap_main_test.gd":"b2ff281f180fdcb1e85c75c6ecca7681a8019dcc"},"1867":{"scripts/maps/current523_aden_source_field.gd":"78d2a32a546867a5b3b93a83906a151dc7a6f13e","tests/aden_bonfire_main_test.gd":"c78ad2f6ad013089718d1b305ef0ab60d7f1d284"}}
    def git(*a):
        return subprocess.check_output(["git",*a],cwd=src,text=True).strip()
    assert git("rev-parse","HEAD")==base
    used=set()
    for (n,ref),cnt in zip(refs.items(),(6,7,5,2)):
        git("fetch","--no-tags","--depth=1","--filter=blob:none","origin",ref)
        files=git("diff","--name-only",base,ref).splitlines()
        assert set(files)==set(wanted[n]) and len(files)==cnt and used.isdisjoint(files) and all(x.startswith(("tests/","scripts/")) and x.endswith(".gd") for x in files), (n,files)
        git('restore','--source='+ref,'--staged','--worktree','--',*files)
        for f in files: assert git("rev-parse",":"+f)==wanted[n][f]
        used.update(files)
    assert len(used)==20 and set(git('diff','--cached','--name-only',base).splitlines())==used
    print("PAIR_JOB COMBINED",git('write-tree'),len(used),flush=True)
def stage(tag):
    ref = pinned[tag]
    src = work / (tag+'-ref')
    project = work / (tag+'-stage')
    subprocess.run(['git','fetch','--no-tags','--depth=1','--filter=blob:none','origin',ref],check=True)
    subprocess.run(['git','worktree','add','--detach',str(src),ref],check=True)
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=src,text=True).strip() == ref
    combine(src)
    subprocess.run(['python3','tools/ci_core.py','--stage',str(project),'--prepare-only',
                    '--godot',str(engine),'--logs',str(work/(tag+'-logs'))],cwd=src,check=True)
    assert launch(tag,project,['--editor','--import','--quit'],work/'imports')[0]
    stages[tag] = project



pinned["trial"]=pinned["base"]
stage("trial")
ok=[test("trial","village_support_main_test","FIELD_UI52_RESULT",[])]
ok.append(test("trial","aden_bonfire_main_test","BONFIRE_RESULT",["--twilight-cooked-actors="+str(pack/"cooked")]))
for qty in [40,10,"weighted"]:
    ok.append(test("trial","bag_box_quantity_main_test","BAG_BOX_QUANTITY_RESULT",["--require-box-ui","--one-over","--box-boundary="+str(qty)],"last"+str(qty)))
ok.append(test("trial","shop_bag_openings_main_test","BAG_BOX_QUANTITY_RESULT",["--require-box-ui","--bulk-box"],"shop"))
ok.append(test("trial","bag_box_quantity_main_test","BAG_BOX_QUANTITY_RESULT",["--require-box-ui","--bulk-box"],"selection"))
for typ in ["native","cooked"]:
    args=[] if typ=="native" else ["--expect-cooked","--twilight-cooked-actors="+str(pack/"cooked")]
    ok.append(test("trial","monster_ground_main_test","GROUND_DONE",args,typ))
    ok.append(test("trial","town_npc_far_tap_main_test","TOWN_NPC_FAR_TAP_RESULT",args[1:],typ+"town"))
ok.append(test("trial","target_body_main_test","BODY_TARGET_RESULT",[]))
ok.append(test("trial","current523_verified_route_verdict_test","CURRENT523_ROUTE_VERDICT_RESULT",[]))
print("PAIR_JOB",ok)
assert all(ok)
