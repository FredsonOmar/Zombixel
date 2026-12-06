extends SceneTree
const OLD := preload("res://cenas/prototipos/agua/local_water_sim_v10.gd")
const NEW := preload("res://cenas/prototipos/agua/local_water_sim.gd")

func _initialize() -> void:
	var bounds := Rect2(-4,-8,8,16)
	var previous := OLD.new(bounds,Vector2(-0.55,-1.6),0.42,true)
	var optimized := NEW.new(bounds,Vector2(-0.55,-1.6),0.42,true)
	var elapsed := []
	for sim in [previous,optimized]:
		sim.impact(Vector2(1.2,1.4))
		var start := Time.get_ticks_usec()
		for n in range(90):
			sim.advance(1.0/30.0)
		elapsed.append(float(Time.get_ticks_usec()-start)/1000.0)
	var peak_error := 0.0
	var foam_error := 0.0
	for i in range(3200):
		peak_error = maxf(peak_error,absf(previous._height[i]-optimized._height[i]))
		foam_error = maxf(foam_error,absf(previous._foam[i]-optimized._foam[i]))
	print("SOLVER 90 steps with upload: old=",elapsed[0],"ms new=",elapsed[1],"ms height_error=",peak_error," foam_error=",foam_error)
	var ok := peak_error < 0.00005 and foam_error < 0.00005
	print("SOLVER EQUIVALENCE ","PASS" if ok else "FAIL")
	quit(0 if ok else 1)
