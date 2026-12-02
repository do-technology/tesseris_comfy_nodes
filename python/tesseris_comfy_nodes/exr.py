import json
import os
import re

FRAME = re.compile(r"^(?P<stem>[^.].*?)[._](?P<frame>\d+)\.exr$", re.IGNORECASE)
CHANNELS = {"rgb": ("R", "G", "B"), "rgba": ("R", "G", "B", "A"), "z": ("Z",), "a": ("A",)}
ATTRIBUTE_PREFIX = "oncloud:"


def sequence(directory, start=0, count=0):
    if not os.path.isdir(directory):
        raise ValueError("folder not found: {}".format(directory))
    frames = {}
    for name in os.listdir(directory):
        match = FRAME.match(name)
        if not match:
            continue
        number = int(match.group("frame"))
        if number in frames:
            raise ValueError("frame {} appears twice in {}".format(number, directory))
        frames[number] = os.path.join(directory, name)
    picked = sorted(number for number in frames if number >= start)
    if count > 0:
        picked = picked[:count]
    if not picked:
        raise ValueError("no numbered EXR frames in {} from {}".format(directory, start))
    return [(number, frames[number]) for number in picked]


def padding(path):
    match = FRAME.match(os.path.basename(path))
    return len(match.group("frame")) if match else 4


def frame_list(frames, first_frame, length):
    numbers = list(frames) if frames else list(range(first_frame, first_frame + length))
    if len(numbers) != length:
        raise ValueError("{} frame numbers for {} images".format(len(numbers), length))
    if len(set(numbers)) != len(numbers):
        raise ValueError("frame numbers repeat")
    return numbers


def target(directory, name, number, pad):
    return os.path.join(directory, "{}.{:0{}d}.exr".format(name, number, pad))


def attributes(raw):
    values = json.loads(raw) if isinstance(raw, str) and raw.strip() else dict(raw or {})
    if not isinstance(values, dict):
        raise ValueError("attributes must be a JSON object")
    out = {}
    for key, value in values.items():
        name = key if key.startswith(ATTRIBUTE_PREFIX) else ATTRIBUTE_PREFIX + key
        out[name] = value if isinstance(value, str) else json.dumps(value, sort_keys=True)
    return out


def read(path):
    import numpy as np
    import OpenImageIO as oiio

    buf = oiio.ImageBuf(path)
    if buf.has_error:
        raise ValueError("{}: {}".format(path, buf.geterror()))
    pixels = buf.get_pixels(oiio.FLOAT)
    if pixels is None or buf.has_error:
        raise ValueError("{}: {}".format(path, buf.geterror() or "unreadable"))
    if pixels.ndim == 2:
        pixels = pixels[:, :, None]
    return np.ascontiguousarray(pixels, dtype=np.float32), list(buf.spec().channelnames)


def write(path, pixels, channels, pixel_type, extra):
    import numpy as np
    import OpenImageIO as oiio

    names = CHANNELS[channels]
    if pixels.shape[2] != len(names):
        raise ValueError("{} channels for layout {}".format(pixels.shape[2], channels))
    spec = oiio.ImageSpec(pixels.shape[1], pixels.shape[0], len(names), oiio.HALF if pixel_type == "half" else oiio.FLOAT)
    spec.channelnames = names
    spec.attribute("compression", "zip")
    for key, value in extra.items():
        spec.attribute(key, value)
    folder, leaf = os.path.split(path)
    partial = os.path.join(folder, "." + leaf + ".partial.exr")
    out = oiio.ImageOutput.create(partial)
    if out is None or not out.open(partial, spec):
        raise OSError("{}: {}".format(path, oiio.geterror()))
    ok = out.write_image(np.ascontiguousarray(pixels, dtype=np.float32))
    error = out.geterror()
    out.close()
    if not ok:
        os.unlink(partial)
        raise OSError("{}: {}".format(path, error))
    os.replace(partial, path)
