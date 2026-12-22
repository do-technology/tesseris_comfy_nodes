import importlib.util
import json
import os
import re
import tempfile
import unittest
from unittest import mock

import tesseris_comfy_nodes as pkg
from tesseris_comfy_nodes import exr, nodes

TORCH = importlib.util.find_spec("torch") is not None and importlib.util.find_spec("numpy") is not None
PACKAGE = os.path.dirname(pkg.__file__)
WIDGETS = ["directory", "name", "first_frame", "channels", "pixel_type", "padding", "attributes", "description", "each_run",
           "version", "colorspace"]
HIDDEN = {"directory": "", "name": "out", "first_frame": 1001, "padding": 4, "attributes": "{}"}
VISIBLE = ["channels", "pixel_type", "each_run", "colorspace"]
ADVANCED = ["description", "version"]


def widget_inputs(node):
    """Return the (name, spec) pairs of a node's inputs in declaration order, required first, as the frontend reads them."""
    types = node.INPUT_TYPES()
    return list(types["required"].items()) + list(types.get("optional", {}).items())


def widget_names(node):
    """Return the names of the inputs that become widgets (combos and primitives), in ``widgets_values`` order."""
    return [name for name, spec in widget_inputs(node) if isinstance(spec[0], list) or spec[0] in ("STRING", "INT", "FLOAT")]


def options(node, name):
    """Return the options dict of one input, empty when the input declares none."""
    spec = dict(widget_inputs(node))[name]
    return spec[1] if len(spec) > 1 else {}


class RenderInputsTest(unittest.TestCase):
    """The OnCloud · Render redesign keeps every stored widget value in place while OnCloud fills the hidden ones."""

    def test_widget_order_matches_saved_workfiles(self):
        self.assertEqual(widget_names(nodes.OnCloudRender), WIDGETS)

    def test_hidden_inputs_keep_their_defaults(self):
        for name, default in HIDDEN.items():
            self.assertIs(options(nodes.OnCloudRender, name).get("hidden"), True, name)
            self.assertEqual(options(nodes.OnCloudRender, name).get("default"), default, name)

    def test_visible_and_more_inputs(self):
        for name in VISIBLE:
            self.assertFalse(options(nodes.OnCloudRender, name).get("hidden"), name)
            self.assertFalse(options(nodes.OnCloudRender, name).get("advanced"), name)
        for name in ADVANCED:
            self.assertIs(options(nodes.OnCloudRender, name).get("advanced"), True, name)
            self.assertFalse(options(nodes.OnCloudRender, name).get("hidden"), name)
        inputs = dict(widget_inputs(nodes.OnCloudRender))
        self.assertEqual(inputs["channels"][0], list(exr.CHANNELS))
        self.assertEqual(inputs["pixel_type"][0], ["half", "float"])
        self.assertEqual(inputs["each_run"][0], ["new pack", "overwrite"])
        self.assertEqual(inputs["colorspace"][0], "STRING")
        self.assertEqual(options(nodes.OnCloudRender, "colorspace")["default"], "ACEScg")
        self.assertEqual(options(nodes.OnCloudRender, "description")["default"], "comfy")
        self.assertEqual(options(nodes.OnCloudRender, "version")["default"], "")

    def test_description_is_the_subtitle(self):
        self.assertIn("pack", nodes.OnCloudRender.DESCRIPTION)

    def test_save_exr_sequence_is_unchanged(self):
        types = nodes.OnCloudSaveEXRSequence.INPUT_TYPES()
        self.assertEqual(list(types["required"]), ["directory", "name", "first_frame", "channels", "pixel_type", "padding"])
        self.assertEqual(list(types["optional"]), ["images", "mask", "frames"])
        for name in types["required"]:
            self.assertFalse(options(nodes.OnCloudSaveEXRSequence, name).get("hidden"), name)
            self.assertFalse(options(nodes.OnCloudSaveEXRSequence, name).get("advanced"), name)


@unittest.skipUnless(TORCH, "needs torch and numpy (run with the engine python)")
class DepthIsFloatTest(unittest.TestCase):
    def written_types(self, channels, pixel_type):
        import torch

        calls = []
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(exr, "write", lambda path, pixels, ch, pt, attrs, names=(): calls.append(pt)):
                nodes.OnCloudRender().render(folder, "m", 1001, channels, pixel_type, 4, mask=torch.full((1, 4, 6), 0.5))
        return calls

    def test_depth_is_always_written_as_float(self):
        self.assertEqual(self.written_types("z", "half"), ["float"])

    def test_other_contents_keep_the_precision(self):
        self.assertEqual(self.written_types("a", "half"), ["half"])


class LocalesTest(unittest.TestCase):
    """English by default with a Spanish translation, served by ComfyUI from ``locales/<lang>/nodeDefs.json``."""

    def load(self, lang):
        with open(os.path.join(PACKAGE, "locales", lang, "nodeDefs.json"), encoding="utf-8") as handle:
            return json.load(handle)["OnCloudRender"]

    def test_both_languages_name_every_visible_and_more_input(self):
        for lang in ("en", "es"):
            node = self.load(lang)
            self.assertTrue(node["display_name"], lang)
            self.assertTrue(node["description"], lang)
            for name in VISIBLE + ADVANCED:
                self.assertTrue(node["inputs"][name]["name"], (lang, name))
                self.assertTrue(node["inputs"][name]["tooltip"], (lang, name))

    def test_labels(self):
        spanish = self.load("es")["inputs"]
        self.assertEqual({name: spanish[name]["name"] for name in VISIBLE + ADVANCED},
                         {"each_run": "Cada Run", "channels": "Contenido", "pixel_type": "Precisión", "colorspace": "Espacio de color",
                          "version": "Versión", "description": "Descripción"})
        english = self.load("en")
        self.assertEqual({name: english["inputs"][name]["name"] for name in VISIBLE + ADVANCED},
                         {"each_run": "Each Run", "channels": "Contents", "pixel_type": "Precision", "colorspace": "Colour space",
                          "version": "Version", "description": "Description"})
        self.assertEqual(english["display_name"], pkg.NODE_DISPLAY_NAME_MAPPINGS["OnCloudRender"])
        self.assertEqual(english["description"], nodes.OnCloudRender.DESCRIPTION)


class HelpTest(unittest.TestCase):
    """The «?» help ComfyUI loads from ``/extensions/tesseris_comfy_nodes/docs/OnCloudRender.md`` and ``.../es.md``."""

    def test_four_steps_in_both_languages(self):
        web = os.path.join(PACKAGE, pkg.WEB_DIRECTORY, "docs")
        for path in (os.path.join(web, "OnCloudRender.md"), os.path.join(web, "OnCloudRender", "es.md")):
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
            self.assertEqual(re.findall(r"^(\d)\. ", text, re.M), ["1", "2", "3", "4"], path)


class RenderPageTest(unittest.TestCase):
    """What ``web/oncloud.js`` draws on the Render node: labels, the colour space list and the destination line."""

    def source(self):
        with open(os.path.join(PACKAGE, pkg.WEB_DIRECTORY, "oncloud.js"), encoding="utf-8") as handle:
            return handle.read()

    def languages(self):
        source = self.source()
        return source.split("en: {", 1)[1].split("},", 1)[0], source.split("es: {", 1)[1].split("},", 1)[0]

    def test_every_stored_value_has_a_label_in_both_languages(self):
        source = self.source()
        english, spanish = self.languages()
        for table, values in (("CONTENTS", list(exr.CHANNELS)), ("PRECISION", ["half", "float"])):
            body = source.split("const %s = {" % table, 1)[1].split("};", 1)[0]
            for value in values:
                key = re.search(r'\b%s: "(\w+)"' % value, body).group(1)
                self.assertIn(key + ":", english, key)
                self.assertIn(key + ":", spanish, key)
        for key in ("more", "newDestination", "overwrites", "noDestination"):
            self.assertIn(key + ":", english, key)
            self.assertIn(key + ":", spanish, key)
        for text in ('more: "Más"', 'colour: "Color"', 'colourAlpha: "Color + alfa"', 'depth: "Profundidad"', 'alphaOnly: "Solo alfa"'):
            self.assertIn(text, spanish)
        for text in ('more: "More"', 'colour: "Colour"', 'colourAlpha: "Colour + alpha"', 'depth: "Depth"', 'alphaOnly: "Alpha only"'):
            self.assertIn(text, english)

    def test_colour_spaces_come_from_oncloud_with_a_fallback(self):
        source = self.source()
        self.assertIn('oncloud("colorspaces")', source)
        self.assertIn('"ACEScg"', source.split("const COLORSPACES = [", 1)[1].split("];", 1)[0])
        self.assertIn("beforeRegisterNodeDef", source)

    def test_depth_forces_float_and_the_destination_line(self):
        source = self.source()
        self.assertRegex(source, r'=== "z"[^;]*"float"')
        self.assertIn('"oncloud_destination"', source)
        self.assertIn("serialize: false", source)
        self.assertIn("getOptionLabel", source)
        self.assertIn("toggleAdvanced", source)

    def test_more_inputs_fold_on_the_canvas_only(self):
        source = self.source()
        self.assertIn('["description", "version"]', source)
        self.assertIn("w.advanced = true", source)
        self.assertNotIn(".hidden =", source)
        layout = source.split("node.getLayoutWidgets = function", 1)[1].split("\n  };", 1)[0]
        self.assertIn("LiteGraph.vueNodesMode", layout)
        self.assertIn("this.showAdvanced", layout)

    def test_loading_never_changes_stored_values_or_shrinks_below_the_artist(self):
        source = self.source()
        decorate = source.split("function decorateRender(node) {", 1)[1].split("\n}\n", 1)[0]
        self.assertNotIn("depthIsFloat();", decorate)
        self.assertNotIn("onChange(precision", decorate)
        refit = source.split("function refit(node, change) {", 1)[1].split("\n}\n", 1)[0]
        self.assertIn("Math.max(node.size[1], fit)", refit)

    def test_refresh_node_definitions_redecorates(self):
        extension = self.source().split("app.registerExtension({", 1)[1]
        hook = extension.split("refreshComboInNodes()", 1)[1].split("\n  },", 1)[0]
        self.assertIn("decorateRender", hook)


class WorkfileNameTest(unittest.TestCase):
    """The page shows the opened or saved workfile name, never «Unsaved Workflow»."""

    def handlers(self):
        with open(os.path.join(PACKAGE, pkg.WEB_DIRECTORY, "oncloud.js"), encoding="utf-8") as handle:
            return handle.read().split("const HANDLERS = {", 1)[1]

    def test_graph_load_passes_the_name(self):
        self.assertIn('"graph.load": async ({ workflow, name }) => loadWorkfile(workflow, name)', self.handlers())
        with open(os.path.join(PACKAGE, pkg.WEB_DIRECTORY, "oncloud.js"), encoding="utf-8") as handle:
            load = handle.read().split("async function loadWorkfile(", 1)[1].split("\n}\n", 1)[0]
        self.assertIn("app.loadGraphData(backup || workflow, true, true, name || null)", load)

    def test_workflow_saved_renames_and_marks_saved(self):
        self.assertIn('"workflow.saved": async ({ name, workflow }) => workfileSaved(name, workflow)', self.handlers())
        with open(os.path.join(PACKAGE, pkg.WEB_DIRECTORY, "oncloud.js"), encoding="utf-8") as handle:
            saved = handle.read().split("async function workfileSaved(", 1)[1].split("\n}\n", 1)[0]
        self.assertIn("renameWorkflow", saved)
        self.assertIn("workflowPath(name)", saved)
        self.assertIn("markSaved(wf, state)", saved)
        self.assertIn("workflow || currentState(wf)", saved)


if __name__ == "__main__":
    unittest.main()
