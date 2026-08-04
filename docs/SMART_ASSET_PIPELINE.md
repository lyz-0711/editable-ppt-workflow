# 文本驱动的 PPT 智能素材流水线

这条流水线把 PPT 页面文本转成可执行的素材计划，并按“用户素材 / 本地库 / 原生 PPT 图形 / 图片模型”的顺序处理。它不会为 UI 流程页伪造产品截图，也不会把生成图当成整页背景。

## 能做什么

1. 从标题、核心观点、要点和页面版式中提取 AI、匹配、岗位、学生、数据、安全、硬件等语义概念。
2. 优先检索 `assets/icon-library/manifest.json`，命中时直接绑定可整体换色的 `themeable_svg`。
3. 对缺失图标或封面插画建立生成请求，统一主题色、视觉语言、安全边距和禁止文字规则。
4. 对候选执行尺寸、透明背景、安全边距、前景占比、文件哈希和感知哈希检查。
5. 通过 QA 的图标自动去重、入库，并生成真实路径 SVG；插画作为当前项目的独立 PNG 素材绑定。
6. 输出候选联系表和 JSON 报告；需人工检查图标语义、细小伪文字和最终审美。

## 本地使用

先只看计划，不调用模型：

```powershell
ppt-workflow asset-plan examples/smart_asset_request.example.json `
  --output-dir outputs/asset-plan-review
```

使用可重复的 Mock 提供方跑完整测试，不写入长期库：

```powershell
ppt-workflow asset-pipeline examples/smart_asset_request.example.json `
  --provider mock `
  --max-items 4 `
  --output-dir outputs/mock-smart-assets `
  --no-library-promotion
```

### 方式二：使用 ChatGPT Plus / Codex 会话生成，不配置 API Key

如果当前 ChatGPT 或 Codex 会话支持图片生成，可以直接让会话按素材 brief 生成 PNG，再把下载结果交给本仓库完成透明化、去重、入库、SVG 化和 PPT 调用。这条路线不需要 `OPENAI_API_KEY`，但图片从会话下载到仓库属于一次人工交接，不能由 GitHub Actions 在后台无人值守地调用 Plus 额度。

推荐提示词约束：单一语义对象、统一主题色、无文字、无水印、四周保留安全边距。需要稳定去背景时，可指定纯色 `#FF00FF` 背景，再执行：

```powershell
# 1. 把会话下载的原图转换为透明 PNG
powershell -ExecutionPolicy Bypass `
  -File reusable_ppt_rebuild_workflow/scripts/prepare-chroma-assets.ps1 `
  -AssetDir assets/icon-library/inbox `
  -Inputs C:\path\to\downloaded-icon.png `
  -Names ai-internship-matching

# 2. 只把透明成品入库；脚本会忽略 *-chroma.png 等中间文件
$tool = "skills/image-to-editable-ppt-reconstruction/scripts/manage_icon_library.py"
python $tool ingest assets/icon-library/inbox assets/icon-library `
  --category career-ai `
  --source-label chatgpt-plus-manual `
  --license project-generated `
  --style editorial-duotone `
  --tier temporary `
  --tags AI internship matching student job

# 3. 生成可整体换色的真实路径 SVG，并做完整性检查
python $tool make-themeable assets/icon-library --color "#087F78"
python $tool validate assets/icon-library
```

PPT 生成器随后照常搜索 `manifest.json`。若新素材命中，它会优先使用 `themeable_svg`；需要保留原始多彩效果时再使用 PNG。

使用 OpenAI 图片生成：

```powershell
$env:OPENAI_API_KEY = "仅在当前终端设置，不要写入文件"

ppt-workflow asset-pipeline examples/smart_asset_request.example.json `
  --provider openai `
  --model gpt-image-2 `
  --variants 2 `
  --max-items 24 `
  --output-dir outputs/openai-smart-assets
```

`generate` 命令也会在 `auto_asset_generation=true` 时先执行同一闭环，再把绑定后的 SVG/PNG 放入 PPT：

```powershell
ppt-workflow generate examples/smart_asset_request.example.json `
  --provider openai `
  --officecli-qa `
  --officecli-render
```

OpenAI 图片 API 参考：<https://developers.openai.com/api/reference/resources/images>。GPT Image 2 模型说明：<https://developers.openai.com/api/docs/models/gpt-image-2>。

## GitHub Actions 批量生成

工作流文件为 `.github/workflows/smart-asset-generation.yml`，只允许手动触发。使用前在仓库：

1. 打开 `Settings → Secrets and variables → Actions`；
2. 新建 Repository secret：`OPENAI_API_KEY`；
3. 打开 `Actions → Generate PPT smart assets → Run workflow`；
4. 选择请求文件、模型、候选数和本批最大素材数。

Actions 会上传 QA 报告与候选联系表。若图标库发生变化，它只把 `assets/icon-library/` 提交到 `codex/generated-assets-<run_id>`，再创建草稿 PR；不会直接改 `main`。API Key 只从 GitHub Secret 读取。

## 输出

- `asset-plan.json`：每页的复用、生成、原生线框或占位决定；
- `generation-report.json`：每个候选的 QA 分数、问题和选中结果；
- `asset-bindings.json`：生成素材绑定到哪些页面；
- `generation-contact-sheet.png`：人工审美和伪文字复核联系表；
- `deck-plan-with-smart-assets.json`：已经绑定素材的页面计划。

## 生命周期

生成图标初始为 `temporary`。累计使用 3 次晋级 `reusable`，8 次晋级 `core`。清理命令默认仅输出 dry-run 清单；执行清理时移动到 `quarantine/`，保留可恢复性。固定多彩图仍保留原 PNG，可换色场景默认使用真实路径 SVG。

## QA 边界

自动 QA 能稳定发现低分辨率、无透明背景、贴边、过大前景和重复候选，但无法可靠判断所有语义偏差、复杂伪文字或审美问题。因此联系表和最终 PPT 全尺寸预览仍是发布前硬检查。
