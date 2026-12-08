extends RefCounted
## Campaign attack tuning; damage and infection remain owned by the campaign.
const WALKER := {"reach": 0.95, "impact": 1.15, "windup": 0.7, "recovery": 0.9, "pause": 0.35, "arc_dot": 0.35, "lunge": 0.0}
const RUNNER := {"reach": 0.95, "impact": 1.15, "windup": 0.6, "recovery": 0.65, "pause": 0.22, "arc_dot": 0.45, "lunge": 0.0}
const CRAWLER := {"reach": 0.95, "impact": 1.15, "windup": 0.85, "recovery": 1.2, "pause": 0.65, "arc_dot": 0.25, "lunge": 0.0}
const SPECIAL := {"reach": 2.2, "impact": 1.45, "windup": 0.75, "recovery": 1.55, "pause": 0.85, "arc_dot": 0.55, "lunge": 1.7}

static func for_type(kind: String) -> Dictionary:
	match kind:
		"runner": return RUNNER
		"crawler": return CRAWLER
		"special": return SPECIAL
		_: return WALKER

static func contains(direction: Vector3, offset: Vector3, threshold: float) -> bool:
	var flat := Vector3(offset.x, 0.0, offset.z)
	return flat.length_squared() < 0.01 or direction.dot(flat.normalized()) >= threshold
