extends "res://tests/hud_pickup_nearby_test.gd"
const MONEY=preload("res://scripts/loot/currency_drops.gd")
class FrameProbe extends Node:
	var resets:=0
	func _process(_delta:float)->void:
		if Engine.max_fps!=0:resets+=1
		Engine.max_fps=0
var wallet: Dictionary
var w: Node
func stats(values: Array) -> Dictionary:
	var a:=values.duplicate()
	a.sort()
	return {"n":a.size(),"p50":a[a.size()/2],"p95":a[ceili(a.size()*0.95)-1],"max":a[-1],"gt16":a.filter(func(v):return v>16000).size(),"gt50":a.filter(func(v):return v>50000).size()}

func drop(at: Vector2,count: int,batch: String) -> Button:
	return w.ground_loot.spawn(MONEY.DIAMOND,at,count,batch,{"item_record":wallet})

func run() -> void:
	Engine.max_fps=0
	root.size=Vector2i(1600,900)
	w=load("res://Main.tscn").instantiate()
	root.add_child(w)
	current_scene=w
	w.set_process(false)
	w.save_timer=-100000
	check(QA.enter_game(w),"Main")
	await QA.wait_for_aden_source(self,w)
	check(w.current523_aden_source_active(),"original Aden")
	w.player.set_auto_enabled(false)
	w.player.set_physics_process(false)
	w.field_population.set_process(false)
	w._clear_monsters()
	w._clear_drops()
	await frames(40)
	var counter:=FrameProbe.new()
	counter.process_priority=200000
	root.add_child(counter)
	var main_limit:int=Engine.max_fps
	Engine.max_fps=0
	await frames(15)
	print("PLAY_PACING ",main_limit," ",Engine.max_fps," ",OS.low_processor_usage_mode)
	var control:=pickup_control(w.hud)
	if not check(is_instance_valid(control) and control.is_visible_in_tree(),"original HUD pickup"):quit(1);return
	wallet=MONEY.wallet_record(MONEY.DIAMOND)
	wallet["hunt_reward"]=true
	var origin: Vector2=w.player.global_position
	var before: int=int(w.inventory.get(MONEY.DIAMOND,0))
	var earned:=0
	var geometry: Array=[]
	for target: int in [0,384]:
		var fill_start:=Time.get_ticks_usec()
		for point: int in 4096:
			if w.ground_loot.views.size()>=target:break
			var pos: Vector2=origin+Vector2.from_angle(point*2.39996)*(650+point*0.6)
			if not w._is_walkable_world(pos):continue
			var v:=drop(pos,1,"previous")
			if is_instance_valid(v):
				var on_ground: Vector2=v.get_meta("world_position")
				if on_ground.distance_to(origin)<510:
					w.ground_loot._remove(v.get_meta("id"))
					continue
				geometry.append([on_ground.x,on_ground.y,v.get("name_lift")])
		print("PLAY_FILL ",target," ",w.ground_loot.views.size()," ",Time.get_ticks_usec()-fill_start," ",JSON.stringify(geometry).sha256_text())
		check(w.ground_loot.views.size()==target,"spread floor")
		await frames(10)
		for mode: String in ["touch","auto"]:
			w.player.auto_enabled=mode=="auto"
			var data={"put":[],"action":[],"frame":[],"after":[],"scan":[]}
			var n:=4 if mode=="touch" else 1
			var first: Array=[]
			for i: int in 55:
				var batch: String=w.ground_loot.begin_hunt_batch()
				await process_frame
				var start:=Time.get_ticks_usec()
				for j: int in n:
					var view:=drop(origin,j+1,batch)
					if not check(is_instance_valid(view),"drop"):quit(1);return
					view.set("visible_since",Time.get_ticks_msec()-1000)
				var placed:=Time.get_ticks_usec()
				if mode=="touch":
					for pressed: bool in [true,false]:
						var event:=InputEventScreenTouch.new()
						event.index=0
						event.position=center(control)
						event.pressed=pressed
						root.push_input(event,true)
				else:
					w._run_auto_ground_pickup()
				var acted:=Time.get_ticks_usec()
				await process_frame
				var end:=Time.get_ticks_usec()
				await process_frame
				var after:=Time.get_ticks_usec()
				earned+=n*(n+1)/2
				if not check(int(w.inventory.get(MONEY.DIAMOND,0))==before+earned and w.ground_loot.views.size()==target,"exact payout "+mode+" at %d balance %d expected %d remaining %d" % [i,int(w.inventory.get(MONEY.DIAMOND,0)),before+earned,w.ground_loot.views.size()]):
					quit(1);return
				var scan:=Time.get_ticks_usec()
				var order: Array=w.loot_pickup._ranked_candidates(true,8)
				var scanned:=Time.get_ticks_usec()-scan
				check(order.is_empty(),"far outside reach")
				if i<5:
					first.append(end-start)
					continue
				data.put.append(placed-start)
				data.action.append(acted-placed)
				data.frame.append(end-start)
				data.after.append(after-end)
				data.scan.append(scanned)
			for k in data:data[k]=stats(data[k])
			print("PLAY_METRICS ",target," ",mode," ",JSON.stringify(data)," warm ",first)
	w.player.auto_enabled=false
	check(w._save_game_durable(true)==OK,"save")
	w._load_game(true)
	check(int(w.inventory.get(MONEY.DIAMOND,0))==before+earned,"wallet reload")
	check(w.ground_loot.records.size()==384,"floor reload")
	print("PLAY_CAP_RESET ",counter.resets)
	print("PLAY_DONE ",Engine.max_fps," cap ",checks," ",failures," earned ",earned)
	w.queue_free()
	await process_frame
	quit(0 if failures.is_empty() else 1)
