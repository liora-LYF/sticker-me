import unittest, sys, tempfile, contextlib, io
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import studio as es
import planning
from media import *


class Studio(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.w = Path(temp.name)
        self.p = self.w / "work"
        self.src = []
        for i in range(10):
            im = Image.new("RGBA", (1024, 1024))
            im.paste((240, i * 25, 30, 255), (220, 220, 804, 800))
            p = self.w / f"{i}.png"
            im.save(p)
            self.src.append(p)

    def call(self, cmd, *args):
        with patch.object(sys, "argv", ["studio", cmd, str(self.p), *map(str, args)]):
            return es.main()

    def test_package(self):
        self.call("new", self.src[0], "--type", "human")
        self.call("plan", "--style", "S01")
        with self.assertRaises(ValueError):
            self.call("story")
        self.call("render", *[f"{i+1}={x}" for i, x in enumerate(self.src[:9])])
        old = self.call("status")
        self.call("render", "3=" + str(self.src[9]))
        new = self.call("status")
        self.assertEqual(
            [k for k, v in new["masters"].items() if old["masters"][k] != v], ["3"]
        )
        self.assertEqual(read(self.p / new["sheet"]).size, (1536, 2048))
        self.call("approve")
        self.call("story")
        self.assertEqual(
            len(set(x["prompt"] for x in self.call("status")["stories"].values())), 9
        )
        self.call("approve", "3")
        with self.assertRaises(ValueError):
            self.call("animate", "3")
        status = self.call("status")
        for h in status["history"]:
            if h["action"] in ("story", "plan"):
                jobs = es.load(self.p / h["version"] / "requests.json")
                self.assertEqual({j["task"] for j in jobs.values()}, {"prompt"})
        self.call("approve", *map(str, range(1, 10)))
        frames = self.w / "frames"
        frames.mkdir()
        for i, x in enumerate(self.src):
            shutil.copyfile(x, frames / f"{i}.png")
        self.call("animate", *[f"{i}={frames}" for i in range(1, 10)])
        self.assertEqual(len(self.call("status")["gif"]), 9)
        self.call("pack", "static")
        with es.zipfile.ZipFile(self.p / self.call("status")["lastPackage"]) as z:
            self.assertEqual(len(z.namelist()), 19)
        changes = self.w / "patch.json"
        es.save(changes, {"3": {"copy": "早"}})
        self.call("plan", "--custom", changes)
        d = self.call("status")
        self.assertFalse(d["approved"])
        self.assertNotIn("3", d["masters"])
        self.assertIn("早", d["plan"]["3"]["prompt"])

    def test_styles(self):
        root = self.w / "references/styles"
        root.mkdir(parents=True)
        for k in planning.registry():
            self.call("new", self.src[0], "--type", "pet")
            self.call("plan", "--style", k)
            d = self.call("status")
            self.assertEqual(len(d["plan"]), 9)
            self.assertEqual(len(set(i["beats"] for i in d["plan"].values())), 9)
            self.p = self.w / k
        es.save(root / "S11.json", planning.style("S01") | dict(id="S11"))
        shutil.copytree(ROOT / "templates", self.w / "templates")
        with patch.object(planning, "ROOT", self.w):
            self.call("new", self.src[0])
            self.call("plan", "--style", "S11")
            self.assertEqual(self.call("status")["style"], "S11")

    def test_single(self):
        self.call("new", self.src[0], "--single")
        f = self.w / "shots.json"
        es.save(f, {"1": dict(level="L1", effect="tilt")})
        self.call("story", "--custom", f)
        self.call("approve", "1")
        self.call("animate", "1")
        with self.assertRaises(ValueError):
            self.call("pack", "motion")
        self.call("review", "1")
        self.call("pack", "motion")
        self.assertTrue((self.p / self.call("status")["lastPackage"]).exists())

    def test_media(self):
        z = np.indices((120, 120)) // 6
        im = Image.fromarray(((z.sum(0) % 2) * 20 + 235).astype("uint8")).convert(
            "RGBA"
        )
        self.assertTrue(check_board(im))
        mask = self.w / "mask.png"
        m = Image.new("L", im.size)
        m.paste(255, (20, 20, 90, 90))
        m.putpixel((19, 20), 100)
        m.save(mask)
        im = prepare(im, mask)
        self.assertEqual(im.getpixel((19, 20))[3], 100)
        validate(prepare(im, stroke=3), "alpha")
        target = self.w / "g.gif"
        layer = self.w / "layer.png"
        im.save(layer)
        frames = animate(self.src[0], "wiggle", 32, layer)
        encode(frames, target, 16)
        self.assertEqual(gifqa(target, "alpha")["duration_ms"], 2000)
        self.assertEqual(len(imported(target, 30)), 30)
        with self.assertRaises(ValueError):
            gifqa(target, "alpha", 1)

    @unittest.skipUnless(ffmpeg(), "optional FFmpeg")
    def test_video(self):
        video = self.w / "v.mp4"
        subprocess.run(
            [
                ffmpeg(),
                "-loglevel",
                "error",
                "-f",
                "lavfi",
                "-i",
                "testsrc=size=128x128:duration=2",
                "-pix_fmt",
                "yuv420p",
                str(video),
            ],
            check=True,
        )
        p = self.w / "g.gif"
        encode(imported(video, 32), p, 16)
        self.assertEqual(gifqa(p, "scene")["frames"], 32)
