"""Tela 'Configurar teclado': um controle de PS1 desenhado; clique num botao, aperte uma tecla."""
from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer, Signal, QEvent
from PySide6.QtGui import (QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen,
                           QPolygonF, QRadialGradient)
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

import keybinds as kb
from ui_kit import F_MONO, F_PIX, F_UI, GREEN, PANEL_LINE, THEME, SlantButton, chamfer, font

W, H = 780.0, 470.0           # tamanho do desenho (as coordenadas abaixo sao nesse espaco)

LABELS = {
    "up": "Direcional ↑", "down": "Direcional ↓", "left": "Direcional ←", "right": "Direcional →",
    "cross": "✕ Cross", "circle": "○ Circle", "square": "□ Square", "triangle": "△ Triangle",
    "l1": "L1", "r1": "R1", "l2": "L2", "r2": "R2", "start": "START", "select": "SELECT",
}
# onde fica a plaquinha com o nome da tecla de cada botao (centro, em coordenadas do desenho)
CHIPS = {
    "l2": (62, 66), "l1": (52, 104), "r2": (718, 66), "r1": (728, 104),
    "up": (205, 142), "down": (205, 306), "left": (108, 222), "right": (302, 222),
    "triangle": (575, 118), "cross": (575, 330), "square": (462, 222), "circle": (690, 222),
    "select": (338, 296), "start": (442, 296),
}


def _rr(x, y, w, h, r) -> QPainterPath:
    p = QPainterPath()
    p.addRoundedRect(QRectF(x, y, w, h), r, r)
    return p


def _circle(cx, cy, r) -> QPainterPath:
    p = QPainterPath()
    p.addEllipse(QPointF(cx, cy), r, r)
    return p


def _build_shapes() -> tuple[QPainterPath, dict[str, QPainterPath]]:
    body = _rr(90, 118, 600, 214, 72).united(_rr(112, 250, 170, 190, 80)).united(_rr(498, 250, 170, 190, 80))
    cx, cy, t, a = 205.0, 222.0, 38.0, 56.0
    shapes = {
        "l2": _rr(120, 48, 130, 34, 11), "l1": _rr(108, 88, 154, 32, 11),
        "r2": _rr(530, 48, 130, 34, 11), "r1": _rr(518, 88, 154, 32, 11),
        "up": _rr(cx - t / 2, cy - a, t, a - t / 2 + 2, 5), "down": _rr(cx - t / 2, cy + t / 2 - 2, t, a - t / 2 + 2, 5),
        "left": _rr(cx - a, cy - t / 2, a - t / 2 + 2, t, 5), "right": _rr(cx + t / 2 - 2, cy - t / 2, a - t / 2 + 2, t, 5),
        "triangle": _circle(575, 168, 27), "square": _circle(521, 222, 27),
        "circle": _circle(629, 222, 27), "cross": _circle(575, 276, 27),
        "select": _rr(326, 236, 56, 20, 9), "start": _rr(398, 236, 56, 20, 9),
    }
    return body, shapes


BODY, SHAPES = _build_shapes()
DPAD = _rr(205 - 19, 222 - 56, 38, 112, 6).united(_rr(205 - 56, 222 - 19, 112, 38, 6))
FACE_COLORS = {"triangle": QColor("#4fd18b"), "circle": QColor("#ff6262"),
               "cross": QColor("#5aa2ff"), "square": QColor("#ee93d6")}


class PadWidget(QWidget):
    changed = Signal()
    status = Signal(str)

    def __init__(self, ini: kb.KeybindsIni, parent=None):
        super().__init__(parent)
        self.ini = ini
        self.listening: str | None = None
        self.hover: str | None = None
        self.flash: tuple[str, float] | None = None
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMinimumSize(660, 400)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self._t = QTimer(self, interval=33)
        self._t.timeout.connect(self.update)

    def sizeHint(self) -> QSize:
        return QSize(820, 494)

    # ------------------------------------------------------------ geometria
    def _xf(self):
        s = min(self.width() / W, self.height() / H)
        return s, (self.width() - W * s) / 2, (self.height() - H * s) / 2

    def _to_design(self, pos) -> QPointF:
        s, ox, oy = self._xf()
        return QPointF((pos.x() - ox) / s, (pos.y() - oy) / s)

    def _hit(self, pos) -> str | None:
        p = self._to_design(pos)
        for name in ("triangle", "circle", "cross", "square", "up", "down", "left", "right",
                     "start", "select", "l1", "l2", "r1", "r2"):
            if SHAPES[name].contains(p):
                return name
        for name, (cx, cy) in CHIPS.items():       # a plaquinha tambem e' clicavel
            if abs(p.x() - cx) < 32 and abs(p.y() - cy) < 14:
                return name
        return None

    # ------------------------------------------------------------ interacao
    def listen(self, name: str | None) -> None:
        self.listening = name
        if name:
            self.setFocus()
            self.status.emit(f"Aperte a tecla para <b>{LABELS[name]}</b> · "
                             f"<span style='color:#8b94b0'>Esc cancela · Delete deixa sem tecla</span>")
            self._t.start()
        else:
            if not self.flash:
                self._t.stop()
        self.update()

    def mouseMoveEvent(self, e):
        h = self._hit(e.position())
        if h != self.hover:
            self.hover = h
            self.setCursor(Qt.PointingHandCursor if h else Qt.ArrowCursor)
            self.update()

    def leaveEvent(self, e):
        self.hover = None
        self.update()

    def mousePressEvent(self, e):
        h = self._hit(e.position())
        if e.button() == Qt.RightButton and h:
            self._assign(h, "None")
        elif e.button() == Qt.LeftButton:
            if h and h != self.listening:
                self.listen(h)
            else:
                self.listen(None)
                self.status.emit("")

    def event(self, ev):
        # enquanto espera uma tecla, nada (Tab, Enter, atalhos) pode ser engolido pelo Qt
        if self.listening and ev.type() == QEvent.ShortcutOverride:
            ev.accept()
            return True
        if self.listening and ev.type() == QEvent.KeyPress and ev.key() in (Qt.Key_Tab, Qt.Key_Backtab):
            self.keyPressEvent(ev)
            return True
        return super().event(ev)

    def keyPressEvent(self, e):
        if not self.listening:
            return super().keyPressEvent(e)
        if e.isAutoRepeat():
            return
        e.accept()
        if e.key() == Qt.Key_Escape:
            self.listen(None)
            self.status.emit("")
            return
        if e.key() == Qt.Key_Delete:
            self._assign(self.listening, "None")
            return
        name = kb.sdl_name_from_event(e.nativeScanCode(), e.key())
        if not name:
            self.status.emit("<span style='color:#ffcc66'>Essa tecla não é reconhecida pelo jogo — "
                             "tente outra.</span>")
            return
        self._assign(self.listening, name)

    def _assign(self, button: str, key: str) -> None:
        affected = self.ini.assign(button, key)
        msg = (f"<span style='color:#58e08a'>{LABELS[button]} = <b>{kb.pretty(key)}</b></span>"
               if key != "None" else f"{LABELS[button]}: sem tecla")
        if affected and affected in LABELS:
            msg += (f" · <span style='color:#ffcc66'>{LABELS[affected]} ficou com "
                    f"<b>{kb.pretty(self.ini.primary[affected])}</b></span>")
        elif affected:
            msg += " · <span style='color:#ffcc66'>(outro botão escondido usava essa tecla e foi solto)</span>"
        self.flash = (button, time.monotonic())
        self.listening = None
        self.status.emit(msg)
        self.changed.emit()
        self._t.start()
        self.update()

    def reset(self) -> None:
        self.ini.reset()
        self.listening = None
        self.status.emit("Teclas restauradas para o padrão (ainda não salvo).")
        self.changed.emit()
        self.update()

    # ------------------------------------------------------------ desenho
    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        acc = QColor(THEME["accent"])
        now = time.monotonic()
        if self.flash and now - self.flash[1] > 0.9:
            self.flash = None
            if not self.listening:
                self._t.stop()
        # fundo do painel
        full = QRectF(0, 0, self.width(), self.height()).adjusted(1, 1, -1, -1)
        p.setPen(QPen(PANEL_LINE, 1))
        p.setBrush(QColor(9, 13, 26, 215))
        p.drawPath(chamfer(full, 18, 18))
        s, ox, oy = self._xf()
        p.translate(ox, oy)
        p.scale(s, s)

        # sombra + corpo do controle
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 90))
        p.save()
        p.translate(0, 9)
        p.drawPath(BODY)
        p.restore()
        g = QLinearGradient(0, 118, 0, 440)
        g.setColorAt(0, QColor("#d4d7de"))
        g.setColorAt(0.55, QColor("#aeb3bf"))
        g.setColorAt(1, QColor("#8b909c"))
        p.setBrush(g)
        p.setPen(QPen(QColor("#5b606c"), 3))
        p.drawPath(BODY)
        # reentrancia central (como o PS1)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(0, 0, 0, 28))
        p.drawPath(_rr(300, 150, 180, 70, 30))
        p.setFont(font(F_PIX, 13, QFont.Normal, False, 2.0))
        p.setPen(QColor(55, 60, 74, 190))
        p.drawText(QRectF(300, 160, 180, 50), Qt.AlignCenter, "MEGA MAN X5")

        # ombros
        for n in ("l2", "l1", "r2", "r1"):
            self._draw_shoulder(p, n, acc, now)
        # direcional
        self._draw_dpad(p, acc, now)
        # botoes de rosto
        for n in ("triangle", "square", "circle", "cross"):
            self._draw_face(p, n, acc, now)
        # start / select
        for n in ("select", "start"):
            self._draw_pill(p, n, acc, now)
        # plaquinhas com as teclas
        for n, (cx, cy) in CHIPS.items():
            self._draw_chip(p, n, cx, cy, acc, now)
        p.end()

    def _state(self, n: str, now: float):
        listening = self.listening == n
        flash = self.flash is not None and self.flash[0] == n
        return listening, self.hover == n, flash

    def _glow(self, p: QPainter, path: QPainterPath, n: str, acc: QColor, now: float) -> None:
        listening, hover, flash = self._state(n, now)
        if listening:
            k = 0.55 + 0.45 * math.sin(now * 7.0)
            c = QColor(acc)
            c.setAlpha(int(110 + 120 * k))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(c, 6))
            p.drawPath(path)
            c.setAlpha(255)
            p.setPen(QPen(c, 2.4))
            p.drawPath(path)
        elif flash:
            c = QColor(GREEN)
            c.setAlpha(int(255 * max(0.0, 1 - (now - self.flash[1]) / 0.9)))
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(c, 5))
            p.drawPath(path)
        elif hover:
            c = QColor(acc)
            c.setAlpha(210)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(c, 3))
            p.drawPath(path)

    def _draw_shoulder(self, p, n, acc, now):
        path = SHAPES[n]
        g = QLinearGradient(path.boundingRect().topLeft(), path.boundingRect().bottomLeft())
        g.setColorAt(0, QColor("#4a5060"))
        g.setColorAt(1, QColor("#2a2e3a"))
        p.setBrush(g)
        p.setPen(QPen(QColor("#171a22"), 2))
        p.drawPath(path)
        p.setPen(QColor("#e8ecf6"))
        p.setFont(font(F_UI, 15, QFont.Bold, False, 1.0))
        p.drawText(path.boundingRect(), Qt.AlignCenter, n.upper())
        self._glow(p, path, n, acc, now)

    def _draw_dpad(self, p, acc, now):
        p.setBrush(QColor("#2b2f3c"))
        p.setPen(QPen(QColor("#14171e"), 2.5))
        p.drawPath(DPAD)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#d9dde8"))
        cx, cy = 205.0, 222.0
        for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):      # setinhas
            tip = QPointF(cx + dx * 44, cy + dy * 44)
            b1 = QPointF(cx + dx * 30 - dy * 8, cy + dy * 30 + dx * 8)
            b2 = QPointF(cx + dx * 30 + dy * 8, cy + dy * 30 - dx * 8)
            p.drawPolygon(QPolygonF([tip, b1, b2]))
        p.setBrush(QColor("#1d2028"))
        p.drawEllipse(QPointF(cx, cy), 9, 9)
        for n in ("up", "down", "left", "right"):
            self._glow(p, SHAPES[n], n, acc, now)

    def _draw_face(self, p, n, acc, now):
        path = SHAPES[n]
        c = path.boundingRect().center()
        g = QRadialGradient(c.x() - 6, c.y() - 8, 38)
        g.setColorAt(0, QColor("#454b5c"))
        g.setColorAt(1, QColor("#242833"))
        p.setBrush(g)
        p.setPen(QPen(QColor("#12141a"), 2.5))
        p.drawPath(path)
        col = FACE_COLORS[n]
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(col, 4.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        x, y = c.x(), c.y()
        if n == "cross":
            d = 10
            p.drawLine(QPointF(x - d, y - d), QPointF(x + d, y + d))
            p.drawLine(QPointF(x - d, y + d), QPointF(x + d, y - d))
        elif n == "circle":
            p.drawEllipse(c, 11, 11)
        elif n == "square":
            p.drawRect(QRectF(x - 10, y - 10, 20, 20))
        else:
            p.drawPolygon(QPolygonF([QPointF(x, y - 12), QPointF(x + 12, y + 9), QPointF(x - 12, y + 9)]))
        self._glow(p, path, n, acc, now)

    def _draw_pill(self, p, n, acc, now):
        path = SHAPES[n]
        p.save()
        r = path.boundingRect()
        p.translate(r.center())
        p.shear(-0.35, 0)            # inclinadinho, como no PS1
        p.translate(-r.center())
        p.setBrush(QColor("#3a3f4d"))
        p.setPen(QPen(QColor("#171a22"), 2))
        p.drawPath(path)
        self._glow(p, path, n, acc, now)
        p.restore()
        p.setPen(QColor(50, 55, 68))
        p.setFont(font(F_UI, 11, QFont.Bold, False, 1.0))
        p.drawText(QRectF(r.x() - 14, r.bottom() + 2, r.width() + 28, 16), Qt.AlignCenter, n.upper())

    def _draw_chip(self, p, n, cx, cy, acc, now):
        listening, hover, flash = self._state(n, now)
        key = self.ini.primary[n]
        text = "aperte…" if listening else kb.pretty(key)
        alt = self.ini.alt.get(n, "")
        if alt and not listening:
            text += f" + {kb.pretty(alt)}"
        f = font(F_MONO, 15, QFont.Bold)
        p.setFont(f)
        w = max(46.0, p.fontMetrics().horizontalAdvance(text) + 22)
        r = QRectF(cx - w / 2, cy - 13, w, 26)
        unbound = key == "None" and not listening
        if listening:
            k = 0.55 + 0.45 * math.sin(now * 7.0)
            line = QColor(acc)
            fill = QColor(acc.red() // 4, acc.green() // 4, acc.blue() // 4, 245)
            line.setAlpha(int(150 + 105 * k))
        elif flash:
            line, fill = QColor(GREEN), QColor(14, 44, 28, 245)
        elif hover:
            line, fill = QColor(acc), QColor(22, 28, 46, 245)
        else:
            line, fill = QColor(120, 132, 160, 190), QColor(11, 15, 29, 238)
        p.setBrush(fill)
        p.setPen(QPen(line, 1.8))
        p.drawRoundedRect(r, 7, 7)
        p.setPen(QColor("#ffffff") if not unbound else QColor("#6f7a94"))
        if listening:
            p.setPen(QColor(acc).lighter(130))
        p.drawText(r, Qt.AlignCenter, text)


class KeyboardDialog(QDialog):
    """get_p1 -> 'auto' | 'controller' | 'keyboard';  set_p1_keyboard() grava 'keyboard'."""
    saved = Signal()

    def __init__(self, keybinds_path: Path, get_p1: Callable[[], str],
                 set_p1_keyboard: Callable[[], None], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configurar teclado")
        self.resize(900, 700)
        self.get_p1, self.set_p1_keyboard = get_p1, set_p1_keyboard
        self.ini = kb.KeybindsIni(keybinds_path)
        self.dirty = False
        v = QVBoxLayout(self)
        v.setSpacing(10)
        t = QLabel("TECLADO  →  CONTROLE DE PS1")
        t.setObjectName("pageTitle")
        v.addWidget(t)
        sub = QLabel("Clique num botão do controle e aperte a tecla que você quer usar nele. "
                     "<span style='color:#8b94b0'>Clique direito limpa o botão. Vale na próxima vez que "
                     "abrir o jogo. As teclas são posições físicas: funcionam em qualquer layout (ABNT2, US…).</span>")
        sub.setObjectName("hint")
        sub.setWordWrap(True)
        sub.setTextFormat(Qt.RichText)
        v.addWidget(sub)
        self.pad = PadWidget(self.ini)
        self.pad.status.connect(self._status)
        self.pad.changed.connect(self._changed)
        v.addWidget(self.pad, 1)
        self.msg = QLabel("")
        self.msg.setObjectName("hint")
        self.msg.setTextFormat(Qt.RichText)
        self.msg.setMinimumHeight(24)
        v.addWidget(self.msg)
        self.p1 = QLabel("")
        self.p1.setObjectName("hint")
        self.p1.setWordWrap(True)
        self.p1.setTextFormat(Qt.RichText)
        v.addWidget(self.p1)
        row = QHBoxLayout()
        self.b_p1 = SlantButton("Usar o teclado no jogador 1", "ghost")
        self.b_reset = SlantButton("Restaurar padrão", "ghost")
        self.b_cancel = SlantButton("Cancelar", "ghost")
        self.b_save = SlantButton("Salvar", "primary")
        for b in (self.b_p1, self.b_reset, self.b_cancel, self.b_save):
            b.setAutoDefault(False)
            b.setDefault(False)
            b.setFocusPolicy(Qt.NoFocus)
        self.b_p1.clicked.connect(self._use_keyboard)
        self.b_reset.clicked.connect(self.pad.reset)
        self.b_cancel.clicked.connect(self.reject)
        self.b_save.clicked.connect(self.save)
        row.addWidget(self.b_p1)
        row.addWidget(self.b_reset)
        row.addStretch(1)
        row.addWidget(self.b_cancel)
        row.addWidget(self.b_save)
        v.addLayout(row)
        self._refresh_p1()

    def _status(self, html: str) -> None:
        self.msg.setText(html)

    def _changed(self) -> None:
        self.dirty = True

    def _refresh_p1(self) -> None:
        mode = self.get_p1()
        if mode == "keyboard":
            self.p1.setText("<span style='color:#58e08a'>✔ O jogador 1 está usando o teclado.</span>")
            self.b_p1.hide()
        else:
            what = "Automático" if mode == "auto" else "Sempre controle"
            self.p1.setText(f"<span style='color:#ffcc66'>O jogador 1 está em “{what}”: com um controle conectado, "
                            f"o jogo usa o controle e ignora o teclado.</span>")
            self.b_p1.show()

    def _use_keyboard(self) -> None:
        self.set_p1_keyboard()
        self._refresh_p1()

    def save(self) -> None:
        try:
            self.ini.save()
        except OSError as ex:
            self.msg.setText(f"<span style='color:#ff8a8a'>Não consegui salvar: {ex}</span>")
            return
        self.saved.emit()
        self.accept()

    def keyPressEvent(self, e):
        if self.pad.listening:          # a tecla pertence ao desenho do controle
            self.pad.keyPressEvent(e)
            return
        super().keyPressEvent(e)

    def done(self, r):
        self.pad._t.stop()
        super().done(r)
