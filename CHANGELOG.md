# Changelog

All notable changes to this project will be documented in this file.

Each `Added` / `Changed` / `Removed` section may carry a `Tech` subsection with
developer-facing notes. Those notes can be filtered out to produce an end-user view.


## [Unreleased]


## [0.6.0] - 2026-12-25

### Added
- «OnCloud · Load LoRA» (PLAN-2026-12-24-lora-training P3, REQ-39): applies an approved OnCloud LoRA of the project to
  the diffusion model at a strength and outputs its trigger. On the workstation the node shows a list of the approved
  LoRAs visible in the project (newest version of each, with the count of older ones).

#### Tech
- `OnCloudLoadLoRA` (`OnCloud/models`): inputs `model`, `lora` (file name in the `loras` model folder), `strength`, and
  `sha256`, `trigger`, `lora_id`, `version` filled by the panel from `GET /oncloud/loras`; refuses a file whose sha256 is
  not the chosen version's, then delegates to the engine's `LoraLoaderModelOnly`. Outputs `MODEL`, `STRING`.


## [0.5.0] - 2026-12-24

### Changed

- The OnCloud panel keeps the context at the top and replaces its buttons with one tools icon next to Details. Hovering
  or clicking it opens every OnCloud menu item, in the menu's order, beside the panel; a click keeps it open until an
  item, another click or Esc. Clicking the project · shot · task line still opens Change Context.
- Below the context the panel has four sections that start folded, each with a one-line summary: Imported, Version,
  Farm and Presets. Click a title to open or close it; the panel remembers what was left open.

### Added

- Imported lists every OnCloud · Load version node of the graph as latest or with the newer version available; the
  button opens the Updater and clicking a row selects the node.
- Farm shows the batches sent from ComfyUI in the project with how many shots ended, and opens the batch in the portal.
- Presets shows the presets available for the task and your drafts.
- Details (the (i) button) shows the whole context: project, entity, frames, task, status, work folder and file.

#### Tech

- Needs `tesseris_comfy` 0.8.0 (`POST /oncloud/loads` with the page's Load version nodes, `GET /oncloud/batches`);
  presets come from `GET /oncloud/presets` (entity type of the task, newest of each family). A newer answer always
  wins over an older one.
- The tools menu opens and closes without rebuilding the panel, so a click with the menu open is not lost; it follows
  the panel when it scrolls and opens on the other side when there is no room. Arrow keys move through it, Esc closes
  it and returns focus; a rebuild keeps the focused control.
- Section state is stored per browser in `localStorage` (`oncloud.panel.open`). Imported refreshes after Import,
  Update (`node.add_load_version`, `node.set_version`) and a graph load; Farm refreshes every minute while open.
- Owner design of 2026-12-24 (artifact 4t1vvujJa4U88aQSm9WFnL v3), PLAN-2026-12-01-comfyui-oncloud-ai-passes P8.


## [0.4.1] - 2026-12-22

### Changed

- The open OnCloud workfile behaves like in Nuke: the tab and the window title show its name, and the tab dot and the
  title `*` appear only when there are changes since the last save.
- Ctrl+S, File › Save and the tab's Save save the open workfile in place. When OnCloud asks for Save File first, OnCloud
  Save File opens instead; any other refusal shows OnCloud's message. Save As opens OnCloud Save File for a new version,
  and Rename points to it. Subgraph blueprint tabs keep ComfyUI's own Save and Save As.
- Saving a workfile that is not the active tab (the Save in the question before closing it) never opens Save File: it
  shows OnCloud's message and the tab stays open with its changes.
- Opening a workfile that has an OnCloud · Render node never shows it as changed, also when it was saved by an older
  version, by someone else, or with «More» open: the node size the page adjusts on opening is not an edit.
- The tab shows longer workfile names before cutting them (320 px instead of 150 px).
- Closing and opening the same workfile again no longer opens a second tab with « (2)». When the workfile is already
  open with unsaved changes, it is not opened again: that tab stays with its changes and OnCloud says so.
- Unsaved changes survive reloading the page (F5): the workfile comes back with the changes and shows the dot and `*`
  until it is saved.

#### Tech

- `markSaved(wf, state)` makes the workflow persisted for the frontend (`size` = length of the JSON, kept in
  `oncloudSize`; `content` and `originalContent` = the JSON), sets the change tracker's `initialState` to a copy of
  `state` and calls `updateModified()`, so `isModified` reflects edits since `state`. It flags the workflow `oncloud`
  and gives it instance overrides: `save()` calls `saveInPlace` and rejects with the real error (so the dirty-close
  dialog's Save aborts the close instead of losing edits), `rename()` shows «Use OnCloud Save File for a new version»
  and changes nothing, `delete()` does nothing (ComfyUI's delete then only closes the tab).
- Every baseline capture first decorates the root graph's OnCloud · Render nodes synchronously (`watchRender`, which is
  idempotent), so the load-time refit is already in the captured state. `markSaved` also copies the canvas size of each
  OnCloud · Render node into a baseline that comes from disk (`withCanvasSizes`), because that refit (the only
  serialized change decoration makes) would otherwise differ from a file written by an older page. A size change of
  that node is therefore never shown as unsaved.
- `saveInPlace(wf)` runs `prepareForSave()`, POSTs `{name, workflow}` to `/oncloud/workfile/save` (name = the workflow
  filename without `.json`) and calls `markSaved` on 200. A 409 whose `detail.code` or `code` is `save_file_first`
  opens `tool/save_file`, but only for the active tab; `name_mismatch`, `workfile_failed` and any other error show the
  host's message. A refused save is remembered, and with ComfyUI autosave on (the host pins it off) `save()` rejects at
  once instead of POSTing again.
- `graph.load {workflow, name}`:
  - a tab named `name` with unsaved changes: answers `{loaded: false, name, reason: "unsaved"}` before loading anything;
  - a non-OnCloud tab of that name that ComfyUI restored after a reload (temporary, or with a draft that differs from its
    file): it is adopted without replacing its graph, `workflow` becomes the saved baseline, so the dot shows when the
    restored graph differs from the file;
  - otherwise it loads (the page's recovery copy of the workfile when there is one) and changes no other tab until
    `loadGraphData` did not return `false` and the active tab is the workfile (or ComfyUI's « (n)» copy of it, which
    then replaces the old unmodified tab and takes its name). Then it marks the canvas saved, or `workflow` when a
    recovery copy was loaded. Any failure answers `{loaded: false, name, reason: "failed"}`.
- `workflow.saved {name, workflow?}` marks only the tab that holds the workfile: the OnCloud tab already named `name`;
  otherwise the active workflow tab when its graph id equals `workflow.id`, or, without `workflow`, a temporary
  non-OnCloud active tab. That tab is renamed locally to `workflows/<name>.json` when needed and `workflow` (or the
  current state) is marked saved. When no tab matches it answers `{saved: false}`.
- The core `Comfy.SaveWorkflow`, `Comfy.SaveWorkflowAs` and `Comfy.RenameWorkflow` commands are wrapped in place
  (their labels, icons and keybindings stay); tabs outside `workflows/` run the core function. No keybinding is added.
- A `$onAction` hook on the workflow store sets `size = -1` on an OnCloud workflow before `closeWorkflow` (the store
  drops it). During `syncWorkflows` and `loadWorkflows` every workflow flagged `oncloud` has `size = -1`; a depth counter
  restores the saved sizes when the last running sync ends, also on error. The Workflows sidebar refresh therefore skips
  them like temporary tabs and never replaces one with a userdata copy of the same name.
- ComfyUI does not restore a draft of a persisted workflow that has no userdata file, so the page keeps its own
  recovery copy: on `graphChanged` the active modified OnCloud workflow is written to `localStorage`
  (`oncloud.recovery.<name>`). It is removed when the workfile is saved, renamed or closed.
- The host command loop starts after ComfyUI has restored its tabs (`workflowStore.tabsRestored`, at most 10 s), so a
  `graph.load` the host sends on the first poll after a page reload is not covered by ComfyUI's own restore. The tabs
  present at that moment are the ones `graph.load` may adopt.
- ComfyUI's store `renameWorkflow` still moves the draft and the bookmark to the requested path after the instance
  `rename()` refuses, so a sidebar rename of an OnCloud tab can leave its ComfyUI draft under the other name.
- A style rule `.workflow-tab .workflow-label{max-width:320px}` widens the tab label.
- ComfyUI's own paths that write workflows to userdata are not changed for other tabs (for example the app builder's
  Save As).


## [0.4.0] - 2026-12-22

### Changed

- OnCloud · Render shows only what an artist chooses: Contents (Colour, Colour + alpha, Depth, Alpha only), Precision
  (Half, Float), Each Run and Colour space. OnCloud fills the folder, file name, first frame, padding and attributes
  itself, so they are no longer shown on the node.
- Choosing Depth on the node switches Precision to Float, and Depth is always written as Float.
- Colour space is a list of the studio's colour spaces (ACEScg by default) instead of free text.
- Version and Description moved under «More» on the node.
- A line at the bottom of OnCloud · Render shows where the next Run lands: the pack, whether it is new or overwrites,
  and the version.
- The node has a one-line description and a «?» help with four steps, in English and Spanish.
- The ComfyUI tab shows the name of the workfile that was opened or saved, never «Unsaved Workflow».

#### Tech

- `OnCloudRender.INPUT_TYPES` keeps every input name and its order, so `widgets_values` of saved workfiles and the
  runner's by-name values stay valid: `directory`, `name`, `first_frame`, `padding` and `attributes` carry
  `{"hidden": True}`; `description` and `version` carry `{"advanced": True}`; `colorspace` stays a free `STRING` in
  Python. `OnCloudSaveEXRSequence` keeps its previous inputs unchanged.
- `render()` writes `z` as float whatever `pixel_type` says.
- `locales/en|es/nodeDefs.json` give the display name, description and input labels and tooltips; the help is
  `web/docs/OnCloudRender.md` and `web/docs/OnCloudRender/es.md`.
- `web/oncloud.js` turns `colorspace` into a combo in `beforeRegisterNodeDef`, filled from `GET /oncloud/colorspaces`
  (`{"colorspaces": [...], "default": "ACEScg"}`) with a static fallback list when the request fails; a stored value
  missing from the list is kept. Contents and Precision labels use the combo `getOptionLabel`, so the stored values
  stay `rgb`/`rgba`/`z`/`a` and `half`/`float`.
- Version and Description carry `advanced`. In frontend 1.59.6 that already hides them in Nodes 2.0, in the side panel
  and in the classic canvas drawing, but the classic canvas layout (`getLayoutWidgets`) still reserves their rows. The
  page filters them out of that layout while «More» is closed, only when Nodes 2.0 is off; it never sets `hidden`, so
  Nodes 2.0's "Show advanced inputs" and the side panel still reach them. `toggleAdvanced` (also behind the context
  menu's Show Advanced) refits the node: a node at its fitted height grows or shrinks to fit, a node the artist made
  taller keeps its height.
- Loading a workfile never changes its stored values: Depth forces Float only when the person picks Depth on the node
  (a stored `z` + `half` stays as it is and is written as Float by `render()`).
- Refresh Node Definitions (R) re-applies the labels, the colour space list (keeping a stored value missing from it)
  and the folding through the `refreshComboInNodes` extension hook.
- The destination line is a canvas-only custom widget (`oncloud_destination`, `serialize: false`) appended after the
  last input, so no stored widget position moves and it never reaches the prompt.
- Host protocol: `graph.load` takes an optional `name` (the workfile basename without `.json`) and passes it to
  `app.loadGraphData(workflow, true, true, name)`; the new `workflow.saved {name}` renames a temporary active workflow
  to `workflows/<name>.json` and marks it saved (change tracker reset, `isModified` false). It answers
  `{saved, name}`.


## [0.3.1] - 2026-12-20

### Removed

- The audit proxy guard (aiohttp middleware) moved out of the nodes into the tesseris_comfy engine launcher, so the
  nodes add nothing to the ComfyUI server and pass the admission scan.


## [0.2.0] - 2026-12-05

### Added

- OnCloud · Track Objects: a soft matte per tracked object from SAM3 tracking, plus their union, at plate size.
- OnCloud · Guided Matte Edge: snaps matte edges to the plate with a guided filter.
- OnCloud · Render writes matte layers as extra `<name>.A` channels next to `A`.

#### Tech

- New `ONCLOUD_LAYERS` type: a dict of named `MASK` tensors `[frames, height, width]`, in track order (`obj1`, `obj2`, ...).
- Track Objects unpacks the bit-packed SAM3 masks frame by frame on the compute device and upsamples them bilinearly to the image size; objects never seen are omitted. The union covers every seen object; `max_objects` caps only the layers.
- Guided Matte Edge filters each layer and, when layers are given, outputs their max as the mask (so `A` is always the union of the `objN.A` channels); without layers it filters the mask itself. `mask` is optional with layers; a connected mask that is not the max of the layers (within 1e-6) is refused.
- Guided Matte Edge expects a display-encoded guide (0..1) and uses its Rec.709 luminance clamped to 0..1, radius `max(2, round(radius_at_4k * width / 3840))`, box filters via `avg_pool2d`, frame by frame.
- Render refuses `layers` with a layout other than `a`, layers whose shape does not match the mask, and empty or duplicate channel names.
- The matte tests need torch and numpy; they are skipped with the standard library only. CI installs CPU torch 2.14.1, numpy 2.2.6 and OpenImageIO 3.2.3.0 (the engine's versions) on Python 3.12 on a GitHub-hosted runner (the repository is public, so it never uses the org's self-hosted runners), from the hash-pinned `requirements-ci.txt`.


## [0.1.0] - 2026-12-02

### Added

- OnCloud input markers for plate, matte, object and number.
- OnCloud · Load version and OnCloud · Render, the single output of a preset.
- Float EXR sequence load and save nodes that keep studio frame numbers.

#### Tech

- Render writes the declared channel layout (rgb, rgba, z, a) in half or float with `oncloud:*` attributes, atomically.
- Heavy imports (numpy, torch, OpenImageIO) are lazy so the stdlib unit tests run anywhere.
- Not released as a rez package: the nodes reach machines only inside the signed ComfyUI engine build, pinned by commit.
