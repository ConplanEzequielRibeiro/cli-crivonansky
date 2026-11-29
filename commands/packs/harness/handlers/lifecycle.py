"""Handlers do ciclo de vida do ``/harness`` (install, start, stop, prepare)."""

from __future__ import annotations


def _op(result):
    if result.summary:
        print(result.summary)
    details = (result.details or "").strip()
    if details and details != result.summary.strip():
        print(details)
    return result.success, {
        "summary": result.summary,
        "status": result.status,
    }


def install(pack, args):
    from commands.complements.harness import ops

    return _op(
        ops.install(
            force=args.get("force", False),
            skip_docker=args.get("skip_docker", False),
            check_only=args.get("check_only", False),
            python_exe=args.get("python"),
            with_rag=args.get("with_rag", False),
        )
    )


def start(pack, args):
    from commands.complements.harness import ops

    return _op(
        ops.start(
            with_rag=args.get("rag", False),
            no_docker=args.get("no_docker", False),
            config_path_arg=args.get("config"),
        )
    )


def stop(pack, args):
    from commands.complements.harness import ops

    return _op(
        ops.stop(
            purge=args.get("purge", False),
            config_path_arg=args.get("config"),
        )
    )


def prepare(pack, args):
    from commands.complements.harness import ops

    return _op(
        ops.prepare(
            full=args.get("full", False),
            with_rag=args.get("rag", False),
            sync=args.get("sync", False),
            no_docker=args.get("no_docker", False),
            config_path_arg=args.get("config"),
        )
    )


def preprocess(pack, args):
    from commands.complements.harness import ops

    return _op(
        ops.preprocess(
            sync=args.get("sync", False),
            full=args.get("full", False),
            no_codeknow=args.get("no_codeknow", False),
            no_wiki=args.get("no_wiki", False),
            config_path_arg=args.get("config"),
        )
    )


def config(pack, args):
    from commands.complements.harness import ops

    info = ops.config_info(args.get("config"))
    for key, value in info.items():
        print(f"{key}: {value}")
    return True, info
