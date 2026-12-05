import json
import os
import re

FRAME = re.compile(r"^(?P<stem>[^.].*?)[._](?P<frame>\d+)\.exr$", re.IGNORECASE)
CHANNELS = {"rgb": ("R", "G", "B"), "rgba": ("R", "G", "B", "A"), "z": ("Z",), "a": ("A",)}
ATTRIBUTE_PREFIX = "oncloud:"


def confined(directory):
    root = os.environ.get("TESSERIS_COMFY_JOB_ROOT")
    if root:
        real, limit = os.path.realpath(directory), os.path.realpath(root)
        if real != limit and not real.startswith(limit + os.sep):
            raise ValueError("{} is outside this job's folder".format(directory))
    return directory


def sequence(directory, start=0, count=0):
    confined(directory)
    if not os.path.isdir(directory):
        raise ValueError("folder not found: {}".format(directory))
    frames, stems = {}, set()
    for name in os.listdir(directory):
        match = FRAME.match(name)
        if not match:
            continue
        stems.add(match.group("stem"))
        number = int(match.group("frame"))
        if number in frames:
            raise ValueError("frame {} appears twice in {}".format(number, directory))
        frames[number] = os.path.join(directory, name)
    if len(stems) > 1:
        raise ValueError("{} holds more than one sequence: {}".format(directory, ", ".join(sorted(stems))))
    picked = sorted(number for number in frames if number >= start)
    if count > 0:
        picked = picked[:count]
    if not picked:
        raise ValueError("no numbered EXR frames in {} from {}".format(directory, start))
    return [(number, frames[number]) for number in picked]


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


def channel_names(channels, layers=()):
    names = CHANNELS[channels] + tuple(layers)
    if any(not isinstance(name, str) or not name.strip() for name in names) or len(set(names)) != len(names):
        raise ValueError("channel names must be unique and not empty: {}".format(", ".join(repr(name) for name in names)))
    return names


def read(path):
    import numpy as np
    import OpenImageIO as oiio

    buf = oiio.ImageBuf(path)
    if buf.has_error:
        raise ValueError("{}: {}".format(path, buf.geterror()))
    pixels = buf.get_pixels(oiio.FLOAT, buf.roi_full)
    if pixels is None or buf.has_error:
        raise ValueError("{}: {}".format(path, buf.geterror() or "unreadable"))
    if pixels.ndim == 2:
        pixels = pixels[:, :, None]
    return np.ascontiguousarray(pixels, dtype=np.float32), list(buf.spec().channelnames)


def write(path, pixels, channels, pixel_type, extra, layers=()):
    import numpy as np
    import OpenImageIO as oiio

    names = channel_names(channels, layers)
    if pixels.shape[2] != len(names):
        raise ValueError("{} channels for layout {}".format(pixels.shape[2], channels))
    spec = oiio.ImageSpec(pixels.shape[1], pixels.shape[0], len(names), oiio.HALF if pixel_type == "half" else oiio.FLOAT)
    spec.channelnames = names
    spec.attribute("compression", "zip")
    for key, value in extra.items():
        spec.attribute(key, value)
    folder, leaf = os.path.split(path)
    if not folder:
        raise OSError("no output folder for {}".format(leaf))
    partial = os.path.join(folder, "." + leaf + ".partial.exr")
    out = oiio.ImageOutput.create(partial)
    if out is None:
        raise OSError("{}: {}".format(path, oiio.geterror()))
    done = False
    try:
        if not out.open(partial, spec):
            raise OSError("{}: {}".format(path, out.geterror()))
        if not out.write_image(np.ascontiguousarray(pixels, dtype=np.float32)):
            raise OSError("{}: {}".format(path, out.geterror()))
        done = out.close()
        if not done:
            raise OSError("{}: {}".format(path, out.geterror() or "close failed"))
        os.replace(partial, path)
    finally:
        if not done:
            out.close()
        if os.path.exists(partial):
            os.unlink(partial)
