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
        for s in errors[:12]+[l for l in lines if l.startswith('ACTION ')]+lines[-10:]:print('PLAY diagnostic',s[:350])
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

include("tests/qa_class_selection.gd")
action='tests/first_touch_pickup.gd'
shutil.copyfile(here/'attack.txt',root/action)
def play(name,extra):
    lines=launch(name,['--script','res://'+action,'--','--source523-pack='+str(pack),'--pack='+str(pack/'ui'),'--mode=direct','--phone=1','--land=4','--x=33267','--y=32414']+extra)
    v={}
    for line in lines:
        if line.startswith("ACTION "):
            print("PLAY",name,line[:820])
            if line.startswith(("ACTION outcome ","ACTION elapsed ")):v[line.split()[1]]=json.loads(line.split(' ',2)[2])
        if line.startswith(('IDLE ','FRAMES ')):
            k,val=line.split(' ',1)
            v[k]=json.loads(val)
            print('PLAY',name,k,stats(v[k]))
    return v
play("first",["--idle=40"])
