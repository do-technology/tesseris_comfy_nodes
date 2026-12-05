import importlib.util
import os
import tempfile
import unittest
from unittest import mock

from tesseris_comfy_nodes import exr, nodes

TORCH = importlib.util.find_spec("torch") is not None and importlib.util.find_spec("numpy") is not None
OIIO = TORCH and importlib.util.find_spec("OpenImageIO") is not None


def pack(masks):
    try:
        from comfy.ldm.sam3.tracker import pack_masks
    except Exception:
        import torch

        binary = masks > 0
        shifts = torch.arange(8, device=masks.device)
        return (binary.view(*masks.shape[:-1], -1, 8) * (1 << shifts)).sum(-1).byte()
    return pack_masks(masks)


def track_data(low):
    return {"packed_masks": pack(low), "n_frames": low.shape[0], "scores": [0.9] * low.shape[1], "orig_size": (99, 99)}


@unittest.skipUnless(TORCH, "needs torch and numpy (run with the engine python)")
class TrackObjectsTest(unittest.TestCase):
    def low(self):
        import torch

        low = torch.zeros(3, 4, 16, 16)
        low[:, 0, 2:8, 2:8] = 1
        low[1:, 2, 8:14, 8:14] = 1
        low[0, 3, 0:8, 8:16] = 1
        return low

    def test_unpack_matches_engine_bit_order(self):
        import torch

        masks = (torch.rand(2, 5, 24) > 0.5).float()
        self.assertTrue(torch.equal(nodes._unpack(pack(masks)), masks.bool()))

    def test_layers_skip_unseen_objects_and_union_is_max(self):
        import torch

        image = torch.zeros(3, 32, 48, 3)
        mask, layers = nodes.OnCloudTrackObjects().track(track_data(self.low()), image, 4)
        self.assertEqual(list(layers), ["obj1", "obj2", "obj3"])
        self.assertEqual(tuple(mask.shape), (3, 32, 48))
        for layer in layers.values():
            self.assertEqual(tuple(layer.shape), (3, 32, 48))
            self.assertGreaterEqual(float(layer.min()), 0.0)
            self.assertLessEqual(float(layer.max()), 1.0)
        self.assertTrue(torch.equal(mask, torch.maximum(torch.maximum(layers["obj1"], layers["obj2"]), layers["obj3"])))
        self.assertEqual(float(layers["obj2"][0].max()), 0.0)
        self.assertEqual(float(layers["obj1"][0, 10, 10]), 1.0)
        soft = layers["obj1"][0]
        self.assertTrue(bool(((soft > 0) & (soft < 1)).any()))

    def test_max_objects_caps_layers_not_the_union(self):
        import torch

        image = torch.zeros(3, 16, 16, 3)
        full, _ = nodes.OnCloudTrackObjects().track(track_data(self.low()), image, 4)
        mask, layers = nodes.OnCloudTrackObjects().track(track_data(self.low()), image, 1)
        self.assertEqual(list(layers), ["obj1"])
        self.assertTrue(torch.equal(mask, full))
        self.assertFalse(torch.equal(mask, layers["obj1"]))

    def test_empty_track(self):
        import torch

        image = torch.zeros(3, 16, 16, 3)
        mask, layers = nodes.OnCloudTrackObjects().track({"packed_masks": None, "n_frames": 3, "scores": []}, image, 4)
        self.assertEqual(layers, {})
        self.assertEqual(tuple(mask.shape), (3, 16, 16))
        self.assertEqual(float(mask.max()), 0.0)

    def test_frame_count_mismatch_refused(self):
        import torch

        with self.assertRaises(ValueError):
            nodes.OnCloudTrackObjects().track(track_data(self.low()), torch.zeros(2, 16, 16, 3), 4)


@unittest.skipUnless(TORCH, "needs torch and numpy (run with the engine python)")
class GuidedFilterTest(unittest.TestCase):
    def test_edge_snaps_to_guide_and_layers_follow(self):
        import torch

        guide = torch.zeros(2, 40, 64, 3)
        guide[:, :, 32:] = 1.0
        mask = torch.zeros(2, 40, 64)
        mask[:, :, 28:] = 1.0
        layer = mask.clone()
        out, layers = nodes.OnCloudGuidedFilter().filter(guide, mask, 8, 1e-4, {"obj1": layer})
        self.assertEqual(tuple(out.shape), (2, 40, 64))
        self.assertEqual(list(layers), ["obj1"])
        self.assertTrue(torch.allclose(layers["obj1"], out))
        self.assertGreaterEqual(float(out.min()), 0.0)
        self.assertLessEqual(float(out.max()), 1.0)
        self.assertGreater(float(out[0, 20, 40]), 0.95)
        self.assertLess(float(out[0, 20, 10]), 0.05)
        self.assertLess(float(out[0, 20, 29]), float(mask[0, 20, 29]))

    def test_guide_above_one_is_clamped(self):
        import torch

        mask = torch.zeros(1, 24, 32)
        mask[:, :, 14:] = 1.0
        bright = torch.zeros(1, 24, 32, 3)
        bright[:, :, 16:] = 6.0
        unit = bright.clamp(0, 1)
        out_bright, _ = nodes.OnCloudGuidedFilter().filter(bright, mask, 8, 1e-4)
        out_unit, _ = nodes.OnCloudGuidedFilter().filter(unit, mask, 8, 1e-4)
        self.assertTrue(torch.equal(out_bright, out_unit))

    def test_with_layers_the_mask_is_the_max_of_the_filtered_layers(self):
        import torch

        guide = torch.rand(2, 24, 32, 3)
        left = torch.zeros(2, 24, 32)
        left[:, 4:20, 2:16] = 1.0
        right = torch.zeros(2, 24, 32)
        right[:, 4:20, 16:30] = 1.0
        mask = torch.maximum(left, right)
        out, layers = nodes.OnCloudGuidedFilter().filter(guide, mask, 8, 1e-4, {"obj1": left, "obj2": right})
        self.assertEqual(list(layers), ["obj1", "obj2"])
        self.assertTrue(torch.equal(out, torch.maximum(layers["obj1"], layers["obj2"])))
        alone, _ = nodes.OnCloudGuidedFilter().filter(guide, mask, 8, 1e-4)
        self.assertFalse(torch.equal(alone, out))
        self.assertTrue(torch.equal(nodes.OnCloudGuidedFilter().filter(guide, mask, 8, 1e-4, {})[0], alone))
        without_mask, _ = nodes.OnCloudGuidedFilter().filter(guide, layers={"obj1": left, "obj2": right})
        self.assertTrue(torch.equal(without_mask, out))

    def test_mask_must_be_the_union_of_the_layers(self):
        import torch

        guide = torch.zeros(1, 8, 8, 3)
        layer = torch.zeros(1, 8, 8)
        layer[:, 2:6, 2:6] = 1.0
        nodes.OnCloudGuidedFilter().filter(guide, layer + 5e-7 * (layer == 0), layers={"obj1": layer})
        with self.assertRaises(ValueError):
            nodes.OnCloudGuidedFilter().filter(guide, torch.ones(1, 8, 8), layers={"obj1": layer})

    def test_mask_or_layers_required(self):
        import torch

        with self.assertRaises(ValueError):
            nodes.OnCloudGuidedFilter().filter(torch.zeros(1, 8, 8, 3))
        with self.assertRaises(ValueError):
            nodes.OnCloudGuidedFilter().filter(torch.zeros(1, 8, 8, 3), layers={})
        self.assertIn("mask", nodes.OnCloudGuidedFilter.INPUT_TYPES()["optional"])

    def test_radius_scales_with_width_and_never_below_two(self):
        import torch

        seen = []

        def fake(guide, sources, radius, eps):
            seen.append(radius)
            return [torch.zeros(guide.shape[:3]) for _ in sources]

        with mock.patch.object(nodes, "_guided", fake):
            for width in (3840, 1920, 4096, 512):
                nodes.OnCloudGuidedFilter().filter(torch.zeros(1, 4, width, 3), torch.zeros(1, 4, width), 8, 1e-4)
        self.assertEqual(seen, [8, 4, 9, 2])

    def test_shape_mismatch_refused(self):
        import torch

        with self.assertRaises(ValueError):
            nodes.OnCloudGuidedFilter().filter(torch.zeros(2, 8, 8, 3), torch.zeros(2, 8, 9), 8, 1e-4)
        with self.assertRaises(ValueError):
            nodes.OnCloudGuidedFilter().filter(torch.zeros(2, 8, 8, 3), torch.zeros(2, 8, 8), 8, 1e-4, {"obj1": torch.zeros(1, 8, 8)})


@unittest.skipUnless(TORCH, "needs torch and numpy (run with the engine python)")
class RenderLayersTest(unittest.TestCase):
    def render(self, channels, layers, frames=2):
        import torch

        calls = []
        mask = torch.full((frames, 4, 6), 0.5)
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.object(exr, "write", lambda path, pixels, ch, pt, attrs, names=(): calls.append((os.path.basename(path), pixels, tuple(names)))):
                nodes.OnCloudRender().render(folder, "m", 1001, channels, "half", 4, mask=mask, layers=layers)
        return calls

    def test_layers_become_named_alpha_channels_in_key_order(self):
        import torch

        calls = self.render("a", {"obj1": torch.zeros(2, 4, 6), "obj2": torch.ones(2, 4, 6)})
        self.assertEqual([c[0] for c in calls], ["m.1001.exr", "m.1002.exr"])
        name, pixels, names = calls[0]
        self.assertEqual(names, ("obj1.A", "obj2.A"))
        self.assertEqual(pixels.shape, (4, 6, 3))
        self.assertEqual([float(pixels[0, 0, i]) for i in range(3)], [0.5, 0.0, 1.0])

    def test_without_layers_nothing_changes(self):
        calls = self.render("a", None)
        self.assertEqual(calls[0][1].shape, (4, 6, 1))
        self.assertEqual(calls[0][2], ())

    def test_layers_need_alpha_layout_and_matching_shape(self):
        import torch

        with self.assertRaises(ValueError):
            self.render("z", {"obj1": torch.zeros(2, 4, 6)})
        with self.assertRaises(ValueError):
            self.render("a", {"obj1": torch.zeros(3, 4, 6)})

    def test_empty_or_duplicate_layer_names_refused(self):
        import torch

        for key in ("", "  "):
            with self.assertRaises(ValueError):
                self.render("a", {key: torch.zeros(2, 4, 6)})
        with self.assertRaises(ValueError):
            exr.channel_names("a", ["obj1.A", "obj1.A"])
        with self.assertRaises(ValueError):
            exr.channel_names("a", ["A"])
        with self.assertRaises(ValueError):
            exr.channel_names("a", [""])
        self.assertEqual(exr.channel_names("a", ["obj1.A"]), ("A", "obj1.A"))

    def test_layers_stay_inside_the_job_root(self):
        import torch

        with tempfile.TemporaryDirectory() as root:
            with mock.patch.dict(os.environ, {"TESSERIS_COMFY_JOB_ROOT": root}):
                with self.assertRaises(ValueError):
                    self.render("a", {"obj1": torch.zeros(2, 4, 6)})

    @unittest.skipUnless(OIIO, "needs OpenImageIO (run with the engine python)")
    def test_written_file_carries_layer_channels(self):
        import OpenImageIO as oiio
        import torch

        with tempfile.TemporaryDirectory() as folder:
            nodes.OnCloudRender().render(folder, "m", 1001, "a", "half", 4, mask=torch.full((1, 4, 6), 0.5), layers={"obj1": torch.ones(1, 4, 6)})
            image = oiio.ImageInput.open(os.path.join(folder, "m.1001.exr"))
            spec = image.spec()
            image.close()
        self.assertEqual(list(spec.channelnames), ["A", "obj1.A"])
        self.assertEqual(spec.format, oiio.TypeDesc("half"))


if __name__ == "__main__":
    unittest.main()
