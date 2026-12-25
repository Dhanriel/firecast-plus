# Firecast Plus

Plugin + ajudante para o **RRPG Firecast 8**: mais funções, skins de cores, aura animada nos tokens e mais.
Usa só o SDK oficial de plugins e arquivos locais. Não mexe no protocolo nem no servidor.

![Aura animada em volta do token](docs/aura.gif)

## Instalar

1. Baixe o `FirecastPlus-<versão>.zip` na página **Releases** e extraia.
2. Feche o Firecast (inclusive o ícone perto do relógio).
3. Dê dois cliques em `instalar.bat`. Ele completa o plugin com arquivos do seu próprio Firecast (o SDK e o som de
   menção) e o instala em `%APPDATA%\Firecast\Plugins`.
4. O instalador pergunta se você quer o **ajudante**, que usa Python 3. Se responder sim, ele cria o atalho **Firecast Plus** na área de trabalho. Abra o Firecast por ele.
   Se o Python não estiver instalado, o instalador oferece baixar o Python 3.12 do python.org (só para o seu usuário,
   uns 25 MB). Ele confere a assinatura digital da Python Software Foundation antes de instalar.
   Se um ajudante de uma versão anterior estiver aberto, o instalador o fecha, para o atalho abrir o novo.

O ajudante é necessário para:
- trocar as cores e a fonte do Firecast e aumentar o texto do chat;
- piscar o ícone por mesa ou aba;
- reaplicar a skin depois de uma atualização do Firecast.

A retomada de salas funciona só com o plugin e não precisa do ajudante. O clique em **Entrar na mesa** e a senha continuam manuais. As outras funções também funcionam só com o plugin.

## Editor de Skins

![Editor de Skins](docs/editor.png)

O atalho **Editor de Skins Firecast Plus** abre uma janela para montar a sua própria skin, sem mexer em código:
- cinco cores: destaque, fundo, texto, secundária e realce, com presets (**Cidadela**, NERV, Cyberpunk, Original, Roxo, Azul...) e indicador de **contraste WCAG** ao vivo;
- a fonte do programa e o tamanho do texto do chat;
- **estilo e molduras**: borda do chat (`linha`, `moldura`, `dupla` ornamentada ou `nenhuma`), botões (`padrao`, `borda` ou `metalico` biselado), arredondamento dos cantos (`0–10`) e posição do emblema (`centro`, `canto_inf_dir` ou `topo`);
- uma imagem para a tela de login (JPG) e outra para o fundo do chat (PNG ou JPG), que pode repetir, esticar ou
  ficar no centro, com um controle de força para o texto continuar legível;
- imagem própria para os painéis, com força independente do chat;
- emblema PNG separado da textura que se repete;
- prévia alternável entre **Mesa / Chat** e **Tela de Login**;
- **Exportar .zip** e **Importar .zip** para compartilhar skins em um único arquivo.

**Salvar** grava `skins/<nome>.json` e a pasta `skins/<nome>/`; para compartilhar a skin, mande os dois.
As imagens são salvas com caminhos relativos para poder abrir a skin em outro computador.
**Aplicar no Firecast** fecha e reabre o Firecast já com a skin, e **Restaurar original** volta o tema de fábrica.
Também abre direto com `python editor_skins.py`.

### Skins prontas

Além de montar a sua própria skin no Editor, o Firecast Plus já vem com 6 skins completas (com imagens, molduras, botões e fontes) e 9 presets extras só de cor (`Original`, `Roxo`, `Azul`, `Verde`, `Âmbar`, `Obsidiana`, `Safira`, `Esmeralda`, `Carmesim`):

- **Cidadela** (`gerar_cidadela.py`): MMORPG clássico de fantasia sombria — obsidiana, carmesim real, pergaminho, esmeralda arcana e ouro antigo, fonte **Georgia**, moldura dupla dourada com respiro interno e botões metálicos biselados.
- **Taverna** (`gerar_taverna.py`): carvalho escuro, âmbar de lampião, cobre e verde-ervas, fonte **Georgia**, moldura fina e botões metálicos.
- **Abismo** (`gerar_abismo.py`): vazio cósmico em índigo profundo, violeta, ciano astral e lavanda, fonte **Trebuchet MS**, moldura dupla e astrolábio central.
- **Terminal** (`gerar_terminal.py`): console retrô-futurista CRT em fósforo verde (`#3BFF7C`), grade tática, cantos retos e mira de radar no canto inferior direito.
- **NERV** (`gerar_nerv.py`): preta, vermelha e âmbar, malha hexagonal e emblema centralizado.
- **Cyberpunk** (`gerar_cyberpunk.py`): preta, vermelha, amarela e verde-água, circuito contínuo e fundos de cidade neon.

### Cidadela (MMORPG)

No Editor de Skins ou em `/cores`, escolha **Cidadela** para carregar a skin inspirada em MMORPG clássico de fantasia sombria:
paleta em obsidiana (`#111318`), carmesim real (`#8B2332`), pergaminho (`#EFE6D5`), esmeralda arcana (`#2FA88F`) e ouro antigo (`#D4AF37`),
fonte **Georgia**, moldura **dupla** com cantos dourados no chat, botões **metálicos** biselados, barra superior e caixa de mensagem estilizadas,
textura de damasco/ardósia e brasão/rosa dos ventos arcana centralizado. Os gráficos são gerados por `gerar_cidadela.py`; o papel de parede de login foi gerado por IA.

### NERV

No Editor de Skins, escolha **NERV** para carregar a paleta preta, vermelha e âmbar, fonte Bahnschrift,
imagem de login, malha hexagonal sem emendas para chat e painéis e um emblema NERV centralizado uma única vez. O preset também está em `/cores` após instalar
o plugin atualizado. A imagem de login foi gerada por IA; os gráficos do chat e dos painéis são desenhados por
`gerar_nerv.py` (Pillow só para gerar os assets). A inspiração é Evangelion; é uma skin de fã.

O editor continua usando apenas a biblioteca padrão do Python (se Pillow estiver instalado, a prévia também mostra JPG, esticar real e véu suave). Os painéis geram frames próprios para `panelStyleFrame.xml` e `leftSideBarWindowPanelStyle.xml`, sem a linha de realce do chat.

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
| `/cores` ou botão no chat | cores do Firecast (destaque, fundo e texto, com presets carregados também de `skins/`), fonte do programa e tamanho do texto do chat. **Aplicar e reiniciar** fala com o ajudante via HTTP local (`127.0.0.1:47821`) e reinicia o Firecast |
| `/autonick` | troca automaticamente o nick (`/nick`) e/ou a personificação do chat quando você muda o personagem ativo (`personagemPrincipal`) na mesa, com vínculos salvos por ficha |
| `/npc` | salva NPCs da mesa (nome + avatar) e alterna a personificação (`Ninguém`, `Narrador` ou NPC) em 1 clique, além de envio rápido de fala |
| `/modelos` | modelos de mensagem / macros Talemark (mensagem, ação ou narração) em 1 clique |
| `/log` | busca e exporta o histórico do chat em texto ou Markdown (`.md`) |
| `/notas` | bloco de notas rápido salvo automaticamente por mesa |
| `/som` | soundboard rápido com controle de volume e upload para o FireDrive |
| `/beep` ou botão no chat | palavras que tocam um beep quando alguém as escreve. Ignora maiúsculas, acentos, cores Talemark e suas próprias mensagens; opção de só palavra inteira |
| `/piscar` ou botão no chat | escolhe por mesa e por aba (com nomes legíveis e botão para remover/limpar grupos) quem faz o ícone piscar na barra de tarefas. Desligue antes o "Piscar" nativo em Configurações > Notificações |
| `/previa` ou botão no chat | liga ou desliga a prévia de imagens e de vídeos do YouTube logo abaixo das mensagens. Só quem tem o plugin vê |
| `/retomar` | gerencia a retomada manual de salas salvas (lista de salas, botão para reabrir agora e ligar/desligar; sem janela fixa ao abrir o Firecast) |
| `/turno` | rastreador de iniciativa com rodada, condições com contagem regressiva e botões Anterior / Próximo / Puxar jogadores. O jogador da vez recebe beep (ignora o cooldown de palavras) e aviso |
| `/multi N rolagem [texto]` | rola a mesma rolagem N vezes |
| `/sorteio [texto]` | sorteia um jogador ativo da mesa (ignora espectadores) |
| `/timer segundos [texto]` | lembrete local com beep depois de X segundos (1–86400). Use `/timer cancelar` para parar |
| Ao abrir o Firecast | abre as salas em que sua conta estava (se a retomada estiver ligada). Você confirma **Entrar na mesa** e informa a senha, se houver |
| Mapa > Firecast Plus > **Meu token** | cria o seu token (avatar e nick) onde você clicar. Um por pessoa |
| Mapa > Firecast Plus > **Remover meu token** | remove o token criado pelo plugin |
| Mapa > Firecast Plus > **Aura** | aura animada em volta do token selecionado com **5 estilos** (*Luz e runas*, *Chamas arcanas*, *Anel sombrio*, *Aura sagrada* e *Relâmpago*), cor, tamanho e intensidade |
| Mapa > Firecast Plus > **Condições** | marcadores visuais coloridos nos cantos do token (*Em chamas*, *Envenenado*, *Escudo*, *Atordoado*, *Sangrando*, *Caído*, *Invisível*, *Marcado*) |
| Mapa > Firecast Plus > **Área de efeito (AoE)** | coloca áreas de efeito (*Círculo*, *Cone*, *Linha*, *Quadrado*) no mapa com tamanho em células, cor, opacidade e rotação |

**Token e aura:**
- O jogador só mexe no próprio token. O mestre mexe em qualquer um.
- Quando o Firecast não deixa o jogador agir direto, o pedido vai ao plugin do mestre. Para isso, o mestre precisa ter o plugin e estar no mapa.

## Linha de comando (`fcplus.py`)

```
python fcplus.py plugin            monta plugin/ em dist/ e instala
python fcplus.py skin skins/X.json aplica uma skin (Firecast fechado)
python fcplus.py restaurar         volta o tema original
python fcplus.py paleta            mostra as cores do tema
python fcplus.py iniciar           abre o Firecast com o ajudante (é o que o atalho faz)
python fcplus.py atalho            cria o atalho na área de trabalho
python fcplus.py pacote            monta o zip de distribuição em dist/ (sem instalar)
python gerar_aura.py               gera o GIF da aura (precisa de Pillow e numpy)
python gerar_cyberpunk.py          gera as imagens da skin Cyberpunk (precisa de Pillow e numpy)
python editor_skins.py             abre o Editor de Skins (--teste roda o autoteste)
```

Uma skin é um JSON com `base` (`destaque`, `fundo`, `texto`), de onde os tons são derivados, e/ou `cores`
(chaves da paleta para `#RRGGBB`). Opcionais: `fonte` (o nome de uma fonte instalada no Windows, no lugar de Roboto e Lato) e
`tamanho_chat` (10 a 40; o normal é 14). Veja `skins/roxo.json`.

Uma skin também pode trocar arquivos do tema com `arquivos`: o caminho dentro do `resource.zip` aponta para um arquivo
da pasta `skins/` (uma imagem ou um frame em XML), ou para `null`, que apaga a entrada. Veja `skins/cyberpunk.json`:
ela troca os fundos da tela de login e põe um padrão de circuito atrás das mensagens do chat. As imagens são arte
original, geradas pelo `gerar_cyberpunk.py`.

## Testes

```
python test_fcplus.py      skins e reaplicação após atualização (numa cópia do resource.zip)
python test_modulos.py     autotestes da prévia de links e do turno, na Lua do próprio Firecast
python check_lua.py        sintaxe de todos os .lua/.dlua do plugin
python editor_skins.py --teste   o editor monta uma skin completa numa pasta temporária
```

## Licença

MIT (veja `LICENSE`). O repositório e o download não trazem nenhum arquivo do Firecast: na instalação, o
`instalar.ps1` copia do Firecast já instalado no PC o SDK Lua (que todo plugin precisa levar) e o som de menção.

Teste adicional das skins portáteis e painéis: `python test_skins.py` (usa uma cópia do tema).
