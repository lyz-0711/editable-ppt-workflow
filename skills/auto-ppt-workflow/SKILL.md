---
name: auto-ppt-workflow
description: Create or upgrade reusable workflows for generating editable PowerPoint/PPTX decks. Use when the user asks to automatically make PPTs, improve a PPT generation pipeline, migrate a deck workflow, reconstruct screenshots or Image2 pages, source illustrations/icons, add OfficeCLI validation, enforce layout discipline, or prevent generic template-like slides.
---

# Auto PPT Workflow

Use this skill with the `presentations:Presentations` skill as the rendering and PowerPoint export foundation. This skill adds the upstream workflow discipline: source reading, asset planning, visual grammar, reusable layout selection, and QA gates that prevent generic or chaotic decks.

## Operating Rule

Treat every PPT request as a workflow problem, not only a deck-building problem. Before rendering, create a deck plan with:

- slide claim
- proof object
- layout family
- visual brief
- asset source
- editable units
- QA checks

Do not generate a PPTX if the plan fails visual discipline checks.

Before planning or rendering, follow `references/ppt-production-memory.md`. It is the persistent production memory for slide structure, template database usage, Image2-to-editable reconstruction, and PPT QA.

## Workflow

1. Classify the deck: defense, report, pitch, product demo, teaching, business review, or custom.
2. Extract the story from user files and prompts. Convert long text into claims and short support points.
3. Choose a style profile and layout families. Use at least 5 macro-layouts in a 10-12 page deck.
4. Build an asset plan. Prefer user screenshots and source images. Use web images only when relevant, attributable, and allowed by the user/environment. Use generated images only for mood drafts or replaceable illustration slots.
5. Create a visual brief for every slide. Each slide needs a proof object, not just decoration.
6. Run visual discipline QA before rendering.
7. Render editable PPT elements with artifact-tool via Presentations.
8. Render preview PNGs and inspect representative slides before delivery.

## OfficeCLI QA Backend

When OfficeCLI is available, use it after PPTX export as a complementary package and rendering check:

```powershell
ppt-workflow office-audit deck.pptx --render-contact-sheet
```

Require these outputs for production delivery when `--officecli-qa` is requested:

- OpenXML validation result;
- issue count and issue details;
- slide, shape, text, picture, chart, and font statistics;
- a contact-sheet PNG when rendering is enabled.

Do not treat a clean OfficeCLI report as visual approval. Inspect the contact sheet and representative slides at full size. Use PowerPoint for final compatibility checks when it is available.

## Raster-To-Editable Routing

When a screenshot, Image2 render, BP page, architecture diagram, or infographic is the visual source, use `image-to-editable-ppt-reconstruction`.

Select:

- `fast` for clear grids, repeated components, mostly text/shapes, and batch work;
- `hybrid` by default;
- `fidelity` for dense flagship pages or explicit close-match requirements.

Require:

- `reconstruction-plan.json` with element IDs, bounding boxes, z-order, editability, confidence, and reconstruction strategy;
- a component cache for repeated headers, cards, legends, and icons;
- icon-manifest search before image generation;
- a local-repair ledger so failed elements are rebuilt without restarting the slide;
- source/preview comparison plus full-size inspection.

Never route every icon through image generation. Resolve assets in this order: user/source assets, local icon pack, native/SVG reconstruction, independent source extraction when reuse is allowed, then generated complex art.

## Reference Learning

When the user supplies a reference PPT, learn it before generating:

1. Render the reference to preview images.
2. Extract slide text, dominant colors, fonts, and embedded media.
3. Identify the reusable visual grammar: background, title system, content panel, image rhythm, diagram style.
4. Record what to copy as workflow rules and what to reject as defects.
5. Generate a `reference_profile.json` and use it in the deck request.

For this workspace, use:

```powershell
python -m ppt_workflow.cli learn-reference "reference.pptx" --output-dir outputs/reference_profile
```

Learn the style grammar; do not blindly clone crowded slides.

## Visual Discipline

Follow `references/visual-discipline.md` when a deck uses icons, cultural motifs, decorative symbols, diagrams, or product screenshots.

Hard rules:

- Never use naked text symbols as decoration.
- Do not scatter motifs across unrelated pages.
- Do not mix theme symbols into technical or data pages unless they encode meaning.
- Diagrams must carry structure: nodes, connectors, labels, and reading order.
- UI pages must include screenshots, wireframes, or color/type systems.
- A slide with only decorative motifs fails, even if it looks styled.

## Asset Strategy

Follow `references/asset-sourcing.md` for illustrations, screenshots, and web images.

Priority order:

1. user-provided screenshots/images
2. source-document images
3. project-local icon and component packs
4. official or attributable web images
5. editable wireframe placeholders
6. generated visual drafts converted into editable PPT elements

## Image2 To Editable PPT

When the user asks to use Image2/gpt-image-2 to draw or replicate a desired look, treat the generated image as a visual reference layer, not the deliverable.

Required process:

1. Generate or obtain the Image2 visual direction.
2. Identify the smallest editable units and record them in `reconstruction-plan.json`: background bands, image slots, title text, body text, panels, connector lines, icons/motifs, charts/tables.
3. Rebuild those units with native PPT elements through the Presentations/artifact-tool path.
4. Embed only true raster assets that should remain images, such as photos, illustrations, or textures.
5. Keep all readable text editable unless it is intentionally decorative lettering.
6. Search the local icon manifest and component cache before creating new assets.
7. Run visual audit, similarity checks, and final-import checks after reconstruction.

Reject outputs where each slide is one full-page bitmap.

## Reusable QA

Use `scripts/visual_audit.py` or an equivalent project-local implementation to check:

- pure text slides
- repeated layouts
- decorative-only slides
- theme motif overuse
- theme motif on unrelated layouts
- missing structural diagrams
- missing screenshot/wireframe for UI or product flow pages

If a generated preview still looks chaotic, preview judgment overrides a passing JSON audit.

## Migration Notes

When upgrading an existing PPT workflow, add these layers in order:

1. request schema fields for visual strictness and asset policy
2. deck planner fields for `visual_brief` and `required_visuals`
3. visual audit before PPTX generation
4. renderer rules that separate content, proof objects, and decoration zones
5. preview review and PowerPoint package validation
6. optional OfficeCLI OpenXML, issues, stats, and contact-sheet QA
7. reference learning for supplied PPTs: `reference_deck`, `reference_profile`, and a style profile such as `chinese_navy_gold`
8. template-library learning for folders of PPT templates, skipping incomplete download files and extracting reusable style profiles

Do not solve chaos by adding more illustrations. First remove invalid decoration, then add diagrams and sourced assets.
