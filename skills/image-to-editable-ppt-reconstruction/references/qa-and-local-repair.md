# QA And Local Repair

## QA Layers

1. Content
   - OCR/readback matches titles, labels, numbers, and table cells.
   - Estimates and unresolved content are disclosed.

2. Geometry
   - Elements remain inside the canvas.
   - Alignment, spacing, crop windows, and z-order match the reference.
   - Connectors do not cross labels or nodes.

3. Editability
   - Readable text is native.
   - Simple shapes, tables, charts, flows, and architecture remain editable.
   - No full-slide bitmap hides the structure.

4. Visual similarity
   - Compare source and preview at the same size.
   - Review pixel similarity and edge similarity as signals, not as a substitute for judgment.
   - Inspect every slide at full size.

5. Package
   - Run OfficeCLI `validate`, `view issues`, and `view stats` when available.
   - Render an OfficeCLI contact sheet as an independent preview path.
   - Re-import the final PPTX.
   - Check overflow, clipping, out-of-bounds objects, missing media, and font substitution.
   - Open the final file in PowerPoint when available.

OfficeCLI results are complementary: a passing schema and zero reported issues do not prove visual fidelity. Full-size source/preview judgment remains the acceptance gate.

## Local Repair Ledger

Record only failed elements:

```json
{
  "repairs": [
    {
      "element_id": "icon-ai-03",
      "failure": "semantic_mismatch",
      "action": "replace_from_icon_pack",
      "status": "pending"
    }
  ]
}
```

Repair order:

1. wrong or missing text;
2. overflow and clipping;
3. incorrect geometry or z-order;
4. icon or image mismatch;
5. decorative micro-detail.

Rebuild the whole slide only when the coordinate mapping, grid, or page hierarchy is fundamentally wrong.
