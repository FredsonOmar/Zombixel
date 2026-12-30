shader_type spatial;
render_mode unshaded, depth_draw_never, shadows_disabled;

uniform float amount;
uniform float seconds;
uniform float base_y;
varying float opacity;

void vertex() {
    float phase = MODEL_MATRIX[3].y;
    float h = fract(phase - seconds * 0.75);
    float rank = fract(phase * 131.0);
    opacity = smoothstep(rank, rank + 0.10, amount) * mix(0.32, 0.54, UV.y);
    opacity *= 1.0 - smoothstep(0.72, 1.0, h);
    VERTEX.x -= VERTEX.y * 0.21;
    VERTEX.y += base_y - 6.0 + h * 22.0 - phase;
}

void fragment() {
    ALBEDO = vec3(0.43, 0.71, 0.90);
    // View depth keeps the fade uniform across the orthographic frame.
    float near_fade = smoothstep(1.5, 8.0, -VERTEX.z);
    ALPHA = opacity * mix(0.2, 1.0, near_fade);
}
