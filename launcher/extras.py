"""Relatorio de problema, verificador de dependencias e fogos de ano novo."""
import datetime, math, os, platform, random, shutil, time, zipfile
from pathlib import Path
from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget


def report(base: Path, game: Path, version: str) -> Path:
    """Zip so com logs (sem save e sem disco); o nome do usuario e apagado."""
    out = base / f"relatorio-{time.strftime('%Y%m%d-%H%M%S')}.zip"
    home = str(Path.home())
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("sistema.txt", f"Launcher {version}\n{platform.platform()}\n" + "\n".join(missing()))
        for p in (game / "last_run.log", base / "mods-jogo" / "instalacao.log"):
            if p.is_file():
                text = p.read_text(encoding="utf-8", errors="replace")[-200000:]
                z.writestr(p.name, text.replace(home, "~").replace(home.replace("\\", "/"), "~"))
    return out


def missing() -> list:
    """Nomes do que falta para compilar o jogo."""
    if os.name != "nt":
        return [t for t in ("git", "cmake", "ninja", "gcc", "python3", "curl") if not shutil.which(t)]
    root = Path(os.environ.get("MSYS2_ROOT", "C:/msys64"))
    if not (root / "usr/bin/bash.exe").exists():
        return ["MSYS2 (instale de msys2.org em C:\\msys64)"]
    tools = {"git": "usr/bin", "gcc": "mingw64/bin", "cmake": "mingw64/bin", "ninja": "mingw64/bin",
             "pkgconf": "mingw64/bin", "python": "mingw64/bin", "xdelta3": "mingw64/bin"}
    return [t for t, d in tools.items()
            if not (root / d / f"{t}.exe").exists() and not (t == "git" and (root / "mingw64/bin/git.exe").exists())]


def is_new_year() -> bool:
    d = datetime.date.today()
    return (d.month == 12 and d.day >= 20) or (d.month == 1 and d.day <= 15)


class Fireworks(QWidget):
    """Fogos por 8 segundos; nao bloqueia os cliques."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.resize(parent.size())
        self.sparks, self.ticks = [], 0
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.step)
        self.timer.start(33)
        self.show()
        self.raise_()

    def step(self):
        self.ticks += 1
        if self.ticks % 12 == 1 and self.ticks < 200:
            x, y = random.uniform(.1, .9) * self.width(), random.uniform(.1, .5) * self.height()
            color = QColor.fromHsv(random.randrange(360), 200, 255)
            for i in range(44):
                a, v = i * math.tau / 44, random.uniform(2, 6)
                self.sparks.append([x, y, v * math.cos(a), v * math.sin(a), 40, color])
        for s in self.sparks:
            s[0] += s[2]
            s[1] += s[3]
            s[3] += .12
            s[4] -= 1
        self.sparks = [s for s in self.sparks if s[4] > 0]
        self.update()
        if self.ticks > 240:
            self.timer.stop()
            self.deleteLater()

    def paintEvent(self, _):
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        q.setPen(Qt.NoPen)
        for x, y, _vx, _vy, life, color in self.sparks:
            c = QColor(color)
            c.setAlpha(life * 6)
            q.setBrush(c)
            q.drawEllipse(QPointF(x, y), 3, 3)
