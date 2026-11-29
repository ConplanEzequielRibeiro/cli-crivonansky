"""Plugin harness do crivonansky.

As dependências externas (PyYAML, pyperclip, sqlglot e o opcional ast-grep-py)
vivem no ``requirements-harness.txt`` da raiz e devem estar no interpretador que
roda o CLI. Este pacote não altera mais o ``sys.path`` no import; use
``harness_core.bootstrap.ensure_deps()`` apenas para checar.
"""
