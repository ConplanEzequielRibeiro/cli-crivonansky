# AGENTS.md — Crivonansky CLI

## Entrypoint & Run

- Entry: `crivonansky.py` — bootstraps registry, context, loader, executor (via `core/bootstrap.py:build_executor()`), then launches TUI.
- REST API entry: `api_server.py` — FastAPI server exposing command execution over HTTP. Run via `python api_server.py` (or `.\api.ps1` which activates `.venv` first). Options: `--host` (default `127.0.0.1`), `--port` (default `8000`), `--reload`.
- Run: `python crivonansky.py` (or `.\run.ps1` which activates `.venv` first).
- Dependencies: `pip install -r requirements.txt` (Python 3.10+); extras: `requirements-web.txt` (`/web`), `requirements-llm.txt` (`/llm`), `requirements-mapper.txt` (`/mapper`), `requirements-watcher.txt` (`/watcher`), `requirements-all.txt`, `requirements-dev.txt` (tests).

## Architecture

- **`core/`** — framework: `Command` (ABC), `CommandRegistry`, `CLIContext`, `CommandParser` (uses `shlex`), `CommandExecutor` (captures stdout via `io.StringIO`), `load_commands` (dynamic import via `importlib`), and `result_block` (the `crivonansky-result` envelope + clipboard used by `/help`).
- **`core/run/`** — task runner subsystem (gulp.js-style). `task`, `src`, `dest`, `series`, `parallel`, `watch`, `cmd`. Loads `runfile.py` dynamically. See dedicated section below.
- **`commands/`** — plugins auto-discovered by `loader.py`. Any `.py` file with a class inheriting `Command` is loaded.
- **`commands/complements/`** — internal dependencies of plugins (not auto-discovered): `task_plugin/`, `db_tools_plugin/`, `work_analysis.py`, `mapper/` (self-contained mapping plugin with its own `.venv`, `workspace/` and `fixture/`) and `rag_core/` (client/config library of `/rag`).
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
| `/mapper` | `commands/packs/mapper/pack.py` | Pack único de **mapeamento** (`code:*`, `db:*`, `context:pack`, `knowledge:verify`, `audit:*`, `graph:stats`) + lifecycle (`install`, `prepare`, `config`), `ask`, `hooks` e relatórios. Biblioteca em `commands/complements/mapper{,_core}/` |
| `/rag` | `commands/packs/rag/pack.py` | Cliente multi-fonte de RAG: `list`, `import`, `sync`, `search`, `serve` e `ask`. Biblioteca em `commands/complements/rag_core/` |
| `/watcher` | `commands/packs/watcher/pack.py` | Observadores genéricos: `list`, `clip` (`start\|stop\|status`), `folder` (`start\|stop\|status`) e `run`. Executa blocos `crivonansky` com a política global do MCP. Biblioteca em `commands/complements/watcher_core/` |

## Mapper plugin (`/mapper`)

The mapper keeps a self-contained runtime under `commands/complements/mapper/` (its
own `.venv/`, `workspace/` with `mapper.yaml` — `harness.yaml` legado ainda é lido —,
`knowledge/`, `runs/` para logs de progresso, e `fixture/exemplo-locadora/`). O ponto
de entrada é
`commands/packs/mapper/pack.py`; it is a **single pack**, with no capabilities.

Escopo: apenas mapeamento de código-fonte e banco de dados. Execução, patch, monitores,
estado, validação e RAG **não** pertencem a este pack (use `/docker`, `/dev`,
`/dev git` e o MCP nativo; RAG/`/rag` virá em plano próprio).

Code navigation is **JIT** (`code:search`/`read`/`outline`/`symbol` over a light
`skeleton/project.json`); source code is not vectorized.

| File | Responsibility |
|---|---|
| `mcp_server.py` (raiz) | Fachada fina do MCP nativo; a implementação vive em `core/mcp/` (`server`, `catalog`, `policy`, `runner`) e expõe todos os comandos por `commands`/`help`/`execute`, com restrições globais na seção `mcp` e escrita bloqueada por padrão |
| `commands/packs/mapper/pack.py` + `handlers/` | Entrada do `/mapper`: `MapperPackManifest`, lifecycle, `ask`, `hooks` e subcomandos comuns |
| `commands/complements/mapper_core/pack_manifest.py` | `MapperPackManifest` (TASKS + loader; só constantes, sem PyYAML) |
| `commands/complements/mapper_core/commands.py` | Implementação de `run`/`tasks`/`prompt`, sem despacho |
| `commands/complements/mapper_core/cli.py` | Fachada de compatibilidade: `execute()` delega ao `PackCommand` |
| `commands/complements/mapper_core/packs.py` | Descoberta via `core.packs.registry.discover()` e mapa `tarefa -> dono` |
| `commands/complements/mapper/ops.py` | `install`, `prepare`, `config` (fixture via `/dev run --task fixture_setup` e `/docker env`) |
| `commands/complements/mapper/install.ps1` | Installs the plugin: creates the venv, installs `requirements.txt`, installs `requirements-mapper.txt` into the CLI interpreter and writes the `mapper` section to `crivonansky.local.json` |
| `commands/complements/mapper_core/bootstrap.py` | Checks PyYAML/pyperclip/sqlglot in the current interpreter and returns a pip hint; **never** mutates `sys.path` |
| `commands/complements/mapper_core/config.py` | Loads the `mapper:` section of `crivonansky.json` (precedence: `--config` → `MAPPER_CONFIG`/`HARNESS_CONFIG` → `crivonansky.json` → legacy `workspace/mapper.yaml`/`harness.yaml`) and resolves relative paths |
| `commands/complements/mapper_core/engine.py`, `formatter.py`, `sinks.py` | Execução direta das tarefas (sem contrato de blocos), envelope de resultado e sinks |
| `commands/complements/mapper_core/task_types.py` | `TaskResult`/`TaskContext`/`TaskSpec` (nunca nomear de `types.py`) |
| `commands/complements/mapper_core/progress.py` | Progresso ao vivo das tarefas longas (sink da TUI, stderr, log) |
| `commands/complements/mapper/filters.py` | Recorte compartilhado de diretórios/arquivos do repositório legado |
| `commands/complements/mapper/profiles.py` | Perfis de stack (`legacy.stack`): extensões, linguagens, imports e dialeto SQL |
| `commands/complements/mapper/astsym.py` | Símbolos (ast-grep + fallback regex/chaves) para o esqueleto e o `db:links` |
| `core/security/redact.py` | Sanitização de saída (LGPD/segredos); `mapper_core/redact.py` é só um reexport de compatibilidade |
| `commands/complements/mapper/asking.py` | Montagem do `ask`: mapa e orçamento de tokens |
| `commands/complements/mapper/tasks/` | Catálogo do pack de mapeamento (`code:*`, `db:*`, `context:pack`, `knowledge:verify`, `audit:*`, `graph:stats`, `env:check`, `prompt`) |
| `commands/complements/mapper/manifest.py` | Manifesto de frescor (`knowledge/manifest.json`) e `knowledge:verify` |
| `commands/complements/mapper/graphdb.py` | Store SQLite (`graph.sqlite`), cache incremental e consultas de impacto |
| `commands/complements/mapper/briefing.py` | Montagem do `code:brief` (âncora, impacto, budget, omissões) |
| `commands/complements/mapper/audit.py` | Ledger de remoção/migração e verificação fail-closed |
| `commands/complements/mapper/evals.py` | 5 tarefas-ouro e métricas do brief (`runs/evals/`) |
| `commands/complements/mapper/scripts/` | `eval_brief.py` (M5) e `benchmark.py` (X.2) |
| `commands/complements/mapper_core/` | Infra compartilhada: engine, config, formatter, sinks, redact, `args.py`, `paths.py` e `packs.py` |

Lifecycle subcommands:

```text
/mapper install [--force] [--skip-docker] [--check-only] [--python CAMINHO]
/mapper prepare [--full]
/mapper config
```

Contract subcommands:

```text
/mapper run <task> [--chave valor ...] [--yes] [--dry-run]
/mapper ask --question "pergunta" [--context map,brief,skeleton,db,code[,rag:<fonte>]] [--budget TOKENS]
/mapper prompt | tasks | run env:check
/mapper hooks install|uninstall|status
```

Notes:

- Só `/mapper` é registrado; não há capacidades nem `--capability`.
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
- `commands/packs/mapper/pack.py` e `commands/complements/mapper_core/pack_manifest.py`
  must remain importable **without** PyYAML/sqlglot: `discover()` os importa no boot.
  So that `/mapper install` works on a bare host venv, keep heavy imports inside methods.
- Mapper runtime deps live in `requirements-mapper.txt` at the root (CLI interpreter);
  `commands/complements/mapper/requirements.txt` is the plugin venv used by `tools.python`.
  Do not add them to the root `requirements.txt`. `bootstrap.ensure_deps()` only checks —
  it never inserts site-packages into `sys.path`.
- **Never name a mapper module after a stdlib module.** The plugin had a `types.py`
  that shadowed the stdlib `types` whenever the mapper folder landed on `sys.path`
  (pip/venv subprocesses, running from the folder) and broke installs; it is now
  `task_types.py`. `tests/mapper/test_package_layout.py` guards this.
- Long tasks (`db:links`, `install`) report progress through
  `mapper/progress.py` (sink for the TUI, `stderr` on the CLI, `<run_dir>/progress.log`);
  `MAPPER_PROGRESS=off|log|stderr|auto` controls the channel. The TUI runs commands in a
  worker so it stays responsive.
- `run.ps1` forwards `@args` to `crivonansky.py`, so `.\run.ps1 mapper ...` works.
- Mapper tests: `python -m pytest tests/mapper -q` (host venv or the plugin `.venv`).
- Full reference: `commands/complements/mapper/README.md`.

## RAG plugin (`/rag`)

`/rag` is the **client** of one or more RAG backends (default
[`local-rag-system`](https://github.com/ezequielrribeiro/local-rag-system)); it speaks
HTTP (`/health`, `/api/search`) and never imports the backend. Code navigation stays JIT
in `/mapper`; `/rag` covers manuals, tickets, wikis and other documents.

| File | Responsibility |
|---|---|
| `commands/packs/rag/pack.py` + `handlers/` | `/rag list`, `import`, `sync`, `search`, `serve` (`start`/`stop`/`status`) and `ask` |
| `commands/complements/rag_core/sources.py` | Reads `rag.sources`, resolves `path`/`python`/inbox and merges `doc_types` |
| `commands/complements/rag_core/client.py` | `GET /health` and `POST /api/search` (stdlib `urllib`) |
| `commands/complements/rag_core/ingest.py` | `import` (staging) → `publish` (`data/raw/<doc_type>/<prefix>/<kind>`) → `main.py ingest` |
| `commands/complements/rag_core/serve.py` | start/stop/status of the backend process per source (pid/log in `workspace/runs/`) |
| `commands/complements/rag_core/prompt.py`, `render.py` | `ask` budget and result rendering |
| `requirements-rag.txt` | Documents the boundary: no CLI dependency; the backend keeps its own venv |

Contract:

```text
/rag list [--check]
/rag import --path <dir> [--source docs] [--kind manuals|tickets|wiki|schema|code]
/rag sync   [--source docs] [--full]
/rag search --query "..." [--source docs] [--top-k 5] [--doc-type auto|user|tech|support] [--json]
/rag serve  start|stop|status [--source docs] [--host H] [--port N] [--timeout S]
/rag ask    --question "..." [--source docs] [--context map,db] [--budget TOKENS] [--no-clipboard]
```

Notes:

- Each source has `purpose`, `api`, `path`/`python` (only for `sync`/`serve`), `raw`,
  `raw_prefix` and `doc_types`; `rag.default` selects the source when `--source` is
  omitted. Machine paths belong in `crivonansky.local.json`.
- `import` copies `.md`/`.txt`/`.pdf`/`.json` into
  `commands/complements/rag/workspace/sources/<source>/inbox/<kind>/` (gitignored);
  `--kind tickets` converts `tickets.json` to Markdown. `sync` mirrors the staging into
  the backend and runs `python main.py ingest [--full]`.
- The pack uses only the stdlib. `sync` and `serve start` require a local backend
  (`path` + `python` + `main.py`); a source with only `api` is client-only.
- `mapper ask --context rag:<source>` consults `/rag search` via the registry (no direct
  import); if `/rag` is not registered or unavailable, the context becomes a note.
- MCP classifies `/rag` as `read` for `list`, `search`, `ask` and `serve status`;
  everything else is `write` (`core/mcp/policy.py`).
- Tests: `python -m pytest tests/test_packs_rag.py -q`.

## Watcher plugin (`/watcher`)

Observadores genéricos que executam comandos do CLI a partir de blocos
`crivonansky`. A entrega inicial cobre **clipboard** e **pasta**; o loop e as
fontes são desacoplados para permitir novas origens depois.

| File | Responsibility |
|---|---|
| `commands/packs/watcher/pack.py` + `handlers/` | Entrada do `/watcher`: `list`, `clip`, `folder` e `run` |
| `commands/complements/watcher_core/config.py` | Seção `watcher`, presets, paths do workspace e serialização do spec |
| `commands/complements/watcher_core/blocks.py` | Extração/parsing dos fences `crivonansky` (linhas de comando; sem YAML) |
| `commands/complements/watcher_core/sources.py` | `ClipboardSource` e `FolderSource` (polling, settle, include/exclude) |
| `commands/complements/watcher_core/rules.py` | Regras `blocks`/`command`/`ignore` e placeholders `{file}`, `{file_q}`, ... |
| `commands/complements/watcher_core/executor.py` | Política global, injeção de `--yes`/`--no-clipboard`, subprocesso, redact |
| `commands/complements/watcher_core/loop.py` | Loop, dedupe, estado, logs e resultado no clipboard (opt-in) |
| `commands/complements/watcher_core/process.py`, `daemon.py` | Processo destacado, PID/stop/log, `--foreground` e `status` |
| `requirements-watcher.txt` | `pyperclip` (somente para o clipboard) |

Contrato:

```text
/watcher list [--check]
/watcher clip   start|stop|status [...]
/watcher folder start|stop|status [...]
/watcher run    (--text ... | --file ... | --clipboard) [--dry-run] [--max-commands N]
```

- Blocos são **linhas de comando** (`/docker env list`), não o YAML antigo de
  `harness: 1 / task:`; não há shell.
- `start` sobe um processo destacado por padrão (`--foreground` para depuração);
  PID, stop file, spec e logs ficam em `commands/complements/watcher/workspace/`
  (gitignored), com `runs/` e `state/`.
- `clip` ignora o conteúdo inicial do clipboard e blocos `crivonansky-result`;
  `folder` espera `settle_ms`, aplica a primeira regra e nunca move/apaga arquivos.
- Escrita é bloqueada por padrão: `read` executa; `write` exige
  `watcher.allow_write`; `destructive` exige também `watcher.allow_destructive`;
  `denied` nunca executa. `--yes` não vem do bloco.
- Filhos recebem `CRIVONANSKY_NO_CLIPBOARD=1`; o resultado do watcher só volta ao
  clipboard com `write_result=true` na fonte.
- MCP (`core/mcp/policy.py`): `list`/`clip status`/`folder status` são `read`,
  `stop` é `write`; `start` e `run` são bloqueios fixos.
- Testes: `python -m pytest tests/test_watcher_core.py tests/test_watcher_executor.py tests/test_watcher_loop.py tests/test_packs_watcher.py -q`.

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
- **New commands are packs, not loose plugins**: `commands/*.py` is frozen (`help.py` is the only loose plugin). Create `commands/packs/<nome>/{pack.py,handlers/*.py}`; `pack.py` exposes `PACK = PackManifest(...)` and handlers implement `def run(pack, args) -> (bool, dict | None)`. The mapper follows the same rule: `/mapper` is a single pack in `commands/packs/mapper/`, with the library in `commands/complements/mapper{,_core}/`.
- **Pack attributes**: `owns_help = True` makes the dispatcher own `--help` (per-subcommand help). Old command names were **removed** (no alias window): scripts and runfiles must use the pack form (`/docker env`, `/dev run`, `/desktop apps`).
- **Config files**: packs read the single `crivonansky.json` via `core/packs/config.py` (env `CRIVONANSKY_CONFIG`, overlay `crivonansky.local.json`, gitignored). There is no legacy fallback for `docker.environments`, `desktop.workspaces`, `desktop.metrics_file` and `desktop.apps` — they live only there. The mapper uses the `mapper:` section of the same file (install writes it to the local overlay); `workspace/harness.yaml` is still read as a legacy fallback when that section is absent. `/rag` reads `rag.sources` from the same file; endpoints/paths are machine data and belong in the local overlay. `/watcher` reads `watcher.sources` (clipboard/folder, rules and machine paths) from the same file.
- **`--help` / `-h`**: intercepted by `CommandExecutor` before `execute()` unless `command.owns_help` is true (packs handle it themselves). Plugins override `help_text` class attribute to customize.
- **`execute` return contract**: every `execute(args)` must `return (sucesso: bool, dados: dict | None)`. `True` = success, `False` = failure; `dados` is an optional dict with developer-defined info. No code path may return `None` (the executor defensively treats `None` as `(True, None)`). The executor stores the tuple in `executor.last_result` for programmatic use.
- **Parameters**: every parameter is named (`--option value` or `--option=value`); the only positional token is the action/verb (`env start`, `task report`) or the mapper task. Kebab-case on the command line, snake_case in the dict. Booleans accept `--flag`, `--no-flag` and `--flag=false`. `--option=value` is required when the value starts with `--`. Schema in `SubCommand.options`/`actions`; validation and typed coercion in `core/packs/args.py`. Mapper task parameters are declared in `TaskSpec.required`/`optional` and parsed by `commands/complements/mapper_core/args.py`; the `run` subcommand uses `SubCommand(passthrough=True)` and receives the raw argv.
- **`parse_args` (legacy)**: `Command.parse_args` still exists but pack handlers must not use it — the dispatcher validates and hands an `Args` object to `run(pack, parsed)`. `tests/test_packs_contract.py` guards this. `passthrough=True` is the only exception: the handler gets `list[str]` and calls the central parser of that catalog (`mapper_core/args.py`), never `Command.parse_args`.
- **Errors**: validation failures return `(False, {"error", "kind", "usage", ...})` (`kind` = `missing_required`, `missing_value`, `invalid_value`, `unknown_option`, `invalid_action`, `unexpected_argument`).
- **Output**: commands use `print()` — stdout is captured by `CommandExecutor` via `io.StringIO` and displayed in the TUI's `WrappingRichLog` (automatic line wrapping; no horizontal scroll).
- **Error display**: use `print("[red]...[/red]")` — Rich markup is rendered by the TUI.
- **Progress lines**: the mapper progress sink writes through `tui_app._write_progress`, which escapes Rich markup so literal prefixes like `[db:links]` survive. Do not interpolate raw bracket text into Rich markup elsewhere in the TUI.

## Windows-specific

- **PowerShell spawning**: all new windows go through `core/packs/helpers/proc.py:ps_launch` (`start powershell -NoExit -Command "..."`); `/desktop task` also activates the venv before running, and `ps_launch` refuses to run outside Windows.
- **Windows paths**: `CommandParser` uses `shlex` with `posix=False` on Windows, so backslashes in `--config C:\...`, `--file`, `--out` and similar are preserved (quotes are stripped).
- **TUI confirmations**: write tasks use `engine.set_confirm_handler(...)`; the TUI registers a `ConfirmScreen` modal (`y`/`n`) instead of `input()` in the worker thread.
- **Virtual desktops**: `/desktop apps` resolves `VirtualDesktop11.exe` in `commands/packs/desktop/bin/` (not versioned) and falls back to the legacy `commands/complements/load_app_plugin/` path.
- **Docker**: `/docker` (env/exec/shell/logs) assume Docker is available; `start`/`stop` keep the PowerShell window on Windows and capture output elsewhere.

## Testing

- Run the automated tests with `.venv\Scripts\python.exe -m pytest tests -q` (mapper + command + TUI tests).
- Packs have dedicated coverage: `tests/test_packs_dispatch.py`, `tests/test_packs_loader.py`, `tests/test_packs_config.py`, `tests/test_packs_commands.py`, `tests/test_packs_docker_db.py`, `tests/test_packs_desktop.py` and `tests/test_packs_rag.py`.
- TUI tests (`tests/test_tui.py`) run headless via `App.run_test` inside `asyncio.run` (no `pytest-asyncio` dependency) and cover wrapping, reflow, search, history and status.
- Validation is manual: `python crivonansky.py` then type commands.
- Syntax check: `.venv\Scripts\python.exe -m py_compile <file>`.

## Config files (root)

| File | Used by |
|---|---|
| `crivonansky.json` | Config única dos packs (`docker.environments`, `desktop.workspaces`, `desktop.metrics_file`, `desktop.apps`, `mapper`, `rag`, `watcher`, ...); env `CRIVONANSKY_CONFIG` |
| `crivonansky.local.json` | Overlay local (gitignored) — paths/valores da máquina, merge profundo sobre o base |
