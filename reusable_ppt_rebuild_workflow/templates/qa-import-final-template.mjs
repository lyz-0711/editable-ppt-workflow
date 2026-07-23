import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { FileBlob, PresentationFile } from "@oai/artifact-tool";

// Copy this file into the same tmp directory as the build script.
// Replace OUTPUT_NAME with the generated PPTX filename.

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "../../../..");
const OUTPUT_NAME = "replace-output-name_16比9可编辑版.pptx";
const PPTX = path.join(ROOT, "outputs", OUTPUT_NAME);
const OUT_DIR = path.join(__dirname, "qa", "final-import");

async function writeBlob(file, blob) {
  await fs.writeFile(file, new Uint8Array(await blob.arrayBuffer()));
}

async function main() {
  await fs.mkdir(OUT_DIR, { recursive: true });
  const deck = await PresentationFile.importPptx(await FileBlob.load(PPTX));
  const slide = deck.slides.items[0];
  await writeBlob(path.join(OUT_DIR, "final-import-slide-01.png"), await deck.export({ slide, format: "png", scale: 1 }));
  const layout = await slide.export({ format: "layout" });
  await fs.writeFile(path.join(OUT_DIR, "final-import-slide-01.layout.json"), await layout.text(), "utf8");
  const inspect = await deck.inspect({ kind: "slide,textbox,shape,image,table,chart", maxChars: 40000 });
  await fs.writeFile(path.join(OUT_DIR, "final-import.inspect.ndjson"), inspect.ndjson, "utf8");
  console.log(JSON.stringify({
    pptx: PPTX,
    slides: deck.slides.items.length,
    preview: path.join(OUT_DIR, "final-import-slide-01.png"),
  }));
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
