"""Batch the generated box GLBs by material and animation pivot.

Original GLBs remain the editable source of truth. This specialized tool rejects
unsupported geometry instead of silently dropping it. Output is deterministic.
"""
import hashlib
import json
import struct
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "assets/3d/mapas/colecao_vila_preview.json"


def read_glb(path):
    raw = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", raw)
    assert (magic, version, length) == (b"glTF", 2, len(raw))
    n, kind = struct.unpack_from("<I4s", raw, 12)
    assert kind == b"JSON"
    doc = json.loads(raw[20:20+n])
    size, kind = struct.unpack_from("<I4s", raw, 20+n)
    assert kind == b"BIN\0"
    return doc, raw[28+n:28+n+size]


# Keep collectible meshes separate from fixed geometry even with shared materials.
LOOT_PREFIXES = {
    "armario_emergencia": ("Medical_case", "Bandage_box", "Supply_crate", "Crate_band", "Crate_label", "Base_case", "Base_latch"),
    "caixa_suprimentos": ("Bottle_", "Medical_carton", "Medical_label", "Cross_", "Food_", "Canvas_"),
}


def optimize(source, destination):
    doc, binary = read_glb(source)
    nodes = doc["nodes"]
    assert doc["scene"] == 0 and doc["scenes"][0]["nodes"] == [0]
    assert set(nodes[0]) <= {"name", "children"}
    assert not any(k in doc for k in ("skins", "textures", "extensions", "extensionsRequired"))
    blob = bytearray(binary)
    views, accessors = doc["bufferViews"], doc["accessors"]

    def read(index):
        a = accessors[index]
        v = views[a["bufferView"]]
        assert "byteStride" not in v and "sparse" not in a
        fmt = {5126: "f", 5123: "H", 5125: "I"}[a["componentType"]]
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
        offset = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return list(struct.iter_unpack("<"+fmt*width, binary[offset:offset+a["count"]*width*struct.calcsize(fmt)]))

    def add(rows, kind, component, fmt, target, bounds=False):
        blob.extend(bytes((-len(blob)) % 4))
        offset = len(blob)
        blob.extend(b"".join(struct.pack("<"+fmt*len(row), *row) for row in rows))
        vi = len(views)
        views.append({"buffer":0,"byteOffset":offset,"byteLength":len(blob)-offset,"target":target})
        a = {"bufferView":vi,"componentType":component,"count":len(rows),"type":kind}
        if bounds:
            a["min"] = [min(c) for c in zip(*rows)]
            a["max"] = [max(c) for c in zip(*rows)]
        accessors.append(a)
        return len(accessors)-1

    animations = doc.get("animations", [])
    pivots = {c["target"]["node"] for anim in animations for c in anim["channels"]}
    assert all(c["target"]["path"] == "rotation" for a in animations for c in a["channels"])
    # Keep non-animated caster forks independently addressable in the runtime rig.
    pivots |= {i for i,n in enumerate(nodes) if n["name"].startswith("ForkPivot_")}
    assert pivots <= set(nodes[0]["children"])
    kept = [{"name":nodes[0]["name"],"children":[]}]
    mapping = {0:0}
    for i in sorted(pivots):
        n = nodes[i]
        assert set(n) <= {"name","children","translation"}
        mapping[i] = len(kept)
        kept[0]["children"].append(len(kept))
        kept.append({"name":n["name"],"translation":n.get("translation",[0,0,0]),"children":[]})
    groups = defaultdict(lambda: ([], [], []))
    count = 0
    for parent in [0,*sorted(pivots)]:
        for child in nodes[parent].get("children", []):
            if child in pivots:
                continue
            n = nodes[child]
            assert set(n) <= {"name","translation","scale","mesh"}
            p, = doc["meshes"][n["mesh"]]["primitives"]
            assert set(p["attributes"]) == {"POSITION","NORMAL"} and p.get("mode",4) == 4
            positions = read(p["attributes"]["POSITION"])
            normals = read(p["attributes"]["NORMAL"])
            indices = read(p["indices"])
            assert len(positions) == len(normals)
            t = n.get("translation",[0,0,0])
            s = n.get("scale",[1,1,1])
            assert all(x > 0 for x in s)
            loot = parent == 0 and n["name"].startswith(LOOT_PREFIXES.get(source.stem, ()))
            vp, vn, ix = groups[parent,p["material"],loot]
            base = len(vp)
            vp.extend(tuple(v[j]*s[j]+t[j] for j in range(3)) for v in positions)
            for normal in normals:
                u = [normal[j]/s[j] for j in range(3)]
                norm = sum(x*x for x in u)**.5
                vn.append(tuple(x/norm for x in u))
            ix.extend((base+i[0],) for i in indices)
            count += 1
    assert count == sum("mesh" in n for n in nodes)
    meshes = []
    for (parent, material, loot), (vp,vn,ix) in sorted(groups.items()):
        pos = add(vp,"VEC3",5126,"f",34962,True)
        nor = add(vn,"VEC3",5126,"f",34962)
        index = add(ix,"SCALAR",5123 if len(vp)<=65535 else 5125,"H" if len(vp)<=65535 else "I",34963)
        name = ("Loot_" if loot else "")+doc["materials"][material]["name"]+"_Batch"
        meshes.append({"name":name,"primitives":[{"attributes":{"POSITION":pos,"NORMAL":nor},"indices":index,"material":material}]})
        kept[mapping[parent]]["children"].append(len(kept))
        kept.append({"name":name,"mesh":len(meshes)-1})
    for a in animations:
        for c in a["channels"]:
            c["target"]["node"] = mapping[c["target"]["node"]]
    doc["nodes"], doc["meshes"] = kept, meshes
    # Remove unused source geometry accessors/views and repack only live bytes.
    used = set()
    for mesh in meshes:
        for p in mesh["primitives"]:
            used.update(p["attributes"].values())
            used.add(p["indices"])
    for a in animations:
        for sampler in a["samplers"]:
            used.update([sampler["input"],sampler["output"]])
    amap, new_a, new_v, packed = {}, [], [], bytearray()
    for old in sorted(used):
        a = dict(accessors[old])
        v = dict(views[a["bufferView"]])
        off = v.get("byteOffset",0)
        packed.extend(bytes((-len(packed))%4))
        v["byteOffset"] = len(packed)
        packed.extend(blob[off:off+v["byteLength"]])
        a["bufferView"] = len(new_v)
        amap[old] = len(new_a)
        new_v.append(v)
        new_a.append(a)
    for mesh in meshes:
        for p in mesh["primitives"]:
            p["attributes"] = {k:amap[v] for k,v in p["attributes"].items()}
            p["indices"] = amap[p["indices"]]
    for a in animations:
        for sampler in a["samplers"]:
            for key in ("input","output"):
                sampler[key] = amap[sampler[key]]
    doc["bufferViews"], doc["accessors"] = new_v,new_a
    doc["buffers"] = [{"byteLength":len(packed)}]
    j = json.dumps(doc,separators=(",",":")).encode()
    j += b" "*((-len(j))%4)
    packed.extend(bytes((-len(packed))%4))
    size = 28+len(j)+len(packed)
    destination.write_bytes(struct.pack("<4sII",b"glTF",2,size)+struct.pack("<I4s",len(j),b"JSON")+j+struct.pack("<I4s",len(packed),b"BIN\0")+packed)
    return count,len(meshes)


def main():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    totals = [0,0]
    for entry in manifest["entries"]:
        src = ROOT / entry["model"].removeprefix("res://")
        assert hashlib.sha256(src.read_bytes()).hexdigest() == entry["sha256"]
        dst = src.with_name(src.stem+"_batched.glb")
        before,after = optimize(src,dst)
        entry["optimized_model"] = "res://"+dst.relative_to(ROOT).as_posix()
        entry["optimized_sha256"] = hashlib.sha256(dst.read_bytes()).hexdigest()
        entry["source_meshes"],entry["optimized_meshes"] = before,after
        totals[0]+=before
        totals[1]+=after
        print(entry["id"],before,"->",after,"bytes",src.stat().st_size,"->",dst.stat().st_size)
    MANIFEST.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
    print("TOTAL",*totals)

if __name__ == "__main__":
    main()
