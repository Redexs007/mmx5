#!/usr/bin/env bash
# Gera na raiz do repositorio: MegaManX5-Launcher (binario unico, PyInstaller) e MegaManX5-Play (executavel direto).
set -euo pipefail
D="$(cd "$(dirname "$0")" && pwd)"; ROOT="$(cd "$D/.." && pwd)"
PY="${PYTHON:-python3}"
if ! "$PY" -c "import PySide6, PyInstaller" 2>/dev/null; then
  "$PY" -m venv "$D/.venv"
  "$D/.venv/bin/pip" install -q -r "$D/requirements.txt"
  PY="$D/.venv/bin/python"
fi
T="${TMPDIR:-/tmp}/mmx5-pyi"
# Libs do sistema (gtk, glib, libX11...) NAO vao no binario: o Python/Qt do pip e' portatil, e as do
# sistema de quem compila podem exigir uma glibc mais nova que a do jogador. So' o libpython fica.
"$PY" -m PyInstaller.utils.cliutils.makespec --onefile $(command -v xdelta3 >/dev/null && echo "--add-binary $(command -v xdelta3):.") --collect-all py7zr --hidden-import pyxdelta --name MegaManX5-Launcher \
  --add-data "$D/assets:assets" --exclude-module PySide6.QtNetwork --specpath "$T" "$D/launcher.py" >/dev/null
"$PY" - "$T/MegaManX5-Launcher.spec" <<'PYEOF'
import sys
p = sys.argv[1]; s = open(p).read()
if "_keep" not in s:
    s = s.replace("pyz = PYZ(", "_keep = lambda b: (not b[1].startswith(('/usr/lib', '/lib'))) or 'libpython' in b[0] or 'lib-dynload' in b[1] or b[0].startswith(('liblzma', 'libbz2'))\n"
                  "a.binaries = [b for b in a.binaries if _keep(b)]\npyz = PYZ(", 1)
open(p, "w").write(s)
PYEOF
"$PY" -m PyInstaller --noconfirm --distpath "$ROOT" --workpath "$T" "$T/MegaManX5-Launcher.spec"
gcc -O2 -static -o "$ROOT/MegaManX5-Play" "$D/play.c"
echo "Pronto: $ROOT/MegaManX5-Launcher e $ROOT/MegaManX5-Play"
