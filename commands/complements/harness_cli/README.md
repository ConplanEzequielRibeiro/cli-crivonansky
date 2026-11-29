# harness_cli

Capacidade de `/harness` (`--capability cli`).

CLI: executa comandos do Crivonansky com política, confirmação e redact

## Uso

```text
/harness tasks --capability cli
/harness prompt --capability cli
/harness run <tarefa> [--chave valor ...] [--yes] [--dry-run]
/harness exec --capability cli --clip | --file F | --stdin [--yes] [--dry-run]
```

Atalhos:
`/harness cli-list [--filter <texto>]`

## Tarefas

- `cli:run`
- `cli:list`

Tarefas de core dispon?veis em qualquer comando: `env:check`, `prompt`.

## Pol?tica

Blocos vindos do LLM n?o executam: (nenhuma).

`plugins.cli.enabled=false` (ou `plugins.harness.capabilities.cli.enabled=false`)
desabilita a capacidade. O workspace, venv e `harness.yaml` s?o compartilhados pelo
`/harness`.
