shader_type spatial;
render_mode depth_draw_never;

uniform sampler2D scene : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D depth_map : hint_depth_texture, filter_nearest, repeat_disable;
uniform vec2 inner_half_size;
uniform vec2 center;
uniform vec4 water_color : source_color;
uniform bool river = false;
uniform vec4 bridges[3];
uniform float ford_z;
uniform vec2 ford_banks[17];
uniform vec4 impacts[8];
uniform float wind = 0.0;
uniform float rain = 0.0;
uniform float speed = 0.48;
uniform float reflection_strength = 1.0;
uniform float distortion = 1.0;
uniform vec4 river_sun = vec4(0.0, 1.0, 0.0, 0.0);
uniform vec4 river_sun_color : source_color = vec4(1.0, 0.76, 0.55, 1.0);
varying vec2 pos;

void vertex(){
    // Keep the existing waterline above the zero-height banks.
    if(river){ VERTEX.y += 0.045; }
    pos = (MODEL_MATRIX * vec4(VERTEX,1.0)).xz;
}

float clearance(vec2 p, vec4 bounds){
    vec2 d = bounds.zw - abs(p-bounds.xy);
    return min(d.x,d.y);
}

float distance_z(vec2 uv, mat4 inv){
    float d = texture(depth_map,uv).r;
    #if CURRENT_RENDERER == RENDERER_COMPATIBILITY
    d = d*2.0-1.0;
    #endif
    vec4 v = inv * vec4(uv*2.0-1.0,d,1.0);
    return -v.z/v.w;
}

float hash(vec2 p){
    vec3 a = fract(p.xyx*vec3(.1031,.1030,.0973));
    a += dot(a,a.yzx+33.33);
    return fract((a.x+a.y)*a.z);
}

float noise2d(vec2 p){
    vec2 i=floor(p);
    vec2 q=fract(p);
    q=q*q*(3.0-2.0*q);
    return mix(mix(hash(i),hash(i+vec2(1,0)),q.x),
               mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),q.x),q.y);
}

void fragment(){
    float edge = clearance(pos,vec4(center,inner_half_size));
    float away_from_bridge = 1.0;
    float ford = 0.0;
    if(river){
        float row = pos.y - ford_z + 8.0;
        if(row >= 0.0 && row < 16.0){
            ford = smoothstep(0.0,3.0,min(row,16.0-row));
            int k = int(floor(row));
            vec2 banks = mix(ford_banks[k], ford_banks[k+1], fract(row));
            edge -= pos.x < center.x ? banks.x : banks.y;
            if(edge < 0.0){discard;}
        }
        for(int i=0;i<3;i++){
            if(bridges[i].z>0.0){
                float outside = -clearance(pos,bridges[i]);
                if(outside<=0.0){discard;}
                away_from_bridge = min(away_from_bridge,smoothstep(3.0,5.0,outside));
            }
        }
    }else if(edge<0.0){discard;}
    vec2 p = pos-center;
    float t = TIME*speed;
    float z = p.y-t;
    float drift = noise2d(vec2(p.x*.79,z*.46))+0.35*noise2d(vec2(p.x*2.1,z*2.4));
    float warp = 4.5*drift+1.3*sin(p.x*.54+z*.43)+.52*sin(z*.93-p.x*.63);
    float a = 4.6*z+warp+1.8*sin(p.x*1.6+z*.7);
    float b = 12.0*z+2.2*warp+3.7*p.x+sin(z*2.1-p.x*3.0)+t*1.8;
    float c = 2.4*p.x+1.3*p.y-TIME*3.2;
    vec2 slope = vec2(.036*cos(a)+.022*sin(b),.054*sin(a)+.032*cos(b));
    slope += wind*vec2(.075,.04)*cos(c+sin(b*.2));
    float river_ripple = 0.0;
    // Long overlapping swells shade continuously across streamed chunk seams.
    float bank_fade = 0.0;
    if(river){
        float swell_a = dot(p,vec2(.64,1.46))-t*.93 + 1.5*drift;
        float swell_b = dot(p,vec2(-1.15,.73))-t*.57 + .62*sin(swell_a);
        float swell_c = dot(p,vec2(1.85,2.68))-t*1.66 + 1.2*drift;
        float ripple_phase = dot(p,vec2(-3.4,6.8))-t*2.1 + 1.15*sin(swell_b) + .5*cos(swell_c);
        river_ripple = cos(ripple_phase) * (1.0-smoothstep(.45,2.5,fwidth(ripple_phase)));
        bank_fade = smoothstep(.05,.9,edge);
        slope = slope*.72 + bank_fade * (
            vec2(.095,.172)*cos(swell_a)
            + vec2(-.121,.077)*cos(swell_b)
            + vec2(.043,.062)*cos(swell_c)
            + vec2(-.032,.064)*river_ripple
        );
    }
    float wake = 0.0;
    for(int i=0;i<8;i++){
        vec4 f=impacts[i];
        if(f.w>0.0){
            vec2 q=pos-f.xy;
            float r=length(q);
            float phase=r-f.z*1.45;
            float ring=exp(-42.0*phase*phase)*f.w;
            slope+=q/max(.001,r)*ring*.24*sin(phase*24.0);
            wake+=ring*.72;
        }
    }
    vec2 cell=floor(pos*2.0);
    float seed=hash(cell);
    float age=fract(TIME*(1.1+seed)+seed);
    vec2 drop=fract(pos*2.0)-.5+vec2(seed-.5,hash(cell+3.0)-.5)*.24;
    float dist=length(drop)-age*.36;
    float splash=rain*smoothstep(.12,.65,seed)*exp(-1400.0*dist*dist)*(1.0-age);
    slope+=drop/max(.001,length(drop))*splash*.23;
    vec3 n=normalize(mat3(VIEW_MATRIX)*vec3(slope.x,1.0,slope.y));
    NORMAL=n;
    float fresnel=.025+.975*pow(1.0-clamp(dot(n,VIEW),0.0,1.0),5.0);
    float gap=max(0.0,distance_z(SCREEN_UV,INV_PROJECTION_MATRIX)+VERTEX.z);
    float depth=min(river ? 4.0 : 2.0,gap);
    vec2 uv=clamp(SCREEN_UV+distortion*(mat3(VIEW_MATRIX)*vec3(slope.x,0.,slope.y)).xy*.046*min(depth*3.,1.),vec2(.001),vec2(.999));
    if(distance_z(uv,INV_PROJECTION_MATRIX)<-VERTEX.z){uv=SCREEN_UV;}
    vec3 bed=texture(scene,uv).rgb;
    vec3 tint=mix(vec3(.075,.205,.157),water_color.rgb*.62,smoothstep(.1,1.4,depth));
    tint*=0.90+.16*drift+.048*sin(a)+.04*cos(b)+.06*sin(p.x*.6+sin(z*.4));
    // Let the existing bed show through without changing depth for waves or sunlight.
    float shallow_ford = ford * bank_fade * (1.0-smoothstep(.48,.90,depth));
    float optical_depth = depth * (1.0-.60*shallow_ford);
    vec3 color=mix(bed,tint,1.0-exp(-optical_depth*vec3(3.6,2.3,2.0)));
    if(river){
        color *= mix(vec3(.82,.88,.91), vec3(.96,.98,1.0), smoothstep(-.6,.7,river_ripple)*bank_fade);
    }
    vec3 ray=reflect(-VIEW,n);
    // March against opaque depth; keep environment lighting for off-screen misses.
    float prev=0.0;
    float reflected_geometry = 0.0;
    for(int i=1;i<=24;i++){
        float step_len=.04*float(i*i);
        vec3 v=VERTEX+ray*step_len;
        if(v.z>=-.05){break;}
        vec4 clip=PROJECTION_MATRIX*vec4(v,1.0);
        vec2 at=clip.xy/clip.w*.5+.5;
        float border=min(min(at.x,at.y),min(1.-at.x,1.-at.y));
        if(border<=0.){break;}
        float hit_depth=distance_z(at,INV_PROJECTION_MATRIX);
        float diff=-v.z-hit_depth;
        if(prev<0. && diff>=0. && diff<.2+.07*float(i)){
            vec3 hit = PROJECTION_MATRIX[3][3] > 0.5 ? vec3(v.xy,-hit_depth) : v*(hit_depth/-v.z);
            float above = (mat3(INV_VIEW_MATRIX)*(hit-VERTEX)).y;
            reflected_geometry = smoothstep(.015,.12,above)*smoothstep(0.,.055,border);
            float geometry_mix = .16+.72*fresnel;
            if(river){
                geometry_mix = mix(geometry_mix,.57+.33*fresnel,clamp(river_sun.w,0.0,1.0));
            }
            color = mix(color,texture(scene,at).rgb,reflected_geometry*reflection_strength*geometry_mix);
            break;
        }
        prev=diff;
    }
    float patchiness=.5+.24*sin(3.7*z+p.x*5.)+.16*cos(b)+.1*sin(a*3.1);
    patchiness *= .54+.75*noise2d(vec2(p.x,z)*.96);
    float width=.035+(.19+.12*wind)*patchiness;
    if(!river){
        // Let the bank foam widen and narrow with the current and passing ripples.
        float bank_flow = (drift - .675) * .16;
        width *= 1.0 + bank_flow + .06 * min(wake, 1.0);
    }
    float foam=(1.-smoothstep(width*.35,width,edge))*smoothstep(.24,.72,patchiness);
    if(river){
        foam *= .42 + .36*smoothstep(.38,.72,noise2d(vec2(p.x,z)*1.6));
    }
    foam=clamp(foam+wake+splash*.33,0.,1.);
    if(river && river_sun.w>0.0){
        vec3 sun_view = mat3(VIEW_MATRIX)*river_sun.xyz;
        vec3 half_sum = VIEW + sun_view;
        vec3 half_dir = half_sum/max(.001,length(half_sum));
        float alignment = clamp(dot(n,half_dir),0.0,1.0);
        // A broad solar sheen and a tighter crest keep gold between dark waves.
        float sheen = .18*pow(alignment,18.0) + 1.52*pow(alignment,72.0);
        float open_water = (1.0-reflected_geometry)*bank_fade*smoothstep(.025,.45,depth);
        float glare = sheen*river_sun.w*open_water*(1.0-foam)*(1.0-.55*rain);
        EMISSION = river_sun_color.rgb*glare;
    }
    if(river && edge<1.25 && depth<.28){
        // Anchor the shallows to the ground, independent of flow and chunk cuts.
        float reach = mix(.35,1.25,noise2d(pos*vec2(.85,.56)));
        float shore = away_from_bridge * (1.0-smoothstep(.075,.28,depth))
                    * (1.0-smoothstep(0.0,reach,edge));
        color = mix(color,bed,shore*.85);
        // Fade only bank foam, retaining contact and rain at the waterline.
        foam = mix(foam,clamp(wake+splash*.33,0.0,1.0),shore*.75);
    }
    ALBEDO=mix(color,vec3(.72,.82,.77),foam);
    ROUGHNESS=mix(river ? .095+.10*wind : .15+.08*wind,.76,foam);
    SPECULAR=.36;
}
