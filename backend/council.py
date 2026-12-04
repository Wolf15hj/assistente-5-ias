#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Conselho das 5 IAs — debate até consenso (baseado no assistente-5-ias.py
original do WOLF). Só biblioteca padrão. Sem chave -> modo demo simulado."""
from __future__ import annotations
import json, os, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

API_URL = "https://openrouter.ai/api/v1/chat/completions"
MAX_RODADAS = 3
VOTOS_PARA_ACORDO = 3

@dataclass
class IA:
    nome: str; modelo: str; papel: str; area: str

CINCO = [
    IA("ATLAS",  "meta-llama/llama-3.3-70b-instruct:free", "História, Geografia, raciocínio geral", "historia"),
    IA("NOVA",   "deepseek/deepseek-chat-v3-0324:free", "Ciência, Física, Matemática e código", "ciencia"),
    IA("LOGOS",  "qwen/qwen3-235b-a22b:free", "Matemática, Lógica e cruzamento de dados", "logica"),
    IA("GÊNESE", "google/gemma-3-27b-it:free", "Criatividade, protótipos, imagem e vídeo", "criatividade"),
    IA("VERITAS","mistralai/mistral-small-3.1-24b-instruct:free", "Crítica, verificação e checagem de erros", "critica"),
]
COORDENADORA = CINCO[0]
# Modo rápido: modelo pequeno e rápido (não o ATLAS 70B, que é lento).
MODELO_RAPIDO = "google/gemma-3-4b-it:free"
IA_RAPIDA = IA("RÁPIDA", MODELO_RAPIDO, "Resposta rápida e direta", "geral")
AREAS = ["filosofia","sociologia","engenharia","medicina","medicina da floresta",
         "arquitetura","direito","economia","projetos","historia","geografia",
         "ciencia","fisica","matematica","espiritualidade","teorias alternativas"]

def _chamar(ia, mensagens, api_key, temperatura=0.4, timeout=60):
    corpo = json.dumps({"model": ia.modelo, "messages": mensagens,
                        "temperature": temperatura, "max_tokens": 700}).encode()
    req = urllib.request.Request(API_URL, data=corpo, method="POST", headers={
        "Authorization": f"Bearer {api_key}", "Content-Type": "application/json",
        "HTTP-Referer": "https://localhost/assistente-5-ias", "X-Title": "Assistente 5 IAs"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())["choices"][0]["message"]["content"].strip()
    except urllib.error.HTTPError as e:
        det = e.read().decode(errors="ignore")[:300]
        if e.code == 429:
            raise RuntimeError("Limite grátis do OpenRouter atingido (429): ~50 pedidos/dia. Espere ou use o modo rápido.")
        raise RuntimeError(f"Erro {e.code} em {ia.nome}: {det}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"Sem conexão com o OpenRouter: {e.reason}")

def _demo_resp(ia, pergunta):
    return (f"[{ia.nome} — modo demo] Sobre '{pergunta}': resposta simulada com foco em "
            f"{ia.papel}. Configure OPENROUTER_API_KEY para a resposta real.")

def _demo_voto(ia, respostas):
    v = max(respostas, key=lambda n: len(respostas[n]))
    return f"Revisão simulada de {ia.nome}: sem erros graves.\nVOTO: {v}"

def _rodada1(pergunta, api_key, demo, area=""):
    def t(ia):
        if demo: return ia.nome, _demo_resp(ia, pergunta)
        sys = (f"Você é {ia.nome}, especialista em {ia.papel}. Área da pergunta: {area or 'geral'}. "
               "Responda em português, direto e com fatos. Se não souber, diga que não sabe — não invente. "
               "Medicina: informação apenas, não substitui um médico. Temas alternativos/espirituais: "
               "explique o que a tradição/teoria afirma e o que a evidência diz, separando crença, fato e sem comprovação.")
        return ia.nome, _chamar(ia, [{"role":"system","content":sys},{"role":"user","content":pergunta}], api_key)
    out = {}
    with ThreadPoolExecutor(max_workers=5) as p:
        futs = {p.submit(t, ia): ia for ia in CINCO}
        for f in as_completed(futs):
            ia = futs[f]
            try: n, txt = f.result(); out[n] = txt
            except RuntimeError as e: out[ia.nome] = f"[indisponível: {e}]"
    return out

def _votar(pergunta, respostas, api_key, demo):
    bloco = "\n\n".join(f"--- {n} ---\n{t}" for n, t in respostas.items() if not t.startswith("[indisponível"))
    def t(ia):
        if demo: return ia.nome, _demo_voto(ia, respostas)
        prompt = (f"Pergunta: {pergunta}\n\nRespostas:\n{bloco}\n\n1) Aponte em 1-2 linhas erros ou furos das outras.\n"
                  "2) Termine EXATAMENTE com: VOTO: <nome da IA com a melhor resposta>")
        return ia.nome, _chamar(ia, [{"role":"system","content":f"Você é {ia.nome}, revisora crítica."},
                                      {"role":"user","content":prompt}], api_key, temperatura=0.2)
    out = {}
    with ThreadPoolExecutor(max_workers=5) as p:
        futs = {p.submit(t, ia): ia for ia in CINCO}
        for f in as_completed(futs):
            ia = futs[f]
            try: n, txt = f.result(); out[n] = txt
            except RuntimeError as e: out[ia.nome] = f"[sem voto: {e}]"
    return out

def _placar(votos):
    p = {ia.nome: 0 for ia in CINCO}
    for txt in votos.values():
        for linha in txt.splitlines():
            if linha.strip().upper().startswith("VOTO:"):
                v = linha.split(":", 1)[1].strip()
                for n in p:
                    if n.lower() in v.lower(): p[n] += 1; break
                break
    return p

def _sintetizar(pergunta, respostas, api_key, acordo, demo):
    if demo:
        v = max(respostas, key=lambda n: len(respostas[n]))
        return f"[DEMO] Síntese a partir da resposta mais completa ({v}):\n\n{respostas[v]}"
    bloco = "\n\n".join(f"--- {n} ---\n{t}" for n, t in respostas.items() if not t.startswith("[indisponível"))
    aviso = "Houve acordo da maioria." if acordo else "NÃO houve acordo total — deixe isso claro no fim, em 1 linha."
    return _chamar(COORDENADORA, [{"role":"system","content":"Você é a coordenadora das 5 IAs."},
        {"role":"user","content":f"Pergunta: {pergunta}\n\nRespostas:\n{bloco}\n\nMonte a MELHOR resposta final em português, "
         f"ficando com o correto em comum e corrigindo os erros apontados. {aviso}"}], api_key, temperatura=0.3)

def perguntar(pergunta, api_key="", rapido=False, demo=False, area=""):
    """Retorna dict com resposta_final, acordo, placar, rodadas, debate."""
    debate = []
    if rapido:
        if demo: return {"resposta_final": _demo_resp(CINCO[0], pergunta), "acordo": True, "placar": {}, "rodadas": 1, "debate": []}
        txt = _chamar(IA_RAPIDA, [{"role":"user","content":pergunta}], api_key, timeout=20)
        return {"resposta_final": txt, "acordo": True, "placar": {}, "rodadas": 1, "debate": []}
    respostas, placar = {}, {}
    for rodada in range(1, MAX_RODADAS + 1):
        respostas = _rodada1(pergunta, api_key, demo, area)
        votos = _votar(pergunta, respostas, api_key, demo)
        placar = _placar(votos)
        debate.append({"rodada": rodada, "respostas": respostas, "votos": votos, "placar": placar})
        if max(placar.values(), default=0) >= VOTOS_PARA_ACORDO:
            return {"resposta_final": _sintetizar(pergunta, respostas, api_key, True, demo),
                    "acordo": True, "placar": placar, "rodadas": rodada, "debate": debate}
    return {"resposta_final": _sintetizar(pergunta, respostas, api_key, False, demo),
            "acordo": False, "placar": placar, "rodadas": MAX_RODADAS, "debate": debate}

def prompt_midias(tema, api_key="", demo=False, duracao_min=1):
    """Prompt sequencial: GÊNESE cria -> VERITAS revisa. Vídeo = roteiro em cenas."""
    if demo:
        return {"prompt_imagem": f"[DEMO] {tema}, foto profissional, luz suave, fundo neutro",
                "revisao_veritas": "[DEMO] VERITAS: prompt aprovado, sem exagero, sem texto inventado.",
                "roteiro_video": [{"cena": i+1, "duracao_seg": 10, "texto": f"Cena {i+1} de {tema}",
                                   "imagem_prompt": f"{tema}, cena {i+1}"} for i in range(max(1, duracao_min*6))],
                "aviso": "Vídeo sai como roteiro + imagens das cenas para montar (não há gerador de arquivo de vídeo grátis aqui)."}
    genesis = CINCO[3]; veritas = CINCO[4]
    base = _chamar(genesis, [{"role":"user","content":f"Crie um prompt detalhado de imagem/vídeo (pt-BR) para: {tema}. Só o prompt."}], api_key)
    rev = _chamar(veritas, [{"role":"user","content":f"Revise este prompt, corrija exageros/erros e devolva a versão final: {base}"}], api_key, temperatura=0.2)
    n = max(1, min(30, duracao_min*6))
    return {"prompt_imagem": base, "revisao_veritas": rev,
            "roteiro_video": [{"cena": i+1, "duracao_seg": 10, "texto": f"Cena {i+1}: {tema}", "imagem_prompt": f"{tema}, cena {i+1}"} for i in range(n)],
            "aviso": "Vídeo sai como roteiro + imagens das cenas para montar (não há gerador de arquivo de vídeo grátis aqui)."}
