import argparse, uuid, zipfile, sys, os
from media import *
from planning import gallery, style, plan, motion, registry, refresh


def save(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf8")


def load(p):
    return json.loads(Path(p).read_text(encoding="utf8"))


def capabilities():
    return dict(
        python=sys.version.split()[0],
        ffmpeg=bool(ffmpeg()),
        pillow=Image.__version__,
        host={
            k: "unknown"
            for k in "vision generate reference edit alphaAI multiframe video".split()
        },
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "command",
        choices="doctor gallery inspect extract new status plan render approve story animate review pack".split(),
    )
    parser.add_argument("args", nargs="*")
    for k in "style theme type identity custom tool mask overlay limit host".split():
        parser.add_argument("--" + k)
    parser.add_argument("--single", action="store_true")
    parser.add_argument(
        "--effect", choices=["import", "tilt", "bounce", "focus", "rise", "wiggle"]
    )
    for k, default in dict(stroke=0, gap=None, fps=C["fps"]).items():
        parser.add_argument("--" + k, type=int, default=default)
    a = parser.parse_args()
    cmd = a.command
    args = a.args
    if cmd == "doctor":
        return capabilities()
    if cmd == "gallery":
        (ROOT / "gallery.html").write_text(gallery(), encoding="utf8")
        return list(registry())
    if cmd == "inspect":
        return [inspect(x) for x in args]
    if cmd == "extract":
        src, boxes, dest = args
        im = prepare(read(src), a.mask, a.stroke)
        out = Path(dest)
        out.mkdir()
        for i, (x, y, r, b) in enumerate(load(boxes), 1):
            require(0 <= x < r <= im.width and 0 <= y < b <= im.height, "bounds")
            im.crop((x, y, r, b)).save(out / f"{i:02}.png")
        return dest
    root = Path(args.pop(0))
    state = root / "project.json"
    if cmd == "new":
        require(args and (not a.single or len(args) == 1), "references required")
        info = [inspect(x) for x in args]
        root.mkdir(parents=True)
        (root / "sources").mkdir()
        refs = []
        for i, x in enumerate(args):
            name = f"sources/{i}{Path(x).suffix.lower()}"
            shutil.copyfile(x, root / name)
            refs.append(name)
        d = dict(
            id=uuid.uuid4().hex,
            name=root.name,
            type=a.type or "ip",
            refs=refs,
            inputQA=info,
            style=None,
            theme=a.theme or "高频日常聊天",
            history=[],
            single=a.single,
            identity=dict(
                locked="保持原图全部辨识特征", render="依照原图", free="仅动作"
            ),
            plan={},
            masters={},
            chat={},
            gif={},
            stories={},
            qa={},
            approved=False,
            approvedStories=[],
            reviewed=[],
            tools=capabilities(),
            order=[],
        )
        if a.single:
            d["mode"] = "alpha" if info[0]["transparent"] else "scene"
            d["masters"]["1"] = refs[0]
            d["approved"] = True
            d["plan"]["1"] = dict(
                scene="已有贴纸",
                action="依原图",
                face="原表情",
                prop="原道具",
                fx="原辅助元素",
                copy="",
                emotion="依原图",
                intensity=3,
                beats="原位/蓄势/表达/复位",
            )
    else:
        d = load(state)
    if cmd == "status":
        return d
    if a.host:
        host = load(a.host)
        require(
            set(host) <= set(d["tools"]["host"])
            and all(isinstance(x, bool) for x in host.values()),
            "host flags",
        )
        d["tools"]["host"].update(host)
    if a.gap is None:
        a.gap = d.get("gap", C["gap"])
    if cmd not in ("pack", "review"):
        d.pop("lastPackage", None)
    version = f'v{len(d["history"])+1:03}-{uuid.uuid4().hex[:6]}'
    folder = root / version
    folder.mkdir()

    def rel(p):
        return str(p.relative_to(root).as_posix())

    def invalidate(k):
        for field in ("approvedStories", "reviewed"):
            if k in d[field]:
                d[field].remove(k)
        d["gif"].pop(k, None)
        d["qa"].pop("gif" + k, None)

    if cmd == "plan":
        require(not d["single"], "use story")
        k = a.style or d["style"]
        s = style(k)
        require(not d["masters"] or k == d["style"], "fork with new before switching")
        require(
            not d["masters"] or not (a.identity or a.theme),
            "fork before changing identity/theme",
        )
        if a.identity:
            d["identity"] = load(a.identity)
        require(d["identity"]["locked"], "identity")
        d.update(style=k, mode=s["mode"], theme=a.theme or d["theme"])
        custom = load(a.custom) if a.custom else {}
        if not d["plan"] or (not d["masters"] and (a.theme or a.identity or a.style)):
            d["plan"] = plan(d)
        if custom:
            d["approved"] = False
        for key, patch in custom.items():
            if key in d["plan"] and key in d["masters"]:
                for f in ("masters", "chat", "stories"):
                    d[f].pop(key, None)
                invalidate(key)
                d["approved"] = False
                d.pop("sheet", None)
                d["qa"].pop(key, None)
            require(
                key.isdecimal() and str(int(key)) == key and int(key) > 0, "positive ID"
            )
            base = d["plan"].get(key, d["plan"]["1"]).copy()
            base.update(patch)
            d["plan"][key] = refresh(d, key, base)
        if not d["order"]:
            d["order"] = list(d["plan"])[:9]
        save(folder / "prompts.json", d["plan"])
        jobs = {}
        for key in custom or d["plan"]:
            host = d["tools"]["host"]
            jobs[key] = dict(
                task="reference" if host["reference"] is True else "prompt",
                inputs=d["refs"],
                styleGuide=s["reference"] if (ROOT / s["reference"]).is_file() else None,
                prompt=d["plan"][key]["prompt"],
                transparent=d["mode"] == "alpha",
                size=C["master"],
            )
        save(folder / "requests.json", jobs)
    if cmd == "render":
        require(not d["single"] and d["plan"], "plan first")
        require(args or a.custom or "sheet" in d, "missing inputs")
        require(not a.mask or len(args) == 1, "one mask per import")
        for entry in args:
            k, x = entry.split("=", 1)
            require(k in d["plan"] and k.isdecimal(), "id")
            im = prepare(read(x), a.mask, a.stroke)
            validate(im, d["mode"])
            require(max(read(x).size) >= C["master"], "source below HD")
            im = square(
                im,
                max(im.size),
                bg=style(d["style"])["background"] if d["mode"] == "scene" else None,
            )
            thumb = square(im, C["chat"])
            digest = hashlib.sha256(thumb.tobytes()).hexdigest()
            require(
                all(
                    v.get("digest") != digest for idx, v in d["qa"].items() if idx != k
                ),
                "duplicate",
            )
            for field, img in [("masters", im), ("chat", thumb)]:
                p = folder / f"{field}-{int(k):02}.png"
                img.save(p)
                validate(read(p), d["mode"])
                d[field][k] = rel(p)
            d["qa"][k] = inspect(p) | dict(digest=digest, master=im.size)
            invalidate(k)
            d["stories"].pop(k, None)
        d["approved"] = False
        if a.custom:
            d["order"] = list(map(str, load(a.custom)))
        order = d["order"]
        require(
            len(set(order)) == len(order) == 9 and set(order) <= set(d["plan"]), "order"
        )
        if set(order) <= set(d["masters"]):
            sheet = layout(
                [root / d["masters"][k] for k in order],
                style(d["style"])["background"],
                a.gap,
            )
            p = folder / "sheet.png"
            sheet.save(p)
            d["sheet"] = rel(p)
            d["gap"] = a.gap
    if cmd == "approve":
        if not args:
            require(
                "sheet" in d and d["masters"].keys() == d["plan"].keys(),
                "missing static",
            )
            d["approved"] = True
        else:
            require(set(args) <= set(d["stories"]), "missing stories")
            d["approvedStories"] = sorted(set(args + d["approvedStories"]))
    if cmd == "story":
        require(d["approved"], "confirm static first")
        patches = load(a.custom) if a.custom else {}
        for k in args or list(d["masters"]):
            invalidate(k)
            d["stories"][k] = motion(d, k, patches.get(k, {}))
        save(folder / "motion.json", d["stories"])
        host = d["tools"]["host"]
        jobs = {}
        for k in args or list(d["masters"]):
            m = d["stories"][k]
            route = (
                "local"
                if m["level"] in ("L1", "L2")
                else next(
                    (q for q in ("video", "multiframe", "edit") if host[q] is True),
                    "prompt",
                )
            )
            jobs[k] = dict(
                task=route,
                inputs=[d["masters"][k], *d["refs"]],
                prompt=m["prompt"],
                seconds=m["seconds"],
                mode=d["mode"],
            )
        save(folder / "requests.json", jobs)
    if cmd == "animate":
        require(args or d["approvedStories"], "no IDs")
        require(d["approved"] and 12 <= a.fps <= 20, "approval or fps")
        for entry in args or d["approvedStories"]:
            k, sep, x = entry.partition("=")
            require(k in d["approvedStories"], "confirm story")
            m = d["stories"][k]
            effect = a.effect or m.get("effect", "import")
            require(
                sep or effect != "import",
                "import video or PNG frames for complex motion",
            )
            require(
                effect in ("import", "tilt", "bounce", "focus", "rise", "wiggle"),
                "effect",
            )
            require(
                effect == "import"
                or (
                    m["level"] == "L1"
                    and (
                        (effect == "focus" and d["mode"] == "scene")
                        or (effect in ["tilt", "bounce"] and d["mode"] == "alpha")
                    )
                )
                or (m["level"] == "L2" and effect in ["rise", "wiggle"] and a.overlay),
                "match layer and level",
            )
            seconds = m["seconds"]
            require(1.5 <= seconds <= 3, "seconds")
            frames = animate(
                Path(x) if sep else root / d["masters"][k],
                effect,
                round(seconds * a.fps),
                a.overlay,
            )
            p = folder / f"motion-{int(k):02}.gif"
            limit = int(a.limit) if a.limit else None
            encode(frames, p, a.fps, limit)
            result = gifqa(p, d["mode"], limit)
            invalidate(k)
            d["gif"][k] = rel(p)
            d["qa"]["gif" + k] = result | dict(effect=effect, limit=limit)
    if cmd == "review":
        require(args and set(args) <= set(d["gif"]), "review ids")
        d["reviewed"] = sorted(set(args + d["reviewed"]))
    if cmd == "pack":
        kind = args.pop(0)
        require(kind in ["static", "motion", "all"], "pack kind")
        files = {}
        if kind != "motion":
            require(d["approved"] and not d["single"], "approve first")
            files["sheet.png"] = root / d["sheet"]
            expected = layout(
                [root / d["masters"][k] for k in d["order"]],
                style(d["style"])["background"],
                d["gap"],
            )
            require(
                expected.tobytes() == read(files["sheet.png"]).convert("RGB").tobytes(),
                "sheet mismatch",
            )
            for k, path in d["masters"].items():
                master = read(root / path)
                chat = read(root / d["chat"][k])
                validate(master, d["mode"])
                validate(chat, d["mode"])
                require(
                    master.width == master.height >= C["master"]
                    and chat.size == (C["chat"],) * 2
                    and square(master, C["chat"]).tobytes() == chat.tobytes(),
                    "static mismatch",
                )
                files[f"masters/{int(k):02}.png"] = root / path
                files[f"chat/{int(k):02}.png"] = root / d["chat"][k]
        if kind != "static":
            ids = args or list(d["gif"])
            require(ids and set(ids) <= set(d["reviewed"]), "review GIFs first")
            html = "<meta charset=utf-8><title>Sticker Me</title><style>body{background:#eee}img{margin:10px}img:hover{background:#333}</style>"
            for k in ids:
                p = root / d["gif"][k]
                gifqa(p, d["mode"], d["qa"]["gif" + k]["limit"])
                name = f"gif/{int(k):02}.gif"
                files[name] = p
                html += f'<img src="{name}" alt="{k}">'
            (folder / "gif").mkdir()
            for name, p in files.items():
                if name.startswith("gif/"):
                    shutil.copyfile(p, folder / name)
            (folder / "preview.html").write_text(html, encoding="utf8")
            files["preview.html"] = folder / "preview.html"
        pkg = folder / (kind + ".zip")
        with zipfile.ZipFile(pkg, "x", zipfile.ZIP_DEFLATED) as z:
            for name, p in files.items():
                z.write(p, name)
        with zipfile.ZipFile(pkg) as z:
            require(z.testzip() == None, "archive error")
        d["lastPackage"] = rel(pkg)
    d["stage"] = cmd
    d["history"].append(
        dict(
            version=version,
            action=cmd,
            tool=a.tool or "local",
            ids=[x.split("=")[0] for x in args if x.split("=")[0].isdigit()],
        )
    )
    save(folder / "state.json", d)
    save(folder / "next.json", d)
    os.replace(folder / "next.json", state)
    return dict(project=d["id"], version=version, stage=cmd)


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
