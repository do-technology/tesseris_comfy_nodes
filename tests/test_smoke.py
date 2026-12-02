import json
import os
import tempfile
import unittest

import tesseris_comfy_nodes as pkg
from tesseris_comfy_nodes import exr


class SmokeTest(unittest.TestCase):
    def test_import_and_version(self):
        self.assertEqual(pkg.__version__, "0.1.0")

    def test_every_node_declares_comfy_api(self):
        for name, node in pkg.NODE_CLASS_MAPPINGS.items():
            self.assertIn("required", node.INPUT_TYPES(), name)
            self.assertTrue(callable(getattr(node, node.FUNCTION)), name)
            self.assertIn(name, pkg.NODE_DISPLAY_NAME_MAPPINGS)
        self.assertLessEqual(set(pkg.MARKERS) | set(pkg.OUTPUTS), set(pkg.NODE_CLASS_MAPPINGS))
        self.assertTrue(pkg.NODE_CLASS_MAPPINGS["OnCloudRender"].OUTPUT_NODE)


class SequenceTest(unittest.TestCase):
    def folder(self, names):
        root = tempfile.mkdtemp()
        for name in names:
            open(os.path.join(root, name), "w").close()
        return root

    def test_any_padding_and_gaps_keep_studio_numbers(self):
        root = self.folder(["p.0001001.exr", "p.0001003.exr", "p.0001002.exr", ".p.0001004.exr.partial.exr", "notes.txt"])
        frames = exr.sequence(root)
        self.assertEqual([n for n, _ in frames], [1001, 1002, 1003])
        self.assertEqual([n for n, _ in exr.sequence(root, 1002, 1)], [1002])

    def test_mixed_sequences_refused(self):
        with self.assertRaises(ValueError):
            exr.sequence(self.folder(["beauty.1001.exr", "depth.1001.exr"]))

    def test_duplicate_frame_number_refused(self):
        root = self.folder(["p.1001.exr", "p.01001.exr"])
        with self.assertRaises(ValueError):
            exr.sequence(root)

    def test_empty_or_missing_folder_refused(self):
        with self.assertRaises(ValueError):
            exr.sequence(self.folder([]))
        with self.assertRaises(ValueError):
            exr.sequence("/nonexistent/oncloud")

    def test_job_root_confines_folders(self):
        root = self.folder([])
        inside = os.path.join(root, "in")
        os.makedirs(inside)
        open(os.path.join(inside, "p.1001.exr"), "w").close()
        os.environ["TESSERIS_COMFY_JOB_ROOT"] = root
        try:
            self.assertEqual(len(exr.sequence(inside)), 1)
            with self.assertRaises(ValueError):
                exr.sequence(self.folder(["p.1001.exr"]))
            with self.assertRaises(ValueError):
                exr.confined(os.path.join(root, "..", "elsewhere"))
        finally:
            del os.environ["TESSERIS_COMFY_JOB_ROOT"]

    def test_frame_list(self):
        self.assertEqual(exr.frame_list(None, 1001, 3), [1001, 1002, 1003])
        self.assertEqual(exr.frame_list([5, 9], 0, 2), [5, 9])
        with self.assertRaises(ValueError):
            exr.frame_list([1, 2], 0, 3)
        with self.assertRaises(ValueError):
            exr.frame_list([1, 1], 0, 2)

    def test_target_and_attributes(self):
        self.assertEqual(exr.target("/d", "v", 1001, 7), "/d/v.0001001.exr")
        attrs = exr.attributes(json.dumps({"aiClass": "assistive", "oncloud:aiModel": "sam3", "aiSeed": 7}))
        self.assertEqual(attrs, {"oncloud:aiClass": "assistive", "oncloud:aiModel": "sam3", "oncloud:aiSeed": "7"})
        with self.assertRaises(ValueError):
            exr.attributes("[1]")


if __name__ == "__main__":
    unittest.main()
