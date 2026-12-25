"""Gera os graficos da skin Abismo (vazio cosmico, violeta e ciano astral) em skins/abismo/."""
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

import editor_skins as ed

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "skins" / "abismo"

VOID = (10, 11, 20)        # #0A0B14
VIOLETA = (91, 44, 142)    # #5B2C8E
CIANO = (56, 217, 192)     # #38D9C0
LAVANDA = (157, 124, 255)  # #9D7CFF


def malha_chat(w, h):
    """Campo estelar geometrico e arcos astrolabios sutis sem emendas."""
    im = Image.new("RGBA", (w, h), VOID + (255,))
    d = ImageDraw.Draw(im)
    step = 64
    for y in range(-step, h + step, step):
        for x in range(-step, w + step, step):
            # hexagonos estendidos / constelacoes
            d.ellipse((x - 16, y - 16, x + 16, y + 16), outline=LAVANDA + (22,), width=1)
            d.line([(x, y - 24), (x, y + 24)], fill=VIOLETA + (26,), width=1)
            d.line([(x - 24, y), (x + 24, y)], fill=VIOLETA + (26,), width=1)
            # estrela fixa na grade periodica
            d.ellipse((x + 31, y + 31, x + 33, y + 33), fill=CIANO + (38,))
            d.ellipse((x - 1, y - 1, x + 1, y + 1), fill=LAVANDA + (42,))
    return im.convert("RGB")


def malha_painel(w, h):
    """Trama diagonal astral em violeta profundo e ciano discreto."""
    im = Image.new("RGBA", (w, h), VOID + (255,))
    d = ImageDraw.Draw(im)
    step = 32
    for y in range(-step, h + step, step):
        for x in range(-step, w + step, step):
            d.line([(x, y), (x + step, y + step)], fill=VIOLETA + (42,), width=1)
            d.line([(x + step, y), (x, y + step)], fill=(22, 18, 42, 255), width=1)
            if ((x // step) + (y // step)) % 2 == 0:
                d.ellipse((x + 15, y + 15, x + 17, y + 17), fill=CIANO + (48,))
    return im.convert("RGB")


def desenhar_marca(lado=420):
    """Astrolabio cosmico com aneis concentricos, lua crescente e runas ciano."""
    ss = 2
    n = lado * ss
    cx = cy = n // 2
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for r, cor, w in (
        (188, LAVANDA + (64,), 3),
        (164, CIANO + (50,), 2),
        (132, VIOLETA + (72,), 4),
        (92, LAVANDA + (48,), 2),
    ):
        d.ellipse((cx - r * ss, cy - r * ss, cx + r * ss, cy + r * ss), outline=cor, width=w)
    # orbitas inclinadas
    d.ellipse((cx - 178 * ss, cy - 68 * ss, cx + 178 * ss, cy + 68 * ss), outline=CIANO + (46,), width=2)
    d.ellipse((cx - 68 * ss, cy - 178 * ss, cx + 68 * ss, cy + 178 * ss), outline=LAVANDA + (46,), width=2)
    # 12 pontos estelares
    for k in range(12):
        ang = k * (2 * math.pi / 12)
        px, py = cx + 164 * ss * math.cos(ang), cy + 164 * ss * math.sin(ang)
        rr = 5 * ss if k % 3 == 0 else 3 * ss
        d.ellipse((px - rr, py - rr, px + rr, py + rr), fill=(CIANO if k % 2 == 0 else LAVANDA) + (78,))
    # nucleo astral
    d.polygon([(cx, cy - 42 * ss), (cx + 16 * ss, cy - 16 * ss), (cx + 42 * ss, cy),
               (cx + 16 * ss, cy + 16 * ss), (cx, cy + 42 * ss), (cx - 16 * ss, cy + 16 * ss),
               (cx - 42 * ss, cy), (cx - 16 * ss, cy - 16 * ss)], fill=VIOLETA + (72,), outline=CIANO + (96,), width=3)
    return im.resize((lado, lado), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    chat = malha_chat(256, 256)
    m_c = Image.new("RGB", (512, 512))
    for oy in (0, 256):
        for ox in (0, 256):
            m_c.paste(chat, (ox, oy))
    assert ImageChops.difference(m_c, malha_chat(512, 512)).getbbox() is None, "emenda em abismo/chat.png"
    chat.save(OUT / "chat.png", optimize=True)

    painel = malha_painel(256, 256)
    m_p = Image.new("RGB", (512, 512))
    for oy in (0, 256):
        for ox in (0, 256):
            m_p.paste(painel, (ox, oy))
    assert ImageChops.difference(m_p, malha_painel(512, 512)).getbbox() is None, "emenda em abismo/painel.png"
    painel.save(OUT / "painel.png", optimize=True)

    desenhar_marca(420).save(OUT / "marca.png", optimize=True)

    login = OUT / "login.jpg"
    e = dict(
        ed.PADRAO,
        nome="Abismo",
        fonte="Trebuchet MS",
        tamanho_chat=14,
        login=str(login) if login.is_file() else "",
        chat=str(OUT / "chat.png"),
        painel=str(OUT / "painel.png"),
        marca=str(OUT / "marca.png"),
        ajuste="repetir",
        intensidade=90,
        forca_painel=60,
        estilo_borda="dupla",
        estilo_botao="borda",
        arredondamento=6,
        posicao_marca="centro",
    )
    e.update({k: v for (k, _, _), v in zip(ed.CORES, ed.PRESETS["Abismo"])})
    a, cfg = ed.montar(e)
    print(f"skin '{a}' gerada ({len(cfg['arquivos'])} arquivos mapeados)")


if __name__ == "__main__":
    main()
