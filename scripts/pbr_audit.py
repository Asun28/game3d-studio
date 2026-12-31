#!/usr/bin/env python3
"""Inventory core material bindings in one local glTF 2.0 JSON file. Never open resources."""
import json
import math
from pathlib import Path
import sys

LIMIT = 8 * 1024 * 1024
CHANNELS = {
    "baseColorTexture": "sRGB RGB, linear alpha",
    "emissiveTexture": "sRGB RGB",
    "metallicRoughnessTexture": "linear G roughness, B metallic",
    "normalTexture": "linear RGB tangent XYZ",
    "occlusionTexture": "linear R",
}


class Invalid(ValueError):
    """Only fixed, non-asset text may be reported."""


def check(ok, message):
    if not ok:
        raise Invalid(message)


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "Duplicate JSON field")
    return obj


def number(value):
    check(type(value) in (int, float) and math.isfinite(value), "Expected finite number")
    return value


def unit(value):
    check(0 <= number(value) <= 1, "Factor outside [0,1]")
    return value


def index(value, size):
    check(0 <= number(value) < size and int(value) == value, "Invalid index")
    return int(value)


def obj(value):
    check(isinstance(value, dict), "Expected object")
    return value


def rows(value):
    check(isinstance(value, list) and all(isinstance(row, dict) for row in value), "Expected object array")
    return value


def audit(doc):
    check(obj(obj(doc).get("asset")).get("version") == "2.0", "Expected glTF 2.0")
    materials, textures, images, accessors, meshes = [
        rows(doc.get(key, [])) for key in ("materials", "textures", "images", "accessors", "meshes")]
    check(len(materials) <= 4096, "Material inventory limit exceeded")
    views = rows(doc.get("bufferViews", []))
    report, roles, unresolved = [], {}, set()
    bad_uv = set()
    checked_images = set()

    for i, material in enumerate(materials):
        extensions = obj(material.get("extensions", {}))
        unlit = "KHR_materials_unlit" in extensions
        if unlit:
            obj(extensions["KHR_materials_unlit"])
        pbr = obj(material.get("pbrMetallicRoughness", {}))
        maps = {}
        entry = dict(index=i, unlit=unlit, primitives=0, maps=maps)
        report.append(entry)
        if not unlit:
            factors = ("metallicFactor", "roughnessFactor")
            entry.update({key: unit(pbr.get(key, 1.0)) for key in factors})
            entry["defaulted"] = [key for key in factors if key not in pbr]

        for slot in CHANNELS:
            source = pbr if slot in ("baseColorTexture", "metallicRoughnessTexture") else material
            if slot not in source or (unlit and slot != "baseColorTexture"):
                continue
            info = obj(source[slot])
            tid = index(info.get("index"), len(textures))
            tex = textures[tid]
            ext = obj(tex.get("extensions", {}))
            sources = [tex] if "source" in tex else []
            for key in ("KHR_texture_basisu", "EXT_texture_webp", "MSFT_texture_dds", "EXT_texture_avif"):
                if key in ext:
                    sources.append(obj(ext[key]))
            check(sources or ext, "Texture has no image source")
            if not sources:
                unresolved.add(tid)
            ids = sorted({index(item.get("source"), len(images)) for item in sources})
            for image in ids:
                if image not in checked_images:
                    item = images[image]
                    uri = item.get("uri")
                    check(("uri" in item) != ("bufferView" in item), "Expected one image source")
                    if "uri" in item:
                        check(isinstance(uri, str) and uri.strip(), "Invalid image URI")
                    else:
                        index(item["bufferView"], len(views))
                        check(isinstance(item.get("mimeType"), str) and item["mimeType"].strip(),
                              "Missing embedded image MIME type")
                    checked_images.add(image)
                role = "colour" if slot in ("baseColorTexture", "emissiveTexture") else "data"
                roles.setdefault(image, set()).add(role)
            uv = index(info.get("texCoord", 0), 2**32)
            transform = obj(obj(info.get("extensions", {})).get("KHR_texture_transform", {}))
            uv = index(transform.get("texCoord", uv), 2**32)
            maps[slot] = dict(texture=tid, images=ids, texCoord=uv)
            if slot == "normalTexture":
                maps[slot]["scale"] = number(info.get("scale", 1.0))
            if slot == "occlusionTexture":
                maps[slot]["strength"] = unit(info.get("strength", 1.0))

    missing, examples, implicit = 0, [], 0
    for mi, mesh in enumerate(meshes):
        primitives = rows(mesh.get("primitives"))
        check(primitives, "Mesh has no primitives")
        for pi, primitive in enumerate(primitives):
            attrs = obj(primitive.get("attributes"))
            if "material" not in primitive:
                implicit += 1
                continue
            entry = report[index(primitive["material"], len(report))]
            entry["primitives"] += 1
            for uv in sorted({binding["texCoord"] for binding in entry["maps"].values()}):
                key = f"TEXCOORD_{uv}"
                if key in attrs:
                    ai = index(attrs[key], len(accessors))
                    acc = accessors[ai]
                    component = acc.get("componentType")
                    uv_ok = (component == 5126 and acc.get("normalized", False) is False or
                             component in (5121, 5123) and acc.get("normalized") is True)
                    if acc.get("type") != "VEC2" or not uv_ok:
                        bad_uv.add(ai)
                else:
                    missing += 1
                    if len(examples) < 24:
                        examples.append(dict(mesh=mi, primitive=pi, material=entry["index"], texCoord=uv))

    mixed = sorted(i for i, uses in roles.items() if len(uses) > 1)
    return dict(status="REVIEW" if missing or mixed or unresolved or bad_uv else "INVENTORY",
                materials=report, default_material_primitives=implicit, channels=CHANNELS,
                mixed_colour_data_images=mixed, unresolved_textures=sorted(unresolved),
                review_uv_accessors=sorted(bad_uv),
                missing_uv_count=missing, missing_uv_examples=examples,
                scope="Core mesh bindings before instancing. Assume unlit and texture transform support. "
                      "No pixel, resource, shader, reflection, visual quality or release verdict.")


def read(path):
    check(path.suffix.lower() == ".gltf" and not path.is_symlink() and path.is_file(),
          "Supply a local regular .gltf JSON file")
    with path.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    check(len(data) <= LIMIT, "Input exceeds 8 MiB")
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique,
                      parse_float=lambda text: number(float(text)), parse_constant=number)


def main(args):
    if len(args) != 1:
        print("Usage: pbr_audit.py model.gltf", file=sys.stderr)
        return 2
    try:
        result = audit(read(Path(args[0])))
    except (ValueError, OSError, RecursionError, OverflowError) as exc:
        print(json.dumps(dict(status="INVALID", error=str(exc) if isinstance(exc, Invalid)
                              else "Unreadable or malformed input")), file=sys.stderr)
        return 2
    print(json.dumps(result, allow_nan=False, indent=2))
    return int(result["status"] == "REVIEW")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
