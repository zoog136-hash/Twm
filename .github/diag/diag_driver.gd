extends Node
## Diagnostic driver (Twm diag workflow only; never in the game repo).
## Presses through the title, enters the game, keeps the world running for
## PLAY_SECONDS and prints timestamps so SCRIPT ERROR lines can be placed.
const PLAY_SECONDS: float = 240.0
const QA = preload("res://diag/diag_qa.gd")
var started: int = Time.get_ticks_msec()
var world_at: int = -1
var entered: bool = false
var last_tick: int = 0
var pressed_title: int = 0
var _sweep_started: int = 0
var _swept: bool = false
var _spawned: bool = false
var _last_hop: int = 0
var _spawn_done: bool = false
## Every HUD window once, timed (open call + the next frames until idle).
## Bag mode: the bag cold, another menu, the bag again (traced function by function).
const BAG_WINDOWS: Array = ["inventory", "equipment_collections", "card_collections", "monsterbook523", "map", "skills", "status_board", "quests", "crafting", "growth96", "titles", "guardians", "inventory", "equipment_collections", "skills"]
const WINDOWS: Array = ["crafting", "tj_coupons", "domination_stone", "card_collections", "emblems", "shop", "source_dungeons", "auto", "teleport", "npc_shop", "inventory", "skills", "map", "titles", "guardians", "status_board"]
var _win_index: int = 0
var _combat_trace: FileAccess = null
var _combat_started: int = 0
var _combat_done: bool = false

## Spawn real monsters near the player, then auto-hunt with every function
## entry traced to a file (main thread) for COMBAT_TRACE_MS.
const COMBAT_TRACE_MS: int = 40000
var _last_refill: int = 0
## Keep the spawned monster's region full (up to 8 alive) around the player,
## so auto-hunting attacks continuously during the trace.
func _fill_region(world: Node) -> void:
	var population: Variant = world.get("field_population")
	if population == null or _spawn_regions.is_empty(): return
	var region: Dictionary = (_spawn_regions[0] as Dictionary).region
	var alive: int = 0
	for slot: Dictionary in population.get("slots"):
		if not is_same(slot.region, region): continue
		var monster: Variant = slot.get("monster")
		if is_instance_valid(monster) and not monster.dead:
			alive += 1
			continue
		if alive >= 8: break
		slot["remaining"] = 0.0
		population.call("_spawn_slot", slot)
		if is_instance_valid(slot.get("monster")): alive += 1
	var player: Node2D = world.get("player")
	var nearest: float = INF
	for m: Node in get_tree().get_nodes_in_group("monsters"):
		if m is Node2D and not m.get("dead"): nearest = minf(nearest, (m as Node2D).global_position.distance_to(player.global_position))
	_say("combat region alive=%d monsters=%d nearest=%.0f auto=%s hp=%s" % [alive, get_tree().get_nodes_in_group("monsters").size(), nearest, str(player.get("auto_enabled")), str(world.get("hp"))])
## DIAG_PLACE=<name part>: stand in the original UIMapArea whose Korean name
## contains it (e.g. 용계), let the field population fill it as on the phone,
## and auto-hunt there; frame times and populations are reported per second.
var _place_state: int = 0
var _place_at: int = 0
var _place_frames: Array = []
var _place_last: int = 0
func _place_step(world: Node, now: int) -> bool:
	var want: String = OS.get_environment("DIAG_PLACE")
	if want.is_empty(): return false
	var population: Variant = world.get("field_population")
	var field: Variant = population.get("field") if population != null else null
	if _place_state == 0:
		if field == null: return true
		var images: Script = load("res://scripts/maps/current523_map_images.gd")
		var land: int = int(field.native_land.get("ID", -1)) if field.get("native_land") is Dictionary else -1
		var hits: Array = []
		for area: Dictionary in images.call("areas", land):
			if str(area.name).contains(want) and (not str(area.name).contains("삼거리") or want.contains("삼거리") or true): hits.append(area)
		hits.sort_custom(func(a, b): return str(a.name).contains("삼거리") and not str(b.name).contains("삼거리"))
		_say("PLACE land=%d matches=%s" % [land, str(hits.map(func(a): return [a.name, a.rect, a.area_id]))])
		if hits.is_empty():
			var defs: Script = load("res://scripts/resources/current523_definition_rows.gd")
			var found: Array = []
			for id: Variant in defs.call("column", "UIMapArea", "ID"):
				var row: Dictionary = defs.call("row", "UIMapArea", int(id))
				var text: String = str(defs.call("row", "DescData_Korean", int(row.get("DescID", -1))).get("Description", ""))
				if text.contains(want) or text.contains("삼거리"):
					var terr: Dictionary = defs.call("row", "Territories", int(row.get("TerritoryID", -1)))
					found.append([int(id), text, int(terr.get("LandID", -1)), bool(row.get("IsHide", false))])
			_say("PLACE elsewhere %s" % str(found))
			found = found.filter(func(f): return str(f[1]).contains(want))
			found.sort_custom(func(a, b): return str(a[1]).contains("삼거리") and not str(b[1]).contains("삼거리"))
			if found.is_empty() or _place_tries > 0:
				_place_state = 9
				_combat_done = true
				return true
			_place_tries += 1
			world.set("level", maxi(int(world.get("level")), 90))
			if world.get("gold") != null: world.set("gold", 50000000)
			_place_state = 5
			_teleport_place(world, str(found[0][0]))
			return true
		var rect: Rect2i = hits[0].rect
		var center: Vector2 = field.coordinates.to_world(Vector2(rect.get_center()))
		var slots: int = 0; var kinds: Dictionary = {}
		for slot: Dictionary in population.slots:
			var r: Dictionary = slot.region
			if not r.get("source_rect") is Rect2i: continue
			if (r.source_rect as Rect2i).intersects(rect.grow(40)):
				slots += 1
				for k: Variant in r.get("monster_types", []): kinds[str(k)] = true
		_say("PLACE target %s center=%s slots_in_area=%d kinds=%s" % [str(rect), str(center), slots, str(kinds.keys())])
		(world.get("player") as Node2D).global_position = center
		_place_state = 1
		_place_at = now
		_spawn_done = true
		return true
	if _place_state == 5: return true
	if _place_state == 1:
		if now - _place_at < 20000: return true
		_place_state = 2
		_place_at = now
		_place_last = Time.get_ticks_usec()
		(world.get("player") as Node).call("set_auto_enabled", true)
		_combat_trace = FileAccess.open("/mnt/w/fn_combat.txt", FileAccess.WRITE)
		_combat_trace.store_line("DIAG_TRACE begin combat")
		_say("PLACE hunting start alive=%d" % _place_alive(population))
		return true
	if _place_state == 2:
		var t: int = Time.get_ticks_usec()
		_place_frames.append(t - _place_last)
		_place_last = t
		if _place_frames.size() % 60 == 0:
			var sorted: Array = _place_frames.slice(-60); sorted.sort()
			var total: int = 0
			for f: int in sorted: total += f
			_say("PLACE sec frames60 avg_ms=%.1f p90_ms=%.1f max_ms=%.1f alive=%d nodes=%d actors=%d" % [total / 60000.0, sorted[54] / 1000.0, sorted[59] / 1000.0, _place_alive(population), Performance.get_monitor(Performance.OBJECT_NODE_COUNT), get_tree().get_nodes_in_group("monsters").size()])
		if now - _place_at > 25000 and now - _place_at < 40000 and not Engine.has_meta(&"diag_trace"):
			Engine.set_meta(&"diag_trace", _combat_trace)
		if now - _place_at >= 40000 and Engine.has_meta(&"diag_trace"):
			Engine.remove_meta(&"diag_trace")
			_combat_trace.store_line("DIAG_TRACE end combat 15000 ms")
			_combat_trace.close()
		if now - _place_at >= 60000:
			_combat_done = true
			_place_state = 3
			_say("combat trace done (place)")
		return true
	return true

var _place_tries: int = 0
func _teleport_place(world: Node, id: String) -> void:
	var result: Variant = await world.call("current523_map_teleport_loading", id)
	_say("PLACE teleport %s -> %s" % [id, str(result)])
	_place_state = 0

func _place_alive(population: Variant) -> int:
	var alive: int = 0
	for slot: Dictionary in population.slots:
		var m: Variant = slot.get("monster")
		if is_instance_valid(m) and not m.dead: alive += 1
	return alive

func _combat_step(world: Node, now: int) -> void:
	if _combat_done: return
	if _place_step(world, now): return
	if _combat_started == 0:
		if _spawned_ok < 1 and not _spawn_done:
			_spawn_step(world)
			return
		var player: Node = world.get("player")
		_fill_region(world)
		# As on the phone video: auto-hunt with the bag open (pickups refresh it).
		var hud: Node = _find_hud(world)
		if hud != null and OS.get_environment("DIAG_BAG") != "0": hud.call("_navigate", "inventory")
		player.call("set_auto_enabled", true)
		_combat_trace = FileAccess.open("/mnt/w/fn_combat.txt", FileAccess.WRITE)
		_combat_trace.store_line("DIAG_TRACE begin combat")
		if OS.get_environment("DIAG_AUDIT") != "1": Engine.set_meta(&"diag_trace", _combat_trace)
		_combat_started = now
		_say("combat trace started (spawned %d) admitted_kinds=%s %s" % [_spawned_ok, _admitted_kinds(), _map_kinds()])
		return
	if now - _last_refill > 4000:
		_last_refill = now
		_fill_region(world)
	if now - _combat_started >= COMBAT_TRACE_MS:
		Engine.remove_meta(&"diag_trace")
		_combat_trace.store_line("DIAG_TRACE end combat %d ms" % (now - _combat_started))
		_combat_trace.close()
		_combat_done = true
		_say("combat trace done admitted_kinds=%s" % _admitted_kinds())
		if OS.get_environment("DIAG_AUDIT") == "1": _say("AUDIT summary frames=%d unmarked_signatures=%d hits=%s" % [_audit_frames, _audit_hits.size(), str(_audit_hits.values())])
func _map_kinds() -> String:
	var scene: Node = get_tree().current_scene
	var population: Variant = scene.get("field_population") if scene != null else null
	if population == null or population.get("field") == null: return "-"
	var all: Dictionary = {}; var active: Dictionary = {}; var regions: int = 0
	for region: Dictionary in population.field.data["monster_spawn"]:
		regions += 1
		for name_value: Variant in region.get("monster_types", []):
			all[str(name_value)] = true
			if population.call("_zone_active", region): active[str(name_value)] = true
	var entry: String = str(population.get("last_preadmit"))
	var player_at: Vector2 = (scene.get("player") as Node2D).global_position
	var t0: int = Time.get_ticks_usec()
	var again: Variant = population.call("_preadmit_active_kinds", player_at) if population.has_method("_preadmit_active_kinds") else {}
	if again is Dictionary: (again as Dictionary)["usec"] = Time.get_ticks_usec() - t0
	return "regions=%d kinds=%d active_kinds=%d entry_preadmit=%s now_preadmit=%s admitted_after=%s" % [regions, all.size(), active.size(), entry, str(again), _admitted_kinds()]

## Ownership audit (DIAG_AUDIT=1): every frame, a bag or physical-table change
## without an ownership_revision bump is a mutation site still unmarked; the
## functions traced in that frame name it.
var _audit_rev: int = -1
var _audit_inv: Dictionary = {}
var _audit_inst: Dictionary = {}
var _audit_trace: FileAccess
var _audit_mark: int = 0
var _audit_hits: Dictionary = {}
var _audit_frames: int = 0
func _audit_step(world: Node) -> void:
	if _audit_trace == null:
		_audit_trace = FileAccess.open("/mnt/w/fn_audit.txt", FileAccess.WRITE_READ)
	if not Engine.has_meta(&"diag_trace"): Engine.set_meta(&"diag_trace", _audit_trace)
	_audit_frames += 1
	var rev: int = int(world.get("ownership_revision"))
	var inv: Dictionary = world.get("inventory")
	var inst: Dictionary = world.get("item_instances")
	var here: int = _audit_trace.get_position()
	if rev == _audit_rev and (inv != _audit_inv or inst != _audit_inst):
		_audit_trace.seek(_audit_mark)
		var text: String = _audit_trace.get_buffer(here - _audit_mark).get_string_from_utf8()
		_audit_trace.seek(here)
		var fns: Dictionary = {}
		for line: String in text.split("\n"):
			var parts: PackedStringArray = line.split(" ")
			if parts.size() >= 3 and parts[0] == "FN": fns[parts[2].get_file()] = true
		var changed: Array = []
		for key: Variant in inv:
			if _audit_inv.get(key) != inv[key]: changed.append(str(key).left(20))
		for key: Variant in _audit_inv:
			if not inv.has(key): changed.append("-" + str(key).left(20))
		var signature: String = ",".join(fns.keys().slice(0, 60))
		if not _audit_hits.has(signature):
			_audit_hits[signature] = 0
			_say("AUDIT unmarked change frame=%d items=%s inst_changed=%s fns=%s" % [_audit_frames, str(changed.slice(0, 6)), str(inst != _audit_inst), signature.left(3000)])
		_audit_hits[signature] += 1
	_audit_rev = rev
	_audit_inv = inv.duplicate(true)
	_audit_inst = inst.duplicate(true)
	_audit_mark = _audit_trace.get_position()
	# Self-check: an unmarked in-place edit must be reported next frame.
	if _audit_frames == 3: inv["__audit_probe__"] = 1
	elif _audit_frames == 5: inv.erase("__audit_probe__")

func _admitted_kinds() -> String:
	var scene: Node = get_tree().current_scene
	var service: Variant = scene.get("patch523_npc_spells") if scene != null else null
	var catalog: Variant = service.get("catalog") if service != null else null
	var admitted: Variant = catalog.get("admitted_source_identities") if catalog != null else null
	return ("%d(cat#%d kind=%s)" % [(admitted as Dictionary).size(), catalog.get_instance_id(), str((catalog.get("content") as Dictionary).get("input_kind", "?")) if catalog.get("content") is Dictionary else "?"]) if admitted is Dictionary else "-"

## Skills mode: learn every buff and area skill of the class, then cast them
## one by one (cooldowns, MP and HP refilled) with every function traced.
## Prints each cast's call time and the worst frame in the 1.5 s after it.
var _sk_list: Array = []
var _sk_index: int = 0
var _sk_next: int = 0
var _sk_frame_at: int = 0
var _sk_worst: int = 0
var _sk_current: String = ""
func _skills_step(world: Node, now: int) -> void:
	if _combat_done: return
	var frame_at: int = Time.get_ticks_usec()
	if _sk_frame_at > 0: _sk_worst = maxi(_sk_worst, frame_at - _sk_frame_at)
	_sk_frame_at = frame_at
	var svc: Object = world.get("original_skills")
	if svc == null: return
	var cat: Object = svc.get("catalog")
	if _combat_started == 0:
		if _spawned_ok < 1 and not _spawn_done:
			_spawn_step(world)
			return
		_fill_region(world)
		world.set("level", maxi(int(world.get("level")), 90))
		for r: Variant in cat.get("records"):
			if not r is Dictionary or not bool(cat.call("permitted", r)) or bool(r.get("runtime_blocked", false)) or str(r.get("activation", "")) == "passive": continue
			var mode: String = str(r.get("mode", ""))
			if bool(svc.call("is_area_cast", r)) or mode in ["buff", "counter", "stealth"]:
				_sk_list.append(r)
				(cat.get("learned") as Dictionary)[str(r.get("id", ""))] = 1
		cat.set("revision", int(cat.get("revision")) + 1)
		_say("skills list %d (class %s)" % [_sk_list.size(), str(world.get("job_class"))])
		_combat_trace = FileAccess.open("/mnt/w/fn_skills.txt", FileAccess.WRITE)
		_combat_trace.store_line("DIAG_TRACE begin skills")
		Engine.set_meta(&"diag_trace", _combat_trace)
		_combat_started = now
		_sk_next = now + 1500
		return
	if now - _last_refill > 4000:
		_last_refill = now
		_fill_region(world)
	if now < _sk_next: return
	if not _sk_current.is_empty():
		_say("DIAG_CAST_FRAME %s worst_frame_ms=%d" % [_sk_current, _sk_worst / 1000])
		_sk_current = ""
	if _sk_index >= _sk_list.size() * 2 or now - _combat_started > 240000:
		Engine.remove_meta(&"diag_trace")
		_combat_trace.store_line("DIAG_TRACE end skills %d ms" % (now - _combat_started))
		_combat_trace.close()
		_combat_done = true
		_say("skills trace done")
		return
	if not (world.get("pending_attack") as Dictionary).is_empty():
		_sk_next = now + 200
		return
	var record: Dictionary = _sk_list[_sk_index % _sk_list.size()]
	var pass_name: String = "first" if _sk_index < _sk_list.size() else "again"
	_sk_index += 1
	world.set("skill_global_cooldown", 0.0)
	(world.get("skill_cooldowns") as Dictionary).clear()
	world.set("mp", int(world.call("_effective_max_mp")))
	world.set("hp", int(world.call("_effective_max_hp")))
	var label: String = "%s|%s|%s|%s" % [pass_name, str(record.get("id", "")), str(record.get("name", "")), str(record.get("mode", ""))]
	var reason: String = str(svc.call("cost_reason", record, false))
	# First pass traced function by function; the repeat runs untraced so its
	# call time is not inflated by the tracer.
	var traced: bool = pass_name == "first"
	if traced:
		Engine.set_meta(&"diag_trace", _combat_trace)
		_combat_trace.store_line("DIAG_TRACE mark cast " + label)
	else: Engine.remove_meta(&"diag_trace")
	var t0: int = Time.get_ticks_usec()
	var ok: bool = bool(svc.call("cast", record, true))
	var spent: int = Time.get_ticks_usec() - t0
	if traced: _combat_trace.store_line("DIAG_TRACE mark called")
	_say("DIAG_CAST %s ok=%s call_ms=%.1f reason=%s" % [label, str(ok), spent / 1000.0, reason])
	_sk_current = label
	_sk_worst = 0
	_sk_frame_at = Time.get_ticks_usec()
	_sk_next = now + 1500

## DIAG_BIGBAG=1: before the mode runs, fill the bag with ~300 distinct real
## items (every Nth original ItemClass with a native record) through the same
## receipted supply a box uses, so bag/save costs match a late-game phone bag.
var _bigbag_done: bool = false
func _grant_big_bag(world: Node) -> void:
	_bigbag_done = true
	var rows: Script = load("res://scripts/resources/current523_definition_rows.gd")
	var ids: Variant = rows.call("column", "ItemClass", "ID")
	var supply: Script = load("res://scripts/loot/patch523_item_inventory.gd")
	var picked: Array = []
	var step: int = 7
	var i: int = 0
	var scan_started: int = Time.get_ticks_msec()
	while i < ids.size() and picked.size() < 300 and Time.get_ticks_msec() - scan_started < 30000:
		var id: int = int(ids[i])
		i += step
		if id <= 0: continue
		var record: Dictionary = world.call("source_item_record", id, 1)
		if record.is_empty():
			var definition: Variant = world.call("source_item_definition", id)
			if definition is Dictionary and not (definition as Dictionary).is_empty(): record = world.call("source_item_record", id, 1)
		if record.is_empty(): continue
		picked.append({"item_class_id": id, "amount": 1, "bless_raw": 1, "enchant": 0})
	var ok: int = 0
	var t0: int = Time.get_ticks_msec()
	for start: int in range(0, picked.size(), 25):
		var batch: Array = picked.slice(start, start + 25)
		var staged: Dictionary = supply.call("stage", world, batch, {"kind": "twilight_debug_catalog"})
		if not staged.get("ok", false):
			_say("bigbag stage refused: " + str(staged.get("reason", staged)).left(160))
			continue
		if supply.call("commit", world, batch, {"kind": "twilight_debug_catalog", "initial_level_origin": "twilight_debug_default_zero"}): ok += batch.size()
	_say("bigbag granted %d of %d picked in %d ms, inventory=%d instances=%d" % [ok, picked.size(), Time.get_ticks_msec() - t0, (world.get("inventory") as Dictionary).size(), (world.get("item_instances") as Dictionary).size() if world.get("item_instances") is Dictionary else -1])
	# A save locks the bag records as in play (records saved or loaded).
	var saved_first: Variant = world.call("_save_game", true)
	while bool(world.call("background_save_pending")):
		await get_tree().process_frame
		world.call("_finish_background_save", false)
	_say("bigbag saved before HUD timing result=%s" % str(saved_first))
	for name: String in ["_update_hud", "_refresh_combat_hud", "_try_publish_skill_material_hud", "_publish_timed_buff_hud"]:
		if not world.has_method(name): continue
		var spans: Array = []
		for rep: int in 4:
			var t1: int = Time.get_ticks_usec()
			world.call(name)
			spans.append(Time.get_ticks_usec() - t1)
		_say("bigbag hud %s usec=%s" % [name, str(spans)])
	var steps: Dictionary = {
		"content_bonuses": func() -> void: world.get("unconfirmed523").call("rebuild"),
		"protection_prepare": func() -> void: load("res://scripts/crafting/patch523_protection_bindings.gd").call("prepare", world),
		"invalidate_equipment": func() -> void: world.call("_invalidate_equipment_static"),
		"merge_native_stacks": func() -> void: world.call("_merge_native_stacks"),
		"sync_item_instances": func() -> void: world.call("_sync_item_instances"),
		"stats_snapshot": func() -> void: world.call("_character_stats_snapshot"),
		"stats_snapshot_memo": func() -> void:
			world.call("_stat_memo_begin")
			world.call("_character_stats_snapshot")
			world.call("_stat_memo_end"),
		"equipped_snapshot": func() -> void: world.call("_equipped_items_snapshot"),
		"set_quick_items": func() -> void: world.get("hud").call("set_quick_items", world.get("inventory")),
		"set_character_state": func() -> void: world.get("hud").call("set_character_state", world.get("hud").get("character_state")),
		"card_reconcile": func() -> void: world.get("card_collections").call("reconcile"),
		"refresh_card_collections": func() -> void: world.get("hud").call("refresh_normal_card_collections"),
		"quickslot_hud": func() -> void: world.call("_publish_player_quickslot_hud"),
		"ain_hud": func() -> void: world.call("_update_ain_hud"),
	}
	for hud_step: String in steps:
		var spans2: Array = []
		for rep: int in 3:
			var t2: int = Time.get_ticks_usec()
			(steps[hud_step] as Callable).call()
			spans2.append(Time.get_ticks_usec() - t2)
		_say("bigbag step %s usec=%s" % [hud_step, str(spans2)])
	# Per-stat cost of the character sheet, each in its own memo scope.
	var stat_fns: Array = ["_effective_attribute:STR","_skill_cooldown_factor","_inventory_total_weight","_carrying_capacity","_inventory_encumbrance_multiplier","_melee_damage_stat","_melee_accuracy_stat","_ranged_damage_stat","_ranged_accuracy_stat","_magic_damage_stat","_magic_accuracy_stat","_player_critical_rate:melee","_player_critical_rate:ranged","_player_critical_rate:magic","_critical_resistance_stat","_stun_accuracy_stat","_stun_resistance_stat","_silence_accuracy_stat","_hold_accuracy_stat","_fear_accuracy_stat","_poison_accuracy_stat","_bleed_accuracy_stat","_effective_ac","_effective_dg","_effective_er","_effective_mr","_damage_reduction_stat","_effective_attack_speed_bonus_percent","_effective_move_speed_multiplier","_normal_attack_interval","_current_weapon_type","_current_attack_range_cells","_passive_skill_names","_effective_attack","_effective_defense","_effective_max_hp","_effective_max_mp","_equipped_items_snapshot","_all_equipped_records"]
	var stat_costs: Array = []
	for spec: String in stat_fns:
		var parts: PackedStringArray = spec.split(":")
		if not world.has_method(parts[0]): continue
		world.call("_stat_memo_begin")
		var t3: int = Time.get_ticks_usec()
		if parts.size() > 1: world.call(parts[0], parts[1])
		else: world.call(parts[0])
		stat_costs.append([spec, Time.get_ticks_usec() - t3])
		world.call("_stat_memo_end")
	stat_costs.sort_custom(func(a: Array, b: Array) -> bool: return int(a[1]) > int(b[1]))
	_say("bigbag statcost %s" % str(stat_costs.slice(0, 24)))
	var hud_trace := FileAccess.open("/mnt/w/fn_hud.txt", FileAccess.WRITE)
	Engine.set_meta(&"diag_trace", hud_trace)
	world.call("_stat_memo_begin")
	hud_trace.store_line("DIAG_TRACE begin hud_snapshot_memo")
	world.call("_character_stats_snapshot")
	world.call("_stat_memo_end")
	for name: String in ["_update_hud", "_publish_timed_buff_hud"]:
		hud_trace.store_line("DIAG_TRACE begin hud_%s" % name)
		hud_trace.store_line("FN %d diag:%s" % [Time.get_ticks_usec(), name])
		world.call(name)
		hud_trace.store_line("FN %d diag:done" % Time.get_ticks_usec())
	Engine.remove_meta(&"diag_trace")
	hud_trace.close()

## Boss visibility mode: spawns every boss slot of the map once, keeps the
## player beside it for 3 s, then prints what its view actually shows.
var _bv_slots: Array = []
var _bv_index: int = 0
var _bv_seen_at: int = -1
var _bv_tries: int = 0
var _bv_done: bool = false
var _bv_invisible: int = 0
func _boss_visual_step(world: Node, now: int) -> void:
	if _bv_done: return
	var population: Variant = world.get("field_population")
	if population == null: return
	var slots: Variant = population.get("slots")
	var field: Variant = population.get("field")
	if _bv_slots.is_empty():
		var seen: Dictionary = {}
		for slot: Dictionary in slots:
			var region: Dictionary = slot.get("region", {})
			if str(region.get("mode", "normal")) != "boss" or not region.get("source_rect") is Rect2i: continue
			var key: String = str(region.get("monster_types", []))
			if seen.has(key): continue
			seen[key] = true
			_bv_slots.append(slot)
		_say("bossvis: %d boss kinds" % _bv_slots.size())
		if _bv_slots.is_empty():
			_bv_done = true
			return
	if _bv_index >= _bv_slots.size():
		_say("bossvis done: %d bosses, %d invisible" % [_bv_slots.size(), _bv_invisible])
		_bv_done = true
		_combat_done = true
		return
	var slot: Dictionary = _bv_slots[_bv_index]
	var player: Node2D = world.get("player")
	var monster: Variant = slot.get("monster")
	if is_instance_valid(monster) and not monster.dead:
		player.global_position = monster.global_position + Vector2(60, 0)
		if _bv_seen_at < 0:
			_bv_seen_at = now
			return
		if now - _bv_seen_at < 3000: return
		_report_boss_visual(monster, slot)
		_bv_index += 1
		_bv_seen_at = -1
		_bv_tries = 0
		return
	if _bv_tries >= 40:
		printerr("DIAG_BOSSVIS_NOSPAWN %s hold=%s" % [str(slot.region.get("monster_types", [])), str(slot.get("patch523_spawn_hold", ""))])
		_bv_index += 1
		_bv_tries = 0
		return
	_bv_tries += 1
	var rect: Rect2i = slot.region.source_rect
	player.global_position = field.coordinates.to_world(Vector2(rect.get_center()))
	slot["remaining"] = 0.0
	population.call("_spawn_slot", slot)

func _visible_textured(node: Node) -> int:
	var count: int = 0
	if node is CanvasItem and not (node as CanvasItem).is_visible_in_tree(): return 0
	if node is Sprite2D and (node as Sprite2D).texture != null and (node as Sprite2D).modulate.a > 0.05: count += 1
	if node is AnimatedSprite2D and (node as AnimatedSprite2D).sprite_frames != null: count += 1
	if node is TextureRect and (node as TextureRect).texture != null: count += 1
	for child: Node in node.get_children(): count += _visible_textured(child)
	return count

func _report_boss_visual(monster: Node, slot: Dictionary) -> void:
	var view: Variant = monster.get("source_m_view")
	var drawn: int = _visible_textured(monster)
	var record: Variant = monster.get("record")
	var name: String = str(record.get("name", "")) if record is Dictionary else ""
	var sprite_id: String = str(record.get("source_sprite_id", record.get("sprite_id", ""))) if record is Dictionary else ""
	var line: String = "DIAG_BOSSVIS %s name=%s sprite=%s drawn=%d visible=%s alpha=%.2f view=%s" % [str(slot.region.get("monster_types", [])), name, sprite_id, drawn, str(monster.is_visible_in_tree()), float(monster.modulate.a), str(is_instance_valid(view))]
	if is_instance_valid(view):
		line += " view_visible=%s cooked_state=%s bank=%s selection=%s frame=%s child_problem=%s" % [str(view.is_visible_in_tree()), str(view.get("_cooked_state")), JSON.stringify(view.get("reference_bank_status")).left(220), JSON.stringify(view.get("source_selection_status")).left(220), JSON.stringify(view.get("_reference_frame_status")).left(220), JSON.stringify(view.get("_reference_child_problem")).left(160)]
	if not is_instance_valid(view):
		var sel: Dictionary = monster.get_meta("current523_source_bank_selection", {})
		var brief: Dictionary = {}
		for key: String in ["ok", "status", "reason", "selection_phase", "error", "missing", "action", "role", "bank_error", "sprite", "source_only"]:
			if sel.has(key): brief[key] = sel[key]
		var other_keys: Array = []
		for key: Variant in sel.keys():
			if not brief.has(key): other_keys.append(key)
		line += " npc=%s sprite=%s sel=%s ctx=%s roles=%s" % [str(monster.get("source_m_npc_id")), str(sel.get("sprite_id")), JSON.stringify(brief).left(300), JSON.stringify(sel.get("source_bank_context", {})).left(400), JSON.stringify(sel.get("roles", sel.get("role_actions", sel.get("actions", {})))).left(300)]
	if drawn == 0: _bv_invisible += 1
	printerr(line)

## Skill card draw display: opens the original 스킬 카드 뽑기 result window
## with 10 real deck cards, opens every card, waits, then reports which cells
## mounted a face and an icon, and each card's icon lookup.
var _lobby_at: int = 0
var _lobby_step: int = 0
var _gacha_stage: int = 0
var _gacha_at: int = 0
## DIAG_MODE=cards: (A) companion doll + relic, 10 s traced (preview.cached
## cost per advance, cooked or raw); (B) original skill card window with a
## large deck: nodes, memory, frame times, playing UI animations while open,
## per tab, and after closing.
var _cards_stage: int = 0
var _cards_at: int = 0
var _cards_last: int = 0
var _cards_frames: Array = []
var _cards_window: Variant = null
func _cards_status(tag: String) -> String:
	var rss: String = ""; var hwm: String = ""
	var f := FileAccess.open("/proc/self/status", FileAccess.READ)
	if f != null:
		while not f.eof_reached():
			var line: String = f.get_line()
			if line.begins_with("VmRSS:"): rss = line.substr(6).strip_edges()
			if line.begins_with("VmHWM:"): hwm = line.substr(6).strip_edges()
	var playing: int = 0; var playing_hidden: int = 0; var scenes: int = 0
	var stack: Array = [get_tree().root]
	var SCENE: Script = load("res://scripts/ui/original_ui/sprite_scene.gd")
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		if n.get_script() == SCENE:
			scenes += 1
			if bool(n.get("_playing")):
				playing += 1
				if n is CanvasItem and not (n as CanvasItem).is_visible_in_tree(): playing_hidden += 1
		stack.append_array(n.get_children())
	var avg: float = 0.0; var mx: float = 0.0
	if not _cards_frames.is_empty():
		for v: int in _cards_frames: avg += v; mx = maxf(mx, v)
		avg /= _cards_frames.size()
	var out: String = "CARDS %s nodes=%d objs=%d rss=%s hwm=%s static=%dMB tex=%dMB scenes=%d playing=%d playing_hidden=%d frames=%d avg_ms=%.1f max_ms=%.1f" % [tag, Performance.get_monitor(Performance.OBJECT_NODE_COUNT), Performance.get_monitor(Performance.OBJECT_COUNT), rss, hwm, OS.get_static_memory_usage() / 1048576, int(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED)) / 1048576, scenes, playing, playing_hidden, _cards_frames.size(), avg / 1000.0, mx / 1000.0]
	_cards_frames.clear()
	return out

func _cards_step(world: Node, now: int) -> void:
	if _combat_done: return
	var t: int = Time.get_ticks_usec()
	if _cards_last > 0: _cards_frames.append(t - _cards_last)
	_cards_last = t
	var hud: Variant = world.get("hud")
	if _cards_stage == 0:
		_say(_cards_status("baseline"))
		var awakening: Variant = world.get("option_awakening")
		var catalog: Dictionary = awakening.core.catalog if awakening != null else {}
		var dolls: Dictionary = catalog.get("마법인형", {})
		var relics: Dictionary = catalog.get("성물", {})
		_say("CARDS dolls=%d relics=%d" % [dolls.size(), relics.size()])
		if not dolls.is_empty(): world.call("_apply_doll_visual", dolls.values()[0])
		if not relics.is_empty(): world.call("_apply_relic_visual", relics.values()[0])
		_cards_stage = 1; _cards_at = now
		return
	if _cards_stage == 1:
		if now - _cards_at < 4000: return
		var doll: Variant = world.get("doll_motion")
		var actor: Variant = doll.get("native_actor") if doll != null else null
		_say("CARDS doll native=%s installed=%s cooked=%s visible=%s" % [str(doll.get("native_enabled")) if doll != null else "-", str(actor.call("installed")) if actor != null else "-", str(actor.get("_cooked") != null) if actor != null else "-", str(actor.is_visible_in_tree()) if actor != null else "-"])
		var store: Script = load("res://scripts/resources/cooked_actor_store.gd")
		var store0: Script = load("res://scripts/resources/cooked_actor_store.gd")
		var root0: String = str(store0.call("root"))
		var dolls_on_disk: int = 0; var relics_on_disk: int = 0
		var dir := DirAccess.open(root0.path_join("actors")) if not root0.is_empty() else null
		if dir != null:
			for f: String in dir.get_files():
				if f.begins_with("doll_"): dolls_on_disk += 1
				if f.begins_with("relic_"): relics_on_disk += 1
		_say("CARDS store root=%s doll_files=%d relic_files=%d stats=%s missing=%s doll_actor_cooked=%s record=%s" % [root0, dolls_on_disk, relics_on_disk, JSON.stringify(store0.call("stats")).left(900), JSON.stringify(store0.get("_missing")).left(900), str(actor.call("cooked_actor")) if actor != null else "-", JSON.stringify(actor.get("_record")).left(400) if actor != null else "-"])
		var cache0: Dictionary = store0.get("_cache")
		for path0: String in cache0:
			if path0.get_file().begins_with("doll_") or path0.get_file().begins_with("relic_"):
				for k0: String in cache0[path0].entries: _say("CARDS cooked_entry %s %s" % [path0.get_file(), k0.replace("\n", " ").left(900)])
		_say("CARDS runtime_request %s" % JSON.stringify(actor.call("source_bank_request_context")).left(1500))
		var bank0: Script = load("res://scripts/resources/current523_source_bank.gd")
		var key0: String = str(actor.get("reference_bank_status").get("request_key", ""))
		var sel0: Dictionary = bank0.call("select_card", key0, actor.call("source_bank_request_context"))
		var in0: Dictionary = store0.call("selection_inputs", sel0, str(actor.get("playback_mode_override")))
		_say("CARDS runtime_inputs key=%s ok=%s %s" % [key0, str(sel0.get("ok")), var_to_str(in0).replace("\n", " ").left(900)])
		_say("CARDS runtime_lookup %s" % str(not (store0.call("lookup_inputs", in0) as Dictionary).is_empty()))
		_say("CARDS cooked_available=%s player_cooked=%s doll_status=%s" % [str(store.call("available")), str((world.get("player") as Node).get("original_source_preview").get("_cooked") != null), JSON.stringify(actor.get("reference_bank_status")).left(700) if actor != null else "-"])
		_combat_trace = FileAccess.open("/mnt/w/fn_combat.txt", FileAccess.WRITE)
		_combat_trace.store_line("DIAG_TRACE begin combat")
		Engine.set_meta(&"diag_trace", _combat_trace)
		_cards_frames.clear()
		_cards_stage = 2; _cards_at = now
		return
	if _cards_stage == 2:
		var pl: Node2D = world.get("player")
		if pl != null:
			var phase: int = int((now - _cards_at) / 1500) % 4
			pl.global_position += [Vector2(4, 0), Vector2(0, 4), Vector2(-4, 0), Vector2(0, -4)][phase]
		if now - _cards_at < 10000: return
		Engine.remove_meta(&"diag_trace")
		_combat_trace.store_line("DIAG_TRACE end combat 10000 ms")
		_combat_trace.close()
		_say(_cards_status("companion"))
		var cards: Object = world.get("skill_cards523")
		var rows: Script = load("res://scripts/resources/current523_definition_rows.gd")
		var picked: Array = []
		for value: Variant in rows.call("column", "BuffCard", "ID"):
			var card: Dictionary = cards.call("card", int(value))
			if card.is_empty() or int(card.get("SpellClassID", 0)) <= 0: continue
			picked.append(int(value)); picked.append(int(value))
			if picked.size() >= int(OS.get_environment("DIAG_CARDS") if OS.get_environment("DIAG_CARDS") != "" else "240"): break
		var got: Variant = cards.call("acquire", picked, {})
		_say("CARDS acquire %d -> %s deck=%d" % [picked.size(), str(got).left(160), (world.call("skill_card523_deck") as Array).size()])
		_say(_cards_status("before_open"))
		var opened_at: int = Time.get_ticks_usec()
		hud.call("open_skill_cards")
		_say("CARDS open_call_ms=%.1f status=%s" % [(Time.get_ticks_usec() - opened_at) / 1000.0, str(hud.get("original_main_ui_status").get("skill_cards_window", {})).left(300)])
		var ctl: Variant = hud.get("original_main_ui_controller")
		var windows: Variant = ctl.get("_feature_windows") if ctl != null else null
		if windows is Dictionary: _cards_window = windows.get("skill_cards")
		_cards_stage = 3; _cards_at = now
		return
	if _cards_stage >= 3 and _cards_stage < 9:
		if now - _cards_at < 2000: return
		_cards_at = now
		var labels: Array = ["open_1", "open_2", "compose_1", "compose_2", "closed_1", "closed_2"]
		_say(_cards_status(labels[_cards_stage - 3]))
		if _cards_stage == 4 and _cards_window != null:
			var at: int = Time.get_ticks_usec()
			var r: Variant = _cards_window.call("_tab", "compose")
			_say("CARDS tab compose ms=%.1f result=%s" % [(Time.get_ticks_usec() - at) / 1000.0, str(r).left(200)])
		if _cards_stage == 6:
			var at2: int = Time.get_ticks_usec()
			var ctl2: Variant = hud.get("original_main_ui_controller")
			ctl2.call("close_feature_windows")
			if hud.has_method("_close_workspace"): hud.call("_close_workspace")
			_say("CARDS close ms=%.1f" % ((Time.get_ticks_usec() - at2) / 1000.0))
		_cards_stage += 1
		if _cards_stage == 9:
			_combat_done = true
			_say("combat trace done (cards)")

## DIAG_MODE=levelup: hold ~240 skill cards (most above the character's
## level), then time level-ups (learn_pending) and a 10-card acquire, traced.
var _lv_stage: int = 0
var _lv_at: int = 0
var _lv_ids: Array = []
func _levelup_step(world: Node, now: int) -> void:
	if _combat_done: return
	if _lv_stage == 0:
		var cards: Object = world.get("skill_cards523")
		var rows: Script = load("res://scripts/resources/current523_definition_rows.gd")
		for value: Variant in rows.call("column", "BuffCard", "ID"):
			var card: Dictionary = cards.call("card", int(value))
			if card.is_empty() or int(card.get("SpellClassID", 0)) <= 0: continue
			_lv_ids.append(int(value))
		var first: Array = _lv_ids.slice(0, 230)
		var t0: int = Time.get_ticks_usec()
		var got: Dictionary = cards.call("acquire", first, {})
		_say("LVDIAG level=%d job=%s cards_total=%d acquire230_ms=%.1f ok=%s" % [int(world.get("level")), str(world.get("job_class")), _lv_ids.size(), (Time.get_ticks_usec() - t0) / 1000.0, str(got.get("ok"))])
		_lv_stage = 1; _lv_at = now
		return
	if _lv_stage == 1:
		if now - _lv_at < 3000: return
		_combat_trace = FileAccess.open("/mnt/w/fn_combat.txt", FileAccess.WRITE)
		_combat_trace.store_line("DIAG_TRACE begin combat")
		for i: int in 6:
			var before: int = int(world.get("level"))
			world.set("experience", int(world.get("exp_need")))
			var pending_before: int = (world.get("original_skills").catalog.learned as Dictionary).size()
			var traced_i: int = 0 if OS.get_environment("DIAG_LV_NOTRACE") == "1" else 1
			if i == traced_i: Engine.set_meta(&"diag_trace", _combat_trace)
			var t: int = Time.get_ticks_usec()
			world.call("_check_level_up")
			var ms: float = (Time.get_ticks_usec() - t) / 1000.0
			if i == traced_i: Engine.remove_meta(&"diag_trace")
			_say("LVDIAG levelup %d -> %d ms=%.1f learned %d -> %d" % [before, int(world.get("level")), ms, pending_before, (world.get("original_skills").catalog.learned as Dictionary).size()])
		var cards2: Object = world.get("skill_cards523")
		var ten: Array = _lv_ids.slice(230, 240)
		if ten.size() < 10: ten = _lv_ids.slice(0, 10)
		if OS.get_environment("DIAG_LV_NOTRACE") != "1": Engine.set_meta(&"diag_trace", _combat_trace)
		_combat_trace.store_line("DIAG_TRACE mark acquire")
		var t2: int = Time.get_ticks_usec()
		var got2: Dictionary = cards2.call("acquire", ten, {})
		var ms2: float = (Time.get_ticks_usec() - t2) / 1000.0
		var t3: int = Time.get_ticks_usec()
		world.get("hud").call("present_skill_card_draw", got2.get("results", []), "diag")
		var ms3: float = (Time.get_ticks_usec() - t3) / 1000.0
		Engine.remove_meta(&"diag_trace")
		_combat_trace.store_line("DIAG_TRACE end combat 1000 ms")
		_combat_trace.close()
		_say("LVDIAG acquire10_ms=%.1f present_ms=%.1f ok=%s" % [ms2, ms3, str(got2.get("ok"))])
		# The level-up prefilter never drops a card the full rule would teach now.
		var cat: Object = world.get("original_skills").catalog
		var native: Variant = cat.get("source523").get("bindings").get("class_ids", {}).get(str(world.get("job_class")))
		var missed: Array = []
		var full_ok: int = 0
		var pre_ok: int = 0
		var lvl: int = int(world.get("level"))
		for at_level: int in [lvl, 1, 20, 52, 70, 85]:
			world.set("level", at_level)
			for key: String in (cards2.get("state").get("owned", {}) as Dictionary).keys():
				var cid: int = int(key)
				var full: bool = not (cards2.call("_learn_into", cat.export_state(), cards2.get("state"), [cid]) as Array).is_empty()
				var pre: bool = native == null or (bool(cards2.call("may_learn_at", cid, int(native), at_level)) and not bool(cards2.call("_spell_skills_learned", cid, cat, cat.export_state())))
				if full: full_ok += 1
				if pre: pre_ok += 1
				if full and not pre: missed.append("%d@%d" % [cid, at_level])
		world.set("level", lvl)
		_say("LVDIAG prefilter full=%d pre=%d missed=%d %s" % [full_ok, pre_ok, missed.size(), str(missed.slice(0, 10))])
		# Per-card book lookup equals the whole drawer index.
		var tb: int = Time.get_ticks_usec()
		var per: Dictionary = {}
		for cid: int in _lv_ids: per[cid] = int(cards2.call("_book_item_for", cid))
		var per_ms: float = (Time.get_ticks_usec() - tb) / 1000.0
		tb = Time.get_ticks_usec()
		var whole: Dictionary = cards2.call("_book_items")
		var whole_ms: float = (Time.get_ticks_usec() - tb) / 1000.0
		var diff: Array = []
		for cid: int in _lv_ids:
			if int(whole.get(cid, 0)) != per[cid]: diff.append("%d:%d/%d" % [cid, per[cid], int(whole.get(cid, 0))])
		var with_book: int = 0
		for cid: int in per: if per[cid] > 0: with_book += 1
		_say("LVDIAG books per_card_ms=%.1f whole_ms=%.1f cards=%d with_book=%d diff=%d %s" % [per_ms, whole_ms, _lv_ids.size(), with_book, diff.size(), str(diff.slice(0, 10))])
		_lv_stage = 2; _lv_at = now
		return
	if _lv_stage == 2 and now - _lv_at > 3000:
		_combat_done = true
		_say("combat trace done (levelup)")

## DIAG_MODE=maprun: walk at DIAG_RUN_SPEED (x move_speed) for 30 s,
## turning every 4 s, and count frames whose screen has a block still waiting
## (blank ground) plus how long each wait lasted.
var _mr_stage: int = 0
var _mr_at: int = 0
var _mr_frames: int = 0
var _mr_blank: int = 0
var _mr_wait_started: int = -1
var _mr_waits: Array = []
var _mr_dir: int = 0
## DIAG_MODE=indexes: the static indexes built at Loading answer like the
## lazy lookups (skill per card, whole-market search), and their timings.
func _indexes_step(world: Node, now: int) -> void:
	if _combat_done: return
	_combat_done = true
	var Market = load("res://scripts/exchange/trade523_market.gd")
	var cards: Object = world.get("skill_cards523")
	_say("IDXDIAG ready skill=%s market=%s loading_done=%s" % [str(cards.call("index_ready")), str(Market.index_ready()), str(world.get("_boot_static_indexes_done"))])
	# Skill: index vs lazy.
	var index: Dictionary = cards.get("_index")
	var diff: Array = []
	var t0: int = Time.get_ticks_usec()
	for cid: int in index:
		var lazy: String = str(cards.call("_resolve_skill_key", cid))
		if lazy != str(index[cid].get("skill", "")): diff.append("%d:%s/%s" % [cid, str(index[cid].get("skill", "")), lazy])
	var lazy_ms: float = (Time.get_ticks_usec() - t0) / 1000.0
	var with_skill: int = 0
	for cid: int in index: if str(index[cid].get("skill", "")) != "": with_skill += 1
	_say("IDXDIAG skill cards=%d with_skill=%d diff=%d lazy_all_ms=%.1f %s" % [index.size(), with_skill, diff.size(), lazy_ms, str(diff.slice(0, 8))])
	# Skill: cold build and bake read timings.
	cards.set("_index_ready", false); cards.set("_index_key", "")
	t0 = Time.get_ticks_usec()
	while not bool(cards.call("prepare_index_step", 1000000000)): pass
	_say("IDXDIAG skill bake_read_ms=%.1f" % ((Time.get_ticks_usec() - t0) / 1000.0))
	# Market: indexed vs lazy whole search and a name search.
	var m1 = Market.new(); m1.configure(world)
	t0 = Time.get_ticks_usec(); var a: Array = m1.search(0, ""); var idx_ms: float = (Time.get_ticks_usec() - t0) / 1000.0
	t0 = Time.get_ticks_usec(); var a2: Array = m1.search(0, "검"); var idx2_ms: float = (Time.get_ticks_usec() - t0) / 1000.0
	var saved: Dictionary = Market._index
	Market._index_ready = false
	var m2 = Market.new(); m2.configure(world)
	t0 = Time.get_ticks_usec(); var b: Array = m2.search(0, ""); var lazy_m_ms: float = (Time.get_ticks_usec() - t0) / 1000.0
	var b2: Array = m2.search(0, "검")
	Market._index_ready = true
	_say("IDXDIAG market items=%d indexed_ms=%.1f name_ms=%.1f lazy_ms=%.1f same_all=%s same_name=%s rows=%d/%d name_rows=%d/%d" % [saved.size(), idx_ms, idx2_ms, lazy_m_ms, str(JSON.stringify(a) == JSON.stringify(b)), str(JSON.stringify(a2) == JSON.stringify(b2)), a.size(), b.size(), a2.size(), b2.size()])
	# Market: cold build timing.
	Market._index_ready = false; Market._index_key = ""
	t0 = Time.get_ticks_usec()
	while not bool(Market.prepare_index_step(world, 1000000000)): pass
	_say("IDXDIAG market bake_read_ms=%.1f" % ((Time.get_ticks_usec() - t0) / 1000.0))
	_say("combat trace done (indexes)")

func _maprun_step(world: Node, now: int) -> void:
	if _combat_done: return
	var player: Node = world.get("player")
	var renderer: Variant = world.get("field_renderer")
	if _mr_stage == 0:
		var speed: float = float(OS.get_environment("DIAG_RUN_SPEED")) if OS.get_environment("DIAG_RUN_SPEED") != "" else 2.0
		player.set("move_speed", float(player.get("move_speed")) * speed)
		_say("MAPRUN start speed=%.0f renderer=%s" % [float(player.get("move_speed")), str(renderer.get_script().resource_path) if renderer != null else "-"])
		_mr_stage = 1; _mr_at = now
		return
	if _mr_stage == 1:
		var dirs: Array = [Vector2(1, 0.4), Vector2(0.3, 1), Vector2(-1, 0.2), Vector2(-0.2, -1)]
		var index: int = int((now - _mr_at) / 4000) % dirs.size()
		player.set("touch_vector", (dirs[index] as Vector2).normalized())
		_mr_frames += 1
		var waiting: bool = false
		if renderer != null and renderer.get("_pending_blocks") is Array:
			var screen: Rect2 = renderer.call("_view_rect")
			for cell: Vector2i in renderer.get("_pending_blocks"):
				if Rect2(Vector2(cell * 512), Vector2(512, 512)).intersects(screen): waiting = true; break
		if waiting:
			_mr_blank += 1
			if _mr_wait_started < 0: _mr_wait_started = now
		elif _mr_wait_started >= 0:
			_mr_waits.append(now - _mr_wait_started); _mr_wait_started = -1
		if now - _mr_at >= 30000:
			player.set("touch_vector", Vector2.ZERO)
			_mr_waits.sort()
			var total: int = 0
			for w: int in _mr_waits: total += w
			_say("MAPRUN frames=%d blank_frames=%d waits=%d wait_total_ms=%d wait_max_ms=%d wait_p50_ms=%d moved_to=%s metrics=%s" % [_mr_frames, _mr_blank, _mr_waits.size(), total, _mr_waits[-1] if not _mr_waits.is_empty() else 0, _mr_waits[_mr_waits.size() / 2] if not _mr_waits.is_empty() else 0, str(player.global_position), JSON.stringify(renderer.call("frame_metrics")).left(300) if renderer != null else "-"])
			_combat_done = true
			_say("combat trace done (maprun)")

func _gacha_step(world: Node, now: int) -> void:
	if _combat_done: return
	var hud: Variant = world.get("hud")
	if hud == null: return
	if _gacha_stage == 0:
		var chrome: Variant = hud.get("_source_chrome")
		if chrome is Dictionary:
			for key: String in ["frame", "well", "dialog"]:
				var box: Variant = chrome.get(key)
				if box is StyleBoxTexture and box.texture != null:
					var image: Image = box.texture.get_image()
					if image != null and not image.is_empty():
						if image.is_compressed(): image.decompress()
						var total := Color(0, 0, 0, 0)
						var count: int = 0
						for y: int in range(0, image.get_height(), maxi(1, image.get_height() / 24)):
							for x: int in range(0, image.get_width(), maxi(1, image.get_width() / 24)):
								var c: Color = image.get_pixel(x, y)
								total += Color(c.r * c.a, c.g * c.a, c.b * c.a, c.a)
								count += 1
						printerr("DIAG_CHROME %s size=%s avg_rgb=(%.2f,%.2f,%.2f) avg_alpha=%.2f" % [key, str(image.get_size()), total.r / max(total.a, 0.001), total.g / max(total.a, 0.001), total.b / max(total.a, 0.001), total.a / max(count, 1)])
				else: printerr("DIAG_CHROME %s missing" % key)
		var ctl0: Variant = hud.get("original_main_ui_controller")
		var pack_ui: Variant = ctl0.get("_pack") if ctl0 != null else null
		if pack_ui == null and ctl0 != null: pack_ui = ctl0.get("source_pack")
		printerr("DIAG_CHROME pack=%s" % str(pack_ui))
		var REVIEWP: Script = load("res://scripts/ui/original_ui/source_awakening_result_pack.gd")
		var review_pack: Variant = REVIEWP.call("resolve", pack_ui, "UI/CommonUi/Common_MessageBox.csb") if pack_ui != null else null
		if review_pack != null:
			var tree: Dictionary = review_pack.scene("UI/CommonUi/Common_MessageBox.csb").get("nodeTree", {})
			var SceneS: Script = load("res://scripts/ui/original_ui/sprite_scene.gd")
			for off: int in [6948, 8940]:
				var nd: Dictionary = SceneS.call("_node_at_offset", tree, off)
				var opts: Dictionary = nd.get("options", {}).duplicate(true)
				var children: Array = opts.get("children", [])
				opts.erase("children")
				printerr("DIAG_CHROME node %d class=%s opts=%s" % [off, str(nd.get("classname")), JSON.stringify(opts).left(1500)])
			_dump_parents(tree, 6948, [])
		var rows: Script = load("res://scripts/resources/current523_definition_rows.gd")
		var ids: Variant = rows.call("column", "BuffCard", "ID")
		var skill_cards: Object = world.get("skill_cards523")
		var picked: Array = []
		var icon_lib: Script = load("res://scripts/ui/original_ui/source_main_skill_card_window.gd")
		var wanted: Array = ["어스 재일", "큐어 포이즌", "디크리즈 웨이트", "라이트", "데스 크리티컬", "제노사이드", "데스 리퍼", "고스트 웨폰", "서먼 가디언", "데스 샷"]
		for value: Variant in ids:
			var card: Dictionary = skill_cards.call("card", int(value))
			if card.is_empty() or int(card.get("SpellClassID", 0)) <= 0: continue
			if not str(skill_cards.call("card_name", int(value))) in wanted: continue
			wanted.erase(str(skill_cards.call("card_name", int(value))))
			var info: Dictionary = icon_lib.call("spell_icon", int(card.SpellClassID))
			if info.get("texture") is Texture2D:
				var owner: Dictionary = info.duplicate()
				owner["ok"] = true
				var consumed: Dictionary = load("res://scripts/ui/original_ui/source_asset_pixels.gd").call("consume_owner_result", owner)
				printerr("DIAG_GACHA_CONSUME %s ok=%s error=%s format=%s member=%s" % [str(skill_cards.call("card_name", int(value))), str(consumed.get("ok", false)), str(consumed.get("error", "")), str(info.get("provenance", {}).get("member", {}).get("format", "<none>") if info.get("provenance", {}).get("member") is Dictionary else "member:" + str(info.get("provenance", {}).get("member"))), JSON.stringify(info.get("provenance", {})).left(400)])
			if picked.size() < 10: picked.append({"source_buff_card_id": int(value), "item_class_id": 1})
			if picked.size() <= 10: printerr("DIAG_GACHA_CARD id=%d spell=%d name=%s icon_ok=%s status=%s reason=%s missing=%s type=%s" % [int(value), int(card.SpellClassID), str(skill_cards.call("card_name", int(value))), str(info.get("ok", false)), str(info.get("status", "")), str(info.get("reason", "")), str(info.get("missing", info.get("missing_reason", ""))), str(info.get("provenance", {}).get("asset_type_id", ""))])
			if picked.size() >= 10: break
		hud.call("present_skill_card_draw", picked, "진단 스킬 카드")
		_gacha_stage = 1
		_gacha_at = now
		return
	var controller: Variant = hud.get("original_main_ui_controller")
	var window: Variant = controller.call("feature_window", "card_gacha_result") if controller != null else null
	if _gacha_stage == 1 and now - _gacha_at > 3000:
		printerr("DIAG_GACHA window=%s open=%s status=%s" % [str(window != null), str(window.call("is_open") if window != null else false), JSON.stringify(hud.get("original_main_ui_status").get("card_gacha_result_window", {})).left(300)])
		if window != null: printerr("DIAG_GACHA open_all=%s" % JSON.stringify(window.call("open_all")))
		_gacha_stage = 2
		_gacha_at = now
		return
	if _gacha_stage == 2 and now - _gacha_at > 5000:
		var scene: Variant = window.get("_scene") if window != null else null
		var faces: Array = []
		if scene is Node: _collect_named(scene, "SkillCardResultFace", faces)
		printerr("DIAG_GACHA faces=%d" % faces.size())
		_shot("gacha_result")
		for face: Node in faces:
			printerr("DIAG_GACHA face parent=%s visible=%s drawn=%d" % [str(face.get_parent().name), str(face.is_visible_in_tree()), _visible_textured(face)])
			var probe: Array = []
			_probe_icon(face, probe)
			printerr("DIAG_GACHA_ICON %s" % JSON.stringify(probe.slice(0, 3)))
			var chain: Array = []
			var cur: Node = face.get_parent()
			var guard: int = 0
			while cur != null and guard < 9:
				if cur is CanvasItem:
					var ci: CanvasItem = cur
					chain.append("%s v=%s disp=%s rgba=%s" % [str(ci.name), str(ci.visible), str(ci.get_meta("source_display_color", "-")), str(ci.get_meta("source_rgba", "-"))])
				cur = cur.get_parent()
				guard += 1
			printerr("DIAG_GACHA_CHAIN %s" % " | ".join(chain))
			var sibs: Array = []
			for c: Node in face.get_parent().get_children():
				if c is CanvasItem: sibs.append("%s v=%s m=%s z=%d" % [str(c.name), str((c as CanvasItem).visible), str((c as CanvasItem).modulate.a), int((c as Node2D).z_index) if c is Node2D else 0])
			printerr("DIAG_GACHA_SIBS %s" % " | ".join(sibs))
		_gacha_stage = 3
		_gacha_at = now
		if window != null and window.has_method("_stage"):
			printerr("DIAG_GACHA restage=%s" % JSON.stringify(window.call("_stage")).left(300))
		return
	if _gacha_stage == 3 and now - _gacha_at > 4000:
		var scene2: Variant = window.get("_scene") if window != null else null
		var faces2: Array = []
		if scene2 is Node: _collect_named(scene2, "SkillCardResultFace", faces2)
		printerr("DIAG_GACHA after_restage faces=%d" % faces2.size())
		for face: Node in faces2:
			var probe2: Array = []
			_probe_icon(face, probe2)
			var names: Array = []
			for p2: Dictionary in probe2.slice(0, 2): names.append("%s tex=%s disp=%s" % [p2.n, p2.tex, p2.disp])
			printerr("DIAG_GACHA after_restage face in_tree=%s %s" % [str(face.is_inside_tree()), " ; ".join(names)])
		_gacha_stage = 4
		_combat_done = true

func _collect_named(node: Node, name: String, out: Array) -> void:
	if node.name == name: out.append(node)
	for child: Node in node.get_children(): _collect_named(child, name, out)

var _win_last: int = 0
var _win_open_at: int = 0
var _win_name: String = ""
var _win_frames: int = 0
var _win_worst: int = 0
var _win_prev_tick: int = 0

func _notification(what: int) -> void:
	pass

func _window_step(world: Node) -> void:
	var hud: Node = _find_hud(world)
	if hud == null: return
	if not _win_name.is_empty():
		print("DIAG_WIN %s open_ms=%d worst_frame_ms=%d frames=%d nodes=%d res=%d" % [_win_name, _win_open_at, _win_worst, _win_frames, int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)), int(Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT))])
		var big: Dictionary = {}
		_win_subtrees(get_tree().root, "", big)
		var names: Array = big.keys()
		names.sort_custom(func(a: String, b: String) -> bool: return int(big[a]) > int(big[b]))
		var top: Array = []
		for k: String in names.slice(0, 12): top.append("%s=%d" % [k, int(big[k])])
		print("DIAG_WINNODES %s %s" % [_win_name, " ".join(top)])
		if Engine.has_meta(&"diag_trace"): (Engine.get_meta(&"diag_trace") as FileAccess).store_line("DIAG_TRACE end win%d_%s %d ms" % [_win_index, _win_name, _win_open_at])
		hud.call("_close_workspace")
	var list: Array = BAG_WINDOWS if OS.get_environment("DIAG_MODE") == "bag" else WINDOWS
	if _win_index >= list.size():
		_win_index = WINDOWS.size()
		if Engine.has_meta(&"diag_trace"):
			(Engine.get_meta(&"diag_trace") as FileAccess).close()
			Engine.remove_meta(&"diag_trace")
			_say("bag trace done")
			var bakes: Array = []
			var dir := DirAccess.open("user://current523_bake")
			if dir != null:
				for f: String in dir.get_files():
					if f.ends_with(".json"):
						var meta: Variant = JSON.parse_string(FileAccess.get_file_as_string("user://current523_bake/" + f))
						bakes.append("%s:%d:%d" % [f.get_basename(), int((meta as Dictionary).get("bytes", 0)) if meta is Dictionary else -1, FileAccess.get_modified_time("user://current523_bake/" + f)])
			bakes.sort()
			for line: String in bakes: print("BAKEITEM " + line)
		return
	_win_name = list[_win_index]
	_win_index += 1
	if OS.get_environment("DIAG_MODE") == "bag" and not Engine.has_meta(&"diag_trace"):
		Engine.set_meta(&"diag_trace", FileAccess.open("/mnt/w/fn_bag.txt", FileAccess.WRITE))
	if Engine.has_meta(&"diag_trace"): (Engine.get_meta(&"diag_trace") as FileAccess).store_line("DIAG_TRACE begin win%d_%s" % [_win_index, _win_name])
	if Engine.has_meta(&"diag_trace"): (Engine.get_meta(&"diag_trace") as FileAccess).store_line("FN %d diag:open_%s" % [Time.get_ticks_usec(), _win_name])
	print("DIAG_NODES before %s nodes=%d objs=%d res=%d" % [_win_name, int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)), int(Performance.get_monitor(Performance.OBJECT_COUNT)), int(Performance.get_monitor(Performance.OBJECT_RESOURCE_COUNT))])
	var started: int = Time.get_ticks_usec()
	hud.call("_navigate", _win_name)
	_win_open_at = int((Time.get_ticks_usec() - started) / 1000)

	_win_frames = 0
	_win_worst = 0
	_win_prev_tick = Time.get_ticks_msec()
## Menu -> exchange, the way the phone player reached it (2026-11-17 523.607:
## the release APK closed the moment the exchange was entered).
const UI_STEPS: Array = []
var _ui_step: int = 0
var _ui_last: int = 0

func _find_hud(n: Node) -> Node:
	if n.has_method("_navigate") and n.has_method("toggle_menu"): return n
	for c: Node in n.get_children():
		var f: Node = _find_hud(c)
		if f != null: return f
	return null

func _ui(world: Node) -> void:
	var hud: Node = _find_hud(world)
	var step: String = UI_STEPS[_ui_step]
	_ui_step += 1
	printerr("DIAG_UI begin %s hud=%s" % [step, str(hud)])
	match step:
		"menu": hud.call("toggle_menu")
		"exchange": hud.call("_navigate", "exchange")
		"select", "select2":
			var panel: Node = world.find_child("FrozenExchangePanel", true, false)
			var listing: ItemList = panel.find_child("ExchangeListings", true, false) as ItemList if panel != null else null
			printerr("DIAG_UI panel=%s items=%d" % [str(panel), listing.item_count if listing != null else -1])
			if listing != null and listing.item_count > 0:
				var index: int = 0 if step == "select" else mini(5, listing.item_count - 1)
				listing.select(index)
				listing.item_selected.emit(index)
				var review: Button = panel.find_child("ExchangeReview", true, false) as Button
				if review != null and not review.disabled: review.pressed.emit()
		"close": hud.call("_close_workspace")
	printerr("DIAG_UI end %s" % step)
var _spawn_regions: Array = []
var _spawn_index: int = 0
var _spawn_tries: int = 0
var _spawned_ok: int = 0

## Real spawns through the population's own _spawn_slot (Monster.setup, view,
## art), one region after another. The player is placed at the region only
## for the call (sample_source_spawn needs it within 40 cells) and put back.
func _spawn_step(world: Node) -> void:
	var population: Variant = world.get("field_population")
	if population == null: return
	var field: Variant = population.get("field")
	var slots: Variant = population.get("slots")
	if field == null or not slots is Array: return
	if _spawn_regions.is_empty():
		var seen: Dictionary = {}
		for slot: Dictionary in slots:
			var region: Dictionary = slot.get("region", {})
			if not region.get("source_rect") is Rect2i or region.get("monster_types", []).is_empty(): continue
			var key: String = str(region.get("monster_types", [])[0])
			if seen.has(key): continue
			seen[key] = true
			_spawn_regions.append(slot)
		_say("spawn: %d distinct kinds over %d slots" % [_spawn_regions.size(), (slots as Array).size()])
		if _spawn_regions.is_empty():
			_spawn_done = true
			return
	if _spawn_index >= _spawn_regions.size() or Time.get_ticks_msec() - _sweep_started > 1500 * 1000:
		_say("spawn done: %d kinds tried, %d built" % [_spawn_index, _spawned_ok])
		_spawn_done = true
		return
	var slot: Dictionary = _spawn_regions[_spawn_index]
	var existing: Variant = slot.get("monster")
	if is_instance_valid(existing) and not existing.dead:
		_spawned_ok += 1
		printerr("DIAG_SPAWN_OK %d %s" % [_spawn_index, str(slot.region.monster_types[0])])
		_spawn_index += 1
		_spawn_tries = 0
		return
	if _spawn_tries >= 30:
		printerr("DIAG_SPAWN_GIVEUP %d %s hold=%s" % [_spawn_index, str(slot.region.monster_types[0]), str(slot.get("patch523_spawn_hold", ""))])
		_spawn_index += 1
		_spawn_tries = 0
		return
	_spawn_tries += 1
	var player: Node2D = world.get("player")
	var home: Vector2 = player.global_position
	var rect: Rect2i = slot.region.source_rect
	player.global_position = field.coordinates.to_world(Vector2(rect.get_center()))
	printerr("DIAG_SPAWN %d try=%d %s" % [_spawn_index, _spawn_tries, str(slot.region.monster_types[0])])
	slot["remaining"] = 0.0
	population.call("_spawn_slot", slot)
	printerr("DIAG_SPAWN_RET %d" % _spawn_index)
	var built: Variant = slot.get("monster")
	if is_instance_valid(built):
		# Let the built actor process a few frames (its first ticks are where
		# the phone died) near the player, as on the phone.
		player.global_position = built.global_position + Vector2(40, 0)
	else:
		player.global_position = home
var _hop_index: int = 0

## Moves the player into the next populated source region so the field
## population spawns real monsters through Monster.setup (as on the phone).
func _hop(world: Node) -> void:
	var population: Variant = world.get("field_population")
	if population == null:
		_say("hop: no population")
		return
	var field: Variant = population.get("field")
	var slots: Variant = population.get("slots")
	if field == null or not slots is Array or (slots as Array).is_empty():
		_say("hop: no slots (field=%s)" % str(field))
		return
	var regions: Array = []
	var seen: Dictionary = {}
	for slot: Dictionary in slots:
		var region: Dictionary = slot.get("region", {})
		if not region.get("source_rect") is Rect2i or region.get("monster_types", []).is_empty(): continue
		var key: String = str(region.source_rect)
		if seen.has(key): continue
		seen[key] = true
		regions.append(region)
	if regions.is_empty():
		_say("hop: no regions among %d slots" % (slots as Array).size())
		return
	var region: Dictionary = regions[_hop_index % regions.size()]
	_hop_index += 1
	var rect: Rect2i = region.source_rect
	var target: Vector2 = field.coordinates.to_world(Vector2(rect.get_center()))
	var player: Node2D = world.get("player")
	var alive: int = 0
	for slot: Dictionary in slots:
		var m: Variant = slot.get("monster")
		if is_instance_valid(m) and not m.dead: alive += 1
	_say("hop %d/%d -> %s types=%s (slots=%d alive=%d)" % [_hop_index, regions.size(), str(rect), str(region.get("monster_types", []).slice(0, 3)), (slots as Array).size(), alive])
	player.global_position = target
const BASE508 = preload("res://scripts/lineagem_base508.gd")

## Every admitted 523 NPC through the same projection Monster.setup runs on a
## spawn (patch523_npc_catalog.project_actor_record), plus npc_definition().
func _sweep(world: Node) -> void:
	var service: Variant = world.get("patch523_npc_spells")
	var catalog: Variant = service.get("catalog") if service != null else null
	if catalog == null:
		_say("sweep: no catalog")
		return
	var DEFS = load("res://scripts/resources/current523_definition_rows.gd")
	var seen: Dictionary = {}
	var ids: Array = []
	for row: Dictionary in DEFS.rows("NpcSpawnPackNpcClassView"):
		var id: int = int(row.get("NpcClassID", -1))
		if id > 0 and not seen.has(id):
			seen[id] = true
			ids.append(id)
	_say("sweep: %d spawnable npc ids" % ids.size())
	var limit_until: int = Time.get_ticks_msec() + 900 * 1000
	_say("sweep: %d admitted npc ids, source_available=%s mode=%s" % [ids.size(), str(catalog.get("source_available")), str(catalog.get("source_mode"))])
	var done: int = 0
	for key: Variant in ids:
		var npc_id: int = int(str(key))
		printerr("DIAG_SWEEP npc=%d" % npc_id)
		var record: Dictionary = BASE508.npc_record(npc_id, {"source_m_npc_id": npc_id})
		var projected: Variant = catalog.project_actor_record(record)
		if not projected is Dictionary: _say("sweep: npc %d projected %s" % [npc_id, type_string(typeof(projected))])
		var definition: Variant = catalog.npc_definition(npc_id)
		if not definition is Dictionary: _say("sweep: npc %d definition %s" % [npc_id, type_string(typeof(definition))])
		done += 1
		if done % 50 == 0:
			var admitted: Variant = catalog.get("admitted_source_identities")
			_say("sweep progress %d admitted=%d error=%s" % [done, (admitted as Dictionary).size() if admitted is Dictionary else -1, str(catalog.get("error"))])
		if Time.get_ticks_msec() > limit_until:
			_say("sweep time budget reached")
			break
	_say("sweep done %d" % done)

func _init() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS

func _say(text: String) -> void:
	print("DIAG t=%.1fs %s" % [(Time.get_ticks_msec() - started) / 1000.0, text])

func _find_title(node: Node) -> Node:
	if node.get("_awaiting_title") == true: return node
	for child: Node in node.get_children():
		var found: Node = _find_title(child)
		if found != null: return found
	return null

var _mem_at: int = -100000
var _nodes_at: int = 0
func _node_breakdown(now: int) -> void:
	if now - _nodes_at < 30000: return
	_nodes_at = now
	var counts: Dictionary = {}
	for top: Node in get_tree().root.get_children():
		_count_under(top, str(top.name), 0, counts)
	var keys: Array = counts.keys()
	keys.sort_custom(func(a: String, b: String) -> bool: return int(counts[a]) > int(counts[b]))
	var parts: Array = []
	for k: String in keys.slice(0, 14): parts.append("%s=%d" % [k, int(counts[k])])
	print("DIAG_NODES t=%d total=%d %s" % [now / 1000, int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)), " ".join(parts)])

func _count_under(node: Node, path: String, depth: int, counts: Dictionary) -> int:
	var total: int = 1
	for child: Node in node.get_children():
		var sub: String = path + "/" + str(child.name).left(24) if depth < 3 else path
		total += _count_under(child, sub, depth + 1, counts)
	if depth == 3 or (depth < 3 and node.get_child_count() == 0):
		counts[path] = int(counts.get(path, 0)) + total
	return total

var _tex_at: int = 0
func _tex_breakdown(now: int) -> void:
	if DisplayServer.get_name() == "headless" or now - _tex_at < 45000: return
	_tex_at = now
	var seen: Dictionary = {}
	var groups: Dictionary = {}
	_tex_walk(get_tree().root, "", 0, seen, groups)
	var keys: Array = groups.keys()
	keys.sort_custom(func(a: String, b: String) -> bool: return int(groups[a][0]) > int(groups[b][0]))
	var parts: Array = []
	var total: int = 0
	for k: String in keys: total += int(groups[k][0])
	for k: String in keys.slice(0, 16): parts.append("%s=%dMB/%d" % [k, int(groups[k][0]) / 1048576, int(groups[k][1])])
	print("DIAG_TEX t=%d gpu=%dMB node_textures=%dMB unique=%d %s" % [now / 1000, int(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED)) / 1048576, total / 1048576, seen.size(), " ".join(parts)])

func _tex_walk(node: Node, path: String, depth: int, seen: Dictionary, groups: Dictionary) -> void:
	var here: String = path + "/" + str(node.name).left(22) if depth <= 4 else path
	for prop: String in ["texture", "normal_map"]:
		var value: Variant = node.get(prop) if prop in node else null
		if value is Texture2D:
			var tex: Texture2D = value
			var rid: RID = tex.get_rid()
			var key: int = rid.get_id()
			if not seen.has(key):
				seen[key] = true
				var bytes: int = tex.get_width() * tex.get_height() * 4
				if not groups.has(here): groups[here] = [0, 0]
				groups[here][0] += bytes
				groups[here][1] += 1
	for child: Node in node.get_children(): _tex_walk(child, here, depth + 1, seen, groups)

func _mem_line(now: int) -> void:
	_node_breakdown(now)
	_tex_breakdown(now)
	if now - _mem_at < 2000: return
	_mem_at = now
	var rss: String = ""; var hwm: String = ""
	# /proc files report length 0: read line by line.
	var f := FileAccess.open("/proc/self/status", FileAccess.READ)
	if f != null:
		while not f.eof_reached():
			var line: String = f.get_line()
			if line.begins_with("VmRSS:"): rss = line.substr(6).strip_edges()
			if line.begins_with("VmHWM:"): hwm = line.substr(6).strip_edges()
	print("DIAG_MEM t=%d static=%dMB static_peak=%dMB rss=%s hwm=%s tex=%dMB nodes=%d objs=%d" % [now/1000, OS.get_static_memory_usage()/1048576, OS.get_static_memory_peak_usage()/1048576, rss, hwm, int(Performance.get_monitor(Performance.RENDER_TEXTURE_MEM_USED))/1048576, int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)), int(Performance.get_monitor(Performance.OBJECT_COUNT))])

var _nobg_done: bool = false
func _process(_delta: float) -> void:
	var now: int = Time.get_ticks_msec()
	if not _nobg_done and OS.get_environment("DIAG_NOBG") == "1":
		# As on Android (#605): no SP2 background loader, every bank load runs
		# on the main thread.
		_nobg_done = true
		var loader: Script = load("res://scripts/resources/sp2_background_loader.gd")
		loader.set("enabled", false)
		# Android has no screen copy either (cooked entries are keyed on it).
		load("res://scripts/animation/source_sp2_compositor.gd").set("screen_copy_available", false)
		_say("NOBG loader enabled=%s" % str(loader.get("enabled")))
	_mem_line(now)
	if not _win_name.is_empty():
		_win_frames += 1
		if _win_frames > 1: _win_worst = maxi(_win_worst, now - _win_prev_tick)
		_win_prev_tick = now
	var title: Node = _find_title(get_tree().root)
	if title != null and now - pressed_title > 2000:
		pressed_title = now
		_say("title: pressing start")
		var key := InputEventKey.new(); key.keycode = KEY_SPACE; key.pressed = true
		Input.parse_input_event(key)
		var up := InputEventKey.new(); up.keycode = KEY_SPACE; up.pressed = false
		Input.parse_input_event(up)
	var scene: Node = get_tree().current_scene
	if scene != null and scene.has_method("_enter") and scene.has_method("_show_creation") and now - _lobby_at > 3000:
		_lobby_at = now
		_drive_lobby(scene)
	if scene != null and scene.get_node_or_null("HUD") != null and scene.has_method("resolve_patch523_npc_hit"):
		if world_at < 0:
			world_at = now
			_say("world scene ready: " + str(scene.scene_file_path))
		if scene.has_method("loading_readiness") and now - last_tick >= 1000:
			_say("readiness " + JSON.stringify(scene.call("loading_readiness")) + " aden_play=" + str(scene.get("current523_aden_play_active")) + " problem=" + str(scene.get("current523_aden_play_problem")) + " field_map=" + str(scene.get("field_map")))
		if not entered and not get_tree().paused:
			entered = QA.enter_game(scene, OS.get_environment("DIAG_CLASS") if not OS.get_environment("DIAG_CLASS").is_empty() else "기사")
			if entered:
				_say("entered game, class=" + str(scene.get("job_class")))
				_say("entered admitted_kinds=%s last_preadmit=%s" % [_admitted_kinds(), str(scene.get("field_population").get("last_preadmit")) if scene.get("field_population") != null else "-"])
				_sweep_started = now
		if entered and OS.get_environment("DIAG_AUDIT") == "1" and _bigbag_done: _audit_step(scene)
		if entered and OS.get_environment("DIAG_BIGBAG") == "1" and not _bigbag_done and now - _sweep_started > 6000:
			_grant_big_bag(scene)
		if now - last_tick >= 1000:
			last_tick = now
			var monsters: int = get_tree().get_nodes_in_group("monsters").size()
			var loading: Node = _find_loading(get_tree().root)
			var stage: String = "" if loading == null else str(loading.get("_status_text") if loading.get("_status_text") != null else "") + " awaiting=" + str(loading.get("_awaiting_title")) + " running=" + str(loading.get("_running"))
			_say("tick paused=%s monsters=%d fps=%d loading=%s" % [get_tree().paused, monsters, Engine.get_frames_per_second(), stage])
		if entered and OS.get_environment("DIAG_MODE") == "pixels" and not get_tree().paused and now - _sweep_started > 12000 and not _pixels_started:
			_pixels_started = true
			_pixel_run(scene)
		if entered and OS.get_environment("DIAG_MODE") == "use" and not _use_traced and _bigbag_done and now - _sweep_started > 15000:
			_use_traced = true
			_use_trace(scene)
		if entered and OS.get_environment("DIAG_MODE") == "save" and not _save_traced and now - _sweep_started > 15000:
			_save_traced = true
			_save_trace(scene)
		if entered and OS.get_environment("DIAG_MODE") == "combat" and not get_tree().paused and now - _sweep_started > 8000:
			_combat_step(scene, now)
		elif entered and OS.get_environment("DIAG_MODE") == "skills" and not get_tree().paused and now - _sweep_started > 8000:
			_skills_step(scene, now)
		elif entered and OS.get_environment("DIAG_MODE") == "bossvis" and not get_tree().paused and now - _sweep_started > 8000:
			_boss_visual_step(scene, now)
		elif entered and OS.get_environment("DIAG_MODE") == "gacha" and now - _sweep_started > 8000:
			_gacha_step(scene, now)
		elif entered and OS.get_environment("DIAG_MODE") == "cards" and now - _sweep_started > 8000:
			_cards_step(scene, now)
		elif entered and OS.get_environment("DIAG_MODE") == "levelup" and now - _sweep_started > 8000:
			_levelup_step(scene, now)
		elif entered and OS.get_environment("DIAG_MODE") == "indexes" and now - _sweep_started > 8000:
			_indexes_step(scene, now)
		elif entered and OS.get_environment("DIAG_MODE") == "maprun" and now - _sweep_started > 8000:
			_maprun_step(scene, now)
		elif entered and OS.get_environment("DIAG_SKIP_WINDOWS") != "1" and not OS.get_environment("DIAG_MODE") in ["combat", "skills", "bossvis", "gacha", "cards", "levelup", "maprun", "indexes"] and not get_tree().paused and now - _sweep_started > 15000 and _win_index < WINDOWS.size() and now - _win_last > 2500:
			_win_last = now
			_window_step(scene)
		if now - world_at >= int(PLAY_SECONDS * 1000.0) and OS.get_environment("DIAG_MODE") != "pixels" and not (OS.get_environment("DIAG_MODE") in ["skills", "bossvis", "gacha", "cards", "levelup", "maprun", "indexes"] and not _combat_done):
			_say("DIAG_DONE survived %.0fs in world" % PLAY_SECONDS)
			get_tree().quit(0)
	if now - started > int(OS.get_environment("DIAG_TIMEOUT_S") if not OS.get_environment("DIAG_TIMEOUT_S").is_empty() else "2400") * 1000:
		_say("DIAG_TIMEOUT")
		get_tree().quit(3)

func _find_loading(node: Node) -> Node:
	if node != get_tree().root and node.get("_awaiting_title") != null: return node
	for child: Node in node.get_children():
		var found: Node = _find_loading(child)
		if found != null: return found
	return null


## Map ground pixels: the renderer's own tile pass drawn into a private
## viewport (nothing else on it) at fixed offsets from the entry position, so
## two builds compare ground pixels only (no actors, HUD or animation).
var _pixels_started: bool = false
const PIXEL_OFFSETS: Array = [Vector2(0, 0), Vector2(384, 0), Vector2(0, 288), Vector2(-512, -256), Vector2(900, 400), Vector2(-900, 500), Vector2(260, -700), Vector2(0, 0)]
func _find_renderer(n: Node) -> Node:
	if n.has_method("_draw_tiles") and n.has_method("_build_frame"): return n
	for c: Node in n.get_children():
		var f: Node = _find_renderer(c)
		if f != null: return f
	return null

func _pixel_run(world: Node) -> void:
	DirAccess.make_dir_recursive_absolute("/mnt/w/px")
	var renderer: Node = _find_renderer(world)
	if renderer == null:
		_say("PIXELS no renderer"); get_tree().quit(4); return
	var player: Node2D = world.get("player")
	var home: Vector2 = player.global_position
	player.call("set_auto_enabled", false) if player.has_method("set_auto_enabled") else null
	for index: int in PIXEL_OFFSETS.size():
		player.global_position = home + PIXEL_OFFSETS[index]
		if player is CharacterBody2D: (player as CharacterBody2D).velocity = Vector2.ZERO
		var camera: Variant = player.get("camera")
		if camera is Camera2D: (camera as Camera2D).reset_smoothing(); (camera as Camera2D).force_update_scroll()
		for i: int in 5: await get_tree().process_frame
		renderer.call("refresh_visible")
		for i: int in 40: await get_tree().process_frame
		var view: Rect2 = renderer.call("_view_rect")
		var delta: Vector2 = renderer.get("_visual_delta")
		var capture := SubViewport.new()
		capture.size = Vector2i(view.size)
		capture.transparent_bg = false
		capture.disable_3d = true
		capture.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
		capture.render_target_update_mode = SubViewport.UPDATE_ONCE
		var canvas := Node2D.new()
		canvas.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		var ground: Variant = renderer.get("_tile_ground")
		if ground is CanvasItem and (ground as CanvasItem).material != null: canvas.material = (ground as CanvasItem).material
		canvas.position = delta - view.position
		canvas.draw.connect(func() -> void: renderer.call("_draw_tiles", canvas))
		capture.add_child(canvas)
		add_child(capture)
		for i: int in 4: await get_tree().process_frame
		var image: Image = capture.get_texture().get_image()
		image.save_png("/mnt/w/px/%02d.png" % index)
		var metrics: Dictionary = renderer.call("frame_metrics")
		print("DIAG_PIXEL %d pos=%s view=%s problem=%s draw_commands=%s blocks=%s" % [index, str(player.global_position), str(view), str(renderer.get("problem")), str(metrics.get("draw_commands")), str(metrics.get("visible_blocks", "-"))])
		capture.queue_free()
	_say("PIXELS done")
	get_tree().quit(0)


## Item-use cost (DIAG_MODE=use): real HP potions through the HUD potion
## button, as on the phone (background/deferred saves on), each followed by
## frames; the whole span, including any save it causes, is traced.
var _use_traced: bool = false
func _use_trace(world: Node) -> void:
	world.set("background_save_enabled", true)
	world.set("deferred_save_enabled", true)
	world.set("background_transactions_enabled", true)
	var name_value: String = str(world.call("hud_potion_name"))
	_say("USEDIAG potion=%s count=%s inventory=%d" % [name_value, str((world.get("inventory") as Dictionary).get(name_value, 0)), (world.get("inventory") as Dictionary).size()])
	if name_value.is_empty():
		_say("use no potion"); return
	var plain: Array = []
	for i: int in 6:
		world.set("hp", 1)
		(world.get("item_use_cooldowns") as Dictionary).clear()
		var p0: int = Time.get_ticks_usec()
		world.call("_use_potion")
		var call_us: int = Time.get_ticks_usec() - p0
		var p1: int = Time.get_ticks_usec()
		await get_tree().process_frame
		plain.append([call_us, Time.get_ticks_usec() - p1])
	_say("USEDIAG untraced [potion call us, next frame us]=%s" % str(plain))
	var stack: Script = load("res://scripts/loot/current523_native_stack.gd")
	var buff_names: Array = []
	for key: Variant in (world.get("inventory") as Dictionary).keys():
		var rec: Dictionary = world.call("_find_catalog_item_record", str(key))
		if not rec.is_empty() and str(stack.call("profile", rec).get("kind", "")) == "buff": buff_names.append(str(key))
	var buff_spans: Array = []
	var buff_trace := FileAccess.open("/mnt/w/fn_buff.txt", FileAccess.WRITE)
	Engine.set_meta(&"diag_trace", buff_trace)
	for item_name: String in buff_names.slice(0, 4):
		buff_trace.store_line("DIAG_TRACE begin buff_%d" % buff_spans.size())
		(world.get("item_use_cooldowns") as Dictionary).clear()
		var before: int = int((world.get("inventory") as Dictionary).get(item_name, 0))
		var b0: int = Time.get_ticks_usec()
		world.call("_use_quick_item", item_name)
		var call_us: int = Time.get_ticks_usec() - b0
		var b1: int = Time.get_ticks_usec()
		await get_tree().process_frame
		buff_spans.append([item_name.left(24), before - int((world.get("inventory") as Dictionary).get(item_name, 0)), call_us, Time.get_ticks_usec() - b1])
		buff_trace.store_line("DIAG_TRACE end buff_%d %d ms" % [buff_spans.size() - 1, call_us / 1000])
	Engine.remove_meta(&"diag_trace")
	buff_trace.close()
	_say("USEDIAG buff uses (of %d) [name, used, call us, next frame us]=%s" % [buff_names.size(), str(buff_spans)])
	# Untraced buff uses with the game's own stage details (no tracer overhead).
	var hitch_b: Script = load("res://scripts/boot/frame_hitch_log.gd")
	for round_b: int in 2:
		for item_name: String in buff_names.slice(0, 4):
			(world.get("item_use_cooldowns") as Dictionary).clear()
			var before_b: Dictionary = (hitch_b.get("_details") as Dictionary).duplicate(true)
			var c0: int = Time.get_ticks_usec()
			world.call("_use_quick_item", item_name)
			var spent_us: int = Time.get_ticks_usec() - c0
			var after_b: Dictionary = hitch_b.get("_details") as Dictionary
			var parts_b: Array = []
			for key: Variant in after_b:
				var was_b: int = int((before_b.get(key, [0, 0, 0]) as Array)[0])
				var d: int = int((after_b[key] as Array)[0]) - was_b
				if d > 200: parts_b.append([str(key), d])
			parts_b.sort_custom(func(a: Array, b: Array) -> bool: return int(a[1]) > int(b[1]))
			_say("USEDIAG buffstage %d %s call_us=%d details=%s" % [round_b, item_name.left(16), spent_us, str(parts_b.slice(0, 16))])
			await get_tree().process_frame
			while bool(world.call("background_save_pending")):
				await get_tree().process_frame
				world.call("_finish_background_save", false)
	var parts: Dictionary = {
		"hud_potion_name": func() -> void: world.call("hud_potion_name"),
		"refresh_inventory_hud": func() -> void: world.call("_refresh_inventory_hud"),
		"merge_native_stacks": func() -> void: world.call("_merge_native_stacks"),
		"combinations_reconcile": func() -> void:
			world.get("combinations").call("invalidate")
			world.get("combinations").call("reconcile"),
		"total_weight": func() -> void: world.call("_inventory_total_weight"),
		"set_quick_items": func() -> void: world.get("hud").call("set_quick_items", world.get("inventory")),
		"set_quickslot_state": func() -> void: world.get("hud").call("set_quickslot_state", world.call("effective_quickslots"), world.get("inventory"), world.call("_combined_active_buffs"), world.get("self_mode_enabled")),
		"refresh_combat_hud": func() -> void: world.call("_refresh_combat_hud"),
		"ain_hud": func() -> void: world.call("_update_ain_hud"),
		"publish_timed_buff_hud": func() -> void: world.call("_publish_timed_buff_hud"),
		"update_hud": func() -> void: world.call("_update_hud"),
	}
	for part: String in parts:
		var spans: Array = []
		for rep: int in 3:
			var q0: int = Time.get_ticks_usec()
			(parts[part] as Callable).call()
			spans.append(Time.get_ticks_usec() - q0)
		_say("USEDIAG part %s usec=%s" % [part, str(spans)])
	var hitch: Script = load("res://scripts/boot/frame_hitch_log.gd")
	for round: int in 4:
		world.set("gold", int(world.get("gold")) + 1)
		var before: Dictionary = (hitch.get("_details") as Dictionary).duplicate(true)
		var s0: int = Time.get_ticks_usec()
		var saved: Variant = world.call("_save_game", true, {}, {}, false, true)
		var main_us: int = Time.get_ticks_usec() - s0
		var after: Dictionary = hitch.get("_details") as Dictionary
		var stages: Array = []
		for key: Variant in after:
			if not str(key).begins_with("save."): continue
			var was: int = int((before.get(key, [0, 0, 0]) as Array)[0])
			var spent: int = int((after[key] as Array)[0]) - was
			if spent > 0: stages.append([str(key), spent])
		var w0: int = Time.get_ticks_usec()
		while bool(world.call("background_save_pending")):
			await get_tree().process_frame
			world.call("_finish_background_save", false)
		_say("USEDIAG bgsave %d result=%s main_us=%d worker_wait_us=%d stages=%s" % [round, str(saved), main_us, Time.get_ticks_usec() - w0, str(stages)])
		if round == 3:
			var insts: Dictionary = world.get("item_instances")
			var h0: int = Time.get_ticks_usec()
			var hsum: int = 0
			for e: Variant in insts.values(): hsum ^= (e as Dictionary).hash()
			var hash_us: int = Time.get_ticks_usec() - h0
			h0 = Time.get_ticks_usec(); var copied: Dictionary = insts.duplicate(true); var dup_us: int = Time.get_ticks_usec() - h0
			h0 = Time.get_ticks_usec(); var shallow: Dictionary = insts.duplicate(false); var shallow_us: int = Time.get_ticks_usec() - h0
			h0 = Time.get_ticks_usec(); var bytes: PackedByteArray = var_to_bytes(insts); var bytes_us: int = Time.get_ticks_usec() - h0
			var trimmed_bag: Dictionary = load("res://scripts/loot/save_provenance_trim.gd").call("for_file", {"item_instances": insts}).item_instances
			h0 = Time.get_ticks_usec(); var bag_json: String = JSON.stringify(trimmed_bag, "", true, true); var json_us: int = Time.get_ticks_usec() - h0
			h0 = Time.get_ticks_usec(); var bag_sha: String = bag_json.sha256_text(); var sha_us: int = Time.get_ticks_usec() - h0
			var save_bytes: int = FileAccess.open(str(world.call("save_path")), FileAccess.READ).get_length()
			_say("USEDIAG savejson bag_json_bytes=%d stringify_us=%d sha_us=%d save_file_bytes=%d %s" % [bag_json.length(), json_us, sha_us, save_bytes, bag_sha.left(4)])
			_say("USEDIAG bagcost entries=%d hash_each_us=%d deep_copy_us=%d shallow_us=%d var_to_bytes_us=%d bytes=%d %d %d" % [insts.size(), hash_us, dup_us, shallow_us, bytes_us, bytes.size(), copied.size(), shallow.size()])
		await get_tree().process_frame
	var tx: Array = []
	for round: int in 3:
		var staged_gold: int = int(world.get("gold")) + 1
		var t0: int = Time.get_ticks_usec()
		var tx_result: Variant = world.call("_save_game", true, {"gold": staged_gold})
		var t_main: int = Time.get_ticks_usec() - t0
		world.set("gold", staged_gold)
		var t1: int = Time.get_ticks_usec()
		world.call("save_path")
		tx.append([str(tx_result), t_main, Time.get_ticks_usec() - t1])
		await get_tree().process_frame
	_say("USEDIAG transaction [result, main us, settle us]=%s" % str(tx))
	var save_trace := FileAccess.open("/mnt/w/fn_bgsave.txt", FileAccess.WRITE)
	Engine.set_meta(&"diag_trace", save_trace)
	for round: int in 2:
		world.set("gold", int(world.get("gold")) + 1)
		save_trace.store_line("DIAG_TRACE begin bgsave_%d" % round)
		world.call("_save_game", true, {}, {}, false, true)
		save_trace.store_line("DIAG_TRACE end bgsave_%d" % round)
		Engine.remove_meta(&"diag_trace")
		while bool(world.call("background_save_pending")):
			await get_tree().process_frame
			world.call("_finish_background_save", false)
		Engine.set_meta(&"diag_trace", save_trace)
	Engine.remove_meta(&"diag_trace")
	save_trace.close()
	var trace := FileAccess.open("/mnt/w/fn_use.txt", FileAccess.WRITE)
	Engine.set_meta(&"diag_trace", trace)
	trace.store_line("DIAG_TRACE begin use")
	var started: int = Time.get_ticks_msec()
	var frame_ms: Array = []
	for i: int in 6:
		world.set("hp", 1)
		(world.get("item_use_cooldowns") as Dictionary).clear()
		var t0: int = Time.get_ticks_usec()
		world.call("_use_potion")
		var use_us: int = Time.get_ticks_usec() - t0
		var f0: int = Time.get_ticks_usec()
		for f: int in 3: await get_tree().process_frame
		frame_ms.append([use_us / 1000.0, (Time.get_ticks_usec() - f0) / 1000.0])
	trace.store_line("DIAG_TRACE end use %d ms" % (Time.get_ticks_msec() - started))
	_say("USEDIAG traced per potion [call ms, next 3 frames ms]=%s saves_pending=%s deferred=%s" % [str(frame_ms), str(world.get("general_save_pending")), str((world.get("deferred_save") as RefCounted).call("pending"))])
	trace.store_line("DIAG_TRACE begin use_window")
	var w0: int = Time.get_ticks_msec()
	var slow: Array = []
	while Time.get_ticks_msec() - w0 < 12000:
		var fs: int = Time.get_ticks_usec()
		await get_tree().process_frame
		var ms: float = (Time.get_ticks_usec() - fs) / 1000.0
		if ms > 30.0: slow.append([Time.get_ticks_msec() - w0, ms])
	trace.store_line("DIAG_TRACE end use_window %d ms" % (Time.get_ticks_msec() - w0))
	Engine.remove_meta(&"diag_trace")
	trace.close()
	_say("USEDIAG window slow frames [t ms, frame ms]=%s" % str(slow))
	if OS.get_environment("DIAG_AUDIT") == "1": _say("AUDIT summary frames=%d unmarked_signatures=%d hits=%s" % [_audit_frames, _audit_hits.size(), str(_audit_hits.values())])

## Save cost: five quiet saves traced function by function.
var _save_traced: bool = false
func _save_trace(world: Node) -> void:
	var trace := FileAccess.open("/mnt/w/fn_save.txt", FileAccess.WRITE)
	Engine.set_meta(&"diag_trace", trace)
	trace.store_line("DIAG_TRACE begin save")
	var save_started: int = Time.get_ticks_msec()
	for i: int in 5:
		var t0: int = Time.get_ticks_usec()
		var result: Variant = world.call("_save_game", true)
		trace.store_line("FN %d diag:save_done" % Time.get_ticks_usec())
		_say("save %d result=%s ms=%.1f" % [i, str(result), (Time.get_ticks_usec() - t0) / 1000.0])
		for f: int in 5: await get_tree().process_frame
	trace.store_line("DIAG_TRACE end save %d ms" % (Time.get_ticks_msec() - save_started))
	Engine.remove_meta(&"diag_trace")
	trace.close()
	_say("save trace done")

func _probe_icon(node: Node, out: Array) -> void:
	if node.has_meta("source_sprite"):
		var sp: Variant = node.get_meta("source_sprite")
		var tex: Variant = sp.texture if sp is Sprite2D else null
		out.append({"n": str(node.name), "vis": node.visible, "tree": node.is_visible_in_tree(), "pending": node.get_meta("source_asset_pending", null), "tex": str(tex.get_size()) if tex is Texture2D else "null", "mat": str(sp.material != null) if sp is Sprite2D else "-", "mod": str(sp.self_modulate) if sp is Sprite2D else "-", "scale": str((node as Node2D).global_scale) if node is Node2D else "-", "scene": node.has_meta("source_asset_scene"), "disp": str(node.get_meta("source_display_color", "none")), "rgba": str(node.get_meta("source_rgba", "none"))})
	for child: Node in node.get_children(): _probe_icon(child, out)

func _dump_parents(node: Dictionary, target: int, chain: Array) -> bool:
	var o: Dictionary = node.get("options", {})
	var w: Variant = o.get("widgetOptions", o.get("nodeOptions", o))
	var nm: String = str((w as Dictionary).get("name", "?")) if w is Dictionary else "?"
	var col: String = str((w as Dictionary).get("color", "")) + "/" + str((w as Dictionary).get("opacity", "")) if w is Dictionary else ""
	var here: Array = chain + [nm + "@" + str(node.get("_offset", "?")) + ":" + str(node.get("classname", "")) + ":" + col]
	if int(node.get("_offset", -1)) == target:
		printerr("DIAG_CHROME chain=%s" % str(here)); return true
	for c: Variant in node.get("children", []):
		if c is Dictionary and _dump_parents(c, target, here): return true
	return false

func _shot(label: String) -> void:
	var dir: String = OS.get_environment("DIAG_SHOT")
	if dir.is_empty() or DisplayServer.get_name() == "headless": return
	var image: Image = get_viewport().get_texture().get_image()
	if image == null: return
	DirAccess.make_dir_recursive_absolute(dir)
	image.save_png(dir.path_join(label + ".png"))
	printerr("DIAG_SHOT saved %s %s" % [label, str(image.get_size())])

## Character lobby (shown only with a display): create one character when
## the roster is empty, then select and enter it.
func _drive_lobby(lobby: Node) -> void:
	if bool(lobby.get("busy")): return
	var roster: Array = (lobby.get("snapshot") as Dictionary).get("characters", []) if lobby.get("snapshot") is Dictionary else []
	var cat: Variant = lobby.get("catalog")
	var st: Variant = lobby.get("status")
	_say("lobby step=%d roster=%d selected=%s ready=%s problem=%s classes=%d status=%s snapshot_keys=%s" % [_lobby_step, roster.size(), str(lobby.get("selected_id")), str(lobby.call("_roster_ready")), str(cat.get("problem")) if cat != null else "nocat", (cat.get("classes") as Array).size() if cat != null and cat.get("classes") is Array else -1, str(st.text) if st is Label else "-", str((lobby.get("snapshot") as Dictionary).keys()) if lobby.get("snapshot") is Dictionary else "nosnap"])
	var snap: Dictionary = lobby.get("snapshot") if lobby.get("snapshot") is Dictionary else {}
	if bool(snap.get("upgrade", false)):
		lobby.call("_upgrade"); return
	if bool(snap.get("legacy", false)):
		lobby.call("_migrate"); return
	if roster.is_empty():
		if _lobby_step == 0:
			lobby.call("_show_creation")
			_lobby_step = 1
			return
		var catalog: Variant = lobby.get("catalog")
		var classes: Array = catalog.get("classes") if catalog != null else []
		if classes.is_empty(): return
		lobby.call("_choose_class", int(classes[0].id))
		lobby.call("_choose_gender", 1)
		var input: Variant = lobby.get("name_input")
		if input is LineEdit:
			(input as LineEdit).text = "진단기사"
			lobby.call("_refresh_create")
		lobby.call("_create")
		return
	if str(lobby.get("selected_id")).is_empty(): lobby.call("_select", str(roster[0].get("id", "")))
	var chosen: Dictionary = lobby.call("_roster_character", str(lobby.get("selected_id")))
	if int(chosen.get("gender_id", 0)) == 0:
		lobby.call("_complete_gender", str(lobby.get("selected_id")), 1)
		return
	lobby.call("_enter")

## Subtrees of 150+ nodes whose children are each smaller (the leaves that
## hold a window's node mass), keyed by their last four path names.
func _win_subtrees(node: Node, path: String, out: Dictionary) -> int:
	var here: String = path + "/" + str(node.name).left(20)
	var total: int = 1
	var child_max: int = 0
	for child: Node in node.get_children():
		var n: int = _win_subtrees(child, here, out)
		total += n
		child_max = maxi(child_max, n)
	if total >= 150 and child_max < 150:
		var parts: PackedStringArray = here.split("/", false)
		out["/".join(parts.slice(maxi(0, parts.size() - 4)))] = total
	return total
