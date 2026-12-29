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
    opacity = smoothstep(rank, rank + 0.10, amount) * 0.48;
    opacity *= 1.0 - smoothstep(0.72, 1.0, h);
    VERTEX.x -= VERTEX.y * 0.21;
    VERTEX.y += base_y - 6.0 + h * 22.0 - phase;
}

void fragment() {
    ALBEDO = vec3(0.64, 0.79, 0.90);
    ALPHA = opacity;
}
