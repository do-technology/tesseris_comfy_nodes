import json
import os
import tempfile
import unittest

import tesseris_comfy_nodes as pkg
from tesseris_comfy_nodes import exr


class SmokeTest(unittest.TestCase):
    def test_import_and_version(self):
        self.assertEqual(pkg.__version__, "0.4.1")

    def test_every_node_declares_comfy_api(self):
        for name, node in pkg.NODE_CLASS_MAPPINGS.items():
            self.assertIn("required", node.INPUT_TYPES(), name)
            self.assertTrue(callable(getattr(node, node.FUNCTION)), name)
            self.assertIn(name, pkg.NODE_DISPLAY_NAME_MAPPINGS)
        self.assertLessEqual(set(pkg.MARKERS) | set(pkg.OUTPUTS), set(pkg.NODE_CLASS_MAPPINGS))
        self.assertTrue(pkg.NODE_CLASS_MAPPINGS["OnCloudRender"].OUTPUT_NODE)


class FrontendTest(unittest.TestCase):
    """REQ-49: the OnCloud menu of the workstation frontend, in the approved order."""

    def source(self):
        folder = os.path.join(os.path.dirname(pkg.__file__), pkg.WEB_DIRECTORY)
        with open(os.path.join(folder, "oncloud.js"), encoding="utf-8") as handle:
            return handle.read()

    def test_menu_order(self):
        import re
        menu = self.source().split("const MENU = [", 1)[1].split("];", 1)[0]
        order = [c for group in re.findall(r"commands: \[([^\]]*)\]", menu) for c in re.findall(r'"oncloud\.(\w+)"', group)]
        self.assertEqual(order, ["changeContext", "sceneBuilder", "openFile", "saveFile", "import", "render", "update",
                                 "submit", "openFolder", "copyPath", "sendToFarm", "savePreset", "support"])

    def test_every_op_the_workstation_host_sends_has_a_handler(self):
        handlers = self.source().split("const HANDLERS = {", 1)[1]
        for op in ("graph.get", "graph.prompt", "graph.load", "nodes.load_versions", "node.add_load_version",
                   "node.set_version", "context.changed", "toast", "workflow.saved"):
            self.assertIn('"%s":' % op, handlers, op)

    def test_every_menu_command_exists_in_both_languages(self):
        import re
        source = self.source()
        keys = re.findall(r'\["oncloud\.\w+", "(\w+)"', source)
        english = source.split("en: {", 1)[1].split("},", 1)[0]
        spanish = source.split("es: {", 1)[1].split("},", 1)[0]
        for key in keys:
            self.assertIn(key + ":", english, key)
            self.assertIn(key + ":", spanish, key)

    def test_open_workfile_behaves_like_nuke(self):
        source = self.source()
        self.assertIn("function markSaved(", source)
        self.assertIn("function saveInPlace(", source)
        self.assertIn('"/oncloud/workfile/save"', source)
        self.assertIn("getWorkflowByPath(", source)
        self.assertIn("updateModified()", source)
        self.assertIn('tool("save_file")', source.split("function saveInPlace(", 1)[1].split("\n}\n", 1)[0])
        self.assertNotIn("storeUserData", source)
        self.assertIn('["save_file_first", "name_mismatch"]', source)
        self.assertIn("data?.detail?.code || data?.code", source)

    def test_save_commands_replace_the_core_ones(self):
        source = self.source()
        commands = source.split("app.registerExtension({", 1)[1].split("menuCommands:", 1)[0]
        self.assertIn("SAVE_COMMANDS", commands)
        block = source.split("const SAVE_COMMANDS = [", 1)[1].split("];", 1)[0]
        for command in ("Comfy.SaveWorkflow", "Comfy.SaveWorkflowAs", "Comfy.RenameWorkflow"):
            self.assertIn('id: "%s"' % command, block, command)
        self.assertNotIn("keybindings", source)

    def test_closed_oncloud_tab_is_forgotten_and_name_is_not_cut(self):
        source = self.source()
        self.assertIn("$onAction(", source)
        self.assertIn('"closeWorkflow"', source)
        self.assertIn(".workflow-tab .workflow-label{max-width:320px}", source)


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
