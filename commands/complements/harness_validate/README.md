# harness_validate

Capacidade de `/harness` (`--capability validate`).

Validação: pipelines test:run, verify e lint

## Uso

```text
/harness tasks --capability validate
/harness prompt --capability validate
/harness run <tarefa> [--chave valor ...] [--yes] [--dry-run]
/harness exec --capability validate --clip | --file F | --stdin [--yes] [--dry-run]
```

## Tarefas

- `test:run`
- `verify`
- `lint`

Tarefas de core dispon?veis em qualquer comando: `env:check`, `prompt`.

## Pol?tica

Blocos vindos do LLM n?o executam: (nenhuma).

`plugins.validate.enabled=false` (ou `plugins.harness.capabilities.validate.enabled=false`)
desabilita a capacidade. O workspace, venv e `harness.yaml` s?o compartilhados pelo
`/harness`.
