# Changelog

## 1.3.0
- Atualização automática pelo GitHub.
- Botão "Ajuda e atualizações": relatório de problema e verificador de dependências.
- Fogos de ano novo (dá para desligar).

## 1.2.1
- Loja de mods (experimental) com Improvement Project e Addendum; cada mod é compilado separado do jogo original.

## 1.2.0
- Backup automático do save (ao abrir o launcher, antes e depois de jogar) em `~/.local/share/MegaManX5Recomp/backups`, fora da pasta do jogo.
- Botão **Backup do save**: backup manual, restaurar e importar o save de uma versão antiga.
- Corrigido: o backup antigo não encontrava o save, que fica em `game/saves/`.
- Não precisa recompilar o jogo.

## 1.1.0
- **Configurar teclado** (aba CONFIG → Controle): um controle de PS1 desenhado; clique num botão (direcional, ✕ ○ □ △, L1/L2/R1/R2, Start, Select), o launcher pede "aperte uma tecla" e grava no `game/keybinds.ini`. Clique direito limpa o botão, Esc cancela, "Restaurar padrão" volta às teclas originais. Se a tecla já era de outro botão, os dois trocam de tecla. O analógico esquerdo acompanha o direcional.
- Corrigido: o runtime do X5 no Linux **não lia o `keybinds.ini`** (procurava `game/mmx5-runtime/keybinds.ini`, porque o nome do executável não tem ponto). O launcher e o `MegaManX5-Play` agora iniciam o jogo com um nome de processo que o faz achar o arquivo certo. **Não precisa recompilar o jogo.**
- O aviso do jogador 1 aparece na tela do teclado: com o jogador 1 em "Automático" e um controle conectado, o jogo usa o controle e ignora o teclado (há um botão para trocar para teclado).
- O relatório de diagnóstico agora inclui o `keybinds.ini`.

## 1.0.0
Primeira versão pública.

- Launcher (JOGAR / CONFIG / MODS / INTERFACE) com tema personalizável e transições; arte neutra por padrão, arte própria opcional em `launcher_art/`.
- `build_linux.sh`: baixa o projeto do X5 (commit fixado) e o framework de 15/out/2026, aplica patches, compila e instala em `game/`; guarda o jogo anterior em `game/backup-antigo/`; `--dry-run`.
- Gráficos: resolução interna até 8K, xBR/bilinear, FMV, V-Sync, CRT; **escolha de renderizador (OpenGL / Vulkan experimental / software) e de placa de vídeo** com botões de teste.
- Controle: assistente de mapeamento para controles genéricos, teste ao vivo, seleção do Jogador 1.
- Mods: Widescreen (nova opção de proporção: 16:9, 16:10, 3:2, seguir a janela), Interpolação de quadros, Limite de FPS, HD Texturas (captura ampla + ampliação por IA), bezel, patches de bytes; pasta `mods/` funcional com exemplos.
- Diagnóstico: relatório para issues, log do último jogo, resumo da última partida, aviso de mod desligado.
- Testes automáticos (`tests/`) e `scripts/qa.sh`; workflow de release no GitHub Actions.
