import json, re, os, math, sys, subprocess, shutil, hashlib, statistics, tempfile
from pathlib import Path
from collections import defaultdict
here=Path(__file__).parent
base="8c29037089f49c88b0eb6882759b8a7805379960"
refs={"A":"54922bb8aa755c35c32c85a73f2f56057418e3ce","B":"54922bb8aa755c35c32c85a73f2f56057418e3ce"}
suites={'cards':'ABBA'}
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
    for path in sorted(changed | {"scripts/ui/original_ui/source_main_window_kit.gd","scripts/ui/source_card_presentation.gd","scripts/ui/original_ui/source_pack.gd","scripts/ui/original_ui/sprite_scene.gd"}):
        if path==shop:continue
        (root/path).write_bytes(git('show',refs[tag]+':'+path))
    if tag=='B':
        patch("scripts/ui/original_ui/source_main_card_gacha_window.gd","func _spec() -> Dictionary:","## Each skill cell uses the same six authored slots for its result grade.\n## Share the binding plan only while binding this page. Relative paths are\n## projected into each cell's own chain, never another cell's renderer.\nvar _skill_reel_plans: Dictionary={}\n\nfunc _bind_indexed(member: String, key: String, chain: Array, rules: Dictionary, out: Dictionary, list_key: String) -> Dictionary:\n\tif member==ROOT and category==SKILL_CATEGORY and key.is_empty() and list_key.is_empty() and _pack!=null and _pack.get(\"manifest_sha256\")==PackVersion.EXPECTED_SHA256:\n\t\tvar previous: Dictionary=_skill_reel_plans\n\t\t_skill_reel_plans={}\n\t\tvar node: String=str(_card_set()[0])\n\t\tvar grades: Dictionary={}\n\t\tfor pair: Array in page_cells():\n\t\t\tvar card: Dictionary=results[int(pair[0])]\n\t\t\tvar grade: int=int(card.get(\"grade_id\",1))\n\t\t\tif not grades.has(grade):grades[grade]={}\n\t\t\tvar suffix: String=\"%s/Card_%02d/%s\" % [node,int(pair[1]),SkillCard.REEL_HOST]\n\t\t\t_skill_reel_plans[suffix]=grades[grade]\n\t\tvar page_binding: Dictionary=super._bind_indexed(member,key,chain,rules,out,list_key)\n\t\t_skill_reel_plans=previous\n\t\treturn page_binding\n\tif member==SkillCard.FUSION_REEL and not _skill_reel_plans.is_empty():\n\t\tfor suffix: String in _skill_reel_plans:\n\t\t\tif not key.ends_with(\"/\"+suffix):continue\n\t\t\tvar plan: Dictionary=_skill_reel_plans[suffix]\n\t\t\tif plan.is_empty():\n\t\t\t\tvar local: Dictionary={}\n\t\t\t\tplan[\"bound\"]=super._bind_indexed(member,key,[],rules,local,list_key)\n\t\t\t\tvar paths: Dictionary={}\n\t\t\t\tfor path: String in local:paths[path.substr(key.length())]=local[path]\n\t\t\t\tplan[\"paths\"]=paths\n\t\t\tfor tail: String in plan.paths:\n\t\t\t\tvar entry: Dictionary=plan.paths[tail]\n\t\t\t\tout[key+tail]={\"chain\":chain+entry.chain,\"offset\":entry.offset,\"kind\":entry.kind,\"member\":entry.member}\n\t\t\treturn plan.bound.duplicate(true)\n\treturn super._bind_indexed(member,key,chain,rules,out,list_key)\n\nfunc _spec() -> Dictionary:")
        patch("scripts/ui/original_ui/source_main_skill_card_window.gd","var target: Dictionary=window._locate(root,out,key)","# This icon is below the particular reel we resolved above. Keep the\n\t\t# suffix lookup for packs that nest it below an extra authored node.\n\t\tvar path: String=located.key+key.substr((prefix+REEL_HOST).length())\n\t\tvar target: Dictionary=window._locate(root,{path:out[path]} if out.has(path) else out,key)")
    ui='scripts/ui/original_ui/'
    patch(ui+'source_pack.gd','var decoded: Dictionary=PIXELS.decode(page,frame,cocos_pixels and premultiplied)','var pma_at:=Time.get_ticks_usec()\n\t\t\tvar decoded: Dictionary=PIXELS.decode(page,frame,cocos_pixels and premultiplied)\n\t\t\tFRAME_HITCH.detail("probe.atlas_decode",pma_at)')
    patch(ui+'source_pack.gd','original=cocos_premultiply(original)','var pma_at:=Time.get_ticks_usec()\n\t\t\t\toriginal=cocos_premultiply(original)\n\t\t\t\tFRAME_HITCH.detail("probe.plain_pma",pma_at)')
    patch(ui+'source_pack.gd','FRAME_HITCH.detail("ui.page_verified_decode",started)','FRAME_HITCH.detail("ui.page_verified_decode",started)\n\tFRAME_HITCH.detail("probe.page."+member.get_file(),started)')
    patch(ui+'sprite_scene.gd','var result: Dictionary=nested.configure(source_pack,member,inspection_only,project_binding.get("bindings",{}))','var child_at:=Time.get_ticks_usec()\n\tvar result: Dictionary=nested.configure(source_pack,member,inspection_only,project_binding.get("bindings",{}))\n\tFRAME_HITCH.detail("probe.config."+member.get_file(),child_at)')
    patch("scripts/ui/original_ui/source_main_window_kit.gd","static func _locate(root: Node2D, out: Dictionary, suffix: String) -> Dictionary:","static func _locate(root: Node2D, out: Dictionary, suffix: String) -> Dictionary:\n\tvar start:=Time.get_ticks_usec()\n\tvar result: Dictionary=_probe_locate(root,out,suffix)\n\tFRAME_HITCH_LOG.sample_split(\"find\",start)\n\treturn result\n\nstatic func _probe_locate(root: Node2D, out: Dictionary, suffix: String) -> Dictionary:")
    patch("scripts/ui/original_ui/source_main_card_gacha_window.gd","\t\t_light_skill_cell(scene,out,cell,int(card.get(\"grade_id\",0)))\n\t\t_show_skill_face(scene,out,cell,card,true)","\t\tvar on_light:=Time.get_ticks_usec()\n\t\t_light_skill_cell(scene,out,cell,int(card.get(\"grade_id\",0)))\n\t\tpreload(\"res://scripts/boot/frame_hitch_log.gd\").sample_split(\"light\",on_light)\n\t\tvar on_face:=Time.get_ticks_usec()\n\t\t_show_skill_face(scene,out,cell,card,true)\n\t\tpreload(\"res://scripts/boot/frame_hitch_log.gd\").sample_split(\"face\",on_face)")
    patch("scripts/ui/original_ui/source_main_skill_card_window.gd","var located: Dictionary=window._locate(root,out,prefix+REEL_HOST)","var timer:=Time.get_ticks_usec()\n\tvar located: Dictionary=window._locate(root,out,prefix+REEL_HOST)")
    patch("scripts/ui/original_ui/source_main_skill_card_window.gd","if not has_picture or not located.player.set_bound_visible(int(located.offset),true).get(\"ok\",false):return 0","preload(\"res://scripts/boot/frame_hitch_log.gd\").sample_split(\"lookup\",timer)\n\ttimer=Time.get_ticks_usec()\n\tif not has_picture or not located.player.set_bound_visible(int(located.offset),true).get(\"ok\",false):return 0\n\tpreload(\"res://scripts/boot/frame_hitch_log.gd\").sample_split(\"mount\",timer)\n\ttimer=Time.get_ticks_usec()")
    patch("scripts/ui/original_ui/source_main_skill_card_window.gd","host.set_meta(\"skill_reel_icons\",bound)","preload(\"res://scripts/boot/frame_hitch_log.gd\").sample_split(\"icons\",timer)\n\thost.set_meta(\"skill_reel_icons\",bound)")
    patch("scripts/ui/original_ui/source_main_card_gacha_window.gd","var result: Dictionary=open_card(int(pair[0]))","var started_card:=Time.get_ticks_usec()\n\t\tvar result: Dictionary=open_card(int(pair[0]))\n\t\tpreload(\"res://scripts/boot/frame_hitch_log.gd\").sample_split(\"cell\",started_card)")
    skill=ui+'source_main_skill_card_window.gd'
    patch(skill,'static func spell_icon(spell_class_id: int) -> Dictionary:','static var spell_reads: int=0\nstatic func spell_icon(spell_class_id: int) -> Dictionary:\n\tspell_reads+=1')
    patch(skill,'host.set_meta("skill_reel_icons",bound)','print("REEL_SLOTS ",spells," ",bound)\n\thost.set_meta("skill_reel_icons",bound)')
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
    name=suite+str(n)+tag
    print('PLAY start',name,flush=True)
    path=shop if suite=='shop' else cards
    args=['--combined-cart'] if suite=='shop' else ['--retry-pack','--native-retry','--quick','--only=스킬']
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
        if line.startswith('TAIL '):print('PLAY tail',name,line[5:])
        if line.startswith('PROBE '):
            row=json.loads(line[6:])
            obs.append(row)
            print('PLAY probe',name,row['name'],json.dumps(row['marks']),stats(row['frames']))
            if n<4:print('PLAY detail',name,row['name'],json.dumps(row['details']))
    slots=[s for s in lines if s.startswith('REEL_SLOTS ')]
    print('PLAY slots',name,len(slots),hashlib.sha256(str(slots).encode()).hexdigest(),sorted(set(s.split()[-1] for s in slots)))
    assert slots
    sig=hashlib.sha256(str(outcomes).encode()).hexdigest()
    print('PLAY outcome',name,len(outcomes),sig,flush=True)
    assert ok and len(obs)==(1 if suite=='shop' else 3)
    return (sig,str(slots)),obs
def report(suite,data):
    buckets=defaultdict(list)
    for tag,rows in data:
        for row in rows:
            group='shop' if suite=='shop' else ('first' if row['name'].endswith('-1') else 'next')
            for bucket in [group,'all']+(['skill'] if '스킬' in row['name'] else []) if suite!='shop' else [group]:
                for k,v in row['marks'].items():buckets[bucket,k,tag].append(v)
                for k,v in row['details'].items():
                    if k.startswith(('card.ticket_reveal','ui.window_','store.','probe.','ui.page_','ui.scene_')):buckets[bucket,k,tag].append(v[0])
                buckets[bucket,'frames',tag].extend(row['frames'])
    for k,v in sorted(buckets.items()):print('PLAY stats',*k,stats(v))
with (root/log).open("a") as extra:
    extra.write("""
static func sample_split(name: String,start: int) -> void:
    if not sampling:return
    var key: String="probe."+name
    if not actions.has(key):actions[key]=[0,0]
    actions[key][0]+=Time.get_ticks_usec()-start
    actions[key][1]+=1
""".replace('    ','\\t').replace('\\t',chr(9)))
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
