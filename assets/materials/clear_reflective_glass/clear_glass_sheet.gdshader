shader_type spatial;
// One zero-thickness sheet only. Do not use this on closed double-faced solids.
render_mode blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
#include "clear_glass.gdshaderinc"
