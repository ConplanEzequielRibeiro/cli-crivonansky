# harness_exec

Capacidade de `/harness` (`--capability exec`).

Execução: shell, Python, Docker, git e logs

## Uso

```text
/harness tasks --capability exec
/harness prompt --capability exec
/harness run <tarefa> [--chave valor ...] [--yes] [--dry-run]
/harness exec --capability exec --clip | --file F | --stdin [--yes] [--dry-run]
```

## Tarefas

- `shell:run`
- `py:run`
- `docker:exec`
- `logs:tail`
- `git:run`

Tarefas de core dispon?veis em qualquer comando: `env:check`, `prompt`.

## Pol?tica

Blocos vindos do LLM n?o executam: `shell:run`, `py:run`, `docker:exec`, `git:run`.

`plugins.exec.enabled=false` (ou `plugins.harness.capabilities.exec.enabled=false`)
desabilita a capacidade. O workspace, venv e `harness.yaml` s?o compartilhados pelo
`/harness`.
