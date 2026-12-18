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
previous=tmp/'twilight-update-1791.pck'
feed=tmp/'update.json'
official=ota.official_identity(feed,previous)
assert official['commit']=='8c29037089f49c88b0eb6882759b8a7805379960' and official['version_code']==1791 and official['pck_sha256']=='b3b65f1accfc008f952f25e5f6a52bfff9f7027f3008a050a1319b7634316a4b'
pub=ota.read_pack(previous,capture=replay.capture)
src=json.loads(pub.metadata[ota.SEED])['source']
assert set(publish.selection_bindings(source).values())=={src}
old,signer,oldpin=shell(tmp/'TWILIGHT.apk')
assert ota.pack_build(ota.read_pack(old))==ota.pack_build(pub) and json.loads(oldpin)==json.loads(pub.metadata[ota.SEED])
checked=replay.ticket_from(root)
rows=next(iter(checked['proof']['sources'][src].values()))
assert len(rows)==445 and REQUIRED<=rows.keys() and checked['pin']==json.loads(oldpin)
note('official',official['commit'],official['pck_sha256'],len(rows))
import build_startup_bakes as bake
import build_startup_bake_reuse as reuse
import argparse, shutil, hashlib
previous_files=rows
assert replay.prepare(root,checked)=='ordinary'
(root/replay.PRODUCER_IMPORT).write_bytes(pub.metadata[replay.PRODUCER_IMPORT])
run(engine,'--headless','--editor','--path',root,'--import')
translations=['data/lineagem_base508/monster_full/monster_missing_members.'+ext+'.translation' for ext in ('bytes','name','crc32')]
run('git','restore','--worktree','--',*translations)
stamp(1793)
candidate=work/'local-only.pck'
ota.export_godot(root,engine,candidate,ordinary=True)
new=ota.read_pack(candidate,capture=replay.capture)
assert ota.is_plain_seed(new) and replay.apk_line(root,candidate)=='same'
assert ota.pack_build(new)['compat_key']==official['compat_key'] and ota.pack_build(new)['commit']==commit
assert pub.metadata[ota.PIN]==new.metadata[ota.PIN] and pub.metadata[replay.PRODUCER_IMPORT]==new.metadata[replay.PRODUCER_IMPORT]
note('same apk',pub.metadata[ota.PIN]==new.metadata[ota.PIN], 'producer import equal',pub.metadata[replay.PRODUCER_IMPORT]==new.metadata[replay.PRODUCER_IMPORT])
clean=work/'clean'
prep.stage_selection(source,clean)
(clean/'startup_bakes').rename(work/'prior-index')
assert prep.installed_selection(source)==prep.installed_selection(clean)
plainsha=ota.sha256(candidate)
independent=work/'independent'
independent.mkdir()
proof_inputs=argparse.Namespace(godot=engine, previous_pack=old,candidate_pack=candidate,source523_pack=clean,timeout=1600)
cache,verified_engine,first_move=ota.compile_startup_cache(proof_inputs,new,src,independent,prepare_all=True)
note('mounted private candidate',first_move,verified_engine)
fresh=reuse.read_verified_cache(cache,only=set(previous_files),required=REQUIRED)
assert fresh.keys()==previous_files.keys(), sorted(set(previous_files)-fresh.keys())
digest=[k for k in rows if fresh[k]['sha256']!=rows[k]['sha256']]
keys=[k for k in rows if fresh[k]['key']!=rows[k]['key']]
note("compare",len(rows),"changed",digest,"keys",keys)
for k in sorted(REQUIRED):
    note("COLD",k,fresh[k]['sha256'],fresh[k]['sha256']==rows[k]['sha256'],fresh[k]['key']==rows[k]['key'])
assert len(REQUIRED)==9 and not keys and not digest
note("matches approved production",len(fresh),len(REQUIRED))
archive=tmp/"twilight523-startup-01.zip"
pin0=checked["pin"]["archives"][0]
assert archive.stat().st_size==pin0["archive_bytes"] and ota.sha256(archive)==pin0["archive_sha256"]
assert json.loads(oldpin)==checked['pin']==json.loads(pub.metadata[ota.SEED])
# The public app already has a tagged receipt. Verify the embedded pin sans tag
# against the approved input, then compare the whole tagged receipt, byte for byte.
raw=dict(json.loads(oldpin))
tag=raw.pop("release_tag")
tagged,indexes=publish.published_archives(ota.encode(raw),archive.parent,tag)
assert tagged==oldpin and tagged==pub.metadata[ota.SEED]
proof_rows=publish.selection_proof(indexes,fresh)
assert proof_rows==checked['proof']['sources'][src]
proof_obj={"schema":publish.SCHEMA,"pin_sha256":ota.digest(tagged),"engine":verified_engine,"build_sha256":ota.digest(new.metadata[ota.BUILD_INFO]),"sources":{src:proof_rows},publish.BINDINGS:publish.proof_bindings({src:clean})}
publish.check_proof_selections(proof_obj)
assert {**checked['proof'],"build_sha256":proof_obj['build_sha256']}==proof_obj
proof=ota.encode(proof_obj)
embedded=work/'receipt.json'
embedded.write_bytes(tagged)
sealed=work/'verified.pck'
proofpath=root/ota.PROOF
with proofpath.open('xb') as out:out.write(proof)
try:ota.export_godot(root,engine,sealed,ordinary=True,seed_pin=embedded)
finally:proofpath.unlink()
sealedsha=ota.sha256(sealed)
publish.verify_final(new,ota.read_pack(sealed,capture=replay.capture),tagged,proof)
assert ota.sha256(candidate)==plainsha and ota.sha256(sealed)==sealedsha
status={"status":"included","release_tag":tag,"proof_bytes":len(proof),"prepared_pin_sha256":ota.digest(tagged),"proof_sha256":ota.digest(proof),"pck_bytes":sealed.stat().st_size,"pck_sha256":sealedsha}
ticket=replay.seal(root,sealed,status)
assert ticket['proof']==proof_obj and ticket['pin']==checked['pin'] and ticket['producer_import']==checked['producer_import']
note('seal proof',json.dumps({k:v for k,v in ticket.items() if k not in ['proof','pin','producer_import']}),ticket['proof']['build_sha256'],ota.digest(ota.encode(ticket)))
target_pck=work/'replayed.pck'
replay.export(root,engine,target_pck,ticket)
target_info=ota.pack_build(ota.read_pack(target_pck))
target_info['pck_sha256']=ota.sha256(target_pck)
target_feed=work/'private-feed.json'
target_feed.write_bytes(ota.encode(dict(target_info,schema="twilight-update-feed-v1",file="twilight-update-1793.pck",size=target_pck.stat().st_size,sha256=target_info['pck_sha256'],url="https://example.invalid/twilight-update-1793.pck")))
assert target_info==ota.official_identity(target_feed,target_pck)
note('private candidate',target_info)
here=Path(__file__).parent
req=work/'required.json'
req.write_text(json.dumps({k:rows[k] for k in sorted(REQUIRED)}))
def origin_env(folder):
    e={k:v for k,v in os.environ.items() if not k.startswith("TWILIGHT_")}
    e.update(XDG_DATA_HOME=str(folder/'data'),XDG_CONFIG_HOME=str(folder/'config'),XDG_CACHE_HOME=str(folder/'cache'),
            TWILIGHT_BAKE_DISK_REQUIRED="1",CHECK_ROWS=str(req),TWILIGHT_EXPECT_STARTUP_SOURCE=src)
    Path(e["XDG_CACHE_HOME"]).mkdir(parents=True,exist_ok=True)
    return e
def chooser(label,folder,installed,env,choice=''):
    msg,_=prep.run_game(engine,old,here/'chooser.gd',installed,folder,dict(env,ZIP_CHOICE=str(choice)),900)
    data=json.loads(next(l[6:] for l in msg.splitlines() if l.startswith('ROUTE ')))
    assert data["source"]==src and not data["bad"]
    note('choice',label,data['builtin'],data['active'],{k:(len(v) if type(v)==list else v) for k,v in data.items() if k not in {'source','bad','builtin','active'}},sorted(REQUIRED-set(data['valid'])))
    return data
def boot(label,folder,installed,e,first):
    receipt=folder/(label+'.json')
    opts=folder/'options.json'
    opts.write_text(json.dumps(prep.make_options(installed)))
    env2=dict(e,TWILIGHT_ENTRY_OPTIONS=str(opts),TWILIGHT_ENTRY_RESULT=str(receipt),TWILIGHT_FULLSTARTUP_MOVEMENT_PROBE="1",
            TWILIGHT_FULLSTARTUP_CONDITION="first" if first else "next",TWILIGHT_FULLSTARTUP_BAG_PROBE="1")
    messages,elapsed=prep.run_game(engine,old,here/'start.gd',installed,folder,env2,1650)
    boot=json.loads(receipt.read_text())
    assert boot["ok"] and boot["startup_source_key"]==src and boot['phases_us']['first_movement_engine_us']>0
    hits=set(re.findall(r"\bev=cache stage=(\S+)[^\n]*\bresult=hit\b",messages))
    seeds=set(re.findall(r"\bev=cache stage=(\S+)[^\n]*\bseed=true[^\n]*\bresult=hit\b",messages))
    note('boot',label,elapsed,boot['phases_us']['first_movement_engine_us']//1000,'bag',boot['bag_probe'].get('original_inventory_route'),'required hits',len(REQUIRED&hits),'seed hits',len(REQUIRED&seeds),'missing events',sorted(REQUIRED-hits))
    state=json.loads(next(l[5:] for l in messages.splitlines() if l.startswith('TREE ')))
    if first:state["save_sha"]=next(l[6:] for l in messages.splitlines() if l.startswith('SAVED '))
    save=Path(next(l[9:] for l in messages.splitlines() if l.startswith('TESTSAVE ')))
    assert save.resolve().is_relative_to(folder.resolve()) and save.exists()
    if first:(folder/"save_path.txt").write_text(str(save))
    note('choices',label,[l for l in messages.splitlines() if l.startswith('CHOICE ')])
    note('tree',label,state)
    return state
def profile_case(label,already):
    folder=work/label
    folder.mkdir()
    installed=folder/'installed'
    prep.stage_selection(source,installed)
    original=prep.installed_selection(installed)
    e=origin_env(folder)
    init=chooser(label+'-1791',folder,installed,e,archive if already else '')
    if already:assert init['accepted']
    before=boot('old-'+label,folder,installed,e,True)
    save=Path((folder/"save_path.txt").read_text())
    initial_save=ota.sha256(save)
    index=installed/'startup_bakes'/pin0["index_sha256"]
    baked={p.name:ota.sha256(p) for p in index.glob('*') if p.is_file()}
    note('installed files',label,len(baked))
    messages=ota.run_startup_tool(engine,old,"stage_startup_ota",[target_feed,target_pck],folder,e,900)
    assert "STARTUP_OTA_STAGED "+target_info["pck_sha256"] in messages
    e["TWILIGHT_EXPECT_STARTUP_OTA_SHA"]=target_info["pck_sha256"]
    after_mount=chooser(label+'-mounted',folder,installed,e)
    assert after_mount['active']==target_info["version_name"]
    if not already and archive:
        choose=chooser(label+'-offered',folder,installed,e,archive)
        note('post-update ZIP accepted',label,choose.get('accepted'))
    note('save intact after update and choice before gameplay',label,ota.sha256(save)==initial_save)
    assert ota.sha256(save)==initial_save
    after=boot('updated-'+label,folder,installed,e,False)
    final=chooser(label+'-after',folder,installed,e)
    note('preservation',label,original==prep.installed_selection(installed),{k:v for k,v in before.items() if k!='save_sha'}=={k:v for k,v in after.items() if k!='save_sha'},len(baked),all(ota.sha256(index/name)==sha for name,sha in baked.items()),len(final['valid']))
    assert original==prep.installed_selection(installed) and all(ota.sha256(index/name)==sha for name,sha in baked.items())
    assert {k:v for k,v in before.items() if k!="save_sha"}=={k:v for k,v in after.items() if k!="save_sha"} and after["tickets"]==2 and all(x[2] for x in after["recipes"])
failed=[]
for label,prior in [('installed',True),('absent',False)]:
    if prior and not archive:
        note("no exact archive")
        failed.append(label)
        continue
    try:profile_case(label,prior)
    except Exception as err:
        import traceback
        traceback.print_exc()
        note('failed',label,str(err)[:390])
        failed.append(label)
assert not failed,failed
