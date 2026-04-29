import multiprocessing
import sys


def main() -> int:
    try:
        from gui.app import main as run_gui
    except ModuleNotFoundError as exc:
        if exc.name == "tkinter":
            print(
                "Tkinter não está instalado neste Python.\n\n"
                "No Ubuntu/Debian/WSL, instale com:\n"
                "  sudo apt update\n"
                "  sudo apt install -y python3-tk\n\n"
                "Depois rode novamente:\n"
                "  source .venv/bin/activate\n"
                "  pip install -r requirements.txt\n"
                "  python -m playwright install chromium\n"
                "  python main.py",
                file=sys.stderr,
            )
            return 1
        raise

    run_gui()
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
