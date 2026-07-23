# Editable PPT Workflow 整理版

这套工作流的目标是把用户需求、源文件、模板风格、图片素材和 QA 规则，稳定地转成一份可编辑、可预览、可检查的 PowerPoint。它不是“套模板填字”，而是先规划每一页的表达任务，再生成 PPTX。

## 1. 总体原则

- 每一页必须有一个明确观点，也就是 `claim`。
- 每一页必须有一个证明对象，也就是截图、照片、流程图、架构图、图表、时间线、对比表或指标墙。
- 最终交付必须是可编辑 PPTX。标题、正文、卡片、流程、架构、图表、线条优先使用 PowerPoint 原生元素。
- 图片只用于真实照片、截图、纹理、复杂插画或局部视觉素材，不把整页做成一张不可编辑大图。
- 模板库只提供风格语法和版式节奏，不直接复制整页模板。
- 如果计划 QA 或视觉纪律 QA 不通过，不进入 PPTX 渲染。

## 2. 目录分工

| 路径 | 作用 |
| --- | --- |
| `sample_request.json` / `final_exam_request*.json` | PPT 生成请求示例 |
| `schemas/deck_request.schema.json` | 请求 JSON 的字段约束 |
| `src/ppt_workflow/cli.py` | 命令行入口 |
| `src/ppt_workflow/planner.py` | 生成 `deck_plan.json` 的核心规划器 |
| `src/ppt_workflow/fresh_design.py` | 为当前主题生成独立设计系统 |
| `src/ppt_workflow/narrative_engine.py` | 生成叙事系统和每页内容 |
| `src/ppt_workflow/template_selector.py` | 从模板知识库选择参考方向 |
| `src/ppt_workflow/source_reader.py` | 读取 Word/PDF/资料并压缩成内容 brief |
| `src/ppt_workflow/asset_library.py` | 构建和检索本地素材库 |
| `src/ppt_workflow/web_image_search.py` | 联网搜索图片候选并记录来源 |
| `src/ppt_workflow/visual_audit.py` | 渲染前视觉纪律 QA |
| `scripts/render_plan_deck.mjs` | 把 `deck_plan.json` 渲染为 PPTX 和 PNG 预览 |
| `outputs/` | 每次生成的计划、PPTX、预览图和 QA 结果 |

## 3. 标准生产流程

```text
用户需求 / 源文档 / 参考 PPT / 图片素材
  ↓
编写或补全 request JSON
  ↓
读取源文件，提炼 source_brief
  ↓
选择 deck_type、style_profile、模板候选和素材策略
  ↓
生成 design_system 和 narrative_system
  ↓
生成 deck_plan.json：每页 claim、layout、proof object、visual brief、editable units
  ↓
运行计划 QA 和视觉纪律 QA
  ↓
通过后调用 Node 渲染器生成 PPTX
  ↓
导出每页 PNG 预览
  ↓
人工检查预览图和 PowerPoint 打开情况
  ↓
交付 PPTX、计划 JSON、预览图、QA 结果
```

## 4. 请求 JSON 应该包含什么

最小字段：

```json
{
  "topic": "PPT 主题",
  "audience": "目标观众",
  "slide_count": 10,
  "output_dir": "outputs/example_deck"
}
```

推荐字段：

```json
{
  "topic": "PPT 主题",
  "project_name": "封面项目名",
  "audience": "老师 / 管理层 / 客户 / 投资人",
  "deck_type": "final_exam_defense",
  "style_profile": "chinese_minimal",
  "tone": "正式、清晰、有答辩表现力",
  "slide_count": 12,
  "sources": ["inputs/source_docs/example.docx"],
  "reference_deck": "inputs/reference/example.pptx",
  "reference_profile": "outputs/reference_profile/reference_profile.json",
  "screenshots_dir": "inputs/screenshots",
  "user_images_dir": "inputs/images",
  "asset_library_manifest": "outputs/asset_library_999/asset_manifest.json",
  "output_dir": "outputs/example_deck",
  "web_image_search": true,
  "visual_strictness": "strict",
  "asset_search_policy": "source_first",
  "visual_audit_required": true
}
```

## 5. 关键命令

先设置 Python 模块路径：

```powershell
$env:PYTHONPATH="$PWD\src"
```

生成页面计划：

```powershell
python -m ppt_workflow.cli plan final_exam_request.json
```

检查计划 QA：

```powershell
python -m ppt_workflow.cli audit outputs/final_exam_workflow/plans/deck_plan.json
```

检查视觉纪律 QA：

```powershell
python -m ppt_workflow.cli visual-audit outputs/final_exam_workflow/plans/deck_plan.json
```

从请求文件直接生成 PPTX：

```powershell
python -m ppt_workflow.cli generate final_exam_request.json
```

从已有计划导出 PPTX：

```powershell
python -m ppt_workflow.cli export outputs/final_exam_workflow/plans/deck_plan.json --output-dir outputs/final_exam_workflow
```

学习参考 PPT：

```powershell
python -m ppt_workflow.cli learn-reference "inputs/reference/example.pptx" --output-dir outputs/reference_profile
```

批量学习模板库：

```powershell
python -m ppt_workflow.cli learn-template-library "<template-library>" --output-dir outputs/template_library_999_all --max-templates 999
```

从模板学习结果构建素材库：

```powershell
python -m ppt_workflow.cli build-asset-library "outputs/template_library_999_all/template_library_manifest.json" --output-dir "outputs/asset_library_999"
```

检索本地素材库：

```powershell
python -m ppt_workflow.cli search-assets "outputs/asset_library_999/asset_manifest.json" "国风 封面 插图" --topn 8
```

联网搜索图片候选：

```powershell
python -m ppt_workflow.cli web-image-search "上海 城市 地标 夜景" --output-dir "outputs/web_assets_shanghai" --topn 8
```

## 6. `deck_plan.json` 的核心字段

顶层字段：

| 字段 | 含义 |
| --- | --- |
| `deck` | 主题、观众、类型、源文件 brief、参考扫描等 |
| `style_system` | 风格配置，如国风、深蓝鎏金、红金国潮 |
| `design_system` | 当前主题独立生成的视觉系统 |
| `narrative_system` | 当前 PPT 的叙事角度、文本深度、表达规则 |
| `template_selection` | 模板知识库候选和选择理由 |
| `content_rules` | 内容写作规则 |
| `layout_policy` | 版式多样性规则 |
| `slides` | 每一页的详细计划 |
| `qa` | 计划层 QA |
| `token_qa` | 内容密度和上下文经济性 QA |

每页 `slides[]` 字段：

| 字段 | 含义 |
| --- | --- |
| `slide_number` | 页码 |
| `title` | 页面标题，最好表达结论 |
| `layout` | 版式类型 |
| `purpose` | 这一页在叙事里的任务 |
| `claim` | 观众应该记住的一句话 |
| `bullets` | 3-6 个短句支撑点 |
| `visual_object` | 页面主视觉对象 |
| `editable_units` | 最终 PPT 里的可编辑元素 |
| `asset_request` | 素材需求和优先级 |
| `asset_choices` | 已选择的素材候选 |
| `visual_brief` | 视觉生成或重建说明 |
| `text_frame` | 文本功能，如开场、路线、对比、结构、结论 |
| `speaker_note` | 演讲备注 |
| `anti_template_checks` | 反模板化检查项 |

## 7. 当前支持的典型版式

| 版式 | 适合内容 |
| --- | --- |
| `cover_hero` | 封面、主题定调 |
| `roadmap_timeline` | 目录、汇报路线 |
| `split_problem_solution` | 背景、痛点、机会、对照 |
| `persona_cards` | 用户画像、对象分类、角色拆解 |
| `module_orbit` | 核心功能、模块闭环 |
| `architecture_layers` | 系统架构、技术分层、城市结构 |
| `phone_flow` | 产品流程、交互路径、操作步骤 |
| `ui_system` | UI 规范、视觉系统、截图说明 |
| `tech_stack_cards` | 技术栈、资源、工具 |
| `issue_resolution` | 问题与解决方案 |
| `metric_wall` | 成果数字、关键指标 |
| `closing_next` | 总结、展望、下一步 |

## 8. QA 闸门

计划生成后必须检查：

- 是否存在纯文字页。
- 是否缺少 `claim`。
- 是否缺少 `visual_object` 或 `visual_brief`。
- 是否连续三页使用同一种版式。
- 10-12 页 PPT 是否至少有 5 种宏观版式。
- 是否把旧主题符号带到新主题。
- 是否出现装饰很多但没有证明对象的页面。
- UI 或产品流程页是否有真实截图、线框图或可替代占位。
- 技术页是否混入无关文化符号。
- 文本是否过密，是否把 Word 长段落搬进 PPT。

渲染后还要检查：

- PPTX 能否在 PowerPoint 打开。
- `previews/` 中的 PNG 是否非空。
- 预览图是否有文字溢出、重叠、错位。
- 图文关系是否清楚，阅读顺序是否明确。
- 是否有整页不可编辑大图。

如果预览图肉眼看起来混乱，即使 JSON QA 通过，也视为失败。

## 9. 素材策略

素材优先级：

1. 用户提供的截图和图片。
2. 源文档中提取的图片。
3. 参考 PPT 中可复用的素材语法和图片。
4. 本地模板素材库。
5. 官方或可归因网页图片。
6. Image2 生成的局部视觉素材或草图。
7. 可编辑线框、图表、流程图占位。

素材使用规则：

- 每张图片必须服务于页面观点。
- 联网图片必须记录来源 URL。
- 低清、拉伸、来源不明、与主题无关的图片不用。
- Image2 结果只作为视觉方向或局部素材，最终页面仍要重建成可编辑元素。

## 10. 常见任务怎么跑

### A. 从零生成一套 PPT

1. 新建一个 request JSON。
2. 填入 `topic`、`audience`、`deck_type`、`slide_count`、`output_dir`。
3. 如果有资料，填 `sources`。
4. 如果有图片，填 `user_images_dir` 或 `screenshots_dir`。
5. 运行 `generate`。
6. 检查 `outputs/.../previews` 和 `outputs/.../decks`。

### B. 有参考 PPT，要学习它的风格

1. 运行 `learn-reference`。
2. 把输出的 `reference_profile.json` 写入 request 的 `reference_profile`。
3. 运行 `plan`，确认模板风格只被学习，没有被整页复制。
4. 通过 QA 后运行 `generate`。

### C. 先做计划，不急着出 PPT

1. 运行 `plan`。
2. 打开 `deck_plan.json` 检查每页标题、观点、版式和素材。
3. 运行 `audit` 和 `visual-audit`。
4. 修改 request 或 planner 规则。
5. 再运行 `export` 或 `generate`。

### D. 扩展新的 PPT 类型

1. 在 `planner.py` 中新增一个 flow，例如 `BUSINESS_REVIEW_FLOW`。
2. 在 `choose_flow()` 中映射新的 `deck_type`。
3. 如有必要，在 `fresh_design.py` 中增加对应设计系统。
4. 在 `render_plan_deck.mjs` 中增加或复用对应版式渲染函数。
5. 增加 QA 规则，避免新类型退化成纯文字页。

## 11. 交付标准

一次合格输出至少包含：

- `decks/*.pptx`
- `plans/deck_plan.json`
- `plans/visual_audit.json`
- `plans/token_audit.json`
- `previews/slide-*.png`

推荐额外产物：

- 素材来源清单。
- 参考 PPT 学习结果。
- 模板候选列表。
- 预览 montage 或接触表。

## 12. 当前工作流的一句话总结

这套系统的主线是：

```text
request JSON -> deck_plan.json -> QA -> editable PPTX -> PNG preview -> manual review
```

真正的质量关键在 `deck_plan.json`。只要计划里每页的观点、证明对象、版式、素材和可编辑单元是清楚的，后面的 PPTX 渲染才不会退化成模板堆砌或文字搬运。
