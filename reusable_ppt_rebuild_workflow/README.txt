Image2 图片页复刻为可编辑 PPTX 的复用流程
================================================

适用场景
--------
把一张 Image2 / 截图 / 美化图里的 PPT 页面，重建成高质量、16:9、可编辑 PPTX。

固定原则
--------
1. 不把原图作为整页背景。
2. 输出统一使用 16:9，默认 1600 x 900。
3. 中文字体统一使用 Microsoft YaHei / 微软雅黑。
4. 标题、正文、表格文字、金额、编号都必须是 PPT 原生文本框。
5. 表格、边框、虚线框、标题条、底色、卡片、分隔线尽量用 PPT 原生 Shape。
6. 表格内部的小图标可忽略；表格外的图标和复杂插画用 image2 单独生成，然后去背景成透明 PNG 后插入。
7. 每页生成后必须导出预览图并导入成品 PPTX 再检查一次。

推荐目录
--------
每一页用一个独立任务目录：

  work/presentations/<task-slug>/tmp/
    assets/              # 透明图标和插画
    preview/             # 生成前预览
    qa/final-import/     # 导入成品后的预览和 layout
    build-<task>.mjs     # 本页构建脚本
    qa-import-final.mjs  # 导入检查脚本
    source-notes.txt     # 复刻说明和数据核对

最终 PPTX 放到：

  outputs/<中文文件名>_16比9可编辑版.pptx

一次完整工作流
--------------
1. 读图
   - 确认源图尺寸和比例。
   - 即使源图不是 16:9，也按 1600 x 900 重新映射。
   - 列出页面区域：标题、说明、表格、卡片、插图、金额、占位框。

2. 内容识别
   - 人工核对所有中文文本、金额、表格行列。
   - 对金额做加总校验，例如 112.5 + 30 + 122 + 42.5 + 119.8 + 30 = 456.8。
   - 美化图文字可能有错时，以原 PPT 或明确逻辑为准。

3. 素材规划
   - 表格内图标忽略。
   - 表格外图标、插画、金额图标、徽章等列成素材清单。
   - 每个素材单独用 image2 生成，提示词要求纯色 #ff00ff 背景、无文字、无水印、无阴影。

4. 素材透明化
   - 把 image2 生成图复制到 tmp/assets。
   - 用 remove_chroma_key.py 去掉 #ff00ff。
   - 检查 PNG 是否是 Format32bppArgb，四角 alpha 是否为 0。

5. PPT 构建
   - 使用 @oai/artifact-tool 的 ES module JS 脚本。
   - 先建白底和大结构，再放标题/卡片/表格/图片。
   - 文本用 helper 函数统一字体、字号、颜色。
   - 表格用 shape + textbox 重绘，线条清楚。

6. 首轮预览
   - 导出 preview/*.png。
   - 人眼检查：是否像原图，是否 16:9，文字是否换行异常，图标是否有白边。
   - 有问题就调坐标、宽度、字号、行距。

7. 成品导入检查
   - 导出 PPTX 后，再用 artifact-tool importPptx 导入成品。
   - 导出 qa/final-import/final-import-slide-01.png。
   - 检查导入后是否变形、缺字、裁切。

8. 包结构 QA
   - 检查 slide size 是否为 15240000 x 8572500 EMU。
   - 检查 slide 数、media 数、shape 数、picture 数、text run 数。
   - 扫 layout JSON：overflow / clip / outOfBounds 都应为 0。

9. 交付
   - 只给最终 PPTX 链接。
   - 简要说明：源图未作为背景、文本可编辑、表格可编辑、图标为生成透明素材、QA 通过。

常用命令顺序
------------
1. 初始化当前页 tmp 目录：

  powershell -ExecutionPolicy Bypass -File reusable_ppt_rebuild_workflow/scripts/setup-artifact-tool.ps1 `
    -Workspace "$PWD\work\presentations\<task-slug>\tmp"

2. 准备透明素材：

  powershell -ExecutionPolicy Bypass -File reusable_ppt_rebuild_workflow/scripts/prepare-chroma-assets.ps1 `
    -AssetDir "$PWD\work\presentations\<task-slug>\tmp\assets" `
    -Inputs "C:\path\a.png","C:\path\b.png" `
    -Names "icon-a","illustration-b"

3. 复制模板脚本，改里面的文本、坐标、表格数据：

  reusable_ppt_rebuild_workflow/templates/build-editable-slide-template.mjs

4. 运行构建脚本：

  node `
    "$PWD\work\presentations\<task-slug>\tmp\build-<task>.mjs"

5. 检查 PPTX 包结构：

  powershell -ExecutionPolicy Bypass -File reusable_ppt_rebuild_workflow/scripts/qa-pptx.ps1 `
    -Pptx "$PWD\outputs\<file>.pptx"

6. 看预览图：

  work/presentations/<task-slug>/tmp/preview/*.png
  work/presentations/<task-slug>/tmp/qa/final-import/*.png

可复制的交付说明
----------------
已完成本页可编辑 PPT 重构。已检查：标准 16:9、源图未作为背景、文字和表格均可编辑，表格外图标/插画为重新生成的透明素材，导入后无文字溢出或裁切。
