"""Atualizacao automatica do launcher pelas releases do GitHub. Nunca mexe em game/ nem nos saves."""
import hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

API = "https://api.github.com/repos/Redexs007/mmx5/releases/latest"
ASSET = "mmx5-windows.zip" if os.name == "nt" else "mmx5-linux.zip"
PROTECTED = {"game", "mods-jogo", "project", ".git"}


def _env():
    env = dict(os.environ)
    if getattr(sys, "frozen", False) and os.name != "nt":
        env.pop("LD_LIBRARY_PATH", None)
        if "LD_LIBRARY_PATH_ORIG" in env:
            env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
    return env


def _curl(*args) -> bytes:
    return subprocess.run(["curl", "-fsSL", *args], check=True, capture_output=True, env=_env(),
                          creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout


def version(tag: str) -> tuple:
    return tuple(int(x) for x in tag.strip().lstrip("vV").split("."))


def check(current: str):
    """Devolve {versao, notas, url, sha} se houver versao nova com o pacote deste sistema."""
    rel = json.loads(_curl("--max-time", "15", API))
    if version(rel["tag_name"]) <= version(current):
        return None
    for a in rel.get("assets", []):
        if a["name"] == ASSET:
            return {"versao": rel["tag_name"].lstrip("vV"), "notas": rel.get("body") or "",
                    "url": a["browser_download_url"], "sha": (a.get("digest") or "").removeprefix("sha256:")}
    return None


def apply(zip_path: Path, base: Path) -> None:
    """Troca os arquivos; se algo falhar, devolve os antigos."""
    done = []
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(zip_path) as z:
        z.extractall(tmp)
        top = list(Path(tmp).iterdir())
        root = top[0] if len(top) == 1 and top[0].is_dir() else Path(tmp)
        try:
            for src in sorted(root.rglob("*")):
                rel = src.relative_to(root)
                if not src.is_file() or rel.parts[0] in PROTECTED:
                    continue
                dst = base / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                old = None
                if dst.exists():  # renomear funciona mesmo com o programa aberto
                    old = dst.with_name(dst.name + ".old")
                    os.replace(dst, old)
                done.append((dst, old))
                shutil.copy2(src, dst)
                if os.name != "nt" and (src.suffix == ".sh" or rel.name.startswith("MegaManX5-")):
                    dst.chmod(0o755)
        except OSError:
            for dst, old in reversed(done):
                if old:
                    os.replace(old, dst)
                else:
                    dst.unlink(missing_ok=True)
            raise


def cleanup(base: Path) -> None:
    for p in [*base.glob("*.old"), *(base / "launcher").rglob("*.old")]:
        try:
            p.unlink()
        except OSError:
            pass


def update(info: dict, base: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        z = Path(tmp) / ASSET
        _curl("--retry", "3", "-o", str(z), info["url"])
        if info["sha"] and hashlib.sha256(z.read_bytes()).hexdigest() != info["sha"]:
            raise RuntimeError("O download veio corrompido. Tente de novo.")
        apply(z, base)
