shader_type spatial;
// Closed solid panes: back-face culling avoids applying a whole-sheet effect twice.
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled;
#include "clear_glass.gdshaderinc"
