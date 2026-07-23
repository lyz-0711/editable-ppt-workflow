# Template Style Bank

Source folder: `<template-library>`

Latest full learning output:

- Manifest: `outputs/template_library_999_all/template_library_manifest.json`
- Summary: `outputs/template_library_999_all/learning_summary.json`
- Representative previews: `outputs/template_library_999_clean_previews/preview_index.json`

## Learned Scope

- PPT-like candidates: 1100
- Clean templates learned: 1077
- Skipped templates: 23
- Coverage: 97.91%
- Main skip reasons: unfinished download files, corrupt/incomplete PPTX packages, missing slide XML

The workflow now treats any filename containing `downloading` as unstable input and skips it. Corrupt embedded media no longer blocks the whole learning run.

## Dominant Template Families

- `01 高级色` (221 learned): polished business reports and defense decks that need restrained color systems.
- `108套画册文艺风格PPT模板` and duplicate set (218 learned): editorial, portfolio, photo-heavy, product story decks.
- `113套国潮风PPT` (54 learned): Chinese-style, culture, heritage, ceremony, traditional topic decks.
- `54套纯粹简致风PPT` (54 learned): clean general-purpose presentations and course reports.
- `49套轻奢大理石风PPT` (50 learned): premium brand, luxury, real-estate, beauty, or invitation decks.
- `50套高级极简风PPT` (50 learned): technology, academic defense, consulting, and concise reporting.
- `50套欧美简约风PPT` (50 learned): international business, pitch, and modern report decks.
- `47套高端北欧风PPT` (47 learned): calm product/story decks with spacious layouts.
- `47套黑白灰禁欲系PPT` (44 learned): serious technical, fashion, or high-contrast reports.
- `43套日系和风PPT` (43 learned): soft education, culture, lifestyle, and gentle editorial decks.
- `40套莫兰迪系列PPT` and duplicate set (80 learned): muted reports, teaching, portfolios, and soft business decks.
- `43套INS风PPT` (39 learned): lifestyle, social media, youth-facing or visual-heavy decks.
- `34套治愈系PPT模板` and duplicate set (68 learned): warm personal, education, psychology, and light product decks.

## Reusable Visual Grammar

Use these as editable PPT units, not as full-slide screenshots:

- Full-bleed cover image or illustration plus editable title block.
- Large content panel with stable margins and a small decorative identity mark.
- 2x2, 2x3, or 3-column card grids for features, values, modules, and conclusions.
- Horizontal step flow for process slides, with native connector lines and arrowheads.
- Layered architecture diagram with native rectangles, labels, and connectors.
- Data cards with oversized numbers, short labels, and restrained accent color.
- Split image/text layout for product pages, case pages, and UI explanation.
- Section divider slide with one dominant visual and minimal editable text.

## Image2 To Editable Rules

When Image2/gpt-image-2 is used to imitate a template look:

1. Generate the visual only as a style reference.
2. Decompose it into background, panels, image slots, type blocks, cards, icons, charts, and connectors.
3. Rebuild readable text, cards, lines, and diagrams as native PPT elements.
4. Keep only true photos, textures, illustrations, and complex decorative art as raster images.
5. Reject any deck where a slide is exported as one full-page bitmap.

## Style Selection Rules

- Defense/report decks: prefer `高级极简`, `高级色`, or restrained `国潮`.
- Traditional culture decks: prefer `国潮`, `红金`, or non-heritage templates adapted with Chinese visual grammar.
- Product demo decks: prefer image/text split, UI screenshot pages, and process diagrams.
- Business/technical decks: avoid decorative motifs inside architecture and technical stack slides.
- Photo/story decks: use editorial layouts, but keep captions and structure editable.

## Full-Sample Signals

- Average slide count: 24.87
- Average embedded media count: 31.38
- Dominant neutral colors: black, white, gray, off-white.
- Frequent accent families: teal/cyan, gold/yellow, muted blue-gray, orange, soft pink.
- Frequent fonts: Arial, Microsoft YaHei, Open Sans, Calibri, Lato, Roboto, Montserrat, DengXian, Chinese Song/Kai display fonts.

Use these signals as guardrails only. A generated deck should select one coherent palette and font system per deck instead of mixing every frequent template trait.

## Unlearnable Files

The remaining skipped files are not useful learning sources until their file state changes:

- filenames containing `downloading`
- incomplete PPTX packages
- damaged ZIP/PPTX packages
- files missing `ppt/slides/*.xml`

After external downloads finish, rerun:

```powershell
$env:PYTHONPATH='$PWD\src'
& 'python' -m ppt_workflow.cli learn-template-library '<template-library>' --output-dir 'outputs\template_library_999_all' --max-templates 1100
```

## QA Rules Learned From The Library

- Decoration must live in fixed zones: cover, divider, footer, or corner accents.
- Do not scatter naked symbols or words as decoration.
- One slide should have one clear visual job: explain, prove, compare, sequence, or summarize.
- Repeated layouts are allowed only as a deliberate section rhythm; a 10-12 page deck needs at least five macro-layouts.
- Template style is a source of structure, not a substitute for content proof objects.
