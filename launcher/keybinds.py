"""Teclado -> botoes do PS1: leitura/escrita do keybinds.ini do runtime.

O runtime (psxrecomp) guarda o mapa de TECLADO em `keybinds.ini`, ao lado do executavel do jogo
(`game/keybinds.ini`). O `input.ini` e' so' do controle (gamepad). Formato:

    [player1]
    cross     = X
    circle    = S
    start     = Return
    select    = Right Shift
    cross     = X, Mouse1      <- segundo valor opcional (alternativa)

Os nomes sao os de tecla do SDL (SDL_GetScancodeName); sao posicoes FISICAS do teclado, entao
valem para qualquer layout (ABNT2, US...).
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

# ordem = a do runtime (psx_keybinds.c). Os 14 primeiros sao o controle de PS1 digital.
BUTTONS = ["up", "down", "left", "right", "cross", "circle", "square", "triangle",
           "l1", "r1", "l2", "r2", "l3", "r3", "start", "select",
           "ls_up", "ls_down", "ls_left", "ls_right", "rs_up", "rs_down", "rs_left", "rs_right"]

DEFAULTS = {
    "up": "Up", "down": "Down", "left": "Left", "right": "Right",
    "cross": "X", "circle": "S", "square": "Z", "triangle": "A",
    "l1": "Q", "r1": "W", "l2": "E", "r2": "R", "l3": "T", "r3": "Y",
    "start": "Return", "select": "Right Shift",
    "ls_up": "Up", "ls_down": "Down", "ls_left": "Left", "ls_right": "Right",
    "rs_up": "None", "rs_down": "None", "rs_left": "None", "rs_right": "None",
}

# direcional <-> direcao do analogico esquerdo (seguem juntos, como no padrao do jogo)
DPAD_TO_STICK = {"up": "ls_up", "down": "ls_down", "left": "ls_left", "right": "ls_right"}
# botoes que nao aparecem no desenho do PS1; se a tecla escolhida colidir com eles, eles soltam
HIDDEN = ("l3", "r3", "rs_up", "rs_down", "rs_left", "rs_right",
          "ls_up", "ls_down", "ls_left", "ls_right")
VISIBLE = tuple(b for b in BUTTONS if b not in HIDDEN)

HEADER = """# PSXRecomp Keyboard Keybinds (keyboard -> DualShock).
# Edit values and restart, or rebind live in the launcher (CONFIG -> Configurar teclado).
# Use SDL key names. Common: A B C ... Z, 0-9, F1-F12, Up Down Left Right,
# Return, Tab, Space, Left Shift, Right Shift, Left Ctrl, Right Ctrl,
# Backspace, Escape, Backslash. Use "None" to leave an input unbound.
# Mouse buttons also bind: Mouse1 (left), Mouse2 (middle), Mouse3 (right),
# Mouse4/Mouse5 (side); aliases LMB, MMB, RMB.
# Each input accepts an optional SECOND binding after a comma - both
# assert the input:  cross = X, Mouse1
#
# Buttons: up/down/left/right, cross/circle/square/triangle, l1/r1/l2/r2,
# l3/r3 (stick clicks), start/select. ls_* / rs_* are the left/right
# analog-stick DIRECTIONS driven from the keyboard (analog pad modes).
#
# Every player slot defaults to the same keyboard map. Rebind per slot
# for simultaneous multi-keyboard play (route a port to "Keyboard").

"""

# evdev (KEY_*) -> nome SDL. O Qt no Linux entrega nativeScanCode() = evdev + 8 (X11 e Wayland).
_EVDEV: dict[int, str] = {1: "Escape", 12: "-", 13: "=", 14: "Backspace", 15: "Tab", 26: "[", 27: "]",
                          28: "Return", 29: "Left Ctrl", 39: ";", 40: "'", 41: "`", 42: "Left Shift",
                          43: "\\", 51: ",", 52: ".", 53: "/", 54: "Right Shift", 55: "Keypad *",
                          56: "Left Alt", 57: "Space", 58: "CapsLock", 69: "Numlock", 70: "ScrollLock",
                          74: "Keypad -", 78: "Keypad +", 83: "Keypad .", 87: "F11", 88: "F12",
                          96: "Keypad Enter", 97: "Right Ctrl", 98: "Keypad /", 99: "PrintScreen",
                          100: "Right Alt", 102: "Home", 103: "Up", 104: "PageUp", 105: "Left",
                          106: "Right", 107: "End", 108: "Down", 109: "PageDown", 110: "Insert",
                          111: "Delete", 119: "Pause", 125: "Left GUI", 126: "Right GUI",
                          127: "Application"}
for _i, _c in enumerate("1234567890"):
    _EVDEV[2 + _i] = _c
for _i, _c in enumerate("QWERTYUIOP"):
    _EVDEV[16 + _i] = _c
for _i, _c in enumerate("ASDFGHJKL"):
    _EVDEV[30 + _i] = _c
for _i, _c in enumerate("ZXCVBNM"):
    _EVDEV[44 + _i] = _c
for _i in range(10):
    _EVDEV[59 + _i] = f"F{_i + 1}"
for _code, _n in {71: "7", 72: "8", 73: "9", 75: "4", 76: "5", 77: "6", 79: "1", 80: "2",
                  81: "3", 82: "0"}.items():
    _EVDEV[_code] = f"Keypad {_n}"

# nomes SDL -> como mostrar para o jogador (portugues, curto)
_PRETTY = {"Return": "Enter", "Left Shift": "Shift Esq", "Right Shift": "Shift Dir",
           "Left Ctrl": "Ctrl Esq", "Right Ctrl": "Ctrl Dir", "Left Alt": "Alt Esq",
           "Right Alt": "Alt Dir", "Left GUI": "Super Esq", "Right GUI": "Super Dir",
           "Up": "↑", "Down": "↓", "Left": "←", "Right": "→", "Space": "Espaço",
           "Escape": "Esc", "Backspace": "Backspace", "Delete": "Delete", "CapsLock": "Caps Lock",
           "PageUp": "Page Up", "PageDown": "Page Down", "None": "—", "Numlock": "Num Lock",
           "ScrollLock": "Scroll Lock", "PrintScreen": "Print Screen", "Application": "Menu",
           "Mouse1": "Mouse Esq", "Mouse2": "Mouse Meio", "Mouse3": "Mouse Dir",
           "Mouse4": "Mouse 4", "Mouse5": "Mouse 5"}


def pretty(name: str) -> str:
    return _PRETTY.get(name, name.replace("Keypad ", "Num "))


def sdl_name_from_event(native_scan: int, qt_key: int = 0) -> str | None:
    """Nome SDL da tecla pressionada (posicao fisica). None = nao reconhecida."""
    if native_scan:
        n = _EVDEV.get(native_scan - 8)
        if n:
            return n
    # fallback (plataformas sem nativeScanCode confiavel, ex.: modo offscreen/teste)
    from PySide6.QtCore import Qt
    K = Qt.Key
    fb = {K.Key_Return: "Return", K.Key_Enter: "Keypad Enter", K.Key_Space: "Space", K.Key_Tab: "Tab",
          K.Key_Escape: "Escape", K.Key_Backspace: "Backspace", K.Key_Delete: "Delete",
          K.Key_Up: "Up", K.Key_Down: "Down", K.Key_Left: "Left", K.Key_Right: "Right",
          K.Key_Home: "Home", K.Key_End: "End", K.Key_PageUp: "PageUp", K.Key_PageDown: "PageDown",
          K.Key_Insert: "Insert", K.Key_Shift: "Left Shift", K.Key_Control: "Left Ctrl",
          K.Key_Alt: "Left Alt", K.Key_CapsLock: "CapsLock"}
    if qt_key in fb:
        return fb[qt_key]
    if K.Key_A <= qt_key <= K.Key_Z or K.Key_0 <= qt_key <= K.Key_9:
        return chr(qt_key)
    if K.Key_F1 <= qt_key <= K.Key_F12:
        return f"F{qt_key - K.Key_F1 + 1}"
    return None


class KeybindsIni:
    """Le/grava o [player1] do keybinds.ini sem mexer no resto do arquivo (comentarios, P2..P5)."""

    def __init__(self, path: Path, player: int = 1):
        self.path = Path(path)
        self.player = player
        self.primary: dict[str, str] = dict(DEFAULTS)
        self.alt: dict[str, str] = {b: "" for b in BUTTONS}
        self.load()

    # ----------------------------------------------------------------- leitura
    def load(self) -> None:
        self.primary, self.alt = dict(DEFAULTS), {b: "" for b in BUTTONS}
        try:
            lines = self.path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return
        inside = False
        for raw in lines:
            s = raw.strip()
            if not s or s[0] in "#;":
                continue
            if s.startswith("["):
                inside = s.strip("[]").strip().lower() == f"player{self.player}"
                continue
            if not inside or "=" not in s:
                continue
            key, val = (x.strip() for x in s.split("=", 1))
            key = key.lower()
            if key not in self.primary:
                continue
            first, _, second = val.partition(",")
            self.primary[key] = first.strip() or "None"
            self.alt[key] = second.strip()

    def is_default(self) -> bool:
        return all(self.primary[b] == DEFAULTS[b] and not self.alt[b] for b in BUTTONS)

    # ----------------------------------------------------------------- edicao
    def reset(self) -> None:
        self.primary, self.alt = dict(DEFAULTS), {b: "" for b in BUTTONS}

    def owners(self, key: str, exclude: str = "") -> list[str]:
        """Botoes (visiveis ou escondidos, exceto as direcoes do analogico) que ja usam essa tecla."""
        return [b for b in BUTTONS if b != exclude and not b.startswith(("ls_", "rs_"))
                and self.primary[b] == key]

    def assign(self, button: str, key: str) -> str | None:
        """Define a tecla de um botao. Se outro botao ja usava a tecla, os dois TROCAM de tecla
        (botoes escondidos como L3/R3 apenas soltam a tecla). Devolve o nome do botao afetado."""
        old = self.primary[button]
        affected = None
        if key != "None":
            for other in self.owners(key, exclude=button):
                affected = other
                if other in HIDDEN:
                    self._put(other, "None")
                else:
                    self._put(other, old)
        self._put(button, key)
        return affected

    def _put(self, button: str, key: str) -> None:
        old = self.primary[button]
        self.primary[button] = key
        self.alt[button] = ""        # a alternativa antiga (ex.: Mouse1) deixa de valer
        stick = DPAD_TO_STICK.get(button)
        if stick and self.primary[stick] == old:   # o analogico acompanha o direcional
            self.primary[stick] = key
            self.alt[stick] = ""

    # ----------------------------------------------------------------- gravacao
    def _fmt(self, b: str) -> str:
        v = self.primary[b]
        return f"{b:<9} = {v}, {self.alt[b]}" if self.alt[b] else f"{b:<9} = {v}"

    def _section(self, n: int, use_mine: bool) -> list[str]:
        out = [f"[player{n}]"]
        for b in BUTTONS:
            if use_mine:
                out.append(self._fmt(b))
            else:
                out.append(f"{b:<9} = {DEFAULTS[b]}")
        out.append("")
        return out

    def save(self) -> None:
        try:
            old = self.path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            old = None
        if old is None:     # arquivo ainda nao existe: gera o completo (P1..P5)
            lines = HEADER.splitlines() + [""]
            for n in range(1, 6):
                lines += self._section(n, n == self.player)
        else:
            lines, inside, seen = [], False, set()
            target = f"player{self.player}"

            def flush_missing():
                tail = []
                while lines and not lines[-1].strip():
                    tail.append(lines.pop())
                for b in BUTTONS:
                    if b not in seen:
                        lines.append(self._fmt(b))
                lines.extend(tail)
            for raw in old:
                s = raw.strip()
                if s.startswith("["):
                    if inside:
                        flush_missing()
                    inside = s.strip("[]").strip().lower() == target
                    seen = set()
                    lines.append(raw)
                    continue
                if inside and "=" in s and s[0] not in "#;":
                    k = s.split("=", 1)[0].strip().lower()
                    if k in self.primary:
                        seen.add(k)
                        lines.append(self._fmt(k))
                        continue
                lines.append(raw)
            if inside:
                flush_missing()
            if f"[{target}]" not in "\n".join(l.strip().lower() for l in old):
                lines += [""] + self._section(self.player, True)
        text = "\n".join(lines).rstrip("\n") + "\n"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=str(self.path.parent), prefix=".keybinds.", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, self.path)
