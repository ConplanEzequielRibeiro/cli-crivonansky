# Migração local (Conplan)

Esta árvore é a versão atual do Crivonansky + configuração do legado da empresa.
Arquivos locais: `crivonansky.local.json`, `runfile.local.py`, `commands/packs/sgg/` (pack privado `/sgg`).

## Pendências manuais (Windows)

1. `crivonansky.local.json` > `mapper.legacy.db_name`: preencher o nome do banco.
2. `crivonansky.local.json` > `desktop.metrics_file`: apontar o arquivo de métricas (hoje vazio).
3. `runfile.local.py`: definir `SGG_ROOT_CONTAINER` (usado por `sgg_lint`).
4. Copiar `VirtualDesktop11.exe` para `commands/packs/desktop/bin/` e o `tasks.json` do desktop.
5. Variáveis de ambiente `MAPPER_DB_USER` e `MAPPER_DB_PASSWORD`.
6. `/mapper install` e depois `/mapper prepare --full`.
7. `pip install pymupdf4llm` se usar `/sgg pdf-to-md`.
8. Revisar os placeholders do workspace `work` em `desktop.workspaces`.
9. Adicionar ao `.git/info/exclude`: `commands/packs/sgg/`, `crivonansky.local.json`, `runfile.local.py`.
10. Partes só validadas fora do Windows: `/desktop`, clipboard do watcher, 7-Zip do `/sgg make-zip`.

## Observações
- `/mapper config` ignorava o overlay local; corrigido em `commands/complements/mapper/ops.py`.
- `watcher.allow_commands` são globs sobre a linha inteira e valem para todas as fontes.
- Falhas de teste restantes (9) são só de plataforma (win32/cpp).
