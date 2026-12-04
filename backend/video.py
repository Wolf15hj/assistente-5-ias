#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Geração de um arquivo de vídeo REAL (MP4) a partir do roteiro.

Como funciona — sem inventar gerador de vídeo por IA:
cada cena do roteiro vira um slide (imagem PNG com o texto da cena,
gerada com Pillow) e o ffmpeg junta os slides num MP4, 10 s por cena,
1280x720, H.264. O resultado é um vídeo de verdade (slideshow), que
dá para assistir e postar — não é só um roteiro em texto.

Requisitos: ffmpeg instalado no servidor (no Render, o ambiente já
tem ffmpeg; localmente, instale pelo gerenciador do sistema) e Pillow
(está em requirements.txt). Se o ffmpeg não existir, a função levanta
RuntimeError com mensagem clara e o app devolve só o roteiro.
"""
from __future__ import annotations
import os, shutil, subprocess, textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIDEOS = ROOT / "data" / "videos"
VIDEOS.mkdir(parents=True, exist_ok=True)

LARGURA, ALTURA = 1280, 720
CORES = [(30, 34, 44), (44, 62, 80), (39, 55, 70), (27, 79, 114), (46, 64, 83), (52, 73, 94)]

def _slide(cena, texto, tema, caminho):
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGB", (LARGURA, ALTURA), CORES[(cena - 1) % len(CORES)])
    d = ImageDraw.Draw(img)
    try:
        f_titulo = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
        f_texto = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
        f_pe = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 28)
    except Exception:
        f_titulo = f_texto = f_pe = ImageFont.load_default()
    d.text((70, 60), f"Cena {cena}", font=f_titulo, fill=(255, 255, 255))
    linhas = textwrap.wrap(texto or tema, width=34)
    y = 200
    for linha in linhas[:8]:
        d.text((70, y), linha, font=f_texto, fill=(230, 230, 230))
        y += 56
    d.text((70, ALTURA - 70), "Assistente 5 IAs", font=f_pe, fill=(180, 180, 180))
    img.save(caminho)

def gerar_video(roteiro, tema, duracao_min=1):
    """Gera o MP4 e retorna o nome do arquivo (em data/videos/)."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg não está instalado neste servidor — o vídeo não pode ser montado aqui. O roteiro continua disponível.")
    cenas = roteiro or []
    if not cenas:
        raise RuntimeError("Sem cenas no roteiro — não há o que montar.")
    tag = str(abs(hash(tema)) % 10**8)
    pasta = VIDEOS / f"tmp_{tag}"
    pasta.mkdir(parents=True, exist_ok=True)
    try:
        for i, cena in enumerate(cenas):
            _slide(cena.get("cena", i + 1), cena.get("texto", ""), tema, pasta / f"slide_{i:03d}.png")
        saida = VIDEOS / f"video_{tag}.mp4"
        # 10 s por slide: -framerate 1/10
        cmd = [ffmpeg, "-y", "-framerate", "1/10", "-i", str(pasta / "slide_%03d.png"),
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart",
               str(saida)]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if r.returncode != 0 or not saida.exists():
            raise RuntimeError("ffmpeg falhou ao montar o vídeo: " + (r.stderr or "")[-400:])
        return saida.name, len(cenas) * 10
    finally:
        shutil.rmtree(pasta, ignore_errors=True)
