"""Gera as 5 auras animadas dos tokens (brancas/cinza; o mapa tinge com colorMask) em plugin/auras/.

  python gerar_aura.py   -> plugin/auras/{luz,chamas,sombrio,sagrado,relampago}.gif e docs/aura.gif

Todas compartilham TOKEN_CX=0.5, TOKEN_CY=0.5, TOKEN_R=0.2 (W=H=320, 30 quadros x 50ms = 1,5s),
para que aura.dlua centralize todas perfeitamente atras do token.
GIF so tem transparencia liga/desliga: a parte suave vira pontilhado Bayer, e a opacidade do mapa suaviza.
"""
import os

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
W = H = 320
N = 30
TOKEN_CX, TOKEN_CY = 0.5, 0.5
TOKEN_R = 0.2
SS = 2
FIM = 0.485
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 + 1 / 32


def anel(r, centro, largura):
    return np.clip(1 - np.abs(r - centro) / largura, 0, 1)


def _grade():
    n = W * SS
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    dx, dy = (x + 0.5) / n - TOKEN_CX, (y + 0.5) / n - TOKEN_CY
    r = np.hypot(dx, dy)
    ang = np.arctan2(dy, dx)
    borda = np.clip((FIM - r) / 0.035, 0, 1)
    dentro = np.clip((r - (TOKEN_R - 0.012)) / 0.01, 0, 1)
    return n, dx, dy, r, ang, borda, dentro


def _misturar(camadas, borda, dentro):
    alfa = np.zeros_like(borda)
    soma_b = np.zeros_like(borda)
    soma_a = np.full_like(borda, 1e-6)
    for a, b in camadas:
        alfa = np.maximum(alfa, a)
        soma_b += a * b
        soma_a += a
    alfa = np.clip(alfa * borda * dentro, 0, 1)
    brilho = np.clip(soma_b / soma_a, 0, 1)
    reduz = lambda m: m.reshape(H, SS, W, SS).mean(axis=(1, 3))
    return reduz(alfa), reduz(brilho)


def quadros_luz():
    n, dx, dy, r, ang, borda, dentro = _grade()
    rng = np.random.default_rng(7)
    faiscas = [(rng.uniform(0, 2 * np.pi), rng.uniform(0, 1), int(rng.choice([1, 1, 2])), rng.uniform(0.7, 1.3))
               for _ in range(22)]
    for k in range(N):
        t = k / N
        pulso = 0.5 + 0.5 * np.sin(2 * np.pi * t)
        camadas = []
        camadas.append((anel(r, TOKEN_R + 0.008, 0.02), 0.92 + 0.08 * pulso))
        fora = np.clip(r - TOKEN_R - 0.012, 0, None)
        camadas.append((np.clip(1.25 * np.exp(-fora / (0.022 + 0.014 * pulso)), 0, 1) * (r > TOKEN_R - 0.004), 0.7))
        rot_a = ang - 2 * np.pi * t / 8
        tracos = np.clip((np.sin(8 * rot_a) - 0.1) * 6, 0, 1) * anel(r, 0.37, 0.016)
        marcas = (np.cos(16 * rot_a + np.pi / 2) > 0.96) * anel(r, 0.37, 0.034)
        camadas.append((np.maximum(np.maximum(tracos, marcas), anel(r, 0.37, 0.006) * 0.8), 0.95))
        rot_b = ang + 2 * np.pi * t / 24
        fase = (rot_b * 24 / (2 * np.pi)) % 1 - 0.5
        pontos = np.clip((1 - np.hypot(fase * (2 * np.pi * 0.29 / 24), r - 0.29) / 0.012) * 2, 0, 1)
        camadas.append((pontos, 1.0))
        for j in range(2):
            p = (t + j / 2) % 1
            camadas.append((anel(r, TOKEN_R + 0.03 + (FIM - TOKEN_R - 0.05) * p, 0.012) * (1 - p) ** 1.2, 0.9))
        fa = np.zeros_like(r)
        for teta, fi, vel, tam in faiscas:
            p = (vel * t + fi) % 1
            raio, a = TOKEN_R + 0.025 + 0.25 * p, teta + 0.6 * p
            cx, cy = TOKEN_CX + raio * np.cos(a), TOKEN_CY + raio * np.sin(a)
            s = 0.028 * tam * np.sin(np.pi * p) ** 0.7 * (0.75 + 0.25 * np.sin(2 * np.pi * (3 * t + fi)))
            if s < 0.002:
                continue
            x0, x1 = max(0, int((cx - s) * n) - 1), min(n, int((cx + s) * n) + 2)
            y0, y1 = max(0, int((cy - s) * n) - 1), min(n, int((cy + s) * n) + 2)
            ex, ey = dx[y0:y1, x0:x1] + TOKEN_CX - cx, dy[y0:y1, x0:x1] + TOKEN_CY - cy
            fino = s * 0.16
            estrela = np.maximum(np.exp(-(ex / fino) ** 2 - (ey / s) ** 2), np.exp(-(ey / fino) ** 2 - (ex / s) ** 2))
            estrela = np.maximum(estrela, np.exp(-(ex ** 2 + ey ** 2) / (s * 0.3) ** 2))
            fa[y0:y1, x0:x1] = np.maximum(fa[y0:y1, x0:x1], np.clip(estrela * 1.6, 0, 1))
        camadas.append((fa, 1.0))
        yield _misturar(camadas, borda, dentro)


def quadros_chamas():
    """Chamas arcanas: linguas de fogo ondulando em espiral a partir do aro."""
    _, _, _, r, ang, borda, dentro = _grade()
    for k in range(N):
        t = k / N
        phase = 2 * np.pi * t
        pulso = 0.5 + 0.5 * np.sin(phase)
        ond1 = np.sin(7 * ang - 2 * phase + 10 * r)
        ond2 = np.cos(11 * ang + phase - 14 * r)
        ond3 = np.sin(5 * ang - phase + 6 * r)
        turbulencia = 0.5 + 0.5 * (0.45 * ond1 + 0.35 * ond2 + 0.2 * ond3)
        alcance = TOKEN_R + 0.09 + 0.16 * turbulencia + 0.025 * pulso
        chama = np.clip((alcance - r) / 0.11, 0, 1) * (r > TOKEN_R - 0.008)
        chama = np.power(chama, 1.15) * (0.45 + 0.55 * turbulencia)
        brilho_chama = np.clip(1.05 - (r - TOKEN_R) / 0.24, 0.35, 1.0)
        aro = anel(r, TOKEN_R + 0.01, 0.022)
        brasas = np.clip((np.sin(13 * ang - phase + 22 * r) - 0.88) * 9, 0, 1) * np.clip(1 - (r - TOKEN_R) / 0.28, 0, 1)
        camadas = [(chama, brilho_chama), (aro, 1.0), (brasas, 1.0)]
        yield _misturar(camadas, borda, dentro)


def quadros_sombrio():
    """Anel sombrio: eclipse pulsante com tentaculos/vortices ondulando para fora."""
    _, _, _, r, ang, borda, dentro = _grade()
    for k in range(N):
        t = k / N
        phase = 2 * np.pi * t
        pulso = 0.5 + 0.5 * np.sin(phase)
        espiral = np.sin(6 * (ang + 2.6 * (r - TOKEN_R)) - phase)
        vortice = np.clip(espiral * 0.65 + 0.35, 0, 1) * np.exp(-np.clip(r - TOKEN_R - 0.02, 0, None) / (0.11 + 0.03 * pulso))
        eclipse = anel(r, TOKEN_R + 0.018, 0.026) * (0.85 + 0.15 * np.sin(3 * ang + phase))
        anel_ext = anel(r, 0.38 + 0.015 * pulso, 0.016) * (0.4 + 0.6 * np.clip(np.sin(4 * ang - phase), 0, 1))
        nevoa = np.clip(np.exp(-np.clip(r - TOKEN_R - 0.01, 0, None) / 0.09) * 0.65, 0, 1)
        camadas = [(nevoa, 0.35), (vortice * 0.9, 0.62), (eclipse, 0.92), (anel_ext, 0.8)]
        yield _misturar(camadas, borda, dentro)


def quadros_sagrado():
    """Aura sagrada: duplo halo celestial com raios solares girando suavemente."""
    _, _, _, r, ang, borda, dentro = _grade()
    for k in range(N):
        t = k / N
        phase = 2 * np.pi * t
        pulso = 0.5 + 0.5 * np.sin(phase)
        rot = ang - phase / 12
        raios = np.power(np.clip(np.cos(12 * rot), 0, 1), 3.0) * np.clip(1 - (r - TOKEN_R) / 0.27, 0, 1) * (r > TOKEN_R)
        raios_finos = np.power(np.clip(np.cos(6 * (ang + phase / 6)), 0, 1), 6.0) * np.clip(1 - (r - TOKEN_R) / 0.28, 0, 1) * (r > TOKEN_R)
        halo_int = anel(r, TOKEN_R + 0.014, 0.018)
        halo_ext = anel(r, 0.36 + 0.008 * pulso, 0.012)
        cruz = np.power(np.clip(np.abs(np.cos(2 * (ang - phase / 4))), 0, 1), 16.0) * anel(r, 0.36, 0.06)
        camadas = [(raios * 0.75, 0.85), (raios_finos * 0.85, 1.0), (halo_int, 1.0), (halo_ext, 0.95), (cruz, 1.0)]
        yield _misturar(camadas, borda, dentro)


def quadros_relampago():
    """Relampago: arcos eletricos crepitando e orbitando o token."""
    n, _, _, r, ang, borda, dentro = _grade()
    rng = np.random.default_rng(42)
    # pre-gera padroes de arcos para fechar ciclo perfeitamente
    for k in range(N):
        t = k / N
        phase = 2 * np.pi * t
        pulso = 0.5 + 0.5 * np.sin(3 * phase)
        arco1 = np.exp(-((r - (0.31 + 0.055 * np.sin(5 * ang + 2 * phase) + 0.025 * np.sin(13 * ang - 3 * phase))) / 0.011) ** 2)
        arco2 = np.exp(-((r - (0.36 + 0.06 * np.cos(7 * ang - phase) + 0.02 * np.sin(17 * ang + 2 * phase))) / 0.009) ** 2)
        mask1 = np.clip((np.sin(2 * ang - phase + k * 0.7) + 0.35) * 3, 0, 1)
        mask2 = np.clip((np.cos(3 * ang + 2 * phase - k * 0.5) + 0.25) * 3, 0, 1)
        raios_rad = np.zeros_like(r)
        for j in range(5):
            if (k + j * 3) % 4 == 0:
                a0 = rng.uniform(0, 2 * np.pi)
                da = np.arctan2(np.sin(ang - a0), np.cos(ang - a0))
                zigue = 0.05 * np.sin(28 * r + j * 2.1 + k)
                raio = np.exp(-((da - zigue) / 0.035) ** 2) * (r > TOKEN_R) * (r < FIM - 0.02)
                raios_rad = np.maximum(raios_rad, raio)
        aro = anel(r, TOKEN_R + 0.01, 0.016) * (0.8 + 0.2 * pulso)
        glow = np.exp(-np.clip(r - TOKEN_R - 0.008, 0, None) / 0.045) * 0.45
        camadas = [(glow, 0.65), (aro, 1.0), (arco1 * mask1, 1.0), (arco2 * mask2, 0.96), (raios_rad, 1.0)]
        yield _misturar(camadas, borda, dentro)


def gif_pontilhado(alfa, brilho):
    visivel = alfa > np.tile(BAYER, (H // 4, W // 4))
    idx = np.where(visivel, np.round(brilho * 254), 255).astype(np.uint8)
    out = Image.fromarray(idx, "P")
    out.putpalette([v for i in range(255) for v in (i, i, i)] + [0, 0, 0])
    return out, visivel


def mapa(w, h):
    rng = np.random.default_rng(3)
    base = np.array([58, 62, 56], np.float32) + rng.normal(0, 6, (h, w, 1))
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    for x in range(0, w, 48):
        d.line([x, 0, x, h], fill=(40, 43, 38))
    for y in range(0, h, 48):
        d.line([0, y, w, y], fill=(40, 43, 38))
    return img


def token(d, cx, cy, raio, cor):
    d.ellipse([cx - raio, cy - raio, cx + raio, cy + raio], fill=cor, outline=(235, 235, 235), width=3)
    d.ellipse([cx - raio * 0.45, cy - raio * 0.55, cx + raio * 0.45, cy + raio * 0.25], fill=(240, 210, 180))
    d.ellipse([cx - raio * 0.75, cy + raio * 0.2, cx + raio * 0.75, cy + raio * 1.2], fill=(240, 210, 180))


def previa(fr, caminho):
    lado = 220
    cores = [(255, 200, 60), (70, 220, 255), (190, 90, 255)]
    fundo = mapa(3 * lado + 40, lado + 20)
    saida = []
    for alfa, brilho in fr:
        quadro = fundo.copy()
        _, vis = gif_pontilhado(alfa, brilho)
        for i, cor in enumerate(cores):
            rgba = np.dstack([brilho[..., None] * np.array(cor, np.float32), vis * 0.75 * 255]).astype(np.uint8)
            layer = Image.fromarray(rgba, "RGBA").resize((lado, lado), Image.BILINEAR)
            quadro.paste(layer, (20 + i * lado, 10), layer)
        d = ImageDraw.Draw(quadro)
        for i, cor in enumerate([(120, 70, 50), (50, 80, 120), (90, 50, 110)]):
            token(d, 20 + i * lado + lado // 2, 10 + lado // 2, int(lado * TOKEN_R), cor)
        saida.append(quadro.quantize(255, dither=Image.Dither.NONE))
    saida[0].save(caminho, save_all=True, append_images=saida[2::2], duration=100, loop=0, optimize=True)


def salvar_gif(fr, destino):
    g = [gif_pontilhado(a, b)[0] for a, b in fr]
    g[0].save(destino, save_all=True, append_images=g[1:], duration=50, loop=0, transparency=255, disposal=2, optimize=False)
    assert len(g) == N and Image.open(destino).n_frames == N
    print(f"  {os.path.basename(destino)}: {os.path.getsize(destino) // 1024} KB")


def main():
    pasta = os.path.join(HERE, "plugin", "auras")
    os.makedirs(pasta, exist_ok=True)
    estilos = (
        ("luz", quadros_luz),
        ("chamas", quadros_chamas),
        ("sombrio", quadros_sombrio),
        ("sagrado", quadros_sagrado),
        ("relampago", quadros_relampago),
    )
    fr_luz = None
    for nome, fn in estilos:
        fr = list(fn())
        salvar_gif(fr, os.path.join(pasta, f"{nome}.gif"))
        if nome == "luz":
            fr_luz = fr
    previa(fr_luz, os.path.join(HERE, "docs", "aura.gif"))
    print(f"  docs/aura.gif: {os.path.getsize(os.path.join(HERE, 'docs', 'aura.gif')) // 1024} KB")


if __name__ == "__main__":
    main()
