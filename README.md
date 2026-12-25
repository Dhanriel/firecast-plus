# Firecast Plus

**Versão 1.4.0** — Plugin + ajudante para o **RRPG Firecast 8**: skins temáticas e MMORPG (com molduras, botões metálicos e tela de login), **Auto-Nick por ficha**, NPCs, modelos de mensagem, busca/exportação de logs, notas, soundboard, turno com condições, **5 estilos de aura animada**, marcadores de condição e áreas de efeito (AoE) no mapa.

Usa só o SDK oficial de plugins e arquivos locais. Não mexe no protocolo nem no servidor.

![Aura animada em volta do token](docs/aura.gif)

## Novidades da 1.4.0

- **Auto-Nick por personagem (`/autonick`):** detecta quando você troca o personagem ativo (`personagemPrincipal`) na mesa e altera o nick (`/nick`) e/ou a personificação do chat automaticamente, com vínculos salvos por ficha (suporta Talemark e avatar).
- **Novas ferramentas de mesa:** `/npc` (personificação em 1 clique), `/modelos` (macros Talemark), `/log` (busca e exportação em `.md`), `/notas` (bloco de notas por mesa) e `/som` (soundboard com upload para o FireDrive).
- **Turno 2.0 (`/turno`):** contador de rodadas, botões **Anterior / Próximo / Puxar jogadores** e **condições com contagem regressiva** automática.
- **Mapa (Scene 3):** **5 estilos de aura animada** (*Luz e runas*, *Chamas arcanas*, *Anel sombrio*, *Aura sagrada* e *Relâmpago*), **marcadores de condição nos tokens** e **áreas de efeito (AoE)** (`Círculo`, `Cone`, `Linha`, `Quadrado`).
- **Skins avançadas e novas coleções:** bordas/molduras (`linha`, `moldura`, `dupla` ornamentada, `nenhuma`), botões (`padrao`, `borda`, `metalico`), cantos arredondados (`0–10`), posição do emblema, contraste **WCAG**, prévia **Mesa / Tela de Login** e **Exportar/Importar `.zip`**. Novas skins completas: **Cidadela** (MMORPG), **Taverna**, **Abismo** e **Terminal**, além de 9 presets extras de cor.
- **Ajudante via HTTP local (`127.0.0.1:47821`):** substitui o antigo polling de arquivos (`piscar.txt` / `pedido.json`), eliminando erros de `Acesso negado` no Windows, com proteção contra CSRF local, fechamento gracioso do Firecast e correções em todos os módulos.

![Prévia da skin Cidadela](docs/cidadela-chat-preview.png)

## Instalar

1. Baixe o `FirecastPlus-1.4.0.zip` na página **Releases** e extraia.
2. Feche o Firecast (inclusive o ícone perto do relógio).
3. Dê dois cliques em `instalar.bat`. Ele completa o plugin com arquivos do seu próprio Firecast (o SDK e o som de
   menção) e o instala em `%APPDATA%\Firecast\Plugins`.
4. O instalador pergunta se você quer o **ajudante**, que usa Python 3. Se responder sim, ele cria o atalho **Firecast Plus** na área de trabalho. Abra o Firecast por ele.
   Se o Python não estiver instalado, o instalador oferece baixar o Python 3.12 do python.org (só para o seu usuário,
   uns 25 MB). Ele confere a assinatura digital da Python Software Foundation antes de instalar.
   Se um ajudante de uma versão anterior estiver aberto, o instalador o fecha, para o atalho abrir o novo.

O ajudante é necessário para:
- trocar as cores, molduras, botões, fonte e tamanho do chat do Firecast;
- piscar o ícone por mesa ou aba;
- reaplicar a skin depois de uma atualização do Firecast.

A retomada de salas (`/retomar`) funciona só com o plugin e não precisa do ajudante. O clique em **Entrar na mesa** e a senha continuam manuais. As outras funções também funcionam só com o plugin.

## Editor de Skins

![Editor de Skins](docs/editor.png)

O atalho **Editor de Skins Firecast Plus** abre uma janela para montar a sua própria skin, sem mexer em código:
- cinco cores: destaque, fundo, texto, secundária e realce, com presets e indicador de **contraste WCAG** ao vivo;
- a fonte do programa e o tamanho do texto do chat;
- **estilo e molduras**: borda do chat (`linha`, `moldura`, `dupla` ornamentada com respiro interno ou `nenhuma`), botões (`padrao`, `borda` ou `metalico` biselado), arredondamento dos cantos (`0–10`) e posição do emblema (`centro`, `canto_inf_dir` ou `topo`);
- imagem para a tela de login (JPG) e para o fundo do chat (PNG ou JPG) com ajuste (`repetir`, `esticar`, `centralizar`) e controle de força;
- imagem própria para os painéis e barra lateral, com força independente do chat;
- emblema PNG separado da textura que se repete;
- prévia alternável entre **Mesa / Chat** e **Tela de Login**;
- **Exportar .zip** e **Importar .zip** para compartilhar skins em um único arquivo.

**Salvar** grava `skins/<nome>.json` e a pasta `skins/<nome>/` com caminhos relativos (portátil entre PCs).
**Aplicar no Firecast** fecha e reabre o Firecast já com a skin, e **Restaurar original** volta o tema de fábrica.
Também abre direto com `python editor_skins.py`.

O editor continua usando apenas a biblioteca padrão do Python (se Pillow estiver instalado, a prévia também mostra JPG, esticar real e véu suave). Os painéis geram frames próprios para `panelStyleFrame.xml` e `leftSideBarWindowPanelStyle.xml`, sem a linha de realce do chat.

### Skins prontas

O Firecast Plus já vem com **6 skins completas** (com imagens, molduras, botões e fontes) e **9 presets extras só de cor** (`Original`, `Roxo`, `Azul`, `Verde`, `Âmbar`, `Obsidiana`, `Safira`, `Esmeralda`, `Carmesim`):

| Skin | Estilo | Fonte | Moldura / Botões | Gerador |
|---|---|---|---|---|
| **Cidadela** | MMORPG clássico de fantasia sombria (obsidiana, carmesim real, pergaminho, esmeralda arcana e ouro antigo) | `Georgia` | Dupla dourada / Metálico | `gerar_cidadela.py` |
| **Taverna** | Carvalho escuro, âmbar de lampião, cobre e verde-ervas | `Georgia` | Moldura / Metálico | `gerar_taverna.py` |
| **Abismo** | Vazio cósmico em índigo profundo, violeta, ciano astral e lavanda com astrolábio central | `Trebuchet MS` | Dupla / Borda | `gerar_abismo.py` |
| **Terminal** | Console retrô-futurista CRT em fósforo verde (`#3BFF7C`), grade tática e mira de radar | `Consolas` | Moldura / Borda (cantos retos) | `gerar_terminal.py` |
| **NERV** | Preta, vermelha e âmbar com malha hexagonal e emblema central (inspiração em Evangelion; skin de fã) | `Bahnschrift` | Linha / Padrão | `gerar_nerv.py` |
| **Cyberpunk** | Preta, vermelha, amarela e verde-água com circuito contínuo e fundos neon | `Bahnschrift` | Linha / Padrão | `gerar_cyberpunk.py` |

*(As imagens de login de Cidadela, Taverna, Abismo, Terminal e NERV foram geradas por IA; todas as texturas, brasões e gráficos do chat/painéis são gerados por código via Pillow/numpy.)*

## Personalização visual e Termos de Uso

As funções do plugin usam só o SDK oficial, que os Termos do Firecast autorizam (item 12.3c).

A troca de **cores, fonte, tamanho do chat e imagens da skin** é diferente: o ajudante reescreve, no seu PC, o arquivo de tema
`%LOCALAPPDATA%\Firecast\resource.zip`. Ele não altera o `Firecast.exe`, o protocolo, o servidor nem o login, guarda
um backup do original e volta tudo com **Restaurar original** (ou `python fcplus.py restaurar`).
Mesmo assim, o item 4.2(c) dos Termos proíbe "utilizar qualquer software Firecast não autorizados ou modificados", e
não há autorização expressa para esse tipo de personalização. Por isso ela é **opcional**: só funciona com o ajudante
instalado, e o resto do plugin não depende dela. Use por sua conta. Se o Grupo RRPG Firecast se manifestar contra,
ela sai do projeto.

## Comandos e botões

| Onde | O quê |
|---|---|
| `/fc` | lista os comandos |
| `/cores` ou botão no chat | cores, fonte, tamanho do chat e presets (carregados também de `skins/`). **Aplicar e reiniciar** fala com o ajudante via HTTP local (`127.0.0.1:47821`) |
| `/autonick` | troca automaticamente o nick (`/nick`) e/ou a personificação ao mudar o personagem ativo (`personagemPrincipal`) na mesa, com vínculos salvos por ficha |
| `/npc` | salva NPCs da mesa (nome + avatar) e alterna a personificação (`Ninguém`, `Narrador` ou NPC) em 1 clique, além de envio rápido de fala |
| `/modelos` | modelos de mensagem / macros Talemark (mensagem, ação ou narração) em 1 clique |
| `/log` | busca e exporta o histórico do chat em texto ou Markdown (`.md`) |
| `/notas` | bloco de notas rápido salvo automaticamente por mesa |
| `/som` | soundboard rápido com controle de volume e upload para o FireDrive |
| `/beep` ou botão no chat | palavras que tocam um beep quando alguém as escreve (ignora maiúsculas, acentos, Talemark e suas próprias mensagens; opção de só palavra inteira) |
| `/piscar` ou botão no chat | escolhe por mesa e por aba (nomes legíveis e botão para remover/limpar grupos) quem faz o ícone piscar na barra de tarefas |
| `/previa` ou botão no chat | liga ou desliga a prévia de imagens e vídeos do YouTube logo abaixo das mensagens (só você vê) |
| `/retomar` | gerencia a retomada manual de salas salvas (lista de salas, botão para reabrir agora e ligar/desligar; sem janela fixa ao abrir o Firecast) |
| `/turno` | rastreador de iniciativa com rodada, condições com contagem regressiva e botões Anterior / Próximo / Puxar jogadores. O jogador da vez recebe beep e aviso |
| `/multi N rolagem [texto]` | rola a mesma rolagem N vezes |
| `/sorteio [texto]` | sorteia um jogador ativo da mesa (ignora espectadores) |
| `/timer segundos [texto]` | lembrete local com beep depois de X segundos (1–86400). Use `/timer cancelar` para parar |
| Mapa > Firecast Plus > **Meu token** | cria o seu token (avatar e nick) onde você clicar (botão direito cancela) |
| Mapa > Firecast Plus > **Remover meu token** | remove o token criado pelo plugin |
| Mapa > Firecast Plus > **Aura** | aura animada em volta do token selecionado com **5 estilos** (*Luz e runas*, *Chamas arcanas*, *Anel sombrio*, *Aura sagrada* e *Relâmpago*), cor, tamanho e intensidade |
| Mapa > Firecast Plus > **Condições** | marcadores visuais coloridos nos cantos do token (*Em chamas*, *Envenenado*, *Escudo*, *Atordoado*, *Sangrando*, *Caído*, *Invisível*, *Marcado*) |
| Mapa > Firecast Plus > **Área de efeito (AoE)** | coloca áreas de efeito (*Círculo*, *Cone*, *Linha*, *Quadrado*) no mapa com tamanho em células, cor, opacidade e rotação |

**Token, aura e mapa:**
- O jogador só mexe no próprio token. O mestre mexe em qualquer um.
- Quando o Firecast não deixa o jogador agir direto, o pedido vai ao plugin do mestre. Para isso, o mestre precisa ter o plugin e estar no mapa.

## Linha de comando (`fcplus.py`)

```
python fcplus.py plugin            monta plugin/ em dist/ e instala
python fcplus.py skin skins/X.json aplica uma skin (Firecast fechado)
python fcplus.py restaurar         volta o tema original
python fcplus.py paleta            mostra as cores do tema
python fcplus.py iniciar           abre o Firecast com o ajudante (é o que o atalho faz)
python fcplus.py atalho            cria os atalhos na área de trabalho
python fcplus.py pacote            monta o zip de distribuição em dist/ (sem instalar)
python editor_skins.py             abre o Editor de Skins (--teste roda o autoteste)
python gerar_aura.py               gera os 5 GIFs de aura (Pillow + numpy)
python gerar_cidadela.py           gera os gráficos da skin Cidadela (Pillow + numpy)
python gerar_taverna.py            gera os gráficos da skin Taverna (Pillow + numpy)
python gerar_abismo.py             gera os gráficos da skin Abismo (Pillow + numpy)
python gerar_terminal.py           gera os gráficos da skin Terminal (Pillow + numpy)
python gerar_nerv.py               gera os gráficos da skin NERV (Pillow)
python gerar_cyberpunk.py          gera os gráficos da skin Cyberpunk (Pillow + numpy)
```

Uma skin é um JSON com `base` (`destaque`, `fundo`, `texto`), de onde os tons são derivados, e/ou `cores`
(chaves da paleta para `#RRGGBB`). Opcionais: `fonte` (uma fonte instalada no Windows, no lugar de Roboto e Lato),
`tamanho_chat` (10 a 40; o normal é 14), `arquivos` (imagens e frames XML) e `editor` (estado salvo pelo Editor de Skins).

## Testes

```
python check_lua.py              sintaxe de todos os .lua/.dlua do plugin (lua54 do Firecast)
python test_modulos.py           autotestes de ui, chatinfo, previa, turno, palavras, piscar, retomar, aura, autonick, npc, modelos, logs e mapa
python test_fcplus.py            cores, fontes, atualização, segurança, HTTP local e instalador
python test_skins.py             todas as 6 skins completas, molduras, botões, export/import .zip e portabilidade
python editor_skins.py --teste   monta skin completa, valida contraste WCAG e frames numa pasta temporária
```

## Licença

MIT (veja `LICENSE`). O repositório e o download não trazem nenhum arquivo do Firecast: na instalação, o
`instalar.ps1` copia do Firecast já instalado no PC o SDK Lua (que todo plugin precisa levar) e o som de menção.
