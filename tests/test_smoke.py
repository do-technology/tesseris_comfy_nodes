import json
import os
import tempfile
import unittest

import tesseris_comfy_nodes as pkg
from tesseris_comfy_nodes import exr


class SmokeTest(unittest.TestCase):
    def test_import_and_version(self):
        self.assertEqual(pkg.__version__, "0.6.0")

    def test_every_node_declares_comfy_api(self):
        for name, node in pkg.NODE_CLASS_MAPPINGS.items():
            self.assertIn("required", node.INPUT_TYPES(), name)
            self.assertTrue(callable(getattr(node, node.FUNCTION)), name)
            self.assertIn(name, pkg.NODE_DISPLAY_NAME_MAPPINGS)
        self.assertLessEqual(set(pkg.MARKERS) | set(pkg.OUTPUTS), set(pkg.NODE_CLASS_MAPPINGS))
        self.assertTrue(pkg.NODE_CLASS_MAPPINGS["OnCloudRender"].OUTPUT_NODE)


class PanelTest(unittest.TestCase):
    """Owner design of 2026-12-24 (artifact 4t1vvujJa4U88aQSm9WFnL v3): tools icon, folding sections."""

    def source(self):
        folder = os.path.join(os.path.dirname(pkg.__file__), pkg.WEB_DIRECTORY)
        with open(os.path.join(folder, "oncloud.js"), encoding="utf-8") as handle:
            return handle.read()

    def body(self, signature):
        return self.source().split(signature, 1)[1].split("\n}\n", 1)[0]

    def test_the_context_keeps_one_tools_icon_instead_of_the_buttons(self):
        panel = self.body("function renderPanel(")
        self.assertIn("toolsIcon()", panel)
        self.assertIn("detailsIcon()", panel)
        for gone in ('t("openFolder")', 't("copyPath")', 't("browser")'):
            self.assertNotIn(gone, panel)

    def test_the_tools_menu_is_the_oncloud_menu_and_opens_on_hover_or_click(self):
        import re
        source = self.source()
        groups = source.split("const TOOL_GROUPS = [", 1)[1].split("];", 1)[0]
        menu = source.split("const MENU = [", 1)[1].split("];", 1)[0]
        self.assertEqual(re.findall(r'"(\w+)"', groups), re.findall(r'"oncloud\.(\w+)"', menu))
        self.assertIn("TOOL_GROUPS.map(", self.body("function openTools("))
        icon = self.body("function toolsIcon(")
        for event in ('"mouseenter"', '"mouseleave"', "onclick"):
            self.assertIn(event, icon)
        self.assertIn('"aria-haspopup", "menu"', icon)
        self.assertIn('event.key === "Escape"', self.source())

    def test_sections_start_folded_and_remember_what_was_opened(self):
        source = self.source()
        self.assertIn('const SECTIONS = ["imported", "version", "farm", "presets"];', source)
        self.assertIn('localStorage.getItem(FOLDS)', source)
        section = self.body("function section(")
        self.assertIn('"aria-expanded"', section)
        self.assertIn("folds[key]", section)

    def test_sections_read_their_own_routes(self):
        source = self.source()
        for route in ('oncloud("loads", { entries })', 'oncloud("batches")', 'oncloud("presets")'):
            self.assertIn(route, source)

    def test_imports_follow_updates_and_new_loads(self):
        handlers = self.source().split("const HANDLERS = {", 1)[1]
        self.assertIn("refreshLoadsSoon()", handlers.split('"node.set_version"', 1)[1].split('"node.focus"', 1)[0])
        self.assertIn("refreshLoadsSoon()", handlers.split('"node.add_load_version"', 1)[1].split('"node.set_version"', 1)[0])

    def test_new_texts_exist_in_both_languages(self):
        source = self.source()
        english = source.split("en: {", 1)[1].split("\n  },", 1)[0]
        spanish = source.split("es: {", 1)[1].split("\n  },", 1)[0]
        for key in ("tools", "imported", "updateAll", "latest", "available", "toUpdate", "allLatest", "farm",
                    "openBatch", "approved", "drafts", "openVersions", "workFolder", "entityType"):
            self.assertIn(key + ":", english, key)
            self.assertIn(key + ":", spanish, key)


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

    def body(self, signature):
        return self.source().split(signature, 1)[1].split("\n}\n", 1)[0]

    def test_open_workfile_behaves_like_nuke(self):
        source = self.source()
        self.assertIn("function markSaved(", source)
        self.assertIn("updateModified()", self.body("function markSaved("))
        self.assertIn('"/oncloud/workfile/save"', self.body("async function saveInPlace("))
        self.assertNotIn("storeUserData", source)

    def test_refusals_follow_the_host_code_and_never_open_save_file_for_a_background_tab(self):
        save = self.body("async function saveInPlace(")
        self.assertIn("data?.detail?.code || data?.code", save)
        self.assertIn('code === "save_file_first" && workflows()?.isActive(wf)', save)
        self.assertIn('toast("error", message)', save)
        self.assertIn('["save_file_first", "name_mismatch"]', self.source())
        hooks = self.body("function markSaved(")
        self.assertIn("throw new Error(result.message)", hooks)
        self.assertNotIn('throw new Error(t("useSaveFile"))', hooks)

    def test_failed_or_foreign_load_is_not_adopted(self):
        load = self.body("async function loadWorkfile(")
        self.assertIn("if (loaded === false) return { loaded: false, name, reason: \"failed\" };", load)
        self.assertIn("wf.filename !== name", load)
        self.assertLess(load.index("wf.filename !== name"), load.index("markSaved(wf, backup ? workflow : state)"))

    def test_saved_marks_only_the_tab_that_holds_the_workfile(self):
        target = self.body("function savedTarget(")
        self.assertIn("named?.oncloud", target)
        self.assertIn("active.activeState.id === workflow.id", target)
        self.assertNotIn("return store.activeWorkflow", target)

    def test_open_tab_with_unsaved_edits_is_never_reloaded(self):
        load = self.body("async function loadWorkfile(")
        refuse = 'if (existing?.isModified) return { loaded: false, name, reason: "unsaved" };'
        self.assertIn(refuse, load)
        self.assertLess(load.index(refuse), load.index("await app.loadGraphData("))
        self.assertIn("if (wf.isModified) return false;", self.body("async function forget("))

    def test_old_open_tab_changes_only_after_a_successful_load(self):
        load = self.body("async function loadWorkfile(")
        loaded = load.index("await app.loadGraphData(")
        self.assertNotIn("forget(", load)
        self.assertNotIn("closeWorkflow", load[:loaded].split("!store.isOpen(existing) && !existing.isLoaded", 1)[0])
        self.assertLess(loaded, load.index("if (copy) {"))
        self.assertLess(load.index("if (loaded === false)"), load.index("if (copy) {"))
        self.assertIn('if (loaded === false) return { loaded: false, name, reason: "failed" };', load)

    def test_load_time_decoration_is_not_an_edit(self):
        self.assertIn("watchRender(node)", self.body("function currentState("))
        self.assertIn("JSON.stringify(withCanvasSizes(state, wf.activeState))", self.body("function markSaved("))
        sizes = self.body("function withCanvasSizes(")
        self.assertIn('node.type === "OnCloudRender"', sizes)
        self.assertIn("size: sizes.get(", sizes)
        adopt = self.body("async function adopt(")
        self.assertLess(adopt.index("currentState(wf)"), adopt.index("markSaved(wf, workflow)"))

    def test_unsaved_edits_survive_a_page_reload(self):
        source = self.source()
        self.assertIn('api.addEventListener("graphChanged", remember)', source)
        self.assertIn("localStorage.setItem(RECOVERY + wf.filename", self.body("function remember("))
        load = self.body("async function loadWorkfile(")
        self.assertIn("app.loadGraphData(backup || workflow, true, true, name || null)", load)
        self.assertIn("markSaved(wf, backup ? workflow : state)", load)
        self.assertIn("forgetRecovery(wf.filename)", self.body("function markSaved("))
        self.assertIn("forgetRecovery(args[0].filename)", self.body("function watchStore("))
        self.assertIn("forgetRecovery(wf.filename)", self.body("async function workfileSaved("))

    def test_draft_restored_tab_keeps_its_edits(self):
        load = self.body("async function loadWorkfile(")
        self.assertLess(load.index("restored.has(existing)"), load.index("existing?.isModified"))
        adopt = self.body("async function adopt(")
        self.assertIn("markSaved(wf, workflow)", adopt)
        self.assertNotIn("loadGraphData(workflow", adopt)
        self.assertIn("existing.isTemporary || existing.isModified", load)
        self.assertIn("restored.add(wf)", self.body("async function tabsRestored("))

    def test_save_commands_wrap_the_core_ones(self):
        source = self.source()
        wrap = self.body("function wrapSaveCommands(")
        for command in ("Comfy.SaveWorkflow", "Comfy.SaveWorkflowAs", "Comfy.RenameWorkflow"):
            self.assertIn('wrapCommand("%s"' % command, wrap, command)
        self.assertIn("core()", wrap)
        self.assertIn('startsWith("workflows/")', source)
        self.assertNotIn("keybindings", source)

    def test_store_hooks_keep_oncloud_tabs_out_of_userdata(self):
        source = self.source()
        hook = self.body("function watchStore(")
        self.assertIn("$onAction(", hook)
        self.assertIn('"closeWorkflow"', hook)
        self.assertIn('"syncWorkflows"', hook)
        self.assertIn('"loadWorkflows"', hook)
        self.assertIn("syncDepth++ === 0", hook)
        self.assertIn("--syncDepth === 0", hook)
        self.assertIn("after(release)", hook)
        self.assertIn("onError(release)", hook)
        hold = self.body("function holdOnCloudTabs(")
        self.assertIn("wf.oncloud", hold)
        self.assertNotIn("isTemporary", hold)
        self.assertIn("syncDepth ? -1", self.body("function markSaved("))
        hooks = self.body("function markSaved(")
        self.assertIn("wf.rename = async function", hooks)
        self.assertIn("wf.delete = async function", hooks)
        self.assertIn(".workflow-tab .workflow-label{max-width:320px}", source)

    def test_autosave_does_not_retry_a_refused_save(self):
        self.assertIn("this.oncloudRefusal && autosaving()", self.body("function markSaved("))

    def test_host_commands_wait_for_tab_restore(self):
        serve = self.body("async function serve(")
        self.assertIn("await tabsRestored();", serve)
        self.assertIn("store.tabsRestored", self.body("async function tabsRestored("))
        self.assertNotIn("Comfy.Workflow.Persist", self.source())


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
