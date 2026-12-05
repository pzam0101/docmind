from __future__ import annotations

import sys

MINIMUM_VC_RUNTIME_VERSION = (14, 44, 35211, 0)
VC_RUNTIME_DOWNLOAD_URL = "https://aka.ms/vs/17/release/vc_redist.x64.exe"


def _installed_vc_runtime_version() -> tuple[int, int, int, int]:
    import winreg

    registry_path = r"SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64"
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            registry_path,
            0,
            winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
        ) as key:
            if not winreg.QueryValueEx(key, "Installed")[0]:
                raise OSError("The x64 runtime is not installed.")
            values = [
                winreg.QueryValueEx(key, name)[0]
                for name in ("Major", "Minor", "Bld", "Rbld")
            ]
    except OSError as exc:
        raise RuntimeError(
            "DocMind cannot determine the installed Microsoft Visual C++ "
            "2015-2022 Redistributable (x64) version. Install or update it "
            f"from {VC_RUNTIME_DOWNLOAD_URL}, then restart DocMind."
        ) from exc
    return (
        int(values[0]),
        int(values[1]),
        int(values[2]),
        int(values[3]),
    )


def check_windows_vc_runtime() -> None:
    if sys.platform != "win32":
        return

    version = _installed_vc_runtime_version()
    if version < MINIMUM_VC_RUNTIME_VERSION:
        installed = ".".join(str(part) for part in version)
        minimum = ".".join(str(part) for part in MINIMUM_VC_RUNTIME_VERSION)
        raise RuntimeError(
            "DocMind cannot safely start ChromaDB with the installed "
            f"Microsoft Visual C++ runtime ({installed}). ChromaDB may "
            "terminate Python during vector writes. Update the Microsoft "
            "Visual C++ 2015-2022 Redistributable (x64) to version "
            f"{minimum} or newer from {VC_RUNTIME_DOWNLOAD_URL}, then "
            "restart DocMind."
        )
