shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
#define UNDERSTORY
uniform sampler2D pigment : source_color, filter_linear_mipmap;
uniform sampler2D relief : hint_normal, filter_linear_mipmap;
uniform sampler2D arm : hint_default_white, filter_linear_mipmap;
uniform vec3 blade_scale = vec3(1.0);
#include "res://assets/shaders/grass_blades.gdshaderinc"

void fragment() {
    vec4 tissue = texture(pigment, UV);
    vec3 maps = texture(arm, UV).rgb;
    ALPHA = tissue.a;
    ALPHA_SCISSOR_THRESHOLD = 0.49;
    ALBEDO = tissue.rgb * mix(0.64, 1.12, smoothstep(0.0, 0.54, blade_height)) * (1.0 - 0.18 * weather.z);
    NORMAL_MAP = texture(relief, UV).rgb;
    NORMAL_MAP_DEPTH = 0.66;
    ROUGHNESS = max(0.31, maps.g * (1.0 - 0.39 * weather.z));
    AO = maps.r;
    SPECULAR = 0.21 + 0.16 * weather.z;
    BACKLIGHT = ALBEDO * 0.33;
    if (!FRONT_FACING) { NORMAL = -NORMAL; }
    NORMAL = normalize(mix(NORMAL, VIEW_MATRIX[1].xyz, 0.28));
}
