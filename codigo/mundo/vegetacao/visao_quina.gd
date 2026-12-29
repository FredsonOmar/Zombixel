extends RefCounted

static func covers(box: AABB, foot: Vector3, toward: Vector3) -> bool:
	for height in [0.61,0.95]:
		var p: Vector3 = foot + Vector3.UP * height
		if box.has_point(p) or box.intersects_segment(p,p+toward*4.0) != null:
			return true
	return false

static func update_entry(entry: Dictionary, covered: bool, delta: float) -> void:
	var previous: float = entry.fade
	entry.fade = move_toward(previous,0.78 if covered else 0.0,delta*(9.0 if covered else 4.0))
	if previous == 0.0 and entry.fade == 0.0:
		return
	# Contact can swap in new batches and individual leaves even at constant fade.
	for part: GeometryInstance3D in entry.shrub.find_children("*","GeometryInstance3D",true,false):
		part.transparency = entry.fade
