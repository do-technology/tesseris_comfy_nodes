# Changelog

All notable changes to this project will be documented in this file.

Each `Added` / `Changed` / `Removed` section may carry a `Tech` subsection with
developer-facing notes. Those notes can be filtered out to produce an end-user view.


## [Unreleased]


## [0.4.1] - 2026-12-22

### Changed

- The open OnCloud workfile behaves like in Nuke: the tab and the window title show its name, and the tab dot and the
  title `*` appear only when there are changes since the last save.
- Ctrl+S, File › Save and the tab's Save save the open workfile in place. When OnCloud cannot save it in place (no
  workfile yet, or a different name), OnCloud Save File opens instead. Save As opens OnCloud Save File for a new
  version, and Rename points to it.
- The tab shows longer workfile names before cutting them (320 px instead of 150 px).
- Closing and opening the same workfile again no longer opens a second tab with « (2)».

#### Tech

- `markSaved(wf, state)` makes the workflow persisted for the frontend (`size` = length of the JSON, `content` and
  `originalContent` = the JSON), sets the change tracker's `initialState` to a copy of `state` and calls
  `updateModified()`, so `isModified` reflects edits since `state`. It flags the workflow `oncloud` and gives it a
  per-instance `save()` that calls `saveInPlace`, so the dirty-close dialog's Save also goes to OnCloud.
- `saveInPlace(wf)` runs `prepareForSave()`, POSTs `{name, workflow}` to `/oncloud/workfile/save` (name = the workflow
  filename without `.json`) and calls `markSaved` on 200. A 409 whose `detail.code` or `code` is `save_file_first` or
  `name_mismatch` opens `tool/save_file`; any other error shows a toast. Nothing is ever written to ComfyUI userdata.
- `graph.load {workflow, name}` first marks an existing `workflows/<name>.json` temporary and closes it when it is not
  the active tab, then loads, captures the canvas and marks the captured state saved.
- `workflow.saved {name, workflow?}` marks the active workflow temporary, renames it to `workflows/<name>.json` when
  the name changed (a local path change, closing any other tab with that path) and marks `workflow` saved; without
  `workflow` (after `app.document.open`) it marks the current canvas state saved.
- The extension re-registers `Comfy.SaveWorkflow`, `Comfy.SaveWorkflowAs` and `Comfy.RenameWorkflow` (same icon,
  label and menubar label as the core). No keybinding is added: the core Ctrl+S binding runs the replaced command.
- A `$onAction` hook on the workflow store sets `size = -1` on an OnCloud workflow before `closeWorkflow`, so the
  store drops it instead of keeping a persisted entry that a later open would GET from userdata.
- A style rule `.workflow-tab .workflow-label{max-width:320px}` widens the tab label.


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
