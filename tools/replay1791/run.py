import json, re, os, math, sys, subprocess, shutil, hashlib, statistics, tempfile
from pathlib import Path
from collections import defaultdict
here=Path(__file__).parent
base="8c29037089f49c88b0eb6882759b8a7805379960"
refs={"A":"8c29037089f49c88b0eb6882759b8a7805379960","B":"b4473d9d34c7d472ffbbb667243371cc99b311ec"}
suites={'shop':'ABBA'}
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
    command=[engine,'--headless','--path',root,*options]
    if name.startswith('shopGL'):
        env['LIBGL_ALWAYS_SOFTWARE']='1'
        command=['xvfb-run','-a','-s','-screen 0 2304x1296x24',engine,'--display-driver','x11','--rendering-method','gl_compatibility','--audio-driver','Dummy','--disable-vsync','--max-fps','60','--path',root,*options]
    p=subprocess.run(command,cwd=root,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=680)
    lines=p.stdout.splitlines()
    if name.startswith('shopGL'):print('PLAY raster',name,[s[:200] for s in lines if 'OpenGL' in s or 'llvmpipe' in s][:3])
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
    for path in sorted(changed | {"scripts/ui/source_card_presentation.gd","scripts/ui/original_ui/source_pack.gd","scripts/ui/original_ui/sprite_scene.gd"}):
        if path==shop:continue
        (root/path).write_bytes(git('show',refs[tag]+':'+path))
    ui='scripts/ui/original_ui/'
    patch(ui+'source_pack.gd','var decoded: Dictionary=PIXELS.decode(page,frame,cocos_pixels and premultiplied)','var pma_at:=Time.get_ticks_usec()\n\t\t\tvar decoded: Dictionary=PIXELS.decode(page,frame,cocos_pixels and premultiplied)\n\t\t\tFRAME_HITCH.detail("probe.atlas_decode",pma_at)')
    patch(ui+'source_pack.gd','original=cocos_premultiply(original)','var pma_at:=Time.get_ticks_usec()\n\t\t\t\toriginal=cocos_premultiply(original)\n\t\t\t\tFRAME_HITCH.detail("probe.plain_pma",pma_at)')
    patch(ui+'source_pack.gd','FRAME_HITCH.detail("ui.page_verified_decode",started)','FRAME_HITCH.detail("ui.page_verified_decode",started)\n\tFRAME_HITCH.detail("probe.page."+member.get_file(),started)')
    patch(ui+'sprite_scene.gd','var result: Dictionary=nested.configure(source_pack,member,inspection_only,project_binding.get("bindings",{}))','var child_at:=Time.get_ticks_usec()\n\tvar result: Dictionary=nested.configure(source_pack,member,inspection_only,project_binding.get("bindings",{}))\n\tFRAME_HITCH.detail("probe.config."+member.get_file(),child_at)')
    patch(ui+'source_pack.gd',"var premultiplied: bool=false","var probe_member: String=\"\"\n\tvar premultiplied: bool=false")
    patch(ui+'source_pack.gd',"var page: Image=_page(str(atlas.get(\"page\",\"\")))","probe_member=str(atlas.get(\"page\",\"\")).get_file()\n\t\t\tvar page: Image=_page(str(atlas.get(\"page\",\"\")))")
    patch(ui+'source_pack.gd',"var decoded: Dictionary=PIXELS.decode(page,frame,cocos_pixels and premultiplied)","var decoded: Dictionary=PIXELS.decode(page,frame,cocos_pixels and premultiplied)\n\t\t\t_probe_store_page(probe_member,\"pixels\",Time.get_ticks_usec()-pma_at)")
    patch(ui+'source_pack.gd',"var result:=ImageTexture.create_from_image(original)","var probe_start:=Time.get_ticks_usec()\n\tvar result:=ImageTexture.create_from_image(original)\n\t_probe_store_page(probe_member,\"upload\",Time.get_ticks_usec()-probe_start)")
    patch(ui+'source_pack.gd',"var file:=FileAccess.open(path,FileAccess.READ)\n\t\tif file==null:\n\t\t\tlast_error=\"source_hash_or_size:\"+member","var read_at:=Time.get_ticks_usec()\n\t\tvar file:=FileAccess.open(path,FileAccess.READ)\n\t\tif file==null:\n\t\t\tlast_error=\"source_hash_or_size:\"+member")
    patch(ui+'source_pack.gd',"if raw.size()!=length:\n\t\t\t\tlast_error=","_probe_store_page(member.get_file(),\"read\",Time.get_ticks_usec()-read_at)\n\t\t\tvar verified_at:=Time.get_ticks_usec()\n\t\t\tif raw.size()!=length:\n\t\t\t\tlast_error=")
    patch(ui+'source_pack.gd',"return _decode_rgba_png(raw)","_probe_store_page(member.get_file(),\"verify\",Time.get_ticks_usec()-verified_at)\n\t\t\tvar decode_at:=Time.get_ticks_usec()\n\t\t\tvar probe_image: Image=_decode_rgba_png(raw)\n\t\t\t_probe_store_page(member.get_file(),\"decode\",Time.get_ticks_usec()-decode_at)\n\t\t\treturn probe_image")
    if tag=='B':
        patch(ui+'source_pack.gd',"var file := FileAccess.open(work.path,FileAccess.READ)","var read_at:=Time.get_ticks_usec()\n\tvar file := FileAccess.open(work.path,FileAccess.READ)")
        patch(ui+'source_pack.gd',"if raw.size()!=work.bytes: return","var verified_at:=Time.get_ticks_usec()\n\tif raw.size()!=work.bytes: return")
        patch(ui+'source_pack.gd',"var image: Image = _decode_rgba_png(raw)","var decode_at:=Time.get_ticks_usec()\n\tvar image: Image = _decode_rgba_png(raw)\n\twork[\"probe\"]={\"read\":verified_at-read_at,\"verify\":decode_at-verified_at,\"decode\":Time.get_ticks_usec()-decode_at}")
        patch(ui+'source_pack.gd',"if WorkerThreadPool.wait_for_task_completion(job.task)!=OK: continue\n\t\tvar work: Dictionary = job.work","if WorkerThreadPool.wait_for_task_completion(job.task)!=OK: continue\n\t\tvar work: Dictionary = job.work\n\t\tfor label: String in work.get(\"probe\",{}):_probe_store_page(str(work.path).get_file(),label,work.probe[label])")
        patch(ui+'source_pack.gd',"for job: Dictionary in jobs:\n\t\tif WorkerThreadPool.wait_for_task_completion(job.task)!=OK: continue","var joins_at:=Time.get_ticks_usec()\n\tfor job: Dictionary in jobs:\n\t\tif WorkerThreadPool.wait_for_task_completion(job.task)!=OK: continue")
        patch(ui+'source_pack.gd',"FRAME_HITCH.detail(\"ui.page_join\",started)","_probe_store_page(\"join\",\"main\",Time.get_ticks_usec()-joins_at)\n\tFRAME_HITCH.detail(\"ui.page_join\",started)")
    with (root/ui/'source_pack.gd').open('a') as f:f.write("\nstatic func _probe_store_page(member: String, part: String, elapsed: int) -> void:\n\tif not FRAME_HITCH.sampling or not member in [\"Atlas_Texture2.png\",\"Atlas_Texture4.png\",\"join\"]:return\n\tvar key: String=\"probe.split.\"+member+\".\"+part\n\tif not FRAME_HITCH.actions.has(key):FRAME_HITCH.actions[key]=[0,0]\n\tFRAME_HITCH.actions[key][0]+=elapsed\n\tFRAME_HITCH.actions[key][1]+=1\n")
    shoprt='scripts/shop/source523_shop_runtime.gd'
    patch(shoprt,'var identity: Dictionary=catalog.shelf_identity' if tag!='A' else 'var identity: Dictionary=_source_item_identity(int(row.ItemClassID))','var identity_at:=Time.get_ticks_usec()\n\t'+('var identity: Dictionary=catalog.shelf_identity' if tag!='A' else 'var identity: Dictionary=_source_item_identity(int(row.ItemClassID))'))
    patch(shoprt,'if identity.get("excluded")==true and not clan_box:', 'preload("res://scripts/boot/frame_hitch_log.gd").detail("probe.identity",identity_at)\n\tif identity.get("excluded")==true and not clan_box:')
    patch('scripts/ui/source_card_presentation.gd','static func detail(record: Dictionary, acquired: bool, detail_view: bool = true) -> Dictionary:', '''static var count_calls:=0
static func detail(record: Dictionary, acquired: bool, detail_view: bool = true) -> Dictionary:
\tcount_calls+=1''')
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
for test in [shop,cards]:
    include(test)
    (root/test).write_text(Path(test).read_text()+'\n'+(here/'common.txt').read_text()+'\n')
log='scripts/boot/frame_hitch_log.gd'
patch(log,'static var _details: Dictionary = {}','static var _details: Dictionary = {}\nstatic var actions: Dictionary={}\nstatic var sampling: bool=false')
patch(log,'if not _details.has(operation):', '''if sampling:
\t\tif not actions.has(operation):actions[operation]=[0,0]
\t\tactions[operation][0]+=elapsed
\t\tactions[operation][1]+=1
\tif not _details.has(operation):''')
def candidate_checks():
    candidate=git('show',refs['B']+':'+shop).decode()
    block=candidate.split('\t# Check the compact listing')[1].split('\twindow.close()')[0]
    block=block[block.index('\tvar ids:'):]
    patch(shop,'\twindow.close()','\tif runtime.catalog.has_method("shelf_identity"):\n'+''.join('\t'+x+'\n' for x in block.splitlines())+'\twindow.close()')
candidate_checks()
patch(shop,'var initial: int=runtime.merchant_inventory_reads','assert(not synthetic)\n\tvar initial: int=runtime.merchant_inventory_reads\n\tbegin_input("shop")')
patch(shop,'for i: int in 5:await process_frame','mark_input("enter")\n\tfor i: int in 5:await process_frame\n\tmark_input("ready")')
patch(shop,'await _tap(paypoint)\n\tawait _tap(paypoint)','mark_input("prepay")\n\tawait _tap(paypoint)\n\tmark_input("paid")\n\tawait _tap(paypoint)\n\tend_input()\n\tprint("OUTCOME shelf ",JSON.stringify(offers,"",true,true).sha256_text()," ",offers.size())')
patch(cards,'await frames(20)\n\tworld.hud.card_fusion_requested','await frames(20)\n\tseed(1791)\n\tworld.source_shop.inventory_tickets.random.seed=1791\n\tmeasured_world=world\n\tworld.hud.card_fusion_requested')
patch(cards,'else:await tap(point)','else:await use_pack(point,category+"-1")')
patch(cards,'await tap(again)\n\t\t\tawait tap(again)','await use_pack(again,category+"-2")\n\t\t\tawait tap(again)')
patch(cards,'await tap(again)\n\t\tawait frames(12)','await use_pack(again,category+"-3")\n\t\tawait frames(12)')
patch(cards,'await settled(window)','await visible_faces(window)',True)
patch(cards,'await tap(open_point)\n\tif "--quick"','await turn_all(open_point)\n\tif "--quick"')
patch(cards,'await tap(window_point(window,"Nd_ButtonSet/Btn_Open"))','await turn_all(window_point(window,"Nd_ButtonSet/Btn_Open"))',True)
patch(cards,'print("BAG_LAST "', 'print("OUTCOME last ",category," ",world.source_shop.inventory_tickets.random.state," ",int(world.inventory.get("다이아",0))-diamond)\n\t\tprint("BAG_LAST "')
(root/cards).write_text((root/cards).read_text()+(here/'cards.txt').read_text())
def stats(values):
    v=sorted(values)
    return [len(v),round(statistics.mean(v)/1000,2),round(statistics.median(v)/1000,2),round(v[math.ceil(len(v)*.95)-1]/1000,2),round(max(v)/1000,2),sum(x>16000 for x in v),sum(x>50000 for x in v)]
def run(suite,n,tag):
    apply(tag)
    name=suite+('GL' if n>=10 else '')+str(n)+tag
    print('PLAY start',name,flush=True)
    path=shop if suite=='shop' else cards
    args=['--combined-cart'] if suite=='shop' else ['--retry-pack','--native-retry','--quick']
    options=['--script','res://'+path,'--','--source523-pack='+str(pack),'--pack='+str(pack/'ui')]
    lines=launch(name,options+args)
    marker='MERCHANT_CART_WEIGHT_RESULT ' if suite=='shop' else 'GACHA_SHORTCUT_RESULT '
    ok=False
    outcomes=[]
    obs=[]
    for line in lines:
        if line.startswith(marker):
            print('PLAY result',name,line[:420])
            ok='skip_reason' not in line
        if line.startswith(('OUTCOME ','SHOP_LIST_BENCH ')):
            outcomes.append(line)
            if suite=='shop':print('PLAY',name,line)
        if line.startswith('PROBE '):
            row=json.loads(line[6:])
            obs.append(row)
            print('PLAY probe',name,row['name'],json.dumps(row['marks']),stats(row['frames']))
            if n<4 or n>=10:print('PLAY detail',name,row['name'],json.dumps(row['details']))
    sig=hashlib.sha256(str(outcomes).encode()).hexdigest()
    print('PLAY outcome',name,len(outcomes),sig,flush=True)
    assert ok and len(obs)==(1 if suite=='shop' else 12)
    return sig,obs
def report(suite,data):
    buckets=defaultdict(list)
    for tag,rows in data:
        for row in rows:
            group='shop' if suite=='shop' else ('first' if row['name'].endswith('-1') else 'next')
            for bucket in [group,'all'] if suite!='shop' else [group]:
                for k,v in row['marks'].items():buckets[bucket,k,tag].append(v)
                for k,v in row['details'].items():
                    if k.startswith(('card.ticket_reveal','ui.window_','store.','probe.','ui.page_','ui.scene_')):buckets[bucket,k,tag].append(v[0])
                buckets[bucket,'frames',tag].extend(row['frames'])
    for k,v in sorted(buckets.items()):print('PLAY stats',*k,stats(v))
apply('B')
pages=launch('check-cold',['--script','res://tests/original_ui_page_cache_test.gd'])
print('PLAY cache',[s[:300] for s in pages if 'ORIGINAL_UI_PAGE_CACHE_RESULT' in s])
for manifest in (pack/'ui').rglob('original_ui.json'):
    raw=manifest.read_bytes()
    info=json.loads(raw)
    print('PLAY atlas',hashlib.sha256(raw).hexdigest(),[(k,entry.get('bytes')) for k,entry in info.get('files',{}).items() if k.endswith(('Atlas_Texture2.png','Atlas_Texture4.png'))])
for suite,order in suites.items():
    sigs=set()
    data=[]
    for n,tag in enumerate(order):
        sig,obs=run(suite,n,tag)
        sigs.add(sig)
        data.append((tag,obs))
    report(suite,data)
    print('PLAY equivalent',suite,len(sigs)==1)
    assert len(sigs)==1
    assert all(obs[0]['details'].get('store.root_scene') for tag,obs in data)
    print('PLAY synchronous misses on B',[sorted(k for k in obs[0]['details'] if k.startswith("probe.page.Atlas_Texture")) for tag,obs in data if tag=='B'])

print("PLAY desktop capability",shutil.which('xvfb-run'))
if shutil.which('xvfb-run'):
    for i,tag in enumerate('AB'):
        try:
            sig,obs=run('shop',10+i,tag)
            print('PLAY GL sign',tag,sig in sigs)
            assert sig in sigs
        except Exception as exc:
            print('PLAY GL exception',str(exc)[:240])
            raise
