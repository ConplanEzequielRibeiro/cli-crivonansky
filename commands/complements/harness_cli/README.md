# Pack `harness_cli` (`/harness-cli`)

Executa comandos da CLI do Crivonansky por bloco `crivonansky`, pelo pipeline do harness
(política, confirmação `y/N`, redact, truncamento, `runs/`).

| Tarefa | Intent | Parâmetros |
|---|---|---|
| `cli:run` | write (ou read, conforme o comando) | `command`; opcionais `timeout`, `allow_destructive` |
| `cli:list` | read | opcional `filter` |

```text
/harness-cli list
/harness-cli run cli:run --command "/help"
```

## Arquivos

- `pack.py`: manifesto (tarefas, atalhos, `DEFAULT_LLM_DENIED`, `prompt_extra`).
- `classify.py`: classificação `read|write|destructive|denied` (bloqueio fixo, `cli.commands`, padrões embutidos, `cli.default_intent`).
- `tasks/cli.py`: `cli:run` e `cli:list`.

Regra: `/harness` e `/harness-*` nunca rodam por `cli:run`. Comandos privados são
classificados só no `harness.yaml`. Documentação completa em
`commands/complements/harness/README.md`, seção "Comandos da CLI (`cli:run`)".
