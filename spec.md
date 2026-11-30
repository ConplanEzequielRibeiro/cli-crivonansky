# 🧾 Spec — Framework de CLI Extensível com TUI

## 📌 Identificação

**Título:** [CLI] — Framework extensível com suporte a plugins dinâmicos e interface TUI

**Tipo:**
- ( ) Bug
- ( ) Melhoria
- (x) Nova funcionalidade
- ( ) Técnico / Débito técnico

**Prioridade:**
- ( ) Baixa
- ( ) Média
- (x) Alta
- ( ) Crítica

---

## 🧭 Visão Geral

### Objetivo
Criar um framework de CLI em Python com as seguintes capacidades:

- Execução interativa via prompt
- Suporte a comandos modulares
- Carregamento dinâmico de plugins
- Injeção de dependências via contexto
- Interface semi-gráfica (TUI) baseada em Textual

> **Estado atual (pós-packs):** todos os comandos de domínio são *packs* (`/docker`,
> `/db`, `/web`, `/dev`, `/llm`, `/desktop`, `/mapper` e `/rag`) descobertos em
> `commands/packs/*/pack.py`; em `commands/*.py` sobrou apenas `/help`. Detalhes em
> [`docs/plano-packs.md`](docs/plano-packs.md),
> [`docs/plano-mapper.md`](docs/plano-mapper.md) e
> [`docs/plano-rag.md`](docs/plano-rag.md).

### Motivação

- Facilitar criação de ferramentas CLI reutilizáveis
- Reduzir acoplamento entre comandos
- Permitir crescimento incremental do sistema
- Melhorar experiência de uso com interface rica

### Impacto

- Desenvolvedores que criarão novos comandos
- Usuários finais que utilizarão a CLI

---

## 🎯 Resultado Esperado

O sistema deve:

- Permitir execução de comandos via interface TUI
- Carregar automaticamente novos comandos (plugins)
- Exibir saída estruturada com quebra automática de linha e scroll vertical (RichLog)
- Suportar passagem de argumentos aos comandos
- Permitir fácil extensão sem alterar o core

---

## 🏗️ Escopo

### ✅ Dentro do escopo

- Estrutura modular do CLI
- Parser de comandos e argumentos
- Registry de comandos
- Loader dinâmico (plugins)
- Contexto de execução (injeção de dependência)
- Executor de comandos
- Interface TUI com Textual
- Comandos base (/help, task hello)

### ❌ Fora do escopo

- Persistência em banco de dados
- Autenticação/autorização
- Distribuição via pip (fase futura)

### 📁 Estrutura de Diretórios

```
crivonansky/
├── core/              # Núcleo do framework
│   ├── command.py     # Classe base abstrata
│   ├── registry.py    # Registro de comandos
│   ├── context.py     # Injeção de dependências
│   ├── parser.py      # Parsing de entrada
│   ├── executor.py    # Orquestração
│   ├── loader.py      # Carga dinâmica (plugins + packs)
│   ├── packs/         # Infra dos packs (manifest, dispatch, registry, config, helpers)
│   └── bootstrap.py   # build_executor() — wiring comum (TUI/API)
├── commands/          # /help (único comando solto)
│   ├── packs/         # Um comando por domínio (docker, db, web, dev, llm, desktop, mapper, rag)
│   └── complements/   # Dependências internas dos comandos (mapper{,_core}, rag_core, ...)
├── crivonansky.json   # Estrutura da config (versionada)
├── crivonansky.local.json # Dados da máquina (gitignored)
├── api_server.py      # API REST (FastAPI)
└── crivonansky.py     # Entry point
```

---

## 🧠 Premissas Técnicas

- Linguagem: Python 3.10+
- Framework TUI: textual
- Output estilizado: rich
- Estrutura baseada em pacotes Python

---

## 🗄️ Dados e Persistência

### Estruturas envolvidas

- Não há persistência obrigatória nesta fase

---

## 🖥️ Front-end / UX

### Interface

- Input de comandos no rodapé
- Área de saída com quebra automática de linha e scroll vertical (RichLog), com reflow ao redimensionar
- Arte em caracteres do boneco com cigarro escorado no nome estilizado, exibida como texto inicial no painel de saída (versão compacta abaixo de 60 colunas)
- Exibição de comandos executados
- Feedback visual com cores

### Comportamento

- Cada comando executado deve aparecer no log
- Resposta deve ser exibida abaixo do comando

### Atalhos de Teclado

| Tecla | Ação |
|---|---|
| `Enter` | Executa comando ou seleciona item do dropdown |
| `↑` / `↓` | Navega dropdown / histórico de comandos |
| `Escape` | Fecha dropdown |
| `/` | Abre dropdown de comandos disponíveis |

### Esquema de Cores

| Contexto | Cor |
|---|---|
| Comando digitado | `cyan` |
| Erro | `red` |
| Sucesso | `green` |
| Informação | `yellow` |

---

## 💾 Back-end

### Fluxo

1. Usuário digita comando
2. Parser divide comando e argumentos
3. Executor resolve comando via registry
4. Command.execute(args) é chamado e retorna `(sucesso: bool, dados: dict | None)`
5. Output é capturado e exibido na TUI
6. O sinal e os dados ficam disponíveis em `executor.last_result`

---

## 🌐 API REST (`api_server.py`)

A API REST expõe a execução de comandos da CLI via HTTP, usando o mesmo parser (`shlex`) e executor da TUI.

### Endpoints

| Endpoint | Descrição |
|---|---|
| `GET /health` | Health check — `{"status":"ok"}` |
| `GET /commands` | Lista comandos registrados (`name`, `description`) |
| `GET /commands/{name}` | Detalhe + ajuda do comando (aceita com ou sem `/` inicial) |
| `POST /execute` | Executa uma linha de comando |

### Contrato de `POST /execute`

Requisição:

```json
{"command": "/docker env start --env dev", "timeout": 30}
```

- `command` (obrigatório) — linha de comando como digitada na TUI.
- `timeout` (opcional) — segundos; para comandos bloqueantes (`/dev run --task default --watch`, `/web capture`).

Resposta: `{success, output, data, error}`.

| Campo | Tipo | Descrição |
|---|---|---|
| `success` | `bool` | Resultado do comando (`(sucesso, dados)` retornado por `execute`) |
| `output` | `str` | stdout capturado via `io.StringIO` (com markup Rich) |
| `data` | `dict \| null` | Dados adicionais retornados pelo comando |
| `error` | `str \| null` | Mensagem de falha, quando houver |

Status codes: **200** executou (com `success` conforme o resultado), **400** comando vazio, **404** comando inexistente, **408** timeout excedido.

### Isolamento de estado

Cada requisição cria um executor **novo** via `core/bootstrap.py:build_executor()` — evita races em `executor.last_result` e em estado mutável das instâncias de comando entre requisições concorrentes. `importlib` mantém os módulos em cache, tornando o custo de recarga baixo.

---

## ⚙️ Regras de Negócio

- Se comando não existir → exibir erro
- Se comando válido → executar e exibir resultado
- Se entrada vazia → ignorar
- Plugins devem herdar de Command
- Comandos devem ser carregados automaticamente

---

## 📐 Contratos e Interfaces

### Command (Classe Base)

| Método / Atributo | Assinatura | Obrigatório | Descrição |
|---|---|---|---|
| `execute` | `execute(self, args: list[str]) -> tuple[bool, dict \| None]` | Sim | Executa o comando. Saída via `print()` e retorno padronizado `(sucesso, dados)` |
| `parse_args` | `parse_args(self, args: list[str]) -> dict` | Não | Utilitário nativo para parsing de `--flag valor` |
| `get_usage` | `get_usage(self) -> str` | Não | Retorna texto de ajuda do comando |
| `help_text` | `help_text: str` | Não | Atributo de classe com sintaxe de uso. Usado por `get_usage()` |

**Contrato de retorno do `execute`:** todo comando deve retornar uma tupla `(sucesso: bool, dados: dict | None)`.
- `sucesso=True` indica êxito; `sucesso=False` indica falha.
- `dados` é um dicionário opcional definido pelo desenvolvedor com informações adicionais (ex.: `{"file": ...}`, `{"count": ...}`).
- O `CommandExecutor` captura esse retorno em `executor.last_result` (inicializado como `(True, None)`) e continua devolvendo a string do stdout para a TUI. Em caso de exceção, o executor retorna uma mensagem `[red]...[/red]` e marca `last_result` como falha.

**Comportamento padrão de `--help`:** O executor intercepta `--help` ou `-h` nos argumentos antes de chamar `execute()` e exibe o texto retornado por `get_usage()`. Plugins podem sobrescrever `help_text` para personalizar a ajuda.

### CLIContext

| Propriedade | Tipo | Descrição |
|---|---|---|
| `registry` | `CommandRegistry` | Acesso ao registro de comandos |

### CommandRegistry

| Método | Assinatura | Descrição |
|---|---|---|
| `register` | `register(name: str, command: Command)` | Registra um comando |
| `get` | `get(name: str) -> Command \| None` | Busca por nome |
| `all` | `all() -> dict[str, Command]` | Retorna todos os comandos |

---

## 🧪 Critérios de Aceite

### Funcionalidades base

- Dado que o CLI inicia, quando digitar `/help`, então deve listar todos os comandos registrados com nome e descrição
- Dado que digitar `task hello`, então deve retornar "hello world"
- Dado que comando inválido, então deve exibir mensagem de erro no formato `[red]Comando não encontrado[/red]`
- Dado novo plugin criado em `commands/`, quando reiniciar o CLI, então o comando deve estar disponível

### Tratamento de erros

- Dado que um plugin lança uma exceção em `execute()`, então a TUI deve exibir o erro sem travar
- Dado que dois plugins registram o mesmo nome, então o último sobrescreve o anterior (sem erro)
- Dado entrada vazia, então o CLI deve ignorar silenciosamente

### Parser

- Dado argumentos com aspas (`--name "João Silva"`), então o parser deve preservar o valor completo
- Dado flag booleana (`--verbose` sem valor), então o parser deve retornar `True`

### TUI

- Dado que o usuário digita `/`, então deve aparecer um dropdown com comandos disponíveis e suas descrições
- Dado que o usuário pressiona `↑/↓`, então deve navegar pelo histórico de comandos
- Dado que o usuário pressiona `Escape`, então deve fechar o dropdown
- Dado que o usuário pressiona `Tab` com dropdown visível, então deve completar o comando sem executá-lo
- Dado que o usuário pressiona `Enter` com dropdown visível e texto incompleto, então deve popular o input sem executar
- Dado que o usuário pressiona `Enter` com o comando completo, então deve executá-lo
- Dado que o output contém uma linha maior que o terminal, então deve quebrar automaticamente, sem scroll horizontal
- Dado que a janela é redimensionada, então as linhas já exibidas devem ser re-renderizadas na nova largura
- Dado que o usuário pressiona `Ctrl+F`, então deve abrir a busca com destaque das ocorrências
- Dado que o usuário pressiona `Ctrl+S`, então deve salvar o output em texto puro
- Dado que o usuário digita `F4`, então deve alternar a quebra de linha
- Dado que a TUI inicia, então deve exibir a arte em caracteres do boneco com cigarro escorado no nome estilizado como texto inicial no output

---

## 📎 Observações Técnicas

- Utilizar importlib para carga dinâmica
- Usar io.StringIO para capturar stdout
- Isolar UI da lógica de execução

---

## ⚙️ Arquivos de Configuração

Os packs leem um único `crivonansky.json` na raiz (estrutura versionada), com
overlay `crivonansky.local.json` (gitignored) para valores da máquina. Precedência:
`--config` → `CRIVONANSKY_CONFIG` → `./crivonansky.json`; o overlay é aplicado por
merge profundo.

| Seção | Usada por |
|---|---|
| `docker.environments` | `/docker env` |
| `desktop.workspaces` | `/desktop apps --workspace` |
| `desktop.metrics_file` | `/desktop metrics` |
| `desktop.apps` | `/desktop apps --app` |

```json
{
  "docker": { "environments": { "nome": "C:/caminho/docker-compose.yml" } },
  "desktop": {
    "workspaces": { "dev": { "apps": [{ "app": "chrome", "desktop": 2 }] } },
    "metrics_file": "C:/metricas.json",
    "apps": { "editor": "C:/editor.exe" }
  }
}
```

`/docker env init` grava `docker.environments` no overlay local (dados da máquina);
use `--force` para sobrescrever. Não há mais arquivos `*_conf.json` por plugin.

---

## 🔌 Exemplo de Pack (Pseudo-código Python)

Comandos novos são **packs** (`commands/*.py` está congelado). Exemplo:

```python
# commands/packs/user/pack.py
from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="user",
    DESCRIPTION="Operações de usuário",
    SUBS={
        "create": SubCommand(
            "--name <nome>", "commands.packs.user.handlers.create:run"
        ),
    },
)
```

```python
# commands/packs/user/handlers/create.py
def run(pack, args):
    parsed = pack.parse_args(args)
    name = parsed.get("name", "default")

    print(f"Usuário criado: {name}")
    return True, {"name": name}
```

### 📌 Como funciona

- `core/packs/registry.py` descobre `commands/packs/*/pack.py` e registra **um**
  comando por pack; os handlers são importados só quando o subcomando roda
- O handler recebe `(pack, args)` e devolve `(sucesso: bool, dados: dict | None)`
- `pack.context` dá acesso ao registry/executor (ex.: `cmd()` do task runner)
- O loader antigo (`Command` em `commands/`) fica restrito ao `/help`; packs com
  catálogo dinâmico declaram `SubCommand(passthrough=True)` e recebem a `argv` crua

### ▶️ Uso

```bash
/user create --name ezequiel
```

Saída:

```
Usuário criado: ezequiel
```

---

## ✅ Checklist

- [x] Estrutura modular definida
- [x] Plugins funcionais
- [x] TUI integrada
- [x] Injeção via contexto
- [x] Parser funcional

---

## 🧩 Tarefas de Desenvolvimento

### ✅ Concluídas

- Definição da arquitetura modular do CLI
- Implementação do Command Pattern
- Criação do CommandRegistry
- Implementação do parser de comandos básico
- Implementação do loader dinâmico (plugins)
- Criação do CLIContext para injeção de dependências
- Implementação do executor desacoplado
- Implementação da TUI com Textual
- Integração com RichLog para output com scroll
- Implementação de comandos base (`/help`, `task hello`)
- Implementação do comando `generate plugin`
- Sistema básico de parsing de argumentos (`--flag`)
- API REST (FastAPI) para execução de comandos via HTTP (`api_server.py`)
- Extração do bootstrap comum em `core/bootstrap.py:build_executor()`

### 🟡 Pendentes / Próximos passos

- Melhorar parser (suporte a aspas via shlex)
- Implementar validação de argumentos
- Adicionar autocomplete de comandos
- Implementar histórico persistente
- Estruturar plugins externos (pip install)
- Criar sistema de templates (ex: Jinja2)
- Adicionar logs estruturados
- Melhorar UI (painéis, sidebar, status)

### 🔵 Melhorias futuras (nível produto)

- Distribuição como pacote instalável (pyproject.toml)
- Integração com APIs externas
- CLI conversacional (modo chatbot)
- Sistema de permissões para comandos
- Sistema de versionamento de plugins

---

## 🧠 Nota

O projeto deve permitir evolução para:

- CLI conversacional
- Integração com APIs
- Sistema de plugins externos
- Distribuição via pip
