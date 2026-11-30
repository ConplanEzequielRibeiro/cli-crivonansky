# Crivonansky CLI

Framework de CLI extensível com interface TUI (Terminal User Interface) baseada em [Textual](https://textual.textualize.io/).

![Crivonansky TUI](https://img.shields.io/badge/CLI-TUI-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)

---

## Funcionalidades

- Interface TUI com input, output com quebra automática de linha (sem scroll horizontal) e dropdown de comandos
- Arte em caracteres do boneco (com cigarro) escorado no nome estilizado, exibida como texto inicial no painel de saída
- Carregamento dinâmico de plugins (basta criar um arquivo em `commands/`)
- Comandos com prefixo `/` e suporte a argumentos (`--flag valor`)
- Histórico de comandos navegável com `↑`/`↓`, persistido entre sessões
- Dropdown de comandos ao digitar `/`, com descrição e compleção por `Tab`
- Busca no output (`Ctrl+F`), exportação em texto puro (`Ctrl+S`) e toggle de quebra de linha (`F4`)
- Geração automática de novos plugins via comando interno
- Task runner no estilo gulp.js (tasks com src/dest, series/parallel, watch mode)
- Integração híbrida: tasks podem chamar comandos da CLI via `cmd()`
- API REST (FastAPI) que executa comandos da CLI via HTTP

---

## Requisitos

- Python 3.10+
- pip

## Instalação

```bash
cd crivonansky

# base: TUI, task runner e API REST (/docker, /db, /dev, /desktop)
pip install -r requirements.txt

# extras por área
pip install -r requirements-web.txt       # /web (convert + capture)
pip install -r requirements-llm.txt       # /llm send
pip install -r requirements-mapper.txt   # /mapper (PyYAML, sqlglot, pyperclip)
pip install -r requirements-rag.txt      # /rag (sem dependências; cliente HTTP do backend)
pip install -r requirements-watcher.txt  # /watcher (pyperclip; pasta usa só a stdlib)

# ou tudo de uma vez
pip install -r requirements-all.txt
```

Sem o extra `web`, `/web convert` e `/web capture` respondem com a instrução de
instalação em vez de estourar `ImportError`. O `/mapper` usa o
`requirements-mapper.txt` no interpretador do CLI; o instalador também mantém um venv
do plugin (`commands/complements/mapper/requirements.txt`) como `tools.python`. O
`/rag` é apenas um cliente HTTP (stdlib); o backend `local-rag-system` mantém
`requirements.txt` e venv próprios (Python 3.13+).

## Execução

```bash
python crivonansky.py
```

### Atalhos da TUI

| Atalho | Ação |
|---|---|
| `↑` / `↓` | Navega pelo histórico (persistido em `platformdirs`/`CRIVONANSKY_HISTORY`) |
| `Tab` | Completa o comando destacado no dropdown |
| `Ctrl+F` | Busca no output; `Enter` vai para a próxima ocorrência, `Esc` fecha |
| `Ctrl+S` | Salva o output em texto puro (`crivonansky-output-*.txt` ou `CRIVONANSKY_OUTPUT_DIR`) |
| `F2` | Volta ao fim do log e retoma o auto-scroll |
| `F4` | Liga/desliga a quebra de linha |
| `Ctrl+L` | Limpa o log |
| `Ctrl+Q` | Sai |

O output quebra automaticamente na largura do terminal e é re-renderizado ao
redimensionar a janela (reflow), sem barra de rolagem horizontal. Ao iniciar, a
arte em caracteres (boneco com cigarro escorado no nome estilizado) é escrita como texto
inicial no painel de saída — em terminais com menos de 60 colunas é usada uma
versão compacta. A arte some com `/clear` ou `Ctrl+L`.

### REST API

Para subir a API REST (FastAPI) e executar comandos via HTTP:

```bash
python api_server.py            # ou .\api.ps1 (ativa o .venv)
```

Opções: `--host` (default `127.0.0.1`), `--port` (default `8000`), `--reload` (hot-reload do uvicorn). Veja a seção [API REST](#api-rest).

---

## Comandos disponíveis

| Comando | Descrição |
|---|---|
| `/help` | Lista os comandos com o texto de ajuda de cada plugin (bloco `crivonansky-result`, copiado para o clipboard) |
| `/clear` | Limpa a tela |
| `/quit` | Sai da aplicação |
| `/desktop` | Windows: `apps` (apps e workspaces + Virtual Desktop), `task` (start/resume/report/list) e `metrics` (relatório do trimestre) |
| `/docker` | Ambientes e contêineres Docker: `env` (`list`, `start`, `stop`, `init`), `exec`, `shell`, `logs` |
| `/db` | Dumps MySQL: `tools` (`--optimize`, `--install`) |
| `/web` | Páginas web em Markdown: `convert --site <url>` e `capture` (`start`, `capture`, `stop`) |
| `/dev` | Tasks do runfile (`run`, `watch`, `list`, `init`), `git` e scaffold de packs (`plugin`) |
| `/llm` | Envia um prompt para um LLM via API do [CapoeiraHost](https://github.com/ezequielrribeiro/capoeira-host) (`send --prompt`) |
| `/mapper` | Pack de **mapeamento** de código-fonte e banco (`code:*`, `db:*`, `context:pack`, `knowledge:verify`, `audit:*`, `graph:stats`), ciclo de vida (`install`, `prepare`, `config`), `ask`, `hooks` e relatórios (`run`, `tasks`, `runs`, `prompt`) |
| `/rag` | Cliente multi-fonte de RAG: `list`, `import`, `sync`, `search`, `serve` (`start`, `stop`, `status`) e `ask` |
| `/watcher` | Observadores genéricos de clipboard e pasta: `list`, `clip` e `folder` (`start`, `stop`, `status`) e `run`; executa blocos `crivonansky` com a política do MCP |

### Packs de domínio

`/docker`, `/db`, `/web`, `/dev`, `/llm`, `/desktop`, `/rag` e `/watcher` agrupam
comandos por domínio: **um comando, vários subcomandos**, com os handlers importados só
quando usados. Os nomes
antigos (`/environment`, `/docker-container-run`, `/container-terminal`, `/db-tools`,
`/convert-site`, `/site-capture`, `/run`, `/run-git-cmd`, `/generate-plugin`,
`/send-capoeira-host`, `/load-app`, `/task`, `/metrics-report`) **foram removidos** —
scripts e runfiles devem usar a forma de pack (`/docker env`, `/dev run`,
`/desktop apps`).

```text
commands/packs/<nome>/
  pack.py            # PACK = PackManifest(COMMAND, DESCRIPTION, SUBS, ...)
  handlers/*.py      # def run(pack, args) -> (sucesso, dados | None)
```

O scaffold sai de `/dev plugin --name <nome>`.

### Ambientes Docker (`/docker env`)

Os ambientes ficam em `crivonansky.json` (config única dos packs), na seção
`docker.environments`. Para criar a seção com um exemplo:

```text
/docker env init
```

O arquivo criado tem o formato:

```json
{
  "version": 1,
  "docker": {
    "environments": {
      "meu-projeto": "C:/caminho/para/o/docker-compose.yml"
    }
  }
}
```

Cada chave é o nome usado nos demais subcomandos e o valor é o caminho absoluto do
`docker-compose.yml` (ou um objeto `{"compose": "..."}`). Use barras normais (`C:/...`)
ou escape as invertidas (`C:\\...`). Se a seção já existir, `init` não sobrescreve —
use `init --force` para recriá-la. Não há mais fallback para `environment_conf.json`:
a seção `docker.environments` é a única fonte.

```text
/docker env list                 # status dos ambientes e containers
/docker env list --running
/docker env start --env meu-projeto
/docker env stop --env meu-projeto
/docker exec --container php-5 --command "php -v"
/docker shell --container php-5  # terminal PowerShell no container
/docker logs --container php-5 --lines 50
```

Os nomes antigos `/environment`, `/docker-container-run` e `/container-terminal` foram
removidos; use a forma `/docker ...`.

### Mapper (`/mapper`)

O `/mapper` é o pack de **mapeamento** de código-fonte e banco de dados. A biblioteca e
o runtime ficam em `commands/complements/mapper{,_core}/` (venv, dependências, fixture,
workspace e `mapper.yaml` próprios); a porta de entrada é `commands/packs/mapper/`.
Execução, patch, monitores, estado, validação e RAG **não** fazem parte do pack: use
`/docker`, `/dev`, `/dev git` e `/rag`. O MCP nativo expõe todos os comandos.

Quando chamado com argumentos, executa o subcomando e sai com exit code (sem abrir a
TUI). Sem argumentos, abre a TUI normalmente.

| Subcomando | Uso | O que faz |
|---|---|---|
| `install` | `install [--force] [--skip-docker] [--check-only] [--python CAMINHO]` | Valida pré-requisitos, cria o venv e grava a seção `mapper` em `crivonansky.local.json` |
| `prepare` | `prepare [--full]` | Executa `db:snapshot` → `code:skeleton` → `db:links` |
| `config` | `config` | Mostra plugin, config, workspace, fixture, venv e perfil de stack |
| `run` | `run <task> [--chave valor ...] [--yes] [--dry-run]` | Executa uma tarefa do catálogo |
| `ask` | `ask --question "pergunta" [--context map,brief,skeleton,db,code[,rag:<fonte>]] [--budget TOKENS]` | Monta prompt com contexto e copia para o clipboard |
| `prompt` | `prompt [--no-clipboard]` | Copia o prompt de instrução do LLM |
| `tasks` | `tasks` | Lista o catálogo de tarefas |
| `hooks` | `hooks install\|uninstall\|status` | Gerencia hooks `post-commit`/`post-merge` |

Todos aceitam `--config CAMINHO` (JSON com seção `mapper` ou `harness.yaml` legado).
`MAPPER_DB_USER` / `MAPPER_DB_PASSWORD` alimentam as tarefas `db:*` (`HARNESS_DB_*`
continua aceito como fallback legado).

Exemplos:

```powershell
# ciclo completo
python crivonansky.py mapper install
python crivonansky.py mapper prepare   # banco via dump ou já no ar

# fixture de exemplo (opcional, fora do pack)
python crivonansky.py dev run --task fixture_setup
python crivonansky.py docker env stop --env exemplo-locadora

# uso do catálogo
python crivonansky.py mapper run db:schema --table tb_veiculos
python crivonansky.py mapper ask --question "como funciona o aluguel?" --context map,code

# diagnóstico
python crivonansky.py mapper config
python crivonansky.py mapper run env:check
```

Tarefas de leitura rodam direto; tarefas de escrita pedem confirmação `y/N`. Cada
execução gera um bloco `crivonansky-result` e mantém `workspace/runs/<id>/` apenas para
logs de progresso (sem histórico indexado). A referência completa e o passo a passo para
apontar o pack para um projeto real estão em `commands/complements/mapper/README.md`.

### RAG (`/rag`)

O `/rag` é o **cliente** de uma ou mais instâncias de RAG. O backend padrão é o
[`local-rag-system`](https://github.com/ezequielrribeiro/local-rag-system), mas o pack
fala HTTP (`/health` e `/api/search`) e não importa o backend. Navegação em código
continua JIT no `/mapper`; o `/rag` cobre manuais, tickets, wiki e outros documentos.

As fontes ficam na seção `rag` do `crivonansky.json` (dados da máquina no overlay
`crivonansky.local.json`):

```json
"rag": {
  "default": "docs",
  "top_k": 5,
  "timeout": 60,
  "sources": {
    "docs": {
      "purpose": "manuais e tickets",
      "api": "http://127.0.0.1:8001",
      "path": "commands/complements/rag/vendor/local-rag-system",
      "python": ".venv/Scripts/python.exe"
    }
  }
}
```

| Subcomando | Uso | O que faz |
|---|---|---|
| `list` | `list [--check]` | Mostra as fontes; `--check` consulta o `/health` |
| `import` | `import --path <dir> [--source docs] [--kind manuals\|tickets\|wiki\|schema\|code]` | Copia documentos para o staging da fonte |
| `sync` | `sync [--source docs] [--full]` | Publica o staging no backend e roda `main.py ingest` |
| `search` | `search --query "..." [--source docs] [--top-k 5] [--doc-type auto\|user\|tech\|support] [--json]` | Consulta a API e renderiza os trechos |
| `serve` | `serve start\|stop\|status [--source docs] [--host H] [--port N] [--timeout S]` | Controla o processo do backend por fonte |
| `ask` | `ask --question "..." [--source docs] [--context map,db] [--budget TOKENS]` | Monta prompt com trechos do RAG + contexto do `/mapper` |

`/rag ask --context map,db` consulta o `/mapper` pelo registry (sem import direto). No
sentido inverso, `mapper ask --context rag:docs` só consulta o RAG quando a fonte é
pedida explicitamente e o pack `/rag` está registrado.

O staging e os logs ficam em `commands/complements/rag/workspace/` (gitignored). O
backend mantém o próprio venv e `requirements.txt`; `requirements-rag.txt` documenta a
fronteira e não adiciona dependências ao interpretador do CLI.

### Watcher (`/watcher`)

Observador genérico de eventos que executa comandos do CLI a partir de blocos
`crivonansky`. A entrega inicial cobre clipboard e pasta:

````text
```crivonansky
# comentário
/docker env list
/mapper run code:search --pattern=alugar
```
````

```text
/watcher list [--check]
/watcher clip   start|stop|status [--name clip] [--foreground] [--dry-run]
/watcher folder start|stop|status [--path <dir>] [--include "*.md,*.txt"]
                                   [--settle-ms N] [--include-existing] [--foreground]
/watcher run    (--text "..." | --file <caminho> | --clipboard) [--dry-run]
```

- O bloco contém **linhas de comando** (uma por linha); não há shell, pipes nem YAML.
- `clip` ignora o conteúdo inicial e blocos `crivonansky-result`; `folder` espera o
  arquivo estabilizar e aplica regras `blocks`, `command` ou `ignore`.
- A execução usa a política global do MCP: `read` roda; `write` exige
  `watcher.allow_write`; `destructive` exige também `watcher.allow_destructive`;
  `denied` nunca roda. `--yes` não vem do bloco.
- O observador roda como processo destacado (`--foreground` para depurar); PID, stop
  file e logs ficam em `commands/complements/watcher/workspace/` (gitignored).
- Configuração em `watcher.sources` do `crivonansky.json` (dados da máquina no
  `crivonansky.local.json`); `pyperclip` é necessário apenas para o clipboard.

### Comandos utilitários

```bash
# Envia um prompt em texto plano para um LLM via CapoeiraHost
/llm send --host 127.0.0.1 --port 8080 --prompt "um texto \"qualquer\""
/llm send --prompt "resuma este texto" --model claude-sonnet --system "seja breve"

# Executa um comando git em um diretório raiz (o comando deve iniciar com "git")
/dev git --root-dir "C:\projetos\projeto-exemplo" --command "git diff --check"

# Executa um comando dentro de um container Docker Linux
/docker exec --container php-5 --command "php -v"
```

Os três comandos imprimem o output na tela do Crivonansky **e** o devolvem em
`data.output` (`(sucesso, dados)`), permitindo consumir o resultado em fluxos
criados com `/dev run` (via `cmd()`).

### Atalhos de teclado

| Tecla | Ação |
|---|---|
| `Enter` | Executa comando ou seleciona item do dropdown |
| `↑` / `↓` | Navega no histórico de comandos |
| `/` | Abre dropdown de comandos |
| `Escape` | Fecha dropdown |

---

## Estrutura do projeto

```
crivonansky/
├── core/                  # Núcleo do framework
│   ├── command.py         # Classe base abstrata
│   ├── registry.py        # Registro de comandos
│   ├── context.py         # Injeção de dependências
│   ├── parser.py          # Parsing de entrada (shlex)
│   ├── executor.py        # Orquestração (captura stdout)
│   ├── loader.py          # Carga dinâmica de plugins
│   ├── bootstrap.py       # build_executor() — wiring comum (TUI/API)
│   ├── packs/             # Infra dos packs (manifest, dispatch, registry, config, helpers)
│   └── run/               # Task runner (gulp.js-style)
│       ├── __init__.py    # Re-exports públicos
│       ├── vinyl.py       # Arquivo virtual (VinylFile)
│       ├── task.py        # Definição de task
│       ├── task_registry.py # Registro de tasks
│       ├── series_parallel.py # series() / parallel()
│       ├── pipeline.py    # PipeStream (.pipe/.dest)
│       ├── src.py         # src() — leitura via glob
│       ├── dest.py        # dest() — escrita em disco
│       ├── transforms.py  # Transformações built-in
│       ├── watcher.py     # Watch mode (watchdog)
│       ├── loader.py      # load_runfile() dinâmico
│       └── api.py         # API pública (task, src, dest, cmd)
├── commands/              # Comandos
│   ├── help.py
│   └── packs/             # Um comando por domínio
│       ├── mapper/       # /mapper (mapeamento de código e banco)
│       ├── desktop/       # /desktop apps|task|metrics
│       ├── docker/        # /docker env|exec|shell|logs
│       ├── db/            # /db tools
│       ├── web/           # /web convert|capture
│       ├── dev/           # /dev run|git|plugin
│       ├── llm/           # /llm send
│       ├── rag/           # /rag list|import|sync|search|serve|ask
│       └── watcher/       # /watcher list|clip|folder|run
├── commands/complements/  # Dependências internas (não auto-descobertas)
│   ├── task_plugin/
│   ├── db_tools_plugin/
│   ├── load_app_plugin/
│   ├── work_analysis.py
│   ├── mapper/           # Plugin autocontido (install, fixture, workspace)
│   ├── rag_core/         # Biblioteca do /rag (config, HTTP, import, serve, prompt)
│   └── watcher_core/     # Biblioteca do /watcher (fontes, regras, executor, loop)
├── tui_app.py             # Interface TUI (Textual)
├── tui_log.py             # Widget de output (wrap, reflow, busca, export)
├── tui_logo.py            # Arte em caracteres do banner inicial
├── api_server.py          # API REST (FastAPI)
├── api.ps1                # Launcher da API (ativa o .venv)
├── crivonansky.py         # Entry point
├── runfile.py             # Tasks do usuário (opcional)
├── crivonansky.json       # Estrutura da config dos packs e do mapper (versionada)
├── crivonansky.local.json # Dados da máquina (gitignored)
├── requirements.txt       # Base
├── requirements-web.txt   # Extra /web
├── requirements-llm.txt   # Extra /llm
├── requirements-mapper.txt # Extra /mapper (no interpretador do CLI)
├── requirements-rag.txt    # Extra /rag (cliente HTTP; backend tem venv próprio)
├── requirements-watcher.txt # Extra /watcher (pyperclip; pasta usa só a stdlib)
├── requirements-all.txt   # Base + extras
└── requirements-dev.txt   # Base + extras + pytest
```

---

## Task Runner (`/dev run`)

O Crivonansky possui um task runner inspirado no gulp.js. Defina tasks em um arquivo `runfile.py` na raiz do projeto:

O `runfile.py` também carrega, se existir, `runfile.local.py` (não versionado, no
`.gitignore`) depois das tasks padrão. Use esse arquivo para tasks específicas da
máquina/empresa (caminhos, containers e limpeza locais); ele pode importar `core.run` e
sobrescrever uma task padrão de mesmo nome.

```python
from core.run import task, src, dest, series, parallel, watch, cmd

@task
def build():
    """Compila arquivos para dist"""
    return src("src/**/*").pipe(dest("dist"))

@task(deps=["clean"])
def rebuild():
    """Clean + build em sequência"""
    return series(clean, build)

@task
def dev():
    """Watch mode"""
    watch("src/**/*", build)

@task
def up():
    """Sobe ambiente usando comando existente"""
    cmd("/docker env start --env dev")
```

### Comandos do task runner

| Comando | Descrição |
|---|---|
| `/dev run init` | Cria um `runfile.py` de exemplo |
| `/dev run list` | Lista todas as tasks registradas |
| `/dev run --task <nome>` | Executa uma task (`default` se omitido) |
| `/dev run --task <nome> --watch` | Executa a task e monitora arquivos |

O antigo `/run` foi removido: use `/dev run` (ações `run`/`list`/`init`, com `--task`
e `--watch`).

### API disponível no runfile.py

| Função | Descrição |
|---|---|
| `task(name?, deps?)` | Decorator — registra uma função como task |
| `src(patterns, base?)` | Lê arquivos via glob, retorna PipeStream |
| `dest(directory)` | Cria um transform que escreve arquivos no disco |
| `series(...tasks)` | Compõe tasks em execução sequencial |
| `parallel(...tasks)` | Compõe tasks em execução paralela (threads) |
| `watch(patterns, ...tasks, debounce=200)` | Monitora arquivos e executa tasks |
| `cmd(command_line)` | Executa um comando da CLI como parte da task e devolve seus dados de retorno (`{"success": bool, **dados}`, incluindo `output`) |

---

## API REST

O Crivonansky expõe uma API REST (FastAPI) que executa os mesmos comandos da TUI via HTTP, usando o mesmo parser (`shlex`) e executor.

### Endpoints

| Endpoint | Descrição |
|---|---|
| `GET /health` | Health check — `{"status": "ok"}` |
| `GET /commands` | Lista todos os comandos registrados (`name`, `description`) |
| `GET /commands/{name}` | Detalhe + uso/ajuda do comando (aceita com ou sem `/` inicial) |
| `POST /execute` | Executa uma linha de comando |

`/help` monta a lista de comandos com o texto de ajuda de cada plugin e devolve no mesmo
envelope das tarefas do mapper (bloco `crivonansky-result`), copiado para o clipboard.
Sem clipboard disponível o bloco continua sendo impresso normalmente.

### Executando comandos

`POST /execute` recebe `{"command": "/docker env start --env dev"}` e retorna `{success, output, data, error}`:

```bash
curl -X POST http://127.0.0.1:8000/execute \
  -H "Content-Type: application/json" \
  -d '{"command": "/help"}'
```

```json
{
  "success": true,
  "output": "```crivonansky-result\nharness: 1\nid: c-1a2b3c4d\ntask: help\nstatus: success\n...\n  Comandos disponíveis (21):\n...",
  "data": {"count": 21, "clipboard": true},
  "error": null
}
```

- **`success`** — indica sucesso/falha da execução (negócio).
- **`output`** — texto capturado do `print()` do comando (com markup Rich).
- **`data`** — dicionário opcional retornado pelo comando; **`error`** — mensagem de falha quando houver.
- Para comandos bloqueantes (`/dev run --task default --watch`, `/web capture`), envie `timeout` em segundos: `{"command": "/dev run --task default --watch", "timeout": 30}`.

### Códigos de status

| Status | Significado |
|---|---|
| `200` | Executou (com `success: true/false` conforme o resultado) |
| `400` | Comando vazio |
| `404` | Comando inexistente |
| `408` | Timeout excedido |

Note que cada requisição cria um executor **novo** (via `core/bootstrap.py:build_executor()`), garantindo isolamento de estado entre requisições concorrentes.

---

## MCP (OpenCode)

O `mcp_server.py` é uma fachada fina do servidor **MCP stdio** nativo
(`core/mcp/`), sem dependências externas. Ele expõe **todos** os comandos do
registry por três ferramentas genéricas e chama o CLI por subprocesso:

| Ferramenta | Função |
|---|---|
| `crivonansky_commands` | lista packs, subcomandos, ações, opções e intent |
| `crivonansky_help` | ajuda de um comando (`/docker env list`) |
| `crivonansky_execute` | executa uma linha ou `{command, args, params}` |

Atalhos declarativos podem ser criados em `mcp.shortcuts` (ex.: `brief` vira
`crivonansky_brief`). As restrições são globais, na seção `mcp` do
`crivonansky.json`:

```json
"mcp": {
  "allow_write": false,
  "allow_destructive": false,
  "timeout": 900,
  "max_chars": 60000,
  "default_intent": "write",
  "commands": {"/mapper": {"default": "write", "read_when": ["run code:search"]}},
  "deny_patterns": ["(?i)\\bgit\\s+push\\b.*--force"],
  "allowed_roots": ["."],
  "redact": {"enabled": true},
  "shortcuts": {},
  "log": ""
}
```

Exemplo de configuração (`.opencode/opencode.jsonc`):

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "crivonansky": {
        "type": "local",
        "command": ["C:/projetos/cli-crivonansky/.venv/Scripts/python.exe",
                    "C:/projetos/cli-crivonansky/mcp_server.py"],
        "cwd": "C:/projetos/cli-crivonansky",
        "codemode": false
      }
    }
  }
}
```

- Leituras rodam direto; `write` exige `mcp.allow_write` (ou
  `CRIVONANSKY_ALLOW_WRITE=1`); `destructive` exige `mcp.allow_destructive`.
- `denied` e comandos interativos (`/docker shell`, `/dev run watch`, `/llm`)
  nunca executam por configuração de pack.
- O MCP adiciona `--no-clipboard` só em subcomandos que o declaram (ou
  passthrough), então não sobrescreve a área de transferência por engano.
- Variáveis: `CRIVONANSKY_PYTHON`, `CRIVONANSKY_CLI`, `CRIVONANSKY_CWD`,
  `CRIVONANSKY_TIMEOUT`, `CRIVONANSKY_MAX_CHARS`, `CRIVONANSKY_ALLOW_WRITE`,
  `CRIVONANSKY_ALLOW_DESTRUCTIVE`, `CRIVONANSKY_MCP_DEBUG`.
- Teste sem cliente: `python mcp_server.py --selftest`.

---

## Como criar um plugin

### Via comando interno

```bash
/dev plugin --name meu-comando
```

Isso cria `commands/packs/meu_comando/` (`pack.py` + `handlers/main.py`) com o
subcomando `run`. Reinicie a CLI para usar o novo comando.

### Manualmente

Crie um pack em `commands/packs/<nome>/` (`commands/*.py` está congelado para comandos
novos):

```python
# commands/packs/meu_pack/pack.py
from core.packs.args import Option
from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="meu-comando",
    DESCRIPTION="Descreva o que este pack faz",
    SUBS={
        "run": SubCommand(
            "",
            "commands.packs.meu_pack.handlers.main:run",
            options=(Option("exemplo", metavar="valor"),),
        ),
    },
)
```

```python
# commands/packs/meu_pack/handlers/main.py
def run(pack, parsed):
    print("Executando meu-comando")
    return True, {"args": dict(parsed)}
```

### Como funciona

- `core/packs/registry.py` descobre `commands/packs/*/pack.py` e registra **um**
  comando por pack
- Handlers só são importados quando o subcomando é executado
- O handler recebe `(pack, args)` e devolve `(sucesso: bool, dados: dict | None)`
- `pack.parse_args` foi substituído pelo schema do `SubCommand` (`options`/`actions`);
  o handler recebe um `Args` já validado e convertido. `pack.context.registry` dá acesso
  ao registro de comandos

---

## Tecnologias

- [Textual](https://textual.textualize.io/) — Framework TUI
- [Rich](https://rich.readthedocs.io/) — Output estilizado
- [FastAPI](https://fastapi.tiangolo.com/) — API REST
- [uvicorn](https://www.uvicorn.org/) — Servidor ASGI
- [watchdog](https://github.com/gorakhargosh/watchdog) — Watch mode
- `importlib` — Carga dinâmica de plugins

---

## Licença

MIT
