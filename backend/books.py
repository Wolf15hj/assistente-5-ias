#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Busca de livros grátis com fallback entre fontes.

Ordem de tentativa (todas gratuitas, sem chave):
1. Open Library (openlibrary.org/search.json) — fonte principal.
   Funcionou ao vivo no teste (HTTP 200).
2. Project Gutenberg via Gutendex (gutendex.com) — fonte de reserva.
   Já retornou 403/timeout neste ambiente, por isso não é mais a única.

Se nenhuma responder, devolve lista vazia + mensagem de erro clara.
"""
from __future__ import annotations
import json, urllib.error, urllib.parse, urllib.request

UA = {"User-Agent": "Assistente5IAs/1.0 (busca de livros gratuitos; contato: dono do app)"}
TIMEOUT = 12

def _get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return json.loads(r.read().decode())

def _open_library(q):
    url = "https://openlibrary.org/search.json?q=" + urllib.parse.quote(q) + "&limit=10"
    dados = _get_json(url)
    livros = []
    for d in dados.get("docs", [])[:10]:
        chave = d.get("key", "")
        livros.append({
            "titulo": d.get("title"),
            "autores": d.get("author_name", []) or [],
            "ano": d.get("first_publish_year"),
            "url": ("https://openlibrary.org" + chave) if chave else None,
            "fonte": "Open Library",
        })
    return livros

def _gutendex(q):
    url = "https://gutendex.com/books/?search=" + urllib.parse.quote(q)
    dados = _get_json(url)
    livros = []
    for b in dados.get("results", [])[:10]:
        fmt = b.get("formats") or {}
        livros.append({
            "titulo": b.get("title"),
            "autores": [a.get("name") for a in b.get("authors", [])],
            "ano": None,
            "url": fmt.get("text/html") or fmt.get("text/plain"),
            "fonte": "Project Gutenberg",
        })
    return livros

def buscar(q):
    """Retorna (livros, fonte_usada, erro_ou_None)."""
    if not q:
        return [], None, None
    erros = []
    for nome, fn in (("Open Library", _open_library), ("Project Gutenberg", _gutendex)):
        try:
            livros = fn(q)
            if livros:
                return livros, nome, None
            erros.append(f"{nome}: sem resultados")
        except Exception as e:
            erros.append(f"{nome}: {e}")
    return [], None, ("Busca de livros indisponível no momento. Tentado: " + "; ".join(erros) +
                      ". Verifique a internet e tente de novo.")
