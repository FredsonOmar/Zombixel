shader_type spatial;
render_mode world_vertex_coords, cull_disabled, diffuse_burley, specular_schlick_ggx;
#include "res://assets/shaders/foliage_wind.gdshaderinc"
uniform vec3 anchor;
uniform bool is_leaf = false;
uniform sampler2D pigment : source_color, filter_linear_mipmap;
uniform sampler2D relief : hint_normal, filter_linear_mipmap;
uniform sampler2D arm : hint_default_white, filter_linear_mipmap;
uniform vec4 tint : source_color = vec4(1.0);
uniform float base_roughness = 1.0;

void vertex() {
    float h = clamp((VERTEX.y - anchor.y) / 1.65, 0.0, 1.0);
    vec3 pivot = MODEL_MATRIX[3].xyz;
    float flex = smoothstep(0.0, 0.125, length(VERTEX - pivot));
    VERTEX.xz += gust(anchor.xz) * (0.16 * h * h);
    if (is_leaf) {
        float phase = dot(pivot - anchor, vec3(6.7, 8.1, 4.3)) + weather.x * 8.3;
        float flutter = sin(phase) * weather.y * flex * h;
        VERTEX.y += flutter * 0.018;
        NORMAL = normalize(NORMAL + vec3(FLOW.x, 0.0, FLOW.y) * flutter * 0.13);
    }
}

void fragment() {
    vec3 color = tint.rgb;
    float rough = base_roughness;
    if (is_leaf) {
        vec3 packed_maps = texture(arm, UV).rgb;
        color *= texture(pigment, UV).rgb;
        rough *= packed_maps.g;
        AO = mix(1.0, packed_maps.r, 0.65);
        NORMAL_MAP = texture(relief, UV).rgb;
        NORMAL_MAP_DEPTH = 0.68;
        float grazing = 1.0 - clamp(abs(dot(NORMAL, VIEW)), 0.0, 1.0);
        float wet_backlight = 0.20 + 0.06 * grazing * grazing * packed_maps.r;
        BACKLIGHT = color * mix(0.28, wet_backlight, weather.z);
        if (!FRONT_FACING) { NORMAL = -NORMAL; }
    }
    ALBEDO = color * (1.0 - weather.z * 0.15);
    ROUGHNESS = clamp(rough * (1.0 - weather.z * 0.39), 0.27, 1.0);
    SPECULAR = mix(0.22, 0.39, weather.z);
}
