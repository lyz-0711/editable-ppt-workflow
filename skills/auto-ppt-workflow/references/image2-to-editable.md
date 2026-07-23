# Image2 To Editable PPT Reference

Use Image2/gpt-image-2 to explore visual direction, then rebuild the slide as editable PowerPoint units.

## Layer Contract

| Image2 layer | PPT editable replacement |
|---|---|
| flat background color | rectangle fill |
| gradient or texture | image only if texture matters; otherwise shape fills |
| photo / illustration | image slot with crop metadata |
| title / subtitle | editable text box |
| body copy | editable text box |
| card / panel | editable shape |
| divider / connector | editable line or connector |
| icon / motif | SVG/icon or simple editable shape group |
| chart / table | editable chart/table or shape-built chart |

## Hard Rules

- Do not place the Image2 output as a full-slide picture in the final PPT.
- Do not bake body text, bullet lists, captions, data labels, or technical labels into the image.
- Allow in-image text only for stable decorative lettering or mood words.
- Preserve image prompts and a decomposition manifest so the deck can be regenerated.

## Decomposition Manifest

For each slide, record:

- `reference_image`
- `layout_family`
- `editable_units`
- `raster_units`
- `text_units`
- `rebuild_notes`
- `known_noneditable_parts`

The PPT passes only if the main reading path is editable.
