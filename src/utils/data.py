import json
from pathlib import Path

from matplotlib.figure import Figure

PROJECT_DIR = next(
    p for p in [Path.cwd(), *Path.cwd().parents] if (p / "pyproject.toml").exists()
)


def save_result(path: Path, data: dict) -> None:
    """Speichert ein Ergebnis-Dictionary als JSON-Datei
    Args:
        path: Zielpfad der JSON-Datei, z. B. Path("results/a1.json")
        data: Ergebnisse; Werte müssen JSON-serialisierbar sein
              (numpy-Zahlen vorher mit float() umwandeln)
    """
    path.parent.mkdir(parents=True, exist_ok=True)

    with Path.open(path, "w", encoding="utf-8") as output:
        json.dump(data, output, ensure_ascii=False, indent=2)

    print(f"Schreibe {list(data.keys())} in {path}")


def save_fig(fig: Figure, name: str) -> Path:
    path = PROJECT_DIR / "results" / "plots" / f"{name}.svg"
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight")
    print(f"Plot gespeichert: {path.relative_to(PROJECT_DIR)}")
    return path
