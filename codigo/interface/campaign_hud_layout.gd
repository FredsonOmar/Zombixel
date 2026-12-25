extends RefCounted
## Rectangles in the campaign's 640 x 360 logical canvas.

const STATUS_COMPACT_HEIGHT := 32.0
const STATUS_EXPANDED_HEIGHT := 64.0
const STATUS := Rect2(0, 0, 640, STATUS_COMPACT_HEIGHT)
const HELP := Rect2(0, 320, 640, 40)
const MODAL := Rect2(18, 80, 604, 234)
const TITLE := Rect2(12, 3, 520, 20)
const CLOSE := Rect2(552, 3, 40, 23)
const TAB_ORIGIN := Vector2(12, 29)
const TAB_SIZE := Vector2(93, 25)
const TAB_GAP := 4.0
const PAGE := Rect2(12, 61, 580, 144)
const FOOTER := Rect2(12, 211, 580, 19)
# Contextual help occupies the optional help band below the modal.
const ACTION_HELP := Rect2(0, 240, 604, 40)
const ACTION_HELP_TEXT := Rect2(8, 2, 466, 36)
const ACTION_HELP_BUTTON := Rect2(480, 7, 116, 26)
const NOTICE := Rect2(18, 294, 604, 22)
const MODAL_NOTICE := Rect2(18, 64, 604, 12)
const MINIMAP := Rect2(527, 76, 105, 105)
const INVENTORY := Rect2(527, 183, 74, 24)
const MAP_SETTINGS := Rect2(605, 183, 27, 24)
const PAPER_MAP := Rect2(12, 16, 616, 328)
const CLOSE_MAP := Rect2(573, 3, 30, 23)

static func tab_rect(index: int) -> Rect2:
	var offset := Vector2(index * (TAB_SIZE.x + TAB_GAP), 0)
	return Rect2(TAB_ORIGIN + offset, TAB_SIZE)
