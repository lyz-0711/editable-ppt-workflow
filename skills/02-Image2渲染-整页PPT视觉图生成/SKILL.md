---
name: image2-full-slide-ppt-visual-render
description: Use when a PPT needs Image2 or image generation to create full-slide visual references, hero pages, illustration directions, style boards, or visual mockups before rebuilding the deck as editable PPTX.
metadata:
  short-description: Generate full-slide visual references with Image2 while preserving an editable-PPT reconstruction path
---

# Image2 Full-Slide PPT Visual Rendering

Use this skill when visual quality needs to be explored with generated images or visual references. The output of this stage is a visual reference, not the final editable PPTX.

## Core Principle

Image2 may create a beautiful full-slide preview, but the final deck should be reconstructed from editable PowerPoint text, shapes, charts, tables, and separately placed image assets. Do not deliver a deck made of full-page screenshots unless the user explicitly asks for image-only slides.

## Required Workflow

1. Start from the director plan
   - Confirm the slide purpose, visual style, audience, and editable reconstruction needs.
   - Identify which slides benefit from Image2:
     - cover
     - section opener
     - conceptual illustration
     - complex visual mood board
     - scene illustration
     - photo-like background
     - style reference for a diagram

2. Create a visual prompt per slide
   - Include page ratio, topic, composition, focal hierarchy, colors, icon/illustration style, lighting, spacing, and forbidden elements.
   - Avoid generic stock-photo prompts.
   - Match the deck's design system.
   - If the deck uses local or online reference images, describe how the new image should align with them.

3. Keep text out of generated images
   - Generated images should avoid final readable text unless used only as a reference.
   - Titles, subtitles, labels, dates, data, captions, and bullet content must be added later as editable PPT text.

4. Generate separable visual assets when possible
   - Prefer separate illustrations, background textures, icons, decorative motifs, character poses, product cutouts, and scene fragments over one locked full-slide image.
   - If a full-slide mockup is generated, also list the minimal units to extract:
     - background
     - cards
     - icons
     - arrows
     - charts
     - illustrations
     - decorative dividers
     - photo areas

5. Save asset metadata
   - Record prompt, source, intended slide, usage rights note if web-sourced, and reconstruction notes.
   - Store generated or sourced assets in a topic-specific assets folder, not a global reused pile unless explicitly approved.

6. Hand off to reconstruction
   - For each visual, produce a decomposition note:
     - what stays as image
     - what becomes editable text
     - what becomes editable shapes
     - what becomes native chart/table
     - what should be replaced by icon library or SVG

## Image Prompt Checklist

Each prompt should specify:

- 16:9 slide composition
- clear focal area
- safe area for editable title text
- consistent palette
- no random decorative clutter
- no embedded body text
- topic-specific visual symbols
- clean edges suitable for PPT reconstruction

## Quality Bar

The generated visual should make the deck richer, but the final PPTX must remain easy to edit. A beautiful locked image is not enough.
