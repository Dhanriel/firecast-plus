"""Gera os graficos da skin Terminal (CRT fosforo verde retro-futurista) em skins/terminal/."""
import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

import editor_skins as ed

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "skins" / "terminal"

BG = (7, 12, 8)            # #070C08
FOSFORO = (59, 255, 124)   # #3BFF7C
VERDE = (26, 107, 60)      # #1A6B3C
AMBAR = (200, 162, 50)     # #C8A232


def malha_chat(w, h):
    """Scanlines horizontais sutis + grade tatica CRT sem emendas."""
    im = Image.new("RGBA", (w, h), BG + (255,))
    d = ImageDraw.Draw(im)
    for y in range(0, h, 4):
        d.line([(0, y), (w, y)], fill=(11, 22, 13, 255), width=1)
    for x in range(0, w, 64):
        d.line([(x, 0), (x, h)], fill=FOSFORO + (14,), width=1)
    for y in range(0, h, 64):
        d.line([(0, y), (w, y)], fill=FOSFORO + (14,), width=1)
    for y in range(0, h, 64):
        for x in range(0, w, 64):
            d.line([(x - 3, y), (x + 3, y)], fill=FOSFORO + (36,), width=1)
            d.line([(x, y - 3), (x, y + 3)], fill=FOSFORO + (36,), width=1)
    return im.convert("RGB")


def malha_painel(w, h):
    """Grade de osciloscopio / CRT para barras laterais."""
    im = Image.new("RGBA", (w, h), BG + (255,))
    d = ImageDraw.Draw(im)
    for y in range(0, h, 32):
        d.line([(0, y), (w, y)], fill=VERDE + (55,), width=1)
    for x in range(0, w, 32):
        d.line([(x, 0), (x, h)], fill=VERDE + (40,), width=1)
    return im.convert("RGB")


def desenhar_marca(lado=360):
    """Retícula de radar / terminal tático em fosforo verde."""
    ss = 2
    n = lado * ss
    cx = cy = n // 2
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for r, op, w in ((162, 58, 3), (118, 42, 2), (72, 36, 2), (24, 54, 2)):
        d.ellipse((cx - r * ss, cy - r * ss, cx + r * ss, cy + r * ss), outline=FOSFORO + (op,), width=w)
    d.line([(cx - 170 * ss, cy), (cx + 170 * ss, cy)], fill=FOSFORO + (42,), width=2)
    d.line([(cx, cy - 170 * ss), (cx, cy + 170 * ss)], fill=FOSFORO + (42,), width=2)
    for k in range(36):
        ang = k * (2 * math.pi / 36)
        r0 = (150 if k % 3 == 0 else 156) * ss
        r1 = 162 * ss
        cor = AMBAR + (72,) if k % 9 == 0 else FOSFORO + (48,)
        d.line([(cx + r0 * math.cos(ang), cy + r0 * math.sin(ang)),
                (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))], fill=cor, width=2)
    # varredura diagonal de radar
    d.pieslice((cx - 160 * ss, cy - 160 * ss, cx + 160 * ss, cy + 160 * ss), -55, -20, fill=FOSFORO + (22,))
    return im.resize((lado, lado), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    chat = malha_chat(256, 256)
    m_c = Image.new("RGB", (512, 512))
    for oy in (0, 256):
        for ox in (0, 256):
            m_c.paste(chat, (ox, oy))
    assert ImageChops.difference(m_c, malha_chat(512, 512)).getbbox() is None, "emenda em terminal/chat.png"
    chat.save(OUT / "chat.png", optimize=True)

    painel = malha_painel(256, 256)
    m_p = Image.new("RGB", (512, 512))
    for oy in (0, 256):
        for ox in (0, 256):
            m_p.paste(painel, (ox, oy))
    assert ImageChops.difference(m_p, malha_painel(512, 512)).getbbox() is None, "emenda em terminal/painel.png"
    painel.save(OUT / "painel.png", optimize=True)

    desenhar_marca(360).save(OUT / "marca.png", optimize=True)

    login = OUT / "login.jpg"
    e = dict(
        ed.PADRAO,
        nome="Terminal",
        fonte="Consolas",
        tamanho_chat=14,
        login=str(login) if login.is_file() else "",
        chat=str(OUT / "chat.png"),
        painel=str(OUT / "painel.png"),
        marca=str(OUT / "marca.png"),
        ajuste="repetir",
        intensidade=92,
        forca_painel=55,
        estilo_borda="moldura",
        estilo_botao="borda",
        arredondamento=0,
        posicao_marca="canto_inf_dir",
    )
    e.update({k: v for (k, _, _), v in zip(ed.CORES, ed.PRESETS["Terminal"])})
    a, cfg = ed.montar(e)
    print(f"skin '{a}' gerada ({len(cfg['arquivos'])} arquivos mapeados)")


if __name__ == "__main__":
    main()
