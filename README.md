# 自动生成 PPT 工作流

这个项目的目标不是“套模板填字”，而是生成一份可编辑、可预览、可检查的 PowerPoint。工作流会把用户资料、模板风格、截图和素材需求拆成页面计划，再生成 PPTX 和预览图。

当前版本为 `0.5.0`，包括可安装的 Python CLI、随包发布的 JavaScript 渲染器、请求校验、环境诊断、示例请求、单元测试、GitHub Actions、截图转可编辑 PPT 的三档重构技能包、文本驱动的智能素材闭环，以及可选的 OfficeCLI QA 后端。

## 安装与快速开始

需要 Python 3.10+、Node.js 20+ 和 `@oai/artifact-tool`。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

把 Codex 运行时中的 `@oai/artifact-tool` 链接到当前项目：

```powershell
powershell -ExecutionPolicy Bypass `
  -File reusable_ppt_rebuild_workflow/scripts/setup-artifact-tool.ps1 `
  -Workspace "$PWD"
```

如果工具位于其他位置，可增加 `-ArtifactToolSource "工具目录"`。也可以直接把 `artifact_tool.mjs` 的路径设置到环境变量 `PPT_WORKFLOW_ARTIFACT_TOOL`。

可选安装 OfficeCLI，用于生成后的 OpenXML 校验、问题扫描、结构统计和无 Office 联系表渲染：

```powershell
npm.cmd install -g @officecli/officecli
officecli.cmd install codex
```

重新打开终端后可运行 `officecli --version`。如果使用自定义位置，可设置 `PPT_WORKFLOW_OFFICECLI` 指向 `officecli.exe` 或 `officecli.cmd`。

检查运行环境：

```powershell
ppt-workflow doctor
ppt-workflow doctor --require-officecli
```

校验示例、生成计划并执行 QA：

```powershell
ppt-workflow validate-request examples/deck_request.example.json
ppt-workflow plan examples/deck_request.example.json
ppt-workflow audit outputs/ai-internship-matcher/plans/deck_plan.json
ppt-workflow visual-audit outputs/ai-internship-matcher/plans/deck_plan.json
```

生成可编辑 PPTX 和逐页 PNG 预览：

```powershell
ppt-workflow generate examples/deck_request.example.json `
  --officecli-qa `
  --officecli-render
```

输出位于请求文件指定的 `output_dir` 下：

- `plans/deck_plan.json`：逐页内容与视觉计划；
- `plans/visual_audit.json`：视觉纪律检查结果；
- `decks/deck_plan.pptx`：可编辑 PPTX；
- `previews/slide-*.png`：逐页预览图。
- `qa/officecli/officecli-audit.json`：OpenXML 校验、问题列表和结构统计；
- `qa/officecli/officecli-contact-sheet.png`：OfficeCLI 渲染的整套联系表。

请求文件中的相对路径统一以该 JSON 文件所在目录为基准解析，因此从不同工作目录运行命令也会得到一致结果。

## 当前重点

工作流把“视觉表达”作为生成前的硬性步骤：每一页都必须有明确观点、证据对象、版式和可编辑元素，不能只靠标题和短句。一般报告、产品演示、课程答辩、教学、提案、路演和城市介绍使用不同叙事流；传统文化主题才会启用对应的文化视觉规则，其他主题不会继承八字、五行等旧主题内容。

## 截图转可编辑 PPT

`skills/image-to-editable-ppt-reconstruction` 把 BP、产品架构图、方案页、Image2 整页图和普通截图拆成独立的文本、形状、连线、表格、图表、图标与图片素材。

它提供三种模式：

- `fast`：优先速度，适合结构清楚、重复组件多的批量页面；
- `hybrid`：默认模式，兼顾可编辑性、速度和视觉还原；
- `fidelity`：优先视觉接近度，适合复杂信息图和旗舰页面。

每页在生成前先建立 `reconstruction-plan.json`，记录元素边界框、层级、置信度、可编辑性和重构策略。可复用图标先从本地资产清单检索，只有缺失的复杂素材才进入图片生成；首轮预览失败时按元素 ID 局部返工，不必重新生成整页。

```powershell
$skill = "skills/image-to-editable-ppt-reconstruction"

python "$skill/scripts/validate_reconstruction_plan.py" `
  "$skill/assets/reconstruction-plan.example.json"

python "$skill/scripts/build_icon_manifest.py" "C:\path\to\icons" `
  --output "work/icon-manifest.json" `
  --source "user-owned" `
  --license "internal-use"

python "$skill/scripts/search_icon_pack.py" `
  "work/icon-manifest.json" "AI 芯片 控制" --topn 8

# 项目内的长期图标库：哈希去重、使用计数、自动晋级和可恢复清理
python "$skill/scripts/manage_icon_library.py" validate "assets/icon-library"

# 为图标建立 PowerPoint 可整体换色的真实路径 SVG 版本
python "$skill/scripts/manage_icon_library.py" make-themeable "assets/icon-library"

python "$skill/scripts/compare_reconstruction.py" `
  "source.png" "preview.png" `
  --output "work/reconstruction-qa.json"
```

图像相似度只用于快速发现偏差，最终仍须全尺寸检查预览图，并重新导入成品 PPTX 检查裁切、溢出、字体替换和层级。

## 文本主动创建并复用素材

`smart-assets` 流水线会读取每页标题、核心观点、要点和版式，先检索项目内的可换色图标库；缺失时才调用图片模型生成候选，并执行透明背景、安全边距、尺寸、重复项和感知哈希 QA。通过的图标会去重、转为真实路径 SVG、以 `temporary` 层级入库，再绑定到卡片和架构页。

```powershell
# 只做语义路由和本地图标匹配，不调用模型
ppt-workflow asset-plan examples/smart_asset_request.example.json `
  --output-dir outputs/asset-plan-review

# 本地 Mock 全链路验证，不污染长期图标库
ppt-workflow asset-pipeline examples/smart_asset_request.example.json `
  --provider mock `
  --max-items 4 `
  --output-dir outputs/mock-smart-assets `
  --no-library-promotion
```

仓库还支持两种真实生成路线：ChatGPT Plus / Codex 会话生成后手动入库（无需 API Key），或由 GitHub Actions 从 `OPENAI_API_KEY` Repository Secret 读取密钥批量生成。Actions 会上传候选联系表；图标库有变化时只创建草稿 PR，不直接修改 `main`。配置、输出和 QA 边界详见 [文本驱动的 PPT 智能素材流水线](docs/SMART_ASSET_PIPELINE.md)。

## OfficeCLI 质量检查

对任意已有 PPTX 执行独立审计：

```powershell
ppt-workflow office-audit "成品.pptx" `
  --output-dir "outputs/officecli-qa" `
  --render-contact-sheet `
  --render-mode html
```

审计包括：

- OpenXML Schema 校验；
- 低对比度、缺失替代文本、损坏引用等问题扫描；
- 页数、形状、文本框、图片、图表和字体统计；
- 不依赖 PowerPoint 的整套缩略图联系表。

OfficeCLI 的结构检查与联系表是补充 QA，不能替代全尺寸人工预览；涉及动画、字体替换和最终兼容性时，仍应在 PowerPoint 中打开成品确认。

## 核心原则

- 不把整页设计图直接贴进 PPT。
- 不把 Word 长段落搬进 PPT。
- 每页必须有观点、版式、视觉对象和可编辑元素。
- 架构、流程、成果、难点优先画图，不堆文字。
- 真实截图优先；没有截图时使用可编辑手机线框兜底。
- 网络插图必须和主题相关，并保留来源信息。
- Image2 只作为视觉草图或局部素材参考，最终页面尽量拆成 PPT 元素重组。

## 工作流

```text
用户需求 / DOCX / 参考 PPTX / 模板 / 截图
  ↓
生成页面计划：观点、短句、版式、视觉 brief、可编辑单元
  ↓
素材策略：真实截图、用户插图、联网插图、线框兜底、Image2 草图
  ↓
智能素材：文本语义路由、本地图标复用、缺失素材生成、候选 QA、SVG 入库
  ↓
自动 QA：纯文字页、重复版式、缺失视觉、视觉密度不足
  ↓
生成 PPTX：文本框、形状、图表、线框、主题装饰、图片占位符
  ↓
渲染预览图：检查缩略图节奏、排版和主题氛围
  ↓
PowerPoint 打开验证
```

## 常用命令

生成页面计划：

```powershell
ppt-workflow plan request.json
```

检查计划：

```powershell
ppt-workflow audit outputs/project/plans/deck_plan.json
ppt-workflow visual-audit outputs/project/plans/deck_plan.json
```

直接生成 PPTX：

```powershell
ppt-workflow generate request.json --officecli-qa --officecli-render
```

学习参考 PPT：

```powershell
ppt-workflow learn-reference "参考文件.pptx" --output-dir outputs/reference_profile
```

该命令会输出：

- `reference_profile.json`：页数、字体、颜色、素材、视觉经验。
- `reference_text.txt`：每页文本摘要。
- `assets/`：从参考 PPT 中提取出的图片素材。
- `previews/`：参考 PPT 预览图。

## 页面计划字段

每页会包含这些关键字段：

- `title`：页面标题。
- `layout`：版式类型，例如架构图、流程图、问题解决对照页。
- `claim`：本页核心观点。
- `bullets`：短句化要点。
- `visual_object`：本页主视觉对象。
- `visual_brief`：插图、图形、截图、主题符号的生产说明。
- `editable_units`：最终 PPT 里要组合的可编辑元素。
- `asset_request`：截图、联网图片、线框占位的策略。
- `anti_template_checks`：反模板化检查项。

## 内置版式

- `cover_hero`：封面主视觉。
- `roadmap_timeline`：答辩结构时间轴。
- `split_problem_solution`：背景痛点与机会。
- `persona_cards`：用户画像卡片。
- `module_orbit`：核心功能闭环。
- `architecture_layers`：三层系统架构。
- `phone_flow`：手机线框加用户流程。
- `ui_system`：UI 色板加设计规范。
- `tech_stack_cards`：技术栈卡片。
- `issue_resolution`：问题与解决方案对照。
- `metric_wall`：成果数字墙。
- `closing_next`：总结与展望。

## 可编辑渲染器

随 Python 包发布的 `render_plan_deck.mjs` 使用 `@oai/artifact-tool` 生成 PPTX，当前支持：

- 封面主视觉；
- 路线时间轴；
- 问题—方案对照；
- 用户、功能和技术卡片；
- 分层架构；
- 横向流程；
- 成果指标墙；
- 行动收尾页；
- 图片证据区和可编辑占位。

文字、卡片、分隔线、流程节点和架构层均为 PowerPoint 原生可编辑元素。照片、截图和插画才作为独立图片插入，不会把整页压成一张位图。

## QA 规则

计划层会拒绝这些情况：

- 出现纯文字页。
- 连续三页使用同一种版式。
- 12 页以内可区分版式少于 8 种。
- 缺少页面要求的视觉对象。
- 视觉密度不足。
- 页面只有装饰元素，没有真正的图表、截图、流程、架构或指标。
- 八卦、五行、四柱等主题符号出现在不相关页面。
- 技术栈页混入无关国风贴纸。
- 同一主题符号全篇重复出现过多。

这样可以防止 PPT 重新退化成“白底标题加几行字”的模板。

## 可迁移 Skill

仓库中的 `skills/` 包含可迁移 Codex skill，其中 `auto-ppt-workflow` 负责完整流程编排，`image-to-editable-ppt-reconstruction` 负责截图与复杂信息图的元素级重构。

这个 skill 会在以后处理自动 PPT、PPT 工作流迁移、素材检索、排版审计、视觉 QA 时触发。它依赖 `presentations:Presentations` 做 PPTX 生成，但会额外约束素材来源、视觉 brief、装饰边界、版式多样性和预览检查。

当前工作流已经支持参考学习：

- `reference_deck`：参考 PPTX 路径。
- `reference_profile`：参考学习结果路径。
- `style_profile: chinese_navy_gold`：深蓝鎏金国风母版。

## 本地插图资产库与联网搜图

工作流现在支持从本地 PPT 模板库中学习插图资源，并沉淀成可复用资产库。后续生成 PPT 时，规划器会优先检索本地资产库，再按需联网搜索候选图，并把图片来源记录下来。

从模板学习结果构建资产库：

```powershell
ppt-workflow build-asset-library "outputs\template_library\template_library_manifest.json" --output-dir "outputs\asset_library"
```

检索本地可复用插图：

```powershell
ppt-workflow search-assets "outputs\asset_library\asset_manifest.json" "国风 封面 插图" --topn 8
ppt-workflow search-assets "outputs\asset_library\asset_manifest.json" "技术 架构 插图" --topn 8
```

当本地资产不够时，搜索联网图片候选：

```powershell
ppt-workflow web-image-search "八字 五行 中国风 插图" --output-dir "outputs\web_assets_bazi" --topn 8
```

请求 JSON 可加入 `asset_library_manifest` 字段，例如 `outputs/asset_library_999/asset_manifest.json`。生成页面计划时，每页会写入精简的 `asset_choices`，渲染器优先调用本地插图资源，同时保持文字、卡片、流程图、架构图、连线等主体内容为 PowerPoint 可编辑元素。
