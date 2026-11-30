shader_type spatial;
// Same imported textures and scalar factors; only data-map UV routing is selectable.
render_mode cull_back;
uniform sampler2D coat_color : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D coat_normal : hint_normal, filter_linear_mipmap, repeat_enable;
uniform sampler2D coat_roughness : filter_linear_mipmap, repeat_enable;
uniform vec4 coat_tint : source_color = vec4(1.0);
uniform float coat_roughness_factor = 1.0;
uniform float coat_normal_strength = 0.08;
uniform float coat_specular = 0.5;
uniform bool correct_data_uv = true;
uniform bool unlit_color_control = false;
void fragment() {
    vec2 data_uv = correct_data_uv ? UV2 : UV;
    vec3 color = texture(coat_color, UV).rgb * coat_tint.rgb;
    ALBEDO = unlit_color_control ? vec3(0.0) : color;
    EMISSION = unlit_color_control ? color : vec3(0.0);
    ROUGHNESS = texture(coat_roughness, data_uv).g * coat_roughness_factor;
    METALLIC = 0.0;
    SPECULAR = coat_specular;
    NORMAL_MAP = texture(coat_normal, data_uv).rgb;
    NORMAL_MAP_DEPTH = coat_normal_strength;
    if (unlit_color_control) {
        ROUGHNESS = 1.0;
        SPECULAR = 0.0;
        NORMAL_MAP = vec3(0.5, 0.5, 1.0);
        NORMAL_MAP_DEPTH = 0.0;
    }
}
