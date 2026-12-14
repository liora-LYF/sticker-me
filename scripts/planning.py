from media import ROOT, json, require
from html import escape


def registry():
    return {p.stem: p for p in sorted((ROOT / "references/styles").glob("S*.json"))}


def style(k):
    return json.loads(registry()[k].read_text())


def gallery():
    from pathlib import Path

    out = [
        "<!doctype html><meta charset=utf-8><title>Sticker Me | 百变表情包</title><style>body{font:16px system-ui;background:#faf7f2;margin:5%}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:25px}img{width:100%;border-radius:12px}small{color:#9c423b}</style><h1>百变表情包 · Sticker Me</h1><main>"
    ]
    for k in registry():
        s = style(k)
        pic = s["preview"]
        out.append(
            "<article>"
            + (
                f'<a href="{escape(pic)}"><img src="{escape(pic)}"></a>'
                if (ROOT / pic).exists()
                else "图例待授权"
            )
            + f'<h3><small>{k}</small>　{escape(s["name"])}</h3>{escape(s["look"])}</article>'
        )
    return "".join(out) + "</main>"


beats = """问候|Hii|开心|4|弯眼露齿|侧身挥手|晨光|射线|手在肩边/招手两次/指尖停在最高处/沿小弧收回
回应|OK|笃定|2|抬眉抿嘴|举手敬礼|便签|对勾|直视/抬手到眉侧/点头定住/手落回桌面
接梗|HAHA|爆笑|5|闭眼大笑|后仰捂肚|纸巾|泪珠|忍笑/肩膀抖两下/后仰笑出泪/拭泪坐直
追问|WHAT|惊讶|4|圆眼张嘴|歪头探近|放大镜|问号|低头/突然抬眼/凑近瞪圆眼/疑惑缩回
安慰|HUG|温柔|2|垂眼微笑|搂紧靠垫|心形靠垫|小心|张开双臂/环住靠垫/挤出褶皱/缓缓松开
暂停|WAIT|着急|3|眉尾上扬|伸掌拦停|沙漏|短线|看向一侧/急转身/掌心停在镜头前/收掌回望
请求|PLEASE|期待|3|眼角下垂|合掌前倾|小花|星光|双手分开/指尖相碰/低头鞠躬/直起分手
庆祝|NICE|兴奋|5|咧嘴挑眉|双臂举高|彩带|金星|屈膝蓄力/蹬地举臂/空中停半拍/弯膝落地
结束|ZZZ|困倦|1|半闭眼打哈欠|伏桌枕臂|枕头|月亮|勉强撑头/眼皮垂下/头落枕头/轻弹撑起""".splitlines()


def identity(d):
    return (
        "以项目原图为唯一身份依据，锁定"
        + d["identity"]["locked"]
        + "，表现方式"
        + d["identity"]["render"]
        + "，可变"
        + d["identity"]["free"]
    )


def plan(d, custom=None):
    s = style(d["style"])
    theme = d["theme"]
    themes = json.loads((ROOT / "templates/themes.json").read_text())
    words = themes.get(theme, themes["高频日常聊天"]).split()
    out = {}
    for j, line in enumerate(beats):
        key = str(j + 1)
        scene, en, emotion, power, face, action, prop, fx, beat = line.split("|")
        if d["type"] == "pet":
            action = (
                action.replace("手", "爪").replace("掌", "爪").replace("臂", "前爪")
            )
            beat = beat.replace("手", "爪").replace("掌", "爪").replace("臂", "前爪")
        if d["style"] == "S03":
            action = (
                "头部特写，"
                + [
                    "微偏",
                    "轻点头",
                    "仰头",
                    "探近",
                    "低头",
                    "转脸",
                    "仰视",
                    "抬下巴",
                    "垂头",
                ][j]
            )
            prop = "无"
            beat = f"平视/{action}/{face}/回正"
        caption = words[j]
        if theme == "高频日常聊天" and s["language"] == "zh":
            caption = (
                {
                    "S01": "来啦",
                    "S02": "嗨～",
                    "S03": "醒了",
                    "S04": "早！",
                    "S07": "上线啦",
                    "S08": "探个头",
                }.get(d["style"], caption)
                if not j
                else caption
            )
        item = dict(
            id=key,
            name=caption,
            scene=theme + "·" + scene,
            emotion=emotion,
            intensity=int(power),
            copy={"none": "", "zh": caption, "en": en}[s["language"]],
            face=face,
            action=action,
            prop=prop,
            fx="无" if s["language"] == "none" or d["style"] == "S03" else fx,
            composition=s["look"] + "，重心" + ["偏左", "居中", "偏右"][j % 3],
            color=s["lettering"],
            beats=beat,
            negative=s["negative"] + "，禁止串脸、镜像、额外文字、裁边、肢体重复",
        )
        if s.get("scenes"):
            item["action"], item["prop"], item["beats"] = s["scenes"][j].split("|")
        if custom:
            item.update(custom[key])
        out[key] = refresh(d, key, item)
    return out


def refresh(d, key, item):
    s = style(d["style"])
    item["id"] = key
    shot = json.dumps(
        {
            k: v
            for k, v in item.items()
            if k not in ["id", "beats", "negative", "prompt", "name"]
        },
        ensure_ascii=False,
    )
    item["prompt"] = (
        s["static"].format(identity=identity(d), shot=shot)
        + "。仅抄写copy字段，空则无字。避免"
        + item["negative"]
    )
    return item


def motion(d, key, changes):
    a = d["plan"][key]
    s = style(d["style"]) if d["style"] else None
    m = dict(
        concept=a["scene"] + " · " + a["action"],
        emotion=a["emotion"],
        analysis=a["face"] + "，" + a["prop"] + "，" + a["fx"],
        keyframes=dict(zip(["0%", "30%", "55%", "100%"], a["beats"].split("/"))),
        amplitude=f"主动作约{3*a['intensity']}%画宽",
        rhythm="蓄势，快入慢出，峰值停两帧",
        seconds=round(2.7 - 0.2 * a["intensity"], 1),
        loop="末帧回到起势，去掉重复端点",
        hold="锁定文字「" + a["copy"] + "」、服饰、背景、机位和未参与动作的道具",
        level="L4" if d["mode"] == "scene" else "L3",
    )
    m.update(changes)
    template = s["motion"] if s else "依照输入贴纸。{identity}。{story}"
    m["prompt"] = (
        template.format(identity=identity(d), story=json.dumps(m, ensure_ascii=False))
        + "。保持原画比例和透明策略，禁止变脸、闪烁、增肢、改字。"
    )
    return m
