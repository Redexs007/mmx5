"""Backup dos saves, guardado FORA da pasta do jogo (sobrevive a atualizacoes)."""
import hashlib
import os
import time
import zipfile
from pathlib import Path

KEEP_AUTO = 30
CARDS = ("*.mcd", "*.mcr")


def backup_dir() -> Path:
    data = os.environ.get("LOCALAPPDATA" if os.name == "nt" else "XDG_DATA_HOME") or Path.home() / ".local/share"
    return Path(data) / "MegaManX5Recomp" / "backups"


def save_files(game: Path) -> list:
    """game/saves/** (onde o runtime grava) + memory cards soltos em game/."""
    found = {f for f in (game / "saves").rglob("*") if f.is_file()}
    found |= {f for p in CARDS for f in game.glob(p) if f.is_file()}
    return sorted(found)


def has_card(game: Path) -> bool:
    return any(f.suffix.lower() in (".mcd", ".mcr") for f in save_files(game))


def _digest(items) -> str:
    h = hashlib.sha256()
    for name, data in sorted(items):
        h.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    return h.hexdigest()


def backups() -> list:
    """Do mais novo para o mais antigo."""
    return sorted(backup_dir().glob("*.zip"), key=lambda p: p.name, reverse=True)


def backup(game: Path, kind: str = "auto"):
    """Devolve o zip criado, ou None se nao ha save (ou o automatico nao mudou)."""
    if not has_card(game):
        return None
    items = [(f.relative_to(game).as_posix(), f.read_bytes()) for f in save_files(game)]
    digest = _digest(items)
    old = backups()
    if kind == "auto" and old:
        try:
            with zipfile.ZipFile(old[0]) as z:
                if z.comment.decode() == digest:
                    return None
        except (OSError, zipfile.BadZipFile):
            pass
    d = backup_dir()
    d.mkdir(parents=True, exist_ok=True)
    dst = d / f"{time.strftime('%Y%m%d-%H%M%S')}-{time.time_ns() % 10**9:09d}-{kind}.zip"
    tmp = dst.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in items:
            z.writestr(name, data)
        z.comment = digest.encode()
    tmp.replace(dst)
    # so os automaticos sao apagados com o tempo; os manuais ficam para sempre
    for p in [p for p in backups() if p.stem.endswith("-auto")][KEEP_AUTO:]:
        p.unlink(missing_ok=True)
    return dst


def _write(game: Path, items) -> None:
    for name, data in items:
        dst = game / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(dst)


def restore(zip_path: Path, game: Path) -> None:
    with zipfile.ZipFile(zip_path) as z:  # le tudo antes de mexer no save atual
        items = [(n, z.read(n)) for n in z.namelist()
                 if not n.startswith("/") and ".." not in n.split("/") and not n.endswith("/")]
    backup(game, "antes-de-restaurar")
    _write(game, items)


def import_from(folder: Path, game: Path) -> int:
    """Traz o save de uma instalacao antiga (pasta da versao, game/ ou saves/)."""
    for src in (folder / "game", folder, folder.parent):
        if has_card(src):
            break
    else:
        return 0
    if src.resolve() == game.resolve():
        return 0
    items = [(f.relative_to(src).as_posix(), f.read_bytes()) for f in save_files(src)]
    backup(game, "antes-de-importar")
    _write(game, items)
    return len(items)


def label(p: Path) -> str:
    s = p.stem
    kind = s[26:].replace("-", " ")
    return f"{s[6:8]}/{s[4:6]}/{s[:4]}  {s[9:11]}:{s[11:13]}:{s[13:15]}  ({kind})"
