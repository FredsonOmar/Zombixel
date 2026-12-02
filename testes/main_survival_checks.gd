extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var passed: Array[String] = []
	var failed: Array[String] = []
	var text := "configured main scene opens the generated survival campaign while preserving the compact prototype"
	var ok := str(ProjectSettings.get_setting("application/run/main_scene")) == "res://cenas/principal/expedition_campaign.tscn" and ResourceLoader.exists("res://cenas/prototipos/survival_prototype.tscn")
	print(("PASS " if ok else "FAIL ") + text)
	if ok:
		passed.append(text)
	else:
		failed.append(text)
	print("RESULT ", JSON.stringify({"passed": passed, "failed": failed}))
	quit(0 if failed.is_empty() else 1)
