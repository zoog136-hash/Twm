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
work=tmp/('proof-'+sys.argv[1])
work.mkdir()
source=tmp/'source523'
bundle=tmp/'archive'
pin=bundle/'source523_seed.json'
engine=str(tmp/'Godot_v4.7.2-stable_linux.x86_64')
version=subprocess.check_output([engine,'--version'],text=True).strip()
commit=sys.argv[1]
assert subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()==commit
def note(*v):
    print('REVIEW',*v,flush=True)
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
import hashlib
base='https://github.com/zoog136-hash/-/releases/download/playtest-latest/'
def fetch(name):
    dest=tmp/name
    run('curl','-fsSL','--retry','4','--retry-all-errors','-H','Cache-Control: no-cache',base+name,'-o',dest)
    return dest
feed=fetch('update.json')
info=json.loads(feed.read_bytes())
assert info['commit']==commit, info['commit']
name='twilight-update-'+str(int(info['version_code']))+'.pck'
assert info['file']==name and info['url']==base+name
update=fetch(name)
official=ota.official_identity(feed,update)
note('official',official,info.get('sealed'),info.get('new_apk_line',False),info['url'],info.get('apk_url'))
pack=ota.read_pack(update,capture=replay.capture)
assert not info.get('new_apk_line',False) and replay.apk_line(root,update)=='same'
assert info['apk_url']==base+'TWILIGHT.apk'
old,signer,pin=shell(fetch('TWILIGHT.apk'))
assert signer==['a80f981794b8c7fe8c44a0ff52a5d65a8550b703f7046416a13151e17c8f8213']
assert ota.pack_build(ota.read_pack(old))==ota.pack_build(pack)
ticket=replay.ticket_from(root)
def examine(label,a,b):
    note('identity',label,a==b,[(k,str(a.get(k))[:140],str(b.get(k))[:140]) for k in set(a)|set(b) if a.get(k)!=b.get(k)][:12])
examine('apk-vs-pck',json.loads(pin),json.loads(pack.metadata[ota.SEED]))
examine('ticket-vs-pck',ticket['pin'],json.loads(pack.metadata[ota.SEED]))
examine('ticket-vs-apk',ticket['pin'],json.loads(pin))
note('startup pin',pack.metadata[ota.PIN][:500])
src=ticket['pin']['source']
rows=next(iter(ticket['proof']['sources'][src].values()))
assert len(rows)==445 and REQUIRED<=rows.keys()
note('startup',len(rows),len(REQUIRED),hashlib.sha256(pack.metadata[ota.PIN]).hexdigest(),hashlib.sha256(pack.metadata[replay.PRODUCER_IMPORT]).hexdigest())
if info['version_code']==1792:
    last=fetch('twilight-update-1791.pck')
    assert ota.sha256(last)=='b3b65f1accfc008f952f25e5f6a52bfff9f7027f3008a050a1319b7634316a4b'
    oldpack=ota.read_pack(last,capture=replay.capture)
    assert ota.pack_build(oldpack)['compat_key']==official['compat_key']
    examine('1791-to-next-seed',json.loads(oldpack.metadata[ota.SEED]),json.loads(pack.metadata[ota.SEED]))
    examine('1791-to-next-pin',json.loads(oldpack.metadata[ota.PIN]),json.loads(pack.metadata[ota.PIN]))
    note('same producer',oldpack.metadata[replay.PRODUCER_IMPORT]==pack.metadata[replay.PRODUCER_IMPORT])
    assert all(oldpack.metadata[k]==pack.metadata[k] for k in [ota.PIN,replay.PRODUCER_IMPORT])
    note('verified 1791 compatibility',True)
assert json.loads(pin)==json.loads(pack.metadata[ota.SEED])
assert official['compat_key']=='3d70e47cca23ffc4237db51ba7bfb0f3bdcf1271e8029e811c6edaf496b1503f'
assert hashlib.sha256(pack.metadata[ota.PIN]).hexdigest()=='e4371d9a8e52b0a79b196b3c37aec8a524cb06e1eab8df897bd17cc004c889a3'
assert hashlib.sha256(pack.metadata[replay.PRODUCER_IMPORT]).hexdigest()=='49b9334e8a7ddc3ebacd6c3d7c4a497820f038d9e8e0ca67c87827e94840c39a'
if info.get('sealed',False):
    assert json.loads(pin)==ticket['pin']
else:
    assert ota.is_plain_seed(pack) and ota.is_plain_seed(ota.read_pack(old))
    note('ordinary OTA verified. No approved startup ticket embedded. Same shell line and base pin as 1791.')
note('public verified',official['version_name'],official['commit'])

assert info['sealed'] is True
replay.verify_publication(root,update,feed,commit,base,[tmp/'TWILIGHT.apk'])
officialpack,proof_pin,proof=replay.reviewed_pack(root,update,ticket)
assert ticket["reference"]["commit"]=="54922bb8aa755c35c32c85a73f2f56057418e3ce" and ota.digest(ota.encode(ticket))=="db99ed1fd6326ac1d931d3f30c42525b30ef172cb65061fdba19f362924a8921"
note('verified runtime identity and proof',replay.runtime_identity(officialpack),ota.digest(ota.encode(ticket)))
client,certificate,pin1=shell(tmp/'client1791.apk')
interim,certificate2,pin2=shell(tmp/'client1792.apk')
assert certificate==certificate2==signer and pin1==pin==proof_pin and json.loads(pin2)=={}
for app in [client,interim]:
    assert ota.pack_build(ota.read_pack(app))['compat_key']==official['compat_key']
first=tmp/'interim/update.json'
ordinary=tmp/'interim/twilight-update.pck'
inter=ota.official_identity(first,ordinary)
assert inter['version_code']==1792 and inter['compat_key']==official['compat_key']
probe=Path(__file__).parent/'check_offer.gd'
stage2=work/'next.gd'
script=(root/'tools/boot/stage_startup_ota.gd').read_text()
needle='or FileAccess.file_exists("user://update/active.json")'
assert script.count(needle)==1
stage2.write_text(script.replace(needle,'or updater.active.get("sha256","") != OS.get_environment("PROBE_SHA")'))
def stage(client,target,feed,path,previous=''):
    app=work/target
    app.mkdir(exist_ok=True)
    env=dict(os.environ,XDG_DATA_HOME=str(app/'data'),XDG_CONFIG_HOME=str(app/'config'),XDG_CACHE_HOME=str(app/'cache'),PROBE_SRC=src,PROBE_SHA=previous)
    (app/'cache').mkdir(exist_ok=True)
    step=stage2 if previous else root/'tools/boot/stage_startup_ota.gd'
    cmd=[engine,'--headless','--main-pack',client,'--script']
    if path:
        out=subprocess.check_output(cmd+[step,'--',feed,path],cwd=app,env=env,text=True,stderr=subprocess.STDOUT,timeout=100)
        assert 'STARTUP_OTA_STAGED '+ota.sha256(path) in out,out[-390:]
    env.update(PROBE_SHA=ota.sha256(path) if path else '',PROBE_ALLOWED='no' if path==ordinary else 'yes')
    result=subprocess.run(cmd+[probe],cwd=app,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=100)
    note('client route',target,[l[:260] for l in result.stdout.splitlines() if l.startswith(('AUTH ','ERROR:','UNEXPECTED','SCRIPT ERROR:'))])
    assert not result.returncode and 'AUTH ' in result.stdout and 'SCRIPT ERROR:' not in result.stdout
stage(client,'chain',first,ordinary)
stage(client,'chain',feed,update,inter['pck_sha256'])
stage(client,'direct',feed,update)
stage(interim,'interim',feed,update)
stage(old,'fresh',None,None)
note('published paths verified',official['version_name'],official['commit'])
