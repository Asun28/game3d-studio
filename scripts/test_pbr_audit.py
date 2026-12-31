"""Synthetic glTF metadata controls. Run with python3 -B scripts/test_pbr_audit.py."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pbr_audit as pbr


def model():
    return dict(asset={"version": "2.0"}, accessors=[dict(type="VEC2", componentType=5126)],
                images=[{"uri": "https://private.invalid/image"}, {"uri": "../private.png"}],
                textures=[{"source": 0}, {"source": 1}],
                materials=[dict(name="private", pbrMetallicRoughness=dict(
                    baseColorTexture={"index": 0}, metallicRoughnessTexture={"index": 1},
                    metallicFactor=0), occlusionTexture={"index": 1}, normalTexture={"index": 1, "scale": 0.7})],
                meshes=[{"primitives": [{"material": 0, "attributes": {"TEXCOORD_0": 0}}]}])


class MaterialAudit(unittest.TestCase):
    def run_file(self, data, expected):
        with TemporaryDirectory() as directory:
            target = Path(directory) / "private.gltf"
            target.write_bytes(data if isinstance(data, bytes) else json.dumps(data).encode())
            out, err = io.StringIO(), io.StringIO()
            original = Path.open

            def open_input(path, mode):
                self.assertEqual((path, mode), (target, "rb"))
                return original(path, mode)

            with patch.object(Path, "open", open_input), patch("socket.socket", side_effect=AssertionError), \
                    redirect_stdout(out), redirect_stderr(err):
                status = pbr.main([str(target)])
            self.assertEqual(status, expected, err.getvalue())
            text = out.getvalue() + err.getvalue()
            self.assertNotIn("private", text)
            self.assertNotIn(directory, text)
            return json.loads(text)

    def test_maps_defaults_and_implicit_material(self):
        doc = model()
        doc["materials"].append({})
        doc["meshes"][0]["primitives"].append({"attributes": {}})
        result = self.run_file(doc, 0)
        self.assertEqual(result["status"], "INVENTORY")
        self.assertEqual(result["default_material_primitives"], 1)
        material, unused = result["materials"]
        self.assertEqual([material["primitives"], unused["primitives"]], [1, 0])
        self.assertEqual(material["metallicFactor"], 0)
        self.assertEqual(material["defaulted"], ["roughnessFactor"])
        self.assertEqual([unused["metallicFactor"], unused["roughnessFactor"]], [1, 1])
        self.assertEqual(material["roughnessFactor"], 1)
        self.assertEqual(material["maps"]["occlusionTexture"]["strength"], 1)
        self.assertEqual(material["maps"]["normalTexture"]["scale"], 0.7)
        self.assertIn("G roughness, B metallic", result["channels"]["metallicRoughnessTexture"])

    def test_shared_image_and_transform_uv(self):
        doc = model()
        doc["textures"].append({"source": 0})
        info = doc["materials"][0]["normalTexture"]
        info.update(index=2, extensions={"KHR_texture_transform": {"texCoord": 1}})
        result = self.run_file(doc, 1)
        self.assertEqual(result["mixed_colour_data_images"], [0])
        self.assertEqual(result["missing_uv_count"], 1)
        self.assertEqual(result["missing_uv_examples"], [dict(mesh=0, primitive=0, material=0, texCoord=1)])

    def test_unlit_and_extension_sources(self):
        doc = model()
        doc["materials"][0]["extensions"] = {"KHR_materials_unlit": {}}
        doc["textures"][0] = {"extensions": {"KHR_texture_basisu": {"source": 0}}}
        result = self.run_file(doc, 0)
        self.assertEqual(list(result["materials"][0]["maps"]), ["baseColorTexture"])
        doc["textures"][0] = {"extensions": {"private": {}}}
        self.assertEqual(self.run_file(doc, 1)["unresolved_textures"], [0])
        self.assertEqual(self.run_file({"asset": {"version": "2.0"}}, 0)["materials"], [])

    def test_missing_or_ambiguous_image(self):
        for image in ({}, {"uri": ""}, {"uri": "a", "bufferView": 0},
                      {"bufferView": 4, "mimeType": "image/png"}, {"bufferView": 0}):
            doc = model()
            doc["bufferViews"] = [{}]
            doc["images"][0] = image
            self.run_file(doc, 2)

    def test_uv_accessor_shape_and_normalization(self):
        doc = model()
        for uv in ({"type": "SCALAR", "componentType": 5126}, {"type": "VEC2", "componentType": 5123}, {}):
            doc["accessors"] = [uv]
            self.assertEqual(self.run_file(doc, 1)["review_uv_accessors"], [0])
        doc["accessors"] = [dict(type="VEC2", componentType=5123, normalized=True)]
        doc["bufferViews"] = [{}]
        doc["images"][0] = {"bufferView": 0, "mimeType": "image/png"}
        self.assertEqual(self.run_file(doc, 0)["review_uv_accessors"], [])

    def test_invalid(self):
        for data in (b'{"private":', b'{"private":1,"private":2}', b'{"private":NaN}',
                     b'{"asset":{"version":"2.0"},"private":1e999}', b'\xff',
                     {"asset": {"version": "1.0"}}, {"asset": {"version": "2.0"}, "materials": [None]}):
            self.run_file(data, 2)
        for target, key, value in (("materials", "normalTexture", {"index": True}),
                                   ("materials", "extensions", {"KHR_materials_unlit": False}),
                                   ("materials", "pbrMetallicRoughness", {"metallicFactor": 2}),
                                   ("textures", "source", -1), ("textures", "source", 2)):
            doc = model()
            doc[target][0][key] = value
            self.run_file(doc, 2)


if __name__ == "__main__":
    unittest.main()
