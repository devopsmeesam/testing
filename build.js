// Chhota sa fake "build": src ko build folder mein copy karta hai
// aur index.html mein build ka waqt daal deta hai.
const fs = require("fs");
const path = require("path");

const SRC = path.join(__dirname, "src");
const OUT = path.join(__dirname, "build");

fs.rmSync(OUT, { recursive: true, force: true });
fs.cpSync(SRC, OUT, { recursive: true });

const indexPath = path.join(OUT, "index.html");
let html = fs.readFileSync(indexPath, "utf8");
html = html.replace("__BUILD_TIME__", new Date().toLocaleString());
fs.writeFileSync(indexPath, html);

console.log("Build complete ->", OUT);
