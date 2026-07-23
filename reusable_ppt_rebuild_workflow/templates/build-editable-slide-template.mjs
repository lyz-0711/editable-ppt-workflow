import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

// Copy this file into:
//   work/presentations/<task-slug>/tmp/build-<task-slug>.mjs
// Then edit TASK_SLUG, OUTPUT_NAME, source notes, assets, text, table data, and coordinates.

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "../../../..");
const TASK_SLUG = "replace-task-slug";
const OUTPUT_NAME = "replace-output-name_16比9可编辑版.pptx";
const OUT = path.join(ROOT, "outputs", OUTPUT_NAME);
const PREVIEW = path.join(__dirname, "preview");
const ASSETS = path.join(__dirname, "assets");

const W = 1600;
const H = 900;
const FONT = "Microsoft YaHei";
const BLUE = "#0755BB";
const BLUE_DARK = "#003F9E";
const BLUE_LINE = "#9EC3F2";
const TEXT = "#111111";

async function writeBlob(file, blob) {
  await fs.writeFile(file, new Uint8Array(await blob.arrayBuffer()));
}

async function readImageBlob(name) {
  const bytes = await fs.readFile(path.join(ASSETS, name));
  return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
}

function shape(slide, geometry, position, fill, line = { style: "solid", fill: "none", width: 0 }, extra = {}) {
  return slide.shapes.add({ geometry, position, fill, line, ...extra });
}

function textbox(slide, value, position, style = {}, name) {
  const box = slide.shapes.add({
    geometry: "textbox",
    name,
    position,
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  box.text = value;
  box.text.style = {
    fontFamily: FONT,
    fontSize: 24,
    color: TEXT,
    alignment: "center",
    verticalAlignment: "middle",
    ...style,
  };
  return box;
}

function rect(slide, left, top, width, height, fill, name) {
  return shape(slide, "rect", { left, top, width, height }, fill, { style: "solid", fill: "none", width: 0 }, { name });
}

function addInlineText(slide, y, segments, startX, fontSize = 24, h = 38) {
  let x = startX;
  for (const [value, width, style = {}] of segments) {
    textbox(slide, value, { left: x, top: y, width, height: h }, { fontSize, alignment: "left", ...style }, `inline-${y}-${x}`);
    x += width;
  }
}

function addSimpleTable(slide, cfg) {
  const { x, y, columns, headers, rows, total, rowH = 58, headerH = 56, totalH = 70 } = cfg;
  const w = columns.reduce((a, b) => a + b, 0);
  const colX = [x];
  for (let i = 1; i < columns.length; i += 1) colX.push(colX[i - 1] + columns[i - 1]);

  shape(
    slide,
    "rect",
    { left: x, top: y, width: w, height: headerH + rows.length * rowH + (total ? totalH : 0) },
    "#FFFFFF",
    { style: "solid", fill: "#C0D9F7", width: 1 },
    { name: "table-frame" },
  );
  rect(slide, x, y, w, headerH, "linear(0deg, #003D98 0%, #126ED8 100%)", "table-header");

  headers.forEach((header, c) => {
    textbox(
      slide,
      header,
      { left: colX[c] + 4, top: y + 2, width: columns[c] - 8, height: headerH - 4 },
      { fontSize: 24, bold: true, color: "#FFFFFF" },
      `header-${c}`,
    );
  });

  rows.forEach((row, r) => {
    const ry = y + headerH + r * rowH;
    rect(slide, x, ry, w, rowH, r % 2 === 0 ? "#FFFFFF" : "#F7FBFF", `row-bg-${r + 1}`);
    row.forEach((cell, c) => {
      textbox(
        slide,
        cell.text,
        { left: colX[c] + 6, top: ry + 2, width: columns[c] - 12, height: rowH - 4 },
        { fontSize: cell.fontSize ?? 22, bold: cell.bold ?? false, color: cell.color ?? TEXT },
        `row-${r + 1}-col-${c + 1}`,
      );
    });
    rect(slide, x, ry + rowH - 1, w, 1, "#C7DEF8", `row-line-${r + 1}`);
  });

  let cx = x;
  for (let c = 0; c < columns.length - 1; c += 1) {
    cx += columns[c];
    rect(slide, cx, y, 1.2, headerH + rows.length * rowH + (total ? totalH : 0), "#98C3F6", `table-col-line-${c}`);
  }

  if (total) {
    const ty = y + headerH + rows.length * rowH;
    rect(slide, x, ty, w, totalH, "linear(0deg, #0042A4 0%, #126ED8 100%)", "table-total-bg");
    textbox(slide, total.label, { left: x, top: ty, width: total.labelWidth, height: totalH }, { fontSize: 28, bold: true, color: "#FFFFFF" }, "table-total-label");
    textbox(slide, total.value, { left: x + total.labelWidth, top: ty, width: w - total.labelWidth, height: totalH }, { fontSize: 28, bold: true, color: "#FFFFFF" }, "table-total-value");
  }
}

async function main() {
  await fs.mkdir(path.dirname(OUT), { recursive: true });
  await fs.mkdir(PREVIEW, { recursive: true });

  const presentation = Presentation.create({ slideSize: { width: W, height: H } });
  const slide = presentation.slides.add();
  slide.background.fill = "#FFFFFF";

  // 1. Editable native shapes and text.
  shape(slide, "roundRect", { left: 24, top: 24, width: 1552, height: 180 }, "#F7FBFF", { style: "solid", fill: "none", width: 0 }, { borderRadius: 18, name: "top-card" });
  textbox(slide, "替换标题", { left: 80, top: 40, width: 500, height: 54 }, { fontSize: 32, bold: true, color: "#FFFFFF" }, "page-title");

  addInlineText(slide, 120, [
    ["这里放普通正文，", 230],
    ["这里放重点文字", 220, { color: BLUE_DARK, bold: true }],
    ["，所有内容都是可编辑文本。", 360],
  ], 90, 24);

  // 2. Optional image assets. Ensure assets are transparent PNGs.
  // const icon = await readImageBlob("icon.png");
  // slide.images.add({ blob: icon, contentType: "image/png", alt: "generated icon", fit: "contain", position: { left: 40, top: 40, width: 80, height: 80 } });

  // 3. Example editable table.
  addSimpleTable(slide, {
    x: 60,
    y: 260,
    columns: [100, 420, 180, 200],
    headers: ["序号", "建设内容", "总价（万元）", "备注"],
    rows: [
      [
        { text: "1", bold: true, color: BLUE_DARK },
        { text: "示例项目一" },
        { text: "100", bold: true, color: BLUE_DARK },
        { text: "定制开发" },
      ],
      [
        { text: "2", bold: true, color: BLUE_DARK },
        { text: "示例项目二" },
        { text: "50", bold: true, color: BLUE_DARK },
        { text: "产品软件" },
      ],
    ],
    total: { label: "合计", value: "150", labelWidth: 520 },
  });

  const notes = `Reference image: replace-source-image-path
Canvas: strict 1600 x 900 16:9.
Source image is not embedded as background.
Editable text: replace with actual scope.
Editable shapes: replace with actual scope.
Generated transparent assets: replace with actual asset list.
Data check: replace with sum/check logic.
Font: Microsoft YaHei.
`;
  await fs.writeFile(path.join(__dirname, "source-notes.txt"), notes, "utf8");

  await writeBlob(path.join(PREVIEW, `${TASK_SLUG}.png`), await presentation.export({ slide, format: "png", scale: 1 }));
  const layout = await slide.export({ format: "layout" });
  await fs.writeFile(path.join(PREVIEW, `${TASK_SLUG}.layout.json`), await layout.text(), "utf8");
  const inspect = await presentation.inspect({ kind: "slide,textbox,shape,image,table,chart", maxChars: 40000 });
  await fs.writeFile(path.join(PREVIEW, `${TASK_SLUG}.inspect.ndjson`), inspect.ndjson, "utf8");

  const pptx = await PresentationFile.exportPptx(presentation);
  await pptx.save(OUT);
  console.log(OUT);
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
