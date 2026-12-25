"""Firecast Plus: monta/instala o plugin e aplica skins no Firecast 8.

  python fcplus.py plugin            monta plugin/ em dist/ e instala em %APPDATA%\\Firecast\\Plugins
  python fcplus.py paleta            mostra as cores do tema original
  python fcplus.py skin skins/X.json aplica uma skin, com cores e arquivos (feche o Firecast antes)
  python fcplus.py restaurar         volta o tema original
  python fcplus.py iniciar           abre o Firecast e fica ouvindo o plugin via HTTP local (127.0.0.1:47821)
  python fcplus.py piscar            pisca o Firecast na barra de tarefas (teste)
  python fcplus.py atalho            cria o atalho "Firecast Plus" na area de trabalho
  python fcplus.py pacote            monta o plugin e o zip de distribuicao em dist/
"""
import codecs, colorsys, ctypes, glob, hashlib, json, os, re, secrets, shutil, struct, subprocess, sys, threading, time, zipfile
from ctypes import wintypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
EXE = os.path.join(os.environ["LOCALAPPDATA"], "Firecast", "Firecast.exe")
RES = os.path.join(os.environ["LOCALAPPDATA"], "Firecast", "resource.zip")
BAK = RES + ".original"
ESTADO = RES + ".fcplus.json"  # ultima skin aplicada e o hash do resource.zip que ficou depois dela
PLUGINS = os.path.join(os.environ["APPDATA"], "Firecast", "Plugins")
VHD = os.path.join(PLUGINS, "momotoro.firecast.plus_vhd")  # pasta de arquivos do plugin
LOG = os.path.join(HERE, "fcplus.log")
LOG_MAX_BYTES = 200 * 1024
LOG_KEEP_LINES = 400
PORTA_AJUDANTE = 47821
MAX_CORPO_HTTP = 16 * 1024
PALETA = "precompiled/themes/flat.xml.bin"
TEMAS = ("precompiled/themes/", "temas/")
FONTES_TEMA = (b"Roboto", b"Lato")  # fonte do texto e dos titulos do tema flat
CHAT = ("logRichEditStyle", "chatInputRichEditStyle", "transparentChatInputRichEditStyle")
TAMANHO_CHAT = 14  # tamanho original do texto das mensagens
FONTE_RE = re.compile(r"^[A-Za-z0-9 _.+\-\u00C0-\u024F]{1,60}$")
_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_APLICANDO_LOCK = threading.Lock()
_USER32 = None
_KERNEL32 = None

# cada cor base puxa a sua familia de tons; a primeira chave e a referencia
FAMILIAS = {
    "destaque": ["color1", "color1_*", "action_button_2_background_down_color", "action_button_2_background_hover_color",
                 "action_button_focused_color", "small_action_button_background_color_dark",
                 "small_action_button_background_color_even_darker", "radiocard_selected_focused_color"],
    "fundo": ["color2", "color3", "color4", "color5", "color6", "color7", "color13", "color15", "color16",
              "color19", "color21", "color22", "color24", "color25"],
    "texto": ["color0", "color0_*", "color8", "color8_deemphasized", "color9", "color11", "color12", "color14",
              "color17", "color20"],
}

# cores nomeadas padrao (CSS / Delphi / FMX) em minusculas
CORES_NOMEADAS = {
    "aliceblue": "#F0F8FF", "antiquewhite": "#FAEBD7", "aqua": "#00FFFF", "aquamarine": "#7FFFD4",
    "azure": "#F0FFFF", "beige": "#F5F5DC", "bisque": "#FFE4C4", "black": "#000000",
    "blanchedalmond": "#FFEBCD", "blue": "#0000FF", "blueviolet": "#8A2BE2", "brown": "#A52A2A",
    "burlywood": "#DEB887", "cadetblue": "#5F9EA0", "chartreuse": "#7FFF00", "chocolate": "#D2691E",
    "coral": "#FF7F50", "cornflowerblue": "#6495ED", "cornsilk": "#FFF8DC", "crimson": "#DC143C",
    "cyan": "#00FFFF", "darkblue": "#00008B", "darkcyan": "#008B8B", "darkgoldenrod": "#B8860B",
    "darkgray": "#A9A9A9", "darkgreen": "#006400", "darkgrey": "#A9A9A9", "darkkhaki": "#BDB76B",
    "darkmagenta": "#8B008B", "darkolivegreen": "#556B2F", "darkorange": "#FF8C00", "darkorchid": "#9932CC",
    "darkred": "#8B0000", "darksalmon": "#E9967A", "darkseagreen": "#8FBC8F", "darkslateblue": "#483D8B",
    "darkslategray": "#2F4F4F", "darkslategrey": "#2F4F4F", "darkturquoise": "#00CED1", "darkviolet": "#9400D3",
    "deeppink": "#FF1493", "deepskyblue": "#00BFFF", "dimgray": "#696969", "dimgrey": "#696969",
    "dodgerblue": "#1E90FF", "firebrick": "#B22222", "floralwhite": "#FFFAF0", "forestgreen": "#228B22",
    "fuchsia": "#FF00FF", "gainsboro": "#DCDCDC", "ghostwhite": "#F8F8FF", "gold": "#FFD700",
    "goldenrod": "#DAA520", "gray": "#808080", "green": "#008000", "greenyellow": "#ADFF2F",
    "grey": "#808080", "honeydew": "#F0FFF0", "hotpink": "#FF69B4", "indianred": "#CD5C5C",
    "indigo": "#4B0082", "ivory": "#FFFFF0", "khaki": "#F0E68C", "lavender": "#E6E6FA",
    "lavenderblush": "#FFF0F5", "lawngreen": "#7CFC00", "lemonchiffon": "#FFFACD", "lightblue": "#ADD8E6",
    "lightcoral": "#F08080", "lightcyan": "#E0FFFF", "lightgoldenrodyellow": "#FAFAD2", "lightgray": "#D3D3D3",
    "lightgreen": "#90EE90", "lightgrey": "#D3D3D3", "lightpink": "#FFB6C1", "lightsalmon": "#FFA07A",
    "lightseagreen": "#20B2AA", "lightskyblue": "#87CEFA", "lightslategray": "#778899", "lightslategrey": "#778899",
    "lightsteelblue": "#B0C4DE", "lightyellow": "#FFFFE0", "lime": "#00FF00", "limegreen": "#32CD32",
    "linen": "#FAF0E6", "magenta": "#FF00FF", "maroon": "#800000", "mediumaquamarine": "#66CDAA",
    "mediumblue": "#0000CD", "mediumorchid": "#BA55D3", "mediumpurple": "#9370DB", "mediumseagreen": "#3CB371",
    "mediumslateblue": "#7B68EE", "mediumspringgreen": "#00FA9A", "mediumturquoise": "#48D1CC", "mediumvioletred": "#C71585",
    "midnightblue": "#191970", "mintcream": "#F5FFFA", "mistyrose": "#FFE4E1", "moccasin": "#FFE4B5",
    "navajowhite": "#FFDEAD", "navy": "#000080", "oldlace": "#FDF5E6", "olive": "#808000",
    "olivedrab": "#6B8E23", "orange": "#FFA500", "orangered": "#FF4500", "orchid": "#DA70D6",
    "palegoldenrod": "#EEE8AA", "palegreen": "#98FB98", "paleturquoise": "#AFEEEE", "palevioletred": "#DB7093",
    "papayawhip": "#FFEFD5", "peachpuff": "#FFDAB9", "peru": "#CD853F", "pink": "#FFC0CB",
    "plum": "#DDA0DD", "powderblue": "#B0E0E6", "purple": "#800080", "rebeccapurple": "#663399",
    "red": "#FF0000", "rosybrown": "#BC8F8F", "royalblue": "#4169E1", "saddlebrown": "#8B4513",
    "salmon": "#FA8072", "sandybrown": "#F4A460", "seagreen": "#2E8B57", "seashell": "#FFF5EE",
    "sienna": "#A0522D", "silver": "#C0C0C0", "skyblue": "#87CEEB", "slateblue": "#6A5ACD",
    "slategray": "#708090", "slategrey": "#708090", "snow": "#FFFAFA", "springgreen": "#00FF7F",
    "steelblue": "#4682B4", "tan": "#D2B48C", "teal": "#008080", "thistle": "#D8BFD8",
    "tomato": "#FF6347", "turquoise": "#40E0D0", "violet": "#EE82EE", "wheat": "#F5DEB3",
    "white": "#FFFFFF", "whitesmoke": "#F5F5F5", "yellow": "#FFFF00", "yellowgreen": "#9ACD32",
    "null": "#000000",
}


def original():
    return BAK if os.path.exists(BAK) else RES


def versao_plugin():
    with open(os.path.join(HERE, "plugin", "module.xml"), encoding="utf-8") as f:
        m = re.search(r"<version>(.+?)</version>", f.read())
    return m.group(1) if m else "0.0.0"


def arquivos_do_firecast():
    """SDK Lua e som de mencao, tirados do Firecast instalado: nada do Firecast vai no repositorio nem no download.
    O instalar.ps1 faz o mesmo no PC de quem instala."""
    out = {}
    with zipfile.ZipFile(original()) as res:
        out["sons/highlight.mp3"] = res.read("sons/highlight.mp3")
        # o Firecast nao fornece o SDK Lua aos plugins: todo .rpk leva sdk/ e a tabela de textos de um plugin padrao
        with zipfile.ZipFile(res.open("complementosPadroes/AutoUpdater.rpk")) as au:
            for n in au.namelist():
                if n.startswith("sdk/") or n == "_rdkCompiledLang.cln":
                    out[n] = au.read(n)
    return out


def build_plugin(instalar=True):
    """instalar=False monta so a base (o que vai no download); senao completa com o Firecast daqui e instala."""
    src = os.path.join(HERE, "plugin")
    files = {}
    for root, _, names in os.walk(src):
        for n in names:
            p = os.path.join(root, n)
            with open(p, "rb") as f:
                files[os.path.relpath(p, src).replace("\\", "/")] = f.read()
    xml = files["module.xml"].decode("utf-8")
    pid = re.search(r"<id>(.+?)</id>", xml).group(1)
    os.makedirs(os.path.join(HERE, "dist"), exist_ok=True)
    out = os.path.join(HERE, "dist", pid + ".rpk")
    if instalar:
        files.update(arquivos_do_firecast())
        digest = hashlib.sha1(b"".join(files[k] for k in sorted(files))).hexdigest()
        attrs = f' compilationDate="{time.strftime("%d%m%Y%H%M%S")}" compilationDigest="{digest}" compilationUniqueID="{secrets.token_hex(12)}"'
        files["module.xml"] = xml.replace("<module ", "<module" + attrs + " ", 1).encode("utf-8")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in files.items():
            z.writestr(k, v)
    if not instalar:
        return out
    dest = os.path.join(PLUGINS, pid.lower() + ".rpk")
    os.makedirs(PLUGINS, exist_ok=True)
    try:
        shutil.copyfile(out, dest)
    except PermissionError as e:
        raise PermissionError(f"montado em {out}, mas o Firecast esta aberto e trava o plugin: feche e rode de novo") from e
    print(f"ok: {out}\ninstalado: {dest}\nreinicie o Firecast e digite /fc numa mesa")


def pacote():
    """dist/FirecastPlus-<versao>.zip: o que um usuario precisa para instalar (plugin montado, instalador e ajudante)."""
    build_plugin(instalar=False)
    versao = versao_plugin()
    out = os.path.join(HERE, "dist", f"FirecastPlus-{versao}.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n in ("dist/momotoro.firecast.plus.rpk", "instalar.bat", "instalar.ps1", "fcplus.py", "Firecast Plus.pyw",
                  "editor_skins.py", "Editor de Skins.pyw", "README.md", "LICENSE"):
            z.write(os.path.join(HERE, n), "FirecastPlus/" + n)
        # O ZIP leva apenas skins versionadas; arquivos locais podem conter dados pessoais.
        for p in subprocess.check_output(["git", "ls-files", "-z", "--", "skins"], cwd=HERE, creationflags=_NO_WINDOW).decode().split("\0"):
            if p:
                z.write(os.path.join(HERE, p), "FirecastPlus/" + p)
    print("pacote:", out)


def ler_paleta(b):
    # formato: versao(1) contagem(u16) e pares de strings [0x06, tamanho(1), bytes]
    assert b[0] == 3, "formato de paleta desconhecido"
    n, p, out = struct.unpack("<H", b[1:3])[0], 3, {}

    def s(p):
        assert b[p] == 6, f"string esperada no byte {p}"
        return b[p + 2:p + 2 + b[p + 1]].decode("utf-8"), p + 2 + b[p + 1]

    for _ in range(n):
        k, p = s(p)
        out[k], p = s(p)
    return out


def _tok(d, p):
    """Le um valor no formato binario do Delphi (TPF0) a partir do byte p: devolve (valor, posicao seguinte)."""
    t = d[p]
    if t == 6:
        return d[p + 2:p + 2 + d[p + 1]].decode("utf-8"), p + 2 + d[p + 1]
    if t in (2, 3, 4):
        n = {2: 1, 3: 2, 4: 4}[t]
        return int.from_bytes(d[p + 1:p + 1 + n], "little", signed=True), p + 1 + n
    if t == 0x12:
        n = struct.unpack("<i", d[p + 1:p + 5])[0]
        return d[p + 5:p + 5 + 2 * n].decode("utf-16le"), p + 5 + 2 * n
    raise ValueError(f"tipo {t:#x} desconhecido no byte {p}")


def _str(s):
    b = s.encode("utf-8")
    if len(b) > 255:
        raise ValueError(f"texto longo demais para formato binario (max 255 bytes): {s!r}")
    return b"\x06" + bytes([len(b)]) + b


def _int(n):
    for t, k in ((2, 1), (3, 2), (4, 4)):
        if -(1 << (8 * k - 1)) <= n < 1 << (8 * k - 1):
            return bytes([t]) + n.to_bytes(k, "little", signed=True)
    raise ValueError(f"inteiro fora do intervalo de 32 bits: {n}")


def _emendar(d, trocas):
    out, ult = [], 0
    for a, b, novo in trocas:
        out += [d[ult:a], novo]
        ult = b
    return b"".join(out + [d[ult:]])


def fontes_xml(d, fonte, delta):
    """flat.xml.bin = paleta + classes de estilo (nome, nome, atributos proprios, atributos herdados, pais).
    Troca a familia Roboto/Lato e soma delta ao tamanho do texto das classes do chat."""
    trocas = []

    def s(p):
        q = _tok(d, p)[1]
        if fonte and d[p] == 6 and d[p + 2:q] in FONTES_TEMA:
            trocas.append((p, q, _str(fonte)))
        return q

    n, p = struct.unpack("<H", d[1:3])[0], 3
    for _ in range(2 * n):
        p = s(p)
    nc, p = _tok(d, p)
    for _ in range(nc):
        nome, p = _tok(d, p)
        p = _tok(d, p)[1]
        for _ in range(2):
            k, p = _tok(d, p)
            for _ in range(k):
                chave, p = _tok(d, p)
                v, q = _tok(d, p)
                if delta and nome in CHAT and chave in ("fontSize", "textPrompt_fontSize"):
                    trocas.append((p, q, _str(str(max(6, int(v) + delta)))))
                p = s(p)
        k, p = _tok(d, p)
        for _ in range(k):
            p = _tok(d, p)[1]
    assert p == len(d), "formato do flat.xml.bin mudou"
    return _emendar(d, trocas)


def fontes_style(d, fonte):
    """flat*.style = cabecalho, indice (nome, tamanho em bytes) e os estilos TPF0 em sequencia. A troca de fonte muda
    o tamanho dos estilos, entao o indice e refeito."""
    cab = b"FMX_STYLE 2.5\x01"
    assert d.startswith(cab), "formato do .style mudou"
    p, idx = len(cab), []
    while d[p] == 6:
        nome, p = _tok(d, p)
        t, p = _tok(d, p)
        idx.append((nome, t))
    assert d[p] == 0 and sum(t for _, t in idx) == len(d) - p - 1, "indice do .style nao bate"
    p += 1
    novo = fonte and _str(fonte)
    out_idx, blocos = [], []
    for nome, t in idx:
        b = d[p:p + t]
        p += t
        if fonte:
            b = re.sub(rb"\x06\x06Roboto|\x06\x04Lato", lambda m: novo, b)
        out_idx.append(_str(nome) + _int(len(b)))
        blocos.append(b)
    return cab + b"".join(out_idx) + b"\x00" + b"".join(blocos)


def fontes(nome, d, fonte, delta):
    if nome == PALETA:
        return fontes_xml(d, fonte, delta)
    if fonte and d.startswith(b"FMX_STYLE"):
        return fontes_style(d, fonte)
    if fonte and nome.endswith(".style"):  # temas/FC8Base.style, em texto
        return re.sub(rb"'(Roboto|Lato)'", b"'" + fonte.encode() + b"'", d)
    return d


def carregar_paleta():
    with zipfile.ZipFile(original()) as z:
        return ler_paleta(z.read(PALETA))


def resolver(pal, v):
    for _ in range(10):
        m = re.fullmatch(r"\$\((\w+)\)(\w*)", v)
        if not m:
            return v
        v = pal[m.group(1)] + m.group(2)
    return v


def paleta():
    pal = carregar_paleta()
    for k, v in pal.items():
        r = resolver(pal, v)
        print(f"{k:55} {r}" + (f"   ({v})" if r != v else ""))


def hls(h):
    return colorsys.rgb_to_hls(*(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))


def derivar(pal, base):
    """Da cor base de cada familia, recalcula os outros tons mantendo a diferenca de luz/saturacao do original."""
    cores = {}
    for fam, novo in base.items():
        chaves = FAMILIAS[fam]
        nh, nl, ns = hls(novo)
        rh, rl, rs = hls(resolver(pal, pal[chaves[0]]))
        for k in pal:
            if not any(k == c or (c.endswith("*") and k.startswith(c[:-1])) for c in chaves):
                continue
            v = resolver(pal, pal[k])
            if not re.fullmatch(r"#[0-9A-Fa-f]{6}", v):
                continue
            h, l, s = hls(v)
            if rs < 0.05:  # referencia cinza: a familia ganha a saturacao nova (e o matiz, se a nova nao for cinza)
                h, s = (nh if ns >= 0.05 else h), min(1, s + ns)
            else:
                h, s = (h + nh - rh) % 1, min(1, s * ns / rs)
            l = min(1, max(0, l + nl - rl))
            cores[k] = "#%02X%02X%02X" % tuple(round(c * 255) for c in colorsys.hls_to_rgb(h, l, s))
    return cores


def _caminho_skin_seguro(origem):
    """Garante que o arquivo da skin fique estritamente dentro de HERE/skins."""
    skins_dir = os.path.abspath(os.path.join(HERE, "skins"))
    alvo = os.path.abspath(os.path.join(skins_dir, origem))
    if os.path.commonpath([skins_dir, alvo]) != skins_dir:
        raise ValueError(f"caminho de arquivo fora de skins/: {origem!r}")
    if not os.path.isfile(alvo):
        raise FileNotFoundError(f"arquivo da skin nao encontrado: {origem!r}")
    return alvo


def validar_cfg(cfg):
    """Valida uma skin antes de fechar o Firecast ou mexer no resource.zip.
    Devolve (troca, fonte, delta, arquivos_resolvidos)."""
    if not isinstance(cfg, dict):
        raise ValueError("configuracao de skin invalida")
    pal = carregar_paleta()
    cores = derivar(pal, cfg.get("base", {}))
    cores.update(cfg.get("cores", {}))
    troca = {}
    for k, novo in cores.items():
        if k not in pal:
            raise ValueError(f"cor '{k}' nao existe na paleta (veja: python fcplus.py paleta)")
        velho = resolver(pal, pal[k])
        if not re.fullmatch(r"#[0-9A-Fa-f]{6}", velho) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", novo):
            raise ValueError(f"{k}: so da para trocar cores #RRGGBB ({velho} -> {novo})")
        troca[velho[1:].upper()] = novo[1:].upper().encode()
    fonte = cfg.get("fonte") or None
    if fonte == "Roboto":
        fonte = None
    if fonte and not FONTE_RE.fullmatch(fonte):
        raise ValueError(f"nome de fonte invalido: {fonte!r}")
    if fonte:
        _str(fonte)
    tam = int(cfg.get("tamanho_chat") or TAMANHO_CHAT)
    if not 10 <= tam <= 40:
        raise ValueError(f"tamanho do chat fora de 10..40: {tam}")
    delta = tam - TAMANHO_CHAT
    arquivos = cfg.get("arquivos") or {}
    if not isinstance(arquivos, dict):
        raise ValueError("campo 'arquivos' invalido")
    resolvidos = {}
    for nome, origem in arquivos.items():
        if not isinstance(nome, str) or not nome or nome.startswith("/") or ".." in nome.replace("\\", "/").split("/"):
            raise ValueError(f"caminho interno invalido: {nome!r}")
        if origem is None:
            resolvidos[nome] = None
        else:
            if not isinstance(origem, str):
                raise ValueError(f"origem invalida para {nome!r}: {origem!r}")
            resolvidos[nome] = _caminho_skin_seguro(origem)
    return troca, fonte, delta, resolvidos


def aplicar(cfg):
    troca, fonte, delta, arquivos = validar_cfg(cfg)

    # mesmo tamanho de texto, entao os arquivos binarios do Delphi continuam validos
    pat = re.compile(rb"(#|x[0-9A-Fa-f]{2})([0-9A-Fa-f]{6})")
    sub = lambda m: m.group(1) + troca.get(m.group(2).decode().upper(), m.group(2))

    if not os.path.exists(BAK):
        shutil.copyfile(RES, BAK)
    tmp = RES + ".tmp"
    try:
        with zipfile.ZipFile(BAK) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as zout:
            for info in zin.infolist():
                if info.filename in arquivos or (arquivos and info.filename == ".cache_hash"):
                    continue
                d = zin.read(info)
                if info.filename.startswith(TEMAS) and not info.filename.endswith((".png", ".jpg", ".ttf")):
                    d = pat.sub(sub, d)
                    if fonte or delta:
                        d = fontes(info.filename, d, fonte, delta)
                zout.writestr(info, d)
            marca = hashlib.sha1()
            for nome, caminho_origem in arquivos.items():
                if caminho_origem:  # ZipInfo = sem compressao, como todas as entradas do resource.zip
                    with open(caminho_origem, "rb") as f:
                        d = f.read()
                    marca.update(nome.encode() + d)
                    zout.writestr(zipfile.ZipInfo(nome), d)
            if arquivos:
                # o Firecast guarda os frames lidos do XML num cache amarrado a este hash: sem trocar, ele reusa o frame antigo
                zout.writestr(zipfile.ZipInfo(".cache_hash"), codecs.BOM_UTF8 + marca.hexdigest().encode())
        os.replace(tmp, RES)
    except PermissionError as e:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise PermissionError("resource.zip em uso: feche o Firecast e rode de novo") from e
    except Exception:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
        raise
    salvar_estado(cfg)
    print(f"skin '{cfg.get('nome', 'sem nome')}' aplicada ({len(troca)} cores). Abra o Firecast.")


def _sha1(caminho):
    h = hashlib.sha1()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def salvar_estado(cfg):
    with open(ESTADO, "w", encoding="utf-8") as f:
        json.dump({"skin": cfg, "sha1": _sha1(RES)}, f)


def verificar_atualizacao(aberto, perguntar):
    """Se uma atualizacao do Firecast trocou o resource.zip, ele vira o novo original e a ultima skin volta."""
    try:
        with open(ESTADO, encoding="utf-8") as f:
            est = json.load(f)
    except (OSError, ValueError):
        return "sem estado"
    if _sha1(RES) == est.get("sha1"):
        return "ok"
    skin_ = est.get("skin")
    if skin_ and aberto:
        if not perguntar():
            return "adiado"  # o backup antigo fica; pergunta de novo na proxima vez
        fechar_firecast()
    shutil.copyfile(RES, BAK)  # nunca recolorir a partir do original da versao velha
    if skin_:
        aplicar(skin_)
        return "reaplicada"
    salvar_estado(None)
    return "novo original"


def perguntar_reiniciar():
    MB_YESNO, MB_ICONQUESTION, MB_TOPMOST, IDYES = 0x4, 0x20, 0x40000, 6
    return ctypes.windll.user32.MessageBoxW(
        None, "O Firecast foi atualizado e voltou ao tema original.\nReaplicar a sua skin agora? (o Firecast vai reiniciar)",
        "Firecast Plus", MB_YESNO | MB_ICONQUESTION | MB_TOPMOST) == IDYES


def skin(path):
    with open(path, encoding="utf-8") as f:
        aplicar(json.load(f))


def restaurar():
    if not os.path.exists(BAK):
        raise FileNotFoundError("nada para restaurar")
    try:
        shutil.copyfile(BAK, RES)
    except PermissionError as e:
        raise PermissionError("resource.zip em uso: feche o Firecast e rode de novo") from e
    salvar_estado(None)
    print("tema original restaurado")


def listar_skins():
    """Le skins/*.json para o plugin listar presets atualizados (incluindo skins criadas no Editor)."""
    skins_dir = os.path.join(HERE, "skins")
    if not os.path.isdir(skins_dir):
        return []
    out = []
    for nome_arq in sorted(os.listdir(skins_dir)):
        if not nome_arq.endswith(".json"):
            continue
        sid = nome_arq[:-5]
        if not re.fullmatch(r"[a-z0-9_]{1,30}", sid):
            continue
        try:
            with open(os.path.join(skins_dir, nome_arq), encoding="utf-8") as f:
                cfg = json.load(f)
            if not isinstance(cfg, dict):
                continue
        except (OSError, ValueError):
            continue
        base = cfg.get("base") or {}
        cores = cfg.get("cores") or {}
        destaque = base.get("destaque") or cores.get("color1") or "#EB3449"
        fundo = base.get("fundo") or cores.get("color2") or "#212121"
        texto = base.get("texto") or cores.get("color0") or "#F2F2F2"
        out.append({
            "id": sid,
            "nome": str(cfg.get("nome") or sid),
            "destaque": str(destaque),
            "fundo": str(fundo),
            "texto": str(texto),
            "fonte": str(cfg.get("fonte") or "Roboto"),
            "tamanho_chat": int(cfg.get("tamanho_chat") or TAMANHO_CHAT),
            "tem_arquivos": bool(cfg.get("arquivos")),
        })
    return out


def atalho():
    """Cria na area de trabalho os atalhos "Firecast Plus" (Firecast com o ajudante) e "Editor de Skins Firecast Plus"."""
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    if not os.path.isfile(pyw):
        pyw = sys.executable
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:FC_LNK);"
        "$s.TargetPath=$env:FC_TARGET;"
        "$s.Arguments=$env:FC_ARGS;"
        "$s.WorkingDirectory=$env:FC_WD;"
        "$s.IconLocation=$env:FC_ICON;"
        "$s.Save()"
    )
    desktop = os.path.join(os.environ.get("USERPROFILE", ""), "Desktop")
    for nome, script in (("Firecast Plus", "Firecast Plus.pyw"), ("Editor de Skins Firecast Plus", "Editor de Skins.pyw")):
        alvo = os.path.join(HERE, script)
        env = dict(os.environ)
        if os.name == "nt":
            # descobre a area de trabalho real (pode estar redirecionada pelo OneDrive)
            lnk_ps = "[Environment]::GetFolderPath('Desktop')"
            res_desk = subprocess.run(["powershell", "-NoProfile", "-Command", lnk_ps],
                                      capture_output=True, text=True, check=True, creationflags=_NO_WINDOW)
            desktop = res_desk.stdout.strip() or desktop
        env["FC_LNK"] = os.path.join(desktop, f"{nome}.lnk")
        env["FC_TARGET"] = pyw
        env["FC_ARGS"] = f'"{alvo}"'
        env["FC_WD"] = HERE
        env["FC_ICON"] = f"{EXE},0"
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], env=env, check=True, creationflags=_NO_WINDOW)
        print(f"atalho '{nome}' criado na area de trabalho")


def firecast_aberto():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq Firecast.exe", "/NH"],
                         capture_output=True, creationflags=_NO_WINDOW).stdout or b""
    return b"firecast.exe" in out.lower()


def log(msg):
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > LOG_MAX_BYTES:
            with open(LOG, encoding="utf-8", errors="replace") as f:
                linhas = f.readlines()
            with open(LOG, "w", encoding="utf-8") as f:
                f.writelines(linhas[-LOG_KEEP_LINES:])
    except OSError:
        pass
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%d/%m %H:%M:%S ") + msg + "\n")


def fechar_firecast():
    # tenta fechar normalmente primeiro para o Firecast gravar NDB/XML abertos
    subprocess.run(["taskkill", "/IM", "Firecast.exe"], capture_output=True, creationflags=_NO_WINDOW)
    for _ in range(6):
        if not firecast_aberto():
            return
        time.sleep(0.5)
    subprocess.run(["taskkill", "/IM", "Firecast.exe", "/F"], capture_output=True, creationflags=_NO_WINDOW)
    for _ in range(30):  # espera o Firecast soltar o resource.zip
        if not firecast_aberto():
            break
        time.sleep(0.5)


def _hex(v):
    """O seletor de cor do Firecast devolve #RRGGBB, #RRGGBBAA ou, nas cores com nome, o nome ("Black", "White")."""
    if isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?", v):
        return v[:7].upper()
    try:
        return CORES_NOMEADAS[v.casefold()]
    except (AttributeError, KeyError):
        raise ValueError(f"cor invalida: {v!r}") from None


def cfg_do_pedido(pedido):
    """A janela /cores manda as tres cores, a fonte, o tamanho e, em presets com imagem, o nome de uma skin de skins/.
    Da skin vem as cores extras e os arquivos; a base, a fonte e o tamanho sao sempre os da janela."""
    if not isinstance(pedido, dict):
        raise ValueError("pedido invalido")
    cfg = {"nome": "do plugin", "base": {k: _hex(pedido[k]) for k in FAMILIAS if k in pedido},
           "fonte": pedido.get("fonte"), "tamanho_chat": pedido.get("tamanho_chat")}
    nome = pedido.get("skin")
    if nome:
        if not isinstance(nome, str) or not re.fullmatch(r"[a-z0-9_]{1,30}", nome):  # vira nome de arquivo
            raise ValueError(f"nome de skin invalido: {nome!r}")
        with open(os.path.join(HERE, "skins", nome + ".json"), encoding="utf-8") as f:
            base_skin = json.load(f)
        cfg = {**base_skin, **cfg}
    return cfg


def atender(pedido):
    fechar_firecast()
    try:
        if pedido.get("acao") == "restaurar":
            restaurar()
        else:
            aplicar(cfg_do_pedido(pedido))
        log(f"ok: {pedido}")
    except Exception as e:
        log(f"erro em {pedido}: {e}")
    os.startfile(EXE)


class FLASHWINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("hwnd", wintypes.HWND), ("dwFlags", wintypes.DWORD),
                ("uCount", wintypes.UINT), ("dwTimeout", wintypes.DWORD)]


def _user32():
    global _USER32
    if _USER32 is None:
        u = ctypes.WinDLL("user32")
        u.GetForegroundWindow.restype = wintypes.HWND
        u.GetWindow.restype = wintypes.HWND
        u.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
        get_long = getattr(u, "GetWindowLongPtrW", u.GetWindowLongW)
        get_long.restype = ctypes.c_ssize_t
        get_long.argtypes = [wintypes.HWND, ctypes.c_int]
        u.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
        u.IsWindowVisible.argtypes = [wintypes.HWND]
        u.FlashWindowEx.argtypes = [ctypes.POINTER(FLASHWINFO)]
        _USER32 = (u, get_long)
    return _USER32


def _kernel32():
    global _KERNEL32
    if _KERNEL32 is None:
        k = ctypes.WinDLL("kernel32")
        k.OpenProcess.restype = wintypes.HANDLE
        k.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        _KERNEL32 = k
    return _KERNEL32


def _exe_do_pid(pid):
    k = _kernel32()
    h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    buf, n = ctypes.create_unicode_buffer(520), wintypes.DWORD(520)
    ok = k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n))
    k.CloseHandle(h)
    return buf.value if ok else ""


def _pid(u, hwnd):
    pid = wintypes.DWORD()
    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def piscar():
    """Pisca o botao do Firecast na barra de tarefas, como o "Piscar" nativo, se ele nao estiver em foco."""
    u, get_long = _user32()
    pids, janelas = {}, []

    def eh_firecast(pid):
        if pid not in pids:
            pids[pid] = _exe_do_pid(pid).lower().endswith("\\firecast.exe")
        return pids[pid]

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cada(hwnd, _):
        # janela com botao na barra: visivel, sem WS_EX_TOOLWINDOW e sem dono ou com WS_EX_APPWINDOW (caso do Delphi)
        ex = get_long(hwnd, -20)
        if u.IsWindowVisible(hwnd) and not ex & 0x80 and (ex & 0x40000 or not u.GetWindow(hwnd, 4)):
            if eh_firecast(_pid(u, hwnd)):
                janelas.append(hwnd)
        return True

    u.EnumWindows(cada, 0)
    frente = u.GetForegroundWindow()
    if frente and eh_firecast(_pid(u, frente)):
        return 0
    for hwnd in janelas:  # FLASHW_TRAY | FLASHW_TIMERNOFG: pisca ate o usuario abrir a janela
        u.FlashWindowEx(ctypes.byref(FLASHWINFO(ctypes.sizeof(FLASHWINFO), hwnd, 0x0E, 0, 0)))
    return len(janelas)


def _limpar_arquivos_legados():
    """Remove sobras antigas de comunicacao via arquivo (piscar.txt, pedido.json, entrar_*.txt)."""
    if not os.path.isdir(VHD):
        return
    padroes = ("piscar.txt", "pedido.json", "entrar_*.txt", "entrar_*.txt.hold")
    for padrao in padroes:
        for caminho in glob.glob(os.path.join(VHD, padrao)):
            try:
                os.remove(caminho)
            except OSError:
                pass


def criar_servidor(porta=PORTA_AJUDANTE, atender_fn=None, piscar_fn=None):
    """Cria o servidor HTTP local (127.0.0.1) que substitui o polling de arquivos do VHD."""
    _atender = atender if atender_fn is None else atender_fn
    _piscar = piscar if piscar_fn is None else piscar_fn

    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            return

        def _responder(self, codigo, dados):
            corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def _checar_origem(self, exigir_cabecalho=False):
            # bloqueia requisicoes vindas de paginas web (CSRF contra localhost)
            if self.headers.get("Origin"):
                self._responder(403, {"ok": False, "erro": "origem nao permitida"})
                return False
            host = (self.headers.get("Host") or "").strip().lower()
            if not (host.startswith("127.0.0.1") or host.startswith("localhost")):
                self._responder(403, {"ok": False, "erro": "host invalido"})
                return False
            if exigir_cabecalho and self.headers.get("X-Firecast-Plus") != "1":
                self._responder(403, {"ok": False, "erro": "cabecalho X-Firecast-Plus ausente"})
                return False
            return True

        def do_GET(self):
            if not self._checar_origem(False):
                return
            caminho = urlparse(self.path).path
            if caminho == "/status":
                self._responder(200, {"ok": True, "versao": versao_plugin(), "skins": listar_skins()})
                return
            self._responder(404, {"ok": False, "erro": "rota desconhecida"})

        def do_POST(self):
            if not self._checar_origem(True):
                return
            caminho = urlparse(self.path).path
            if caminho == "/piscar":
                try:
                    n = _piscar()
                    self._responder(200, {"ok": True, "janelas": n})
                except Exception as e:
                    log(f"erro em /piscar: {e}")
                    self._responder(500, {"ok": False, "erro": str(e)})
                return
            if caminho == "/skin":
                try:
                    tam = int(self.headers.get("Content-Length") or "0")
                except ValueError:
                    self._responder(400, {"ok": False, "erro": "Content-Length invalido"})
                    return
                if tam > MAX_CORPO_HTTP:
                    self._responder(413, {"ok": False, "erro": "pedido grande demais"})
                    return
                bruto = self.rfile.read(tam) if tam > 0 else b"{}"
                try:
                    pedido = json.loads(bruto.decode("utf-8"))
                except (UnicodeDecodeError, ValueError):
                    self._responder(400, {"ok": False, "erro": "JSON invalido"})
                    return
                if not isinstance(pedido, dict):
                    self._responder(400, {"ok": False, "erro": "pedido invalido"})
                    return
                if pedido.get("acao") == "restaurar":
                    if not os.path.exists(BAK):
                        self._responder(400, {"ok": False, "erro": "nada para restaurar"})
                        return
                else:
                    try:
                        cfg = cfg_do_pedido(pedido)
                        validar_cfg(cfg)
                    except (OSError, ValueError) as e:
                        self._responder(400, {"ok": False, "erro": str(e)})
                        return
                if not _APLICANDO_LOCK.acquire(blocking=False):
                    self._responder(409, {"ok": False, "erro": "ja existe uma aplicacao em andamento"})
                    return

                def _executar():
                    try:
                        _atender(pedido)
                    finally:
                        _APLICANDO_LOCK.release()

                threading.Thread(target=_executar, daemon=True).start()
                self._responder(200, {"ok": True})
                return
            self._responder(404, {"ok": False, "erro": "rota desconhecida"})

    return ThreadingHTTPServer(("127.0.0.1", porta), _Handler)


def iniciar():
    try:  # porta local como trava: so um ajudante por vez
        srv = criar_servidor(PORTA_AJUDANTE)
    except OSError:
        sys.exit("o ajudante ja esta rodando")
    _limpar_arquivos_legados()
    try:
        log("resource.zip: " + verificar_atualizacao(firecast_aberto(), perguntar_reiniciar))
    except Exception as e:
        log(f"erro ao verificar o resource.zip: {e}")
    if not firecast_aberto():
        os.startfile(EXE)
    log(f"ajudante iniciado (http://127.0.0.1:{PORTA_AJUDANTE})")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    a = sys.argv[1:]
    cmds = {"plugin": build_plugin, "paleta": paleta, "restaurar": restaurar, "iniciar": iniciar, "atalho": atalho,
            "piscar": lambda: print(f"piscou {piscar()} janela(s)"), "pacote": pacote}
    try:
        if a and a[0] in cmds and len(a) == 1:
            cmds[a[0]]()
        elif len(a) == 2 and a[0] == "skin":
            skin(a[1])
        else:
            print(__doc__)
    except (ValueError, FileNotFoundError, PermissionError, RuntimeError) as e:
        print(f"erro: {e}", file=sys.stderr)
        sys.exit(1)
