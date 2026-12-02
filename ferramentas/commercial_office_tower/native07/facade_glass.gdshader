shader_type spatial;
// Existing closed glass solids: draw the visible outer boundary once.
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled;
uniform float index_of_refraction : hint_range(1.0, 1.8) = 1.5;
uniform float reflection_strength : hint_range(0.0, 3.0) = 1.5;
uniform float neutral_transmission : hint_range(0.0, 1.0) = 0.45;
uniform float roughness_value : hint_range(0.0, 1.0) = 0.035;
uniform bool reflections_enabled = true;
void fragment() {
    vec3 n = normalize(NORMAL);
    vec3 v = normalize(VIEW);
    float ratio = (index_of_refraction - 1.0) / (index_of_refraction + 1.0);
    float f0 = ratio * ratio;
    float f = f0 + (1.0 - f0) * pow(1.0 - clamp(abs(dot(n,v)),0.0,1.0),5.0);
    if (index_of_refraction <= 1.00001) { f = 0.0; }
    f = clamp((2.0*f/(1.0+f))*reflection_strength,0.0,1.0);
    if (!reflections_enabled) { f = 0.0; }
    float transmitted = (1.0-f)*neutral_transmission;
    float alpha = 1.0-transmitted;
    // Mirror-lobe carrier, not a claim that glass is metal. Native BRDF/color
    // processing differs from the web shader: this is a separate approximation.
    ALBEDO = vec3(f/max(alpha,0.000001));
    METALLIC = 1.0;
    SPECULAR = 0.0;
    ROUGHNESS = roughness_value;
    ALPHA = alpha;
}
