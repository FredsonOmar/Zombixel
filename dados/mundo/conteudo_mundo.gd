extends RefCounted
## Static world content. Metres in X/Z; rooms are building-local X/Z rectangles.

const SIZE: float = 8192.0
const CHUNK: float = 128.0
const FLOOR_HEIGHT: float = 3.2
const GENERATION_VERSION: int = 4
const CATALOG: Dictionary = {
	"house": {"size": Vector2(22, 20), "floors": 1, "title": "Casa com quintal",
		"rooms": [["living", Rect2(-9, 0, 18, 8)], ["kitchen", Rect2(-9, -8, 8, 7)], ["bedroom", Rect2(1, -8, 8, 7)]]},
	"shop": {"size": Vector2(26, 22), "floors": 1, "title": "Mercearia de esquina",
		"rooms": [["sales", Rect2(-11, -1, 22, 10)], ["stock", Rect2(-11, -9, 10, 7)], ["office", Rect2(1, -9, 10, 7)]]},
	"workshop": {"size": Vector2(28, 24), "floors": 1, "title": "Oficina e depósito",
		"rooms": [["workfloor", Rect2(-12, 0, 24, 10)], ["storage", Rect2(-12, -10, 11, 9)], ["office", Rect2(1, -10, 11, 9)]]},
	"clinic": {"size": Vector2(26, 22), "floors": 1, "title": "Clínica de bairro",
		"rooms": [["waiting", Rect2(-11, -1, 22, 10)], ["treatment", Rect2(-11, -9, 10, 7)], ["pharmacy", Rect2(1, -9, 10, 7)]]},
	"hospital": {"size": Vector2(48, 48), "floors": 3, "title": "Hospital Santa Luz",
		"rooms": [["west_ward", Rect2(-18, -19, 13, 14)], ["east_ward", Rect2(5, -19, 15, 14)],
			["west_medical", Rect2(-18, 5, 13, 14)], ["east_lab", Rect2(5, 5, 15, 14)], ["hall", Rect2(-4, -21, 8, 42)]]}
}

const FOOTPRINTS: Dictionary = {
	"house": [Vector2(14, 12), Vector2(16, 20), Vector2(20, 14), Vector2(22, 18), Vector2(26, 16), Vector2(28, 22)],
	"shop": [Vector2(16, 14), Vector2(18, 24), Vector2(24, 16), Vector2(26, 22), Vector2(30, 20), Vector2(34, 28)],
	"workshop": [Vector2(20, 16), Vector2(24, 30), Vector2(30, 20), Vector2(34, 26), Vector2(40, 24), Vector2(42, 34)],
	"clinic": [Vector2(18, 16), Vector2(20, 24), Vector2(24, 18), Vector2(26, 22), Vector2(28, 20), Vector2(30, 26)]
}
