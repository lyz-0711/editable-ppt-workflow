import fs from "node:fs/promises";
import fsSync from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

const args = parseArgs(process.argv.slice(2));
const planPath = path.resolve(required(args, "plan"));
const outDir = path.resolve(args["out-dir"] ?? "outputs");
const previewDir = path.join(outDir, "previews");
const deckDir = path.join(outDir, "decks");
const plan = JSON.parse(await fs.readFile(planPath, "utf8"));
validatePlan(plan);

const artifact = await loadArtifactTool();
const Presentation = artifact.Presentation ?? artifact.default?.Presentation;
const PresentationFile = artifact.PresentationFile ?? artifact.default?.PresentationFile;
if (!Presentation || !PresentationFile) {
  throw new Error("@oai/artifact-tool 未导出 Presentation/PresentationFile。请检查依赖版本。");
}

const palette = {
  bg: plan.design_system?.palette?.bg ?? "#F6F1E8",
  ink: plan.design_system?.palette?.ink ?? "#1C2430",
  muted: plan.design_system?.palette?.muted ?? "#65717F",
  accent: plan.design_system?.palette?.accent ?? "#B6422D",
  accent2: plan.design_system?.palette?.accent2 ?? "#246B73",
  panel: plan.design_system?.palette?.panel ?? "#FFFFFF",
  line: plan.design_system?.palette?.line ?? "#D8D0C3",
  dark: plan.design_system?.palette?.dark ?? "#14202E",
  gold: plan.design_system?.palette?.gold ?? "#C79745",
};

const ELEMENT = Symbol.for("@oai/granola/presentation-jsx.element");
const presentation = Presentation.create({ slideSize: { width: 1280, height: 720 } });

for (const slidePlan of plan.slides) {
  const slide = presentation.slides.add();
  drawSlide(slide, slidePlan);
  slide.speakerNotes.setText(slidePlan.speaker_note ?? slidePlan.claim ?? "");
}

await fs.mkdir(previewDir, { recursive: true });
await fs.mkdir(deckDir, { recursive: true });

if (!args["skip-previews"]) {
  for (let index = 0; index < presentation.slides.count; index += 1) {
    const slide = presentation.slides.getItem(index);
    const png = await presentation.export({ slide, format: "png", scale: 1 });
    await saveBlob(png, path.join(previewDir, `slide-${String(index + 1).padStart(2, "0")}.png`));
  }
}

const pptxName = `${slug(path.basename(planPath, ".json"))}.pptx`;
const preferredPptxPath = path.join(deckDir, pptxName);
const finalPptxPath = await writablePptxPath(preferredPptxPath);
const pptx = await PresentationFile.exportPptx(presentation);
await pptx.save(finalPptxPath);

console.log(JSON.stringify({
  output: finalPptxPath,
  previewDir: args["skip-previews"] ? null : previewDir,
  slideCount: presentation.slides.count,
}, null, 2));

async function loadArtifactTool() {
  const explicit = process.env.PPT_WORKFLOW_ARTIFACT_TOOL;
  if (explicit) {
    return import(pathToFileURL(path.resolve(explicit)).href);
  }

  try {
    return await import("@oai/artifact-tool");
  } catch (directError) {
    try {
      const cwdRequire = createRequire(path.join(process.cwd(), "package.json"));
      const resolved = cwdRequire.resolve("@oai/artifact-tool");
      return import(pathToFileURL(resolved).href);
    } catch {
      throw new Error(
        "找不到 @oai/artifact-tool。请在当前项目链接 node_modules，" +
        "或设置 PPT_WORKFLOW_ARTIFACT_TOOL 指向 artifact_tool.mjs。" +
        `\n原始错误：${directError.message}`,
      );
    }
  }
}

function parseArgs(values) {
  const parsed = {};
  for (let index = 0; index < values.length; index += 1) {
    const item = values[index];
    if (!item.startsWith("--")) continue;
    const key = item.slice(2);
    const next = values[index + 1];
    if (!next || next.startsWith("--")) {
      parsed[key] = true;
    } else {
      parsed[key] = next;
      index += 1;
    }
  }
  return parsed;
}

function required(object, key) {
  if (!object[key]) throw new Error(`缺少 --${key}`);
  return object[key];
}

function validatePlan(value) {
  if (!value?.deck?.topic || !value?.deck?.audience) {
    throw new Error("页面计划缺少 deck.topic 或 deck.audience。");
  }
  if (!Array.isArray(value.slides) || value.slides.length === 0) {
    throw new Error("页面计划必须包含非空 slides 数组。");
  }
}

function node(type, props) {
  return { $$type: ELEMENT, type, props };
}

function addText(slide, value, frame, options = {}) {
  const style = [
    `font-size: ${options.size ?? 22}px`,
    `color: ${options.color ?? palette.ink}`,
    `family: ${options.family ?? "Microsoft YaHei"}`,
    `weight: ${options.weight ?? "normal"}`,
    `align: ${options.align ?? "left"}`,
    `leading: ${options.leading ?? 1.15}`,
  ].join("; ");
  const [textShape] = slide.compose(node("text", {
    frame: { left: 0, top: 0, width: frame.width, height: frame.height },
    style,
    children: String(value ?? ""),
  }));
  textShape.position = frame;
  return textShape;
}

function addShape(slide, geometry, frame, fill, line = undefined) {
  return slide.shapes.add({ geometry, position: frame, fill, line });
}

function rect(slide, frame, fill, line = undefined) {
  return addShape(slide, "rect", frame, fill, line);
}

function roundRect(slide, frame, fill, line = undefined) {
  return addShape(slide, "roundRect", frame, fill, line ?? { fill, width: 0 });
}

function ellipse(slide, frame, fill, line = undefined) {
  return addShape(slide, "ellipse", frame, fill, line ?? { fill, width: 0 });
}

function addImage(slide, imagePath, frame, alt) {
  if (!imagePath || !fsSync.existsSync(imagePath)) return false;
  const extension = path.extname(imagePath).toLowerCase();
  if (![".png", ".jpg", ".jpeg", ".svg"].includes(extension)) return false;
  const mime = extension === ".png"
    ? "image/png"
    : extension === ".svg"
      ? "image/svg+xml"
      : "image/jpeg";
  const dataUrl = `data:${mime};base64,${fsSync.readFileSync(imagePath).toString("base64")}`;
  const picture = slide.images.add({ dataUrl, fit: extension === ".svg" ? "contain" : "cover", alt });
  picture.position = frame;
  return true;
}

function drawSlide(slide, slidePlan) {
  switch (slidePlan.layout) {
    case "cover_hero":
      drawCover(slide, slidePlan);
      break;
    case "roadmap_timeline":
      drawTimeline(slide, slidePlan);
      break;
    case "split_problem_solution":
    case "issue_resolution":
      drawSplit(slide, slidePlan);
      break;
    case "persona_cards":
    case "tech_stack_cards":
    case "module_orbit":
      drawCards(slide, slidePlan);
      break;
    case "architecture_layers":
      drawLayers(slide, slidePlan);
      break;
    case "phone_flow":
      drawProcess(slide, slidePlan);
      break;
    case "metric_wall":
      drawMetrics(slide, slidePlan);
      break;
    case "closing_next":
      drawClosing(slide, slidePlan);
      break;
    default:
      drawEvidence(slide, slidePlan);
      break;
  }
}

function base(slide, slidePlan, dark = false) {
  rect(slide, { left: 0, top: 0, width: 1280, height: 720 }, dark ? palette.dark : palette.bg);
  rect(slide, { left: 0, top: 0, width: 1280, height: 14 }, palette.accent);
  addText(slide, slidePlan.title, { left: 72, top: 48, width: 930, height: 60 }, {
    size: 42,
    color: dark ? "#FFFFFF" : palette.ink,
    weight: "bold",
  });
  addText(slide, String(slidePlan.slide_number).padStart(2, "0"), {
    left: 1120, top: 60, width: 80, height: 28,
  }, { size: 18, color: dark ? "#FFFFFF" : palette.muted, align: "right" });
  rect(slide, { left: 72, top: 126, width: 1128, height: 2 }, dark ? "#475569" : palette.line);
  addText(slide, `${plan.deck.topic} · ${plan.deck.audience}`, {
    left: 72, top: 678, width: 720, height: 20,
  }, { size: 12, color: dark ? "#CBD5E1" : palette.muted });
}

function drawCover(slide, slidePlan) {
  rect(slide, { left: 0, top: 0, width: 1280, height: 720 }, palette.dark);
  rect(slide, { left: 0, top: 0, width: 18, height: 720 }, palette.accent);
  rect(slide, { left: 78, top: 110, width: 8, height: 390 }, palette.accent);
  const asset = assetPath(slidePlan);
  if (!addImage(slide, asset, { left: 820, top: 82, width: 380, height: 510 }, "封面主题图片")) {
    roundRect(slide, { left: 820, top: 110, width: 360, height: 420 }, "#FFFFFF12", {
      fill: palette.accent2, width: 2,
    });
    ellipse(slide, { left: 930, top: 210, width: 140, height: 140 }, palette.accent2);
    addText(slide, slidePlan.visual_object ?? "主题视觉", {
      left: 860, top: 390, width: 280, height: 72,
    }, { size: 24, color: "#FFFFFF", weight: "bold", align: "center" });
  }
  addText(slide, plan.deck.topic, { left: 118, top: 156, width: 620, height: 150 }, {
    size: 64,
    color: "#FFFFFF",
    weight: "bold",
    leading: 1.05,
  });
  addText(slide, slidePlan.claim, { left: 122, top: 334, width: 600, height: 90 }, {
    size: 28,
    color: palette.gold,
    weight: "bold",
  });
  addText(slide, plan.deck.audience, { left: 122, top: 458, width: 580, height: 38 }, {
    size: 22,
    color: "#CBD5E1",
  });
  (slidePlan.bullets ?? []).slice(0, 3).forEach((item, index) => {
    roundRect(slide, { left: 122 + index * 190, top: 540, width: 162, height: 42 }, "#FFFFFF10", {
      fill: palette.accent2, width: 1,
    });
    addText(slide, item, { left: 132 + index * 190, top: 550, width: 142, height: 22 }, {
      size: 14, color: "#FFFFFF", align: "center",
    });
  });
}

function drawTimeline(slide, slidePlan) {
  base(slide, slidePlan);
  addText(slide, slidePlan.claim, { left: 86, top: 154, width: 1040, height: 58 }, {
    size: 28, color: palette.accent, weight: "bold",
  });
  const bullets = (slidePlan.bullets ?? []).slice(0, 6);
  rect(slide, { left: 130, top: 348, width: 1000, height: 4 }, palette.line);
  bullets.forEach((item, index) => {
    const x = 126 + index * (1000 / Math.max(1, bullets.length - 1));
    ellipse(slide, { left: x - 32, top: 318, width: 64, height: 64 }, index % 2 ? palette.accent2 : palette.accent);
    addText(slide, String(index + 1), { left: x - 32, top: 336, width: 64, height: 24 }, {
      size: 20, color: "#FFFFFF", weight: "bold", align: "center",
    });
    addText(slide, item, { left: x - 78, top: 408, width: 156, height: 74 }, {
      size: 17, weight: "bold", align: "center",
    });
  });
}

function drawSplit(slide, slidePlan) {
  base(slide, slidePlan);
  addText(slide, slidePlan.claim, { left: 88, top: 152, width: 1060, height: 58 }, {
    size: 28, color: palette.accent, weight: "bold",
  });
  const bullets = slidePlan.bullets ?? [];
  const halves = [bullets.slice(0, Math.ceil(bullets.length / 2)), bullets.slice(Math.ceil(bullets.length / 2))];
  const headings = slidePlan.layout === "issue_resolution" ? ["问题", "解决方案"] : ["现状", "机会"];
  [0, 1].forEach((index) => {
    const x = 88 + index * 566;
    roundRect(slide, { left: x, top: 244, width: 510, height: 330 }, palette.panel, {
      fill: index ? palette.accent2 : palette.accent, width: 2,
    });
    addText(slide, headings[index], { left: x + 30, top: 274, width: 200, height: 38 }, {
      size: 28, color: index ? palette.accent2 : palette.accent, weight: "bold",
    });
    halves[index].slice(0, 3).forEach((item, row) => {
      ellipse(slide, { left: x + 32, top: 346 + row * 66, width: 18, height: 18 }, index ? palette.accent2 : palette.accent);
      addText(slide, item, { left: x + 66, top: 336 + row * 66, width: 400, height: 48 }, {
        size: 19,
      });
    });
  });
}

function drawCards(slide, slidePlan) {
  base(slide, slidePlan);
  addText(slide, slidePlan.claim, { left: 88, top: 152, width: 1060, height: 54 }, {
    size: 28, color: palette.accent, weight: "bold",
  });
  const bullets = (slidePlan.bullets ?? []).slice(0, 6);
  const columns = bullets.length > 3 ? 3 : Math.max(1, bullets.length);
  const icons = assetPaths(slidePlan).filter((candidate) => path.extname(candidate).toLowerCase() === ".svg");
  bullets.forEach((item, index) => {
    const col = index % columns;
    const row = Math.floor(index / columns);
    const width = columns === 3 ? 342 : 500;
    const x = 86 + col * (width + 42);
    const y = 240 + row * 178;
    roundRect(slide, { left: x, top: y, width, height: 142 }, palette.panel, {
      fill: index % 2 ? palette.accent2 : palette.line, width: 1.5,
    });
    rect(slide, { left: x, top: y, width: 10, height: 142 }, index % 2 ? palette.accent2 : palette.accent);
    const icon = icons[index % Math.max(1, icons.length)];
    const hasIcon = Boolean(icon && addImage(slide, icon, { left: x + width - 72, top: y + 18, width: 46, height: 46 }, `卡片图标 ${index + 1}`));
    addText(slide, item, { left: x + 32, top: y + 30, width: width - (hasIcon ? 112 : 64), height: 66 }, {
      size: 22, weight: "bold",
    });
    addText(slide, `${slidePlan.layout_role ?? "关键内容"} · ${String(index + 1).padStart(2, "0")}`, {
      left: x + 32, top: y + 102, width: width - 64, height: 22,
    }, { size: 12, color: palette.muted });
  });
}

function drawLayers(slide, slidePlan) {
  base(slide, slidePlan);
  addText(slide, slidePlan.claim, { left: 88, top: 152, width: 1060, height: 52 }, {
    size: 28, color: palette.accent, weight: "bold",
  });
  const bullets = (slidePlan.bullets ?? []).slice(0, 4);
  const icons = assetPaths(slidePlan).filter((candidate) => path.extname(candidate).toLowerCase() === ".svg");
  bullets.forEach((item, index) => {
    const left = 120 + index * 54;
    const top = 240 + index * 82;
    const width = 1040 - index * 108;
    roundRect(slide, { left, top, width, height: 66 }, index % 2 ? "#E9F5F3" : palette.panel, {
      fill: index % 2 ? palette.accent2 : palette.accent, width: 1.5,
    });
    const icon = icons[index % Math.max(1, icons.length)];
    const hasIcon = Boolean(icon && addImage(slide, icon, { left: left + 20, top: top + 13, width: 40, height: 40 }, `架构层图标 ${index + 1}`));
    addText(slide, item, { left: left + (hasIcon ? 76 : 30), top: top + 17, width: width - (hasIcon ? 106 : 60), height: 32 }, {
      size: 22, weight: "bold", align: "center",
    });
  });
}

function drawProcess(slide, slidePlan) {
  base(slide, slidePlan);
  addText(slide, slidePlan.claim, { left: 88, top: 152, width: 1060, height: 52 }, {
    size: 28, color: palette.accent, weight: "bold",
  });
  const bullets = (slidePlan.bullets ?? []).slice(0, 6);
  const gap = 1040 / Math.max(1, bullets.length);
  if (bullets.length > 1) {
    rect(slide, { left: 120 + gap / 2, top: 348, width: gap * (bullets.length - 1), height: 4 }, palette.line);
  }
  bullets.forEach((item, index) => {
    const x = 120 + index * gap + gap / 2;
    ellipse(slide, { left: x - 42, top: 308, width: 84, height: 84 }, index % 2 ? palette.accent2 : palette.accent);
    addText(slide, String(index + 1), { left: x - 42, top: 334, width: 84, height: 28 }, {
      size: 24, color: "#FFFFFF", weight: "bold", align: "center",
    });
    addText(slide, item, { left: x - gap / 2 + 8, top: 426, width: gap - 16, height: 84 }, {
      size: 18, weight: "bold", align: "center",
    });
  });
}

function drawMetrics(slide, slidePlan) {
  base(slide, slidePlan, true);
  addText(slide, slidePlan.claim, { left: 88, top: 152, width: 1060, height: 62 }, {
    size: 30, color: palette.gold, weight: "bold",
  });
  const bullets = (slidePlan.bullets ?? []).slice(0, 4);
  bullets.forEach((item, index) => {
    const x = 92 + index * 286;
    roundRect(slide, { left: x, top: 272, width: 244, height: 230 }, "#FFFFFF10", {
      fill: index % 2 ? palette.accent2 : palette.accent, width: 2,
    });
    addText(slide, String(index + 1).padStart(2, "0"), { left: x + 24, top: 302, width: 196, height: 72 }, {
      size: 52, color: palette.gold, weight: "bold", align: "center",
    });
    addText(slide, item, { left: x + 28, top: 402, width: 188, height: 70 }, {
      size: 20, color: "#FFFFFF", weight: "bold", align: "center",
    });
  });
}

function drawClosing(slide, slidePlan) {
  base(slide, slidePlan, true);
  addText(slide, slidePlan.claim, { left: 100, top: 172, width: 1000, height: 96 }, {
    size: 38, color: palette.gold, weight: "bold", align: "center",
  });
  (slidePlan.bullets ?? []).slice(0, 3).forEach((item, index) => {
    const x = 132 + index * 360;
    roundRect(slide, { left: x, top: 342, width: 300, height: 142 }, "#FFFFFF10", {
      fill: index === 1 ? palette.accent2 : palette.accent, width: 1.5,
    });
    addText(slide, item, { left: x + 28, top: 382, width: 244, height: 64 }, {
      size: 22, color: "#FFFFFF", weight: "bold", align: "center",
    });
  });
}

function drawEvidence(slide, slidePlan) {
  base(slide, slidePlan);
  addText(slide, slidePlan.claim, { left: 88, top: 158, width: 640, height: 72 }, {
    size: 30, color: palette.accent, weight: "bold",
  });
  (slidePlan.bullets ?? []).slice(0, 5).forEach((item, index) => {
    ellipse(slide, { left: 98, top: 270 + index * 62, width: 16, height: 16 }, palette.accent2);
    addText(slide, item, { left: 134, top: 258 + index * 62, width: 540, height: 44 }, {
      size: 19,
    });
  });
  const asset = assetPath(slidePlan);
  if (!addImage(slide, asset, { left: 760, top: 192, width: 420, height: 376 }, "页面证据图片")) {
    roundRect(slide, { left: 760, top: 192, width: 420, height: 376 }, palette.panel, {
      fill: palette.line, width: 1.5,
    });
    addText(slide, slidePlan.visual_object ?? "证据对象", {
      left: 806, top: 318, width: 328, height: 72,
    }, { size: 28, color: palette.accent2, weight: "bold", align: "center" });
    addText(slide, (slidePlan.visual_brief?.required_visuals ?? []).join(" · "), {
      left: 806, top: 414, width: 328, height: 72,
    }, { size: 16, color: palette.muted, align: "center" });
  }
}

function assetPath(slidePlan) {
  return assetPaths(slidePlan)[0] ?? null;
}

function assetPaths(slidePlan) {
  const candidates = (slidePlan.asset_choices ?? []).flatMap((item) => {
    const candidate = item.library_path ?? item.path;
    return candidate && fsSync.existsSync(candidate) ? [path.resolve(candidate)] : [];
  });
  return [...new Set(candidates)];
}

function slug(value) {
  return value.replace(/[^\w\u4e00-\u9fff-]+/g, "-").replace(/^-+|-+$/g, "") || "deck";
}

async function saveBlob(blob, filePath) {
  await fs.writeFile(filePath, Buffer.from(await blob.arrayBuffer()));
}

async function canOverwrite(filePath) {
  try {
    const handle = await fs.open(filePath, "r+");
    await handle.close();
    return true;
  } catch (error) {
    if (error.code === "ENOENT") return true;
    if (["EBUSY", "EPERM", "EACCES"].includes(error.code)) return false;
    throw error;
  }
}

async function writablePptxPath(preferredPath) {
  if (await canOverwrite(preferredPath)) return preferredPath;
  const parsed = path.parse(preferredPath);
  const stamp = new Date().toISOString().replace(/[-:T.Z]/g, "").slice(0, 14);
  return path.join(parsed.dir, `${parsed.name}-${stamp}${parsed.ext}`);
}
