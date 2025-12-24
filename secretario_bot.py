#!/usr/bin/env python3
"""Secretario Bot: CLI para administrar arquivos e ferramentas de desenvolvedor.

Funcionalidades principais:
- Gerenciar arquivos/pastas (listar, criar, copiar, mover, deletar).
- Instalar e desinstalar ferramentas comuns de programação.

O bot tenta detectar automaticamente o gerenciador de pacotes disponível
(winget/choco no Windows, brew no macOS, apt/dnf/pacman no Linux).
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
from typing import Iterable


COMMON_TOOLS = {
    "git": "Controle de versão",
    "python": "Interpretador Python",
    "node": "Node.js (JavaScript runtime)",
    "go": "Go (Golang)",
    "docker": "Docker Engine",
    "docker-compose": "Docker Compose",
    "vscode": "Visual Studio Code",
    "curl": "Ferramenta de download HTTP",
    "wget": "Download de arquivos",
    "ripgrep": "Busca rápida em arquivos (rg)",
}


@dataclass
class PackageManager:
    name: str
    install_cmd: list[str]
    uninstall_cmd: list[str]
    update_cmd: list[str] | None = None

    def install(self, packages: Iterable[str]) -> int:
        return run_command(self.install_cmd + list(packages))

    def uninstall(self, packages: Iterable[str]) -> int:
        return run_command(self.uninstall_cmd + list(packages))

    def update(self) -> int:
        if not self.update_cmd:
            print("Este gerenciador não exige atualização explícita.")
            return 0
        return run_command(self.update_cmd)


def run_command(cmd: list[str]) -> int:
    """Executa um comando do sistema exibindo-o antes."""
    print(f"\n▶ Executando: {' '.join(cmd)}")
    try:
        return subprocess.call(cmd)
    except FileNotFoundError:
        print("Comando não encontrado. Verifique se o gerenciador está instalado.")
        return 1


def detect_package_manager() -> PackageManager | None:
    """Detecta o gerenciador de pacotes disponível no sistema."""
    system = platform.system().lower()

    candidates: list[PackageManager] = []
    if system == "windows":
        candidates = [
            PackageManager("winget", ["winget", "install"], ["winget", "uninstall"], ["winget", "upgrade", "--all"]),
            PackageManager("choco", ["choco", "install", "-y"], ["choco", "uninstall", "-y"], ["choco", "upgrade", "all", "-y"]),
        ]
    elif system == "darwin":
        candidates = [
            PackageManager("brew", ["brew", "install"], ["brew", "uninstall"], ["brew", "update"]),
        ]
    else:
        candidates = [
            PackageManager("apt", ["sudo", "apt", "install", "-y"], ["sudo", "apt", "remove", "-y"], ["sudo", "apt", "update"]),
            PackageManager("dnf", ["sudo", "dnf", "install", "-y"], ["sudo", "dnf", "remove", "-y"], ["sudo", "dnf", "check-update"]),
            PackageManager("pacman", ["sudo", "pacman", "-S", "--noconfirm"], ["sudo", "pacman", "-R", "--noconfirm"], ["sudo", "pacman", "-Syu"]),
        ]

    for manager in candidates:
        if shutil.which(manager.name):
            return manager

    return None


def confirm_action(message: str) -> bool:
    """Confirma uma ação potencialmente destrutiva."""
    answer = input(f"{message} (s/N): ").strip().lower()
    return answer == "s"


def list_files(path: Path) -> None:
    if not path.exists():
        print("Caminho não encontrado.")
        return
    if path.is_file():
        print(path)
        return
    for item in sorted(path.iterdir()):
        prefix = "[DIR]" if item.is_dir() else "     "
        print(f"{prefix} {item}")


def create_folder(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    print(f"Pasta criada: {path}")


def delete_path(path: Path) -> None:
    if not path.exists():
        print("Nada para deletar.")
        return
    if not confirm_action(f"Tem certeza que deseja apagar '{path}'?"):
        print("Ação cancelada.")
        return
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()
    print("Remoção concluída.")


def move_path(source: Path, destination: Path) -> None:
    if not source.exists():
        print("Origem não encontrada.")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source), str(destination))
    print(f"Movido para: {destination}")


def copy_path(source: Path, destination: Path) -> None:
    if not source.exists():
        print("Origem não encontrada.")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir():
        shutil.copytree(source, destination, dirs_exist_ok=True)
    else:
        shutil.copy2(source, destination)
    print(f"Copiado para: {destination}")


def install_tools(manager: PackageManager, tools: Iterable[str]) -> None:
    if not tools:
        print("Nenhuma ferramenta especificada.")
        return
    manager.update()
    manager.install(tools)


def uninstall_tools(manager: PackageManager, tools: Iterable[str]) -> None:
    if not tools:
        print("Nenhuma ferramenta especificada.")
        return
    if not confirm_action("Deseja realmente desinstalar os itens selecionados?"):
        print("Ação cancelada.")
        return
    manager.uninstall(tools)


def print_common_tools() -> None:
    print("Ferramentas comuns disponíveis:")
    for tool, description in COMMON_TOOLS.items():
        print(f"- {tool}: {description}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Secretario Bot: administra arquivos e instala ferramentas para devs.",
    )
    subparsers = parser.add_subparsers(dest="command")

    files_parser = subparsers.add_parser("files", help="Operações de arquivos")
    files_sub = files_parser.add_subparsers(dest="files_command")

    list_parser = files_sub.add_parser("list", help="Listar arquivos/pastas")
    list_parser.add_argument("path", nargs="?", default=".", help="Caminho a listar")

    mkdir_parser = files_sub.add_parser("mkdir", help="Criar pasta")
    mkdir_parser.add_argument("path", help="Caminho da pasta")

    delete_parser = files_sub.add_parser("delete", help="Apagar arquivo/pasta")
    delete_parser.add_argument("path", help="Caminho a apagar")

    move_parser = files_sub.add_parser("move", help="Mover arquivo/pasta")
    move_parser.add_argument("source", help="Origem")
    move_parser.add_argument("destination", help="Destino")

    copy_parser = files_sub.add_parser("copy", help="Copiar arquivo/pasta")
    copy_parser.add_argument("source", help="Origem")
    copy_parser.add_argument("destination", help="Destino")

    tools_parser = subparsers.add_parser("tools", help="Instalar/Desinstalar ferramentas")
    tools_sub = tools_parser.add_subparsers(dest="tools_command")

    tools_list_parser = tools_sub.add_parser("list", help="Listar ferramentas comuns")
    tools_list_parser.set_defaults(func=lambda _: print_common_tools())

    install_parser = tools_sub.add_parser("install", help="Instalar ferramentas")
    install_parser.add_argument("tools", nargs="+", help="Lista de ferramentas")

    uninstall_parser = tools_sub.add_parser("uninstall", help="Desinstalar ferramentas")
    uninstall_parser.add_argument("tools", nargs="+", help="Lista de ferramentas")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return

    if args.command == "files":
        if args.files_command == "list":
            list_files(Path(args.path))
        elif args.files_command == "mkdir":
            create_folder(Path(args.path))
        elif args.files_command == "delete":
            delete_path(Path(args.path))
        elif args.files_command == "move":
            move_path(Path(args.source), Path(args.destination))
        elif args.files_command == "copy":
            copy_path(Path(args.source), Path(args.destination))
        else:
            parser.print_help()
    elif args.command == "tools":
        if args.tools_command == "list":
            print_common_tools()
            return
        manager = detect_package_manager()
        if not manager:
            print("Nenhum gerenciador de pacotes compatível encontrado.")
            sys.exit(1)
        if args.tools_command == "install":
            install_tools(manager, args.tools)
        elif args.tools_command == "uninstall":
            uninstall_tools(manager, args.tools)
        else:
            parser.print_help()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
