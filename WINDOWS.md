# Windows (experimental)

1. Instale o Python 3.12 (python.org) e o MSYS2 (msys2.org) em `C:\msys64`.
2. No terminal **MSYS2 MINGW64**:
   `pacman -S --needed git mingw-w64-x86_64-{gcc,cmake,ninja,xdelta3,pkgconf,python}`
3. Extraia em uma pasta curta e sem espaços, como `C:\mmx5`.
4. Dê dois cliques em `build_windows.bat` (gera o `MegaManX5-Launcher.exe`).
5. Abra o launcher, escolha o disco (.cue) e clique em **COMPILAR**.

`MegaManX5-Play.bat` abre o jogo direto. Saves: `game\saves`; backups: `%LOCALAPPDATA%\MegaManX5Recomp\backups`.
Para trazer o save do Linux, copie `game/saves` para `game\saves` (com o jogo fechado).
