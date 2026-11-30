"""``/sgg make-zip``: ZIP com arquivos e pastas do SGG, preservando os caminhos relativos."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path, PureWindowsPath

from commands.packs.sgg.config import seven_zip as configured_seven_zip
from commands.packs.sgg.config import sgg_root


def run(pack, parsed):
    try:
        root = Path(parsed["root"] or sgg_root()).expanduser().resolve()
        if not root.is_dir():
            raise ValueError(f"Pasta raiz não encontrada: {root}")

        file_values = _split(parsed["files"])
        folder_values = _split(parsed["folders"])
        if not file_values and not folder_values:
            raise ValueError(
                "Informe ao menos um arquivo em --files ou uma pasta em --folders."
            )

        files = [_resolve_target(root, value, "file") for value in file_values]
        folders = [_resolve_target(root, value, "folder") for value in folder_values]
        targets = _deduplicate_targets(root, files, folders)
        output = _resolve_output(parsed["output"])

        _create_zip(_find_7zip(), root, output, targets)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print(f"[red]Erro ao gerar o ZIP: {exc}[/red]")
        return False, {"error": str(exc)}

    print(f"ZIP gerado com sucesso: {output}")
    print(f"Raiz utilizada: {root}")
    print(f"Itens solicitados: {len(targets)}")
    return True, {
        "file": str(output),
        "root": str(root),
        "items": len(targets),
    }


def _split(values) -> list[str]:
    return [item.strip() for item in values if item and item.strip()]


def _normalize_relative_path(value: str) -> Path:
    # PureWindowsPath também interpreta barras invertidas fora do Windows.
    windows_path = PureWindowsPath(value.strip())
    if windows_path.is_absolute() or windows_path.drive:
        raise ValueError(f"Use um caminho relativo: {value}")
    if not windows_path.parts or any(part == ".." for part in windows_path.parts):
        raise ValueError(f"Caminho relativo inválido: {value}")
    return Path(*windows_path.parts)


def _resolve_target(root: Path, value: str, expected: str) -> Path:
    target = (root / _normalize_relative_path(value)).resolve()

    try:
        target.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"O caminho está fora da pasta raiz: {value}") from exc

    if expected == "file" and not target.is_file():
        raise ValueError(f"Arquivo não encontrado: {value}")
    if expected == "folder" and not target.is_dir():
        raise ValueError(f"Pasta não encontrada: {value}")
    return target


def _deduplicate_targets(root: Path, files: list[Path], folders: list[Path]) -> list[Path]:
    folder_relatives = sorted(
        {folder.relative_to(root) for folder in folders},
        key=lambda path: (len(path.parts), str(path).lower()),
    )

    selected_folders: list[Path] = []
    for folder in folder_relatives:
        if not any(
            folder == parent or parent in folder.parents for parent in selected_folders
        ):
            selected_folders.append(folder)

    file_relatives = sorted(
        {file.relative_to(root) for file in files},
        key=lambda path: str(path).lower(),
    )
    selected_files = [
        file
        for file in file_relatives
        if not any(folder in file.parents for folder in selected_folders)
    ]
    return selected_files + selected_folders


def _resolve_output(value) -> Path:
    if value:
        output = Path(str(value)).expanduser()
        if output.suffix.lower() != ".zip":
            output = output.with_suffix(".zip")
    else:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output = Path.cwd() / f"sgg_{timestamp}.zip"

    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        raise ValueError(f"O arquivo de saída já existe: {output}")
    return output


def _find_7zip() -> Path:
    candidates = [
        os.environ.get("SEVEN_ZIP_PATH"),
        configured_seven_zip(),
        shutil.which("7z"),
        shutil.which("7zz"),
        shutil.which("7za"),
        r"C:\Program Files\7-Zip\7z.exe",
        r"C:\Program Files (x86)\7-Zip\7z.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return Path(candidate)

    raise OSError(
        "7-Zip não encontrado. Instale-o, adicione 7z ao PATH, defina a variável "
        "SEVEN_ZIP_PATH ou a chave sgg.seven_zip no crivonansky.local.json."
    )


def _create_zip(seven_zip: Path, root: Path, output: Path, relative_targets: list[Path]) -> None:
    list_file_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", suffix=".txt", delete=False
        ) as list_file:
            list_file_path = Path(list_file.name)
            for target in relative_targets:
                # Os nomes não são colocados entre aspas em listfiles do 7-Zip.
                list_file.write(str(target).replace("/", "\\") + "\n")

        command = [
            str(seven_zip),
            "a",
            "-tzip",
            "-r",
            "-scsUTF-8",
            "-mx=7",
            str(output),
            f"@{list_file_path}",
        ]
        result = subprocess.run(
            command,
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if result.returncode != 0:
            detail = (result.stderr or result.stdout).strip()
            raise subprocess.SubprocessError(
                f"7-Zip finalizou com código {result.returncode}: {detail}"
            )
    finally:
        if list_file_path:
            list_file_path.unlink(missing_ok=True)
