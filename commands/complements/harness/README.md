# Harness — pack de mapeamento de código e banco

Ponto de entrada único do mapeamento de um sistema legado (PHP/MySQL/JS). Recebe blocos
`crivonansky` (colados do LLM), executa tarefas do catálogo e devolve um bloco
`crivonansky-result` (no terminal e no clipboard).

A troca com o LLM é **manual**: você copia o bloco do chat e cola na TUI; o resultado
volta no clipboard. A execução genérica de comandos fica no MCP nativo (`core/mcp/`).

> **Escopo:** apenas mapeamento de código-fonte e banco. Execução (`shell`/`py`/`docker`),
> patch, monitores, estado, validação, limpeza e RAG **não** pertencem a este pack.
> Use `/docker`, `/dev` e `/dev git`; o RAG terá um plugin `/rag` próprio.

## Estratégia: busca JIT, não ingestão vetorial

Código-fonte **não** é vetorizado. O LLM navega pelo repositório com busca
determinística, guiada por um mapa leve:

```text
code:skeleton  ->  project.json + SKELETON.md (símbolos, tabelas, imports)
code:search    ->  ripgrep no repositório
code:read      ->  leitura fatiada por linha
code:outline   ->  assinaturas + imports de um arquivo
code:symbol    ->  definições (ast-grep) e chamadas (ripgrep)
```

## Perfis de stack

O recorte de arquivos, as linguagens do parser, os imports e o dialeto SQL vêm de um
**perfil de stack** resolvido de `legacy.stack` (padrão `php-mysql`):

| Perfil | Extensões | Linguagens (ast-grep) | Dialeto |
|---|---|---|---|
| `php-mysql` (padrão) | php, js, jsx, ts, tsx, py | php, javascript, typescript, tsx, python | mysql |
| `java-oracle` | java, jsp | java | oracle |
| `dotnet-sqlserver` | cs | csharp | tsql |
| `ruby-postgres` | rb, erb | ruby | postgres |
| `node-postgres` | js, jsx, ts, tsx, mjs, cjs | javascript, typescript, tsx | postgres |
| `custom` | overrides | overrides | overrides |

Overrides na configuração (vencem o perfil):

```yaml
legacy:
  stack: custom
  extensions: [".go", ".tmpl"]
  sql_extensions: [".go"]
  languages: { ".go": "go" }
  db_dialect: postgres
  encoding: cp1252
```

Dialetos com snapshot/consulta **ao vivo**: `mysql`, `postgres`. Os demais usam
`legacy.schema_dump`. Encoding: UTF-8 → `legacy.encoding` → cp1252/latin-1.

Para adicionar uma linguagem: registre extensão/kinds em `profiles.py`
(`EXTENSION_LANGUAGES`, `DEFINITION_KINDS`, `IMPORT_PATTERNS`), o fallback regex em
`astsym.py` e, se for uma stack recorrente, um perfil novo. Linguagem fora da allowlist
**nunca** chega ao ast-grep (ele derruba o processo com linguagem inválida).

## Estrutura

```text
commands/
├── packs/
│   └── harness/                 # única entrada /harness (pack.py + handlers/)
└── complements/
    ├── harness/                 # biblioteca de mapeamento + lifecycle/workspace/fixture
    │   ├── install.ps1          # instalador (venv + config)
    │   ├── requirements.txt     # deps Python do plugin
    │   ├── harness.example.yaml # template da configuração
    │   ├── fixture/exemplo-locadora/  # fixture RotaCar (versionada)
    │   ├── workspace/           # harness.yaml + knowledge/ + runs/ (gitignored)
    │   └── .venv/               # deps do plugin (gitignored)
    └── harness_core/            # contrato, engine, config, runs, formatter,
                                 # commands.py, pack_manifest.py e packs.py
```

O único comando é descoberto por `core.packs.registry.discover()`: o
`commands/packs/harness/pack.py` expõe um `HarnessPackManifest` (subclasse de
`PackManifest`) com `NAME`, `TASKS` e `LOAD_TASKS`. O `run` usa
`SubCommand(passthrough=True)` porque o catálogo de 17 tarefas é dinâmico; lifecycle,
`ask`, `tasks`, `runs` e `prompt` têm schema tipado.

O `install.ps1` cria o venv do plugin, instala `requirements.txt`, instala
`requirements-harness.txt` (raiz) no interpretador do CLI e grava a seção `harness` no
`crivonansky.local.json` com caminhos absolutos. O `harness_core/bootstrap.py` apenas
verifica as dependências (PyYAML, pyperclip, sqlglot) e devolve a dica de `pip`; ele não
altera o `sys.path` do processo.

> **Módulos do plugin não podem ter nome de módulo da stdlib.** O plugin já teve um
> `types.py`, que sombreava o `types` da biblioteca padrão quando a pasta do harness
> entrava no `sys.path` (subprocessos do pip, execução a partir da pasta) e quebrava
> a instalação. O arquivo hoje é `harness_core/task_types.py` e
> `tests/harness/test_package_layout.py` impede a reincidência.

## Instalação

```powershell
python crivonansky.py harness install
python crivonansky.py harness install --check-only
python crivonansky.py harness install --force
```

O instalador é idempotente e retomável: cada etapa que toca o disco tem retry, venv
pela metade é refeito e rodar de novo após uma falha retoma do ponto problemático.

O **core** exige Python **3.10+**. O instalador procura por `-PythonExe`,
`HARNESS_PYTHON`, `py -0p`, `C:\Python3*`, `%LOCALAPPDATA%`, registro e `PATH`
(ignorando o atalho da Microsoft Store).

| Flag | Efeito |
|---|---|
| `--check-only` | Só valida pré-requisitos, caminhos e permissão de escrita |
| `--skip-docker` | Permite instalar em máquina sem Docker |
| `--force` | Regenera a configuração mesmo se já existir |
| `--python CAMINHO` | Força o interpretador usado no venv |

Para reinstalar do zero, remova `.venv/` e rode `/harness install`.

## Operação

| Subcomando | O que faz | Flags |
|---|---|---|
| `start` | Sobe a fixture MySQL/PHP | `--no-docker` |
| `stop` | Para a fixture | `--purge` |
| `prepare` | `start` + coleta + esqueleto | `--full`, `--no-docker` |
| `config` | Mostra caminhos do plugin/workspace/venv, `tools.*` e o perfil efetivo | — |

```text
/harness start                    # fixture MySQL/PHP
/harness start --no-docker        # nada a iniciar
/harness prepare                  # db:snapshot, code:skeleton, db:links
/harness prepare --full           # esqueleto completo
/harness config                   # mostra caminhos usados
```

**`prepare`** para no primeiro erro e informa em qual tarefa parou. A ordem é fixa:
`db:snapshot` → `code:skeleton` → `db:links`. O esqueleto vem **antes** do `db:links`
porque é ele que resolve o símbolo (função/método) de cada ocorrência de SQL.

**`start`** sobe a fixture (`setup.ps1` + healthchecks + usuários MySQL) e define
`HARNESS_DB_USER=rotacar_read` / `HARNESS_DB_PASSWORD=readpass` se não existirem.

## Uso do contrato

```text
/harness run <task> [--chave valor ...] [--yes] [--dry-run]
/harness ask --question "<pergunta>" [--context map,brief,skeleton,db,code]
/harness prompt
/harness tasks
/harness runs [--last N]
/harness hooks install|uninstall|status
/harness run env:check
```

Opção global: `--config CAMINHO` (ou a variável `HARNESS_CONFIG`).

### `run`

Executa uma tarefa do catálogo diretamente. Parâmetros usam `--chave valor` ou
`--chave=valor` (kebab-case na CLI, snake_case no bloco):

```text
/harness run code:search --pattern "UPDATE.*tb_veiculos" --path cadastro
/harness run code:read --file cadastro/veiculo.php --start 10 --end 40
/harness run db:schema --table tb_veiculos
```

Tarefas de leitura rodam sem confirmação. Tarefas de escrita pedem `y/N`; `--yes` pula a
confirmação somente na linha de comando.

### `ask` / `prompt`

`ask` monta um prompt com a pergunta e, conforme `--context`, inclui:

- `brief`: pacote ancorado quando a pergunta cita path/tabela/símbolo;
- `map` (padrão): `workspace/knowledge/skeleton/MAP.md`;
- `skeleton`: `workspace/knowledge/skeleton/SKELETON.md`;
- `db` (padrão): resumo de tabelas/colunas de `schema-catalog.json`;
- `code`: ocorrências do identificador mais provável da pergunta (via `code:search`).

O texto é impresso e copiado para o clipboard. `prompt` monta o prompt de instrução na
execução, a partir do registro de tarefas: catálogo com parâmetros, intent e descrição.
Nada fica fixo no código, então tarefas novas entram no prompt automaticamente. A saída
segue o mesmo pipeline das demais tarefas (bloco `crivonansky-result` impresso e copiado;
`--no-clipboard` desliga a cópia).

### `tasks` / `runs` / `hooks`

- `tasks`: lista `tarefa`, `intent` (`read`/`write`) e descrição.
- `runs --last N`: lista as últimas execuções de `workspace/runs/runs.jsonl`.
- `hooks install|uninstall|status`: instala/remove hooks `post-commit` e `post-merge` no
  repositório legado. O padrão é `code:skeleton` (incremental); ajuste `hooks.tasks`.
- `run env:check`: verifica git, Docker, workspace e `tools.*`. Docker é aviso, não falha:
  o mapeamento funciona sem ele.

## Flags comuns

| Flag | Aplicação | Efeito |
|---|---|---|
| `--config CAMINHO` | qualquer subcomando | Usa outra configuração |
| `--yes` | `run` | Pula confirmação de escrita (não vale para blocos do LLM) |
| `--dry-run` | `run` | Valida tarefa e política, sem executar |
| `--chave valor` | `run` | Parâmetro da tarefa (`--split-map=true` etc.) |
| `--last N` | `runs` | Quantidade listada (padrão 10) |
| `--context ...` | `ask` | Contextos do prompt |
| `--no-docker` | `start`, `prepare` | Não inicia a fixture |
| `--purge` | `stop` | Remove o volume do MySQL |
| `--full` | `prepare`, `code:skeleton` | Reindexação completa |
| `--split-map` / `--map-part-chars N` | `code:skeleton` | Mapa completo em `map/part-NNN.md` + índice |
| `--part N` | `code:skeleton` (`level=part`) | Devolve uma parte do mapa dividido |
| `--no-clipboard` | `run`, `ask`, `prompt` | Não copia a saída para o clipboard (usado pelo MCP) |
| `--force` | `install`, `code:skeleton` | Regenera config / reconstrói índice |
| `--skip-docker` | `install` | Não exige Docker |
| `--check-only` | `install` | Só valida |

## Status e artefatos

| Status | Significado |
|---|---|
| `success` | Tarefa concluída; exit code 0 |
| `failure` | Rodou, mas o resultado foi negativo |
| `error` | Erro de bloco, parâmetro ou do harness |
| `denied` | Barrado pela política ou pelo usuário |
| `timeout` | O prazo expirou; o processo foi encerrado |

Cada execução grava `workspace/runs/<id>/command.yaml`, `result.md` e `full.log`, além
de uma linha em `runs.jsonl`. O clipboard recebe o bloco truncado por
`output.max_chars.clipboard` (padrão 12.000 caracteres).

O workspace de conhecimento:

```text
workspace/knowledge/
├── skeleton/   project.json + SKELETON.md + MAP.md + dirs/ (+ map/ com split_map)
├── db/         schema-catalog.json + tables/*.md
└── links/      code-db-links + fk-inferred + includes + tables/*.md
```

## Tarefas

| Tarefa | Intent | Descrição |
|---|---|---|
| `code:skeleton` | read | Esqueleto em níveis (índice, `level=map`, `level=dir path=`); `split_map` gera o mapa completo em partes + índice; incremental |
| `code:search` | read | Busca textual (ripgrep) no repositório |
| `code:read` | read | Lê um intervalo de linhas |
| `code:outline` | read | Imports + assinaturas de um arquivo |
| `code:symbol` | read | Definições e chamadas de um símbolo |
| `code:brief` | read | Pacote limitado para path/tabela/símbolo/dir, com impacto, budget e omissões |
| `context:pack` | read | Empacota arquivos em Markdown |
| `knowledge:verify` | read | Frescor do mapa/vínculos vs. commit e fontes (`deep`, `fail_on_dirty`, `json`) |
| `audit:removal` | write | Cria ledger de completude para remoção/migração |
| `audit:verify` | read | Reexecuta o ledger e falha se sobrarem referências ativas |
| `graph:stats` | read | Contagens do store SQLite (arquivos, símbolos, operações, FKs) |
| `db:snapshot` | read | Schema do banco (live MySQL/Postgres ou dump do dialeto do perfil) |
| `db:schema` | read | Markdown de uma tabela |
| `db:query` | read | SELECT/SHOW/DESCRIBE/EXPLAIN |
| `db:links` | read | SQL embutido + FKs inferidas + includes/imports + visões `tables/*.md` |
| `env:check` | read | Git, Docker (opcional), workspace e perfil |
| `prompt` | read | Prompt do LLM com o catálogo vivo |

## Donos das tarefas

Há um único pack (`harness`) e duas tarefas de core (`env:check`, `prompt`). O mapa
`tarefa -> dono` fica em `harness_core/packs.py` e é validado por
`tests/harness/test_packs.py`.

Tarefas `write` pedem confirmação. Blocos vindos do LLM nunca aceitam `--yes`; a
confirmação na TUI abre um modal (`y`/`n`) com a prévia da tarefa; no terminal continua
`y/N`.

## Esqueleto em níveis

`code:skeleton` grava em `workspace/knowledge/skeleton/`:

| Arquivo | Conteúdo |
|---|---|
| `project.json` | índice completo (símbolos, tabelas, imports) |
| `SKELETON.md` | repo pequeno: símbolos inline; repo grande: índice (diretórios + tabelas), dentro de 16.000 caracteres |
| `MAP.md` | por diretório, os 5 arquivos mais relevantes |
| `map/part-NNN.md` | mapa completo em partes (com `split_map`), dentro de `map_part_chars` cada |
| `dirs/<dir>.md` | símbolos de cada diretório, lidos sob demanda |

```text
code:skeleton                              # gera tudo (incremental)
code:skeleton --level map                  # devolve o MAP.md (ou o índice das partes)
code:skeleton --level dir --path cadastro  # símbolos de cadastro/ (e subpastas)
code:skeleton --split-map=true --map-part-chars=24000
code:skeleton --level part --part 2        # uma parte do mapa
code:skeleton --exclude "relatorios,*_old.php"
```

**Mapa completo em partes.** Com `split_map=true` (ou `skeleton.map_split: true`) o
`MAP.md` deixa de listar só os 5 arquivos mais relevantes por diretório: ele traz todos
os arquivos e, se passar de `map_part_chars` (padrão 24.000), é gravado como
`map/part-001.md`, `map/part-002.md`… e o `MAP.md` vira um índice. O LLM lê só a parte
necessária com `code:skeleton level=part part=<N>`.

Exclusões permanentes em `legacy.exclude` (globs de diretório, caminho ou nome); valem
para `code:skeleton` e `db:links`. Toda saída cortada traz `[truncado: N … — dica]`.

**PHP com HTML misto.** O `code:skeleton` mascara os trechos HTML antes de parsear PHP
(`<?php … ?>`), preservando as linhas. Assim símbolos e SQL que vêm depois de `<script>`,
comentários HTML ou blocos de template não são mais perdidos.

## SQL embutido (`db:links`)

Cada ocorrência vira um vínculo com arquivo, linha, `table`, `operation`
(`read`/`write`), `statement_kind`, `confidence` (`parsed`/`heuristic`) e o `symbol` que
contém a linha (resolvido pelo esqueleto). Regras de resolução relevantes:

- **Schema qualificado.** Aceita literal (`schema_a.tb_config`) e interpolado pelo PHP
  (`{$this->db}.tb_ordens`, `$this->db.tb_itens`, `$base.tb_x`). Antes do parse o
  qualificador é trocado por um identificador sentinela e, depois, devolvido no vínculo
  como `schema` (nome literal) ou `schema_ref` (expressão PHP, ex. `$this->db`).
- **Propriedades de classe.** `private $tabela = 'tb_ordens';` resolve
  `{$this->tabela}`; prefixo também vale (`private $prefixo = 'tb_';` +
  `{$this->prefixo}log` → `tb_log`). Propriedade reatribuída em runtime
  (`$this->db = $_SESSION['db']`) fica ambígua e nada é inventado.
- **Concatenação.** Heredoc/nowdoc e concatenações com literal são analisadas; uma
  concatenação só de variáveis (`"{$a}.{$b}"`) não é SQL e não bloqueia a string que a
  contém.
- **Esqueleto.** O `code:skeleton` usa a mesma regra: o `project.json` lista a tabela
  **sem** o qualificador.

O Markdown mostra o qualificador como ``[schema: `schema_a`]``. `db:links` precisa ser
reexecutado para preencher `schema`/`schema_ref` em mapas antigos.

## Frescor do mapa

`code:skeleton` e `db:links` gravam `workspace/knowledge/manifest.json` com commit,
branch, dirty state, hash dos artefatos e das fontes. `knowledge:verify` compara o
manifesto com o estado atual:

```text
code:skeleton                          # atualiza o manifesto
run knowledge:verify                   # fresh | stale | dirty | unknown
run knowledge:verify --deep            # recalcula hash das fontes
run knowledge:verify --fail_on_dirty   # falha se o worktree estiver sujo
run knowledge:verify --json            # saída estruturada
```

- `fresh`: commit, fontes e artefatos batem.
- `stale`: commit/arquivo/artefato mudou; rode `code:skeleton` (e `db:links`).
- `dirty`: mesmo commit, worktree sujo; o mapa pode estar desatualizado.
- `unknown`: sem manifesto ou sem git.

`env:check` mostra o frescor e `ask` prefixa um aviso quando o mapa está `stale`/`dirty`.

## Store SQLite

Além do manifesto, `code:skeleton` e `db:links` alimentam
`workspace/knowledge/graph.sqlite` (`graph.path`):

| Tabela | Conteúdo |
|---|---|
| `files` / `symbols` / `imports` | arquivos, símbolos e imports do esqueleto |
| `tables` / `table_ops` | tabelas e operações SQL (read/write, arquivo, linha, símbolo) |
| `fk_inferred` / `includes` | FKs inferidas e `include`/`require`/`import` |
| `index_cache` | hash + versão do parser por arquivo (reuso incremental) |

O store é consultável por `graphdb.impact_by_table`, `impact_by_symbol` e
`files_by_surface`; o `code:brief` usa essas consultas. `harness config` mostra
`graph` e `graph_exists`.

## Brief ancorado (`code:brief`)

```text
code:brief --table tb_alugueis
code:brief --path codigo-fonte/aluguel/devolver.php
code:brief --symbol salvar_veiculo
code:brief --dir cadastro --mode planning --budget 4000
code:brief --changed --json
```

O pacote (`harness.brief.v1`) traz frescor, âncora resolvida, arquivos para ler
primeiro, impacto (tabelas/escritas/leituras/FKs), achados, omissões e o próximo comando.
O budget (padrão 6.000 tokens, teto 12.000) corta a lista e registra o que ficou de fora.

**Um item por arquivo.** "Ler primeiro" mostra cada arquivo uma única vez, com o trecho
de maior prioridade (escritas antes de leituras). As demais ocorrências ficam em `also`
e o render resume na própria linha, até `ALSO_MAX` (10) trechos; o excedente vira
`also_omitted`.

## Auditoria de remoção

```text
run audit:removal --target tb_veiculos --yes
run audit:verify --fail_on_leftovers
run audit:verify --ledger caminho/ledger.json --json
```

O ledger (`harness.audit-ledger.v1`) cobre oito classes: `schema-object`,
`embedded-sql`, `include-entrypoint`, `php-reference`, `config-deploy`, `docs`,
`tests` e `unknown-hit`. `audit:removal` grava em `workspace/knowledge/audits/`
(`audit.ledgers_path`); `audit:verify` reexecuta as buscas e falha fechado com
`--fail_on_leftovers` enquanto houver referência ativa ou desconhecida.

## Integração com o OpenCode (MCP)

O MCP é **nativo do CLI** (`core/mcp/`), não do pack: expõe todos os comandos por
`crivonansky_commands`, `crivonansky_help` e `crivonansky_execute`, com restrições
globais na seção `mcp`. O `mcp_server.py` na raiz é só a fachada. Para uma chamada de
mapeamento:

```jsonc
// crivonansky_execute
{ "command": "/harness run code:brief --table=tb_veiculos --json" }
```

O MCP adiciona `--no-clipboard` quando o subcomando aceita, então não sobrescreve a área
de transferência. Detalhes em `README.md` (seção MCP).

## Privacidade (`policy.redact`)

Antes de ir para o clipboard/stdout (`ask`, `context:pack` e saída do MCP), o harness
mascara CPF/CNPJ (com dígitos verificadores), e-mail, telefone e segredos (`senha`,
`token`, `mysql_connect(..., 'senha')`, `.env`, chaves privadas). Em `db:query`, colunas
listadas em `policy.redact.columns` saem como `[MASCARADO]` (se não for possível
identificar a coluna, a consulta é negada). O resumo informa `[redact: cpf=2, …]`; o log
bruto só é guardado com `policy.redact.keep_raw_log: true`. A implementação canônica é
`core/security/redact.py`.

## Progresso das tarefas longas

`db:links`, `code:skeleton` e `install` publicam o andamento em tempo real:

- **TUI:** as linhas aparecem no painel de saída enquanto a tarefa roda;
- **CLI:** as linhas vão para o `stderr` quando ele é um terminal;
- **log:** sempre gravado em `<run_dir>/progress.log` (ou
  `workspace/install.log`/`workspace/prepare.log`).

`HARNESS_PROGRESS` controla o canal: `auto` (padrão), `log`, `stderr` ou `off`.
O `db:links` parseia cada SQL uma única vez (memoizado) e ignora bundles
`*.min.js`/`*.bundle.js`/`*.pack.js`. Para limitar o custo em arquivos gigantes, use
`--max_file_mb N`.

## Configuração

Gerada pelo `install.ps1` como a seção **`harness`** do `crivonansky.local.json`
(overlay local da config única; o `crivonansky.json` versionado pode trazer defaults).
O template (`harness.example.yaml`) usa caminhos relativos ao plugin; o instalador troca
o marcador `{{PLUGIN_ROOT}}` pelo caminho absoluto e converte o YAML em JSON.
Precedência: `--config` → `HARNESS_CONFIG` → seção `harness` do `crivonansky.json` →
`workspace/harness.yaml` legado.

Campos relevantes:

| Campo | Usado por | Observação |
|---|---|---|
| `legacy.stack` | `code:*`, `db:*` | Perfil de stack: `php-mysql` (padrão), `java-oracle`, `dotnet-sqlserver`, `ruby-postgres`, `node-postgres`, `custom` |
| `legacy.encoding` | leitura de fontes | `utf-8` (padrão); legado Windows: `cp1252`/`latin-1` |
| `legacy.extensions` | `code:skeleton`, `db:links` | Sobrepõe as extensões do perfil |
| `legacy.languages` | `code:skeleton`, `code:outline` | Extensão → linguagem do ast-grep (ex.: `".phtml": "php"`) |
| `legacy.db_dialect` | `db:snapshot`, `db:links` | Sobrepõe o dialeto do perfil |
| `legacy.repo_path` | `code:*`, `db:links`, hooks | Repositório legado |
| `legacy.exclude` / `skeleton.exclude` | `code:skeleton`, `db:links` | Globs excluídos da varredura |
| `skeleton.max_symbols` / `recent_days` | `code:skeleton` | Símbolos por arquivo no SKELETON.md; janela de commits do ranking |
| `skeleton.map_split` / `map_part_chars` | `code:skeleton` | Mapa completo em `map/part-NNN.md` + índice |
| `graph.path` / `graph.parser_version` | `code:skeleton`, `db:links` | Store SQLite e versão do parser |
| `brief.default_budget` / `max_budget` / `max_paths` / `max_tables` | `code:brief` | Orçamento em tokens e caps do pacote |
| `audit.ledgers_path` | `audit:removal` | Pasta dos ledgers |
| `output.ask_context` / `ask_budget` / `token_chars` | `ask` | Contextos padrão (`map,db`), orçamento e caracteres por token |
| `policy.redact.*` | `ask`, `context:pack`, MCP | `enabled`, `patterns`, `columns`, `secrets`, `apply_to`, `keep_raw_log` |
| `legacy.app_container` | `db:snapshot` (live) | Contêiner da aplicação |
| `legacy.db_container` | `db:snapshot` live, `db:query` | Contêiner MySQL |
| `legacy.db_name` | `db:snapshot`, `db:query` | Banco consultado |
| `legacy.schema_dump` | `db:snapshot` fallback | Estrutura sem dados |
| `tools.rg` | `code:search`, `code:symbol` | Padrão: `rg` do PATH |
| `policy.allowed_roots` | leitura/escrita | Inclua repo e workspace |

## Adicionar um projeto real

A fixture `exemplo-locadora` é só referência. Para usar o harness com um projeto real,
aponte a configuração para ele. Durante a coleta, o harness **não escreve** no
repositório legado.

```yaml
harness_version: 1
workspace: C:/projetos/harness-configs/meu-legado/workspace

legacy:
  stack: php-mysql
  encoding: utf-8
  repo_path: C:/projetos/meu-legado
  app_container: meu_php
  db_container: meu_mysql
  db_name: meu_banco
  db_user_env: HARNESS_DB_USER
  db_password_env: HARNESS_DB_PASSWORD
  schema_dump: C:/projetos/meu-legado/banco/dump-estrutura.sql

tools:
  python: C:/projetos/cli-crivonansky/commands/complements/harness/.venv/Scripts/python.exe
  rg: rg

policy:
  allowed_roots:
    - C:/projetos/meu-legado
    - C:/projetos/harness-configs/meu-legado/workspace
```

### Coleta e indexação

```powershell
python crivonansky.py harness run db:snapshot      # live ou fallback do dump
python crivonansky.py harness run code:skeleton    # mapa do código (segundos)
python crivonansky.py harness run db:links         # SQL embutido + FKs + includes
```

### Validação

```powershell
python crivonansky.py harness run env:check
python crivonansky.py harness run code:search --pattern "tb_clientes" --max_results 5
python crivonansky.py harness run db:schema --table tb_clientes
python crivonansky.py harness run code:symbol --name salvar_cliente --kind ref
```

Confira `workspace/knowledge/{skeleton,db,links}` e se `SKELETON.md` cita as tabelas e
os diretórios do seu projeto.

### Checklist

- [ ] `repo_path` existe e aponta para o projeto;
- [ ] `HARNESS_DB_USER`/`HARNESS_DB_PASSWORD` definidos (para `db:*` ao vivo);
- [ ] `schema_dump` contém só estrutura;
- [ ] `allowed_roots` inclui repo e workspace;
- [ ] `rg` no PATH (ou `tools.rg` configurado);
- [ ] `env:check`, `db:snapshot`, `code:skeleton` e `db:links` concluíram;
- [ ] `ask` com `--context skeleton,db` devolve conteúdo do projeto.

## Testes

```powershell
# de dentro de cli-crivonansky
.\.venv\Scripts\python.exe -m pytest tests/harness -q
```

## Troubleshooting

| Sintoma | Causa provável | Ação |
|---|---|---|
| `Python 3.10+ (nao encontrado)` com Python instalado | `python` do `PATH` é o atalho da Store | `harness install --python C:\caminho\python.exe` ou `HARNESS_PYTHON` |
| `code:search` retorna `ripgrep (rg) não encontrado` | `rg` fora do PATH | instale o ripgrep ou aponte `tools.rg` |
| `code:symbol` sem definições | esqueleto ausente/desatualizado | rode `harness run code:skeleton` |
| `db:links` sem o campo `symbol` | esqueleto não gerado | rode `code:skeleton` antes de `db:links` |
| `docker exec ... container not found` | MySQL não está no ar | `harness start` |
| `db:snapshot` cai no modo dump | Docker/contêiner indisponível | `harness start` ou use `--source dump` |
