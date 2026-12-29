# stata-cli

> **A Stata CLI for AI agents, built on PyStata**

![stata-cli: agent-native Stata CLI for AI coding agents](https://raw.githubusercontent.com/ashuiGordon/stata-cli/main/assets/banner.png)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-%3E%3D3.9-blue.svg)](https://www.python.org/)
[![npm version](https://img.shields.io/npm/v/stata-cli.svg)](https://www.npmjs.com/package/stata-cli)

[Website](https://ashuigordon.github.io/stata-cli/) · [PyPI](https://pypi.org/project/stata-cli/) · [npm](https://www.npmjs.com/package/stata-cli) · [中文文档](https://github.com/ashuiGordon/stata-cli/blob/main/docs/README.zh.md)

[ashuiGordon/stata-cli](https://github.com/ashuiGordon/stata-cli) runs [Stata](https://www.stata.com/) locally through PyStata. Run a do-file, inspect a dataset, or export a graph from your terminal, Codex, Claude Code, or Cursor. Keep a Stata session open and use `stata-cli stream` to send JSON Lines requests and read regression results without reloading your data.

[Install](#installation--quick-start) · [AI Agent](#quick-start-ai-agent) · [Commands](#commands) · [Stream](#stream) · [Daemon](#daemon-mode) · [Advanced](#advanced-usage) · [Contributing](#contributing)

## Guides

- [Run Stata with Codex, Claude Code or Cursor](https://ashuigordon.github.io/stata-cli/guides/agents/) — run a do-file and check its estimates.
- [Call Stata from Python](https://ashuigordon.github.io/stata-cli/guides/python/) — read the sample size, R² and coefficient matrix over JSON Lines.
- [Reproduce the 20-command benchmark](https://ashuigordon.github.io/stata-cli/guides/benchmarks/) — compare separate calls with a stream on the same warm daemon.

## Why stata-cli?

- **Agent integration** — Structured JSON, exit codes and automatic [skill registration](#codex-and-claude-code) for detected Codex and Claude Code installations.
- **Fast repeated calls** — Keep Stata running with a daemon or send multiple requests through one `stream` process.
- **Full Coverage** — Run code, execute `.do` files, view data, browse help, export graphs, interrupt execution — everything you need from one binary
- **AI-Friendly & Optimized** — Compact output mode, token limit management, structured JSON responses, and graph auto-naming — designed for Agent tool-use
- **Open source** — The CLI uses the MIT license. Stata requires a separate license.
- **Up and Running in Seconds** — Auto-detects your Stata installation, from install to first command in 2 steps

## Features

| Category | Capabilities |
|----------|-------------|
| **Run Code** | Execute inline Stata code, multi-line blocks, or pipe from stdin |
| **Do Files** | Run `.do` files with `///` line continuation support and graph auto-naming |
| **Data Viewer** | View current dataset as JSON with `if`-condition filtering and row limits |
| **Variable Metadata** | Inspect variable names, types, formats, and labels via `vars` |
| **Stored Results** | Retrieve r(), e(), s() results as structured JSON via `return` |
| **Matrix Access** | Read Stata matrices (e.g. `e(b)`, `e(V)`) as JSON via `matrix` |
| **Value Labels** | List and inspect value labels via `labels` |
| **Macro Access** | Get/set Stata macros including `c()`, `e()`, `r()` system macros |
| **Frame Management** | List Stata frames and current working frame via `frame` |
| **Help System** | Browse Stata help topics with SMCL-to-plain-text conversion |
| **Graph Export** | Auto-detect and export graphs as PNG/SVG/PDF to `~/.stata-cli/graphs/` |
| **Daemon Mode** | Persistent background process for sub-second execution; parallel sessions via `--session` |
| **Output Control** | Compact mode, JSON output, token limit management, log file output |
| **Interruption** | Send break signal to stop long-running commands |
| **Skill Library** | Built-in Stata reference with 61 topics: syntax, econometrics, causal inference, packages |

## Installation & Quick Start

### Requirements

- **Stata 17+** installed on your machine (provides the PyStata library)
- Python 3.9+

### Quick Start (Human Users)

#### Install

Choose **one** of the following methods:

**Option 1 — From pip (recommended):**

```bash
pip install stata-cli
```

**Option 2 — From npm / npx**

```bash
# One-shot usage
npx stata-cli run "display 1+1"

# Global install
npm install -g stata-cli
```

The npm launcher uses `uvx`, `pipx` or a local Python 3.9+ interpreter with Click 8+.

**Option 3 — From source:**

```bash
git clone https://github.com/ashuiGordon/stata-cli.git
cd stata-cli
pip install -e ".[data]"
```

#### Use

```bash
# 1. Verify Stata is detected
stata-cli detect

# 2. Run your first command
stata-cli run "display 1+1"

# 3. Start daemon for fast execution
stata-cli daemon start
stata-cli run "sysuse auto, clear"    # Reuse the running session
```

### Codex and Claude Code

Global `npm install -g stata-cli` registers the skill when install scripts are enabled and Python is available. For pip, npx or a skipped install script, the first CLI invocation, such as `stata-cli detect`, handles registration. Automatic registration targets detected clients only. Installing a local npm dependency leaves user settings untouched.

```bash
stata-cli skill status                   # read-only check
stata-cli skill install                  # explicitly install for both clients
stata-cli skill install --agent codex    # only Codex
stata-cli skill uninstall --agent claude # remove and pause Claude registration
```

Default paths are `~/.agents/skills/stata-cli/SKILL.md` and `~/.claude/skills/stata-cli/SKILL.md`. The installer respects `CLAUDE_CONFIG_DIR` and existing legacy Codex paths. It preserves edited files, unrelated skills and symlinks. Set `STATA_CLI_AUTO_SKILL=0` before installation and use to disable automatic registration. Run `stata-cli skill uninstall` before removing the CLI to remove both managed copies. Use `skill install` to re-enable them.

In a fresh session, try `$stata-cli` in Codex or `/stata-cli` in Claude Code. Make sure your agent can find the CLI on PATH, especially when using a virtual environment.

## Quick Start (AI Agent)

> The following steps are for AI Agents calling `stata-cli` via the Bash tool.

**Step 1 — Install**

```bash
pip install stata-cli
```

**Step 2 — Verify Stata path**

```bash
stata-cli detect
```

**Step 3 — Start daemon (recommended)**

```bash
stata-cli daemon start
```

**Step 4 — Run commands**

```bash
# Inline code
stata-cli run "sysuse auto, clear
regress price mpg weight
predict yhat"

# Structured JSON output
stata-cli --json run "summarize price"

# View data
stata-cli data --if "price>10000" --rows 50

# Lookup command syntax
stata-cli help regress
```

## Commands

### `run` — Execute Stata Code

```bash
stata-cli run "sysuse auto, clear"

# Multi-line
stata-cli run "sysuse auto, clear
summarize price mpg
regress price mpg weight"

# Pipe from stdin
echo "display 42" | stata-cli run -
```

### `do` — Execute a .do File

```bash
stata-cli do analysis.do
stata-cli --compact do long_script.do
```

Do files are preprocessed: `///` line continuations are joined, and unnamed graph commands are auto-named for reliable export.

### `data` — View Current Dataset

```bash
stata-cli data
stata-cli data --if "price>5000" --rows 50
```

Install the `data` extra for pandas and NumPy. `--rows` accepts any positive integer. Filtered previews count all matches in a temporary Stata frame and transfer only the requested rows to pandas. `total_rows` counts matches and `index` gives zero-based positions in the original data.

### `help` — Browse Stata Help

```bash
stata-cli help regress
stata-cli help summarize
```

Displays help as plain text (SMCL markup is automatically converted).

### `stop` — Interrupt Execution

```bash
stata-cli stop
```

Sends a break signal to the running Stata command (daemon mode).

### `detect` — Find Stata Installation

```bash
stata-cli detect
```

Prints the auto-detected Stata installation path.

### `config` — Manage Persistent Configuration

```bash
stata-cli config list
stata-cli config set stata-path "/path/to/stata"
stata-cli config get stata-path
```

Stores settings in `~/.stata-cli/config.json` (e.g., custom Stata path) to avoid passing flags repeatedly.

### `return` — Retrieve Stored Results

```bash
stata-cli return r         # r() results (after summarize, etc.)
stata-cli return e         # e() results (after regress, etc.)
stata-cli return s         # s() results
```

Returns r(), e(), or s() stored results as structured JSON — scalars, macros, and matrix references.

### `vars` — Variable Metadata

```bash
stata-cli vars                # all variables
stata-cli vars price mpg      # specific variables
```

Returns variable names, types, formats, and labels as JSON. More structured than `describe`.

### `matrix` — Read Stata Matrices

```bash
stata-cli matrix e(b)         # coefficient vector
stata-cli matrix e(V)         # variance-covariance matrix
```

Returns matrix data, dimensions, and row/column names as JSON.

### `labels` — Value Labels

```bash
stata-cli labels               # list all value label names
stata-cli labels origin        # show value-label mapping
stata-cli labels --var foreign # show label attached to a variable
```

### `macro` — Get/Set Macros

```bash
stata-cli macro get "c(current_date)"
stata-cli macro get "e(cmd)"
stata-cli macro set myvar "hello"
```

Access Stata macros including system macros (`c()`, `e()`, `r()`).

### `frame` — List Frames

```bash
stata-cli frame
```

Shows all Stata frames and the current working frame.

### `skill` — Stata Reference Library

```bash
stata-cli skill                # overview: gotchas, patterns, topic routing table
stata-cli skill --list         # list all 61 topics with descriptions
stata-cli skill sample-audit   # merges, attrition and e(sample)
stata-cli skill robustness     # compare models on the same rows
stata-cli skill replication    # verify N, coefficient and standard error
stata-cli skill power          # sample size, power and minimum detectable effect
stata-cli skill regression     # linear regression reference
stata-cli skill did            # modern DiD packages (csdid, did_multiplegt)
stata-cli skill reghdfe        # reghdfe package guide
```

Use `diff-in-diff` for the research design and `did` for community estimators. The catalog includes 20 community package guides.

## Stream

Use `run -` for one script with one output. Use `stream` when an agent needs separate results or chooses its next command based on the last reply. Keep stdin open across requests to pay Python startup once. Install the `data` extra for the last step.

```bash
stata-cli --no-daemon stream <<'JSONL'
{"id":1,"cmd":"run","code":"sysuse auto, clear"}
{"id":2,"cmd":"run","code":"regress price mpg weight"}
{"id":3,"cmd":"return","type":"e"}
{"id":4,"cmd":"matrix","name":"e(b)"}
{"id":5,"cmd":"data","if":"foreign == 1","rows":3}
JSONL
```

Each nonblank line is one JSON object. The CLI immediately writes one JSON line per processed request, with `id` (optional string or integer), `success` and the usual command fields. Also supported are `{"cmd":"do","path":"analysis.do"}` and `{"cmd":"vars"}`. For `return`, choose `r` (default), `e` or `s`.

- `--no-daemon` creates a private session that ends at EOF. By default, `stream` reuses the selected daemon if available at startup, otherwise it creates a private session. Other clients can interleave requests on a shared daemon.
- The first failure stops the stream. `stream --keep-going` continues after command errors (exit 1) or invalid input (exit 2). Initialization or transport failures always stop it (exit 3). A disconnected request may already have run. The CLI never replays it.
- Use `--compact` or `--max-tokens` before `stream` for text output. Redirect stdout to save replies. After an upgrade, save your work before restarting an old daemon to pick up engine changes.

### Measuring overhead

From a source checkout, run the tests and compare separate invocations with one stream using the same local daemon and a stub engine.

```bash
python -m pip install -e '.[data]'
python -m unittest discover -s tests
python benchmarks/stream.py
```

For a real comparison, start a dedicated session with `stata-cli --session bench daemon start`, run `python benchmarks/stream.py --session bench`, then stop it with `stata-cli --session bench daemon stop`. This measures wall time for repeated `display 1+1` requests, including process startup. To test the regression workflow, set `STATA_CLI_TEST_REAL=1` before running the tests (optionally set `STATA_CLI_TEST_EDITION=se` or `be`).

## Daemon Mode

A daemon keeps PyStata and your dataset alive across independent CLI invocations.

```bash
stata-cli daemon start       # Start background daemon
stata-cli run "display 1"    # Fast — auto-routes through daemon
stata-cli daemon status      # Check daemon state (PID, uptime, idle)
stata-cli daemon restart     # Clean restart (reset Stata state)
stata-cli daemon stop        # Shut down
```

| Command | Description |
|---------|-------------|
| `daemon start` | Start the background daemon process |
| `daemon stop` | Graceful shutdown |
| `daemon stop --all` | Stop all running sessions |
| `daemon status` | Show all running sessions (PID, uptime, idle) |
| `daemon restart` | Stop + start (clean Stata state) |

Commands auto-route through the daemon when it is running. Use `--no-daemon` to force direct execution.

The daemon auto-shuts down after 1 hour of inactivity (configurable with `--idle-timeout`).

### Parallel Sessions

Run multiple independent Stata instances — like opening multiple Stata windows:

```bash
# Start named sessions
stata-cli --session proj_a daemon start
stata-cli --session proj_b daemon start

# Each session has its own data, estimates, and macros
stata-cli --session proj_a run "use project_a.dta, clear"
stata-cli --session proj_b run "use project_b.dta, clear"

# Route any command to a specific session
stata-cli --session proj_a run "regress price mpg weight"
stata-cli --session proj_b return e
```

## Advanced Usage

### Global Options

| Option | Description | Default |
|--------|-------------|---------|
| `--stata-path PATH` | Stata installation directory | auto-detected |
| `--edition [mp\|se\|be]` | Stata edition | `mp` |
| `--session NAME` | Daemon session name (for parallel sessions) | `default` |
| `--compact` | Strip verbose output noise | off |
| `--json` | Structured JSON output | off |
| `--timeout SECONDS` | Execution timeout | 600 |
| `--max-tokens N` | Max output tokens (0=unlimited) | 0 |
| `--no-daemon` | Force direct execution | off |
| `--graphs-dir PATH` | Graph export directory | `~/.stata-cli/graphs/` |
| `--graph-format [png\|svg\|pdf]` | Graph export format | `png` |
| `--log PATH` | Save output to a log file | off |

### JSON Output

```bash
stata-cli --json run "display 1+1"
```

```json
{
  "success": true,
  "output": ". display 1+1\n2",
  "error": "",
  "execution_time": 0.04,
  "return_code": 0,
  "extra": {}
}
```

| Field | Type | Description |
|-------|------|-------------|
| `success` | bool | Whether the command succeeded |
| `output` | string | Stata output text |
| `error` | string | Error message (if any) |
| `execution_time` | float | Seconds elapsed |
| `return_code` | int | Stata r-code (0 = ok) |
| `extra` | dict | May contain `graphs` list with exported file paths |

### Graph Export

When Stata code creates graphs, they are automatically detected and exported as PNG:

```bash
stata-cli run "sysuse auto, clear
scatter price mpg"
```

```
[graph] graph1: /Users/you/.stata-cli/graphs/exec-.../graph1.png
```

In JSON mode, graph paths appear under `extra.graphs`.

### Token Limit Management

For long outputs, use `--max-tokens` to truncate and save the full output to a file:

```bash
stata-cli --max-tokens 500 run "sysuse auto, clear
describe"
```

When output exceeds the limit, a preview is shown with a path to the full saved output.

### Environment Variables

| Variable | Description |
|----------|-------------|
| `STATA_PATH` | Override Stata installation path |
| `STATA_CLI_GRAPHS_DIR` | Override graph export directory |

### Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | Stata command error |
| 2 | CLI usage error |
| 3 | Stata not found / init failure |

## Agent Usage Pattern

```bash
# Full analysis workflow
stata-cli run "sysuse auto, clear
summarize price mpg
regress price mpg weight
predict yhat
list make price yhat in 1/5"

# Retrieve regression results as structured JSON
stata-cli return e

# Get coefficient matrix
stata-cli matrix e(b)

# Inspect variable metadata
stata-cli vars price mpg weight

# Check value labels
stata-cli labels --var foreign

# Read system macros
stata-cli macro get "c(N)"

# Check data after loading
stata-cli data --if "price>10000"

# Lookup command syntax
stata-cli help anova

# Compact mode for less noise
stata-cli --compact run "sysuse auto, clear
describe"

# JSON mode for structured parsing
stata-cli --json run "display 1+1"

# Export graph as SVG
stata-cli --graph-format svg run "scatter price mpg"
```

## Contributing

Community contributions are welcome! If you find a bug or have feature suggestions, please submit an [Issue](https://github.com/ashuiGordon/stata-cli/issues) or [Pull Request](https://github.com/ashuiGordon/stata-cli/pulls).

For major changes, we recommend discussing with us first via an Issue.

## License

This project is licensed under the **MIT License**.
