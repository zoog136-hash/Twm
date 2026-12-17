import subprocess, os, sys, json, hashlib, traceback, shutil
from pathlib import Path
from replay_523 import stage, engine, stages, work, temp, pack, pinned, launch, cli
pinned['base']='7596d46fca3f72bbf2b8c21830f8f8e9b36d30e4'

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


stage("base")
case="card_gacha_fusion_shortcut_main_test"
def supply(name):
    path=stages["base"]/("tests/"+name+".gd")
    if not path.is_file():shutil.copyfile(work/"base-ref"/("tests/"+name+".gd"),path)
    return path
supply("card_gacha_pack_flip_test")
(stages['base']/'tests/real_market_probe.gd').write_text("extends \"res://tests/card_gacha_pack_flip_test.gd\"\nconst KEY = preload(\"res://scripts/boot/frame_hitch_log.gd\")\nconst MENU = preload(\"res://scripts/ui/original_ui/source_main_menu_bindings.gd\")\nconst TREE = preload(\"res://scripts/ui/original_ui/source_main_named_tree.gd\")\nfunc pos(scene, id:int) -> Vector2:\n\tif not is_instance_valid(scene) or not scene.source_nodes.has(id): return Vector2.INF\n\tvar el:Node=scene.source_nodes[id]\n\tif not el.has_meta(\"source_button\"):return Vector2.INF\n\tvar area:Control=el.get_meta(\"source_button\")._input_area\n\treturn area.get_global_transform_with_canvas()*(area.size*.5) if is_instance_valid(area) and area.is_visible_in_tree() else Vector2.INF\n\nfunc drag_left(at:Vector2,dx:float) -> void:\n\ttouch(at,true)\n\tawait process_frame\n\tvar e:=InputEventScreenDrag.new()\n\te.index=0\n\te.relative=Vector2(-dx,0)\n\te.position=at+e.relative\n\troot.push_input(e,true)\n\tawait process_frame\n\ttouch(e.position,false)\n\tawait frames()\n\nfunc run() -> void:\n\troot.size=Vector2i(2048,919)\n\tvar w:Node=load(\"res://Main.tscn\").instantiate()\n\troot.add_child(w)\n\tcurrent_scene=w\n\tw.set_process(false)\n\tw.save_timer=-100000\n\tcheck(QA.enter_game(w),\"Main\")\n\tw.player.set_physics_process(false)\n\tw.field_population.set_process(false)\n\tw._clear_monsters()\n\tawait frames(24)\n\tw.level=90\n\tw.inventory[\"다이아\"]=500000\n\tw.gold=100000000\n\tw._update_hud()\n\tvar controller=w.hud.original_main_ui_controller\n\tvar store:=pos(controller._menu_scene,MENU.STORE)\n\tif check(store.is_finite(),\"shop menu\"):\n\t\tawait tap(store)\n\t\tawait frames(10)\n\t\tvar shop=controller._shop_window\n\t\tif check(shop!=null and shop.is_open(),\"native tabs\"): await inspect(w,shop)\n\tprint(\"PLAY_SHOP_END \",checks,\" \",failures)\n\tw.queue_free()\n\tawait frames()\n\tquit(0 if failures.is_empty() else 1)\n\nfunc inspect(w,shop) -> void:\n\tvar cat=w.source_shop.catalog\n\tvar rows:Array=[]\n\tvar stats:Dictionary={}\n\tvar offers:Dictionary={}\n\tvar named:Dictionary={}\n\tvar panel=shop._panel.get_ref()\n\tvar ids:Dictionary={}\n\tfor entry:Dictionary in panel.entries:\n\t\tif str(entry.get(\"source_table\",\"\"))==shop.MARKET:ids[int(entry.id)]=entry\n\tfor tab:int in shop.tabs.size():\n\t\tvar i:int=-1\n\t\tfor id:int in shop.tabs[tab].products:\n\t\t\tif not ids.has(id): continue\n\t\t\ti+=1\n\t\t\tvar title:String=cat.label(int(ids[id].source_row.get(\"DescID\",0)))\n\t\t\tvar offer:Dictionary=cat.market_offer(id)\n\t\t\tif offer.is_empty():continue\n\t\t\tvar direct:=false\n\t\t\tfor link:Dictionary in offer.products+offer.bonuses:\n\t\t\t\tif int(link.product.definition.get(\"UnitID\",0))==w.source_shop.DRAW_UNIT:direct=true\n\t\t\tif not direct and not \"스킬\" in title:continue\n\t\t\tvar goods:Dictionary=w.source_shop._products(offer,1)\n\t\t\tvar kind:String=str(goods.get(\"draw\",{}).get(\"category\",\"item\" if not direct else \"unresolved\"))\n\t\t\toffers[id]=kind\n\t\t\tif \"스킬\" in title:named[id]=kind\n\t\t\tif kind!=\"스킬서\":continue\n\t\t\tvar price:Dictionary=cat.payment_quote(id,1)\n\t\t\tif price.get(\"ok\",false):\n\t\t\t\tvar srcs:Array=[{\"UnitID\":price.unit_id,\"ClassID\":price.class_id}]\n\t\t\t\tif int(price.unit_id) not in [4,34]:srcs=cat.currency(int(price.class_id)).get(\"sources\",[])\n\t\t\t\tfor src:Dictionary in srcs:\n\t\t\t\t\tif int(src.UnitID) not in [4,34]:continue\n\t\t\t\t\tvar resolved:Dictionary=w.source_shop._resolve(w.source_shop._token(int(src.UnitID),int(src.ClassID),int(price.total)),false,w.inventory,w.gold)\n\t\t\t\t\tif not resolved.get(\"ok\",false):continue\n\t\t\t\t\tif not resolved.binding.get(\"gold\",false):w.inventory[str(resolved.binding.name)]=maxi(int(price.total),int(w.inventory.get(str(resolved.binding.name),0)))\n\t\t\t\t\tbreak\n\t\t\tvar q:Dictionary=w.source_shop.quote(id,1)\n\t\t\tif not q.ok:\n\t\t\t\tvar error:String=q.get(\"reason\",\"unavailable\")\n\t\t\t\tstats[error]=int(stats.get(error,0))+1\n\t\t\t\tcontinue\n\t\t\tvar draw:Dictionary=q.get(\"draw\",{})\n\t\t\tif draw.get(\"category\",\"\")==\"스킬서\":rows.append([tab,i,id,int(q.payment.amount)])\n\t\t\telif \"뽑기\" in title:print(\"PLAY_SHOP_OTHER \",tab,\" \",i,\" \",id,\" \",draw.get(\"category\"),\" \",q.source_reference.items.keys().slice(0,3))\n\tprint(\"PLAY_SHOP_OFFER_CATEGORIES \",offers)\n\tprint(\"PLAY_SHOP_NAMED \",named)\n\tprint(\"PLAY_SHOP_OPTIONS \",ids.size(),\" \",shop.tabs.size(),\" \",rows.slice(0,12),\" \",stats)\n\tif rows.is_empty():return\n\tvar chosen:Array=rows[0]\n\tvar tab:int=chosen[0]\n\tif shop.tab!=tab:\n\t\tvar offset:Vector2=pos(shop._tab_content.get_child(tab),shop.TAB_NORMAL)\n\t\tfor tries:int in 8:\n\t\t\tif root.get_visible_rect().grow(-75).has_point(offset):break\n\t\t\tvar edge:Vector2=shop._tab_content.get_global_transform_with_canvas() * Vector2(-shop._tab_scroll+600,-30)\n\t\t\tawait drag_left(edge,400)\n\t\t\toffset=pos(shop._tab_content.get_child(tab),shop.TAB_NORMAL)\n\t\tif not check(offset.is_finite() and root.get_visible_rect().has_point(offset),\"tab reachable\"):return\n\t\tawait tap(offset)\n\t\tif not check(shop.tab==tab,\"tab touch\"):return\n\tvar idx:int=chosen[1]\n\tif not check(idx<shop.products.size() and int(shop.products[idx].id)==int(chosen[2]),\"exact draw offer\"):return\n\tvar p:=Vector2.INF\n\tfor tries:int in 24:\n\t\tif shop._cards.has(idx):p=pos(shop._cards[idx],shop.BUY)\n\t\tif root.get_visible_rect().grow(-100).has_point(p):break\n\t\tvar edge:Vector2=shop._content.get_global_transform_with_canvas()*Vector2(-shop._scroll+620,-220)\n\t\tawait drag_left(edge,500)\n\tif not check(root.get_visible_rect().has_point(p),\"buy reachable\"):return\n\tawait tap(p)\n\tif not check(shop.calculator.is_open(),\"item keypad\"):return\n\tvar found:Dictionary=TREE.locate(shop.calculator._scene,shop.calculator._out,\"Btn_Select\")\n\tif not check(found.ok,\"confirm\"):return\n\tvar where:=pos(found.player,found.offset)\n\tif not check(where.is_finite(),\"live button\"):return\n\tKEY._details.clear()\n\ttouch(where,true)\n\tawait process_frame\n\tvar t:=Time.get_ticks_usec()\n\ttouch(where,false)\n\tvar event_us:=Time.get_ticks_usec()-t\n\tvar detail:Dictionary=KEY._details.duplicate(true)\n\tawait frames(6)\n\tvar result=w.hud.original_main_ui_controller.feature_window(\"card_gacha_result\")\n\tprint(\"PLAY_SHOP_BUY \",chosen,\" \",shop.last_purchase.get(\"ok\"),\" \",event_us,\" \",detail.get(\"cash.market_reveal\"),\" \",detail.get(\"card.skill_reveal_setup\"),\" \",detail.get(\"ui.window_configure\"))\n\tif not check(result!=null and result.is_open() and result.category==WINDOW.SKILL_CATEGORY,\"paid reveal\"):return\n\tcheck(int(detail.get(\"cash.market_reveal\",[0,0])[1])==1,\"once\")\n\tawait tap(window_point(result,\"Nd_ButtonSet/Btn_Open\"))\n\tawait frames(90)\n\tcheck(result.page_open(),\"show result\")\n")
result=[]
result.append(test("base",case,"GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick"]))
result.append(test("base","card_gacha_pack_flip_test","CARD_GACHA_FLIP_RESULT",[]))
result.append(test("base","real_market_probe","PLAY_SHOP_END",[]))
result.append(test("base","source523_ticket_hud_publish_test","SOURCE523_TICKET_HUD_PUBLISH_RESULT",[]))
result.append(test("base",case,"GACHA_SHORTCUT_RESULT",["--retry-pack","--native-retry","--quick","--block-retry"],"writing"))
print("PAIR_JOB RESULTS",result,flush=True)
assert all(result)
