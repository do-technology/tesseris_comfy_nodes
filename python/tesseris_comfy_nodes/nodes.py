import hashlib
import math
import os
import re

from . import exr

FRAMES = "ONCLOUD_FRAMES"
LAYERS = "ONCLOUD_LAYERS"
LUMA = (0.2126, 0.7152, 0.0722)
GUIDE_TIP = "The guide must be a display-encoded image (0..1), such as the exposure-lifted display plate the runner feeds; its Rec.709 luminance is clamped to 0..1."
SEQUENCE = {
    "directory": ("STRING", {"default": ""}),
    "start": ("INT", {"default": 0, "min": 0, "max": 100000000}),
    "count": ("INT", {"default": 0, "min": 0, "max": 1000000}),
}


def _load(directory, start, count):
    import numpy as np
    import torch

    frames = exr.sequence(directory, start, count)
    stacked, names = None, None
    for index, (number, path) in enumerate(frames):
        pixels, channels = exr.read(path)
        if stacked is None:
            stacked, names = np.empty((len(frames),) + pixels.shape, dtype=np.float32), channels
        elif pixels.shape != stacked.shape[1:] or channels != names:
            raise ValueError("frame {} is {} {}, the sequence is {} {}".format(number, pixels.shape, channels, stacked.shape[1:], names))
        stacked[index] = pixels
    return torch.from_numpy(stacked), [number for number, _ in frames], names


def _image(stacked):
    channels = stacked.shape[-1]
    if channels == 1:
        return stacked.repeat(1, 1, 1, 3)
    if channels == 2:
        return stacked[..., :1].repeat(1, 1, 1, 3)
    return stacked[..., :3].contiguous()


def _mask(stacked, names):
    index = names.index("A") if "A" in names else 0
    return stacked[..., index].contiguous()


class OnCloudPlate:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": dict({"name": ("STRING", {"default": "plate"})}, **SEQUENCE)}

    RETURN_TYPES = ("IMAGE", FRAMES, "INT")
    RETURN_NAMES = ("images", "frames", "first_frame")
    FUNCTION = "load"
    CATEGORY = "OnCloud/inputs"

    def load(self, name, directory, start, count):
        stacked, frames, _ = _load(directory, start, count)
        return (_image(stacked), frames, frames[0])

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")


class OnCloudMatte:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": dict({"name": ("STRING", {"default": "matte"})}, **SEQUENCE)}

    RETURN_TYPES = ("MASK", FRAMES)
    RETURN_NAMES = ("mask", "frames")
    FUNCTION = "load"
    CATEGORY = "OnCloud/inputs"

    def load(self, name, directory, start, count):
        stacked, frames, names = _load(directory, start, count)
        return (_mask(stacked, names), frames)

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")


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
        return (value, int(math.floor(value + 0.5)))


class OnCloudLoadVersion:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": dict({"version": ("STRING", {"default": ""}), "pack": ("STRING", {"default": "_exr"})}, **SEQUENCE),
                "optional": {"source": ("STRING", {"default": ""})}}

    RETURN_TYPES = ("IMAGE", "MASK", FRAMES, "INT")
    RETURN_NAMES = ("images", "mask", "frames", "first_frame")
    FUNCTION = "load"
    CATEGORY = "OnCloud"

    def load(self, version, pack, directory, start, count, source=""):
        if not version.strip():
            raise ValueError("no version selected")
        stacked, frames, names = _load(directory, start, count)
        return (_image(stacked), _mask(stacked, names), frames, frames[0])

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")


class OnCloudLoadEXRSequence:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": dict(SEQUENCE)}

    RETURN_TYPES = ("IMAGE", "MASK", FRAMES, "INT")
    RETURN_NAMES = ("images", "mask", "frames", "first_frame")
    FUNCTION = "load"
    CATEGORY = "OnCloud/exr"

    def load(self, directory, start, count):
        stacked, frames, names = _load(directory, start, count)
        return (_image(stacked), _mask(stacked, names), frames, frames[0])

    @classmethod
    def IS_CHANGED(cls, **kwargs):
        return float("nan")


def _stack(value, label):
    stack = value[None] if value.ndim == 2 else value
    if stack.ndim != 3:
        raise ValueError("{} must be [frames, height, width], got {}".format(label, tuple(value.shape)))
    return stack


def _save(directory, name, first_frame, channels, pixel_type, pad, images, mask, frames, extra, layers=None):
    if images is None and mask is None:
        raise ValueError("nothing to write: connect images or mask")
    if not directory:
        raise ValueError("no output folder")
    exr.confined(directory)
    names = list(layers or {})
    if names and channels != "a":
        raise ValueError("layers need the a layout, not {}".format(channels))
    if any(not isinstance(key, str) or not key.strip() for key in names):
        raise ValueError("layer names must not be empty")
    layer_channels = [key + ".A" for key in names]
    exr.channel_names(channels, layer_channels)
    if channels in ("z", "a"):
        data = (mask[..., None] if mask is not None else images[..., :1]).detach().cpu().float().numpy()
    elif images is None:
        raise ValueError("layout {} needs images".format(channels))
    else:
        data = images.detach().cpu().float().numpy()
        if channels == "rgba":
            import numpy as np

            alpha = np.ones(data.shape[:3] + (1,), dtype=data.dtype)
            if mask is not None:
                values = mask.detach().cpu().float().numpy()
                values = values[None] if values.ndim == 2 else values
                if values.shape[1:] != data.shape[1:3] or values.shape[0] not in (1, data.shape[0]):
                    raise ValueError("mask {} does not match images {}".format(values.shape, data.shape))
                alpha = np.broadcast_to(values[..., None], data.shape[:3] + (1,))
            data = np.concatenate([data[..., :3], alpha], axis=-1)
        else:
            data = data[..., :3]
    if data.ndim == 3:
        data = data[None]
    stacks = [_stack(layers[key], "layer " + key) for key in names]
    for key, stack in zip(names, stacks):
        if tuple(stack.shape) != data.shape[:3]:
            raise ValueError("layer {} {} does not match {}".format(key, tuple(stack.shape), data.shape[:3]))
    numbers = exr.frame_list(frames, first_frame, data.shape[0])
    os.makedirs(directory, exist_ok=True)
    written = []
    for index, (number, pixels) in enumerate(zip(numbers, data)):
        if stacks:
            import numpy as np

            pixels = np.concatenate([pixels] + [stack[index].detach().cpu().float().numpy()[..., None] for stack in stacks], axis=-1)
        path = exr.target(directory, name, number, pad)
        exr.write(path, pixels, channels, pixel_type, extra, layer_channels)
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
RENDER_DESCRIPTION = "Writes the EXR frames of each Run into the task's pack and registers the version."


def _filled(spec):
    """Return a copy of an input spec that the page hides because OnCloud fills its value before each Run."""
    return (spec[0], dict(spec[1], hidden=True))


class OnCloudRender:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "directory": _filled(SAVE["directory"]),
                "name": _filled(SAVE["name"]),
                "first_frame": _filled(SAVE["first_frame"]),
                "channels": (list(exr.CHANNELS), {"default": "rgb", "tooltip": "What the EXR frames contain. Depth is always written as Float."}),
                "pixel_type": (["half", "float"], {"default": "half", "tooltip": "Bits per channel: Half (16-bit) or Float (32-bit)."}),
                "padding": _filled(SAVE["padding"]),
            },
            "optional": dict(
                OPTIONAL,
                attributes=("STRING", {"default": "{}", "multiline": True, "hidden": True}),
                layers=(LAYERS,),
                description=("STRING", {"default": "comfy", "advanced": True, "tooltip": "Description of the version the Run renders into."}),
                each_run=(["new pack", "overwrite"], {"tooltip": "Create new pack each Run, or render over the newest pack."}),
                version=("STRING", {"default": "", "advanced": True, "tooltip": "Empty: the version linked to the workfile's number."}),
                colorspace=("STRING", {"default": "ACEScg", "tooltip": "Colour space of the written pixels."}),
            ),
        }

    RETURN_TYPES = ()
    FUNCTION = "render"
    OUTPUT_NODE = True
    CATEGORY = "OnCloud"
    DESCRIPTION = RENDER_DESCRIPTION

    def render(self, directory, name, first_frame, channels, pixel_type, padding, images=None, mask=None, frames=None, attributes="{}", layers=None,
               **_workstation):
        """Write the EXR sequence; depth (``z``) is always written as float, whatever ``pixel_type`` says."""
        if channels == "z":
            pixel_type = "float"
        written = _save(directory, name, first_frame, channels, pixel_type, padding, images, mask, frames, exr.attributes(attributes), layers)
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


def _device():
    try:
        import comfy.model_management
    except ImportError:
        import torch

        return torch.device("cpu")
    return comfy.model_management.get_torch_device()


def _unpack(packed):
    import torch

    bits = torch.tensor([1 << bit for bit in range(8)], dtype=torch.uint8, device=packed.device)
    return (packed.unsqueeze(-1) & bits).bool().view(*packed.shape[:-1], -1)


def _track(track_data, frames, height, width, max_objects):
    import torch
    import torch.nn.functional as F

    union = torch.zeros(frames, height, width)
    packed = track_data.get("packed_masks")
    if packed is None:
        return union, {}
    if packed.shape[0] != frames:
        raise ValueError("the track has {} frames, the image {}".format(packed.shape[0], frames))
    seen = [obj for obj in range(packed.shape[1]) if bool(packed[:, obj].any())]
    layers = {"obj{}".format(number): torch.zeros(frames, height, width) for number in range(1, min(len(seen), max_objects) + 1)}
    device = _device()
    for index in range(frames):
        for position, obj in enumerate(seen):
            low = _unpack(packed[index, obj].to(device)).float()[None, None]
            alpha = F.interpolate(low, size=(height, width), mode="bilinear", align_corners=False)[0, 0].clamp(0, 1).cpu()
            union[index] = torch.maximum(union[index], alpha)
            if position < max_objects:
                layers["obj{}".format(position + 1)][index] = alpha
    return union, layers


def _box(x, radius):
    import torch.nn.functional as F

    return F.avg_pool2d(x, 2 * radius + 1, stride=1, padding=radius, count_include_pad=False)


def _guided(guide, sources, radius, eps):
    import torch

    frames, height, width = guide.shape[:3]
    device = _device()
    weights = torch.tensor(LUMA, dtype=torch.float32, device=device)
    outputs = [torch.empty(frames, height, width) for _ in sources]
    for index in range(frames):
        rgb = guide[index, ..., :3].to(device=device, dtype=torch.float32)
        lum = torch.nan_to_num(rgb @ weights, nan=0.0, posinf=1.0, neginf=0.0).clamp(0, 1)[None, None]
        mean_i = _box(lum, radius)
        var_i = (_box(lum * lum, radius) - mean_i * mean_i).clamp_min(0)
        for source, output in zip(sources, outputs):
            p = source[index].to(device=device, dtype=torch.float32)[None, None]
            mean_p = _box(p, radius)
            a = (_box(lum * p, radius) - mean_i * mean_p) / (var_i + eps)
            b = mean_p - a * mean_i
            output[index] = (_box(a, radius) * lum + _box(b, radius)).clamp(0, 1)[0, 0].cpu()
    return outputs


class OnCloudTrackObjects:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "track_data": ("SAM3_TRACK_DATA",),
                "image": ("IMAGE",),
                "max_objects": ("INT", {"default": 4, "min": 1, "max": 8}),
            }
        }

    RETURN_TYPES = ("MASK", LAYERS)
    RETURN_NAMES = ("mask", "layers")
    FUNCTION = "track"
    CATEGORY = "OnCloud/matte"

    def track(self, track_data, image, max_objects):
        frames, height, width = image.shape[:3]
        return _track(track_data, frames, height, width, max_objects)


class OnCloudGuidedFilter:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "guide": ("IMAGE", {"tooltip": GUIDE_TIP}),
                "radius_at_4k": ("INT", {"default": 8, "min": 1, "max": 256}),
                "eps": ("FLOAT", {"default": 1e-4, "min": 1e-8, "max": 1.0, "step": 1e-5}),
            },
            "optional": {"mask": ("MASK",), "layers": (LAYERS,)},
        }

    RETURN_TYPES = ("MASK", LAYERS)
    RETURN_NAMES = ("mask", "layers")
    FUNCTION = "filter"
    CATEGORY = "OnCloud/matte"
    DESCRIPTION = "Snaps a matte and its layers to the edges of the guide. " + GUIDE_TIP

    def filter(self, guide, mask=None, radius_at_4k=8, eps=1e-4, layers=None):
        import torch

        shape = tuple(guide.shape[:3])
        names = list(layers or {})
        if mask is None and not names:
            raise ValueError("connect a mask or layers")
        sources = [_stack(layers[key], "layer " + key) for key in names]
        labels = list(names)
        if mask is not None:
            sources.insert(0, _stack(mask, "mask"))
            labels.insert(0, "mask")
        for label, source in zip(labels, sources):
            if tuple(source.shape) != shape:
                raise ValueError("{} {} does not match the guide {}".format(label, tuple(source.shape), shape))
        radius = max(2, round(radius_at_4k * shape[2] / 3840))
        if not names:
            return (_guided(guide, sources, radius, eps)[0], {})
        if mask is not None:
            for index in range(shape[0]):
                expected = sources[1][index].float()
                for source in sources[2:]:
                    expected = torch.maximum(expected, source[index].float())
                if float((sources[0][index].float() - expected).abs().max()) > 1e-6:
                    raise ValueError("mask is not the union of the layers at frame index {}".format(index))
            sources = sources[1:]
        outputs = _guided(guide, sources, radius, eps)
        union = outputs[0].clone()
        for output in outputs[1:]:
            torch.maximum(union, output, out=union)
        return (union, dict(zip(names, outputs)))


SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _file_sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 22), b""):
            digest.update(block)
    return digest.hexdigest()


class OnCloudLoadLoRA:
    """An approved OnCloud LoRA of the current project, applied to the diffusion model at ``strength``; outputs the
    model and the LoRA's trigger. The workstation panel fills ``lora`` (the weight's file name in the ``loras`` model
    folder), ``sha256``, ``trigger``, ``lora_id`` and ``version`` from the LoRAs visible in the project; the node refuses
    a file whose sha256 is not the chosen version's."""

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"model": ("MODEL",), "lora": ("STRING", {"default": ""}),
                             "strength": ("FLOAT", {"default": 1.0, "min": -2.0, "max": 2.0, "step": 0.05})},
                "optional": {"sha256": ("STRING", {"default": ""}), "trigger": ("STRING", {"default": ""}),
                             "lora_id": ("STRING", {"default": ""}), "version": ("INT", {"default": 0, "min": 0, "max": 100000})}}

    RETURN_TYPES = ("MODEL", "STRING")
    RETURN_NAMES = ("model", "trigger")
    FUNCTION = "load"
    CATEGORY = "OnCloud/models"

    def load(self, model, lora, strength, sha256="", trigger="", lora_id="", version=0):
        import folder_paths
        from nodes import LoraLoaderModelOnly

        name = os.path.basename(lora.strip())
        if not name or name != lora.strip() or not name.endswith(".safetensors"):
            raise ValueError("no OnCloud LoRA selected")
        if not SHA256.match(sha256 or ""):
            raise ValueError("the OnCloud LoRA {} has no sha256; choose it again in the node".format(name))
        path = folder_paths.get_full_path("loras", name)
        if not path:
            raise ValueError("the OnCloud LoRA {} is not on this machine yet".format(name))
        if _file_sha256(path) != sha256:
            raise ValueError("{} is not the approved LoRA version it names".format(name))
        return (LoraLoaderModelOnly().load_lora_model_only(model, name, strength)[0], trigger)


NODE_CLASS_MAPPINGS = {
    "OnCloudPlate": OnCloudPlate,
    "OnCloudMatte": OnCloudMatte,
    "OnCloudObject": OnCloudObject,
    "OnCloudNumber": OnCloudNumber,
    "OnCloudLoadVersion": OnCloudLoadVersion,
    "OnCloudRender": OnCloudRender,
    "OnCloudLoadEXRSequence": OnCloudLoadEXRSequence,
    "OnCloudSaveEXRSequence": OnCloudSaveEXRSequence,
    "OnCloudTrackObjects": OnCloudTrackObjects,
    "OnCloudGuidedFilter": OnCloudGuidedFilter,
    "OnCloudLoadLoRA": OnCloudLoadLoRA,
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
    "OnCloudTrackObjects": "OnCloud · Track Objects",
    "OnCloudGuidedFilter": "OnCloud · Guided Matte Edge",
    "OnCloudLoadLoRA": "OnCloud · Load LoRA",
}

MARKERS = {"OnCloudPlate": "plate", "OnCloudMatte": "matte", "OnCloudObject": "object", "OnCloudNumber": "number", "OnCloudLoadVersion": "version"}
OUTPUTS = ("OnCloudRender",)
