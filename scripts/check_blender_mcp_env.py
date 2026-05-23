#!/usr/bin/env python3
"""
Check whether the local machine is ready for ahujasid/blender-mcp.

Default mode is non-invasive: it checks Python, uv/uvx, Blender discovery,
addon.py location, and whether the BlenderMCP socket is reachable.

Use --deep to also run Blender in background mode. If Blender is not on PATH,
set BLENDER_EXE to the full blender.exe path.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


DEFAULT_HOST = "localhost"
DEFAULT_PORT = 9876


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    hint: str = ""


def run(cmd: list[str], timeout: int = 10) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout.strip()
    except FileNotFoundError:
        return 127, f"not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s: {' '.join(cmd)}"


def parse_version(text: str) -> tuple[int, ...] | None:
    match = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", text)
    if not match:
        return None
    return tuple(int(part) for part in match.groups(default="0"))


def command_version(command: str, args: list[str] | None = None) -> tuple[bool, str]:
    exe = shutil.which(command)
    if not exe and platform.system().lower() == "windows":
        user_local = Path.home() / ".local" / "bin" / f"{command}.exe"
        if user_local.exists():
            exe = str(user_local)
    if not exe:
        return False, f"{command} is not on PATH"
    code, output = run([exe, *(args or ["--version"])])
    if code != 0:
        return False, output or f"{command} exited with code {code}"
    first_line = output.splitlines()[0] if output else exe
    return True, first_line


def candidate_blender_paths() -> Iterable[Path]:
    env_path = os.environ.get("BLENDER_EXE")
    if env_path:
        yield Path(env_path)

    which_blender = shutil.which("blender")
    if which_blender:
        yield Path(which_blender)

    if platform.system().lower() == "windows":
        yield from registry_blender_paths()

        roots = [
            Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")),
            Path(os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")),
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs",
        ]
        patterns = [
            "Blender Foundation/Blender*/blender.exe",
            "Blender*/blender.exe",
        ]
        for root in roots:
            if root and root.exists():
                for pattern in patterns:
                    yield from root.glob(pattern)
    else:
        for path in ["/Applications/Blender.app/Contents/MacOS/Blender", "/usr/bin/blender", "/usr/local/bin/blender"]:
            yield Path(path)


def registry_blender_paths() -> Iterable[Path]:
    try:
        import winreg
    except ImportError:
        return

    uninstall_roots = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    for hive, root in uninstall_roots:
        try:
            with winreg.OpenKey(hive, root) as root_key:
                subkey_count = winreg.QueryInfoKey(root_key)[0]
                for index in range(subkey_count):
                    try:
                        subkey_name = winreg.EnumKey(root_key, index)
                        with winreg.OpenKey(root_key, subkey_name) as subkey:
                            display_name = read_registry_value(subkey, "DisplayName")
                            if not display_name or "blender" not in display_name.lower():
                                continue
                            install_location = read_registry_value(subkey, "InstallLocation")
                            display_icon = read_registry_value(subkey, "DisplayIcon")
                            if install_location:
                                yield Path(install_location) / "blender.exe"
                            if display_icon:
                                icon_path = display_icon.split(",")[0].strip('"')
                                yield Path(icon_path)
                    except OSError:
                        continue
        except OSError:
            continue


def read_registry_value(key: object, name: str) -> str | None:
    try:
        import winreg

        value, _value_type = winreg.QueryValueEx(key, name)
    except OSError:
        return None
    return str(value) if value else None


def find_blender() -> Path | None:
    seen: set[Path] = set()
    candidates = []
    for candidate in candidate_blender_paths():
        candidate = candidate.expanduser()
        if candidate in seen:
            continue
        seen.add(candidate)
        if candidate.exists() and candidate.is_file():
            candidates.append(candidate)

    if not candidates:
        return None

    def sort_key(path: Path) -> tuple[tuple[int, ...], str]:
        version = parse_version(str(path)) or (0,)
        return version, str(path)

    return sorted(candidates, key=sort_key, reverse=True)[0]


def check_python() -> Check:
    version = sys.version_info
    ok = version >= (3, 10)
    detail = f"{sys.executable} ({version.major}.{version.minor}.{version.micro})"
    hint = "" if ok else "Install Python 3.10+ or run this script with a newer Python."
    return Check("Python >= 3.10", ok, detail, hint)


def check_uv() -> list[Check]:
    checks = []
    ok, detail = command_version("uv")
    checks.append(
        Check(
            "uv on PATH",
            ok,
            detail,
            "Install uv: powershell -c \"irm https://astral.sh/uv/install.ps1 | iex\"",
        )
    )

    ok, detail = command_version("uvx")
    checks.append(
        Check(
            "uvx on PATH",
            ok,
            detail,
            "Make sure %USERPROFILE%\\.local\\bin is on your User PATH, then restart the terminal/IDE.",
        )
    )
    return checks


def check_blender(deep: bool) -> list[Check]:
    blender = find_blender()
    if not blender:
        return [
            Check(
                "Blender executable",
                False,
                "not found",
                "Set BLENDER_EXE to the full path of blender.exe, or add Blender to PATH.",
            )
        ]

    checks = [Check("Blender executable", True, str(blender))]
    code, output = run([str(blender), "--version"], timeout=15)
    ok = code == 0
    first_line = output.splitlines()[0] if output else f"exit code {code}"
    version = parse_version(first_line)
    version_ok = bool(version and version >= (3, 0, 0))
    checks.append(
        Check(
            "Blender >= 3.0",
            ok and version_ok,
            first_line,
            "Install Blender 3.0+; Blender 4.x is fine.",
        )
    )

    if deep:
        expr = "import bpy; print('BLENDER_PY_OK', bpy.app.version_string)"
        code, output = run([str(blender), "--background", "--python-expr", expr], timeout=45)
        checks.append(
            Check(
                "Blender background Python",
                code == 0 and "BLENDER_PY_OK" in output,
                output.splitlines()[-1] if output else f"exit code {code}",
                "If this fails, Blender may need GUI dependencies or a clean reinstall.",
            )
        )
    return checks


def check_addon() -> Check:
    addon_env = os.environ.get("BLENDER_MCP_ADDON")
    candidates = []
    if addon_env:
        candidates.append(Path(addon_env))
    candidates.extend(
        [
            Path.cwd() / "addon.py",
            Path.cwd() / "vendor" / "blender-mcp" / "addon.py",
            Path.home() / "Downloads" / "addon.py",
        ]
    )

    for candidate in candidates:
        candidate = candidate.expanduser()
        if candidate.exists() and candidate.is_file():
            try:
                text = candidate.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                text = ""
            if "Blender MCP" in text or "BlenderMCP" in text:
                return Check("BlenderMCP addon.py", True, str(candidate))
            return Check("BlenderMCP addon.py", False, f"found unrelated file: {candidate}")

    return Check(
        "BlenderMCP addon.py",
        False,
        "not found",
        "Download https://raw.githubusercontent.com/ahujasid/blender-mcp/main/addon.py and set BLENDER_MCP_ADDON.",
    )


def check_blender_socket(deep: bool) -> Check:
    host = os.environ.get("BLENDER_HOST", DEFAULT_HOST)
    port = int(os.environ.get("BLENDER_PORT", str(DEFAULT_PORT)))
    address = f"{host}:{port}"

    try:
        with socket.create_connection((host, port), timeout=2) as sock:
            if not deep:
                return Check("BlenderMCP socket", True, f"{address} is reachable")

            payload = json.dumps({"type": "get_scene_info", "params": {}}).encode("utf-8")
            sock.sendall(payload)
            sock.settimeout(10)
            data = sock.recv(8192)
            parsed = json.loads(data.decode("utf-8"))
            status = parsed.get("status", "unknown")
            return Check("BlenderMCP get_scene_info", status != "error", f"status={status}")
    except Exception as exc:
        return Check(
            "BlenderMCP socket",
            False,
            f"{address} is not reachable ({exc})",
            "Open Blender, enable the addon, press N in the viewport, open BlenderMCP, then click Connect to Claude.",
        )


def print_report(checks: list[Check]) -> int:
    width = max(len(check.name) for check in checks)
    failures = 0
    print("Blender MCP environment check\n")
    for check in checks:
        marker = "OK" if check.ok else "FAIL"
        print(f"[{marker:4}] {check.name:<{width}}  {check.detail}")
        if not check.ok:
            failures += 1
            if check.hint:
                print(f"       hint: {check.hint}")
    print()
    if failures:
        print(f"{failures} check(s) need attention.")
        return 1
    print("All checks passed.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deep", action="store_true", help="Run Blender background Python and query get_scene_info over the socket.")
    args = parser.parse_args()

    checks: list[Check] = []
    checks.append(check_python())
    checks.extend(check_uv())
    checks.extend(check_blender(args.deep))
    checks.append(check_addon())
    checks.append(check_blender_socket(args.deep))
    return print_report(checks)


if __name__ == "__main__":
    raise SystemExit(main())
