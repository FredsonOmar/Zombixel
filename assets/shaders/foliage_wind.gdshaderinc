// X = simulation time, Y = wind, Z = surface water.
uniform vec3 weather = vec3(0.0);
const vec2 FLOW = vec2(-0.509915, 0.860225);
vec2 gust(vec2 root) {
    float phase = dot(root, FLOW) * 0.47 - weather.x * 2.6;
    float crosswind = dot(root, vec2(FLOW.y, -FLOW.x)) * 0.79;
    float wave = sin(phase) * 0.32 + sin(phase * 0.37 + crosswind) * 0.21;
    return FLOW * weather.y * (0.62 + wave);
}
