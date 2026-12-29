uniform bool contact_enabled = true;
uniform int capsule_count = 0;
uniform vec4 capsule_feet[8];
uniform float capsule_heights[8];
uniform float root_bound = 0.051;

#include "res://assets/shaders/foliage_wind.gdshaderinc"
varying float blade_height;
void vertex() {
#ifdef UNDERSTORY
    VERTEX *= blade_scale;
    float range_to_eye = length(CAMERA_POSITION_WORLD - MODEL_MATRIX[3].xyz);
    VERTEX *= 1.0 - smoothstep(26.0, 36.0, range_to_eye);
    NORMAL = normalize(NORMAL / blade_scale);
#endif
#ifdef UNDERSTORY
    blade_height = max(0.0, VERTEX.y);
#else
    blade_height = clamp(VERTEX.y / 0.90, 0.0, 1.0);
#endif
    bool above_root = VERTEX.y > 0.0;
    vec2 bend = INSTANCE_CUSTOM.rg;
    float angle = length(bend);
    if (contact_enabled && angle > 0.00001 && VERTEX.y > 0.0) {
        vec2 direction = bend / angle;
        float theta = angle * VERTEX.y;
        float displacement = (1.0 - cos(theta)) / angle;
        VERTEX.xz += direction * displacement;
        VERTEX.y = sin(theta) / angle;
        vec3 axis = vec3(direction.y, 0.0, -direction.x);
        NORMAL = normalize(NORMAL * cos(theta) + cross(axis, NORMAL) * sin(theta) + axis * dot(axis, NORMAL) * (1.0 - cos(theta)));
    }
    if (contact_enabled) { VERTEX.y *= 1.0-INSTANCE_CUSTOM.b; }
    // World-space fronts cross patch seams. Apply before the final capsule projection.
    if (above_root && weather.y > 0.0) {
        vec2 p = MODEL_MATRIX[3].xz;
        // Curve the moving front across the wind, continuously over world-space roots.
        vec2 lateral = vec2(FLOW.y, -FLOW.x);
        float offset_along_flow = 1.35 * sin(dot(p, lateral) * 0.34);
        vec2 current = gust(p + FLOW * offset_along_flow)
            + 0.13 * weather.y * sin(dot(p, vec2(5.1, 7.9)) + weather.x * 7.4) * lateral;
        vec3 breeze = vec3(current.x, 0.0, current.y);
        float weight = VERTEX.y * VERTEX.y * (1.0 - smoothstep(0.0, 0.6, angle));
        VERTEX.xz += vec2(dot(MODEL_MATRIX[0].xyz, breeze), dot(MODEL_MATRIX[2].xyz, breeze)) * (0.24 * weight);
    }
    if (contact_enabled && above_root && capsule_count > 0) {
        vec3 root = MODEL_MATRIX[3].xyz;
        float bound = root_bound * max(length(MODEL_MATRIX[0].xyz),length(MODEL_MATRIX[2].xyz));
        float height = length(MODEL_MATRIX[1].xyz)*0.9;
        int nearby = 0;
        int contact_index = 0;
        float bottom = 1e20;
        for (int i=0; i<capsule_count; i++) {
            vec3 foot = capsule_feet[i].xyz;
            if (root.y >= foot.y+capsule_heights[i] || root.y+height <= foot.y) { continue; }
            if (length(root.xz-foot.xz)>capsule_feet[i].w+height+bound) { continue; }
            nearby += 1;
            contact_index = i;
            bottom = min(bottom,foot.y);
        }
        if (nearby > 0) {
            vec3 point = (MODEL_MATRIX * vec4(VERTEX,1.0)).xyz;
            if (nearby > 1) {
                point.y = min(point.y,bottom);
            } else {
                vec3 foot = capsule_feet[contact_index].xyz;
                float radius = capsule_feet[contact_index].w;
                vec2 away = root.xz-foot.xz;
                float distance = length(away);
                vec2 direction = distance > 0.00001 ? away/distance : vec2(0.0);
                float reach = max(0.0,distance-bound);
                vec3 normal = normalize(vec3(direction.x*reach,-radius,direction.y*reach));
                vec3 center = foot+vec3(0.0,radius,0.0);
                float gap = dot(normal,point-center);
                if (gap < radius) { point += normal*(radius-gap); }
            }
            VERTEX = (inverse(MODEL_MATRIX) * vec4(point,1.0)).xyz;
        }
    }
}
