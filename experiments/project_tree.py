import fnmatch
from pathlib import Path


def get_project_root(marker: str = "pyproject.toml") -> Path:
    current = Path(__file__).resolve() if "__file__" in globals() else Path.cwd().resolve()
    for parent in [current, *current.parents]:
        if (parent / marker).exists():
            return parent
    return Path.cwd().resolve()


def read_gitignore(gitignore_path: Path) -> list[str]:
    if not gitignore_path.exists():
        print(f"Warning: No .gitignore found at {gitignore_path}")
        return []

    raw_bytes = gitignore_path.read_bytes()
    # Handle Windows PowerShell UTF-16LE / UTF-16BE files automatically
    if raw_bytes.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" in raw_bytes[:20]:
        text = raw_bytes.decode("utf-16")
    else:
        text = raw_bytes.decode("utf-8-sig")

    patterns = []
    for line in text.splitlines():
        clean = line.split("#", 1)[0].strip()
        if clean:
            patterns.append(clean)
    return patterns


def list_files(startpath: str | Path | None = None) -> None:
    root_dir = get_project_root()
    raw_patterns = read_gitignore(root_dir / ".gitignore")

    ignore_patterns = {".git", ".gitignore", ".claude"}
    for p in raw_patterns:
        p = p.removeprefix("**/").strip("/")
        if p:
            ignore_patterns.add(p)

    def is_ignored(name: str) -> bool:
        return any(fnmatch.fnmatch(name, pattern) for pattern in ignore_patterns)

    target_path = root_dir if startpath is None else Path(startpath).resolve()

    def _walk_tree(current_dir: Path, depth: int = 0) -> None:
        entries = sorted(
            (p for p in current_dir.iterdir() if not is_ignored(p.name)),
            key=lambda p: (not p.is_dir(), p.name.lower()),
        )
        spacer = "    " * depth
        for entry in entries:
            if entry.is_dir():
                print(f"{spacer}├── {entry.name}/")
                _walk_tree(entry, depth + 1)
            else:
                print(f"{spacer}├── {entry.name}")

    print(f"{target_path.name}/")
    _walk_tree(target_path)


if __name__ == "__main__":
    list_files()
