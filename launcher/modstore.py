"""Loja de mods: baixa o patch, aplica numa COPIA do disco e compila um jogo separado."""
import hashlib, json, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path


def catalog(base: Path) -> list:
    return json.loads((base / "catalogo.json").read_text(encoding="utf-8"))


def mod_dir(base: Path, mid: str) -> Path:
    return base / "mods-jogo" / mid


def installed(base: Path, mid: str) -> bool:
    return (mod_dir(base, mid) / "ok").exists()


def active(base: Path) -> str:
    try:
        mid = (base / "mods-jogo" / "ativo").read_text().strip()
    except OSError:
        return ""
    return mid if mid and installed(base, mid) else ""


def set_active(base: Path, mid: str) -> None:
    (base / "mods-jogo").mkdir(exist_ok=True)
    (base / "mods-jogo" / "ativo").write_text(mid)


def disc_bin(disc: Path) -> Path:
    if disc.suffix.lower() != ".cue":
        return disc
    names = re.findall(r'FILE\s+"(.+?)"', disc.read_text(errors="replace"))
    if len(names) != 1:
        raise RuntimeError("O disco precisa ter um único arquivo .bin.")
    return disc.parent / names[0]


def md5(p: Path) -> str:
    h = hashlib.md5()
    with open(p, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def extract(src: Path, dst: Path) -> Path:
    """Devolve o .xdelta de um .xdelta, .zip ou .7z."""
    if src.suffix.lower() == ".xdelta":
        return src
    if src.suffix.lower() == ".zip":
        with zipfile.ZipFile(src) as z:
            z.extractall(dst)
    else:
        import py7zr
        with py7zr.SevenZipFile(src) as z:
            z.extractall(dst)
    found = sorted(dst.rglob("*.xdelta"), key=lambda p: p.stat().st_size, reverse=True)
    if not found:
        raise RuntimeError("Não há arquivo .xdelta nesse pacote.")
    print("Usando o patch:", found[0].name, flush=True)
    return found[0]


def apply(source: Path, patch: Path, out: Path) -> None:
    exe = "xdelta3.exe" if os.name == "nt" else "xdelta3"
    options = [shutil.which(exe), Path(getattr(sys, "_MEIPASS", "")) / exe,
               Path(os.environ.get("MSYS2_ROOT", "C:/msys64")) / "mingw64/bin" / exe]
    tool = next((str(p) for p in options if p and Path(p).is_file()), None)
    if tool:
        subprocess.run([tool, "-d", "-f", "-s", str(source), str(patch), str(out)], check=True)
    else:
        import pyxdelta
        if not pyxdelta.decode(str(source), str(patch), str(out)):
            raise RuntimeError("Falha ao aplicar o patch. Instale o xdelta3 e tente de novo.")


def install(base: Path, mid: str, disc: Path, build, file: str = "") -> None:
    """build(cue, env) compila o jogo e devolve o código de saída."""
    mod = next(m for m in catalog(base) if m["id"] == mid)
    source = disc_bin(disc)
    print("Conferindo o disco...", flush=True)
    if mod.get("md5") and md5(source) != mod["md5"]:
        raise RuntimeError("Este patch exige o Mega Man X5 (USA) original, sem alterações.")
    d = mod_dir(base, mid)
    d.mkdir(parents=True, exist_ok=True)
    (d / "ok").unlink(missing_ok=True)
    if not file:
        file = str(d / "download.7z")
        print("Baixando o patch...", flush=True)
        subprocess.run(["curl", "-fL", "--retry", "3", "-sS", "-o", file, mod["url"]], check=True)
    patched = d / "disco.bin"
    print("Aplicando o patch numa cópia do disco...", flush=True)
    apply(source, extract(Path(file), d / "patch"), patched)
    cue = d / "disco.cue"
    cue.write_text('FILE "disco.bin" BINARY\n  TRACK 01 MODE2/2352\n    INDEX 01 00:00:00\n')
    print("Compilando o jogo modificado (demora)...", flush=True)
    game = d / "game"
    if build(cue, {"OUT_DIR": str(game), "PROJECT_DIR": str(d / "project")}) != 0:
        raise RuntimeError("A compilação do jogo modificado falhou.")
    old = base / "game"
    for name in ("input.ini", "settings.toml"):
        if (old / name).exists():
            shutil.copy2(old / name, game / name)
    if (old / "saves").exists() and not (game / "saves").exists():
        shutil.copytree(old / "saves", game / "saves")
    cfg = game / "settings.toml"
    text = cfg.read_text(encoding="utf-8") if cfg.exists() else '[disc]\npath = ""\n'
    line = f'path = "{cue.as_posix()}"'
    text, n = re.subn(r'(\[disc\][^\[]*?)path\s*=.*', lambda m: m[1] + line, text)
    cfg.write_text(text if n else text + f"\n[disc]\n{line}\n", encoding="utf-8")
    (d / "ok").touch()
    print("Pronto! Ative o mod na loja.", flush=True)
