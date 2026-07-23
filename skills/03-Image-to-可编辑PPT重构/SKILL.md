---
name: image-to-editable-ppt-reconstruction
description: Use when converting an Image2 full-slide reference, screenshot, template page, or raster visual into an editable PowerPoint deck using native text, shapes, lines, charts, tables, icons, and separate image assets.
metadata:
  short-description: Rebuild visual references into editable PPTX elements
---

# Image To Editable PPT Reconstruction

Use this skill after a full-slide visual reference, screenshot, template, or Image2 render exists. The goal is to reproduce the visual direction while keeping the PPTX editable.

## Core Principle

Do not paste the entire image as the final slide. Rebuild it from the smallest practical editable elements.

## Primary Reconstruction Directive

When the user uploads an image and asks for PPT reconstruction, recreate the image as a high-quality editable PPTX file. Do not use the original image as a full-slide background. Analyze, decompose, redraw, and rebuild the slide at element level.

Production requirements:

- Reproduce the original layout, aspect ratio, colors, text, hierarchy, shapes, icons, arrows, tables, and charts as closely as possible.
- Set the PowerPoint page size from the source image ratio, establish a coordinate mapping, and place elements according to the original position, size, angle, and layer order.
- Rebuild all readable text with native PowerPoint text boxes. Use Microsoft YaHei for Chinese text unless the user requests another font. Ensure Chinese text is accurate, clear, not garbled, not overflowing, and not covered.
- Rebuild simple shapes, color blocks, lines, arrows, flow boxes, rounded rectangles, borders, and background areas with native PowerPoint shapes. Remove unnecessary shadows.
- Rebuild tables with native PowerPoint tables or editable shape groups.
- Rebuild pie charts, bar charts, line charts, donut charts, and similar charts with native PowerPoint chart objects when practical. If exact data cannot be read, estimate by visual proportion and state that estimation in the reconstruction notes.
- Do not crop icons from the source image. Redraw every icon with an image generation model as a transparent-background asset, then place it in the PPT.
- Redraw complex pictures, decorations, complex shapes, and illustration elements with an image generation model as transparent-background assets, then position them in the PPT.
- Ensure generated icons and complex assets have transparent alpha channels, no white edge, no watermark, no fake readable text, no garbled text, and a style consistent with the source image.
- Prefer editable native objects for anything simple enough to draw. Use generated transparent bitmap assets only for icons, complex illustrations, complex decoration, photos, textures, or shapes that cannot be accurately rebuilt as native PPT objects.

Standard workflow:

1. Analyze the source image structure and every visible element.
2. Build an element inventory and classify each item as text, shape, arrow, table, chart, icon, complex image, decoration, or background.
3. Rebuild text, simple shapes, arrows, tables, and charts with native PPT objects.
4. Redraw all icons and complex imagery as transparent-background generated assets.
5. Assemble all objects in PPT according to the source image coordinates, proportions, and layer order.
6. Compare the preview against the source image, then proactively fix text errors, overflow, misalignment, overlap, clipping, transparency problems, and wrong layers.
7. Deliver the final editable PPTX with a brief reconstruction note.

Final delivery standard:

- Provide the PPTX file path or link.
- The original source image is not used as a full-slide background.
- All readable text is independently editable.
- Simple shapes and arrows are editable and avoid unnecessary shadows.
- Tables and charts are editable where practical.
- Icons and complex images are redrawn transparent assets.
- The page closely matches the source image.
- There is no garbled text, text overflow, element misalignment, or image clipping.

## Required Workflow

1. Inspect the source image or reference slide
   - Determine canvas ratio, grid, margins, title zone, content zones, color palette, typography, visual hierarchy, and repeated components.
   - Identify what is content and what is decoration.

2. Decompose into minimal units
   - Text blocks
   - Cards
   - Lines and arrows
   - Icons
   - Charts
   - Tables
   - Photo or illustration regions
   - Background texture
   - Decorative borders or dividers

3. Decide reconstruction method
   - Editable text: all titles, labels, bullets, captions, dates, numbers.
   - Native shapes: cards, badges, pills, boxes, arrows, dividers, progress bars, timelines, matrices.
   - Native charts/tables: simple bar, line, pie, matrix, comparison table.
   - SVG/icons: icons and simple vector motifs if native shapes are insufficient.
   - Bitmap images: photos, rich illustrations, textures, complex backgrounds only.

4. Rebuild with strict layout discipline
   - Use consistent margins, grid tracks, alignment, and spacing.
   - Do not scatter decorative symbols.
   - Do not mix too many colors, fonts, or icon styles.
   - Each slide should have a clear main reading path.

5. Preserve topic-specific variety
   - Reconstruct a visual system, not a single repeated template.
   - Use different layout families when content changes:
     - cover
     - map
     - timeline
     - matrix
     - cards
     - workflow
     - checklist
     - case page
     - closing page

6. Render and verify
   - Export every slide to PNG.
   - Build a montage.
   - Inspect for text overflow, misalignment, element overlap, unreadable fonts, broken images, and inconsistent rhythm.
   - Verify PPTX package structure and openability.

## Reconstruction Notes Format

For each slide, record:

- Reference image path
- Elements kept as bitmap
- Elements rebuilt as text
- Elements rebuilt as shape
- Elements rebuilt as chart/table
- Layout grid and margins
- QA result

## Quality Bar

The final PPT should look intentionally designed and remain editable. If a user clicks the slide, they should be able to edit the title, labels, cards, lines, diagrams, and simple charts directly.
