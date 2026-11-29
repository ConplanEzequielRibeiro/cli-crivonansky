"""Plugin mapper do crivonansky.

As dependências externas (PyYAML, pyperclip, sqlglot e o opcional ast-grep-py)
vivem no ``requirements-mapper.txt`` da raiz e devem estar no interpretador que
roda o CLI. Este pacote não altera mais o ``sys.path`` no import; use
``mapper_core.bootstrap.ensure_deps()`` apenas para checar.
"""
