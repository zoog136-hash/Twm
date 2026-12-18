import json, re, os, math, sys, subprocess, shutil, hashlib, statistics, tempfile
from pathlib import Path
from collections import defaultdict
here=Path(__file__).parent
base="8c29037089f49c88b0eb6882759b8a7805379960"
refs={"S":"b4473d9d34c7d472ffbbb667243371cc99b311ec","C":"4bef9403d41bfb8c29c05d52d9afad98746b5646","P":"63cfd4abd4c6266060d99f4dd372d7a80a0388a1"}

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
def apply(tag):
    for path in sorted(changed):
        (root/path).parent.mkdir(parents=True,exist_ok=True)
        (root/path).write_bytes(git('show',refs[tag]+':'+path))
def include(test):
    p=root/test
    p.parent.mkdir(exist_ok=True,parents=True)
    if p.is_file():return
    shutil.copyfile(test,p)
    for rel in re.findall(r'res://(tests/[A-Za-z_0-9/]+\.gd)',p.read_text()):
        if Path(rel).is_file():include(rel)
cases=[
   ('S','shop_original_rules523_main_test','SHOP_ORIGINAL_RULES523_RESULT',['--verify-bag-units']),
   ('S','merchant_cart_weight_main_test','MERCHANT_CART_WEIGHT_RESULT',['--combined-cart']),
   ('C','original_ui_card_gacha_window_test','ORIGINAL_UI_CARD_GACHA_WINDOW_RESULT',[]),
   ('C','card_gacha_pack_flip_test','CARD_GACHA_FLIP_RESULT',[]),
   ('P','original_ui_card_gacha_window_test','ORIGINAL_UI_CARD_GACHA_WINDOW_RESULT',[]),
   ('P','card_gacha_pack_flip_test','CARD_GACHA_FLIP_RESULT',[])]
failed=[]
for tag,test,marker,params in cases:
    path='tests/'+test+'.gd'
    name=tag+'-'+test
    print('PLAY start',name)
    include(path)
    apply(tag)
    assert (root/path).read_bytes()==git('show',refs[tag]+':'+path)
    try:
        lines=launch(name,['--script','res://'+path,'--','--source523-pack='+str(pack),'--pack='+str(pack/'ui')]+params)
        checks=[json.loads(x[len(marker):].strip()) for x in lines if x.startswith(marker)]
        assert len(checks)==1
        row=checks[0]
        print('PLAY result',name,row.get("checks"),row.get("failures"),row.get("real_input_checked"),list(row),str(row.get("evidence"))[:220])
        assert not row['failures'] and not row.get('skip_reason') and not row.get('skipped') and row.get('real_input_checked',True)
    except Exception as e:
        failed.append(name)
        print('PLAY failure',name,str(e)[:300])
print('PLAY failed',failed)
assert not failed
