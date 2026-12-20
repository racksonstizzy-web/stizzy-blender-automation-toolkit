"""Pure Python policy and filesystem helpers for SBAT (MIT)."""

from dataclasses import dataclass
import json
from pathlib import Path

VERSION = "0.1.0"
MIN_BLENDER = (4, 2, 0)


@dataclass(frozen=True)
class Profile:
    resolution_percent: int
    cycles_samples: int
    eevee_samples: int
    subdivision: int
    persistent_data: bool | None = None


PROFILES = {
    "preview": Profile(50, 16, 16, 1, False),
    "low-vram": Profile(60, 32, 32, 1, False),
    "balanced": Profile(75, 64, 64, 2),
}

PROJECT_DIRS = (
    "assets/characters", "assets/environments", "assets/props",
    "assets/materials", "assets/textures", "scenes", "shots",
    "renders", "reports", "cache", "references",
)


def new_file(path: str | Path, suffix: str) -> Path:
    """Validate a new output path without replacing an existing entry."""
    raw = Path(path).expanduser()
    if raw.suffix.lower() != suffix:
        raise ValueError(f"Expected a {suffix} output: {raw}")
    if raw.exists() or raw.is_symlink():
        raise FileExistsError(f"Refusing to overwrite: {raw}")
    result = raw.resolve()
    if not result.parent.is_dir():
        raise ValueError(f"Output directory does not exist: {result.parent}")
    return result


def input_blend(path: str | Path) -> Path:
    result = Path(path).expanduser().resolve(strict=True)
    if not result.is_file() or result.suffix.lower() != ".blend":
        raise ValueError(f"Expected an existing .blend file: {result}")
    return result


def write_json(path: str | Path, data: dict) -> Path:
    result = new_file(path, ".json")
    with result.open("x", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False, allow_nan=False)
        handle.write("\n")
    return result


def init_project(path: str | Path) -> list[Path]:
    """Create missing project folders; never write into a symlinked child."""
    raw = Path(path).expanduser()
    if raw.is_symlink():
        raise ValueError(f"Refusing symlinked project root: {raw}")
    root = raw.resolve()
    # Preflight all existing entries so path conflicts fail before modification.
    for rel in ("", *PROJECT_DIRS):
        target = root
        for piece in Path(rel).parts:
            target = target / piece
            if target.is_symlink():
                raise ValueError(f"Refusing symlinked project directory: {target}")
            if target.exists() and not target.is_dir():
                raise NotADirectoryError(str(target))
        if target.exists() and not target.is_dir():
            raise NotADirectoryError(str(target))
    root.mkdir(parents=True, exist_ok=True)
    created = []
    for rel in PROJECT_DIRS:
        target = root / rel
        if not target.exists():
            target.mkdir(parents=True, exist_ok=True)
            created.append(target)
    return created


def capped(current: int, maximum: int) -> int:
    """A positive upper bound never increases an existing setting."""
    if current < 0 or maximum < 0:
        raise ValueError("Settings must be nonnegative")
    return min(current, maximum)


def rgba8_mib(width: int, height: int) -> float:
    return round(max(0, width) * max(0, height) * 4 / 1024**2, 3)


def profile_dict(name: str) -> dict:
    from dataclasses import asdict
    return asdict(PROFILES[name])
