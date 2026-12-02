"""Fetch unmodified, official CC0 PBR originals; no procedural substitutions.
Run manually: python ferramentas/fetch_residential_materials.py
Validation only (offline): python ferramentas/fetch_residential_materials.py --verify
Never execute as part of gameplay regressions. Requires Pillow, no paid APIs.
"""
from __future__ import annotations
import argparse
import concurrent.futures
import hashlib
import io
import json
import re
from pathlib import Path
import time
import urllib.request
from urllib.parse import urlparse
from PIL import Image, ImageStat, ImageChops

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "assets/residential_quality/textures"
MANIFEST = DEST.parent / "PROVENANCE.json"
UA = {"User-Agent": "Mozilla/5.0 (compatible; ResidentialMaterialAcquisition/1.0)"}
LIMIT = 100_000_000
# Physical dimensions from Poly Haven API, which reports millimetres.
ASSETS = ["white_plaster_02", "roof_slates_02", "wood_planks", "concrete_floor_worn_001", "asphalt_03", "grass_path_2", "brick_wall_006", "rust_coarse_01", "gravel", "bark_brown_02"]
MATERIALS = {
    "siding": "white_plaster_02", "trim": "white_plaster_02",
    "roof": "roof_slates_02", "wood": "wood_planks",
    "foundation": "concrete_floor_worn_001", "concrete": "concrete_floor_worn_001",
    "asphalt": "asphalt_03", "soil": "grass_path_2",
    "glass": None, "metal": None, "brick": "brick_wall_006",
    "rust": "rust_coarse_01", "gravel": "gravel", "bark": "bark_brown_02",
}
OFFICIAL_HOSTS = {"api.polyhaven.com", "polyhaven.com", "dl.polyhaven.org"}


def fetch(url: str) -> bytes:
    if urlparse(url).hostname not in OFFICIAL_HOSTS:
        raise ValueError(f"Not an approved official source: {url}")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as response:
                if urlparse(response.url).hostname not in OFFICIAL_HOSTS:
                    raise ValueError(f"Unofficial redirect: {response.url}")
                data = response.read(LIMIT + 1)
                if len(data) > LIMIT:
                    raise ValueError("Response exceeds budget")
                return data
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("Unreachable")


def inspect(data: bytes, role: str) -> dict:
    with Image.open(io.BytesIO(data)) as image:
        image.load()  # Decode every byte, not just magic/header.
        if image.format not in ("JPEG", "PNG") or min(image.size) < 1024 or max(image.size) > 2048:
            raise ValueError(f"Unexpected source resolution/format: {image.size} {image.format}")
        if role in ("diffuse", "normal_opengl") and image.mode != "RGB":
            raise ValueError(f"Expected RGB for {role}, got {image.mode}")
        stats = ImageStat.Stat(image)
        if max(stats.stddev) < 0.75:
            raise ValueError(f"Flat/placeholder map rejected: {role}")
        rgb = image.convert("RGB")
        means = ImageStat.Stat(rgb).mean
        if role == "roughness":
            channels = rgb.split()
            if max(ImageChops.difference(channels[0], channels[1]).getextrema()[1], ImageChops.difference(channels[0], channels[2]).getextrema()[1]) > 1:
                raise ValueError("Roughness must be scalar grayscale, not a packed ORM/ARM map")
        if role == "normal_opengl" and not (100 < means[0] < 155 and 100 < means[1] < 155 and means[2] > 170):
            raise ValueError(f"Invalid tangent normal distribution: {means}")
        extrema = image.getextrema()
        return {"decoded_format": image.format, "decoded_mode": image.mode, "width": image.width, "height": image.height,
                "channel_means": [round(x, 4) for x in stats.mean], "channel_stddev": [round(x, 4) for x in stats.stddev],
                "extrema": extrema, "runtime_channel": "R (linear)" if role == "roughness" else ("RGB tangent-space +Y, linear" if role == "normal_opengl" else "RGB sRGB")}


def acquire(asset_id: str, catalog: dict) -> dict:
    metadata = catalog[asset_id]
    files_url = f"https://api.polyhaven.com/files/{asset_id}"
    files = json.loads(fetch(files_url))
    maps = {}
    for api_key, role in (("Diffuse", "diffuse"), ("nor_gl", "normal_opengl"), ("Rough", "roughness")):
        source = files[api_key]["1k"]["jpg"]
        url = source["url"]
        filename = Path(urlparse(url).path).name
        # No archives are acquired/extracted; filenames are reduced to basenames.
        target = DEST / asset_id / filename
        data = target.read_bytes() if target.exists() else fetch(url)
        if len(data) != source["size"] or hashlib.md5(data).hexdigest() != source["md5"]:
            raise ValueError(f"Official integrity mismatch: {filename}")
        decoded = inspect(data, role)
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_suffix(".download")
            temporary.write_bytes(data)
            temporary.replace(target)
        maps[role] = {"path": target.relative_to(ROOT).as_posix(), "url": url, "bytes": len(data),
                      "sha256": hashlib.sha256(data).hexdigest(), "official_md5": source["md5"], **decoded}
    dimensions = metadata.get("dimensions")
    return {"asset_id": asset_id, "provider": "Poly Haven", "asset_page": f"https://polyhaven.com/a/{asset_id}",
            "files_api": files_url, "authors": metadata.get("authors", {}), "license": "CC0-1.0",
            "license_url": "https://polyhaven.com/license", "source_dimensions_mm": dimensions,
            "source_dimensions_m": [round(x / 1000, 6) for x in dimensions] if dimensions else None,
            "scale_status": "provider_reported_not_independently_measured" if dimensions else "assumed",
            "maps": maps}


def color_derivative(asset: dict, filename: str, target_linear: list[float], contrast: float) -> dict:
    """Documented scan-based albedo calibration, not synthesis; originals retained."""
    source = asset["maps"]["diffuse"]
    image = Image.open(ROOT / source["path"]).convert("RGB")
    to_linear = lambda x: x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    to_srgb = lambda x: 12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055
    linear_means = []
    channels = []
    for channel, target in zip(image.split(), target_linear):
        histogram = channel.histogram()
        mean = sum(to_linear(i / 255) * count for i, count in enumerate(histogram)) / (image.width * image.height)
        linear_means.append(mean)
        lut = [round(255 * to_srgb(min(1.0, max(0.0, target + contrast * (to_linear(i / 255) - mean))))) for i in range(256)]
        channels.append(channel.point(lut))
    path = DEST / asset["asset_id"] / filename
    Image.merge("RGB", channels).save(path, optimize=True)
    data = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "role": "diffuse", "license": "CC0-1.0",
            "derived_from": source["path"], "source_sha256": source["sha256"],
            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "transformation": "sRGB decode; per-channel target_linear + contrast * (source_linear - measured_channel_mean_linear); clamp [0,1]; sRGB encode; 8-bit PNG",
            "target_linear": target_linear, "contrast": contrast, "measured_source_mean_linear": linear_means,
            **inspect(data, "diffuse")}


def factory_roles() -> dict[str, str]:
    """Classify by actual preload array slots used by _surface, never filename heuristics."""
    text = (ROOT / "codigo/mundo/residencial/residential_materials.gd").read_text(encoding="utf-8")
    groups = re.findall(r'"[a-z]+": \[\s*preload\("([^"]+)"\),\s*preload\("([^"]+)"\),\s*preload\("([^"]+)"\)', text)
    if not groups:
        raise ValueError("No factory material-map bindings found")
    roles = {}
    for group in groups:
        for path, role in zip(group, ("diffuse", "normal_opengl", "roughness")):
            path = path.removeprefix("res://")
            if path in roles and roles[path] != role:
                raise ValueError(f"Conflicting factory map channels: {path}")
            roles[path] = role
    return roles


def verify() -> None:
    doc = json.loads(MANIFEST.read_text(encoding="utf-8"))
    total = 0
    maps_count = 0
    for asset in doc["assets"]:
        for role, record in asset["maps"].items():
            data = (ROOT / record["path"]).read_bytes()
            assert len(data) == record["bytes"]
            assert hashlib.sha256(data).hexdigest() == record["sha256"]
            assert hashlib.md5(data).hexdigest() == record["official_md5"]
            assert inspect(data, role)["decoded_mode"] == record["decoded_mode"]
            total += len(data)
            maps_count += 1
    for record in doc.get("color_derivatives", []):
        data = (ROOT / record["path"]).read_bytes()
        assert len(data) == record["bytes"]
        assert hashlib.sha256(data).hexdigest() == record["sha256"]
        inspect(data, "diffuse")
        total += len(data)
        maps_count += 1
    assert total <= LIMIT
    assert set(doc["material_sources"]) == set(MATERIALS)
    assert total == doc["total_map_bytes"]
    roles = factory_roles()
    assert roles == doc["factory_texture_roles"]
    for path, role in roles.items():
        preset = (ROOT / (path + ".import")).read_text(encoding="utf-8")
        assert "mipmaps/generate=true" in preset
        assert f"compress/normal_map={1 if role == 'normal_opengl' else 2}" in preset
        assert "process/normal_map_invert_y=false" in preset
        assert f"roughness/mode={2 if role == 'roughness' else 1}" in preset
    print(json.dumps({"status": "verified", "maps": maps_count, "sets": len(doc["assets"]), "total_map_bytes": total, "budget_bytes": LIMIT, "keys": list(doc["material_sources"])}, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        verify()
        return
    catalog = json.loads(fetch("https://api.polyhaven.com/assets?t=textures"))
    license_data = fetch("https://polyhaven.com/license")
    if b"CC0" not in license_data:
        raise ValueError("Official license page no longer confirms CC0")
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        assets = list(pool.map(lambda a: acquire(a, catalog), ASSETS))
    by_id = {a["asset_id"]: a for a in assets}
    derivatives = [color_derivative(by_id["white_plaster_02"], "white_plaster_02_paint_calibrated_1k.png", [0.72, 0.72, 0.72], 0.24),
                   color_derivative(by_id["concrete_floor_worn_001"], "concrete_floor_worn_001_pale_calibrated_1k.png", [0.47, 0.465, 0.45], 0.85)]
    total = sum(m["bytes"] for a in assets for m in a["maps"].values()) + sum(m["bytes"] for m in derivatives)
    if total > LIMIT:
        raise ValueError(f"Map budget exceeded: {total}")
    doc = {"schema_version": 1, "license": "CC0-1.0", "license_url": "https://polyhaven.com/license",
           "license_page_sha256_at_acquisition": hashlib.sha256(license_data).hexdigest(),
           "acquired_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "catalog_api": "https://api.polyhaven.com/assets?t=textures", "total_map_bytes": total,
           "budget_bytes": LIMIT, "originals_unmodified": True, "archives_extracted": False,
           "normal_convention": "OpenGL tangent space, +Y; sourced nor_gl, no green inversion",
           "material_sources": MATERIALS,
           "factory_texture_roles": factory_roles(),
           "texture_import_policy": {"classification": "actual factory preload slot: albedo / OpenGL normal / R roughness", "mipmaps": True, "normal_green_inverted": False, "filter": "linear_with_mipmaps_anisotropic", "roughness_filter_channel": "R", "roughness_src_normal": "corresponding factory normal map"},
           "usage_notes": ["Glass and clean metal are analytical StandardMaterial3D surfaces, not scanned textures.",
                           "Siding/trim use white plaster microtexture only: actual board relief belongs to geometry.",
                           "Roof is weathered flat slate, tinted dark muted brown; not an asphalt-shingle scan.",
                           "World triplanar scale is in metres assuming 1 Godot unit = 1 metre; provider scan widths rounded in factory.",
                           "No procedural texture generator, displacement or fabricated scan data."],
           "assets": assets, "color_derivatives": derivatives}
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    verify()


if __name__ == "__main__":
    main()
