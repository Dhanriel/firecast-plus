"""Editor de Skins do Firecast Plus: monta uma skin (cores, fonte, tamanho do chat, molduras, botoes e imagens),
mostra uma previa (Mesa ou Tela de Login), exporta/importa .zip e aplica no Firecast.
So stdlib (tkinter); Pillow e opcional para melhorar a previa (JPG, esticar e veu suave).

  python editor_skins.py          (ou dois cliques em "Editor de Skins.pyw", ou o atalho na area de trabalho)
  python editor_skins.py --teste  autoteste sem abrir janela

A skin vai para skins/<nome>.json e skins/<nome>/ (imagens copiadas e os frames XML), no mesmo formato da
skins/cyberpunk.json, e quem aplica e o fcplus.aplicar. Para compartilhar, use Exportar .zip ou mande o .json e a pasta.
"""
import json, os, re, shutil, struct, sys, unicodedata, zipfile
from pathlib import Path

import fcplus

PADRAO = {
    "nome": "Minha skin",
    "destaque": "#C5003C",
    "fundo": "#000000",
    "texto": "#B8F6ED",
    "secundaria": "#55EAD4",
    "realce": "#F3E600",
    "fonte": "Roboto",
    "tamanho_chat": 14,
    "login": "",
    "chat": "",
    "ajuste": "repetir",
    "intensidade": 100,
    "painel": "",
    "forca_painel": 20,
    "marca": "",
    "estilo_borda": "linha",
    "arredondamento": 2,
    "estilo_botao": "padrao",
    "posicao_marca": "centro",
}
PRESETS = {  # destaque, fundo, texto, secundaria, realce
    "Cidadela": ("#8B2332", "#111318", "#EFE6D5", "#2FA88F", "#D4AF37"),
    "Taverna": ("#8C4A20", "#1A1410", "#F3E8D2", "#4E9A6F", "#E0A952"),
    "Abismo": ("#5B2C8E", "#0A0B14", "#E6E4F7", "#38D9C0", "#9D7CFF"),
    "Terminal": ("#1A6B3C", "#070C08", "#D7FBE2", "#3BFF7C", "#C8A232"),
    "NERV": ("#B51B28", "#09090B", "#DDD8CB", "#91B995", "#FFA600"),
    "Cyberpunk": ("#C5003C", "#000000", "#B8F6ED", "#55EAD4", "#F3E600"),
    "Original": ("#EB3449", "#212121", "#F2F2F2", "#0076A8", "#FFC700"),
    "Roxo": ("#9F34EB", "#1D192F", "#F2F2F2", "#43B8BC", "#FFC700"),
    "Azul": ("#2D8CFF", "#15202B", "#E8F0F8", "#2FBF71", "#FFAE00"),
    "Verde": ("#2FBF71", "#141E18", "#EEF5EF", "#2D8CFF", "#F5A623"),
    "Âmbar": ("#F5A623", "#1E1A14", "#F5EFE6", "#43B8BC", "#EB3449"),
    "Obsidiana": ("#3D4856", "#0D0F12", "#E5E9F0", "#88C0D0", "#D08770"),
    "Safira": ("#1D4E89", "#0D1522", "#E6EFFA", "#3EC1D3", "#F6C90E"),
    "Esmeralda": ("#1E6F5C", "#0D1916", "#E6F4EF", "#29BB89", "#E6DD3B"),
    "Carmesim": ("#9E1B32", "#170C0F", "#F5E9EC", "#E09F3E", "#FFF3B0"),
}
CORES = [("destaque", "Destaque", "botões, abas e seleção"), ("fundo", "Fundo", "janelas e painéis"),
         ("texto", "Texto", "letras e ícones"), ("secundaria", "Secundária", "online, \"Há vagas\", cartões"),
         ("realce", "Realce", "avisos, emojis, bordas e molduras")]
AJUSTES = {"repetir": "tile", "esticar": "stretch", "centralizar": "center"}
ESTILOS_BORDA = ("linha", "moldura", "dupla", "nenhuma")
ESTILOS_BOTAO = ("padrao", "borda", "metalico")
POSICOES_MARCA = ("centro", "canto_inf_dir", "topo")
LOGIN = ["themes/flat/frames/disconnectedForm/backgrounds/bkg%d.jpg" % i for i in range(1, 5)]
FRAME_CHAT = "themes/flat/frames/chat/logRichEdit.xml"
FRAME_CHAT_INPUT = "themes/flat/frames/chat/chatInputPanelStyle.xml"
FRAME_PAINEL = "themes/flat/frames/panelStyle/panelStyleFrame.xml"
FRAME_SIDEBAR = "themes/flat/frames/panelStyle/leftSideBarWindowPanelStyle.xml"
FRAME_TOPBAR = "themes/flat/frames/panelStyle/topToolbarStyleFrame.xml"
FRAME_BTN = "themes/flat/frames/buttons/actionButton.xml"
FRAME_BTN_HOVER = "themes/flat/frames/buttons/actionButtonHover.xml"
FRAME_BTN_DOWN = "themes/flat/frames/buttons/actionButtonDown.xml"
_CACHE_IMG = {}
_CACHE_PALETA = {"chave": None, "pal": None}


def escurecer(cor, f):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(int(cor[i:i + 2], 16) * f))) for i in (1, 3, 5))


def clarear(cor, f):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(int(cor[i:i + 2], 16) * f))) for i in (1, 3, 5))


def _luminancia(cor_hex):
    canais = []
    for i in (1, 3, 5):
        v = int(cor_hex[i:i + 2], 16) / 255.0
        canais.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * canais[0] + 0.7152 * canais[1] + 0.0722 * canais[2]


def contraste_wcag(c1, c2):
    """Razao de contraste WCAG 2.1 entre duas cores #RRGGBB (1.0 a 21.0)."""
    l1, l2 = _luminancia(c1), _luminancia(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def cores_extras(e):
    """As duas cores a mais da skin, espalhadas pelas chaves da paleta que o "destaque/fundo/texto" nao cobre."""
    d, s, r = e["destaque"], e["secundaria"], e["realce"]
    return {"alt1_card_color": escurecer(d, 0.7), "alt2_card_color": d, "alt3_card_color": escurecer(s, 0.55),
            "alt4_card_color": escurecer(r, 0.5), "preponent_color_background_regular_text_contrasted": escurecer(s, 0.65),
            "online_state_color": s, "color18": d, "color23": d, "yellow_warning_color": r, "premium_gold_color": r,
            "emoji_face_color": r}


def _ler_cabecalho(caminho, n):
    with open(caminho, "rb") as f:
        return f.read(n)


def tamanho_imagem(caminho):
    """(largura, altura) de um PNG ou JPG, lendo so o cabecalho (sem carregar o arquivo inteiro na memoria)."""
    abs_path = os.path.abspath(caminho)
    st = os.stat(abs_path)
    chave = (abs_path, st.st_mtime_ns, st.st_size)
    if chave in _CACHE_IMG:
        return _CACHE_IMG[chave]
    dim = None
    with open(abs_path, "rb") as f:
        sig = f.read(24)
        if len(sig) >= 24 and sig[:8] == b"\x89PNG\r\n\x1a\n":
            dim = struct.unpack(">II", sig[16:24])
        elif sig[:2] == b"\xff\xd8":
            f.seek(2)
            while True:
                b = f.read(1)
                if not b:
                    break
                if b != b"\xff":
                    continue
                m = f.read(1)
                while m == b"\xff":
                    m = f.read(1)
                if not m:
                    break
                mc = m[0]
                if mc in (0xD8, 0x01) or 0xD0 <= mc <= 0xD7:
                    continue
                if mc == 0xD9 or mc == 0xDA:  # EOI / SOS: sem SOF encontrado
                    break
                seg_len_b = f.read(2)
                if len(seg_len_b) < 2:
                    break
                seg_len = struct.unpack(">H", seg_len_b)[0]
                if mc in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                    info = f.read(5)
                    if len(info) < 5:
                        break
                    h, w = struct.unpack(">HH", info[1:5])
                    dim = (w, h)
                    break
                if seg_len < 2:
                    break
                f.seek(seg_len - 2, os.SEEK_CUR)
    if dim is None:
        raise ValueError(f"{os.path.basename(caminho)}: use uma imagem PNG ou JPG")
    if len(_CACHE_IMG) > 128:
        _CACHE_IMG.clear()
    _CACHE_IMG[chave] = dim
    return dim


def _paleta_cache():
    orig = fcplus.original()
    st = os.stat(orig)
    chave = (os.path.abspath(orig), st.st_mtime_ns, st.st_size)
    if _CACHE_PALETA["chave"] != chave:
        _CACHE_PALETA["pal"] = fcplus.carregar_paleta()
        _CACHE_PALETA["chave"] = chave
    return _CACHE_PALETA["pal"]


def _xml_borda_chat(estilo_borda, realce):
    if estilo_borda == "nenhuma":
        return ""
    if estilo_borda == "linha":
        return f'''		<rectangle left="0" top="0" right="302" bottom="2" xradius="0" yradius="0" zOrder="-10">
			<anchors left="true" top="true" bottom="false" right="true"/>
			<fill color="{realce}" kind="solid" opacity="0.85"/>
		</rectangle>'''
    if estilo_borda == "moldura":
        return f'''		<rectangle left="1" top="1" right="301" bottom="269" xradius="0" yradius="0" zOrder="-10">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<stroke color="{realce}" size="1" opacity="0.75"/>
		</rectangle>'''
    if estilo_borda == "dupla":
        # Moldura dupla estilo MMORPG: borda externa grossa, interna fina e quatro ornamentos de canto
        cantos = (
            # (left, top, right, bottom, anchors)
            (0, 0, 12, 3, 'left="true" top="true" bottom="false" right="false"'),
            (0, 0, 3, 12, 'left="true" top="true" bottom="false" right="false"'),
            (290, 0, 302, 3, 'left="false" top="true" bottom="false" right="true"'),
            (299, 0, 302, 12, 'left="false" top="true" bottom="false" right="true"'),
            (0, 267, 12, 270, 'left="true" top="false" bottom="true" right="false"'),
            (0, 258, 3, 270, 'left="true" top="false" bottom="true" right="false"'),
            (290, 267, 302, 270, 'left="false" top="false" bottom="true" right="true"'),
            (299, 258, 302, 270, 'left="false" top="false" bottom="true" right="true"'),
        )
        blocos = [
            f'''		<rectangle left="1" top="1" right="301" bottom="269" xradius="0" yradius="0" zOrder="-10">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<stroke color="{realce}" size="2" opacity="0.85"/>
		</rectangle>''',
            f'''		<rectangle left="5" top="5" right="297" bottom="265" xradius="0" yradius="0" zOrder="-10">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<stroke color="{realce}" size="1" opacity="0.35"/>
		</rectangle>''',
        ]
        for l, t, r, b, anc in cantos:
            blocos.append(
                f'''		<rectangle left="{l}" top="{t}" right="{r}" bottom="{b}" xradius="0" yradius="0" zOrder="-9">
			<anchors {anc}/>
			<fill color="{realce}" kind="solid" opacity="0.95"/>
		</rectangle>'''
            )
        return "\n".join(blocos)
    raise ValueError(f"estilo de borda invalido: {estilo_borda!r}")


def _xml_marca_chat(marca, posicao_marca="centro"):
    if not marca:
        return ""
    nome, mw, mh = marca
    if posicao_marca == "centro":
        return f'''		<image left="0" top="0" right="302" bottom="270" zOrder="-19" overflowX="center" overflowY="center">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<source url="{nome}" left="0" top="0" right="{mw}" bottom="{mh}"/>
		</image>'''
    if posicao_marca == "canto_inf_dir":
        return f'''		<image left="{302 - mw - 16}" top="{270 - mh - 16}" right="{302 - 16}" bottom="{270 - 16}" zOrder="-19" overflowX="none" overflowY="none">
			<anchors left="false" top="false" bottom="true" right="true"/>
			<source url="{nome}" left="0" top="0" right="{mw}" bottom="{mh}"/>
		</image>'''
    if posicao_marca == "topo":
        return f'''		<image left="0" top="14" right="302" bottom="{14 + mh}" zOrder="-19" overflowX="center" overflowY="none">
			<anchors left="true" top="true" bottom="false" right="true"/>
			<source url="{nome}" left="0" top="0" right="{mw}" bottom="{mh}"/>
		</image>'''
    raise ValueError(f"posicao de marca invalida: {posicao_marca!r}")


def frame_chat(imagem, w, h, ajuste, intensidade, realce, fundo="#212121", marca=None,
               estilo_borda="linha", posicao_marca="centro"):
    """Frame do fundo do chat: fundo/imagem, emblema opcional, veu de legibilidade e borda/moldura."""
    if estilo_borda not in ESTILOS_BORDA:
        raise ValueError(f"estilo de borda invalido: {estilo_borda!r}")
    if posicao_marca not in POSICOES_MARCA:
        raise ValueError(f"posicao de marca invalida: {posicao_marca!r}")
    modo = AJUSTES[ajuste]
    camadas = []
    if imagem:
        camadas.append(
            f'''		<image left="0" top="0" right="302" bottom="270" zOrder="-20" overflowX="{modo}" overflowY="{modo}">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<source url="{imagem}" left="0" top="0" right="{w}" bottom="{h}"/>
		</image>'''
        )
        emblema = _xml_marca_chat(marca, posicao_marca)
        if emblema:
            camadas.append(emblema)
        veu = round(1 - intensidade / 100, 2)
        if veu:
            camadas.append(
                f'''		<rectangle left="0" top="0" right="302" bottom="270" xradius="0" yradius="0" zOrder="-15">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<fill color="{fundo}" kind="solid" opacity="{veu}"/>
		</rectangle>'''
            )
    else:
        camadas.append(
            f'''		<rectangle left="0" top="0" right="302" bottom="270" xradius="0" yradius="0" zOrder="-25">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<fill color="{fundo}" kind="solid"/>
		</rectangle>'''
        )
    borda = _xml_borda_chat(estilo_borda, realce)
    if borda:
        camadas.append(borda)
    corpo = "\n".join(camadas)
    padding_xml = ""
    if estilo_borda == "dupla":
        padding_xml = '\n\t<padding left="10" top="10" bottom="10" right="10"/>'
    elif estilo_borda == "moldura":
        padding_xml = '\n\t<padding left="6" top="6" bottom="6" right="6"/>'
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<frame width="302" height="270"  >
	<import file="../../consts.xml"/>{padding_xml}
	<draw>
		<!-- gerado pelo Editor de Skins do Firecast Plus -->
{corpo}
	</draw>
</frame>
"""


def frame_painel(imagem, w, h, intensidade, fundo="#212121", xradius=0, estilo_borda="linha", realce="#D4AF37"):
    """Frame dos paineis e barra lateral: cor de fundo base, textura opcional em ladrilho, veu e moldura opcional."""
    camadas = [
        f'''		<rectangle left="0" top="0" right="50" bottom="50" xradius="{xradius}" yradius="{xradius}" zOrder="-25">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<fill color="{fundo}" kind="solid"/>
		</rectangle>'''
    ]
    if imagem:
        camadas.append(
            f'''		<image left="0" top="0" right="50" bottom="50" zOrder="-20" overflowX="tile" overflowY="tile">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<source url="{imagem}" left="0" top="0" right="{w}" bottom="{h}"/>
		</image>'''
        )
        veu = round(1 - intensidade / 100, 2)
        if veu > 0:
            camadas.append(
                f'''		<rectangle left="0" top="0" right="50" bottom="50" xradius="{xradius}" yradius="{xradius}" zOrder="-15">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<fill color="{fundo}" kind="solid" opacity="{veu}"/>
		</rectangle>'''
            )
    if estilo_borda in ("moldura", "dupla"):
        op = "0.65" if estilo_borda == "dupla" else "0.45"
        camadas.append(
            f'''		<rectangle left="0" top="0" right="50" bottom="50" xradius="{xradius}" yradius="{xradius}" zOrder="-10">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<stroke color="{realce}" size="1" opacity="{op}"/>
		</rectangle>'''
        )
        if estilo_borda == "dupla":
            camadas.append(
                f'''		<rectangle left="0" top="0" right="50" bottom="1" xradius="0" yradius="0" zOrder="-9">
			<anchors left="true" top="true" bottom="false" right="true"/>
			<fill color="{realce}" kind="solid" opacity="0.55"/>
		</rectangle>'''
            )
    corpo = "\n".join(camadas)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<frame width="50" height="50" autoScaleX="true" autoScaleY="true">
	<import file="../../consts.xml"/>
	<draw>
		<!-- gerado pelo Editor de Skins do Firecast Plus -->
{corpo}
	</draw>
</frame>
"""


def frame_chat_input(fundo, realce, xradius=5, estilo_borda="linha"):
    """Frame da caixa onde o jogador digita mensagens no chat."""
    stroke = ""
    if estilo_borda in ("moldura", "dupla"):
        op = "0.75" if estilo_borda == "dupla" else "0.55"
        stroke = f'\n\t\t\t<stroke color="{realce}" size="1" opacity="{op}"/>'
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<frame width="302" height="270"  >
	<import file="../../consts.xml"/>
	<borders left="0" top="0" bottom="0" right="0"/>
	<draw>
		<!-- gerado pelo Editor de Skins do Firecast Plus -->
		<rectangle left="0" top="0" right="302" bottom="270" xradius="{xradius}" yradius="{xradius}" zOrder="-20">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<fill color="$(short_content_bkg_color)" kind="solid"/>{stroke}
		</rectangle>
	</draw>
</frame>
"""


def frame_topbar(realce, estilo_borda="linha"):
    """Frame da barra superior com filete de realce na base."""
    op = "0.8" if estilo_borda == "dupla" else "0.55"
    acento = "" if estilo_borda == "nenhuma" else f'''
		<rectangle left="0" top="48" right="50" bottom="50" zOrder="0">
			<anchors left="true" top="false" bottom="true" right="true"/>
			<fill color="{realce}" kind="solid" opacity="{op}"/>
		</rectangle>'''
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<frame width="50" height="50" autoScaleY="true" autoScaleX="true">
	<import file="../../consts.xml"/>
	<draw>
		<!-- gerado pelo Editor de Skins do Firecast Plus -->
		<rectangle left="0" top="0" right="50" bottom="50" zOrder="-1">
			<anchors left="true" top="true" bottom="true" right="true"/>
			<fill color="$(secondary_bkg_color)"/>
		</rectangle>{acento}
	</draw>
</frame>
"""


def frame_botoes(destaque, realce, xradius=2, estilo_botao="padrao"):
    """Gera os tres estados (normal, hover, down) dos botoes de acao principais."""
    if estilo_botao not in ESTILOS_BOTAO:
        raise ValueError(f"estilo de botao invalido: {estilo_botao!r}")

    def _xml(fill_xml, stroke_xml="", bevel_xml=""):
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<frame width="170" height="30" autoScaleY="true" autoScaleX="true">
	<import file="../../consts.xml"/>
	<padding left="12" top="5" bottom="5" right="12" />
	<draw>
		<!-- gerado pelo Editor de Skins do Firecast Plus -->
		<rectangle left="0" top="0" right="170" bottom="30" xradius="{xradius}" yradius="{xradius}" zOrder="-1">
			<anchors left="true" top="true" bottom="true" right="true"/>
			{fill_xml}{stroke_xml}
		</rectangle>{bevel_xml}
	</draw>
</frame>
"""

    if estilo_botao == "padrao":
        return {
            "normal": _xml(
                '<fill color="$(action_button_background_color_1)" color2="$(action_button_background_color_2)" '
                'kind="gradient" gradientStartX="0.0" gradientStartY="0.0" gradientEndX="1.0" gradientEndY="1.0"/>'
            ),
            "hover": _xml('<fill color="$(action_button_background_hover_color)"/>'),
            "down": _xml('<fill color="$(action_button_background_down_color)"/>'),
        }
    if estilo_botao == "borda":
        st = f'\n\t\t\t<stroke color="{realce}" size="1" opacity="0.85"/>'
        return {
            "normal": _xml(
                '<fill color="$(action_button_background_color_1)" color2="$(action_button_background_color_2)" '
                'kind="gradient" gradientStartX="0.0" gradientStartY="0.0" gradientEndX="1.0" gradientEndY="1.0"/>',
                st,
            ),
            "hover": _xml('<fill color="$(action_button_background_hover_color)"/>', st),
            "down": _xml('<fill color="$(action_button_background_down_color)"/>', st),
        }
    # metalico: gradiente vertical biselado + borda em realce + filete superior claro (visual MMORPG)
    st = f'\n\t\t\t<stroke color="{realce}" size="1" opacity="0.9"/>'
    bevel = '''
		<rectangle left="2" top="1" right="168" bottom="2" xradius="0" yradius="0" zOrder="0">
			<anchors left="true" top="true" bottom="false" right="true"/>
			<fill color="#FFFFFF" kind="solid" opacity="0.22"/>
		</rectangle>'''
    return {
        "normal": _xml(
            f'<fill color="{destaque}" color2="{escurecer(destaque, 0.72)}" kind="gradient" '
            'gradientStartX="0.0" gradientStartY="0.0" gradientEndX="0.0" gradientEndY="1.0"/>',
            st,
            bevel,
        ),
        "hover": _xml(
            f'<fill color="{clarear(destaque, 1.18)}" color2="{destaque}" kind="gradient" '
            'gradientStartX="0.0" gradientStartY="0.0" gradientEndX="0.0" gradientEndY="1.0"/>',
            st,
            bevel,
        ),
        "down": _xml(
            f'<fill color="{escurecer(destaque, 0.58)}" kind="solid"/>',
            st,
        ),
    }


def apelido(nome):
    """Nome da skin -> nome de arquivo (o mesmo formato que o ajudante aceita no pedido da janela /cores)."""
    sem_acento = unicodedata.normalize("NFKD", nome.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sem_acento).strip("_")[:30].strip("_") or "minha_skin"


def carregar(caminho):
    """Resolve imagens relativas ao JSON, mantendo suporte às skins antigas com caminhos absolutos."""
    with open(caminho, encoding="utf-8") as f:
        cfg = json.load(f)
    e = dict(PADRAO)
    e.update({k: cfg.get("base", {}).get(k, e[k]) for k in ("destaque", "fundo", "texto")})
    e.update(nome=cfg.get("nome", e["nome"]), fonte=cfg.get("fonte") or e["fonte"],
             tamanho_chat=cfg.get("tamanho_chat", 14))
    e.update(cfg.get("editor", {}))
    for k in ("login", "chat", "painel", "marca"):
        if e[k]:
            origem = Path(e[k])
            if not origem.is_absolute():
                origem = Path(caminho).parent / origem
            elif not origem.exists():
                origem = Path(caminho).with_suffix("") / origem.name
            e[k] = str(origem.resolve())
    return e


def _remover_outra_ext(pasta, base, ext_atual):
    for ext in (".png", ".jpg"):
        if ext != ext_atual:
            sobra = os.path.join(pasta, base + ext)
            if os.path.exists(sobra):
                try:
                    os.remove(sobra)
                except OSError:
                    pass


def montar(e):
    """Grava skins/<apelido>.json e skins/<apelido>/ a partir do estado do editor. Devolve (apelido, cfg)."""
    for k, _, _ in CORES:
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", e[k]):
            raise ValueError(f"cor invalida em {k}: {e[k]!r}")
    if e["ajuste"] not in AJUSTES or not 0 <= int(e["intensidade"]) <= 100 or not 0 <= int(e.get("forca_painel", 20)) <= 100:
        raise ValueError("ajuste ou intensidade de imagem inválidos")
    estilo_borda = e.get("estilo_borda", "linha")
    estilo_botao = e.get("estilo_botao", "padrao")
    posicao_marca = e.get("posicao_marca", "centro")
    arredondamento = int(e.get("arredondamento", 2))
    if estilo_borda not in ESTILOS_BORDA:
        raise ValueError(f"estilo de borda inválido: {estilo_borda!r}")
    if estilo_botao not in ESTILOS_BOTAO:
        raise ValueError(f"estilo de botão inválido: {estilo_botao!r}")
    if posicao_marca not in POSICOES_MARCA:
        raise ValueError(f"posição do emblema inválida: {posicao_marca!r}")
    if not 0 <= arredondamento <= 10:
        raise ValueError("arredondamento deve ficar entre 0 e 10")
    for chave in ("login", "chat", "painel", "marca"):
        if e.get(chave):
            tamanho_imagem(e[chave])
    if e.get("marca"):
        if not e.get("chat"):
            raise ValueError("escolha um fundo do chat antes de adicionar o emblema")
        if _ler_cabecalho(e["marca"], 8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError("o emblema do chat precisa ser PNG, com transparência se desejar")
    a = apelido(e["nome"])
    skins = os.path.join(fcplus.HERE, "skins")
    pasta = os.path.join(skins, a)
    os.makedirs(pasta, exist_ok=True)
    arquivos = {}
    estado = dict(PADRAO)
    estado.update(e)
    estado["arredondamento"] = arredondamento
    estado["estilo_borda"] = estilo_borda
    estado["estilo_botao"] = estilo_botao
    estado["posicao_marca"] = posicao_marca

    estilo_avancado = (estilo_borda != "linha" or estilo_botao != "padrao" or arredondamento != 2)

    if e.get("login"):
        if _ler_cabecalho(e["login"], 2) != b"\xff\xd8":
            raise ValueError("a imagem da tela de login precisa ser JPG")
        destino = os.path.join(pasta, "login.jpg")
        if os.path.abspath(e["login"]) != os.path.abspath(destino):
            shutil.copyfile(e["login"], destino)
        estado["login"] = f"{a}/login.jpg"
        arquivos.update({n: f"{a}/login.jpg" for n in LOGIN})
    marca = None
    if e.get("marca"):
        mw, mh = tamanho_imagem(e["marca"])
        destino = os.path.join(pasta, "marca.png")
        if os.path.abspath(e["marca"]) != os.path.abspath(destino):
            shutil.copyfile(e["marca"], destino)
        estado["marca"] = f"{a}/marca.png"
        arquivos["themes/flat/frames/chat/fcplus_marca.png"] = f"{a}/marca.png"
        marca = ("fcplus_marca.png", mw, mh)
    if e.get("chat"):
        w, h = tamanho_imagem(e["chat"])
        ext = ".png" if _ler_cabecalho(e["chat"], 4) == b"\x89PNG" else ".jpg"
        _remover_outra_ext(pasta, "chat", ext)
        destino = os.path.join(pasta, "chat" + ext)
        if os.path.abspath(e["chat"]) != os.path.abspath(destino):
            shutil.copyfile(e["chat"], destino)
        estado["chat"] = f"{a}/chat{ext}"
        with open(os.path.join(pasta, "logRichEdit.xml"), "w", encoding="utf-8") as f:
            f.write(frame_chat("fcplus_chat" + ext, w, h, e["ajuste"], int(e["intensidade"]),
                               e["realce"], e["fundo"], marca, estilo_borda, posicao_marca))
        arquivos.update({f"themes/flat/frames/chat/fcplus_chat{ext}": f"{a}/chat{ext}",
                         FRAME_CHAT: f"{a}/logRichEdit.xml", "precompiled/" + FRAME_CHAT: None})
    elif estilo_borda in ("moldura", "dupla"):
        with open(os.path.join(pasta, "logRichEdit.xml"), "w", encoding="utf-8") as f:
            f.write(frame_chat(None, 0, 0, e["ajuste"], int(e["intensidade"]),
                               e["realce"], e["fundo"], None, estilo_borda, posicao_marca))
        arquivos.update({FRAME_CHAT: f"{a}/logRichEdit.xml", "precompiled/" + FRAME_CHAT: None})

    if e.get("painel"):
        w, h = tamanho_imagem(e["painel"])
        ext = ".png" if _ler_cabecalho(e["painel"], 4) == b"\x89PNG" else ".jpg"
        _remover_outra_ext(pasta, "painel", ext)
        destino = os.path.join(pasta, "painel" + ext)
        if os.path.abspath(e["painel"]) != os.path.abspath(destino):
            shutil.copyfile(e["painel"], destino)
        estado["painel"] = f"{a}/painel{ext}"
        forca_p = int(e.get("forca_painel", 20))
        with open(os.path.join(pasta, "painel.xml"), "w", encoding="utf-8") as f:
            f.write(frame_painel("fcplus_painel" + ext, w, h, forca_p, e["fundo"],
                                 xradius=arredondamento, estilo_borda=estilo_borda, realce=e["realce"]))
        with open(os.path.join(pasta, "sidebar.xml"), "w", encoding="utf-8") as f:
            f.write(frame_painel("fcplus_painel" + ext, w, h, forca_p, e["fundo"],
                                 xradius=0, estilo_borda=estilo_borda, realce=e["realce"]))
        arquivos.update({
            "themes/flat/frames/panelStyle/fcplus_painel" + ext: f"{a}/painel{ext}",
            FRAME_PAINEL: f"{a}/painel.xml",
            "precompiled/" + FRAME_PAINEL: None,
            FRAME_SIDEBAR: f"{a}/sidebar.xml",
            "precompiled/" + FRAME_SIDEBAR: None,
        })
    elif estilo_borda in ("moldura", "dupla") or arredondamento != 2:
        with open(os.path.join(pasta, "painel.xml"), "w", encoding="utf-8") as f:
            f.write(frame_painel(None, 0, 0, 0, e["fundo"],
                                 xradius=arredondamento, estilo_borda=estilo_borda, realce=e["realce"]))
        with open(os.path.join(pasta, "sidebar.xml"), "w", encoding="utf-8") as f:
            f.write(frame_painel(None, 0, 0, 0, e["fundo"],
                                 xradius=0, estilo_borda=estilo_borda, realce=e["realce"]))
        arquivos.update({
            FRAME_PAINEL: f"{a}/painel.xml",
            "precompiled/" + FRAME_PAINEL: None,
            FRAME_SIDEBAR: f"{a}/sidebar.xml",
            "precompiled/" + FRAME_SIDEBAR: None,
        })

    if estilo_avancado:
        with open(os.path.join(pasta, "chatInput.xml"), "w", encoding="utf-8") as f:
            f.write(frame_chat_input(e["fundo"], e["realce"], xradius=max(arredondamento, 0), estilo_borda=estilo_borda))
        with open(os.path.join(pasta, "topbar.xml"), "w", encoding="utf-8") as f:
            f.write(frame_topbar(e["realce"], estilo_borda=estilo_borda))
        btns = frame_botoes(e["destaque"], e["realce"], xradius=arredondamento, estilo_botao=estilo_botao)
        for estado_btn, arq_nome, alvo in (
            ("normal", "btn.xml", FRAME_BTN),
            ("hover", "btn_hover.xml", FRAME_BTN_HOVER),
            ("down", "btn_down.xml", FRAME_BTN_DOWN),
        ):
            with open(os.path.join(pasta, arq_nome), "w", encoding="utf-8") as f:
                f.write(btns[estado_btn])
            arquivos[alvo] = f"{a}/{arq_nome}"
            arquivos["precompiled/" + alvo] = None
        arquivos.update({
            FRAME_CHAT_INPUT: f"{a}/chatInput.xml",
            "precompiled/" + FRAME_CHAT_INPUT: None,
            FRAME_TOPBAR: f"{a}/topbar.xml",
            "precompiled/" + FRAME_TOPBAR: None,
        })

    cfg = {"nome": e["nome"], "base": {k: e[k].upper() for k in ("destaque", "fundo", "texto")},
           "cores": cores_extras(e), "fonte": e["fonte"], "tamanho_chat": int(e["tamanho_chat"]), "arquivos": arquivos,
           "editor": estado}
    with open(os.path.join(skins, a + ".json"), "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)
    return a, cfg


def exportar_zip(apelido_ou_json, destino_zip):
    """Empacota skins/<apelido>.json e skins/<apelido>/* em um unico .zip compartilhavel."""
    skins_dir = Path(fcplus.HERE) / "skins"
    if str(apelido_ou_json).lower().endswith(".json") and os.path.isfile(apelido_ou_json):
        json_path = Path(apelido_ou_json)
        a = json_path.stem
    else:
        a = apelido(str(apelido_ou_json))
        json_path = skins_dir / f"{a}.json"
    if not json_path.is_file():
        raise FileNotFoundError(f"skin não encontrada: {json_path}")
    pasta = json_path.parent / a
    with zipfile.ZipFile(destino_zip, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(json_path, f"{a}.json")
        if pasta.is_dir():
            for arq in sorted(pasta.rglob("*")):
                if arq.is_file():
                    z.write(arq, f"{a}/{arq.relative_to(pasta).as_posix()}")
    return destino_zip


def importar_zip(caminho_zip):
    """Valida e importa um .zip de skin para HERE/skins/, bloqueando caminhos maliciosos."""
    skins_dir = Path(fcplus.HERE).resolve() / "skins"
    skins_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(caminho_zip, "r") as z:
        membros = []
        jsons_raiz = []
        for info in z.infolist():
            nome = info.filename.replace("\\", "/")
            if info.is_dir():
                continue
            partes = nome.split("/")
            if nome.startswith("/") or ":" in nome or any(p in ("", ".", "..") for p in partes):
                raise ValueError(f"caminho inseguro dentro do zip: {info.filename!r}")
            membros.append((info, nome))
            if len(partes) == 1 and nome.endswith(".json"):
                jsons_raiz.append(info)
        if len(jsons_raiz) != 1:
            raise ValueError("o zip precisa conter exatamente um arquivo .json da skin na raiz")
        dados_json = json.loads(z.read(jsons_raiz[0]).decode("utf-8"))
        if not isinstance(dados_json, dict) or ("base" not in dados_json and "cores" not in dados_json):
            raise ValueError("JSON de skin inválido dentro do zip")
        for info, nome in membros:
            destino = (skins_dir / nome).resolve()
            if os.path.commonpath([str(skins_dir), str(destino)]) != str(skins_dir):
                raise ValueError(f"destino fora de skins/: {nome!r}")
            destino.parent.mkdir(parents=True, exist_ok=True)
            with open(destino, "wb") as f:
                f.write(z.read(info))
        return str(skins_dir / jsons_raiz[0].filename)


def cores_derivadas(e):
    """Todas as cores do tema com a skin, para a previa: {chave da paleta: #RRGGBB}."""
    pal = _paleta_cache()
    novas = fcplus.derivar(pal, {k: e[k] for k in ("destaque", "fundo", "texto")})
    novas.update(cores_extras(e))

    def cor(k):
        for _ in range(10):
            if k in novas:
                return novas[k]
            m = re.fullmatch(r"\$\((\w+)\)\w*", pal[k])
            if not m:
                v = pal[k]
                return fcplus.CORES_NOMEADAS.get(v.casefold(), v[:7])
            k = m.group(1)
    return cor


# ------------------------------------------------------------------ janela

def janela():
    import tkinter as tk
    from tkinter import colorchooser, filedialog, font as tkfont, messagebox, ttk

    try:
        from PIL import Image as _PilImage, ImageTk as _PilImageTk
        _tem_pil = True
    except ImportError:
        _PilImage = _PilImageTk = None
        _tem_pil = False

    UI_BG, UI_PAINEL, UI_TEXTO, UI_FRACO = "#15161B", "#1E2027", "#E8E9ED", "#8B8E99"
    raiz = tk.Tk()
    raiz.title("Editor de Skins - Firecast Plus")
    raiz.geometry("1260x800")
    raiz.minsize(1120, 680)
    raiz.configure(bg=UI_BG)
    try:
        raiz.iconbitmap(fcplus.EXE)
    except tk.TclError:
        pass
    base_ui = tkfont.nametofont("TkDefaultFont")
    base_ui.configure(family="Segoe UI", size=10)
    titulo_ui = tkfont.Font(family="Segoe UI Semibold", size=11)
    st = ttk.Style(raiz)
    st.theme_use("clam")
    st.configure(".", background=UI_BG, foreground=UI_TEXTO, fieldbackground=UI_PAINEL, bordercolor="#2B2E37",
                 lightcolor=UI_PAINEL, darkcolor=UI_PAINEL, troughcolor=UI_PAINEL, arrowcolor=UI_TEXTO)
    st.configure("Painel.TFrame", background=UI_PAINEL)
    st.configure("TLabel", background=UI_PAINEL, foreground=UI_TEXTO)
    st.configure("Fraco.TLabel", background=UI_PAINEL, foreground=UI_FRACO)
    st.configure("Alerta.TLabel", background=UI_PAINEL, foreground="#F5A623")
    st.configure("Titulo.TLabel", background=UI_PAINEL, foreground=UI_TEXTO, font=titulo_ui)
    st.configure("TButton", background="#2B2E37", foreground=UI_TEXTO, borderwidth=0, padding=(10, 6))
    st.map("TButton", background=[("active", "#3A3E4A")])
    st.configure("Forte.TButton", padding=(14, 8))
    st.configure("TCombobox", foreground=UI_TEXTO, background="#2B2E37", selectbackground=UI_PAINEL, selectforeground=UI_TEXTO)
    st.map("TCombobox", fieldbackground=[("readonly", UI_PAINEL)], foreground=[("readonly", UI_TEXTO)],
           selectbackground=[("readonly", UI_PAINEL)], selectforeground=[("readonly", UI_TEXTO)])
    raiz.option_add("*TCombobox*Listbox.background", UI_PAINEL)
    raiz.option_add("*TCombobox*Listbox.foreground", UI_TEXTO)
    st.configure("TSpinbox", foreground=UI_TEXTO, background="#2B2E37", arrowsize=12)
    st.configure("Horizontal.TScale", background=UI_PAINEL)

    e = dict(PADRAO)
    variaveis = {}
    modo_previa = tk.StringVar(value="mesa")

    esquerda = ttk.Frame(raiz, style="Painel.TFrame", padding=16)
    esquerda.pack(side="left", fill="y")

    area_dir = tk.Frame(raiz, bg=UI_BG)
    area_dir.pack(side="left", fill="both", expand=True, padx=16, pady=12)
    barra_previa = tk.Frame(area_dir, bg=UI_BG)
    barra_previa.pack(fill="x", pady=(0, 8))
    tk.Label(barra_previa, text="Prévia:", bg=UI_BG, fg=UI_FRACO, font=("Segoe UI", 9)).pack(side="left", padx=(0, 8))
    ttk.Radiobutton(barra_previa, text="Mesa / Chat", value="mesa", variable=modo_previa,
                    command=lambda: desenhar_previa()).pack(side="left", padx=4)
    ttk.Radiobutton(barra_previa, text="Tela de Login", value="login", variable=modo_previa,
                    command=lambda: desenhar_previa()).pack(side="left", padx=4)
    tela = tk.Canvas(area_dir, bg=UI_BG, highlightthickness=0)
    tela.pack(fill="both", expand=True)

    # os botoes de baixo entram primeiro: numa tela baixa, quem perde espaco e o meio, nunca o "Aplicar"
    botoes = ttk.Frame(esquerda, style="Painel.TFrame")
    botoes.pack(side="bottom", fill="x", pady=(8, 0))
    status = ttk.Label(esquerda, text="", style="Fraco.TLabel", wraplength=340)
    status.pack(side="bottom", anchor="w")
    ttk.Button(botoes, text="Abrir...", command=lambda: abrir()).grid(row=0, column=0, sticky="ew", padx=2, pady=2)
    ttk.Button(botoes, text="Salvar", command=lambda: salvar()).grid(row=0, column=1, sticky="ew", padx=2, pady=2)
    ttk.Button(botoes, text="Restaurar original", command=lambda: restaurar()).grid(row=0, column=2, sticky="ew", padx=2, pady=2)
    ttk.Button(botoes, text="Importar .zip", command=lambda: importar()).grid(row=1, column=0, sticky="ew", padx=2, pady=2)
    ttk.Button(botoes, text="Exportar .zip", command=lambda: exportar()).grid(row=1, column=1, columnspan=2, sticky="ew", padx=2, pady=2)
    aplicar_b = tk.Button(botoes, text="Aplicar no Firecast", relief="flat", bd=0, cursor="hand2", font=titulo_ui,
                          command=lambda: aplicar())
    aplicar_b.grid(row=2, column=0, columnspan=3, sticky="ew", padx=2, pady=(6, 2), ipady=7)

    conteudo = ttk.Frame(esquerda, style="Painel.TFrame")
    conteudo.pack(fill="both", expand=True)
    rolagem = tk.Canvas(conteudo, bg=UI_PAINEL, highlightthickness=0, width=395)
    barra = ttk.Scrollbar(conteudo, orient="vertical", command=rolagem.yview)
    barra.pack(side="right", fill="y")
    rolagem.pack(side="left", fill="both", expand=True)
    rolagem.configure(yscrollcommand=barra.set)
    esquerda = ttk.Frame(rolagem, style="Painel.TFrame")
    janela_conteudo = rolagem.create_window(0, 0, window=esquerda, anchor="nw")
    esquerda.bind("<Configure>", lambda _: rolagem.configure(scrollregion=rolagem.bbox("all")))
    rolagem.bind("<Configure>", lambda ev: rolagem.itemconfigure(janela_conteudo, width=ev.width))

    def roda(ev):
        alvo = raiz.winfo_containing(ev.x_root, ev.y_root)
        if alvo and str(alvo).startswith(str(conteudo)):
            rolagem.yview_scroll(-int(ev.delta / 120), "units")
    raiz.bind_all("<MouseWheel>", roda)

    def secao(texto):
        ttk.Label(esquerda, text=texto, style="Titulo.TLabel").pack(anchor="w", pady=(8, 3))

    secao("Nome da skin")
    vnome = tk.StringVar(value=e["nome"])
    ttk.Entry(esquerda, textvariable=vnome, width=34).pack(anchor="w", fill="x")

    secao("Cores")
    amostras = {}
    for chave, nome, dica in CORES:
        linha = ttk.Frame(esquerda, style="Painel.TFrame")
        linha.pack(anchor="w", fill="x", pady=2)
        b = tk.Button(linha, width=4, relief="flat", bd=0, cursor="hand2", activebackground=e[chave])
        b.pack(side="left", padx=(0, 10), ipady=5)
        caixa = ttk.Frame(linha, style="Painel.TFrame")
        caixa.pack(side="left")
        ttk.Label(caixa, text=nome).pack(anchor="w")
        ttk.Label(caixa, text=dica, style="Fraco.TLabel").pack(anchor="w")
        amostras[chave] = b
        b.configure(command=lambda k=chave, n=nome: escolher_cor(k, n))

    lbl_contraste = ttk.Label(esquerda, text="", style="Fraco.TLabel", wraplength=350)
    lbl_contraste.pack(anchor="w", pady=(4, 0))

    presets = ttk.Frame(esquerda, style="Painel.TFrame")
    presets.pack(anchor="w", pady=(8, 0))
    for i, nome in enumerate(PRESETS):
        ttk.Button(presets, text=nome, command=lambda n=nome: usar_preset(n)).grid(row=i // 3, column=i % 3, padx=2, pady=2, sticky="ew")

    secao("Texto")
    linha = ttk.Frame(esquerda, style="Painel.TFrame")
    linha.pack(anchor="w", fill="x")
    fontes = sorted({f for f in tkfont.families() if not f.startswith("@")} | {"Roboto"})
    variaveis["fonte"] = tk.StringVar(value=e["fonte"])
    ttk.Combobox(linha, textvariable=variaveis["fonte"], values=fontes, width=22, state="readonly").pack(side="left")
    ttk.Label(linha, text="  chat").pack(side="left")
    variaveis["tamanho_chat"] = tk.IntVar(value=e["tamanho_chat"])
    ttk.Spinbox(linha, from_=10, to=40, textvariable=variaveis["tamanho_chat"], width=4).pack(side="left", padx=4)

    secao("Estilo e Molduras")
    linha = ttk.Frame(esquerda, style="Painel.TFrame")
    linha.pack(anchor="w", fill="x", pady=2)
    ttk.Label(linha, text="Borda:").pack(side="left")
    variaveis["estilo_borda"] = tk.StringVar(value=e["estilo_borda"])
    ttk.Combobox(linha, textvariable=variaveis["estilo_borda"], values=list(ESTILOS_BORDA), width=10, state="readonly").pack(side="left", padx=(4, 12))
    ttk.Label(linha, text="Botões:").pack(side="left")
    variaveis["estilo_botao"] = tk.StringVar(value=e["estilo_botao"])
    ttk.Combobox(linha, textvariable=variaveis["estilo_botao"], values=list(ESTILOS_BOTAO), width=10, state="readonly").pack(side="left", padx=4)

    linha = ttk.Frame(esquerda, style="Painel.TFrame")
    linha.pack(anchor="w", fill="x", pady=2)
    ttk.Label(linha, text="Cantos (0–10):").pack(side="left")
    variaveis["arredondamento"] = tk.IntVar(value=e["arredondamento"])
    ttk.Spinbox(linha, from_=0, to=10, textvariable=variaveis["arredondamento"], width=4).pack(side="left", padx=(4, 12))
    ttk.Label(linha, text="Emblema:").pack(side="left")
    variaveis["posicao_marca"] = tk.StringVar(value=e["posicao_marca"])
    ttk.Combobox(linha, textvariable=variaveis["posicao_marca"], values=list(POSICOES_MARCA), width=13, state="readonly").pack(side="left", padx=4)

    secao("Imagens")
    rotulos = {}
    for chave, nome, tipos in (("login", "Tela de login (JPG)", [("JPG", "*.jpg *.jpeg")]),
                               ("chat", "Fundo do chat (PNG ou JPG)", [("Imagens", "*.png *.jpg *.jpeg")]),
                               ("painel", "Painéis (PNG ou JPG)", [("Imagens", "*.png *.jpg *.jpeg")]),
                               ("marca", "Emblema único no chat (PNG)", [("PNG", "*.png")])):
        linha = ttk.Frame(esquerda, style="Painel.TFrame")
        linha.pack(anchor="w", fill="x", pady=2)
        ttk.Label(linha, text=nome).pack(anchor="w")
        rotulos[chave] = ttk.Label(linha, text="nenhuma", style="Fraco.TLabel")
        ttk.Button(linha, text="Escolher", command=lambda k=chave, t=tipos: escolher_imagem(k, t)).pack(side="left")
        ttk.Button(linha, text="Tirar", command=lambda k=chave: (e.__setitem__(k, ""), redesenhar())).pack(side="left", padx=4)
        rotulos[chave].pack(side="left", padx=6)
    linha = ttk.Frame(esquerda, style="Painel.TFrame")
    linha.pack(anchor="w", fill="x", pady=(4, 0))
    variaveis["ajuste"] = tk.StringVar(value=e["ajuste"])
    ttk.Combobox(linha, textvariable=variaveis["ajuste"], values=list(AJUSTES), width=11, state="readonly").pack(side="left")
    ttk.Label(linha, text="  força").pack(side="left")
    variaveis["intensidade"] = tk.IntVar(value=e["intensidade"])
    ttk.Scale(linha, from_=10, to=100, variable=variaveis["intensidade"], length=120,
              command=lambda _v: redesenhar()).pack(side="left", padx=4)

    linha = ttk.Frame(esquerda, style="Painel.TFrame")
    linha.pack(anchor="w", fill="x", pady=4)
    ttk.Label(linha, text="Força nos painéis").pack(side="left")
    variaveis["forca_painel"] = tk.IntVar(value=e["forca_painel"])
    ttk.Scale(linha, from_=0, to=100, variable=variaveis["forca_painel"], length=150,
              command=lambda _: redesenhar()).pack(side="left", padx=4)

    def ler():
        e["nome"] = vnome.get().strip() or "Minha skin"
        for k, v in variaveis.items():
            try:
                e[k] = v.get()
            except tk.TclError:
                pass
        e["tamanho_chat"] = min(40, max(10, int(e["tamanho_chat"] or 14)))
        e["intensidade"] = min(100, max(0, int(float(e["intensidade"]))))
        e["forca_painel"] = min(100, max(0, int(float(e.get("forca_painel", 20)))))
        e["arredondamento"] = min(10, max(0, int(e.get("arredondamento", 2))))

    def escolher_cor(k, nome):
        r = colorchooser.askcolor(color=e[k], title=f"Cor: {nome}", parent=raiz)
        if r and r[1]:
            e[k] = r[1].upper()
            redesenhar()

    def usar_preset(n):
        caminho = os.path.join(fcplus.HERE, "skins", apelido(n) + ".json")
        carregou_completo = False
        if os.path.exists(caminho):
            try:
                with open(caminho, encoding="utf-8") as f:
                    dados = json.load(f)
                if isinstance(dados, dict) and "editor" in dados:
                    e.update(PADRAO)
                    e.update(carregar(caminho))
                    vnome.set(e["nome"])
                    for k, v in variaveis.items():
                        v.set(e[k])
                    carregou_completo = True
            except (OSError, ValueError):
                pass
        if not carregou_completo:
            e.update(PADRAO)
            for (k, _, _), v in zip(CORES, PRESETS[n]):
                e[k] = v
            e["nome"] = n
            vnome.set(n)
            for k, v in variaveis.items():
                v.set(e[k])
        redesenhar()

    def escolher_imagem(k, tipos):
        p = filedialog.askopenfilename(parent=raiz, title="Escolha a imagem", filetypes=tipos)
        if not p:
            return
        try:
            tamanho_imagem(p)
            if k == "login" and _ler_cabecalho(p, 2) != b"\xff\xd8":
                raise ValueError("a tela de login aceita só JPG")
            if k == "marca" and _ler_cabecalho(p, 8) != b"\x89PNG\r\n\x1a\n":
                raise ValueError("o emblema aceita só PNG")
        except (OSError, ValueError) as erro:
            messagebox.showerror("Imagem", str(erro), parent=raiz)
            return
        e[k] = p
        redesenhar()

    imagens_tk = {}
    imagens_pil = {}
    recortes = []

    def foto(p):
        if p not in imagens_tk:
            if _tem_pil:
                try:
                    im = _PilImage.open(p).convert("RGBA")
                    imagens_pil[p] = im
                    imagens_tk[p] = _PilImageTk.PhotoImage(im)
                except Exception:
                    imagens_tk[p] = None
            else:
                try:
                    imagens_tk[p] = tk.PhotoImage(file=p)  # o Tk le PNG e GIF, nao JPG
                except tk.TclError:
                    imagens_tk[p] = None
        return imagens_tk[p]

    def _veu_pil(w, h, cor_hex, opacidade):
        if not _tem_pil or opacidade <= 0:
            return None
        r, g, b = (int(cor_hex[i:i + 2], 16) for i in (1, 3, 5))
        im = _PilImage.new("RGBA", (w, h), (r, g, b, round(opacidade * 255)))
        tk_im = _PilImageTk.PhotoImage(im)
        recortes.append(tk_im)
        return tk_im

    def _ret_arredondado(cv, x0, y0, x1, y1, r, fill="", outline="", width=1):
        r = max(0, min(r, (x1 - x0) // 2, (y1 - y0) // 2))
        if r == 0:
            cv.create_rectangle(x0, y0, x1, y1, fill=fill, outline=outline, width=width)
            return
        pts = [
            x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r,
            x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1,
            x0, y1, x0, y1 - r, x0, y0 + r, x0, y0,
        ]
        cv.create_polygon(pts, smooth=True, fill=fill, outline=outline, width=width)

    def _desenhar_botao_previa(cv, x0, y0, x1, y1, texto, fonte_btn):
        ra = int(e.get("arredondamento", 2))
        eb = e.get("estilo_botao", "padrao")
        dest = e["destaque"]
        real = e["realce"]
        if eb == "metalico":
            _ret_arredondado(cv, x0, y0, x1, y1, ra, fill=escurecer(dest, 0.85), outline=real, width=1)
            cv.create_line(x0 + ra, y0 + 2, x1 - ra, y0 + 2, fill="#FFFFFF", width=1, stipple="gray25")
        elif eb == "borda":
            _ret_arredondado(cv, x0, y0, x1, y1, ra, fill=dest, outline=real, width=1)
        else:
            _ret_arredondado(cv, x0, y0, x1, y1, ra, fill=dest, outline="", width=0)
        cv.create_text((x0 + x1) // 2, (y0 + y1) // 2, text=texto, fill="#FFFFFF", font=fonte_btn)

    def redesenhar(*_):
        ler()
        for k, b in amostras.items():
            b.configure(bg=e[k], activebackground=e[k])
        for k in ("login", "chat", "painel", "marca"):
            if e[k]:
                try:
                    w, h = tamanho_imagem(e[k])
                    rotulos[k].configure(text=f"{os.path.basename(e[k])}  ({w}×{h})")
                except (OSError, ValueError):
                    rotulos[k].configure(text="arquivo ausente")
            else:
                rotulos[k].configure(text="nenhuma")
        ct = contraste_wcag(e["texto"], e["fundo"])
        cb = contraste_wcag("#FFFFFF", e["destaque"])
        aviso_t = "ótimo" if ct >= 7 else "ok" if ct >= 4.5 else "baixo!"
        aviso_b = "ótimo" if cb >= 7 else "ok" if cb >= 4.5 else "baixo!"
        lbl_contraste.configure(
            text=f"Contraste — Texto/Fundo: {ct:.1f}:1 ({aviso_t}) · Botão: {cb:.1f}:1 ({aviso_b})",
            style="Alerta.TLabel" if (ct < 4.5 or cb < 4.5) else "Fraco.TLabel",
        )
        aplicar_b.configure(bg=e["destaque"], fg="#FFFFFF", activebackground=escurecer(e["destaque"], 0.8), activeforeground="#FFFFFF")
        desenhar_previa()

    def desenhar_previa_login(W, H, c, f):
        if e.get("login") and _tem_pil:
            foto(e["login"])
            if e["login"] in imagens_pil:
                bg = imagens_pil[e["login"]].resize((W, H))
                bg_tk = _PilImageTk.PhotoImage(bg)
                recortes.append(bg_tk)
                tela.create_image(0, 0, image=bg_tk, anchor="nw")
        elif e.get("login"):
            tela.create_rectangle(0, 0, W, H, fill=c("bkg_color"), width=0)
            tela.create_text(W * 0.65, H // 2, text="(instale Pillow para ver o JPG na prévia;\nno Firecast a imagem aparece)",
                             fill=c("state_text_content_foreground_color"), font=f(10), justify="center")
        else:
            tela.create_rectangle(0, 0, W, H, fill=c("bkg_color"), width=0)
        # Cartao de login no lado esquerdo (como no Firecast)
        lx0, ly0, lx1, ly1 = 44, H // 2 - 175, 360, H // 2 + 175
        veu_card = _veu_pil(lx1 - lx0, ly1 - ly0, e["fundo"], 0.88)
        if veu_card:
            tela.create_image(lx0, ly0, image=veu_card, anchor="nw")
        else:
            tela.create_rectangle(lx0, ly0, lx1, ly1, fill=e["fundo"], width=0)
        if e.get("estilo_borda") in ("moldura", "dupla"):
            tela.create_rectangle(lx0, ly0, lx1, ly1, outline=e["realce"], width=2 if e["estilo_borda"] == "dupla" else 1)
            if e["estilo_borda"] == "dupla":
                tela.create_rectangle(lx0 + 5, ly0 + 5, lx1 - 5, ly1 - 5, outline=e["realce"], width=1)
        tela.create_text(lx0 + 28, ly0 + 44, text="FIRECAST", fill=e["realce"], font=f(20, "bold"), anchor="w")
        tela.create_text(lx0 + 28, ly0 + 72, text=f"Skin: {e['nome']}", fill=e["texto"], font=f(10), anchor="w")
        for idx, rot in enumerate(("Usuário", "Senha")):
            fy = ly0 + 112 + idx * 66
            tela.create_text(lx0 + 28, fy, text=rot, fill=e["texto"], font=f(9), anchor="w")
            _ret_arredondado(tela, lx0 + 28, fy + 14, lx1 - 28, fy + 48, int(e.get("arredondamento", 2)),
                             fill=c("short_content_bkg_color"), outline=e["realce"] if e.get("estilo_borda") in ("moldura", "dupla") else "", width=1)
        _desenhar_botao_previa(tela, lx0 + 28, ly0 + 260, lx1 - 28, ly0 + 298, "Entrar", f(11, "bold"))
        tela.create_text(W - 8, H - 8, text="Prévia de Login" if _tem_pil else "Prévia aproximada de Login",
                         fill=c("low_contrast_text_content_foreground_color"), font=("Segoe UI", 8), anchor="se")

    def desenhar_previa():
        c = cores_derivadas(e)
        tela.delete("all")
        recortes.clear()
        W, H = max(tela.winfo_width(), 700), max(tela.winfo_height(), 560)
        f = lambda t, peso="normal": (e["fonte"], t, peso)
        if modo_previa.get() == "login":
            desenhar_previa_login(W, H, c, f)
            return

        tela.create_rectangle(0, 0, W, H, fill=c("bkg_color"), width=0)
        x0, y0, x1, y1 = 190, 36, W - 170, H - 76  # area do chat
        img = foto(e["chat"]) if e["chat"] else None
        if img:
            if e["ajuste"] == "centralizar":
                tela.create_image((x0 + x1) // 2, (y0 + y1) // 2, image=img)
            elif e["ajuste"] == "esticar" and _tem_pil and e["chat"] in imagens_pil:
                esticada = _PilImageTk.PhotoImage(imagens_pil[e["chat"]].resize((max(1, x1 - x0), max(1, y1 - y0))))
                recortes.append(esticada)
                tela.create_image(x0, y0, image=esticada, anchor="nw")
            else:  # sem Pillow, "esticar" aparece repetido
                for yy in range(y0, y1, img.height()):
                    for xx in range(x0, x1, img.width()):
                        tela.create_image(xx, yy, image=img, anchor="nw")
        elif e["chat"]:
            tela.create_text((x0 + x1) // 2, (y0 + y1) // 2, text="(o Tk não mostra JPG aqui; no Firecast aparece)",
                             fill=c("state_text_content_foreground_color"), font=f(10))
        marca = foto(e["marca"]) if e.get("marca") else None
        if marca:
            pos = e.get("posicao_marca", "centro")
            if pos == "canto_inf_dir":
                tela.create_image(x1 - 16, y1 - 16, image=marca, anchor="se")
            elif pos == "topo":
                tela.create_image((x0 + x1) // 2, y0 + 16, image=marca, anchor="n")
            else:
                tela.create_image((x0 + x1) // 2, (y0 + y1) // 2, image=marca)
        veu = 1 - e["intensidade"] / 100
        if e["chat"] and veu > 0.02:
            veu_im = _veu_pil(max(1, x1 - x0), max(1, y1 - y0), c("bkg_color"), veu)
            if veu_im:
                tela.create_image(x0, y0, image=veu_im, anchor="nw")
            elif veu > 0.05:
                tela.create_rectangle(x0, y0, x1, y1, fill=c("bkg_color"), width=0,
                                      stipple="gray75" if veu > 0.7 else "gray50" if veu > 0.4 else "gray25")

        eb = e.get("estilo_borda", "linha")
        if eb == "linha":
            tela.create_rectangle(x0, y0, x1, y0 + 2, fill=e["realce"], width=0)
        elif eb == "moldura":
            tela.create_rectangle(x0 + 1, y0 + 1, x1 - 1, y1 - 1, outline=e["realce"], width=1)
        elif eb == "dupla":
            tela.create_rectangle(x0 + 1, y0 + 1, x1 - 1, y1 - 1, outline=e["realce"], width=2)
            tela.create_rectangle(x0 + 6, y0 + 6, x1 - 6, y1 - 6, outline=escurecer(e["realce"], 0.6), width=1)
            for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
                tela.create_rectangle(cx, cy, cx + 14 * sx, cy + 3 * sy, fill=e["realce"], width=0)
                tela.create_rectangle(cx, cy, cx + 3 * sx, cy + 14 * sy, fill=e["realce"], width=0)

        # barra de abas e laterais (cobrem o que a imagem passou da area do chat)
        tela.create_rectangle(0, 0, W, y0, fill=c("dark_bkg_color"), width=0)
        if eb != "nenhuma":
            tela.create_rectangle(0, y0 - 2, W, y0, fill=e["realce"], width=0)
        tela.create_text(46, 18, text="Mesa 1", fill=c("face_color"), font=f(11, "bold"), anchor="w")
        tela.create_rectangle(38, y0 - 4, 120, y0 - 1, fill=c("dominant_color"), width=0)
        tela.create_rectangle(0, y0, 36, H, fill=c("dark_bkg_color"), width=0)
        tela.create_rectangle(36, y0, x0, H, fill=c("sidebar_content_bkg_color"), width=0)

        def painel(a, b, d, h):
            pimg = foto(e["painel"]) if e.get("painel") else None
            if pimg:
                for yy in range(b, h, pimg.height()):
                    for xx in range(a, d, pimg.width()):
                        cw, ch = min(pimg.width(), d - xx), min(pimg.height(), h - yy)
                        if _tem_pil and e["painel"] in imagens_pil:
                            pedaco = _PilImageTk.PhotoImage(imagens_pil[e["painel"]].crop((0, 0, cw, ch)))
                        else:
                            pedaco = tk.PhotoImage(width=cw, height=ch)
                            pedaco.tk.call(pedaco, "copy", pimg, "-from", 0, 0, cw, ch)
                        recortes.append(pedaco)
                        tela.create_image(xx, yy, image=pedaco, anchor="nw")
                veu_p = 1 - int(e.get("forca_painel", 20)) / 100
                if veu_p > 0:
                    veu_im = _veu_pil(max(1, d - a), max(1, h - b), c("bkg_color"), veu_p)
                    if veu_im:
                        tela.create_image(a, b, image=veu_im, anchor="nw")
                    else:
                        tela.create_rectangle(a, b, d, h, fill=c("bkg_color"), width=0,
                                              stipple="gray75" if veu_p > 0.7 else "gray50" if veu_p > 0.4 else "gray25")
            if eb in ("moldura", "dupla"):
                tela.create_rectangle(a, b, d - 1, h - 1, outline=escurecer(e["realce"], 0.75), width=1)

        painel(36, y0, x0, H)
        _ret_arredondado(tela, 46, y0 + 10, x0 - 10, y0 + 36, int(e.get("arredondamento", 2)),
                         fill=c("sidebar_search_edit_bkg_color"), outline="", width=0)
        tela.create_text(54, y0 + 23, text="Procurar na biblioteca", fill=c("sidebar_toolbar_label_font_color"), font=f(9), anchor="w")
        for i, n in enumerate(["Cenário", "Fichas", "NPCs", "Sistema"]):
            tela.create_text(58, y0 + 58 + i * 26, text=n, fill=c("face_color"), font=f(10, "bold"), anchor="w")
        tela.create_rectangle(x1, y0, W, H, fill=c("sidebar_content_bkg_color"), width=0)
        painel(x1, y0, W, H)
        tela.create_text(x1 + 14, y0 + 16, text="Mestre", fill=c("face_color"), font=f(10, "bold"), anchor="w")
        tela.create_oval(x1 + 14, y0 + 34, x1 + 42, y0 + 62, fill=c("content_bkg_color"), width=0)
        tela.create_oval(x1 + 34, y0 + 52, x1 + 44, y0 + 62, fill=c("online_state_color"), width=0)
        tela.create_text(x1 + 50, y0 + 46, text="Dhanriel", fill=c("face_color"), font=f(10), anchor="w")
        # mensagens
        tam = e["tamanho_chat"]
        y = y0 + 18
        for quem, texto in (("[19:24]", "Dhanriel entrou"), ("Aria", "Gente, era a minha vez? Eu só fui pegar uma água!"),
                            ("Mestre", "Aria... isso foi há três rodadas. Rolem iniciativa!"), ("Kael", "Dhanriel rolou 1d20 + 5 = 23 {18}")):
            if quem.startswith("["):
                tela.create_text(x0 + 16, y, text=quem, fill=c("low_contrast_text_content_foreground_color"), font=f(tam - 4), anchor="nw")
                tela.create_text(x0 + 76, y, text=texto, fill=c("state_text_content_foreground_color"), font=f(tam - 3), anchor="nw")
                y += tam + 18
                continue
            tela.create_text(x0 + 16, y, text=quem, fill=c("high_contrast_text_content_foreground_color"), font=f(tam - 3, "bold"), anchor="nw")
            tela.create_text(x0 + 16, y + tam + 6, text=texto, fill=c("text_content_foreground_color"), font=f(tam - 2), anchor="nw",
                             width=x1 - x0 - 32)
            y += 2 * tam + 26
        # cartoes do inicio, "ha vagas" e o aviso de mencao
        cy = y1 - 98
        ra = int(e.get("arredondamento", 2))
        for i, (k, n) in enumerate((("alt1_card_color", "Explorar"), ("alt2_card_color", "Criar mesa"),
                                    ("alt3_card_color", "Amigos"), ("alt4_card_color", "Conta"))):
            cx = x0 + 16 + i * 112
            _ret_arredondado(tela, cx, cy, cx + 104, cy + 70, ra, fill=c(k), outline="", width=0)
            tela.create_text(cx + 10, cy + 52, text=n, fill="#FFFFFF", font=f(9, "bold"), anchor="w")
        tela.create_rectangle(x0 + 470, cy, x0 + 540, cy + 20, fill=c("preponent_color_background_regular_text_contrasted"), width=0)
        tela.create_text(x0 + 505, cy + 10, text="Há vagas", fill="#FFFFFF", font=f(8, "bold"))
        tela.create_oval(x0 + 470, cy + 30, x0 + 490, cy + 50, fill=c("listview_notification_badge_color"), width=0)
        tela.create_text(x0 + 480, cy + 40, text="3", fill="#FFFFFF", font=f(8, "bold"))
        tela.create_text(x0 + 500, cy + 40, text="⚠ aviso", fill=c("warning_color"), font=f(9, "bold"), anchor="w")
        # caixa de digitar e botao
        tela.create_rectangle(x0, y1, x1, H, fill=c("short_content_bkg_color"), width=0)
        if eb in ("moldura", "dupla"):
            _ret_arredondado(tela, x0 + 8, y1 + 8, x1 - 160, H - 10, ra,
                             fill=c("short_content_bkg_color"), outline=e["realce"], width=1)
        tela.create_text(x0 + 18, y1 + 22, text="Digite uma mensagem...", fill=c("text_content_deempashized_foreground_color"),
                         font=f(tam - 3), anchor="w")
        _desenhar_botao_previa(tela, x1 - 150, H - 40, x1 - 12, H - 10, "Enviar", f(10, "bold"))
        tela.create_text(W - 8, H - 8, text="Prévia" if _tem_pil else "Prévia aproximada",
                         fill=c("low_contrast_text_content_foreground_color"), font=("Segoe UI", 8), anchor="se")

    def salvar():
        ler()
        try:
            a, _ = montar(e)
        except (OSError, ValueError) as erro:
            messagebox.showerror("Salvar", str(erro), parent=raiz)
            return None
        status.configure(text=f"Salva em skins/{a}.json e skins/{a}/. Para compartilhar, use Exportar .zip.")
        return a

    def abrir():
        p = filedialog.askopenfilename(parent=raiz, title="Abrir skin", initialdir=os.path.join(fcplus.HERE, "skins"),
                                       filetypes=[("Skin do Firecast Plus", "*.json")])
        if not p:
            return
        try:
            e.update(PADRAO)
            e.update(carregar(p))
        except (OSError, ValueError) as erro:
            messagebox.showerror("Abrir", str(erro), parent=raiz)
            return
        vnome.set(e["nome"])
        for k, v in variaveis.items():
            v.set(e[k])
        redesenhar()
        status.configure(text=f"Aberta: {os.path.basename(p)}")

    def exportar():
        a = salvar()
        if not a:
            return
        destino = filedialog.asksaveasfilename(parent=raiz, title="Exportar skin", defaultextension=".zip",
                                               initialfile=f"{a}.zip", filetypes=[("Pacote de skin", "*.zip")])
        if not destino:
            return
        try:
            exportar_zip(a, destino)
            status.configure(text=f"Exportada para {os.path.basename(destino)}")
        except (OSError, ValueError) as erro:
            messagebox.showerror("Exportar", str(erro), parent=raiz)

    def importar():
        origem = filedialog.askopenfilename(parent=raiz, title="Importar skin (.zip)",
                                            filetypes=[("Pacote de skin", "*.zip")])
        if not origem:
            return
        try:
            json_path = importar_zip(origem)
            e.update(PADRAO)
            e.update(carregar(json_path))
        except (OSError, ValueError, zipfile.BadZipFile) as erro:
            messagebox.showerror("Importar", str(erro), parent=raiz)
            return
        vnome.set(e["nome"])
        for k, v in variaveis.items():
            v.set(e[k])
        redesenhar()
        status.configure(text=f"Importada: {os.path.basename(json_path)}")

    def aplicar():
        if not messagebox.askyesno("Aplicar no Firecast", "O Firecast vai fechar e abrir de novo com a skin.\n"
                                   "Se você estiver numa mesa ao vivo, espere um intervalo.\n\nContinuar?", parent=raiz):
            return
        a = salvar()
        if not a:
            return
        try:
            fcplus.fechar_firecast()
            with open(os.path.join(fcplus.HERE, "skins", a + ".json"), encoding="utf-8") as f:
                fcplus.aplicar(json.load(f))
            os.startfile(fcplus.EXE)
            status.configure(text=f"Skin '{e['nome']}' aplicada. O Firecast está abrindo.")
        except Exception as erro:
            messagebox.showerror("Aplicar", str(erro), parent=raiz)

    def restaurar():
        if not messagebox.askyesno("Restaurar original", "O Firecast vai fechar e abrir de novo com o tema original.\n\nContinuar?",
                                   parent=raiz):
            return
        try:
            fcplus.fechar_firecast()
            fcplus.restaurar()
            os.startfile(fcplus.EXE)
            status.configure(text="Tema original restaurado.")
        except Exception as erro:
            messagebox.showerror("Restaurar", str(erro), parent=raiz)

    for v in variaveis.values():
        v.trace_add("write", redesenhar)
    tela.bind("<Configure>", redesenhar)
    raiz.after(50, redesenhar)
    raiz.mainloop()


def teste():
    import tempfile
    import xml.dom.minidom
    pasta = os.path.join(fcplus.HERE, "skins", "cyberpunk")
    assert tamanho_imagem(os.path.join(pasta, "chat.png")) == (512, 512)
    assert tamanho_imagem(os.path.join(pasta, "login1.jpg")) == (1920, 1152)
    assert apelido("Neon Árcade 2077!") == "neon_arcade_2077" and apelido("***") == "minha_skin"
    assert re.fullmatch(r"[a-z0-9_]{1,30}", apelido("x" * 50))
    # WCAG contrast
    assert abs(contraste_wcag("#FFFFFF", "#000000") - 21.0) < 0.05
    assert contraste_wcag("#EFE6D5", "#111318") > 12.0
    # frames antigos e novos
    xml.dom.minidom.parseString(frame_chat("fcplus_chat.png", 512, 512, "repetir", 60, "#F3E600"))
    dupla = xml.dom.minidom.parseString(frame_chat("fcplus_chat.png", 256, 256, "repetir", 90, "#D4AF37", "#111318",
                                                   ("fcplus_marca.png", 120, 120), "dupla", "canto_inf_dir"))
    assert len(dupla.getElementsByTagName("stroke")) == 2
    assert dupla.getElementsByTagName("image")[1].getAttribute("overflowX") == "none"
    pad_dupla = dupla.getElementsByTagName("padding")
    assert len(pad_dupla) == 1 and pad_dupla[0].getAttribute("left") == "10" and pad_dupla[0].getAttribute("bottom") == "10"
    topo = xml.dom.minidom.parseString(frame_chat("fcplus_chat.png", 256, 256, "repetir", 90, "#D4AF37", "#111318",
                                                  ("fcplus_marca.png", 120, 120), "moldura", "topo"))
    assert len(topo.getElementsByTagName("stroke")) == 1
    pad_topo = topo.getElementsByTagName("padding")
    assert len(pad_topo) == 1 and pad_topo[0].getAttribute("left") == "6" and pad_topo[0].getAttribute("bottom") == "6"
    nenhuma = xml.dom.minidom.parseString(frame_chat("fcplus_chat.png", 256, 256, "repetir", 100, "#D4AF37", "#111318",
                                                     None, "nenhuma", "centro"))
    assert len(nenhuma.getElementsByTagName("rectangle")) == 0 and len(nenhuma.getElementsByTagName("stroke")) == 0
    painel_xml = xml.dom.minidom.parseString(frame_painel("fcplus_painel.png", 224, 192, 20, "#09090B", xradius=2))
    assert painel_xml.documentElement.getAttribute("autoScaleX") == "true"
    assert len(painel_xml.getElementsByTagName("rectangle")) == 2
    painel_dupla = xml.dom.minidom.parseString(frame_painel("fcplus_painel.png", 256, 256, 30, "#111318", 4, "dupla", "#D4AF37"))
    assert len(painel_dupla.getElementsByTagName("stroke")) == 1
    painel_cheio = xml.dom.minidom.parseString(frame_painel("fcplus_painel.png", 224, 192, 100, "#09090B", xradius=0))
    assert len(painel_cheio.getElementsByTagName("rectangle")) == 1
    xml.dom.minidom.parseString(frame_chat_input("#111318", "#D4AF37", 4, "dupla"))
    xml.dom.minidom.parseString(frame_topbar("#D4AF37", "dupla"))
    for eb in ESTILOS_BOTAO:
        bs = frame_botoes("#8B2332", "#D4AF37", 4, eb)
        for v in bs.values():
            xml.dom.minidom.parseString(v)

    real = fcplus.HERE
    fcplus.HERE = tempfile.mkdtemp()
    try:
        e = dict(PADRAO, nome="Teste Neon", login=os.path.join(pasta, "login1.jpg"), chat=os.path.join(pasta, "chat.png"),
                 painel=os.path.join(pasta, "chat.png"), forca_painel=25)
        a, cfg = montar(e)
        assert a == "teste_neon" and cfg["cores"]["online_state_color"] == "#55EAD4"
        assert set(cfg["arquivos"]) == set(LOGIN) | {
            "themes/flat/frames/chat/fcplus_chat.png", FRAME_CHAT, "precompiled/" + FRAME_CHAT,
            "themes/flat/frames/panelStyle/fcplus_painel.png", FRAME_PAINEL, "precompiled/" + FRAME_PAINEL,
            FRAME_SIDEBAR, "precompiled/" + FRAME_SIDEBAR,
        }
        for origem in filter(None, cfg["arquivos"].values()):
            assert os.path.exists(os.path.join(fcplus.HERE, "skins", origem)), origem
        frame = xml.dom.minidom.parse(os.path.join(fcplus.HERE, "skins", a, "logRichEdit.xml"))
        assert len(frame.getElementsByTagName("rectangle")) == 1
        parcial = xml.dom.minidom.parseString(frame_chat("chat.png", 512, 512, "repetir", 60, "#FFA600", "#09090B"))
        fill = parcial.getElementsByTagName("fill")[0]
        assert fill.getAttribute("color") == "#09090B" and fill.getAttribute("opacity") == "0.4"
        assert cfg_reaberto_igual(a, cfg)
        # export / import zip
        zip_path = os.path.join(fcplus.HERE, "out.zip")
        exportar_zip(a, zip_path)
        shutil.rmtree(os.path.join(fcplus.HERE, "skins", a))
        os.remove(os.path.join(fcplus.HERE, "skins", a + ".json"))
        imp = importar_zip(zip_path)
        assert os.path.isfile(imp) and os.path.isfile(os.path.join(fcplus.HERE, "skins", a, "chat.png"))
        # zip malicioso com path traversal deve falhar
        zip_ruim = os.path.join(fcplus.HERE, "ruim.zip")
        with zipfile.ZipFile(zip_ruim, "w") as z:
            z.writestr("../fora.json", '{"base":{}}')
        try:
            importar_zip(zip_ruim)
            raise AssertionError("aceitou zip com path traversal")
        except ValueError:
            pass
        for ruim in (dict(e, destaque="vermelho"), dict(e, login=os.path.join(pasta, "chat.png")),
                     dict(e, estilo_borda="invalido"), dict(e, estilo_botao="invalido"), dict(e, arredondamento=20)):
            try:
                montar(ruim)
                raise AssertionError(ruim)
            except ValueError:
                pass
    finally:
        shutil.rmtree(fcplus.HERE)
        fcplus.HERE = real
    cor = cores_derivadas(dict(PADRAO))
    assert cor("dominant_color") == "#C5003C" and cor("bkg_color") == "#000000" and cor("warning_color") == "#F3E600"
    print("ok")


def cfg_reaberto_igual(a, cfg):
    with open(os.path.join(fcplus.HERE, "skins", a + ".json"), encoding="utf-8") as f:
        salvo = json.load(f)
    return salvo == json.loads(json.dumps(cfg))


if __name__ == "__main__":
    teste() if "--teste" in sys.argv else janela()
