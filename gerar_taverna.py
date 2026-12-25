"""Gera os graficos da skin Taverna (carvalho, ambar e verde-ervas) em skins/taverna/."""
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

import editor_skins as ed

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "skins" / "taverna"

OAK = (26, 20, 16)         # #1A1410
AMBAR = (224, 169, 82)     # #E0A952
COBRE = (140, 74, 32)      # #8C4A20
ERVA = (78, 154, 111)      # #4E9A6F


def malha_chat(w, h):
    """Tabuas escuras horizontais sutis com veios geometricos continuos."""
    im = Image.new("RGBA", (w, h), OAK + (255,))
    d = ImageDraw.Draw(im)
    plank_h = 64
    for y in range(0, h, plank_h):
        tom = 22 + ((y // plank_h) % 2) * 4
        d.rectangle((0, y, w, y + plank_h - 1), fill=(tom + 6, tom, tom - 4, 255))
        d.line([(0, y), (w, y)], fill=(14, 10, 8, 255), width=2)
        d.line([(0, y + 2), (w, y + 2)], fill=AMBAR + (16,), width=1)
        # veios suaves periodicos (periodo fixo 256 px, repetido a cada ladrilho)
        for k in range(3):
            yy = y + 14 + k * 16
            for ox in range(0, w, 256):
                pts = [(ox + x, yy + math.sin(2 * math.pi * x / 256 + k) * 2.5) for x in range(0, 257, 8)]
                d.line(pts, fill=(44, 33, 24, 110), width=1)
        # emenda vertical alternada com pregos de cobre discretos (repete a cada 256 px)
        offset = ((y // plank_h) % 2) * 128 + 64
        for jx in range(offset, w, 256):
            d.line([(jx, y), (jx, y + plank_h)], fill=(14, 10, 8, 255), width=1)
            d.ellipse((jx - 6, y + 10, jx - 4, y + 12), fill=AMBAR + (42,))
            d.ellipse((jx + 4, y + plank_h - 12, jx + 6, y + plank_h - 10), fill=AMBAR + (42,))
    return im.convert("RGB")


def malha_painel(w, h):
    """Trama de madeira e ferragens em cobre/ambar para paineis laterais."""
    im = Image.new("RGBA", (w, h), OAK + (255,))
    d = ImageDraw.Draw(im)
    for y in range(0, h, 32):
        d.line([(0, y), (w, y)], fill=(42, 31, 23, 255), width=1)
    for x in range(0, w, 64):
        d.line([(x, 0), (x, h)], fill=(36, 26, 20, 255), width=1)
    for y in range(0, h, 64):
        for x in range(0, w, 64):
            d.polygon([(x + 32, y + 28), (x + 36, y + 32), (x + 32, y + 36), (x + 28, y + 32)], fill=AMBAR + (38,))
    return im.convert("RGB")


def desenhar_marca(lado=400):
    """Brasao de taverna (caneca estilizada / folha e aro de barril dourado)."""
    ss = 2
    n = lado * ss
    cx = cy = n // 2
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((cx - 170 * ss, cy - 170 * ss, cx + 170 * ss, cy + 170 * ss), outline=AMBAR + (66,), width=4)
    d.ellipse((cx - 152 * ss, cy - 152 * ss, cx + 152 * ss, cy + 152 * ss), outline=COBRE + (58,), width=2)
    for k in range(8):
        ang = k * (math.pi / 4)
        rx, ry = cx + 161 * ss * math.cos(ang), cy + 161 * ss * math.sin(ang)
        d.ellipse((rx - 5 * ss, ry - 5 * ss, rx + 5 * ss, ry + 5 * ss), fill=AMBAR + (76,))
    # escudo quente de taverna
    d.polygon([
        (cx, cy - 92 * ss), (cx + 76 * ss, cy - 52 * ss),
        (cx + 62 * ss, cy + 44 * ss), (cx, cy + 98 * ss),
        (cx - 62 * ss, cy + 44 * ss), (cx - 76 * ss, cy - 52 * ss),
    ], fill=COBRE + (40,), outline=AMBAR + (78,), width=4)
    # calice / caneca minimalista
    d.rounded_rectangle((cx - 30 * ss, cy - 30 * ss, cx + 30 * ss, cy + 48 * ss), radius=8 * ss,
                        fill=AMBAR + (48,), outline=AMBAR + (88,), width=3)
    d.arc((cx + 22 * ss, cy - 16 * ss, cx + 52 * ss, cy + 32 * ss), -90, 90, fill=AMBAR + (84,), width=5)
    d.polygon([(cx - 18 * ss, cy - 30 * ss), (cx, cy - 54 * ss), (cx + 18 * ss, cy - 30 * ss)], fill=ERVA + (52,))
    return im.resize((lado, lado), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    chat = malha_chat(256, 256)
    m_c = Image.new("RGB", (512, 512))
    for oy in (0, 256):
        for ox in (0, 256):
            m_c.paste(chat, (ox, oy))
    assert ImageChops.difference(m_c, malha_chat(512, 512)).getbbox() is None, "emenda em taverna/chat.png"
    chat.save(OUT / "chat.png", optimize=True)

    painel = malha_painel(256, 256)
    m_p = Image.new("RGB", (512, 512))
    for oy in (0, 256):
        for ox in (0, 256):
            m_p.paste(painel, (ox, oy))
    assert ImageChops.difference(m_p, malha_painel(512, 512)).getbbox() is None, "emenda em taverna/painel.png"
    painel.save(OUT / "painel.png", optimize=True)

    desenhar_marca(400).save(OUT / "marca.png", optimize=True)

    login = OUT / "login.jpg"
    e = dict(
        ed.PADRAO,
        nome="Taverna",
        fonte="Georgia",
        tamanho_chat=14,
        login=str(login) if login.is_file() else "",
        chat=str(OUT / "chat.png"),
        painel=str(OUT / "painel.png"),
        marca=str(OUT / "marca.png"),
        ajuste="repetir",
        intensidade=90,
        forca_painel=60,
        estilo_borda="moldura",
        estilo_botao="metalico",
        arredondamento=5,
        posicao_marca="centro",
    )
    e.update({k: v for (k, _, _), v in zip(ed.CORES, ed.PRESETS["Taverna"])})
    a, cfg = ed.montar(e)
    print(f"skin '{a}' gerada ({len(cfg['arquivos'])} arquivos mapeados)")


if __name__ == "__main__":
    main()
