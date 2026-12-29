shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
// Presentation only: keep the existing contact geometry and per-tuft palette.
uniform float root_darkening : hint_range(0.0, 0.5) = 0.24;
uniform float tip_warmth : hint_range(0.0, 0.2) = 0.08;
#include "res://assets/shaders/grass_blades.gdshaderinc"

void fragment() {
    vec3 srgb = clamp(COLOR.rgb, vec3(0.0), vec3(1.0));
    vec3 linear_color = mix(srgb / 12.92, pow((srgb + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), srgb));
    float height_gradient = smoothstep(0.0, 0.85, blade_height);
    float root_shade = mix(1.0 - root_darkening, 1.0, height_gradient);
    float tip = smoothstep(0.40, 1.0, blade_height) * tip_warmth;
    vec3 foliage_color = clamp(linear_color * root_shade * vec3(1.0 + tip, 1.0 + tip * 0.35, 1.0 - tip), vec3(0.0), vec3(1.0));
    ALBEDO = foliage_color * (1.0 - 0.18 * weather.z);
    ROUGHNESS = 0.91 - 0.33 * weather.z;
    SPECULAR = 0.18 + 0.16 * weather.z;
    BACKLIGHT = ALBEDO * mix(0.12, 0.30, height_gradient);
    if (!FRONT_FACING) { NORMAL = -NORMAL; }
}
