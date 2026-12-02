name = "tesseris_comfy_nodes"
version = "0.1.0"
authors = ["DoTechnology"]
description = "OnCloud Studio ComfyUI nodes (GPL-3.0-or-later): input markers, Load version, Render and float EXR sequence load and save"

requires = []

build_command = "python {root}/build.py"

tests = {
    "unit": {
        "command": "python -m unittest discover -s {root}/tests -v",
    },
}


def commands():
    env.PYTHONPATH.append("{root}/python")
    env.TESSERIS_COMFY_NODES = "{root}/python/tesseris_comfy_nodes"
