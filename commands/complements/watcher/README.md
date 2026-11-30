# Watcher (`/watcher`)

Observador genérico de eventos que executa comandos do CLI a partir de blocos
`crivonansky`. A entrega inicial cobre **clipboard** e **pasta**; o núcleo
(`commands/complements/watcher_core/`) separa fontes, regras, política e loop
para permitir novas origens depois.

## Uso

```text
/watcher list [--check]

/watcher clip   start|stop|status
                [--name clip] [--interval-ms N] [--max-commands N]
                [--max-cycles N] [--foreground] [--dry-run]
                [--timeout N] [--tail N]

/watcher folder start|stop|status
                [--name <id>] [--path <dir>] [--include a,b] [--exclude a,b]
                [--settle-ms N] [--interval-ms N] [--include-existing]
                [--command "<linha>"] [--max-cycles N] [--foreground] [--dry-run]
                [--timeout N] [--tail N]

/watcher run    (--text "..." | --file <caminho> | --clipboard)
                [--dry-run] [--max-commands N]
```

`start` sobe um processo destacado por padrão. `--foreground` roda no processo
atual e publica os eventos no `RichLog` da TUI (ou em `stderr` no terminal).
`stop` sem `--name` encerra todas as instâncias; `status` sem `--name` lista
todas.

## Blocos

````text
```crivonansky
# comentário
/docker env list
/mapper run code:search --pattern=alugar
```
````

- uma linha por comando; a linha precisa começar com `/`;
- sem shell, pipes, `&&` ou expansão de variáveis;
- blocos `crivonansky-result` são ignorados (evita executar a própria saída);
- o formato YAML antigo (`harness: 1` / `task: ...`) não é aceito.

## Configuração

Seção `watcher` do `crivonansky.json`, com dados da máquina no overlay
`crivonansky.local.json`:

```json
"watcher": {
  "default": "clip",
  "workspace": "commands/complements/watcher/workspace",
  "allow_write": false,
  "allow_destructive": false,
  "allow_commands": [],
  "redact": true,
  "timeout": 120,
  "max_chars": 20000,
  "deny_patterns": [],
  "sources": {
    "clip": {"type": "clipboard", "interval_ms": 700},
    "downloads": {
      "type": "folder",
      "path": "~/Downloads",
      "include": ["*.md", "*.txt"],
      "exclude": ["*.part", "*.crdownload", "*.tmp"],
      "settle_ms": 1200,
      "rules": [
        {"match": "*.md", "action": "blocks"},
        {"match": "*.patch", "action": "command",
         "command": "/dev git --root-dir . --command \"git apply {file_q}\""}
      ]
    }
  }
}
```

Regras da pasta: a primeira que casar vence; sem regra, `blocks`. Ações:
`blocks` (procura blocos no arquivo), `command` (executa o comando) e `ignore`.
Placeholders: `{file}`, `{name}`, `{dir}`, `{stem}`, `{ext}`, `{mtime}` e
`{file_q}`/`{dir_q}` para embutir em um token maior. O arquivo nunca é
movido/apagado.

## Política

A classificação é a mesma do MCP (`core.mcp.policy`):

| Intent | Comportamento |
|---|---|
| `read` | executa |
| `write` | exige `watcher.allow_write=true` |
| `destructive` | exige `watcher.allow_write` **e** `watcher.allow_destructive` |
| `denied` | nunca executa |

`--yes` é removido do bloco e só injetado quando a política autoriza; os filhos
recebem `CRIVONANSKY_NO_CLIPBOARD=1` para não sobrescrever o clipboard
observado. `/docker shell`, `/dev run watch`, `/llm`, `/desktop` e o próprio
`/watcher` nunca executam em blocos.

## Workspace

`commands/complements/watcher/workspace/` (gitignored) guarda:

- `runs/<instancia>.{log,err.log,jsonl,pid,stop}`;
- `state/<instancia>.json` (contadores e último evento);
- `state/<instancia>-seen.json` (arquivos já processados);
- `state/<instancia>.spec.json` (retrato da instância durante a execução).

Os logs são rotacionados em 5 MB e passam por redact quando `watcher.redact=true`.

## Testes

```bash
python -m pytest tests/test_watcher_core.py tests/test_watcher_executor.py \
  tests/test_watcher_loop.py tests/test_packs_watcher.py -q
```
