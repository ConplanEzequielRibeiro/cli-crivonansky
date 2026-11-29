# AGENTS.md — Crivonansky CLI

## Entrypoint & Run

- Entry: `crivonansky.py` — bootstraps registry, context, loader, executor (via `core/bootstrap.py:build_executor()`), then launches TUI.
- REST API entry: `api_server.py` — FastAPI server exposing command execution over HTTP. Run via `python api_server.py` (or `.\api.ps1` which activates `.venv` first). Options: `--host` (default `127.0.0.1`), `--port` (default `8000`), `--reload`.
- Run: `python crivonansky.py` (or `.\run.ps1` which activates `.venv` first).
- Dependencies: `pip install -r requirements.txt` (Python 3.10+); extras: `requirements-web.txt` (`/web`), `requirements-llm.txt` (`/llm`), `requirements-all.txt`, `requirements-dev.txt` (tests).

## Architecture

- **`core/`** — framework: `Command` (ABC), `CommandRegistry`, `CLIContext`, `CommandParser` (uses `shlex`), `CommandExecutor` (captures stdout via `io.StringIO`), `load_commands` (dynamic import via `importlib`), and `result_block` (the `crivonansky-result` envelope + clipboard used by `/help`).
- **`core/run/`** — task runner subsystem (gulp.js-style). `task`, `src`, `dest`, `series`, `parallel`, `watch`, `cmd`. Loads `runfile.py` dynamically. See dedicated section below.
- **`commands/`** — plugins auto-discovered by `loader.py`. Any `.py` file with a class inheriting `Command` is loaded.
- **`commands/complements/`** — internal dependencies of plugins (not auto-discovered): `task_plugin/`, `db_tools_plugin/`, `work_analysis.py`, and `harness/` (self-contained mapping plugin with its own `.venv`, `workspace/` and `fixture/`).
- **`core/packs/`** — pack infrastructure: `manifest.py` (`PackManifest`/`SubCommand`), `dispatch.py` (`PackCommand`), `registry.py` (discovers `commands/packs/*/pack.py`) and `config.py` (`crivonansky.json` + `crivonansky.local.json`, stdlib JSON). Shared helpers in `helpers/` (`proc.py`: PowerShell/Docker; `markdown.py`: HTML→Markdown). One command per domain, handlers imported lazily.
- **TUI** (`tui_app.py` + `tui_log.py` + `tui_logo.py`) — Textual app. Built-in commands `/clear` and `/quit` are handled in TUI, not as plugins. No `on_mount`, `tui_logo.banner()` é escrito no log como texto inicial (arte em caracteres do boneco com cigarro escorado no nome estilizado — versão compacta em telas estreitas — seguida da dica de `/help`); o cabeçalho exibe só o título. Dropdown on `/` key (with descriptions and `Tab` completion), history with `↑`/`↓` (persisted via `platformdirs`; override with `CRIVONANSKY_HISTORY`). A barra de comando é um `TextArea` com quebra automática de linha (`Enter` envia, `Tab` completa); o histórico abre do último comando digitado para o primeiro. `WrappingRichLog` wraps at the panel width, re-renders on resize (reflow), pauses auto-scroll on wheel-up and adds search (`Ctrl+F`), save (`Ctrl+S`), end (`F2`), wrap toggle (`F4`) and clear (`Ctrl+L`). Output export honors `CRIVONANSKY_OUTPUT_DIR`.
- **Config files** (root JSON): `crivonansky.json` is the packs' single config (via `core/packs/config.py`), with the optional non-versioned overlay `crivonansky.local.json`.

## Commands

| Command | File | Notes |
|---|---|---|
| `/help` | `commands/help.py` | Lists commands with each plugin `help_text` inside a `crivonansky-result` block (copied to clipboard) |
| `/desktop` | `commands/packs/desktop/pack.py` | `PLATFORM=win32`. `apps` (apps/workspaces + Virtual Desktop), `task` (start/resume/report/list) e `metrics` (trimestre). `VirtualDesktop11.exe` em `commands/packs/desktop/bin/` (não versionado) |
| `/docker` | `commands/packs/docker/pack.py` | Ambientes e contêineres: `env list\|start\|stop\|init` (config única), `exec`, `shell`, `logs` |
| `/db` | `commands/packs/db/pack.py` | Dumps MySQL: `tools --optimize\|--install`. Uses `commands/complements/db_tools_plugin/` |
| `/web` | `commands/packs/web/pack.py` | Páginas web em Markdown: `convert --site <url>` e `capture start\|capture\|stop`. Handlers em `handlers/` |
| `/dev` | `commands/packs/dev/pack.py` | Tasks do runfile (`run`, `watch`, `list`, `init`), `git` e scaffold de packs (`plugin`) |
| `/llm` | `commands/packs/llm/pack.py` | Envia prompt para o CapoeiraHost (`send --prompt`) |
| `/harness` | `commands/packs/harness/pack.py` | Pack único de **mapeamento** (`code:*`, `db:*`, `context:pack`, `knowledge:verify`, `audit:*`, `graph:stats`) + lifecycle (`install`, `prepare`, `config`), `ask`, `hooks` e relatórios. Biblioteca em `commands/complements/harness{,_core}/` |

## Harness plugin (`/harness`)

The harness keeps a self-contained runtime under `commands/complements/harness/` (its
own `.venv/`, `workspace/` with `harness.yaml`, `knowledge/`, `runs/`, and
`fixture/exemplo-locadora/`). The single entry point is
`commands/packs/harness/pack.py`; it is a **single pack**, with no capabilities.

Escopo: apenas mapeamento de código-fonte e banco de dados. Execução, patch, monitores,
estado, validação e RAG **não** pertencem a este pack (use `/docker`, `/dev`,
`/dev git` e o MCP nativo; RAG/`/rag` virá em plano próprio).

Code navigation is **JIT** (`code:search`/`read`/`outline`/`symbol` over a light
`skeleton/project.json`); source code is not vectorized.

| File | Responsibility |
|---|---|
| `mcp_server.py` (raiz) | Fachada fina do MCP nativo; a implementação vive em `core/mcp/` (`server`, `catalog`, `policy`, `runner`) e expõe todos os comandos por `commands`/`help`/`execute`, com restrições globais na seção `mcp` e escrita bloqueada por padrão |
| `commands/packs/harness/pack.py` + `handlers/` | Entrada do `/harness`: `HarnessPackManifest`, lifecycle, `ask`, `hooks` e subcomandos comuns |
| `commands/complements/harness_core/pack_manifest.py` | `HarnessPackManifest` (TASKS + loader; só constantes, sem PyYAML) |
| `commands/complements/harness_core/commands.py` | Implementação de `run`/`tasks`/`prompt`, sem despacho |
| `commands/complements/harness_core/cli.py` | Fachada de compatibilidade: `execute()` delega ao `PackCommand` |
| `commands/complements/harness_core/packs.py` | Descoberta via `core.packs.registry.discover()` e mapa `tarefa -> dono` |
| `commands/complements/harness/ops.py` | `install`, `prepare`, `config` (fixture via `/dev run --task fixture_setup` e `/docker env`) |
| `commands/complements/harness/install.ps1` | Installs the plugin: creates the venv, installs `requirements.txt`, installs `requirements-harness.txt` into the CLI interpreter and writes the `harness` section to `crivonansky.local.json` |
| `commands/complements/harness_core/bootstrap.py` | Checks PyYAML/pyperclip/sqlglot in the current interpreter and returns a pip hint; **never** mutates `sys.path` |
| `commands/complements/harness_core/config.py` | Loads the `harness:` section of `crivonansky.json` (precedence: `--config` → `HARNESS_CONFIG` → `crivonansky.json` → legacy `workspace/harness.yaml`) and resolves relative paths |
| `commands/complements/harness_core/engine.py`, `contract.py`, `policy.py`, `formatter.py`, `sinks.py`, `runs.py` | Contract execution, policy, result envelope, sinks and run history |
| `commands/complements/harness_core/task_types.py` | `TaskResult`/`TaskContext`/`TaskSpec` (nunca nomear de `types.py`) |
| `commands/complements/harness_core/progress.py` | Progresso ao vivo das tarefas longas (sink da TUI, stderr, log) |
| `commands/complements/harness/filters.py` | Recorte compartilhado de diretórios/arquivos do repositório legado |
| `commands/complements/harness/profiles.py` | Perfis de stack (`legacy.stack`): extensões, linguagens, imports e dialeto SQL |
| `commands/complements/harness/astsym.py` | Símbolos (ast-grep + fallback regex/chaves) para o esqueleto e o `db:links` |
| `core/security/redact.py` | Sanitização de saída (LGPD/segredos); `harness_core/redact.py` é só um reexport de compatibilidade |
| `commands/complements/harness/asking.py` | Montagem do `ask`: mapa e orçamento de tokens |
| `commands/complements/harness/tasks/` | Catálogo do pack de mapeamento (`code:*`, `db:*`, `context:pack`, `knowledge:verify`, `audit:*`, `graph:stats`, `env:check`, `prompt`) |
| `commands/complements/harness/manifest.py` | Manifesto de frescor (`knowledge/manifest.json`) e `knowledge:verify` |
| `commands/complements/harness/graphdb.py` | Store SQLite (`graph.sqlite`), cache incremental e consultas de impacto |
| `commands/complements/harness/briefing.py` | Montagem do `code:brief` (âncora, impacto, budget, omissões) |
| `commands/complements/harness/audit.py` | Ledger de remoção/migração e verificação fail-closed |
| `commands/complements/harness/evals.py` | 5 tarefas-ouro e métricas do brief (`runs/evals/`) |
| `commands/complements/harness/scripts/` | `eval_brief.py` (M5) e `benchmark.py` (X.2) |
| `commands/complements/harness_core/` | Infra compartilhada: contrato, engine, política, config, runs, redact, `paths.py` e `packs.py` |

Lifecycle subcommands:

```text
/harness install [--force] [--skip-docker] [--check-only] [--python CAMINHO]
/harness prepare [--full]
/harness config
```

Contract subcommands:

```text
/harness run <task> [--chave valor ...] [--yes] [--dry-run]
/harness ask --question "pergunta" [--context map,brief,skeleton,db,code] [--budget TOKENS]
/harness prompt | tasks | run env:check
/harness hooks install|uninstall|status
```

Notes:

- Só `/harness` é registrado; não há capacidades nem `--capability`.
- `prepare` runs `db:snapshot` → `code:skeleton` → `db:links`. The skeleton must run
  before `db:links` so the `symbol` field of the links can be resolved. O banco vem de
  `legacy.schema_dump` ou de um MySQL já no ar; o pack não sobe/derruba contêineres.
- A fixture versionada sobe por `/dev run --task fixture_setup` (setup.ps1) e para por
  `/docker env stop --env exemplo-locadora` (compose em `docker.environments`).
- `code:skeleton` has levels (`index`/`map`/`dir`/`part`) and writes `MAP.md` +
  `dirs/*.md`; `split_map` (`skeleton.map_split`) writes the complete map as
  `map/part-NNN.md` + an index in `MAP.md` when it exceeds `map_part_chars`.
  `legacy.exclude`/`skeleton.exclude` and `skeleton.max_symbols` control the scan/output.
  PHP files with mixed HTML are masked before parsing, so symbols/SQL after `<script>`
  or HTML comments are not lost.
- `db:links` accepts schema-qualified tables, literal (`schema_a.tb_x`) or PHP
  interpolated (`{$this->db}.tb_x`, `$this->db.tb_x`); the qualifier is masked before
  `sqlglot` and returned as `schema`/`schema_ref` in the link. Class properties resolve
  only from a unique literal (`private $tabela = 'tb_x';`), and the table is stored
  without the qualifier. `code:brief` lists one item per file and summarizes the other
  spans in `also` (`also_omitted` for the excess).
- `prompt` (core) builds its catalog from the live registry on every run: tasks, params,
  intent and description. No hardcoded task list and no clipboard call in the handler;
  output uses the normal sinks (`crivonansky-result` block + clipboard, `--no-clipboard`
  honored).
- `policy.redact` is on by default (PII, secrets, sensitive `db:query` columns); the
  canonical implementation lives in `core/security/redact.py` so the native MCP applies
  the same policy.
- Patch application is **not** part of the pack: use `/dev git` (`git apply`). Execution
  uses `/docker` and `/dev`. Watch/state/validation/clean/RAG are out of scope.
- `commands/packs/harness/pack.py` e `commands/complements/harness_core/pack_manifest.py`
  must remain importable **without** PyYAML/sqlglot: `discover()` os importa no boot.
  So that `/harness install` works on a bare host venv, keep heavy imports inside methods.
- Harness runtime deps live in `requirements-harness.txt` at the root (CLI interpreter);
  `commands/complements/harness/requirements.txt` is the plugin venv used by `tools.python`.
  Do not add them to the root `requirements.txt`. `bootstrap.ensure_deps()` only checks —
  it never inserts site-packages into `sys.path`.
- **Never name a harness module after a stdlib module.** The plugin had a `types.py`
  that shadowed the stdlib `types` whenever the harness folder landed on `sys.path`
  (pip/venv subprocesses, running from the folder) and broke installs; it is now
  `task_types.py`. `tests/harness/test_package_layout.py` guards this.
- Long tasks (`db:links`, `install`) report progress through
  `harness/progress.py` (sink for the TUI, `stderr` on the CLI, `<run_dir>/progress.log`);
  `HARNESS_PROGRESS=off|log|stderr|auto` controls the channel. The TUI runs commands in a
  worker so it stays responsive.
- `run.ps1` forwards `@args` to `crivonansky.py`, so `.\run.ps1 harness ...` works.
- Harness tests: `python -m pytest tests/harness -q` (host venv or the plugin `.venv`).
- Full reference: `commands/complements/harness/README.md`.

## REST API (`api_server.py`)

FastAPI server that executes CLI commands over HTTP.

| Endpoint | Description |
|---|---|
| `GET /health` | Health check — `{"status":"ok"}` |
| `GET /commands` | Lists all registered commands (`name`, `description`) |
| `GET /commands/{name}` | Command detail + usage/help (accepts with or without leading `/`) |
| `POST /execute` | Executes a command line. Body: `{"command": "/docker env start --env dev", "timeout": 5}` |

`POST /execute` response: `{success, output, data, error}`. Uses `shlex` via `CommandExecutor`, identical to the TUI. Status codes: **400** empty command, **404** unknown command, **408** timeout, **200** otherwise (with `success` flag). `timeout` (seconds) is optional for blocking commands (`/dev run --task default --watch`, `/web capture`).

Each request builds a **fresh** executor via `core/bootstrap.py:build_executor()` — state isolation between requests (avoids races in `executor.last_result` and per-command instance state). `importlib` caches modules, so reload cost is low.

## Task Runner (`core/run/`)

A gulp.js-inspired task runner. Define tasks in `runfile.py` (project root) using the `core.run` API:

`runfile.py` also loads `runfile.local.py` when present (gitignored). Use that file for
machine/company-specific tasks (local paths, containers, cleanup); it may import
`core.run` and override a default task with the same name.

```python
from core.run import task, src, dest, series, parallel, watch, cmd

@task
def build():
    return src("src/**/*").pipe(dest("dist"))

@task(deps=["clean"])
def rebuild():
    return series(clean, build)
```

### API

| Function | Description |
|---|---|
| `task(name?, deps?)` | Decorator — registers a function as a task |
| `src(patterns, base?)` | Returns `PipeStream` — glob file matching |
| `dest(directory)` | Returns a transform — writes `VinylFile` to disk |
| `series(...tasks)` | Composite — runs tasks sequentially |
| `parallel(...tasks)` | Composite — runs tasks concurrently |
| `watch(patterns, ...tasks, debounce=200)` | Watches files, runs tasks on change |
| `cmd(command_line)` | Runs a registered CLI command (e.g., `cmd("/docker env start --env dev")`) and returns its data dict `{"success": bool, **data}` (includes `output`); also prints the output |

### Modules in `core/run/`

| File | Contents |
|---|---|
| `vinyl.py` | `VinylFile` — virtual file (path, relative, base, contents, cwd) |
| `task_registry.py` | `TaskRegistry` — stores task name → `TaskDefinition` |
| `task.py` | `TaskDefinition` — name, fn, deps, run() |
| `series_parallel.py` | `Composite`, `series()`, `parallel()` |
| `pipeline.py` | `PipeStream` — `.pipe()`, `.dest()`, `.through()` |
| `src.py` | `src()` — glob → generator of `VinylFile` |
| `dest.py` | `dest()` — writes files to disk |
| `transforms.py` | Built-in transforms: `rename`, `replace`, `filter`, `through` |
| `api.py` | Public user-facing API (`task`, `src`, `dest`, etc.) |
| `watcher.py` | Watch mode (watchdog) |
| `loader.py` | `load_runfile()` — dynamic import of `runfile.py` |

### /run command

| Subcommand | Description |
|---|---|
| `/run init` | Scaffolds a `runfile.py` with examples |
| `/run --tasks` or `list` | Lists all registered tasks |
| `/run run <taskname>` | Executes a task (default: `default`) |
| `/run watch <taskname>` | Runs the task then watches for changes |

### Execution model

- `TaskDefinition.run()` resolves deps first, then executes the function.
- If the function returns a `Composite` (from `series`/`parallel`), it is executed.
- `series()` runs tasks sequentially; if one fails, the rest are aborted.
- `parallel()` runs tasks in threads via `threading.Thread`.
- `cmd()` calls `CommandExecutor.execute()` internally, bridging CLI commands as tasks.

## Key conventions

- **Plugin naming**: kebab-case for command name (`name = "my-command"`), snake_case for filename (`my_command.py`), PascalCase + `Command` suffix for class (`MyCommandCommand`).
- **Plugin discovery**: any `.py` in `commands/` with a class inheriting `Command` (not `Command` itself) is auto-loaded. Subdirs like `commands/complements/` are NOT auto-discovered; `commands/packs/*/pack.py` is discovered separately by `core/packs/registry.py`.
- **New commands are packs, not loose plugins**: `commands/*.py` is frozen (`help.py` is the only loose plugin). Create `commands/packs/<nome>/{pack.py,handlers/*.py}`; `pack.py` exposes `PACK = PackManifest(...)` and handlers implement `def run(pack, args) -> (bool, dict | None)`. The harness follows the same rule: `/harness` is a single pack in `commands/packs/harness/`, with the library in `commands/complements/harness{,_core}/`.
- **Pack attributes**: `owns_help = True` makes the dispatcher own `--help` (per-subcommand help). Old command names were **removed** (no alias window): scripts and runfiles must use the pack form (`/docker env`, `/dev run`, `/desktop apps`).
- **Config files**: packs read the single `crivonansky.json` via `core/packs/config.py` (env `CRIVONANSKY_CONFIG`, overlay `crivonansky.local.json`, gitignored). There is no legacy fallback for `docker.environments`, `desktop.workspaces`, `desktop.metrics_file` and `desktop.apps` — they live only there. The harness uses the `harness:` section of the same file (install writes it to the local overlay); `workspace/harness.yaml` is still read as a legacy fallback when that section is absent.
- **`--help` / `-h`**: intercepted by `CommandExecutor` before `execute()` unless `command.owns_help` is true (packs handle it themselves). Plugins override `help_text` class attribute to customize.
- **`execute` return contract**: every `execute(args)` must `return (sucesso: bool, dados: dict | None)`. `True` = success, `False` = failure; `dados` is an optional dict with developer-defined info. No code path may return `None` (the executor defensively treats `None` as `(True, None)`). The executor stores the tuple in `executor.last_result` for programmatic use.
- **Parameters**: every parameter is named (`--option value` or `--option=value`); the only positional token is the action/verb (`env start`, `task report`) or the harness task. Kebab-case on the command line, snake_case in the dict. Booleans accept `--flag`, `--no-flag` and `--flag=false`. `--option=value` is required when the value starts with `--`. Schema in `SubCommand.options`/`actions`; validation and typed coercion in `core/packs/args.py`. Harness task parameters are declared in `TaskSpec.required`/`optional` and parsed by `commands/complements/harness_core/args.py`; the `run` subcommand uses `SubCommand(passthrough=True)` and receives the raw argv.
- **`parse_args` (legacy)**: `Command.parse_args` still exists but pack handlers must not use it — the dispatcher validates and hands an `Args` object to `run(pack, parsed)`. `tests/test_packs_contract.py` guards this. `passthrough=True` is the only exception: the handler gets `list[str]` and calls the central parser of that catalog (`harness_core/args.py`), never `Command.parse_args`.
- **Errors**: validation failures return `(False, {"error", "kind", "usage", ...})` (`kind` = `missing_required`, `missing_value`, `invalid_value`, `unknown_option`, `invalid_action`, `unexpected_argument`).
- **Output**: commands use `print()` — stdout is captured by `CommandExecutor` via `io.StringIO` and displayed in the TUI's `WrappingRichLog` (automatic line wrapping; no horizontal scroll).
- **Error display**: use `print("[red]...[/red]")` — Rich markup is rendered by the TUI.
- **Progress lines**: the harness progress sink writes through `tui_app._write_progress`, which escapes Rich markup so literal prefixes like `[db:links]` survive. Do not interpolate raw bracket text into Rich markup elsewhere in the TUI.

## Windows-specific

- **PowerShell spawning**: all new windows go through `core/packs/helpers/proc.py:ps_launch` (`start powershell -NoExit -Command "..."`); `/desktop task` also activates the venv before running, and `ps_launch` refuses to run outside Windows.
- **Windows paths**: `CommandParser` uses `shlex` with `posix=False` on Windows, so backslashes in `--config C:\...`, `--file`, `--out` and similar are preserved (quotes are stripped).
- **TUI confirmations**: write tasks use `engine.set_confirm_handler(...)`; the TUI registers a `ConfirmScreen` modal (`y`/`n`) instead of `input()` in the worker thread.
- **Virtual desktops**: `/desktop apps` resolves `VirtualDesktop11.exe` in `commands/packs/desktop/bin/` (not versioned) and falls back to the legacy `commands/complements/load_app_plugin/` path.
- **Docker**: `/docker` (env/exec/shell/logs) assume Docker is available; `start`/`stop` keep the PowerShell window on Windows and capture output elsewhere.

## Testing

- Run the automated tests with `.venv\Scripts\python.exe -m pytest tests -q` (harness + command + TUI tests).
- Packs have dedicated coverage: `tests/test_packs_dispatch.py`, `tests/test_packs_loader.py`, `tests/test_packs_config.py`, `tests/test_packs_commands.py`, `tests/test_packs_docker_db.py` and `tests/test_packs_desktop.py`.
- TUI tests (`tests/test_tui.py`) run headless via `App.run_test` inside `asyncio.run` (no `pytest-asyncio` dependency) and cover wrapping, reflow, search, history and status.
- Validation is manual: `python crivonansky.py` then type commands.
- Syntax check: `.venv\Scripts\python.exe -m py_compile <file>`.

## Config files (root)

| File | Used by |
|---|---|
| `crivonansky.json` | Config única dos packs (`docker.environments`, `desktop.workspaces`, `desktop.metrics_file`, `desktop.apps`, `harness`, ...); env `CRIVONANSKY_CONFIG` |
| `crivonansky.local.json` | Overlay local (gitignored) — paths/valores da máquina, merge profundo sobre o base |
