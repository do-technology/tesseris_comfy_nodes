**English** · [Castellano](README.es.md)

# tesseris_comfy_nodes

ComfyUI custom nodes of OnCloud Studio. Licensed GPL-3.0-or-later (see `LICENSE`).

They run inside the OnCloud ComfyUI engine build (`tesseris_rez_ext` `builds/comfyui`), which pins this repository
by commit and loads no other custom node.

| Node | Category | What it does |
|---|---|---|
| OnCloud · Plate | OnCloud/inputs | Input marker for a plate: loads a float EXR sequence; outputs images, studio frame numbers and the first frame |
| OnCloud · Matte | OnCloud/inputs | Input marker for a matte: loads the alpha (or first) channel as a mask |
| OnCloud · Object | OnCloud/inputs | Input marker for an object description (text) |
| OnCloud · Number | OnCloud/inputs | Input marker for a number (float and rounded integer) |
| OnCloud · Load version | OnCloud | Loads one pack of an OnCloud version; the folder is resolved by the runner or the Importer |
| OnCloud · Render | OnCloud | The single output of a preset (the artist chooses Contents, Precision, Each Run and Colour space; OnCloud fills the folder, name and frame numbers): writes an EXR sequence with the studio frame numbers, the declared channel layout (`rgb`, `rgba`, `z`, `a`), half or float pixels and `oncloud:*` provenance attributes. With the `a` layout, optional `layers` are written as extra channels `<name>.A` after `A`, in key order |
| OnCloud · Track Objects | OnCloud/matte | Turns SAM3 track data into a soft matte at plate size: the union of every seen object (`mask`) and one layer per tracked object (`obj1`, `obj2`, ..., at most `max_objects`, objects never seen are left out; the cap applies to the layers only) |
| OnCloud · Guided Matte Edge | OnCloud/matte | Guided filter that snaps a matte (and each layer) to the Rec.709 luminance of the guide image. The guide must be display-encoded (0..1), such as the exposure-lifted display plate the runner feeds; its luminance is clamped to 0..1. `mask` is optional when `layers` is connected: the output mask is then the max of the filtered layers, and a connected mask must equal the max of the unfiltered layers (within 1e-6); radius `max(2, round(radius_at_4k * width / 3840))`, `eps` regularisation, results clamped to 0..1 |
| OnCloud · Load LoRA | OnCloud/models | Applies an approved OnCloud LoRA of the project (chosen in the node from the LoRAs visible in the project) to the diffusion model at a strength, after checking the file's sha256; outputs the model and the LoRA's trigger |
| OnCloud · Load EXR sequence | OnCloud/exr | Float EXR sequence loader (the core `LoadImage` reads 8-bit through Pillow) |
| OnCloud · Save EXR sequence | OnCloud/exr | Float or half EXR sequence writer |

Every marker carries a `name` that matches an input slot declared by the preset. The runner (`tesseris_comfy`) fills
the folders, frame ranges and attributes before it submits the graph. Frames are numbered as integers of any padding,
gaps are kept, and files are written atomically (a hidden partial file renamed into place). When
`TESSERIS_COMFY_JOB_ROOT` is set (the runner sets it to the job's private folder), every node refuses to read or write
outside it, so a request to the loopback server cannot reach plates or published versions.

The workstation page (`web/oncloud.js`) adds the OnCloud menu and panel and treats the open OnCloud workfile like
Nuke does: the tab and the window title show its name, the unsaved dot and `*` appear only after changes since the last
save, Ctrl+S saves it in place through the OnCloud host (`POST /oncloud/workfile/save`), and Save As opens OnCloud Save
File. Save, Save As, Rename and Delete on an OnCloud workfile tab never write to ComfyUI's own workflow storage;
ComfyUI's other saves (subgraph blueprints, the app builder's Save As) are unchanged.

Matte layers travel between nodes as `ONCLOUD_LAYERS`: a dict from layer name to a `MASK` `[frames, height, width]`.

Requirements inside the engine: `numpy`, `torch`, `OpenImageIO` (Python bindings). The unit tests run with
`PYTHONPATH=python python -m unittest discover -s tests`; with only the standard library the matte and layer tests are
skipped, so run them with the engine's Python, which has `torch`, `numpy` and `OpenImageIO`. CI runs every test on a
GitHub-hosted runner with Python 3.12 and the engine's versions of the three (CPU torch), installed with
`--require-hashes` from `requirements-ci.txt`. To change a version, edit `requirements-ci.in` and regenerate:

```
uv pip compile requirements-ci.in --python-version 3.12 --python-platform x86_64-manylinux_2_28 --generate-hashes \
  --index-url https://pypi.org/simple --extra-index-url https://download.pytorch.org/whl/cpu \
  --index-strategy unsafe-best-match --emit-index-url --no-header --no-annotate -o requirements-ci.txt
```
