"""Testes das operações de ciclo de vida do plugin (ops/config_template)."""

from pathlib import Path

from commands.complements.mapper import config_template, ops
from commands.complements.mapper_core.runner import ProcessResult
from commands.complements.mapper_core.task_types import TaskResult


def test_config_template_renders_plugin_root(tmp_path):
    root = tmp_path / "mapper"
    root.mkdir()
    (root / "mapper.example.json").write_text(
        '{"workspace": "{{PLUGIN_ROOT}}/workspace"}\n', encoding="utf-8"
    )

    rendered = config_template.render(root)

    assert "{{PLUGIN_ROOT}}" not in rendered
    assert root.as_posix() in rendered


def test_write_default_config_keeps_existing_unless_forced(tmp_path):
    import json

    root = tmp_path / "mapper"
    root.mkdir()
    (root / "mapper.example.json").write_text(
        '{"workspace": "{{PLUGIN_ROOT}}/workspace"}\n', encoding="utf-8"
    )
    base = tmp_path / "crivonansky.json"
    base.write_text("{}\n", encoding="utf-8")
    overlay = base.with_name("crivonansky.local.json")

    target = config_template.write_default_config(root, target_config=base)
    assert target == base
    data = json.loads(overlay.read_text(encoding="utf-8"))
    assert data["mapper"]["workspace"].endswith("/workspace")

    data["mapper"]["workspace"] = "/manual"
    overlay.write_text(json.dumps(data), encoding="utf-8")
    config_template.write_default_config(root, target_config=base)
    assert (
        json.loads(overlay.read_text(encoding="utf-8"))["mapper"]["workspace"]
        == "/manual"
    )

    config_template.write_default_config(root, target_config=base, force=True)
    assert json.loads(overlay.read_text(encoding="utf-8"))["mapper"][
        "workspace"
    ].endswith("/workspace")


def test_resolve_config_uses_env(tmp_path, monkeypatch):
    config = tmp_path / "custom.yaml"
    config.write_text("workspace: ws\n", encoding="utf-8")
    monkeypatch.setenv("MAPPER_CONFIG", str(config))

    assert ops.resolve_config() == str(config)


def test_install_calls_plugin_installer(tmp_path, monkeypatch):
    plugin = tmp_path / "mapper"
    plugin.mkdir()
    (plugin / "install.ps1").write_text("# fake\n", encoding="utf-8")

    calls = {}

    def fake_run(cmd, cwd=None, timeout=60, shell=False, env=None, stream=None):
        calls["cmd"] = cmd
        calls["cwd"] = cwd
        calls["stream"] = stream
        return ProcessResult(0, "ok", "")

    written = {}

    def fake_write(root, force=False):
        written["force"] = force
        return Path(root) / "workspace" / "mapper.yaml"

    monkeypatch.setattr(ops, "PLUGIN_ROOT", plugin)
    monkeypatch.setattr(ops, "run_process", fake_run)
    monkeypatch.setattr(ops, "write_default_config", fake_write)

    result = ops.install(force=True)

    assert result.success is True
    assert calls["cmd"][:2] == ["powershell", "-NoProfile"]
    assert "-ForceConfig" in calls["cmd"]
    assert "-WithRag" not in calls["cmd"]
    assert written["force"] is True


def test_install_passes_python_override_and_stream(tmp_path, monkeypatch):
    plugin = tmp_path / "mapper"
    plugin.mkdir()
    (plugin / "install.ps1").write_text("# fake\n", encoding="utf-8")

    calls = {}

    def fake_run(cmd, cwd=None, timeout=60, shell=False, env=None, stream=None):
        calls["cmd"] = cmd
        calls["stream"] = stream
        return ProcessResult(0, "ok", "")

    monkeypatch.setattr(ops, "PLUGIN_ROOT", plugin)
    monkeypatch.setattr(ops, "run_process", fake_run)
    monkeypatch.setattr(ops, "write_default_config", lambda root, force=False: Path(root) / "workspace" / "mapper.yaml")

    result = ops.install(python_exe=r"C:\Python314\python.exe")

    assert result.success is True
    assert "-PythonExe" in calls["cmd"]
    assert r"C:\Python314\python.exe" in calls["cmd"]
    assert callable(calls["stream"])


def test_install_reports_missing_installer(tmp_path, monkeypatch):
    monkeypatch.setattr(ops, "PLUGIN_ROOT", tmp_path)

    result = ops.install()

    assert result.success is False
    assert "instalador não encontrado" in result.summary


def test_prepare_indexes_skeleton_before_links(monkeypatch):
    tasks = []

    monkeypatch.setattr(ops, "ensure_config", lambda *args, **kwargs: "cfg")
    monkeypatch.setattr(ops, "_set_db_env", lambda *args, **kwargs: None)

    def fake_task(config, task, params=None):
        tasks.append(task)
        return TaskResult(True, f"{task} ok")

    monkeypatch.setattr(ops, "_run_task", fake_task)

    result = ops.prepare()

    assert result.success is True
    assert tasks == ["db:snapshot", "code:skeleton", "db:links"]


def test_config_info_includes_profile_and_skeleton(tmp_path, monkeypatch):
    import json

    plugin = tmp_path / "mapper"
    workspace = plugin / "workspace"
    workspace.mkdir(parents=True)
    config = workspace / "mapper.yaml"
    config.write_text(
        f"workspace: {workspace.as_posix()}\n"
        "legacy:\n"
        "  stack: java-oracle\n"
        f"  repo_path: {(tmp_path / 'repo').as_posix()}\n"
        "tools:\n"
        "  python: python\n",
        encoding="utf-8",
    )
    skeleton = workspace / "knowledge" / "skeleton"
    skeleton.mkdir(parents=True)
    (skeleton / "project.json").write_text(
        json.dumps({"files": 3, "symbols": 7, "stack": "java-oracle"}),
        encoding="utf-8",
    )

    monkeypatch.setattr(ops, "PLUGIN_ROOT", plugin)
    # Hermetico: ignora o crivonansky.json/overlay reais da instalacao.
    monkeypatch.setenv("CRIVONANSKY_CONFIG", str(tmp_path / "crivonansky.json"))

    info = ops.config_info()

    assert info["stack"] == "java-oracle"
    assert info["db_dialect"] == "oracle"
    assert info["encoding"] == "utf-8"
    assert ".java" in info["extensions"]
    assert info["skeleton"] == "3 arquivo(s), 7 símbolo(s)"
    assert info["skeleton_stack"] == "java-oracle"
    assert "capabilities" not in info


def test_fixture_lifecycle_is_not_in_ops():
    assert not hasattr(ops, "start")
    assert not hasattr(ops, "stop")


def test_config_info_applies_the_local_overlay(tmp_path, monkeypatch):
    import json

    base = tmp_path / "crivonansky.json"
    base.write_text(json.dumps({"version": 1}), encoding="utf-8")
    (tmp_path / "crivonansky.local.json").write_text(
        json.dumps(
            {
                "mapper": {
                    "workspace": (tmp_path / "ws").as_posix(),
                    "legacy": {"stack": "php-mysql", "encoding": "latin-1"},
                    "tools": {"python": "python"},
                }
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setenv("CRIVONANSKY_CONFIG", str(base))
    monkeypatch.delenv("MAPPER_CONFIG", raising=False)
    monkeypatch.delenv("HARNESS_CONFIG", raising=False)

    info = ops.config_info()

    assert info["config"] == str(base)
    assert info["encoding"] == "latin-1"
    assert info["python"] == "python"
