"""Apply repository keybindings each time the container starts.

Extensions are installed declaratively via ``customizations.vscode.extensions``.
"""

from pathlib import Path
import shutil

_KEYBINDINGS_SOURCE = Path("/workspace/.devcontainer/keybindings.json")
_KEYBINDINGS_TARGET = (
    Path.home() / ".vscode-server" / "data" / "Machine" / "keybindings.json"
)


def main() -> None:
    """Copy the keybindings into the machine-scoped VS Code Server profile."""
    if not _KEYBINDINGS_SOURCE.is_file():
        return
    _KEYBINDINGS_TARGET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(_KEYBINDINGS_SOURCE, _KEYBINDINGS_TARGET)


if __name__ == "__main__":
    main()
