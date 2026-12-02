# Changelog

All notable changes to this project will be documented in this file.

Each `Added` / `Changed` / `Removed` section may carry a `Tech` subsection with
developer-facing notes. Those notes can be filtered out to produce an end-user view.


## [Unreleased]


## [0.1.0] - 2026-12-02

### Added

- OnCloud input markers for plate, matte, object and number.
- OnCloud · Load version and OnCloud · Render, the single output of a preset.
- Float EXR sequence load and save nodes that keep studio frame numbers.

#### Tech

- Render writes the declared channel layout (rgb, rgba, z, a) in half or float with `oncloud:*` attributes, atomically.
- Heavy imports (numpy, torch, OpenImageIO) are lazy so the stdlib unit tests run anywhere.
- Not released as a rez package: the nodes reach machines only inside the signed ComfyUI engine build, pinned by commit.
