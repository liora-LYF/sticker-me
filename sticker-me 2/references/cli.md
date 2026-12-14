# 本地命令

以下每行前加 python scripts/studio.py，工作目录为技能根。P 和素材路径由调用者解析为工作区路径。参数先位置后选项。JSON 用 UTF-8。项目串行操作，每次成功写独立版本，失败可能留下未引用的工作文件。status 显示当前全部状态，history 对应各版本下 state.json。恢复旧版时先复制整个项目到新位置，仅在副本把该快照复制为 project.json。

```
doctor
gallery
inspect A.png B.jpg
new P A.png B.jpg --type human
plan P --style S01 --theme 职场打工 --identity identity.json
plan P --custom changes.json
status P
render P 1=a.png 2=b.png --tool host-image
render P 3=c.png --mask matte.png --stroke 8
render P --custom order.json --gap 16
approve P
pack P static
story P 3 5 --custom shots.json
approve P 3 5
animate P 3=frames 5=movie.mp4 --fps 16 --limit 1500000
review P 3 5
pack P motion 3 5
pack P all
```

编号为正整数字符串。render 可一次导入全部九张或分次，齐全后自动出合集。只替换一张直接 render P 5=new.png。修改策划用 changes.json 如 {"5":{"copy":"抱紧","action":"双臂抱紧靠枕"}}，该编号旧输出仅保留在历史。order.json 是九个编号的数组，第一个为主图。新增用新编号提交完整策划字段，单页可选任意九张。整套扩展、换风格或主题用 new 建新目录，带同组 sources 与导出的 identity，再 plan。保留旧项目。静态确认用无编号 approve。story 省略编号生成全部，重写会清除相关动态审核。pack all 默认含当前所有 GIF，部分交付显式列编号。只在确认后打包。

独立模式用 new P sticker.png --single，再 story P 1 --custom shots.json，approve P 1，animate P 1，review P 1，pack P motion 1。独立改图用宿主编辑原图，再 inspect 与 extract 取完整范围或调用 media.square 缩放，另存版本。extract SOURCE boxes.json NEWDIR [--mask M] 按 [[左,上,右,下],...] 原像素框提取，右下不含。遮罩与原图同尺寸，白保留黑去除，灰为部分透明。不能直接去白。棋盘纹先确认区域，必要时用编辑工具获得遮罩，检查外围连通区和发丝，复杂重叠优先重制。提取样张不可放大冒充母版。

## 生成适配

在 new、plan 或 story 加 --host host.json（例 {"vision":true,"reference":true,"video":false}）。按 doctor 的 host 字段只登记实际核实的布尔值，未核实留空。requests.json 的 inputs 相对项目，styleGuide 相对技能，值为 null 时跳过风格图，仅使用文字规范与用户原图。Agent 读取本轮任务并映射到宿主工具，reference 绑定身份图、prompt、透明策略与尺寸，风格图可独立标为弱参考。video/multiframe/edit 绑定已确认母版和时长，local 走 animate，prompt 输出给外部生成。工具失败回退到提示词。新增供应商只需按此约定映射输入，把返回文件路径交给 render 或 animate。脚本自身不发网络请求。
