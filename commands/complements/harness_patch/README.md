# harness_patch

Capacidade de `/harness` (`--capability patch`).

Patch: aplicação de diff preservando encoding/CRLF/BOM

## Uso

```text
/harness tasks --capability patch
/harness prompt --capability patch
/harness run <tarefa> [--chave valor ...] [--yes] [--dry-run]
/harness exec --capability patch --clip | --file F | --stdin [--yes] [--dry-run]
```

Atalhos:
`/harness patch-apply [--diff <arquivo>] [--config <caminho>]`

## Tarefas

- `patch:apply`

Tarefas de core dispon?veis em qualquer comando: `env:check`, `prompt`.

## Pol?tica

Blocos vindos do LLM n?o executam: `patch:apply`.

`plugins.patch.enabled=false` (ou `plugins.harness.capabilities.patch.enabled=false`)
desabilita a capacidade. O workspace, venv e `harness.yaml` s?o compartilhados pelo
`/harness`.
