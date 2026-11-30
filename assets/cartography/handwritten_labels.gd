extends RefCounted
## Original hand-authored single-line pencil capitals. Not a system-font dependency.
## draw_label() must be called during CanvasItem._draw(); position is TOP LEFT.
## Letters are intentionally uppercase; Portuguese accents retain their marks.

const GLYPHS := {
	"A": "0,6 1.5,0.2 2.2,0 4,6|0.7,3.8 3.4,3.6",
	"B": "0.3,6 0.1,0.2 2.8,0 3.8,1 3.2,2.6 0.3,2.9|1.1,2.9 3.2,3.1 4,4.3 3.4,5.7 0.3,6",
	"C": "3.8,0.8 2.5,0 0.7,0.7 0,2.6 0.3,4.8 1.6,6 3.9,5.4",
	"D": "0.2,6 0,0.2 2.1,0 3.7,1.2 4.1,3.3 3.4,5.1 1.9,6 0.2,6",
	"E": "3.8,0.2 0.2,0 0.1,6 4,5.8|0.2,2.9 3.1,2.7",
	"F": "0.2,6 0.1,0.2 4,0|0.2,2.9 3.1,2.7",
	"G": "3.8,0.8 2.5,0 0.7,0.8 0,2.8 0.4,5.1 2,6 4,5.5 3.9,3.3 2.2,3.3",
	"H": "0.1,0 0.3,6|4,0.1 3.8,6|0.2,3.1 3.9,2.8",
	"I": "0.5,0.1 3.4,0|2,0.2 1.8,5.9|0.3,6 3.5,5.9",
	"J": "1,0.2 4,0|3.2,0.1 3,4.9 2.1,6 0.6,5.8 0,4.6",
	"K": "0.2,0 0.1,6|3.9,0.1 0.3,3.4 4,6",
	"L": "0.2,0 0.1,5.9 4,6",
	"M": "0,6 0.2,0.1 2,3.6 3.8,0 4.1,6",
	"N": "0.1,6 0,0.2 0.6,0.2 3.8,5.8 4,0",
	"O": "2,0 0.5,0.7 0,2.8 0.5,5.2 2.1,6 3.7,5 4,2.7 3.3,0.5 2,0",
	"P": "0.2,6 0.1,0.2 2.7,0 3.9,1.1 3.5,2.8 0.2,3.2",
	"Q": "2,0 0.5,0.7 0,2.8 0.5,5.2 2.1,6 3.7,5 4,2.7 3.3,0.5 2,0|2.3,4.5 4.3,6.4",
	"R": "0.2,6 0.1,0.2 2.7,0 3.9,1.1 3.4,2.7 0.3,3.1|1.8,3 4,6",
	"S": "3.8,0.7 2.3,0 0.6,0.6 0.2,1.9 1.3,2.8 3.3,3.5 4,4.6 3.3,5.8 1.5,6 0,5.2",
	"T": "0,0.2 4.3,0|2.2,0.2 2,6",
	"U": "0.1,0 0.2,4.8 1.3,6 2.8,5.9 3.9,4.7 4,0.1",
	"V": "0,0 1.9,6 2.4,5.9 4.2,0.1",
	"W": "0,0 0.7,6 1.4,6 2.2,2.6 3,6 3.6,5.7 4.4,0",
	"X": "0,0.1 4,6|4,0 0.1,5.8",
	"Y": "0,0.1 2,3.2 4.1,0|2,3.2 1.9,6",
	"Z": "0,0.2 4,0 0.1,5.9 4.1,6",
	"0": "2,0 0.5,0.7 0,3 0.6,5.4 2.3,6 3.8,4.9 4,2.6 3.2,0.4 2,0|0.8,4.9 3.1,1",
	"1": "0.8,1.5 2.2,0 2,6|0.5,6 3.5,5.9",
	"2": "0.2,1 1.4,0 3,0.2 4,1.4 3.4,2.8 0.1,5.9 4,6",
	"3": "0.2,0.8 1.8,0 3.6,0.5 3.9,1.8 2.5,2.9 1.2,3|2.5,2.9 3.9,4 3.7,5.2 2.3,6 0.1,5.5",
	"4": "3.1,6 3.3,0|2.8,0.2 0,3.9 4.3,4",
	"5": "3.9,0.1 0.4,0 0.2,2.9 2.6,2.8 3.9,3.9 3.8,5.2 2.2,6 0.1,5.4",
	"6": "3.7,0.2 2.1,0 0.6,1.6 0.1,4.5 1.1,5.9 2.8,6 4,4.7 3.4,3.2 1.8,2.9 0.4,3.7",
	"7": "0,0.2 4,0 1.2,6|1.1,3.1 3.5,2.9",
	"8": "2,0 0.5,0.6 0.4,1.9 3.5,3.7 4,4.8 3,6 1.1,5.9 0,4.7 0.7,3.3 3.4,1.9 3.7,0.8 2,0",
	"9": "3.8,2.6 2.5,3.2 0.9,2.9 0.1,1.5 0.9,0.2 2.6,0 3.8,1.1 3.7,4.2 2.5,5.9 0.7,6",
	"-": "0.4,3.1 3.7,2.9",
	"/": "0,6 4,0",
	".": "1.9,5.7 2.1,6",
	"'": "2.1,0 1.7,1.4",
	"&": "3.6,2 1.3,3.2 0.1,4.4 0.6,5.8 2.1,6 3.7,4.3|3.8,6 0.9,1.6 1.1,0.3 2.6,0 3.3,1 2.7,2",
	"?": "0.2,1 1.5,0 3.1,0.3 3.9,1.6 2,3.1 1.9,4.1|1.9,5.7 2,6",
}
const ACCENTS := {
	"Á": ["A", "1.5,-0.6 3,-1.8"], "À": ["A", "1.5,-1.8 3,-0.6"],
	"Â": ["A", "0.8,-0.6 2,-1.8 3.3,-0.7"], "Ã": ["A", "0.6,-0.8 1.5,-1.5 2.5,-0.8 3.5,-1.4"],
	"É": ["E", "1.5,-0.6 3,-1.8"], "Ê": ["E", "0.8,-0.6 2,-1.8 3.3,-0.7"],
	"Í": ["I", "1.5,-0.6 3,-1.8"], "Ó": ["O", "1.5,-0.6 3,-1.8"],
	"Ô": ["O", "0.8,-0.6 2,-1.8 3.3,-0.7"], "Õ": ["O", "0.6,-0.8 1.5,-1.5 2.5,-0.8 3.5,-1.4"],
	"Ú": ["U", "1.5,-0.6 3,-1.8"], "Ü": ["U", "1,-1.1 1.2,-1.1|3,-1.1 3.2,-1.1"],
	"Ç": ["C", "2,6 2.4,6.8 1.4,7.2"],
}

static func supports(text: String) -> bool:
	for character in text.to_upper():
		if character != " " and not GLYPHS.has(character) and not ACCENTS.has(character):
			return false
	return true

static func _advance(character: String) -> float:
	if character == " ":
		return 3.2
	if character in ["I", "1", ".", "'"]:
		return 4.3
	return 5.6

static func measure_label(text: String, height: float = 14.0) -> Vector2:
	var width: float = 0.0
	for character in text.to_upper():
		width += _advance(character)
	return Vector2(width * height / 6.0, height * 1.55)

static func draw_label(canvas: CanvasItem, text: String, top_left: Vector2, height: float = 14.0, color: Color = Color("#454537")) -> void:
	if not supports(text):
		push_warning("Handwritten label contains unsupported glyph; showing ?: " + text)
	var cursor: float = 0.0
	var unit: float = height / 6.0
	for character in text.to_upper():
		if character == " ":
			cursor += _advance(character)
			continue
		var source: String = GLYPHS.get(character, GLYPHS["?"])
		if ACCENTS.has(character):
			source = GLYPHS[ACCENTS[character][0]] + "|" + ACCENTS[character][1]
		for stroke in source.split("|"):
			var points := PackedVector2Array()
			var index: int = 0
			for pair in stroke.split(" ", false):
				var xy: PackedStringArray = pair.split(",")
				var point := Vector2(float(xy[0]), float(xy[1]))
				# Slight pen slant and deterministic drift; never changes frame-to-frame.
				point.x += (6.0 - point.y) * 0.055
				point.y += sin(cursor * 1.3 + index * 2.1) * 0.045
				points.append(top_left + Vector2(cursor * unit, height * 0.34) + point * unit)
				index += 1
			canvas.draw_polyline(points, color, maxf(0.85, height * 0.075), true)
		cursor += _advance(character)
