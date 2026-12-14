# 百变表情包 · Sticker Me

V1.0.0　刘易肥 / Super Liuyifei　·　Skill ID `sticker-me`

给有图片理解和文件工具的 Agent 使用。从照片、原创角色或已有表情出发，建立可复用的身份档案，按主题写九个情绪镜头，再生成贴纸、合集和带分镜的循环动图。也可以只改一张或单独做 GIF。

## 快速体验

安装后上传一张自己的照片，发送「$sticker-me 用这张照片做九款日常表情，先让我选风格」。也可以上传一张已有贴纸，发送「$sticker-me 把这张做成两秒循环 GIF，先给我分镜」。

仓库包含十套文字风格配置和本地处理脚本。看图、生图与复杂动画需要宿主提供相应能力。没有生成工具时，仍可导出提示词并回导作品。

## 安装

使用 Python 3.10+，建议 3.12。从 GitHub 下载 ZIP 并解压，若目录名带有分支后缀，请将含 SKILL.md 的目录改名为 `sticker-me`。将该目录放在用户的 `~/.agents/skills/` 或仓库的 `.agents/skills/` 下，避免重复嵌套。已有同名版本先备份。其他兼容宿主按其 Skill 目录约定放置。进入技能目录，使用 Agent 可调用的解释器运行下列命令。虚拟环境可放在技能外。

```sh
python3 -m pip install -r requirements.txt
python3 scripts/studio.py doctor
python3 -m unittest discover -s tests -v
```

视频可选安装系统 FFmpeg 或用同一解释器安装 imageio-ffmpeg。重新打开会话，输入「$sticker-me 展示全部风格」。参见 [Codex Skills](https://developers.openai.com/codex/skills/) 与 [Agent Skills](https://agentskills.io/specification)。

## 选风格

下载后用浏览器打开 [风格目录](gallery.html)。本仓库不附人像、宠物原片或示例图。若有自己获授权的图片，可按编号放入 `assets/style-previews/S01.png` 和 `assets/style-references/S01.png` 等位置，再运行 `python3 scripts/studio.py gallery`。

|编号|方向|看点|
|---|---|---|
|S01|高能漫画·真人情绪贴纸|红黑对白和立体符号|
|S02|甜酷写真·元气贴纸|柔光写真和糖果字|
|S03|日杂剪贴·微表情|微表情配撕纸字|
|S04|Y2K波普·大头写真|广角前伸和户外场景|
|S05|复古人偶·冷幽默剧场|实体人偶与微缩布景|
|S06|萌宠Emoji·魔性合成|真实主体和黄色手势|
|S07|软萌分身·迷你剧场|两头身角色与生活道具|
|S08|软萌猫团·韩系手绘|短爪、点眼和奶油色|
|S09|拟人萌宠·生活剧场|真实毛发和日常反差|
|S10|萌宠写真·波普情绪贴纸|波浪色块与英文弧字|

## 从第一张到交付

1. 「帮我用我家猫的这几张照片做一套职场打工表情包，选第9种。」Agent 检查素材、建项目、锁定身份，给出九项方案。可先要求看一张身份试样。
2. 「按方案做静态图。」宿主逐张生成，导入母版，检查白边、错字与风格，再排合集。「第5张只改文案」「第6张放左上角」均保留其他母版。保留身份换风格或再加一套时新开项目。
3. 「静态确认，先打包。只给第3、5张策划动图。」看分镜后说「按方案做这两张 GIF」。逐帧复核后可单独或合并打包。已有静图可直接说「把这张做成2秒轻摇的透明 GIF」。
4. 「继续上次的咖啡猫项目」会读取 project.json。移动项目请连同版本目录一起移动。完整命令、修改、扩展、回导协议见 [CLI](references/cli.md)。

默认每套包含 9 张至少 1024 方形 PNG 母版、9 张 240 方形 PNG 和一张 1536×2048 合集。场景保留背景，其余外围透明。动图按指定范围输出 240 方形 GIF、1.5 至 3 秒、12 至 20 FPS 采样、无限循环和本地 HTML 预览。解压后保留 gif 子目录。ZIP 不含身份档案、提示词和原始输入。

## 能力与常见问题

- 没有图像工具时仍可生成策划和 prompts.json。用外部工具附上项目原图生成，再 render。程序不会自动购买 API 或下载模型。
- 没有视频工具时可做整枚或图层动画。眨眼、肢体、复杂交互需要宿主编辑、多帧或视频能力，否则使用 motion.json 在外部生成并导回。详见 [动效](references/motion.md)。
- 背景报错时检查是否把灰白棋盘画进图中。检测是局部启发式，可能误判或漏检。使用人工复核遮罩或重新生成，不能直接删除白色。GIF 不保留半透明。小图不能通过放大变成高清母版。
- 项目已存在时用 status。一次只让一个进程写项目。已确认作品的历史版本保留在磁盘，需要自行管理容量。审核标志依赖 Agent 如实登记，身份、文案、连续性仍须 [视觉复核](references/qa.md)。
- 脚本只生成起稿。自定义主题和单张动画依赖 Agent 看图改写，不能将默认镜头当成实际识别结果。无网络也可用本地处理和已导入的素材。

## 修改与新增风格

修改 references/styles 下相应 JSON 的 look、lettering、negative、static 和 motion。保留模板变量 {identity}、{shot}、{story} 及单图模式 alpha 或 scene。background 是合集色。language 取 zh、en 或 none。可选 scenes 为九条“动作|道具|起/承/峰/回”。修改后新建项目以免旧稿混用。

新增时复制 S01.json 为 S11.json，改 id、名称和所有视觉字段。将获授权的展示图和原稿分别放入 assets/style-previews/S11.png 与 assets/style-references/S11.png，更新 JSON 中的 preview 与 reference。运行 `python3 scripts/studio.py gallery` 重建画册并运行测试。文件名自动注册，固定总览图只列最初十种，后续看 HTML。尺寸、间距、量化参数在 templates/settings.json，主题在 templates/themes.json。

## 隐私与授权

个人安装版的样张仅供本地学习设计语言，不能默认复制样张身份、品牌或配饰。项目请放在仓库外。上传至宿主模型前注意其数据处理设置。公开版默认忽略图片，只有在作者明确同意后才能按文件加入。发布前审查暂存区、图像元数据、密钥和授权。代码、图片及其他资产的许可证均待作者确认，本仓库未授予额外许可。

详见 [实测记录](TESTING.md)。
