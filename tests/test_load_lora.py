"""«OnCloud · Load LoRA» (SPEC-2026-12-24-lora-training REQ-39, TC-39): loads the chosen approved version from the
``loras`` model folder only when its sha256 matches, outputs the trigger, and the workstation fills its fields."""

import hashlib
import os
import shutil
import sys
import tempfile
import types
import unittest

import tesseris_comfy_nodes as pkg
from tesseris_comfy_nodes.nodes import OnCloudLoadLoRA


class Engine:
    def __init__(self, folder):
        self.folder, self.loaded = folder, []
        paths = types.ModuleType("folder_paths")
        paths.get_full_path = lambda kind, name: os.path.join(folder, name) if kind == "loras" and os.path.isfile(os.path.join(folder, name)) else None
        engine_nodes = types.ModuleType("nodes")
        owner = self

        class LoraLoaderModelOnly:
            def load_lora_model_only(self, model, lora_name, strength_model):
                owner.loaded.append((model, lora_name, strength_model))
                return ("patched " + model,)

        engine_nodes.LoraLoaderModelOnly = LoraLoaderModelOnly
        self.modules = {"folder_paths": paths, "nodes": engine_nodes}

    def __enter__(self):
        self.saved = {name: sys.modules.get(name) for name in self.modules}
        sys.modules.update(self.modules)
        return self

    def __exit__(self, *exc):
        for name, module in self.saved.items():
            if module is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = module


class LoadLoRA(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder, True)
        with open(os.path.join(self.folder, "cbt3sedan_v003.safetensors"), "wb") as handle:
            handle.write(b"weights")
        self.sha = hashlib.sha256(b"weights").hexdigest()

    def test_the_approved_version_loads_and_outputs_its_trigger(self):
        with Engine(self.folder) as engine:
            model, trigger = OnCloudLoadLoRA().load("model", "cbt3sedan_v003.safetensors", 0.8, sha256=self.sha, trigger="cbt3sedan")
        self.assertEqual((model, trigger), ("patched model", "cbt3sedan"))
        self.assertEqual(engine.loaded, [("model", "cbt3sedan_v003.safetensors", 0.8)])

    def test_another_file_under_the_name_is_refused(self):
        with Engine(self.folder):
            with self.assertRaises(ValueError):
                OnCloudLoadLoRA().load("model", "cbt3sedan_v003.safetensors", 1.0, sha256="b" * 64, trigger="cbt3sedan")

    def test_no_choice_a_path_or_a_missing_file_is_refused(self):
        with Engine(self.folder):
            for name in ("", "../cbt3sedan_v003.safetensors", "missing.safetensors", "model.ckpt"):
                with self.assertRaises(ValueError):
                    OnCloudLoadLoRA().load("model", name, 1.0, sha256=self.sha)
            with self.assertRaises(ValueError):
                OnCloudLoadLoRA().load("model", "cbt3sedan_v003.safetensors", 1.0, sha256="")

    def test_the_node_is_registered_and_the_panel_fills_it(self):
        self.assertIs(pkg.NODE_CLASS_MAPPINGS["OnCloudLoadLoRA"], OnCloudLoadLoRA)
        self.assertEqual(pkg.NODE_DISPLAY_NAME_MAPPINGS["OnCloudLoadLoRA"], "OnCloud · Load LoRA")
        self.assertEqual(OnCloudLoadLoRA.RETURN_TYPES, ("MODEL", "STRING"))
        with open(os.path.join(os.path.dirname(pkg.__file__), "web", "oncloud.js"), encoding="utf-8") as handle:
            source = handle.read()
        self.assertIn('oncloud("loras")', source)
        self.assertIn('"OnCloudLoadLoRA"', source)
        self.assertIn("serialize: false", source.split("async function decorateLoRA", 1)[1].split("\n}\n", 1)[0])
        self.assertIn("Array.isArray(data?.loras)", source)
        self.assertIn("savedLabel(widgets)", source)


if __name__ == "__main__":
    unittest.main()
