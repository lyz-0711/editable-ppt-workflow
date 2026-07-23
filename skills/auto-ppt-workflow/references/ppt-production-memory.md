# PPT Production Memory

Use this as persistent production memory for editable PPT generation.

## Core Rule

A PPT is not a decorated Word document. Every slide must make one claim and prove it with a visual object.

## Fresh Deck Rule

Every new PPT starts from a new `design_system`. Do not inherit the previous deck's template, motifs, palette, assets, or renderer unless the user explicitly asks for the same style.

Required steps:

- classify the topic and deck type before planning slides
- write `design_system` into `deck_plan.json`
- define `forbidden_motifs` for the current topic
- choose a renderer from the current topic, not from the last generated deck
- use the template database as layout grammar, never as a copied master
- reject any slide that carries old-topic symbols into a new-topic deck

For example, a Shanghai city deck must use city photography, maps, landmark rhythm, and urban editorial layouts. It must not reuse bagua, five-elements, four-pillars, seal stamps, or phone-wireframe motifs from a Bazi mini-program defense deck.

## Same-Topic Reference Scan Rule

Before creating a deck, search the web for same-topic PPTs, templates, or public slide examples. Learn how similar decks usually structure the topic before designing a fresh version.

Rules:

- inspect 3-5 same-topic references before planning
- learn common sections, visual rhythm, page types, and recurring weaknesses
- do not copy templates or text
- save a compact `topic_reference_scan`
- use the scan to avoid both ignorance and sameness
- data pages are optional; use them only when the slide job needs numbers, comparison, or results

## Local Template Knowledge Base Rule

Use `<template-library>` as the local PPT template knowledge base before creating visual references.

Required steps:

- search the local template index at `inputs/template_knowledge_base_index.json`
- choose 3-8 candidate templates that match the current topic, audience, deck type, and desired visual language
- inspect candidate file names, folders, preview images, and available PPTX/PDF/JPG assets
- learn layout grammar, page rhythm, palette, typography, and diagram habits from candidates
- do not copy a whole template as the final deck unless the user explicitly asks for direct template application
- use matched templates to brief Image2 visual references, then reconstruct the final PPTX as editable elements
- record `template_knowledge_base_candidates` in the deck plan

## Template-First PPTX Rule

When an existing PPT, template, screenshot, PDF, or reference deck is available, inspect it before creating or editing a deck.

Inspect:

- slide size and aspect ratio
- fonts, title hierarchy, body hierarchy
- colors, brand palette, background system
- footer, page number, logo, safe margins
- recurring layouts and page types
- which pages should be preserved, lightly formatted, restructured, or rebuilt

Do not jump straight into generation. Produce a plan first when the user is asking for a workflow or template-based production.

## Editable Delivery Rule

The deliverable is an editable PPTX, not a set of flattened images.

Keep native:

- text, dates, labels, and footers
- tables and simple charts
- cards, panels, dividers, backgrounds
- timelines, flowcharts, architecture diagrams, connectors
- simple icons and grouped shapes

Use raster images only for photos, screenshots, textures, complex illustrations, and generated visual assets. Never flatten an entire slide into a single bitmap unless the slide is intentionally a full-bleed photo page with editable text layered on top.

## Slide-Specific Asset Rule

Every slide needs a topic-specific proof object, but not every slide needs a generated image. Choose the smallest useful visual:

- a source-backed chart, table, screenshot, or photo
- an editable process, architecture, comparison, map, or wireframe
- a generated illustration when no better evidence asset exists
- a background or atmosphere image for covers and section openers

Rules:

- Use Image2 only when it materially improves the slide or provides replaceable visual direction.
- If Image2 is used, create a slide-specific prompt based on the claim and proof object.
- Do not use one repeated image across the whole deck.
- Keep all readable slide text editable; generated images should avoid final body text.
- Use the generated image as visual material, then rebuild diagrams, cards, labels, titles, and lists with native PPT elements.
- Record each asset's source, role, and path in the deck plan.

## Illustration And Editorial Text Layout Rule

Illustrations in PPT must serve the slide's message, not merely decorate the page.

Rules:

- Use full-bleed Image2 backgrounds mainly for cover, section opener, closing, or highly emotional hero pages.
- For ordinary content pages, use Image2 images as editorial illustrations, cropped panels, object cutouts, atmosphere strips, or inset scenes that interact with the text.
- Do not put every paragraph into bordered boxes. Use scale, alignment, proximity, whitespace, and contrast to create hierarchy.
- Avoid overusing mechanical bars, step blocks, and rigid card grids when the topic is artistic, cultural, luxury, lifestyle, or brand-oriented.
- Each slide needs a visual role: hero image, evidence image, metaphor image, process scene, product still life, texture layer, map, or diagram.
- The image and copy must share one composition: text can wrap around, overlap with safe contrast, align to image edges, or sit in intentional negative space.
- Keep readable text editable and separate from generated images.
- Use short editorial copy: one headline claim, one supporting line, and only the necessary labels.

## Text-Image Separation And Illustration Variety Rule

Text and image must not occupy the same readability zone. Do not place readable text directly on top of busy images. Use clear separation unless the slide is a deliberate cover/hero page with a controlled blank image area and strong contrast overlay.

Required:

- Keep text and illustration in separate zones: left/right split, top/bottom split, central image with margin notes, or image strip with independent text column.
- Do not cover the subject of an image with text, labels, or cards.
- Use alignment guides and consistent margins so the image edge and text block edge feel related.
- Use sufficient contrast and whitespace around text.
- Prefer short image captions beside or below the illustration rather than text over the illustration.

Illustration insertion styles must vary across a deck. Choose from:

- full-bleed hero image: cover, section opener, closing only
- half-page image panel: editorial split page
- inset framed illustration: content page with a clear text column
- cropped detail strip: mood, texture, or object close-up
- cutout object: product or icon-like object beside text
- gallery collage: 2-4 images for collections or audience scenes
- background texture band: subtle visual atmosphere behind non-body areas
- diagram companion: illustration supports a native editable diagram beside it
- spread continuation: one image motif extends across adjacent slides without repeating the same layout

Avoid using the same insertion style on more than 2 consecutive content slides. For brand, art, fashion, luxury, culture, and lifestyle decks, prioritize editorial image panels, cutouts, cropped details, and gallery layouts over rigid bordered boxes.

## Slide-Matched Image2 Brief Rule

Each Image2 asset must be generated from the specific slide copy, not from a generic deck theme.

Required:

- Before generating the image, identify the slide's claim, proof object, and visual role.
- The prompt must name the slide's actual subject: timeline, author matrix, product collection, scent structure, customer segment, process, comparison, or chart.
- The generated image must visually support the same idea as the text. If the text discusses perfumers, the image should show author/perfumer/archive cues; if the text discusses scent structure, the image should show layered ingredients or fragrance strata.
- Do not reuse a generic brand mood image on a slide whose content is structural, analytical, or comparative.
- If the slide uses a bar chart, column chart, metric wall, dense diagram, or other large structural visual, use a full-page or near-full-page Image2 visual foundation that matches the chart's meaning, then overlay the editable chart/text in a clean separated zone.
- If the slide is a normal narrative or editorial content page, use Image2 as a separated illustration panel, cutout, collage, or detail crop.
- Record the intended image role in the slide plan: `full_bleed_chart_foundation`, `editorial_panel`, `cutout_object`, `gallery_collage`, `detail_strip`, `diagram_companion`, or `hero_background`.

## Image Whitespace Adaptation Rule

Do not decide "background vs illustration" only from the slide type. First inspect the generated image composition.

If an Image2 asset already contains a large clean whitespace area, use it as a writing background and place editable text inside that whitespace. This is preferable to cropping the image into a small inset panel.

Required:

- Detect the image's main subject area and whitespace area before layout.
- Put text in the whitespace zone, not over the subject zone.
- If whitespace is on the right, place text on the right; if whitespace is on the left, place text on the left.
- If the image has clean top/bottom whitespace, use a horizontal text band there.
- Add a light contrast overlay only when needed, and avoid hiding the original image texture.
- Do not crop away useful whitespace.
- If the image has no safe whitespace, use it as an illustration panel and keep text in a separate zone.
- For each slide, record `image_composition`: `left_subject_right_whitespace`, `right_subject_left_whitespace`, `center_subject_margin_whitespace`, `full_busy`, or `gallery`.

## Per-Slide Decision Rule

Treat every slide as a separate decision:

- `preserve`: content and structure are already good
- `format_only`: keep structure, fix alignment, hierarchy, fonts, spacing
- `restructure`: keep content, change layout and visual object
- `rebuild`: recreate the slide with a new editable structure

Do not apply one operation to the whole deck.

Each slide needs:

- claim
- proof object
- layout family
- visual brief
- asset source
- editable units
- QA checks

## What Makes A Good Slide

- one slide, one job
- headline states the conclusion
- body text is scannable in 5 seconds
- proof object is visually dominant
- decoration stays in fixed zones
- reading order is obvious
- all readable text remains editable

If a slide only contains bullets, it is incomplete. If a slide contains decoration but no proof object, it is incomplete.

## Narrative Depth Rule

Every deck needs a `narrative_system` before slide writing. The narrative system must define a fresh angle, content depth, varied text frames, and anti-generic writing rules.

Each slide needs:

- a sharp claim
- 3-6 support points
- a distinct text role such as hook, route, contrast, role grid, structure, number impression, or closing reflection
- a short detail line when it helps, without showing sources unless requested
- a speaker note that explains the reasoning

Reject decks where every slide uses the same text frame. Reject slides that only say generic things such as "rich culture", "long history", "convenient transport", "broad prospects", or "good experience" without a place, number, process, comparison, scene, or case.

## Layout And Visual Variety Rule

Do not use one text template or one page layout throughout a deck. Match the slide structure to the slide job.

Required variation:

- cover or opening hook
- roadmap or reading route
- contrast or problem/solution split
- cards for people, objects, features, or roles
- process flow when explaining steps
- architecture/layer diagram when explaining systems
- metric wall or chart when explaining numbers
- closing reflection or action page

Each non-cover slide should include at least one meaningful visual object: illustration, icon group, flowchart, architecture diagram, screenshot, map, chart, table, or image. Decorative motifs do not count.

Alignment rules:

- same type of elements must share size, spacing, and alignment
- body text should align consistently inside a page
- decoration must stay in fixed safe zones
- remove unused motifs, repeated stickers, and unrelated symbols
- preview images override JSON checks; if a slide looks messy, it fails

## Required Layout Variety

For a 10-12 page deck, use at least five macro-layouts:

- hero cover
- agenda timeline
- problem/solution split
- persona or feature cards
- process flow
- architecture layers
- UI or screenshot explanation
- technology stack cards
- issue/solution map
- metric wall
- closing roadmap

Do not use the same layout for three consecutive slides.

## Template Database Rule

Use the template database as a style grammar source, not as a page-copy machine.

Before generation:

1. Read the template database summary when supplied.
2. Rank template families by topic, deck type, audience, and style.
3. Select 3-5 families.
4. Reuse layout grammar, color role, panel structure, image rhythm, and card/diagram systems.
5. Rebuild every slide as editable PPT units.

For Chinese culture decks, prioritize national-style, red/gold, heritage, and restrained Chinese visual systems. Use minimalist technical templates only for architecture, stack, and data clarity.

For technical decks, prioritize minimalist, business, gray/white, and structured report templates. Keep theme motifs out of technical diagrams unless they encode meaning.

## Image2 To Editable Rule

Image2/gpt-image-2 output is a visual reference or asset source, not the final slide.

Decompose generated or reference images into:

- background
- title block
- body text blocks
- panels
- cards
- icons
- connectors
- image slots
- charts/tables

Rebuild text, cards, connectors, diagrams, and panels with native PPT elements. Keep only true photos, textures, illustrations, and complex decorative art as raster images. Reject full-slide bitmap decks.

## Asset Priority

1. user-provided screenshots/images
2. source-document images
3. local template asset library
4. official or attributable web images
5. generated illustrations
6. editable placeholders

Every image must prove, explain, or establish identity. Do not use random decorative images.

## Local Illustration Asset Library

When a workspace has a learned template library, convert extracted template media into a reusable asset library and use it before web search.

Expected current library shape:

- manifest: `outputs/asset_library_999/asset_manifest.json`
- category index: `outputs/asset_library_999/category_index.json`
- image storage: `outputs/asset_library_999/images/`

Rules:

- Deduplicate by content hash.
- Prefer hardlinks to avoid copying large template-media folders.
- Keep category, source path, dimensions, usage hints, and tags.
- Add compact `asset_choices` to each slide plan.
- Select assets by slide role plus topic, not by color alone.
- Use semantic query expansion across Chinese/English style and domain terms.
- Use local assets as identity/proof support, while diagrams, text, cards, and connectors remain editable PPT elements.

## Web Illustration Search

Use web image search only when user/source assets and the local template asset library are insufficient.

Rules:

- Search with bilingual queries that combine topic, style, object, and slide role.
- Save candidates with image URL, source URL, title, query, and license caveat.
- Filter out irrelevant candidates aggressively.
- Never embed unattributed web images silently.
- If confidence is low, fall back to editable diagrams, wireframes, or Image2 reference art rebuilt into PPT units.

## Chinese-Style Deck Rules

- Use motifs as structure, not stickers.
- Put motifs in header, footer, corner, frame, or divider zones.
- Do not scatter raw characters such as `卦`, `金`, `木`, `水`, `火`, `土` as decoration.
- Four pillars, five elements, and bagua must be diagrams/icons with meaning.
- Technical pages should keep cultural styling limited to header/footer.

## QA Checklist

Before delivering:

- no pure-text slides
- no missing proof objects
- no unrelated decoration
- no repeated layout runs
- no text overflow
- no chaotic alignment
- no full-slide bitmap decks
- all readable text editable
- diagrams use native shapes/connectors
- preview PNGs inspected
- montage preview generated when possible
- font substitution or missing-font risks reported
- PPTX opens in PowerPoint

## Algorithm And Token Economy

- Cache source extraction as compact `source_brief`.
- Keep only short points, section titles, and bucketed evidence in the deck plan.
- Do not put raw document paragraphs into the plan.
- Use template database results as retrieval pointers.
- Keep 3-5 selected template families and at most 4 representative templates.
- Run token QA before rendering.
- If token QA warns, compress bullets and template context before generating.

For generalization:

- Choose flow by deck type: defense, report, business review, product demo, teaching, pitch, proposal.
- Use domain-specific mapping only when detected.
- Otherwise use generic source points and section titles.
- Keep proof objects tied to layout role so the workflow can transfer across topics.
