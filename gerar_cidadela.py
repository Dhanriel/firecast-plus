"""Gera os graficos da skin Cidadela (inspirada em MMORPG classico de fantasia sombria) em skins/cidadela/.

  python gerar_cidadela.py   -> chat.png, painel.png, marca.png, docs/cidadela-chat-preview.png e skins/cidadela.json

Paleta: obsidiana (#111318), carmesim real (#8B2332), pergaminho claro (#EFE6D5),
        esmeralda arcana (#2FA88F) e ouro antigo (#D4AF37).
Precisa de Pillow e numpy so na geracao; o Editor de Skins e o ajudante usam apenas stdlib.
O login.jpg (1920x1152) deve ja estar em skins/cidadela/login.jpg.
"""
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw

import editor_skins as ed

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "skins" / "cidadela"

OBSIDIANA = (17, 19, 24)     # #111318
OURO = (212, 175, 55)        # #D4AF37
CARMESIM = (139, 35, 50)     # #8B2332
ESMERALDA = (47, 168, 143)   # #2FA88F


def malha_chat(w, h):
    """Padrao continuo de losangos em pedra escura / damasco com filigranas douradas discretas."""
    im = Image.new("RGB", (w, h), OBSIDIANA)
    rng = np.random.default_rng(17)
    base = np.asarray(im, np.float32)
    # grao periodico sutil (frequencias inteiras para nao deixar emenda nas bordas)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    onda = (
        np.sin(2 * np.pi * xx / 64.0) * np.cos(2 * np.pi * yy / 64.0) * 2.0
        + np.sin(2 * np.pi * (xx + yy) / 128.0) * 1.4
    )
    ruido = (rng.normal(0, 1.3, (h, w))).astype(np.float32)
    # suaviza ruido de forma periodica para nao quebrar ladrilho
    ruido_p = (ruido + np.roll(ruido, 1, 0) + np.roll(ruido, -1, 0) + np.roll(ruido, 1, 1) + np.roll(ruido, -1, 1)) / 5.0
    base = np.clip(base + (onda + ruido_p * 0.45)[..., None], 0, 255).astype(np.uint8)
    im = Image.fromarray(base, "RGB").convert("RGBA")

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    step = 64
    for y in range(-step, h + step, step):
        for x in range(-step, w + step, step):
            # losango externo fino
            pts = [(x, y - step // 2), (x + step // 2, y), (x, y + step // 2), (x - step // 2, y)]
            d.polygon(pts, outline=OURO + (24,))
            # losango interno ainda mais sutil
            s2 = step // 2 - 12
            pts2 = [(x, y - s2), (x + s2, y), (x, y + s2), (x - s2, y)]
            d.polygon(pts2, outline=CARMESIM + (22,))
            # pequeno floreio dourado na intersecao
            r = 4
            d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=OURO + (34,))
            # ponto arcanico esmeralda ultra discreto no centro de cada celula
            cx, cy = x + step // 2, y + step // 2
            d.ellipse((cx - 1, cy - 1, cx + 1, cy + 1), fill=ESMERALDA + (24,))
    return Image.alpha_composite(im, overlay).convert("RGB")


def malha_painel(w, h):
    """Textura continua de ardosia/couro trabalhado para barras laterais e paineis."""
    im = Image.new("RGBA", (w, h), OBSIDIANA + (255,))
    d = ImageDraw.Draw(im)
    step = 32
    for y in range(-step, h + step, step):
        for x in range(-step, w + step, step):
            d.line([(x, y), (x + step, y + step)], fill=(46, 44, 54, 255), width=1)
            d.line([(x + step, y), (x, y + step)], fill=(34, 33, 42, 255), width=1)
            if ((x // step) + (y // step)) % 2 == 0:
                d.rectangle((x + 14, y + 14, x + 17, y + 17), fill=OURO + (52,))
    # grade sutil a cada 64 px
    for i in range(0, w, 64):
        d.line([(i, 0), (i, h)], fill=OURO + (28,), width=1)
    for j in range(0, h, 64):
        d.line([(0, j), (w, j)], fill=OURO + (28,), width=1)
    return im.convert("RGB")


def desenhar_marca(lado=420):
    """Brasao / rosa dos ventos arcana da guilda em PNG RGBA (baixa opacidade para manter o chat legivel)."""
    ss = 2
    n = lado * ss
    cx = cy = n // 2
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Aneis concentricos ornamentais
    for r, cor, w in (
        (190, OURO + (72,), 4),
        (178, OURO + (36,), 2),
        (148, OURO + (58,), 3),
        (118, CARMESIM + (52,), 4),
        (68, OURO + (44,), 2),
    ):
        d.ellipse((cx - r * ss, cy - r * ss, cx + r * ss, cy + r * ss), outline=cor, width=w)

    # Marcas de bussola/runas ao redor do anel externo
    for k in range(24):
        ang = k * (2 * math.pi / 24)
        r0 = 152 * ss if k % 3 == 0 else 160 * ss
        r1 = 176 * ss
        larg = 4 if k % 6 == 0 else 2
        cor = OURO + (78 if k % 6 == 0 else 44,)
        d.line(
            [cx + r0 * math.cos(ang), cy + r0 * math.sin(ang),
             cx + r1 * math.cos(ang), cy + r1 * math.sin(ang)],
            fill=cor, width=larg,
        )

    # Estrela / rosa dos ventos de 4 pontas principais (ouro e carmesim)
    for idx in range(4):
        ang = idx * (math.pi / 2)
        p_ang = ang + math.pi / 2
        ponta = (cx + 168 * ss * math.cos(ang), cy + 168 * ss * math.sin(ang))
        esq = (cx + 26 * ss * math.cos(p_ang), cy + 26 * ss * math.sin(p_ang))
        dir_ = (cx - 26 * ss * math.cos(p_ang), cy - 26 * ss * math.sin(p_ang))
        centro = (cx, cy)
        d.polygon([ponta, esq, centro], fill=OURO + (64,), outline=OURO + (88,))
        d.polygon([ponta, dir_, centro], fill=CARMESIM + (58,), outline=OURO + (70,))

    # 4 pontas diagonais menores
    for idx in range(4):
        ang = idx * (math.pi / 2) + math.pi / 4
        p_ang = ang + math.pi / 2
        ponta = (cx + 112 * ss * math.cos(ang), cy + 112 * ss * math.sin(ang))
        esq = (cx + 16 * ss * math.cos(p_ang), cy + 16 * ss * math.sin(p_ang))
        dir_ = (cx - 16 * ss * math.cos(p_ang), cy - 16 * ss * math.sin(p_ang))
        centro = (cx, cy)
        d.polygon([ponta, esq, centro], fill=OURO + (42,))
        d.polygon([ponta, dir_, centro], fill=ESMERALDA + (34,))

    # Nucleo em losango dourado + joia esmeralda
    r_c = 28 * ss
    d.polygon([(cx, cy - r_c), (cx + r_c, cy), (cx, cy + r_c), (cx - r_c, cy)], fill=CARMESIM + (80,), outline=OURO + (108,), width=3)
    r_j = 12 * ss
    d.polygon([(cx, cy - r_j), (cx + r_j, cy), (cx, cy + r_j), (cx - r_j, cy)], fill=ESMERALDA + (92,), outline=OURO + (95,), width=2)

    return im.resize((lado, lado), Image.LANCZOS)


def verificar_emenda(fn, lado=256):
    # Gera apenas a malha deterministica sem ruido aleatorio para checar periodo
    tile = fn(lado, lado)
    mosaico = Image.new("RGB", (lado * 2, lado * 2))
    for oy in (0, lado):
        for ox in (0, lado):
            mosaico.paste(tile, (ox, oy))
    return tile, mosaico


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # Verifica emenda geometrica do painel
    painel, mosaico_p = verificar_emenda(malha_painel, 256)
    assert ImageChops.difference(mosaico_p, malha_painel(512, 512)).getbbox() is None, "emenda em painel.png"
    painel.save(OUT / "painel.png", optimize=True)

    chat = malha_chat(256, 256)
    chat.save(OUT / "chat.png", optimize=True)

    marca = desenhar_marca(420)
    marca.save(OUT / "marca.png", optimize=True)

    # Previa local do chat (similar a docs/nerv-chat-preview.png)
    previa = Image.new("RGB", (1232, 806), OBSIDIANA)
    for oy in range(0, 806, 256):
        for ox in range(0, 1232, 256):
            previa.paste(chat, (ox, oy))
    previa_rgba = previa.convert("RGBA")
    previa_rgba.alpha_composite(marca, ((1232 - 420) // 2, (806 - 420) // 2))
    dp = ImageDraw.Draw(previa_rgba)
    dp.rectangle((2, 2, 1229, 803), outline=OURO + (215,), width=3)
    dp.rectangle((8, 8, 1223, 797), outline=OURO + (95,), width=1)
    for cx, cy, sx, sy in ((0, 0, 1, 1), (1231, 0, -1, 1), (0, 805, 1, -1), (1231, 805, -1, -1)):
        x_a, x_b = sorted((cx, cx + 22 * sx))
        y_a, y_b = sorted((cy, cy + 5 * sy))
        dp.rectangle((x_a, y_a, x_b, y_b), fill=OURO + (240,))
        x_a, x_b = sorted((cx, cx + 5 * sx))
        y_a, y_b = sorted((cy, cy + 22 * sy))
        dp.rectangle((x_a, y_a, x_b, y_b), fill=OURO + (240,))
    previa_rgba.convert("RGB").save(ROOT / "docs" / "cidadela-chat-preview.png", optimize=True)

    login = OUT / "login.jpg"
    e = dict(
        ed.PADRAO,
        nome="Cidadela",
        fonte="Georgia",
        tamanho_chat=14,
        login=str(login) if login.is_file() else "",
        chat=str(OUT / "chat.png"),
        painel=str(OUT / "painel.png"),
        marca=str(OUT / "marca.png"),
        ajuste="repetir",
        intensidade=90,
        forca_painel=65,
        estilo_borda="dupla",
        estilo_botao="metalico",
        arredondamento=4,
        posicao_marca="centro",
    )
    e.update({k: v for (k, _, _), v in zip(ed.CORES, ed.PRESETS["Cidadela"])})
    a, cfg = ed.montar(e)
    print(f"skin '{a}' gerada ({len(cfg['arquivos'])} arquivos mapeados)")


if __name__ == "__main__":
    main()
