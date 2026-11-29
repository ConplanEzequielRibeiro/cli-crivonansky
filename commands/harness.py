"""Comando /harness — ponto de entrada do harness de desenvolvimento assistido."""

from core.command import Command

from .complements.harness import ops
from .complements.harness_core.args import extract_config


class HarnessCommand(Command):
    name = "harness"
    description = "Harness · mapeamento (código, banco, docs/RAG)"
    pack = "harness"
    help_text = """Uso:
  /harness install [--force] [--skip-docker] [--check-only] [--python CAMINHO] [--with-rag]
  /harness start [--rag] [--no-docker]
  /harness stop [--purge]
  /harness prepare [--full] [--sync] [--rag] [--no-docker]
  /harness preprocess [--sync] [--full] [--no-codeknow] [--no-wiki]
  /harness config
  /harness exec --clip | --file F | --stdin [--yes] [--dry-run] [--no-clipboard]
  /harness run <task> [--chave valor ...] [--yes] [--dry-run] [--no-clipboard]
      ex.: run code:skeleton --level map | run code:skeleton --level dir --path cadastro
           run code:skeleton --split-map=true                (mapa completo em partes)
           run code:skeleton --level part --part 2            (uma parte do mapa)
  /harness ask --question "<pergunta>" [--context map,db,code,docs,rag,skeleton] [--budget TOKENS] [--no-clipboard]
  /harness prompt
  /harness tasks
  /harness runs [--last N]
  /harness hooks install|uninstall|status
  /harness env:check
  Outros domínios: /harness-exec, /harness-patch, /harness-validate,
                   /harness-state, /harness-watch, /harness-clean
  (opção global: --config CAMINHO)"""

    # ------------------------------------------------------------------
    def execute(self, args):
        config_path, args = extract_config(list(args))

        sub = args[0] if args else "help"
        rest = args[1:]

        # Atalhos: `state save`, `watch clip`, `clean artifacts` -> `run state:save` ...
        if sub in ("state", "watch", "clean") and rest and not rest[0].startswith("--"):
            action, tail = rest[0], list(rest[1:])
            if sub == "state" and action == "load" and tail and not tail[0].startswith("--"):
                tail = ["--name", *tail]
            args = ["run", f"{sub}:{action}", *tail]
            sub, rest = args[0], args[1:]

        if sub in ("help", "--help", "-h"):
            print(self.get_usage())
            return True, {"help": True}

        # Operações de ciclo de vida (não exigem PyYAML no host).
        if sub == "install":
            return self._op(
                ops.install(
                    force="--force" in rest,
                    skip_docker="--skip-docker" in rest,
                    check_only="--check-only" in rest or "--check" in rest,
                    python_exe=self._install_python(rest),
                    with_rag="--with-rag" in rest,
                )
            )
        if sub == "config":
            info = ops.config_info(config_path)
            for key, value in info.items():
                print(f"{key}: {value}")
            return True, info
        if sub == "start":
            return self._op(
                ops.start(
                    with_rag="--rag" in rest,
                    no_docker="--no-docker" in rest,
                    config_path_arg=config_path,
                )
            )
        if sub == "stop":
            return self._op(
                ops.stop(
                    purge="--purge" in rest,
                    config_path_arg=config_path,
                )
            )
        if sub == "prepare":
            return self._op(
                ops.prepare(
                    full="--full" in rest,
                    with_rag="--rag" in rest,
                    sync="--sync" in rest,
                    no_docker="--no-docker" in rest,
                    config_path_arg=config_path,
                )
            )
        if sub == "preprocess":
            return self._op(
                ops.preprocess(
                    sync="--sync" in rest,
                    full="--full" in rest,
                    no_codeknow="--no-codeknow" in rest,
                    no_wiki="--no-wiki" in rest,
                    config_path_arg=config_path,
                )
            )

        if sub in ("exec", "run", "tasks", "runs", "prompt", "env:check"):
            from .complements.harness_core import cli

            forwarded = (["--config", config_path] if config_path else []) + [sub, *rest]
            return cli.execute("harness", forwarded)

        try:
            self._ensure_runtime()

            if sub == "ask":
                return self._ask(config_path, rest)
            if sub == "hooks":
                return self._hooks(config_path, rest)
        except Exception as exc:  # noqa: BLE001
            print(f"[harness] erro: {exc}")
            return False, {"error": str(exc)}

        print(f"[harness] subcomando desconhecido: {sub}")
        print(self.get_usage())
        return False, {"error": "subcomando desconhecido"}

    # ------------------------------------------------------------------
    def _ensure_runtime(self):
        from .complements.harness_core.bootstrap import ensure_deps

        if not ensure_deps():
            raise RuntimeError(
                "dependências do plugin não instaladas; rode '/harness install'"
            )

        from .complements.harness_core.catalog import load_tasks

        load_tasks()

    def _install_python(self, args: list[str]) -> str | None:
        """Extrai --python CAMINHO (ou --python=CAMINHO) do install."""
        for index, item in enumerate(args):
            if item == "--python" and index + 1 < len(args):
                return args[index + 1]
            if item.startswith("--python="):
                return item.split("=", 1)[1]
        return None

    def _op(self, result):
        if result.summary:
            print(result.summary)
        details = (result.details or "").strip()
        if details and details != result.summary.strip():
            print(details)
        return result.success, {
            "summary": result.summary,
            "status": result.status,
        }

    def _ask(self, config_path, args):
        from .complements.harness_core.catalog import get_task
        from .complements.harness_core.engine import HarnessEngine
        from .complements.harness_core.task_types import TaskContext

        from .complements.harness import asking

        context = None
        budget = None
        no_clipboard = False
        question = None
        index = 0
        while index < len(args):
            item = args[index]
            if item == "--question" and index + 1 < len(args):
                question = args[index + 1]
                index += 2
            elif item.startswith("--question="):
                question = item.split("=", 1)[1]
                index += 1
            elif item == "--context" and index + 1 < len(args):
                context = args[index + 1]
                index += 2
            elif item.startswith("--context="):
                context = item.split("=", 1)[1]
                index += 1
            elif item == "--budget" and index + 1 < len(args):
                try:
                    budget = int(args[index + 1])
                except ValueError:
                    print("[harness] --budget deve ser um número de tokens")
                    return False, {
                        "error": "budget inválido",
                        "kind": "invalid_value",
                        "option": "--budget",
                    }
                index += 2
            elif item == "--no-clipboard":
                no_clipboard = True
                index += 1
            else:
                print(f"[harness] argumento inesperado: {item}")
                return False, {
                    "error": f"argumento inesperado: {item}",
                    "kind": "unexpected_argument",
                    "argument": item,
                    "usage": '/harness ask --question "<pergunta>" [--context ...]',
                }

        if not question:
            print("[harness] informe a pergunta (--question)")
            return False, {
                "error": "pergunta ausente",
                "kind": "missing_required",
                "missing": ["question"],
                "usage": '/harness ask --question "<pergunta>"',
            }

        engine = HarnessEngine(config_path=config_path, interactive=True)
        output_cfg = engine.config.get("output") or {}
        context = context or str(output_cfg.get("ask_context") or asking.DEFAULT_CONTEXT)
        if budget is None and output_cfg.get("ask_budget"):
            budget = int(output_cfg["ask_budget"])
        chars_per_token = int(output_cfg.get("token_chars") or asking.DEFAULT_CHARS_PER_TOKEN)
        wanted = {item.strip() for item in context.split(",") if item.strip()}

        ctx = TaskContext(
            config=engine.config,
            workspace=engine.workspace,
            run_dir=engine.workspace,
        )

        sections = []

        # `notes` foi removido na R0.5; contextos antigos são ignorados.
        try:
            from .complements.harness import briefing

            anchor = briefing.detect_anchor(ctx, question)
            if anchor:
                packet = briefing.build(
                    ctx,
                    {**anchor, "max_paths": 8, "budget": min(budget or 3000, 3000)},
                )
                if not packet.get("error") and packet.get("read_first"):
                    sections.append(
                        ("brief", "Brief (âncora detectada)", briefing.render(packet))
                    )
        except Exception:  # noqa: BLE001 - brief é complementar
            pass

        if "map" in wanted:
            sections.append(("map", "Mapa do código", self._map_context(engine)))

        if "skeleton" in wanted:
            sections.append(("skeleton", "Esqueleto do projeto", self._skeleton_context(engine)))

        if "rag" in wanted:
            spec = get_task("rag:search")
            if spec is not None:
                result = spec.handler(ctx, {"query": question, "top_k": 5})
                sections.append(("rag", "Contexto do RAG", result.details or result.summary))

        if "code" in wanted:
            symbol = self._identifier(question)
            spec = get_task("code:search")
            if spec is not None and symbol:
                result = spec.handler(ctx, {"pattern": symbol, "max_results": 10})
                sections.append(("code", "Ocorrências no código", result.details))
            else:
                sections.append(
                    (
                        "code",
                        "Ocorrências no código",
                        "(nenhum identificador reconhecido na pergunta; use code:search)",
                    )
                )

        if "db" in wanted:
            sections.append(("db", "Contexto do banco", self._db_context(engine)))

        if "docs" in wanted:
            sections.append(("docs", "Documentação importada", self._docs_context(engine)))

        prompt, usage = asking.fit_sections(question, sections, budget, chars_per_token)

        try:
            from .complements.harness import manifest

            warn = manifest.warning(manifest.verify(ctx))
            if warn:
                prompt = f"> {warn}\n\n{prompt}"
        except Exception:  # noqa: BLE001 - aviso é complementar
            pass

        from .complements.harness_core import redact

        policy = redact.get_policy(engine.config)
        if redact.applies(policy, "ask"):
            prompt, stats = redact.redact_text(prompt, policy)
            if stats:
                prompt += f"\n\n[redact: {redact.format_stats(stats)}]\n"

        copied = False
        if not no_clipboard:
            try:
                import pyperclip

                pyperclip.copy(prompt)
                copied = True
            except Exception:  # noqa: BLE001
                copied = False

        print(prompt)
        return True, {"copied": copied}

    def _db_context(self, engine, max_chars: int = 8000) -> str:
        """Resumo compacto do schema-catalog.json para o contexto do prompt."""
        import json
        import os

        path = os.path.join(engine.workspace, "knowledge", "db", "schema-catalog.json")
        if not os.path.isfile(path):
            return "(schema-catalog.json não encontrado; rode db:snapshot)"

        try:
            with open(path, "r", encoding="utf-8") as fh:
                catalog = json.load(fh)
        except (OSError, ValueError) as exc:  # noqa: BLE001
            return f"(falha ao ler o catálogo: {exc})"

        blocks = []
        for table in catalog.get("tables") or []:
            name = table.get("name", "?")
            columns = table.get("columns") or []
            cols = ", ".join(
                f"{column.get('name', '?')} {column.get('type', '?')}".rstrip()
                for column in columns
            )
            block = [f"### {name}", ""]
            if table.get("comment"):
                block.extend([f"_{table['comment']}_", ""])
            block.append(cols)
            blocks.append("\n".join(block))

        if not blocks:
            return "(nenhuma tabela no schema-catalog.json)"

        text = "\n\n".join(blocks)
        if len(text) > max_chars:
            from .complements.harness_core.formatter import cut_head

            text, _omitted = cut_head(
                text,
                max_chars,
                hint="Use `db:schema table=<nome>` para uma tabela específica.",
            )
        return text

    def _map_context(self, engine, max_chars: int = 20000) -> str:
        """Injeta o MAP.md (um índice por diretório) no prompt."""
        import os

        path = os.path.join(engine.workspace, "knowledge", "skeleton", "MAP.md")
        if not os.path.isfile(path):
            return "(MAP.md não encontrado; rode `code:skeleton`)"
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError as exc:  # noqa: BLE001
            return f"(falha ao ler o mapa: {exc})"
        if len(text) > max_chars:
            from .complements.harness_core.formatter import cut_head

            text, _omitted = cut_head(
                text,
                max_chars,
                hint="Use `code:skeleton level=dir path=<diretório>`.",
            )
        return text

    def _skeleton_context(self, engine, max_chars: int = 20000) -> str:
        """Injeta o SKELETON.md (mapa leve) no prompt."""
        import os

        path = os.path.join(engine.workspace, "knowledge", "skeleton", "SKELETON.md")
        if not os.path.isfile(path):
            return "(SKELETON.md não encontrado; rode `code:skeleton`)"
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError as exc:  # noqa: BLE001
            return f"(falha ao ler o esqueleto: {exc})"
        if len(text) > max_chars:
            from .complements.harness_core.formatter import cut_head

            text, _omitted = cut_head(
                text,
                max_chars,
                hint="Use `code:skeleton level=map` ou `level=dir path=<diretório>`.",
            )
        return text

    def _docs_context(self, engine, max_chars: int = 4000) -> str:
        """Lista os manuais/tickets importados (o texto vem do RAG ou do arquivo)."""
        import json
        import os

        path = os.path.join(engine.workspace, "knowledge", "docs", "manifest.json")
        if not os.path.isfile(path):
            return "(documentação não importada; rode `docs:import`)"
        try:
            with open(path, "r", encoding="utf-8") as fh:
                manifest = json.load(fh)
        except (OSError, ValueError) as exc:  # noqa: BLE001
            return f"(falha ao ler o manifesto: {exc})"

        items = manifest.get("files") or manifest.get("manuals") or []
        if isinstance(items, dict):
            items = list(items)
        lines = [f"- `{item}`" for item in items[:40]]
        if not lines:
            return "(nenhum arquivo no manifesto)"
        text = "\n".join(lines)
        if len(text) > max_chars:
            from .complements.harness_core.formatter import cut_head

            text, _omitted = cut_head(
                text, max_chars, hint="Use `rag:search` para localizar um manual."
            )
        return text

    def _identifier(self, question: str) -> str | None:
        """Primeiro candidato a símbolo/tabela na pergunta (para o code:search)."""
        import re

        stop = {
            "como",
            "onde",
            "qual",
            "quais",
            "para",
            "pelo",
            "pela",
            "este",
            "esta",
            "isso",
            "quando",
            "funciona",
            "sistema",
            "tabela",
            "codigo",
            "código",
        }
        candidates = [
            token
            for token in re.findall(r"[A-Za-z_][A-Za-z0-9_]{3,}", question)
            if token.lower() not in stop
        ]
        if not candidates:
            return None
        candidates.sort(
            key=lambda token: (
                "_" in token or any(char.isupper() for char in token[1:]),
                len(token),
            ),
            reverse=True,
        )
        return candidates[0]

    def _hooks(self, config_path, args):
        from .complements.harness import hooks
        from .complements.harness_core.engine import HarnessEngine

        action = args[0] if args else "status"
        engine = HarnessEngine(config_path=config_path, interactive=False)

        if action == "install":
            installed = hooks.install(engine.config)
            print(f"hooks instalados: {', '.join(installed)}")
            return True, {"installed": installed}

        if action == "uninstall":
            removed = hooks.uninstall(engine.config)
            print(f"hooks removidos: {', '.join(removed) if removed else 'nenhum'}")
            return True, {"removed": removed}

        if action == "status":
            state = hooks.status(engine.config)
            for name in ("post-commit", "post-merge"):
                print(f"{name}: {'instalado' if state.get(name) else 'ausente'}")
            print(f"log: {state['log']}")
            return True, state

        print(f"[harness] acao de hooks desconhecida: {action}")
        return False, {"error": "acao desconhecida"}

    # ------------------------------------------------------------------
