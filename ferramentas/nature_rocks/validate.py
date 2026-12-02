"""Validate staged nature-rock GLBs and their reimport renders."""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
STAGING = ROOT / "output" / "nature-rocks-01" / "staging"
EXPECTED = ("rock_rounded", "rock_fractured", "rock_slab")


def read_glb(path: Path) -> dict:
    data = path.read_bytes()
    if len(data) < 20 or data[:4] != b"glTF":
        raise ValueError(f"Invalid GLB header: {path}")
    version, declared_length = struct.unpack_from("<II", data, 4)
    if version != 2 or declared_length != len(data):
        raise ValueError(f"Invalid GLB version/length: {path}")
    json_length, chunk_type = struct.unpack_from("<II", data, 12)
    if chunk_type != 0x4E4F534A:
        raise ValueError(f"Missing JSON chunk: {path}")
    document = json.loads(data[20:20 + json_length].decode("utf-8").rstrip(" \0"))
    binary_header = 20 + json_length
    if binary_header + 8 > len(data):
        raise ValueError(f"Missing BIN chunk: {path}")
    binary_length, binary_type = struct.unpack_from("<II", data, binary_header)
    if binary_type != 0x004E4942 or binary_header + 8 + binary_length != len(data):
        raise ValueError(f"Invalid BIN chunk: {path}")
    return document


def main() -> None:
    reports = []
    for asset_id in EXPECTED:
        glb = STAGING / f"{asset_id}.glb"
        png = STAGING / f"{asset_id}_preview.png"
        doc = read_glb(glb)
        meshes = doc.get("meshes", [])
        primitives = [primitive for mesh in meshes for primitive in mesh.get("primitives", [])]
        if len(meshes) != 1 or len(primitives) != 1:
            raise ValueError(f"Unexpected mesh/primitive count: {asset_id}")
        primitive = primitives[0]
        if primitive.get("mode", 4) != 4 or "POSITION" not in primitive.get("attributes", {}):
            raise ValueError(f"Unexpected primitive format: {asset_id}")
        pos = doc["accessors"][primitive["attributes"]["POSITION"]]
        index = doc["accessors"][primitive["indices"]]
        if pos.get("type") != "VEC3" or index.get("type") != "SCALAR" or index["count"] % 3:
            raise ValueError(f"Invalid vertex/index accessors: {asset_id}")
        if len(doc.get("materials", [])) != 1 or not doc.get("buffers"):
            raise ValueError(f"Missing material/buffer: {asset_id}")
        with Image.open(png) as image:
            image.load()
            if image.size != (1000, 1000) or image.mode not in ("RGB", "RGBA"):
                raise ValueError(f"Invalid preview image: {asset_id}")
            extrema = image.convert("RGB").getextrema()
            if any(lo == hi for lo, hi in extrema):
                raise ValueError(f"Blank preview image: {asset_id}")
        dimensions = [round(pos["max"][i] - pos["min"][i], 4) for i in range(3)]
        reports.append({
            "id": asset_id,
            "glb": glb.relative_to(ROOT).as_posix(),
            "sha256": hashlib.sha256(glb.read_bytes()).hexdigest(),
            "bytes": glb.stat().st_size,
            "mesh_count": len(meshes),
            "primitive_count": len(primitives),
            "position_count": pos["count"],
            "triangle_count": index["count"] // 3,
            "accessor_dimensions_xyz": dimensions,
            "material_count": len(doc["materials"]),
            "preview": png.relative_to(ROOT).as_posix(),
            "preview_sha256": hashlib.sha256(png.read_bytes()).hexdigest(),
            "preview_bytes": png.stat().st_size,
        })
    out = ROOT / "output" / "nature-rocks-01" / "validation.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"status": "passed", "assets": reports}, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "assets": reports}, indent=2))


if __name__ == "__main__":
    main()
