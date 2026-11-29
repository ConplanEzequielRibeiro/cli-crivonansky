# harness_watch

Capacidade de `/harness` (`--capability watch`).

Monitores: clipboard e pasta de downloads

## Uso

```text
/harness tasks --capability watch
/harness prompt --capability watch
/harness run <tarefa> [--chave valor ...] [--yes] [--dry-run]
/harness exec --capability watch --clip | --file F | --stdin [--yes] [--dry-run]
```

Atalhos:
`/harness watch-clip [--interval-ms <N>] [--stop]`
`/harness watch-downloads [--path <pasta>] [--stop]`

## Tarefas

- `watch:clip`
- `watch:downloads`

Tarefas de core dispon?veis em qualquer comando: `env:check`, `prompt`.

## Pol?tica

Blocos vindos do LLM n?o executam: `watch:clip`, `watch:downloads`.

`plugins.watch.enabled=false` (ou `plugins.harness.capabilities.watch.enabled=false`)
desabilita a capacidade. O workspace, venv e `harness.yaml` s?o compartilhados pelo
`/harness`.
