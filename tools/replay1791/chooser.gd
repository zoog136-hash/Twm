extends SceneTree
func _initialize() -> void:
	_verify.call_deferred()
func _verify() -> void:
	var updater:=root.get_node("Updater")
	var pack:=root.get_node("Source523Pack")
	var seed: Script=load("res://scripts/boot/startup_bake_pack.gd")
	var cache: Script=load("res://scripts/resources/current523_bake_cache.gd")
	var source: String=pack.startup_source_key
	var entries: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(OS.get_environment("CHECK_ROWS")))
	var path:=OS.get_environment("ZIP_CHOICE")
	var hits: Array=[]
	var disk: Array=[]
	var fresh: Array=[]
	var bad: Array=[]
	for name: String in entries:
		var row: Dictionary=entries[name]
		var entry: Dictionary=seed.entry(name,row.key)
		if not seed.entry(name,"e".repeat(64)).is_empty():bad.append(name)
		if not entry.is_empty():entry["seed"]=true
		if not entry.is_empty() and entry.meta.sha256==row.sha256 and cache._verify_storage(name,entry):hits.append(name)
		var local: Variant=cache._meta_value(name)
		if local is Dictionary and local.get("key")==row.key and local.get("sha256")==row.sha256:disk.append(name)
		var checked: Dictionary=cache._checked_entry(name,row.key,false)
		if not checked.is_empty() and checked.meta.sha256==row.sha256 and cache._verify_storage(name,checked):fresh.append(name)
	var data: Dictionary={"builtin":updater.builtin.version_name,"active":updater.version_name(),"source":source,"pins":seed.build_pins(source).size(),"seed":hits,"disk":disk,"valid":fresh,"bad":bad,"installed":seed._installed_reuse.size(),"carried":seed._prepared_files.size()}
	if not path.is_empty():
		pack.root=pack._base
		if not pack.open_addon_installer():quit(1);return
		pack._picker.files_selected.emit(PackedStringArray([path]))
		while pack._choose.disabled:await process_frame
		data["accepted"]=not pack._later.visible
		data["message"]=pack._status.text.left(130)
	print("ROUTE ",JSON.stringify(data))
	quit()
