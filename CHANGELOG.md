# Changelog

All notable changes to this project will be documented in this file.

Each `Added` / `Changed` / `Removed` section may carry a `Tech` subsection with
developer-facing notes. Those notes can be filtered out to produce an end-user view.


## [Unreleased]


## [0.2.0] - 2026-12-05

### Added

- OnCloud · Track Objects: a soft matte per tracked object from SAM3 tracking, plus their union, at plate size.
- OnCloud · Guided Matte Edge: snaps matte edges to the plate with a guided filter.
- OnCloud · Render writes matte layers as extra `<name>.A` channels next to `A`.

#### Tech

- New `ONCLOUD_LAYERS` type: a dict of named `MASK` tensors `[frames, height, width]`, in track order (`obj1`, `obj2`, ...).
- Track Objects unpacks the bit-packed SAM3 masks frame by frame and upsamples them bilinearly to the image size; objects never seen are omitted.
- Guided Matte Edge filters each layer and, when layers are given, outputs their max as the mask (so `A` is always the union of the `objN.A` channels); without layers it filters the mask itself.
- Guided Matte Edge uses the Rec.709 luminance of the guide image, radius `max(2, round(radius_at_4k * width / 3840))`, box filters via `avg_pool2d`, frame by frame.
- Render refuses `layers` with a layout other than `a`, or layers whose shape does not match the mask.
- The matte tests need torch and numpy; they are skipped with the standard library only. CI installs CPU torch 2.14.1, numpy 2.2.6 and OpenImageIO 3.2.3.0 (the engine's versions) on Python 3.12, on the org's on-demand runner.


## [0.1.0] - 2026-12-02

### Added

- OnCloud input markers for plate, matte, object and number.
- OnCloud · Load version and OnCloud · Render, the single output of a preset.
- Float EXR sequence load and save nodes that keep studio frame numbers.

#### Tech

- Render writes the declared channel layout (rgb, rgba, z, a) in half or float with `oncloud:*` attributes, atomically.
- Heavy imports (numpy, torch, OpenImageIO) are lazy so the stdlib unit tests run anywhere.
- Not released as a rez package: the nodes reach machines only inside the signed ComfyUI engine build, pinned by commit.
