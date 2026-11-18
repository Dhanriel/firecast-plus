"""Gera malha contínua e emblema separado da NERV. Pillow é usado só na criação."""
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont
import editor_skins as ed

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'skins/nerv'


def malha(w, h):
    im = Image.new('RGB', (w, h), '#09090B')
    d = ImageDraw.Draw(im)
    for y in range(-96, h + 96, 48):
        for x in range(-56, w + 56, 56):
            xx = x + (28 if y // 48 % 2 else 0)
            d.polygon([(xx, y - 32), (xx + 28, y - 16), (xx + 28, y + 16),
                       (xx, y + 32), (xx - 28, y + 16), (xx - 28, y - 16)], outline='#382029')
    return im


def main():
    OUT.mkdir(exist_ok=True)
    tile = malha(224, 192)  # períodos inteiros nos dois eixos, incluindo o deslocamento entre fileiras
    mosaico = Image.new('RGB', (448, 384))
    for y in (0, 192):
        for x in (0, 224):
            mosaico.paste(tile, (x, y))
    assert ImageChops.difference(mosaico, malha(448, 384)).getbbox() is None, 'emenda na malha'
    tile.save(OUT / 'chat.png')
    tile.save(OUT / 'painel.png')

    marca = Image.new('RGBA', (440, 440))
    d = ImageDraw.Draw(marca)
    d.arc((28, 28, 412, 412), 30, 325, fill='#71313A', width=3)
    d.arc((47, 47, 393, 393), 215, 505, fill='#5A4222', width=2)
    font = ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf', 96)
    d.text((220, 206), 'NERV', font=font, fill='#65232E', anchor='mm')
    font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 12)
    d.text((220, 266), 'MAGI / TACTICAL COMMUNICATIONS', font=font, fill='#84613E', anchor='mm')
    d.text((220, 290), 'SECURE CHANNEL  :  LINK STABLE', font=font, fill='#634B31', anchor='mm')
    marca.save(OUT / 'marca.png')

    # Prévia do fundo em uma área próxima à do chat; não é uma captura do Firecast.
    previa = malha(1232, 806).convert('RGBA')
    previa.alpha_composite(marca, ((1232 - 440) // 2, (806 - 440) // 2))
    previa.convert('RGB').save(ROOT / 'docs/nerv-chat-preview.png')
    e = dict(ed.PADRAO, nome='NERV', fonte='Bahnschrift', tamanho_chat=14,
             login=str(OUT/'login.jpg'), chat=str(OUT/'chat.png'), painel=str(OUT/'painel.png'),
             marca=str(OUT/'marca.png'), intensidade=100, forca_painel=20, ajuste='repetir')
    e.update({k: v for (k, _, _), v in zip(ed.CORES, ed.PRESETS['NERV'])})
    ed.montar(e)


if __name__ == '__main__':
    main()
