shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;
uniform bool contact_enabled = true;
uniform int capsule_count = 0;
uniform vec4 capsule_feet[8];
uniform float capsule_heights[8];
uniform float root_bound = 0.051;
// Presentation only: keep the existing contact geometry and per-tuft palette.
uniform float root_darkening : hint_range(0.0, 0.5) = 0.24;
uniform float tip_warmth : hint_range(0.0, 0.2) = 0.08;
varying float blade_height;

void vertex() {
    // Capture undeformed mesh height so contact cannot shift the color gradient.
    blade_height = clamp(VERTEX.y / 0.90, 0.0, 1.0);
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

void fragment() {
    vec3 srgb = clamp(COLOR.rgb, vec3(0.0), vec3(1.0));
    vec3 linear_color = mix(srgb / 12.92, pow((srgb + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), srgb));
    float height_gradient = smoothstep(0.0, 0.85, blade_height);
    float root_shade = mix(1.0 - root_darkening, 1.0, height_gradient);
    float tip = smoothstep(0.40, 1.0, blade_height) * tip_warmth;
    vec3 foliage_color = clamp(linear_color * root_shade * vec3(1.0 + tip, 1.0 + tip * 0.35, 1.0 - tip), vec3(0.0), vec3(1.0));
    ALBEDO = foliage_color;
    ROUGHNESS = 0.91;
    SPECULAR = 0.18;
    BACKLIGHT = foliage_color * mix(0.12, 0.30, height_gradient);
    if (!FRONT_FACING) { NORMAL = -NORMAL; }
}
