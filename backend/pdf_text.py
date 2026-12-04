#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Extração de texto de PDF.

Tenta nesta ordem:
1. pypdf (se instalado — está em requirements.txt);
2. extrator próprio, só com biblioteca padrão: lê os streams do PDF,
   descomprime FlateDecode (zlib) e extrai os textos dos operadores
   Tj / TJ. Funciona para a maioria dos PDFs com texto embutido.

Limites: no máximo 30 páginas e 20.000 caracteres (o resto é cortado
e avisado). PDFs escaneados (só imagem, sem texto) não têm texto para
extrair — nesse caso o retorno avisa isso.
"""
from __future__ import annotations
import re, zlib

MAX_PAGINAS = 30
MAX_CARACTERES = 20000

def _extrair_stdlib(dados: bytes):
    """Extrator mínimo, só biblioteca padrão."""
    textos = []
    # streams: ... stream ... endstream
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", dados, re.S):
        bloco = m.group(1)
        try:
            bloco = zlib.decompress(bloco)
        except Exception:
            pass  # stream sem compressão (ou outro filtro): tenta direto
        # operadores de texto: (texto) Tj  e  [(a) 10 (b)] TJ
        for tm in re.finditer(rb"\((?:[^()\\]|\\.)*\)\s*Tj", bloco):
            s = tm.group(0)
            inner = s[1:s.rfind(b")")]
            inner = inner.replace(b"\\(", b"(").replace(b"\\)", b")").replace(b"\\\\", b"\\")
            try:
                textos.append(inner.decode("utf-8", errors="ignore"))
            except Exception:
                pass
        for tm in re.finditer(rb"\[(?:[^\[\]]|\((?:[^()\\]|\\.)*\))*\]\s*TJ", bloco):
            for sm in re.finditer(rb"\((?:[^()\\]|\\.)*\)", tm.group(0)):
                inner = sm.group(0)[1:-1].replace(b"\\(", b"(").replace(b"\\)", b")").replace(b"\\\\", b"\\")
                try:
                    textos.append(inner.decode("utf-8", errors="ignore"))
                except Exception:
                    pass
    return "\n".join(t for t in textos if t.strip())

def extrair_texto(dados: bytes):
    """Retorna (texto, paginas, metodo, aviso)."""
    if not dados.startswith(b"%PDF"):
        raise ValueError("O arquivo enviado não parece ser um PDF (não começa com %PDF).")
    # 1) pypdf, quando disponível
    try:
        from pypdf import PdfReader
        import io
        leitor = PdfReader(io.BytesIO(dados))
        paginas = len(leitor.pages)
        partes = []
        for i, pag in enumerate(leitor.pages[:MAX_PAGINAS]):
            try:
                partes.append(pag.extract_text() or "")
            except Exception:
                continue
        texto = "\n".join(partes)
        metodo = "pypdf"
        if texto.strip():
            return _cortar(texto, paginas, metodo)
    except ImportError:
        pass
    except Exception:
        pass  # cai para o extrator próprio
    # 2) extrator próprio (biblioteca padrão)
    texto = _extrair_stdlib(dados)
    if not texto.strip():
        return "", 0, "nenhum", ("Não consegui extrair texto deste PDF — provavelmente é um PDF "
                                  "escaneado (só imagem) ou com texto em formato não suportado. "
                                  "Envie uma foto do documento ou um PDF com texto selecionável.")
    return _cortar(texto, 0, "stdlib")

def _cortar(texto, paginas, metodo):
    aviso = ""
    if len(texto) > MAX_CARACTERES:
        texto = texto[:MAX_CARACTERES]
        aviso = f"Texto longo: usei só os primeiros {MAX_CARACTERES} caracteres."
    if paginas and paginas > MAX_PAGINAS:
        aviso = (aviso + " " if aviso else "") + f"PDF com {paginas} páginas: li as {MAX_PAGINAS} primeiras."
    return texto, paginas, metodo, aviso
