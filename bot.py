#!/usr/bin/env python3
"""
Secretario Bot - um utilitário de linha de comando para administrar arquivos
 e instalar/desinstalar ferramentas comuns de programadores.

Uso:
  python bot.py list --path ~/projetos
  python bot.py delete --path ~/Downloads/arquivo.zip
  python bot.py install-tool --name git
  python bot.py uninstall-tool --name node

Requerimentos:
  - Python 3.8+
  - Um gerenciador de pacotes instalado no sistema (winget, choco, brew, apt, dnf, pacman)
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional


TOOL_CATALOG: Dict[str, Dict[str, str]] = {
    "git": {
        "winget": "Git.Git",
        "choco": "git",
        "brew": "git",
        "apt": "git",
        "dnf": "git",
        "pacman": "git",
    },
    "node": {
        "winget": "OpenJS.NodeJS.LTS",
        "choco": "nodejs-lts",
        "brew": "node@20",
        "apt": "nodejs",
        "dnf": "nodejs",
        "pacman": "nodejs-lts-iron",
    },
    "python": {
        "winget": "Python.Python.3.12",
        "choco": "python",
        "brew": "python@3.12",
        "apt": "python3",
        "dnf": "python3",
        "pacman": "python",
    },
    "docker": {
        "winget": "Docker.DockerDesktop",
        "choco": "docker-desktop",
        "brew": "--cask docker",
        "apt": "docker.io",
        "dnf": "docker",
        "pacman": "docker",
    },
    "vscode": {
        "winget": "Microsoft.VisualStudioCode",
        "choco": "vscode",
        "brew": "--cask visual-studio-code",
        "apt": "code",
        "dnf": "code",
        "pacman": "code",
    },
}


@dataclass
class CommandResult:
    code: int
    stdout: str
    stderr: str


class SecretarioBot:
    """Classe principal que executa ações de administração local."""

    def __init__(self, assume_yes: bool = False) -> None:
        self.assume_yes = assume_yes

    def list_files(self, path: Path) -> List[Path]:
        if not path.exists():
            raise FileNotFoundError(f"Caminho não encontrado: {path}")
        if path.is_file():
            return [path]
        return sorted(path.iterdir())

    def delete_path(self, path: Path) -> None:
        if not path.exists():
            raise FileNotFoundError(f"Caminho não encontrado: {path}")

        if not self._confirm(f"Deseja realmente apagar '{path}'?"):
            print("Operação cancelada pelo usuário.")
            return

        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()

        print(f"Apagado: {path}")

    def install_tool(self, name: str) -> None:
        manager = detect_package_manager()
        tool_id = get_tool_id(name, manager)
        if tool_id is None:
            raise ValueError(
                f"Ferramenta '{name}' não suportada para o gerenciador '{manager}'."
            )

        command = build_install_command(manager, tool_id)
        self._run_and_report(command)

    def uninstall_tool(self, name: str) -> None:
        manager = detect_package_manager()
        tool_id = get_tool_id(name, manager)
        if tool_id is None:
            raise ValueError(
                f"Ferramenta '{name}' não suportada para o gerenciador '{manager}'."
            )

        command = build_uninstall_command(manager, tool_id)
        self._run_and_report(command)

    def _run_and_report(self, command: List[str]) -> None:
        if not self._confirm(f"Executar comando? {' '.join(command)}"):
            print("Operação cancelada pelo usuário.")
            return

        result = run_command(command)
        print(result.stdout)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        if result.code != 0:
            raise RuntimeError("Comando falhou.")

    def _confirm(self, message: str) -> bool:
        if self.assume_yes:
            return True
        answer = input(f"{message} [s/N]: ").strip().lower()
        return answer in {"s", "sim", "y", "yes"}


def detect_package_manager() -> str:
    """Detecta um gerenciador de pacotes disponível no sistema."""
    candidates = ["winget", "choco", "brew", "apt", "dnf", "pacman"]
    for candidate in candidates:
        if shutil.which(candidate):
            return candidate
    raise EnvironmentError(
        "Nenhum gerenciador de pacotes encontrado. "
        "Instale winget/choco (Windows), brew (macOS) ou apt/dnf/pacman (Linux)."
    )


def get_tool_id(name: str, manager: str) -> Optional[str]:
    tool = TOOL_CATALOG.get(name.lower())
    if not tool:
        return None
    return tool.get(manager)


def build_install_command(manager: str, tool_id: str) -> List[str]:
    if manager == "winget":
        return ["winget", "install", "--id", tool_id, "-e"]
    if manager == "choco":
        return ["choco", "install", tool_id, "-y"]
    if manager == "brew":
        return ["brew", "install", *tool_id.split()]
    if manager == "apt":
        return ["sudo", "apt", "install", "-y", tool_id]
    if manager == "dnf":
        return ["sudo", "dnf", "install", "-y", tool_id]
    if manager == "pacman":
        return ["sudo", "pacman", "-S", "--noconfirm", tool_id]
    raise ValueError(f"Gerenciador não suportado: {manager}")


def build_uninstall_command(manager: str, tool_id: str) -> List[str]:
    if manager == "winget":
        return ["winget", "uninstall", "--id", tool_id, "-e"]
    if manager == "choco":
        return ["choco", "uninstall", tool_id, "-y"]
    if manager == "brew":
        return ["brew", "uninstall", *tool_id.split()]
    if manager == "apt":
        return ["sudo", "apt", "remove", "-y", tool_id]
    if manager == "dnf":
        return ["sudo", "dnf", "remove", "-y", tool_id]
    if manager == "pacman":
        return ["sudo", "pacman", "-R", "--noconfirm", tool_id]
    raise ValueError(f"Gerenciador não suportado: {manager}")


def run_command(command: List[str]) -> CommandResult:
    """Executa um comando no sistema e retorna o resultado."""
    completed = subprocess.run(
        command,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    return CommandResult(
        code=completed.returncode,
        stdout=completed.stdout.strip(),
        stderr=completed.stderr.strip(),
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Secretario Bot - administre arquivos e ferramentas comuns de devs.",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Assume 'sim' em todas as confirmações.",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list", help="Lista arquivos/pastas.")
    list_parser.add_argument("--path", required=True, help="Caminho a listar.")

    delete_parser = subparsers.add_parser("delete", help="Apaga arquivo/pasta.")
    delete_parser.add_argument("--path", required=True, help="Caminho a apagar.")

    install_parser = subparsers.add_parser(
        "install-tool", help="Instala uma ferramenta comum.")
    install_parser.add_argument(
        "--name",
        required=True,
        help=f"Ferramenta ({', '.join(TOOL_CATALOG.keys())}).",
    )

    uninstall_parser = subparsers.add_parser(
        "uninstall-tool", help="Desinstala uma ferramenta comum.")
    uninstall_parser.add_argument(
        "--name",
        required=True,
        help=f"Ferramenta ({', '.join(TOOL_CATALOG.keys())}).",
    )

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    bot = SecretarioBot(assume_yes=args.yes)

    if args.command == "list":
        items = bot.list_files(Path(args.path).expanduser())
        for item in items:
            print(item)
    elif args.command == "delete":
        bot.delete_path(Path(args.path).expanduser())
    elif args.command == "install-tool":
        bot.install_tool(args.name)
    elif args.command == "uninstall-tool":
        bot.uninstall_tool(args.name)
    else:
        parser.error("Comando não reconhecido.")


if __name__ == "__main__":
    main()
