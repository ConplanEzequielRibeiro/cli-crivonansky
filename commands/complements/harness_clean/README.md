# harness_clean

Capacidade de `/harness` (`--capability clean`).

Limpeza: artefatos regeráveis e execuções antigas

## Uso

```text
/harness tasks --capability clean
/harness prompt --capability clean
/harness run <tarefa> [--chave valor ...] [--yes] [--dry-run]
/harness exec --capability clean --clip | --file F | --stdin [--yes] [--dry-run]
```

Atalhos:
`/harness clean-artifacts [--scope <tipo>] [--dry-run]`
`/harness clean-runs [--days <N>] [--keep <N>] [--dry-run]`

## Tarefas

- `clean:artifacts`
- `clean:runs`

Tarefas de core dispon?veis em qualquer comando: `env:check`, `prompt`.

## Pol?tica

Blocos vindos do LLM n?o executam: `clean:artifacts`, `clean:runs`.

`plugins.clean.enabled=false` (ou `plugins.harness.capabilities.clean.enabled=false`)
desabilita a capacidade. O workspace, venv e `harness.yaml` s?o compartilhados pelo
`/harness`.
