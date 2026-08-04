# Reconstruction Modes And Asset Resolution

## Mode Selection

### Fast

Use when:

- the page uses a clear grid;
- most content is text, cards, tables, arrows, or repeated components;
- many slides share a visual system;
- turnaround matters more than decorative micro-detail.

Process:

1. Infer grid and repeated components once.
2. Convert text and simple geometry to native objects.
3. Resolve icons from the local manifest.
4. Keep complex source artwork as independent assets.
5. Run one full preview pass and local repairs.

### Hybrid

Use by default.

Process:

1. Rebuild text, cards, tables, charts, flows, and architecture natively.
2. Reuse source images and icon-pack assets independently.
3. Generate only genuinely missing complex artwork.
4. Run structural QA plus source/preview comparison.

### Fidelity

Use when:

- the user requests close visual reproduction;
- the source has dense layering, unusual typography, or complex infographics;
- the page is a flagship BP, sales, or architecture page;
- small alignment and style deviations materially matter.

Process:

1. Calibrate coordinates from source pixels to slide coordinates.
2. Record exact z-order, typography, strokes, fills, and crop windows.
3. Compare source and preview after each structural pass.
4. Re-import the PPTX and compare again.
5. Keep a deviation ledger for unresolved differences.

## Asset Resolution Priority

1. User-provided or source-deck SVG/PNG/photo assets.
2. Project-local icon manifest.
3. Native PowerPoint shape or simple SVG reconstruction.
4. Independently extracted source asset when the user owns or may reuse it.
5. Image generation for missing complex art.

Reject:

- generated icons when an appropriate pack icon exists;
- fake text inside images;
- mixed icon families without an intentional reason;
- assets without a known source or reuse status;
- repeated generation of the same component.

## Component Cache

Cache repeated elements by a stable component key:

```text
<role>:<normalized-label>:<style-family>:<size-class>
```

Examples:

```text
icon:ai-chip:industrial-outline:md
card:metric:navy-gold:lg
header:section-title:brand-a:wide
```

Reuse the same resolved asset and style for matching keys across a deck.
