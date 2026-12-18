extends SceneTree
func _initialize() -> void:
	_check.call_deferred()
func _check() -> void:
	var updater:=root.get_node("Updater")
	var seed: Script=load("res://scripts/boot/startup_bake_pack.gd")
	var src:=OS.get_environment("PROBE_SRC")
	var expected:=OS.get_environment("PROBE_SHA")
	if expected!=updater.active.get("sha256",""):
		print("UNEXPECTED_ACTIVATION ",updater.active.get("version_name","-"))
		quit(1)
		return
	seed.select("user://source523","",src,expected.is_empty())
	var pin: Dictionary=seed.installation_pin(src,93073044,"3e4854956d65a80da918e00d7d2c964824abbf9fd8f3b82c802d1a8f35233a92")
	var wrong: Dictionary=seed.installation_pin(src,93073044,"b".repeat(64))
	var matches: bool=pin.get("index_sha256","")=="ab0fc63ba3bbbd0d128c103bcbb2422cb604d956bdc116f35e9b1825f79650d8"
	print("AUTH ",JSON.stringify([updater.builtin.version_name,updater.version_name(),matches,wrong.is_empty()]))
	quit(0 if wrong.is_empty() and matches==(OS.get_environment("PROBE_ALLOWED")=="yes") else 1)
