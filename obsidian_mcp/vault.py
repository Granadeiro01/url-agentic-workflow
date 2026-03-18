"""
Vault access: list, read, search, and write markdown files under the vault path.
All paths are relative to the vault root. No path traversal outside vault.
"""

from pathlib import Path


def _vault_note_path(vault_root: Path, relative_path: str) -> Path:
    """Resolve a relative note path; must stay inside vault."""
    # Normalize: no leading slash, use forward slashes
    rel = relative_path.strip().lstrip("/").replace("\\", "/")
    if not rel:
        raise ValueError("Note path cannot be empty")
    if rel.startswith("..") or "/.." in rel:
        raise ValueError("Path must not escape the vault")
    full = (vault_root / rel).resolve()
    if not str(full).startswith(str(vault_root.resolve())):
        raise ValueError("Path must stay inside the vault")
    return full


def _ensure_md_ext(path: Path) -> Path:
    if path.suffix.lower() != ".md":
        return path.with_suffix(path.suffix + ".md")
    return path


def list_notes(vault_root: Path, folder: str = "", recursive: bool = True) -> list[dict]:
    """
    List markdown notes. folder is relative to vault (e.g. "" or "Projects").
    Returns list of {path, name} (path relative to vault).
    """
    base = vault_root
    if folder:
        base = _vault_note_path(vault_root, folder)
        if not base.is_dir():
            return []
    pattern = "**/*.md" if recursive else "*.md"
    out = []
    for p in base.glob(pattern):
        if p.is_file():
            rel = p.relative_to(vault_root)
            out.append({"path": str(rel), "name": p.stem})
    return sorted(out, key=lambda x: x["path"])


def read_note(vault_root: Path, relative_path: str) -> str:
    """Read a note's raw content. relative_path is e.g. 'Projects/foo.md'."""
    p = _vault_note_path(vault_root, relative_path)
    p = _ensure_md_ext(p)
    if not p.exists():
        raise FileNotFoundError(f"Note not found: {relative_path}")
    return p.read_text(encoding="utf-8", errors="replace")


def search_vault(
    vault_root: Path,
    query: str,
    folder: str = "",
    case_sensitive: bool = False,
) -> list[dict]:
    """
    Full-text search in note contents. query is plain text (regex not used).
    Returns list of {path, snippet} where snippet is a short context line.
    """
    base = vault_root
    if folder:
        base = _vault_note_path(vault_root, folder)
        if not base.is_dir():
            return []
    q = query.strip()
    if not q:
        return []
    needle = q if case_sensitive else q.lower()
    out = []
    for p in base.rglob("*.md"):
        if not p.is_file():
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = p.relative_to(vault_root)
        for line in text.splitlines():
            if not line.strip():
                continue
            hay = line if case_sensitive else line.lower()
            if needle in hay:
                snippet = line.strip()[:200]
                out.append({"path": str(rel), "snippet": snippet})
                break
    return sorted(out, key=lambda x: x["path"])


def create_note(vault_root: Path, relative_path: str, content: str) -> str:
    """Create a new note. Fails if file already exists."""
    p = _vault_note_path(vault_root, relative_path)
    p = _ensure_md_ext(p)
    if p.exists():
        raise FileExistsError(f"Note already exists: {relative_path}")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return str(p.relative_to(vault_root))


def append_to_note(vault_root: Path, relative_path: str, content: str) -> None:
    """Append content to the end of a note. Creates file if missing."""
    p = _vault_note_path(vault_root, relative_path)
    p = _ensure_md_ext(p)
    existing = p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""
    new_content = existing.rstrip() + "\n\n" + content.strip() + "\n"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(new_content, encoding="utf-8")


def update_note(vault_root: Path, relative_path: str, content: str) -> None:
    """Overwrite a note entirely. Fails if file does not exist."""
    p = _vault_note_path(vault_root, relative_path)
    p = _ensure_md_ext(p)
    if not p.exists():
        raise FileNotFoundError(f"Note not found: {relative_path}")
    p.write_text(content, encoding="utf-8")
