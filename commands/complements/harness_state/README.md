# harness_state

Capacidade de `/harness` (`--capability state`).

Estado: continuidade de tarefa entre conversas

## Uso

```text
/harness tasks --capability state
/harness prompt --capability state
/harness run <tarefa> [--chave valor ...] [--yes] [--dry-run]
/harness exec --capability state --clip | --file F | --stdin [--yes] [--dry-run]
```

Atalhos:
`/harness state-save [--content <bloco> | --file <caminho> | --clip]`
`/harness state-load [<nome> | --last]`
`/harness state-list`

## Tarefas

- `state:save`
- `state:load`
- `state:list`

Tarefas de core dispon?veis em qualquer comando: `env:check`, `prompt`.

## Pol?tica

Blocos vindos do LLM n?o executam: (nenhuma).

`plugins.state.enabled=false` (ou `plugins.harness.capabilities.state.enabled=false`)
desabilita a capacidade. O workspace, venv e `harness.yaml` s?o compartilhados pelo
`/harness`.
