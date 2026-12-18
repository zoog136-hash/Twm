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




def git(*args,cwd=None):
    return subprocess.check_output(['git',*args],text=True,cwd=cwd).strip()
base='45634a7639d3c73abcea4bb9a49dc2b0d307f8a8'
heads=['6d96b63514e5d08c971e22ec714709d2fc4ed03d','12f094106d6cc85b58e875a88e55fe8a52f992ca']
changes=[{"scripts/loot/box_open_quantity.gd":"49d32ce4033a926749d5da6fdcd01565a9b55219","scripts/loot/box_reward_slots.gd":"b3b4c0d018d5185d3a8a5b5d89ae6f1b9c1e7d4e","scripts/shop/shop_box_quantity.gd":"07f81354019509d6ae81f4e05b4483fd604647aa","tests/bag_box_quantity_main_test.gd":"815392d6463fcff24f6b8e358730dad057de25aa","tests/box_reward_slots_main_test.gd":"1dc4565d528b92e1e7a9b97fd59a37d4514a72ca","tests/shop_bag_openings_main_test.gd":"b621f6db581c2b7f53dab60e6d89b894bb914ea8"},{"scripts/ui/original_ui/source_main_combat_log.gd":"b1d92f54c9cf3f75c337ec848ca7437d173e7abb","scripts/ui/original_ui/source_main_hud.gd":"94a1ee71d995da75c6f89976bf08efecd3a24f66","scripts/ui/original_ui/source_main_quickslot_view.gd":"135e3aa8f3094cc5e1282b9f898f5201e4a03bd0","scripts/ui/renewal_hud.gd":"856ce8e186a88dfc018c8214231d8e53c69ad41e","scripts/ui/renewal_inventory.gd":"62ddf26332602f8b397489cf4a97a1557a9a5566","tests/inventory_acquisition_notice_identity_test.gd":"2a3c82c433c79749cc8ce5dc74dad6b0d48771a6","tests/system_loot_box_main_test.gd":"d6593de121fcd8eef205ce59f542fe46d991c1de","tests/system_loot_card_reveal_main_test.gd":"bcdbfec0d4da30e4371b0598798e53a0d5b2b61d","tests/system_loot_chat_main_test.gd":"f8ef8c3f483c3d297cc66af60707c0b87c306a24"}]
assert git('rev-parse','HEAD')==base
assert not set(changes[0]).intersection(changes[1])
src=work/'trial-ref'
git('worktree','add','--detach',str(src),base)
for sha, paths in zip(heads,changes):
    git('fetch','--no-tags','--depth=1','--filter=blob:none','origin',sha)
    assert set(git('diff','--name-only',base,sha).splitlines())==set(paths)
    git('checkout',sha,'--',*paths,cwd=src)
    for p,h in paths.items():
        assert git('hash-object',p,cwd=src)==h
assert set(git('diff','--cached','--name-only',base,cwd=src).splitlines())==set(changes[0])|set(changes[1])
print('PLAY INTEGRATED',base,heads,git('write-tree',cwd=src),flush=True)
root=work/'trial-stage'
subprocess.run(['python3','tools/ci_core.py','--stage',str(root),'--prepare-only','--godot',str(engine),'--logs',str(work/'trial-logs')],cwd=src,check=True)
stages['trial']=root
assert launch('trial',root,['--editor','--import','--quit'],work/'imports')[0]
for p,h in (changes[0]|changes[1]).items():
    if p.startswith('scripts/'): assert (root/p).read_bytes()==(src/p).read_bytes(),p
tests=[test('trial','system_loot_card_reveal_main_test','GACHA_SHORTCUT_RESULT',['--native-retry','--only=변신'],'reel'),test('trial','system_loot_box_main_test','BAG_BOX_QUANTITY_RESULT',['--require-box-ui'],'box'),test('trial','system_loot_chat_main_test','PLAY_SYSTEM_RESULT',[],'chat')]
assert all(tests)
