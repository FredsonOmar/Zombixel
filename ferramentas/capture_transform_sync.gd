extends RefCounted
## Capture-only synchronization after attaching a 3D subtree and before force_draw.
## Does not advance simulation, change transforms or alter render settings.
static func flush_attached_subtree(attached_root: Node3D) -> bool:
	if attached_root == null or not attached_root.is_inside_tree():
		push_error("Capture transform synchronization requires an attached Node3D")
		return false
	attached_root.force_update_transform()
	for visual: Node3D in attached_root.find_children("*", "Node3D", true, false):
		visual.force_update_transform()
	return true
