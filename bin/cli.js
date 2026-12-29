#!/usr/bin/env node

// Use bundled sources first. Pin isolated fallbacks to the same release.
const { spawnSync } = require("node:child_process");
const path = require("node:path");
const spec = "stata-cli==" + require("../package.json").version;
const script = path.join(__dirname, "runner.py");
const runners = [
  ["python3", script],
  ["python", script],
  ["py", script],
  ["uvx", "--from", spec, "stata-cli"],
  ["pipx", "run", "--spec", spec, "stata-cli"],
];

for (const [cmd, ...prefix] of runners) {
  const child = spawnSync(cmd, [...prefix, ...process.argv.slice(2)], { stdio: "inherit" });
  if (child.error?.code === "ENOENT") continue;
  // Only the local bootstrap can request another interpreter, before any user code runs.
  if (prefix[0] === script && child.status === 86) continue;
  if (child.error) console.error(child.error.message);
  process.exit(child.status ?? 1);
}

console.error("stata-cli needs uvx, pipx or Python 3.9+ with Click 8+ (python3 -m pip install 'click>=8').");
process.exit(1);
