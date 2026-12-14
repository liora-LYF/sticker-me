---
name: sticker-me
description: 百变表情包 Sticker Me。用真人、宠物或已有 IP 参考图创作、修改、续做和打包系列聊天贴纸，展示十种风格，制作单张或批量透明循环 GIF。适用于表情包、sticker pack 和表情动图请求。
metadata:
  author: 刘易肥 / Super Liuyifei
  version: "1.0.0"
---
# 百变表情包

由你负责看图、创意、确认与工具调用，脚本负责文件和状态。执行前读 [命令说明](references/cli.md)，运行 doctor 并查宿主实际工具。项目 P 位于用户工作区，和技能目录分开。

- 展示风格时按 gallery.html 列出编号、名称和特点。若本地有展示图则一并展示，否则说明本版提供文字风格目录。明确风格则跳过选择，否则按主体推荐并等用户选择。编号、名称、自然语言均可。
- 续作先 status，多个候选只问项目名。已有作品单改只编辑指定文件，独立静图转 GIF 直接 new --single 进入分镜。已有 GIF 标准化用首帧建立项目再导入原动画。不得混用项目。
- 新建先 inspect，检查清晰度、遮挡、方向和完整性，new 归档。按 [创作](references/create.md) 看原图建档。仅读选中的 references/styles/Sxx.json 及本地存在的对应参考图。生成九项草案并逐项针对主题改写，展示策划供修改，明确直接生成才跳过策划确认。
- 用当前可用的带参考图生图或编辑工具逐张生成高清图。无工具则交付 prompts.json，等待回导。render 后展示合集和每张聊天图。修改只重做指定编号，调主图只改顺序。完成 [质检](references/qa.md) 并获得静态确认才执行 approve。仅静态可在此打包。
- 按 [动效](references/motion.md) 看每张实际图再 story。展示分镜，确认或明确要求自动执行后 approve 对应编号。调用可用工具并 animate。缺能力交付 motion.json 和导入方法。通过逐帧视觉复核才 review。按范围 pack 并返回实际文件链接、限制与未完成项。不可将参数通过当成视觉通过。
