# Reconstruction Plan

Create `reconstruction-plan.json` before rendering. Validate it against `assets/reconstruction-plan.schema.json` and with `scripts/validate_reconstruction_plan.py`.

## Required Structure

```json
{
  "schema_version": 1,
  "mode": "hybrid",
  "source": {
    "path": "source.png",
    "width": 1600,
    "height": 900
  },
  "target": {
    "width": 1600,
    "height": 900
  },
  "elements": [
    {
      "id": "title-01",
      "type": "text",
      "role": "title",
      "bbox": {"x": 90, "y": 60, "width": 720, "height": 80},
      "z_index": 10,
      "editable": true,
      "confidence": 0.98,
      "status": "resolved",
      "reconstruction": "native_text",
      "content": "项目架构",
      "component_key": "title:section:brand-a:wide"
    }
  ]
}
```

## Element Types

- `text`
- `shape`
- `connector`
- `table`
- `chart`
- `icon`
- `image`
- `group`
- `background`

## Reconstruction Strategies

- `native_text`
- `native_shape`
- `native_table`
- `native_chart`
- `icon_pack`
- `source_asset`
- `generated_asset`
- `group`

## Confidence And Status

- `confidence >= 0.90`: render automatically.
- `0.70 <= confidence < 0.90`: render and include in the QA ledger.
- `confidence < 0.70`: set `status` to `review_required`.

Use `review_required` for unreadable text, uncertain chart values, unclear icon meaning, or ambiguous grouping.

## Coordinate Mapping

Keep bounding boxes in source-pixel coordinates. Map to target coordinates with:

```text
target_x = source_x * target_width / source_width
target_y = source_y * target_height / source_height
```

If the source and target ratios differ, record the chosen crop, letterbox, or remap policy instead of silently stretching the page.
