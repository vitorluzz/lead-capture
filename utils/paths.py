from pathlib import Path
import sys


def app_base_dir() -> Path:
    """Folder where user-editable files and outputs should live."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def bundled_resource_path(*parts: str) -> Path:
    """Path for files bundled by PyInstaller or available in the project root."""
    base = Path(getattr(sys, "_MEIPASS", app_base_dir()))
    return base.joinpath(*parts)


def resolve_app_path(path_value: str | Path) -> Path:
    path = Path(path_value).expanduser()
    if path.is_absolute():
        return path
    return app_base_dir() / path
