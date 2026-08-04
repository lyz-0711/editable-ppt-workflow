# 可复用图标库

这里保存 PPT 工作流中可独立复用的图标成品。整页渲染图、照片、图标母版、抠图中间文件、`raw/src/chroma/alpha` 文件和联系表不进入正式库。

## 目录

- `inbox/`：每批由 Codex、Image2 或 GitHub 工作流生成的新素材先放这里。
- `batch-request.example.json`：一次生成几十个同主题素材时使用的请求模板。
- `images/<category>/`：通过内容哈希去重后的正式素材。
- `themeable/<category>/`：由真实 SVG 路径组成的单色版本，可在 PowerPoint 中整体换色；不嵌入 PNG。
- `manifest.json`：可检索清单，包含分类、标签、来源、尺寸、哈希、使用次数和保留等级。
- `category-index.json`：按分类和保留等级生成的轻量索引。
- `duplicates.json`：重复素材记录；重复文件不会再次复制。
- `previews/icon-contact-sheet.png`：人工挑错用的总览图。
- `previews/themeable-icon-contact-sheet.html/png`：同一 SVG 使用三种颜色的实际渲染对照。
- `previews/themeable-qa.json`：SVG 路径、三色渲染和 PowerPoint 保存重开验证结果。
- `quarantine/`：清理时的可恢复隔离区，不直接永久删除。

## 三个保留等级

- `temporary`：新入库或偶尔使用；连续 90 天未使用时进入清理候选。
- `reusable`：累计使用 3 次后自动晋级；连续 365 天未使用时才进入清理候选。
- `core`：累计使用 8 次后自动晋级；不会被自动清理。

等级保存在清单中，不频繁移动正式文件，避免 PPT 中已有相对路径失效。

## 常用命令

```powershell
$tool = "skills/image-to-editable-ppt-reconstruction/scripts/manage_icon_library.py"
$library = "assets/icon-library"

# 把一批新图标放入临时层；自动过滤中间文件并按 SHA-256 去重
python $tool ingest $library/inbox $library `
  --category "ai-hardware" `
  --source-label "github-batch-2026-08-04" `
  --tags AI hardware control

# 搜索素材
python skills/image-to-editable-ppt-reconstruction/scripts/search_icon_pack.py `
  $library/manifest.json "AI hardware control" --topn 12

# 搜索结果默认把 themeable_svg 作为 preferred_path；需要保留原始渐变配色时使用 --original-color

# PPT 实际使用后记录；累计 3 次和 8 次会自动晋级
python $tool use $library <icon-id-1> <icon-id-2>

# 默认只列出候选，不更改任何文件
python $tool cleanup $library

# 明确确认后才移动到可恢复隔离区
python $tool cleanup $library --apply

# 人工挑错发现非图标、裁切失败或风格不合格时，立即移入隔离区
python $tool quarantine $library <icon-id> --reason "contact sheet or failed crop"

# 完整性与视觉索引
python $tool validate $library
python $tool contact-sheet $library --columns 5

# 为正式 PNG 图标生成可整体换色的真实路径 SVG，并生成三色预览
python $tool make-themeable $library --color "#087F78"
python $tool themeable-preview $library --colors "#087F78" "#6D5DFB" "#FF6A00"
```

## ChatGPT Plus / Codex 会话素材

支持图片生成的 ChatGPT Plus 或 Codex 会话可以负责“按文本主动画素材”，仓库负责后半段的工程化处理。它与 API 自动批量生成的区别是：不需要 API Key，但需要把会话生成的图片下载后放进 `inbox/`。

本库已经用 `career-ai-ai-internship-matching-plus-fe44c971` 验证过完整链路：会话生成多彩图、色键去背景、哈希去重、`temporary` 入库、真实路径 SVG、三色预览、语义搜索和 PPT 实际取用。搜索“AI 实习 匹配 学生 岗位”时会返回该素材，并默认给出可换色 SVG 路径。

若生成结果使用纯色 `#FF00FF` 背景，可先运行 `reusable_ppt_rebuild_workflow/scripts/prepare-chroma-assets.ps1`。正式入库时只保留透明 PNG；`*-chroma.png`、源图和抠图中间文件不提交到长期库。

## 在 PowerPoint 中换色

1. 优先插入清单里的 `themeable_svg`，不要插入同名 PNG。
2. 选中图标，在“图形格式”中使用“图形填充”修改整体颜色。
3. 需要进一步编辑时，可使用 PowerPoint 的“转换为形状”。
4. 当前 SVG 是单色整体换色版本；原 PNG 仍用于保留渐变、双色和立体效果。

生成的 SVG 由原生 `<path>` 轮廓组成，验证器会拒绝内嵌 `<image>` 的伪 SVG。对于以后新增的资产，优先保存设计源 SVG 或 PowerPoint 原生形状；只有没有矢量源时才使用轮廓追踪。

## 建议的 GitHub 批次流程

1. 每个主题一次生成 24-48 个素材，使用统一风格、透明背景、无文字、单对象居中。
2. 将生成结果作为 Actions artifact 或 PR 附件交给人工初筛。
3. 通过初筛的文件放入 `inbox/`，再运行 `ingest`；不要直接提交到 `images/`。
4. 生成联系表，检查透明边缘、裁切、重复、风格漂移和不可读细节。
5. PPT 取用后执行 `use`，让真实复用次数决定哪些素材进入长期层。
6. 定期执行 `cleanup` 的 dry-run；确认后只移入 `quarantine/`，不直接永久删除。

> GitHub 负责批次编排、保存产物和审查；真正的图像生成仍由 Codex/Image2 等模型完成。
