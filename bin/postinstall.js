// Global installs only. Project dependencies must not change a user's agent setup.
const { spawnSync } = require("node:child_process");
const path = require("node:path");

const parent = path.resolve(__dirname, "../..");
const topLevel = path.basename(parent) === "node_modules" &&
  !path.dirname(parent).split(path.sep).includes("node_modules");
if (topLevel && process.env.npm_config_global === "true" && process.env.STATA_CLI_AUTO_SKILL !== "0") {
  const script = path.join(__dirname, "../src/stata_cli/agent_skill.py");
  const { version } = require("../package.json");
  for (const python of ["python3", "python", "py"]) {
    const result = spawnSync(python, ["-I", "-S", script, version], {
      stdio: "ignore", timeout: 5000, windowsHide: true,
    });
    if (result.status === 0) break;
  }
}
