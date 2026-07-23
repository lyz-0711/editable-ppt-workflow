---
name: codex-ppt-director-outline-visual-plan
description: Use when making a new PPT deck, rebuilding a PPT workflow, or planning a presentation before generation. This skill directs topic research, audience intent, slide narrative, page-by-page layout strategy, editable delivery rules, visual language, and QA criteria before any PPTX is created.
metadata:
  short-description: PPT director for outline, narrative, visual strategy, and editable delivery planning
---

# Codex PPT Director: Outline And Visual Plan

Use this skill before creating or rebuilding any PPT. The goal is to make a fresh, topic-specific deck plan instead of reusing one generic template or one repeated writing frame.

## Required Workflow

1. Clarify the job
   - Identify audience, scene, duration, purpose, topic, language, required page count, and whether the deck is for teaching, reporting, defense, sales, training, policy explanation, or public speech.
   - If the user provides source files, inspect those first and preserve critical facts.
   - If the user asks not to start yet, stop at the plan stage.

2. Search and learn same-topic references
   - Before writing the deck, search the web for same-topic PPTs, lecture outlines, official pages, and visual examples.
   - Learn common structure, useful diagrams, page types, and visual conventions.
   - Do not copy one deck. Extract reusable principles and then create a new plan.

3. Build a topic-specific narrative
   - Avoid a fixed universal sequence like background / problem / solution / summary unless it fits the topic.
   - Choose a narrative shape that matches the task:
     - decision guide
     - teaching course
     - project defense
     - policy explainer
     - city or culture introduction
     - business proposal
     - product demo
     - research report
   - Each slide must answer one specific question.

4. Vary page writing frames
   - Do not use the same title + bullets frame across the deck.
   - Assign each slide a content frame such as:
     - map
     - timeline
     - checklist
     - comparison
     - matrix
     - workflow
     - architecture
     - case walkthrough
     - quote or principle
     - dashboard
     - risk card group
     - before/after
     - storyboard
   - Use concise complete sentences, not broken keyword fragments.

5. Define visual direction
   - Create a fresh design system per deck: palette, typography, spacing, grid, icon style, illustration style, chart style, and page rhythm.
   - The visual language must come from the topic, not from a previous deck.
   - State which pages need illustrations, which need diagrams, which need screenshots, and which should stay mostly typographic.

6. Enforce editable PPTX rules
   - Text must remain text.
   - Simple charts, lines, arrows, tables, cards, icons, and diagrams should be PowerPoint-native shapes when possible.
   - Use bitmap images only for photos, complex illustrations, rich backgrounds, or generated visual references.
   - Never flatten a whole slide into one image unless the user explicitly accepts a non-editable poster.

7. Plan QA before creation
   - Plan how to render slide PNGs, build a montage, inspect text overflow, verify fonts, verify page ratio, and check that the deck opens locally.

## Output Plan Format

When planning, produce:

- Deck purpose and audience
- Same-topic reference findings
- Fresh narrative strategy
- Slide-by-slide plan with layout type, key message, visual asset, and editable element plan
- Design system
- QA checklist

## Quality Bar

A good plan should make it impossible to produce a monotonous pure-text deck. Every slide must have a reason to exist, a different visual job, and a clear editable construction method.
