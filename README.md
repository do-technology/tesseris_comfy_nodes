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
| OnCloud · Render | OnCloud | The single output of a preset: writes an EXR sequence with the studio frame numbers, the declared channel layout (`rgb`, `rgba`, `z`, `a`), half or float pixels and `oncloud:*` provenance attributes. With the `a` layout, optional `layers` are written as extra channels `<name>.A` after `A`, in key order |
| OnCloud · Track Objects | OnCloud/matte | Turns SAM3 track data into a soft matte at plate size: the union (`mask`) and one layer per tracked object (`obj1`, `obj2`, ..., at most `max_objects`, objects never seen are left out) |
| OnCloud · Guided Matte Edge | OnCloud/matte | Guided filter that snaps a matte (and each layer) to the luminance of the guide image; with layers the output mask is the max of the filtered layers; radius `max(2, round(radius_at_4k * width / 3840))`, `eps` regularisation, results clamped to 0..1 |
| OnCloud · Load EXR sequence | OnCloud/exr | Float EXR sequence loader (the core `LoadImage` reads 8-bit through Pillow) |
| OnCloud · Save EXR sequence | OnCloud/exr | Float or half EXR sequence writer |

Every marker carries a `name` that matches an input slot declared by the preset. The runner (`tesseris_comfy`) fills
the folders, frame ranges and attributes before it submits the graph. Frames are numbered as integers of any padding,
gaps are kept, and files are written atomically (a hidden partial file renamed into place). When
`TESSERIS_COMFY_JOB_ROOT` is set (the runner sets it to the job's private folder), every node refuses to read or write
outside it, so a request to the loopback server cannot reach plates or published versions.

Matte layers travel between nodes as `ONCLOUD_LAYERS`: a dict from layer name to a `MASK` `[frames, height, width]`.

Requirements inside the engine: `numpy`, `torch`, `OpenImageIO` (Python bindings). The unit tests run with
`PYTHONPATH=python python -m unittest discover -s tests`; with only the standard library the matte and layer tests are
skipped, so run them with the engine's Python, which has `torch`, `numpy` and `OpenImageIO`. CI installs the engine's
versions of the three (CPU torch) on Python 3.12 and runs every test.
