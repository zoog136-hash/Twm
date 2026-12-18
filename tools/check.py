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
work=tmp/'proof'
work.mkdir()
source=tmp/'source523'
bundle=tmp/'archive'
pin=bundle/'source523_seed.json'
engine=str(tmp/'Godot_v4.7.2-stable_linux.x86_64')
version=subprocess.check_output([engine,'--version'],text=True).strip()
commit="1c6c6a145a978a125175c719764498d87d1a77f8"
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
previous=tmp/'twilight-update-1789.pck'
feed=tmp/'update.json'
official=ota.official_identity(feed,previous)
assert official['commit']=='1c6c6a145a978a125175c719764498d87d1a77f8' and official['version_code']==1789 and official['pck_sha256']=='bc1a36e36b5332e9dad93f7966b9ca18830eec5159f97093d28d762d962641ca'
pub=ota.read_pack(previous,capture=replay.capture)
src=json.loads(pin.read_bytes())['source']
assert set(publish.selection_bindings(source).values())=={src}
old,signer,oldpin=shell(tmp/'TWILIGHT.apk')
assert ota.pack_build(ota.read_pack(old))==ota.pack_build(pub) and json.loads(oldpin)==dict(json.loads(pin.read_bytes()),release_tag='startup-523.1779')
checked=replay.ticket_from(root)
rows=next(iter(checked['proof']['sources'][src].values()))
assert len(rows)==445 and REQUIRED<=rows.keys() and checked['pin']==json.loads(oldpin)
note('official',official['commit'],official['pck_sha256'],len(rows))
import build_startup_bakes as bake
import build_startup_bake_reuse as reuse
import argparse, shutil, hashlib
prior_pin, indexes=publish.published_archives(pin.read_bytes(),bundle,'startup-523.1779')
assert json.loads(prior_pin)==json.loads(oldpin)
prior_index,previous_files=next(iter(indexes.items()))
assert len(indexes)==1 and len(previous_files)==445
assert all(meta['key']==rows[k]['previous_key'] and meta['sha256']==rows[k]['sha256'] for k,meta in previous_files.items())
patch="af9edfb06b23f864bfa20a735cba6d40760d2637"
run('git','fetch','--depth=2','--no-tags','--filter=blob:none','origin',patch)
assert subprocess.check_output(['git','rev-parse',patch+'^'],text=True).strip()==commit
run('git','checkout','--detach',patch)
commit=patch
assert subprocess.check_output(['git','rev-parse','HEAD^{tree}'],text=True).strip()=='e5e79a99655c5c46379f9c0fb36b8577187fe6af'
note('approved tree',commit)
assert replay.prepare(root,checked)=='ordinary'
(root/replay.PRODUCER_IMPORT).write_bytes(pub.metadata[replay.PRODUCER_IMPORT])
run(engine,'--headless','--editor','--path',root,'--import')
translations=['data/lineagem_base508/monster_full/monster_missing_members.'+ext+'.translation' for ext in ('bytes','name','crc32')]
run('git','restore','--worktree','--',*translations)
stamp(1790)
candidate=work/'local-only.pck'
ota.export_godot(root,engine,candidate,ordinary=True)
new=ota.read_pack(candidate,capture=replay.capture)
assert ota.is_plain_seed(new) and replay.apk_line(root,candidate)=='same'
assert ota.pack_build(new)['compat_key']==official['compat_key'] and ota.pack_build(new)['commit']==commit
note('same apk',pub.metadata[ota.PIN]==new.metadata[ota.PIN], 'producer import equal',pub.metadata[replay.PRODUCER_IMPORT]==new.metadata[replay.PRODUCER_IMPORT])
clean=work/'clean'
prep.stage_selection(source,clean)
(clean/'startup_bakes').rename(work/'prior-index')
assert prep.installed_selection(source)==prep.installed_selection(clean)
independent=work/'independent'
independent.mkdir()
args=argparse.Namespace(godot=engine,previous_pack=old,candidate_pack=candidate,source523_pack=clean,timeout=1550)
cache,eng,first=ota.compile_startup_cache(args,new,src,independent,prepare_all=True)
fresh=reuse.read_verified_cache(cache,only=set(previous_files),required=REQUIRED)
assert fresh.keys()==previous_files.keys(), sorted(set(previous_files)-fresh.keys())
expected={'equipment_rules','equipment_rules_catalog_records','world_initial_item_weights'}
changed={k for k in fresh if fresh[k]['sha256']!=previous_files[k]['sha256'] or fresh[k]['bytes']!=previous_files[k]['bytes']}
keys={k for k in fresh if fresh[k]['key']!=previous_files[k]['key']}
note('independent',len(fresh),first,'changed',len(changed),sorted(changed)[:40],'keys',len(keys),sorted(keys)[:40])
assert changed == expected|{'equipment_rules_cold'}
assert len(changed)<40 and changed<=keys
delta_dir=work/'delta'
delta_dir.mkdir()
delta_entries=bake.collect(cache,only=changed)
delta=delta_dir/'ticket-changes.zip'
dp=bake.write_archive(delta,delta_entries)
bake.check_crc(delta)
di,den=reuse.read_pinned_archive(delta,dp)
assert den=={k:fresh[k] for k in changed}
note('delta zip',dp)
manifest=ota.encode(dict(input_sha256=ota.sha256(bundle/'twilight523-startup-01.zip'),changes=dp,keys={k:fresh[k]['key'] for k in sorted(keys-changed)}))
note('reconstruction metadata',len(manifest),ota.digest(manifest))
def unpack_exact(archive,pinrow,target):
    _,metas=reuse.read_pinned_archive(archive,pinrow)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        members=set(z.namelist())
        assert len(members)==len(z.infolist())
        members.remove(bake.INDEX)
        for name,row in metas.items():
            assert re.fullmatch('[a-zA-Z_0-9]+',name)
            out=target/(name+'.bin')
            with out.open('xb') as stream:
                for n in range((row.get('stored_bytes',row['bytes'])+bake.CHUNK-1)//bake.CHUNK):
                    part='data/'+name+'/'+str(n)
                    members.remove(part)
                    stream.write(z.read(part))
            assert ota.sha256(out)==row.get('stored_sha256',row['sha256']) and out.stat().st_size==row.get('stored_bytes',row['bytes'])
    assert not members
    return metas
original=work/'original'
original.mkdir()
prev=unpack_exact(bundle/'twilight523-startup-01.zip',json.loads(oldpin)['archives'][0],original)
again=unpack_exact(delta,dp,delta_dir)
combined={}
for k in sorted(previous_files):
    if k in again:
        row,path=again[k],delta_dir/(k+'.bin')
    else:
        row,path=prev[k].copy(),original/(k+'.bin')
        row['key']=json.loads(manifest)['keys'].get(k,row['key'])
    assert all(row[x]==fresh[k][x] for x in ['key','bytes','sha256'])
    combined[k]=(row,path)
private=work/'reconstructed'
private.mkdir()
parts=bake.write_shards(private,combined)
assert len(parts)==1
archive=private/'twilight523-startup-01.zip'
newpin=private/'source523_seed.json'
newpin.write_bytes(ota.encode(dict(schema=bake.BUILD_SCHEMA,source=src,archives=parts)))
approved=reuse.approved_indexes(newpin.read_bytes(),src)
actual,files=reuse.read_pinned_archive(archive,parts[0])
assert approved=={actual} and actual!=prior_index and set(files)==set(previous_files)
attest=publish.selection_proof({actual:files},fresh)
assert set(attest[actual])==set(files)
note('reconstructed',len(files),parts[0],ota.sha256(newpin),'raw same',sum('encoding' not in x for x in files.values()))
assert ota.sha256(archive)=='3e4854956d65a80da918e00d7d2c964824abbf9fd8f3b82c802d1a8f35233a92' and archive.stat().st_size==93073044
assert ota.sha256(newpin)=='f2ac9c33c3d3a106596abda3680e565e7e685d15ae49b6084081fccdacdece26'
assert actual=='ab0fc63ba3bbbd0d128c103bcbb2422cb604d956bdc116f35e9b1825f79650d8'
assert len(REQUIRED)==9 and all(fresh[k]['key']==files[k]['key'] and fresh[k]['sha256']==files[k]['sha256'] for k in REQUIRED)
note('verified exact approved ZIP and all nine independently compiled models')
