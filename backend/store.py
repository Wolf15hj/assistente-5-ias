#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Armazenamento em SQLite (data/app.db) — um único arquivo, fácil de
fazer backup e restaurar. Interface idêntica à antiga (load/save por
coleção), para o resto do backend não mudar.

Migração automática: se existirem arquivos data/*.json antigos e o banco
estiver vazio, eles são importados para o SQLite na primeira leitura.
"""
from __future__ import annotations
import json, sqlite3, threading
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "data"
BASE.mkdir(parents=True, exist_ok=True)
DB = BASE / "app.db"
_lock = threading.Lock()

def _conn():
    c = sqlite3.connect(str(DB), timeout=10)
    c.execute("CREATE TABLE IF NOT EXISTS kv (nome TEXT PRIMARY KEY, valor TEXT NOT NULL)")
    c.commit()
    return c

def _migrar_json():
    """Importa data/*.json legados para o SQLite (só se o banco estiver vazio)."""
    try:
        with _conn() as c:
            n = c.execute("SELECT COUNT(*) FROM kv").fetchone()[0]
            if n:
                return
            for p in sorted(BASE.glob("*.json")):
                try:
                    valor = json.loads(p.read_text(encoding="utf-8"))
                except Exception:
                    continue
                c.execute("INSERT OR IGNORE INTO kv VALUES (?, ?)",
                          (p.stem, json.dumps(valor, ensure_ascii=False)))
            c.commit()
    except Exception:
        pass

_migrar_json()

def load(nome, default):
    with _lock:
        _migrar_json()
        try:
            with _conn() as c:
                row = c.execute("SELECT valor FROM kv WHERE nome=?", (nome,)).fetchone()
                if row is None:
                    return default
                return json.loads(row[0])
        except Exception:
            return default

def save(nome, valor):
    with _lock:
        with _conn() as c:
            c.execute("INSERT INTO kv VALUES (?, ?) ON CONFLICT(nome) DO UPDATE SET valor=excluded.valor",
                      (nome, json.dumps(valor, ensure_ascii=False)))
            c.commit()

def todas_colecoes():
    """Retorna dict {colecao: valor} com tudo que está no banco."""
    with _lock:
        _migrar_json()
        with _conn() as c:
            return {n: json.loads(v) for n, v in c.execute("SELECT nome, valor FROM kv")}

def restaurar(dados: dict):
    """Substitui todo o conteúdo do banco pelo backup (dict validado)."""
    if not isinstance(dados, dict):
        raise ValueError("Backup inválido: esperado um objeto JSON.")
    with _lock:
        with _conn() as c:
            c.execute("DELETE FROM kv")
            for nome, valor in dados.items():
                if not isinstance(nome, str) or len(nome) > 64:
                    continue
                c.execute("INSERT INTO kv VALUES (?, ?)", (nome, json.dumps(valor, ensure_ascii=False)))
            c.commit()

def wipe_all():
    """Apaga TODOS os dados (regra da 11ª pessoa). Mantém só um registro do wipe."""
    with _lock:
        with _conn() as c:
            c.execute("DELETE FROM kv")
            c.execute("INSERT INTO kv VALUES (?, ?)", ("access_log", json.dumps(
                [{"evento": "wipe", "detalhe": "Dados apagados: 11ª pessoa tentou acessar (limite de 10 usuários)."}],
                ensure_ascii=False)))
            c.commit()
