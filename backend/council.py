#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Conselho das 5 IAs — debate até consenso (baseado no assistente-5-ias.py
original do WOLF). Só biblioteca padrão. Sem chave -> modo demo simulado.

Provedores (nesta ordem):
  1. Groq (GROQ_API_KEY) — grátis, muito mais rápido que o OpenRouter
     grátis, sem a fila que travava o chat. Modelos Groq por IA em
     GROQ_MODELOS; modo rápido usa llama-3.1-8b-instant.
  2. OpenRouter (OPENROUTER_API_KEY) — fallback quando o Groq falha
     (sem chave, erro, timeout ou modelo indisponível).
  3. Sem nenhuma chave -> modo demo simulado.
"""
from __future__ import annotations
import json, os, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

API_URL = "https://openrouter.ai/api/v1/chat/completions"
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
MAX_RODADAS = 3
VOTOS_PARA_ACORDO = 3
# Timeout da tentativa no Groq (rápido por natureza; se passar disso, o
# fallback para o OpenRouter assume).
GROQ_TIMEOUT = 30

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
# Modelos equivalentes no Groq (mesmas personas, modelos rápidos do Groq).
# Se um nome mudar no Groq, a chamada falha e o fallback do OpenRouter
# assume para aquela IA — o debate não para.
GROQ_MODELOS = {
    "ATLAS":   "llama-3.3-70b-versatile",
    "NOVA":    "deepseek-r1-distill-llama-70b",
    "LOGOS":   "qwen-qwq-32b",
    "GÊNESE":  "gemma2-9b-it",
    "VERITAS": "mistral-saba-24b",
}
# Modo rápido: modelo pequeno e rápido (não o ATLAS 70B, que é lento).
MODELO_RAPIDO = "google/gemma-3-4b-it:free"
MODELO_RAPIDO_GROQ = "llama-3.1-8b-instant"
IA_RAPIDA = IA("RÁPIDA", MODELO_RAPIDO, "Resposta rápida e direta", "geral")
AREAS = ["filosofia","sociologia","engenharia","medicina","medicina da floresta",
         "arquitetura","direito","economia","projetos","historia","geografia",
         "ciencia","fisica","matematica","espiritualidade","teorias alternativas"]

def _chamar_api(url, api_key, modelo, mensagens, temperatura=0.4, timeout=60, provedor=""):
    """Uma chamada de chat a um provedor compatível com a API da OpenAI.
    Usada pelo Groq e pelo OpenRouter. Levanta RuntimeError em qualquer falha."""
    corpo = json.dumps({"model": modelo, "messages": mensagens,
                        "temperature": temperatura, "max_tokens": 700}).encode()
    req = urllib.request.Request(url, data=corpo, method="POST", headers={
        "Authorization": f"Bearer {api_key}", "Content-Type": "application/json",
        "HTTP-Referer": "https://localhost/assistente-5-ias", "X-Title": "Assistente 5 IAs"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())["choices"][0]["message"]["content"].strip()
    except urllib.error.HTTPError as e:
        det = e.read().decode(errors="ignore")[:300]
        if e.code == 429:
            raise RuntimeError(f"Limite grátis do {provedor} atingido (429).")
        raise RuntimeError(f"Erro {e.code} no {provedor}: {det}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"Sem conexão com o {provedor}: {e.reason}")

def _chamar(ia, mensagens, api_key, temperatura=0.4, timeout=60, groq_key=""):
    """Chama uma IA: tenta o Groq primeiro (se houver GROQ_API_KEY) e, se
    falhar por qualquer motivo, usa o OpenRouter com o modelo original.
    Sem nenhuma chave, quem chama deve usar o modo demo."""
    if groq_key:
        modelo_groq = GROQ_MODELOS.get(ia.nome)
        if modelo_groq:
            try:
                return _chamar_api(GROQ_API_URL, groq_key, modelo_groq, mensagens,
                                   temperatura, min(timeout, GROQ_TIMEOUT), "Groq")
            except RuntimeError:
                pass  # cai para o OpenRouter abaixo
    if not api_key:
        raise RuntimeError("Sem chave de API (Groq indisponível e sem OPENROUTER_API_KEY).")
    return _chamar_api(API_URL, api_key, ia.modelo, mensagens,
                       temperatura, timeout, "OpenRouter")

def _demo_resp(ia, pergunta):
    return (f"[{ia.nome} — modo demo] Sobre '{pergunta}': resposta simulada com foco em "
            f"{ia.papel}. Configure OPENROUTER_API_KEY para a resposta real.")

def _demo_voto(ia, respostas):
    v = max(respostas, key=lambda n: len(respostas[n]))
    return f"Revisão simulada de {ia.nome}: sem erros graves.\nVOTO: {v}"

def _rodada1(pergunta, api_key, demo, area="", groq_key=""):
    def t(ia):
        if demo: return ia.nome, _demo_resp(ia, pergunta)
        sys = (f"Você é {ia.nome}, especialista em {ia.papel}. Área da pergunta: {area or 'geral'}. "
               "Responda em português, direto e com fatos. Se não souber, diga que não sabe — não invente. "
               "Medicina: informação apenas, não substitui um médico. Temas alternativos/espirituais: "
               "explique o que a tradição/teoria afirma e o que a evidência diz, separando crença, fato e sem comprovação.")
        return ia.nome, _chamar(ia, [{"role":"system","content":sys},{"role":"user","content":pergunta}], api_key, groq_key=groq_key)
    out = {}
    with ThreadPoolExecutor(max_workers=5) as p:
        futs = {p.submit(t, ia): ia for ia in CINCO}
        for f in as_completed(futs):
            ia = futs[f]
            try: n, txt = f.result(); out[n] = txt
            except RuntimeError as e: out[ia.nome] = f"[indisponível: {e}]"
    return out

def _votar(pergunta, respostas, api_key, demo, groq_key=""):
    bloco = "\n\n".join(f"--- {n} ---\n{t}" for n, t in respostas.items() if not t.startswith("[indisponível"))
    def t(ia):
        if demo: return ia.nome, _demo_voto(ia, respostas)
        prompt = (f"Pergunta: {pergunta}\n\nRespostas:\n{bloco}\n\n1) Aponte em 1-2 linhas erros ou furos das outras.\n"
                  "2) Termine EXATAMENTE com: VOTO: <nome da IA com a melhor resposta>")
        return ia.nome, _chamar(ia, [{"role":"system","content":f"Você é {ia.nome}, revisora crítica."},
                                      {"role":"user","content":prompt}], api_key, temperatura=0.2, groq_key=groq_key)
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

def _sintetizar(pergunta, respostas, api_key, acordo, demo, groq_key=""):
    if demo:
        v = max(respostas, key=lambda n: len(respostas[n]))
        return f"[DEMO] Síntese a partir da resposta mais completa ({v}):\n\n{respostas[v]}"
    bloco = "\n\n".join(f"--- {n} ---\n{t}" for n, t in respostas.items() if not t.startswith("[indisponível"))
    aviso = "Houve acordo da maioria." if acordo else "NÃO houve acordo total — deixe isso claro no fim, em 1 linha."
    return _chamar(COORDENADORA, [{"role":"system","content":"Você é a coordenadora das 5 IAs."},
        {"role":"user","content":f"Pergunta: {pergunta}\n\nRespostas:\n{bloco}\n\nMonte a MELHOR resposta final em português, "
         f"ficando com o correto em comum e corrigindo os erros apontados. {aviso}"}], api_key, temperatura=0.3, groq_key=groq_key)

def perguntar(pergunta, api_key="", rapido=False, demo=False, area="", groq_key=""):
    """Retorna dict com resposta_final, acordo, placar, rodadas, debate."""
    debate = []
    if rapido:
        if demo: return {"resposta_final": _demo_resp(CINCO[0], pergunta), "acordo": True, "placar": {}, "rodadas": 1, "debate": []}
        # Rápido: Groq llama-3.1-8b-instant primeiro; se falhar, OpenRouter
        # com o modelo rápido (gemma-3-4b-it).
        if groq_key:
            try:
                txt = _chamar_api(GROQ_API_URL, groq_key, MODELO_RAPIDO_GROQ,
                                  [{"role":"user","content":pergunta}], 0.4, 20, "Groq")
                return {"resposta_final": txt, "acordo": True, "placar": {}, "rodadas": 1, "debate": []}
            except RuntimeError:
                pass
        txt = _chamar(IA_RAPIDA, [{"role":"user","content":pergunta}], api_key, timeout=20, groq_key="")
        return {"resposta_final": txt, "acordo": True, "placar": {}, "rodadas": 1, "debate": []}
    respostas, placar = {}, {}
    for rodada in range(1, MAX_RODADAS + 1):
        respostas = _rodada1(pergunta, api_key, demo, area, groq_key)
        votos = _votar(pergunta, respostas, api_key, demo, groq_key)
        placar = _placar(votos)
        debate.append({"rodada": rodada, "respostas": respostas, "votos": votos, "placar": placar})
        if max(placar.values(), default=0) >= VOTOS_PARA_ACORDO:
            return {"resposta_final": _sintetizar(pergunta, respostas, api_key, True, demo, groq_key),
                    "acordo": True, "placar": placar, "rodadas": rodada, "debate": debate}
    return {"resposta_final": _sintetizar(pergunta, respostas, api_key, False, demo, groq_key),
            "acordo": False, "placar": placar, "rodadas": MAX_RODADAS, "debate": debate}

def prompt_midias(tema, api_key="", demo=False, duracao_min=1, groq_key=""):
    """Prompt sequencial: GÊNESE cria -> VERITAS revisa. Vídeo = roteiro em cenas."""
    if demo:
        return {"prompt_imagem": f"[DEMO] {tema}, foto profissional, luz suave, fundo neutro",
                "revisao_veritas": "[DEMO] VERITAS: prompt aprovado, sem exagero, sem texto inventado.",
                "roteiro_video": [{"cena": i+1, "duracao_seg": 10, "texto": f"Cena {i+1} de {tema}",
                                   "imagem_prompt": f"{tema}, cena {i+1}"} for i in range(max(1, duracao_min*6))],
                "aviso": "Vídeo sai como roteiro + imagens das cenas para montar (não há gerador de arquivo de vídeo grátis aqui)."}
    genesis = CINCO[3]; veritas = CINCO[4]
    base = _chamar(genesis, [{"role":"user","content":f"Crie um prompt detalhado de imagem/vídeo (pt-BR) para: {tema}. Só o prompt."}], api_key, groq_key=groq_key)
    rev = _chamar(veritas, [{"role":"user","content":f"Revise este prompt, corrija exageros/erros e devolva a versão final: {base}"}], api_key, temperatura=0.2, groq_key=groq_key)
    n = max(1, min(30, duracao_min*6))
    return {"prompt_imagem": base, "revisao_veritas": rev,
            "roteiro_video": [{"cena": i+1, "duracao_seg": 10, "texto": f"Cena {i+1}: {tema}", "imagem_prompt": f"{tema}, cena {i+1}"} for i in range(n)],
            "aviso": "Vídeo sai como roteiro + imagens das cenas para montar (não há gerador de arquivo de vídeo grátis aqui)."}
