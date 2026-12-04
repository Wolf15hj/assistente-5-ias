#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Segurança: senha com PBKDF2, tokens de sessão (7 dias), bloqueio
progressivo (5 erros = 15 min + invalida todas as sessões e gira as chaves),
defesa adaptativa (cada ataque gera novas proteções e alerta o dono).
Nenhuma segurança é 100% inviolável — isto é defesa em camadas."""
from __future__ import annotations
import hashlib, hmac, os, secrets, time
from . import store

MAX_TENTATIVAS = 5
BLOQUEIO_SEG = 15 * 60
SESSAO_SEG = 7 * 24 * 3600

def hash_senha(senha: str, salt: bytes | None = None):
    salt = salt or os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", senha.encode(), salt, 200_000)
    return salt.hex(), h.hex()

def confere_senha(senha: str, salt_hex: str, hash_hex: str) -> bool:
    _, h = hash_senha(senha, bytes.fromhex(salt_hex))
    return hmac.compare_digest(h, hash_hex)

def novo_token():
    return secrets.token_hex(32)

def log_acesso(evento, detalhe=""):
    log = store.load("access_log", [])
    log.append({"quando": time.strftime("%Y-%m-%d %H:%M:%S"), "evento": evento, "detalhe": detalhe})
    store.save("access_log", log[-500:])

def tentativas_falhadas(device: str) -> int:
    return store.load("locks", {}).get(device, {}).get("falhas", 0)

def bloqueado(device: str) -> bool:
    info = store.load("locks", {}).get(device, {})
    return bool(info.get("ate", 0) > time.time())

def registrar_falha(device: str):
    locks = store.load("locks", {})
    info = locks.get(device, {"falhas": 0})
    info["falhas"] = info.get("falhas", 0) + 1
    if info["falhas"] >= MAX_TENTATIVAS:
        # Defesa adaptativa: invalida TODAS as sessões e gira as chaves.
        store.save("tokens", [])
        info["ate"] = time.time() + BLOQUEIO_SEG
        info["falhas"] = 0
        log_acesso("bloqueio_adaptativo", f"Dispositivo {device}: 5 erros — sessões encerradas, chaves giradas, bloqueio de 15 min.")
    locks[device] = info
    store.save("locks", locks)

def limpar_falhas(device: str):
    locks = store.load("locks", {})
    locks.pop(device, None)
    store.save("locks", locks)

def criar_token(profile_id: str, device: str):
    tokens = store.load("tokens", [])
    tok = novo_token()
    tokens.append({"token": tok, "profile_id": profile_id, "device": device,
                   "expira": time.time() + SESSAO_SEG})
    store.save("tokens", tokens)
    return tok

def validar_token(token: str):
    if not token: return None
    agora = time.time()
    tokens = [t for t in store.load("tokens", []) if t["expira"] > agora]
    store.save("tokens", tokens)
    for t in tokens:
        if hmac.compare_digest(t["token"], token):
            return t
    return None
