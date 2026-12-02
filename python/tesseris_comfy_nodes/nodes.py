import os

from . import exr

FRAMES = "ONCLOUD_FRAMES"
SEQUENCE = {
    "directory": ("STRING", {"default": ""}),
    "start": ("INT", {"default": 0, "min": 0, "max": 100000000}),
    "count": ("INT", {"default": 0, "min": 0, "max": 1000000}),
}


def _load(directory, start, count):
    import numpy as np
    import torch

    frames = exr.sequence(directory, start, count)
    batch = []
    size = None
    for number, path in frames:
        pixels, _ = exr.read(path)
        if size is None:
            size = pixels.shape[:2]
        elif pixels.shape[:2] != size:
            raise ValueError("frame {} is {}x{}, the sequence is {}x{}".format(number, pixels.shape[1], pixels.shape[0], size[1], size[0]))
        batch.append(pixels)
    stacked = np.stack(batch)
    return torch.from_numpy(stacked), [number for number, _ in frames]


def _image(stacked):
    channels = stacked.shape[-1]
    if channels == 1:
        return stacked.repeat(1, 1, 1, 3)
    if channels == 2:
        return stacked[..., :1].repeat(1, 1, 1, 3)
    return stacked[..., :3].contiguous()


def _mask(stacked):
    channels = stacked.shape[-1]
    return (stacked[..., 3] if channels >= 4 else stacked[..., 0]).contiguous()


class OnCloudPlate:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": dict({"name": ("STRING", {"default": "plate"})}, **SEQUENCE)}

    RETURN_TYPES = ("IMAGE", FRAMES, "INT")
    RETURN_NAMES = ("images", "frames", "first_frame")
    FUNCTION = "load"
    CATEGORY = "OnCloud/inputs"

    def load(self, name, directory, start, count):
        stacked, frames = _load(directory, start, count)
        return (_image(stacked), frames, frames[0])


class OnCloudMatte:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": dict({"name": ("STRING", {"default": "matte"})}, **SEQUENCE)}

    RETURN_TYPES = ("MASK", FRAMES)
    RETURN_NAMES = ("mask", "frames")
    FUNCTION = "load"
    CATEGORY = "OnCloud/inputs"

    def load(self, name, directory, start, count):
        stacked, frames = _load(directory, start, count)
        return (_mask(stacked), frames)


class OnCloudObject:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"name": ("STRING", {"default": "object"}), "text": ("STRING", {"default": ""})}}

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("text",)
    FUNCTION = "value"
    CATEGORY = "OnCloud/inputs"

    def value(self, name, text):
        if not text.strip():
            raise ValueError("object {} has no text".format(name))
        return (text,)


class OnCloudNumber:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"name": ("STRING", {"default": "number"}), "value": ("FLOAT", {"default": 0.0, "min": -1e9, "max": 1e9, "step": 0.001})}}

    RETURN_TYPES = ("FLOAT", "INT")
    RETURN_NAMES = ("value", "integer")
    FUNCTION = "read"
    CATEGORY = "OnCloud/inputs"

    def read(self, name, value):
        return (value, int(round(value)))


class OnCloudLoadVersion:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": dict({"version": ("STRING", {"default": ""}), "pack": ("STRING", {"default": "_exr"})}, **SEQUENCE)}

    RETURN_TYPES = ("IMAGE", "MASK", FRAMES, "INT")
    RETURN_NAMES = ("images", "mask", "frames", "first_frame")
    FUNCTION = "load"
    CATEGORY = "OnCloud"

    def load(self, version, pack, directory, start, count):
        if not version.strip():
            raise ValueError("no version selected")
        stacked, frames = _load(directory, start, count)
        return (_image(stacked), _mask(stacked), frames, frames[0])


class OnCloudLoadEXRSequence:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": dict(SEQUENCE)}

    RETURN_TYPES = ("IMAGE", "MASK", FRAMES, "INT")
    RETURN_NAMES = ("images", "mask", "frames", "first_frame")
    FUNCTION = "load"
    CATEGORY = "OnCloud/exr"

    def load(self, directory, start, count):
        stacked, frames = _load(directory, start, count)
        return (_image(stacked), _mask(stacked), frames, frames[0])


def _save(directory, name, first_frame, channels, pixel_type, pad, images, mask, frames, extra):
    if images is None and mask is None:
        raise ValueError("nothing to write: connect images or mask")
    if channels in ("z", "a"):
        data = (mask[..., None] if mask is not None else images[..., :1]).detach().cpu().float().numpy()
    elif images is None:
        raise ValueError("layout {} needs images".format(channels))
    else:
        data = images.detach().cpu().float().numpy()
        if channels == "rgba":
            import numpy as np

            alpha = mask[..., None].detach().cpu().float().numpy() if mask is not None else np.ones(data.shape[:3] + (1,), dtype=data.dtype)
            data = np.concatenate([data[..., :3], alpha], axis=-1)
        else:
            data = data[..., :3]
    if data.ndim == 3:
        data = data[None]
    numbers = exr.frame_list(frames, first_frame, data.shape[0])
    os.makedirs(directory, exist_ok=True)
    written = []
    for number, pixels in zip(numbers, data):
        path = exr.target(directory, name, number, pad)
        exr.write(path, pixels, channels, pixel_type, extra)
        written.append(os.path.basename(path))
    return written


SAVE = {
    "directory": ("STRING", {"default": ""}),
    "name": ("STRING", {"default": "out"}),
    "first_frame": ("INT", {"default": 1001, "min": 0, "max": 100000000}),
    "channels": (list(exr.CHANNELS),),
    "pixel_type": (["half", "float"],),
    "padding": ("INT", {"default": 4, "min": 1, "max": 10}),
}
OPTIONAL = {"images": ("IMAGE",), "mask": ("MASK",), "frames": (FRAMES,)}


class OnCloudRender:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": dict(SAVE),
            "optional": dict(OPTIONAL, attributes=("STRING", {"default": "{}", "multiline": True})),
        }

    RETURN_TYPES = ()
    FUNCTION = "render"
    OUTPUT_NODE = True
    CATEGORY = "OnCloud"

    def render(self, directory, name, first_frame, channels, pixel_type, padding, images=None, mask=None, frames=None, attributes="{}"):
        written = _save(directory, name, first_frame, channels, pixel_type, padding, images, mask, frames, exr.attributes(attributes))
        return {"ui": {"oncloud_render": [{"directory": directory, "name": name, "files": len(written), "first": written[0], "last": written[-1]}]}}


class OnCloudSaveEXRSequence:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": dict(SAVE), "optional": dict(OPTIONAL)}

    RETURN_TYPES = ()
    FUNCTION = "save"
    OUTPUT_NODE = True
    CATEGORY = "OnCloud/exr"

    def save(self, directory, name, first_frame, channels, pixel_type, padding, images=None, mask=None, frames=None):
        written = _save(directory, name, first_frame, channels, pixel_type, padding, images, mask, frames, {})
        return {"ui": {"oncloud_exr": [{"directory": directory, "files": len(written)}]}}


NODE_CLASS_MAPPINGS = {
    "OnCloudPlate": OnCloudPlate,
    "OnCloudMatte": OnCloudMatte,
    "OnCloudObject": OnCloudObject,
    "OnCloudNumber": OnCloudNumber,
    "OnCloudLoadVersion": OnCloudLoadVersion,
    "OnCloudRender": OnCloudRender,
    "OnCloudLoadEXRSequence": OnCloudLoadEXRSequence,
    "OnCloudSaveEXRSequence": OnCloudSaveEXRSequence,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "OnCloudPlate": "OnCloud · Plate",
    "OnCloudMatte": "OnCloud · Matte",
    "OnCloudObject": "OnCloud · Object",
    "OnCloudNumber": "OnCloud · Number",
    "OnCloudLoadVersion": "OnCloud · Load version",
    "OnCloudRender": "OnCloud · Render",
    "OnCloudLoadEXRSequence": "OnCloud · Load EXR sequence",
    "OnCloudSaveEXRSequence": "OnCloud · Save EXR sequence",
}

MARKERS = {"OnCloudPlate": "plate", "OnCloudMatte": "matte", "OnCloudObject": "object", "OnCloudNumber": "number", "OnCloudLoadVersion": "version"}
OUTPUTS = ("OnCloudRender",)
