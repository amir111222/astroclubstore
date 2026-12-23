import { copyFile, cp, mkdir } from "node:fs/promises";
import { existsSync } from "node:fs";
import path from "node:path";

const source = path.resolve("node_modules/tinymce");
const destination = path.resolve("astrostore/static/vendor/tinymce");
const plugins = [
  "advlist", "autolink", "lists", "link", "image", "table", "code", "fullscreen",
  "wordcount", "directionality", "searchreplace", "visualblocks", "charmap",
];

function skipMaps(from) {
  return !from.endsWith(".map") && !from.endsWith(".ts");
}

async function copyRelative(relativePath) {
  await cp(path.join(source, relativePath), path.join(destination, relativePath), {
    recursive: true,
    filter: skipMaps,
  });
}

if (!existsSync(path.join(source, "tinymce.min.js"))) {
  throw new Error("TinyMCE is not installed. Run npm install.");
}

await mkdir(destination, { recursive: true });
await copyFile(path.join(source, "tinymce.min.js"), path.join(destination, "tinymce.min.js"));
if (existsSync(path.join(source, "license.md"))) {
  await copyFile(path.join(source, "license.md"), path.join(destination, "license.md"));
}
await copyRelative("icons/default");
await copyRelative("models/dom");
await copyRelative("skins/ui/oxide");
await copyRelative("skins/content/default");
await copyRelative("themes/silver");
for (const plugin of plugins) {
  await copyRelative(`plugins/${plugin}`);
}

const language = path.resolve("node_modules/tinymce-i18n/langs7/fa.js");
if (!existsSync(language)) {
  throw new Error("Missing TinyMCE Persian language pack (tinymce-i18n).");
}
await mkdir(path.join(destination, "langs"), { recursive: true });
await copyFile(language, path.join(destination, "langs/fa.js"));
