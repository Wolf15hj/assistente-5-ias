#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Assistente 5 IAs — versão standalone (fora do Muse).
Backend em Python, só biblioteca padrão. Serve o frontend e a API.

Rodar:  python -m backend.app        (na raiz do projeto)
        ou: ./run.sh
Abrir:  http://localhost:8000
API:    POST /api/chat, /api/media, /api/video, /api/pdf, /api/books,
        /api/setup-password, /api/unlock, /api/profiles, /api/approve,
        /api/memory, /api/lessons, /api/clients, /api/quotes, /api/tasks,
        /api/backup, /api/restore, /api/status
Chave:  OPENROUTER_API_KEY (grátis em openrouter.ai/keys) e GROQ_API_KEY
        (grátis em console.groq.com — provedor rápido, tentado primeiro).
        Sem nenhuma chave -> demo.
"""
from __future__ import annotations
import base64, json, os, random, sys, threading, time, urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend import books, council, pdf_text, security, store, video  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FRONT = ROOT / "frontend"
PORT = int(os.environ.get("PORT", "8000"))
MAX_USUARIOS = 10

# Jobs do chat assíncrono (consenso das 5 IAs): o debate completo é lento
# demais para o proxy do Render, então roda em thread e o frontend consulta
# o resultado. Só em memória; no máximo os 20 jobs mais recentes.
JOBS = {}
JOBS_LOCK = threading.Lock()

def _registrar_job(job_id, entrada):
    with JOBS_LOCK:
        JOBS[job_id] = entrada
        while len(JOBS) > 20:
            JOBS.pop(next(iter(JOBS)))

def _chaves():
    """Chaves dos provedores de IA (lidas do ambiente a cada chamada)."""
    return os.environ.get("OPENROUTER_API_KEY", ""), os.environ.get("GROQ_API_KEY", "")

def _executar_job_consenso(job_id, pergunta, key, area, profile_id, groq_key=""):
    """Roda o debate completo em segundo plano e guarda o resultado."""
    try:
        res = council.perguntar(pergunta, key, rapido=False, demo=not bool(key or groq_key),
                                area=area, groq_key=groq_key)
        mem = store.load("memories", [])
        mem.append({"quando": time.strftime("%Y-%m-%d %H:%M"), "pergunta": pergunta,
                    "resposta": res["resposta_final"], "acordo": res["acordo"], "perfil": profile_id})
        store.save("memories", mem[-200:])
        with JOBS_LOCK:
            JOBS[job_id] = {"status": "pronto", **res}
    except Exception:
        with JOBS_LOCK:
            JOBS[job_id] = {"status": "erro",
                            "erro": "As 5 IAs demoraram demais — tente o modo rápido ou pergunte de novo."}

def _json(handler, obj, status=200):
    data = json.dumps(obj, ensure_ascii=False).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers(); handler.wfile.write(data)

def _ler(handler):
    n = int(handler.headers.get("Content-Length") or 0)
    return json.loads(handler.rfile.read(n).decode() or "{}") if n else {}

def _device(handler):
    return handler.headers.get("X-Device-Id", "desconhecido")[:64]

def _auth(handler):
    tok = handler.headers.get("Authorization", "").replace("Bearer ", "")
    return security.validar_token(tok)

def _perfis():
    return store.load("profiles", [])

def _wipe_por_limite():
    store.wipe_all()
    security.log_acesso("wipe_limite_10", "11ª pessoa tentou acessar — dados apagados permanentemente.")

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        p = urllib.parse.urlparse(self.path)
        if p.path.startswith("/videos/"):
            nome = p.path.split("/")[-1]
            f = (ROOT / "data" / "videos" / nome).resolve()
            if ".." in nome or not f.exists() or not str(f).startswith(str(ROOT / "data" / "videos")):
                return _json(self, {"erro": "vídeo não encontrado"}, 404)
            data = f.read_bytes()
            self.send_response(200); self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
            return
        if p.path.startswith("/api/"):
            if p.path == "/api/status":
                s = store.load("settings", {})
                key_or, key_groq = _chaves()
                return _json(self, {"tem_senha": bool(s.get("salt")), "perfis": len(_perfis()),
                                    "max_usuarios": MAX_USUARIOS,
                                    "demo": not bool(key_or or key_groq),
                                    "groq": bool(key_groq),
                                    "areas": council.AREAS})
            if p.path == "/api/books":
                q = urllib.parse.parse_qs(p.query).get("q", [""])[0]
                livros, fonte, erro = books.buscar(q)
                return _json(self, {"livros": livros, "fonte": fonte, "erro": erro})
            # demais GETs exigem token
            t = _auth(self)
            if not t: return _json(self, {"erro": "App bloqueado: digite a senha de acesso para continuar."}, 401)
            if p.path.startswith("/api/chat/"):
                job_id = p.path.split("/")[-1]
                with JOBS_LOCK:
                    job = JOBS.get(job_id)
                if not job:
                    return _json(self, {"erro": "Pergunta não encontrada (job expirado). Pergunte de novo."}, 404)
                return _json(self, job)
            if p.path == "/api/backup":
                return _json(self, {"backup": store.todas_colecoes(), "quando": time.strftime("%Y-%m-%d %H:%M")})
            mapa = {"memory": "memories", "lessons": "lessons", "clients": "clients",
                    "quotes": "quotes", "tasks": "tasks", "projects": "projects",
                    "access_log": "access_log", "profiles": "profiles"}
            nome = p.path.split("/")[-1]
            if nome in mapa:
                return _json(self, {"itens": store.load(mapa[nome], [])})
            return _json(self, {"erro": "rota desconhecida"}, 404)
        # arquivos do frontend
        rel = "index.html" if p.path in ("/", "") else p.path.lstrip("/")
        f = (FRONT / rel).resolve()
        if not str(f).startswith(str(FRONT)) or not f.exists():
            return _json(self, {"erro": "não encontrado"}, 404)
        mime = {"html": "text/html; charset=utf-8", "css": "text/css", "js": "text/javascript",
                "json": "application/json", "png": "image/png", "svg": "image/svg+xml"}.get(f.suffix.lstrip("."), "application/octet-stream")
        data = f.read_bytes()
        self.send_response(200); self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)

    def do_POST(self):
        p = urllib.parse.urlparse(self.path).path
        body = _ler(self); device = _device(self)
        # --- senha: setup e unlock não exigem token ---
        if p == "/api/setup-password":
            s = store.load("settings", {})
            if s.get("salt"): return _json(self, {"erro": "Senha já criada. Use /api/unlock."}, 400)
            senha = body.get("senha", "")
            if len(senha) < 8: return _json(self, {"erro": "Senha fraca: use 8+ caracteres, com letra e número."}, 400)
            if not any(c.isdigit() for c in senha) or not any(c.isalpha() for c in senha):
                return _json(self, {"erro": "Senha fraca: use 8+ caracteres, com letra e número."}, 400)
            salt, h = security.hash_senha(senha)
            store.save("settings", {"salt": salt, "hash": h})
            security.log_acesso("senha_criada", "Senha de acesso criada pelo dono.")
            return _json(self, {"ok": True})
        if p == "/api/unlock":
            if security.bloqueado(device):
                return _json(self, {"erro": "Bloqueado por 15 minutos após 5 tentativas erradas."}, 429)
            s = store.load("settings", {})
            if not s.get("salt"): return _json(self, {"erro": "Crie a senha primeiro."}, 400)
            if not security.confere_senha(body.get("senha", ""), s["salt"], s["hash"]):
                security.registrar_falha(device)
                return _json(self, {"erro": "Senha de acesso recusada.", "tentativas_restantes": max(0, 5 - security.tentativas_falhadas(device))}, 401)
            security.limpar_falhas(device)
            # perfil: primeiro = dono; demais ficam pendentes até o dono aprovar
            perfis = _perfis()
            pid = body.get("profile_id")
            if not pid:
                return _json(self, {"precisa_perfil": True, "perfis": perfis})
            prof = next((x for x in perfis if x["id"] == pid), None)
            if not prof or prof.get("status") != "autorizado":
                return _json(self, {"erro": "Perfil aguardando autorização do dono."}, 403)
            tok = security.criar_token(pid, device)
            security.log_acesso("login", f"Perfil {prof['nome']} entrou (dispositivo {device}).")
            return _json(self, {"ok": True, "token": tok, "perfil": prof})
        if p == "/api/profiles":
            # criar perfil — exige senha correta no corpo (token ainda não existe)
            s = store.load("settings", {})
            if not s.get("salt") or not security.confere_senha(body.get("senha", ""), s["salt"], s["hash"]):
                return _json(self, {"erro": "Senha de acesso recusada."}, 401)
            perfis = _perfis()
            if len(perfis) >= MAX_USUARIOS:
                _wipe_por_limite()
                return _json(self, {"erro": "Limite de 10 usuários atingido — dados apagados permanentemente."}, 403)
            nome = (body.get("nome") or "").strip()[:40]
            if not nome: return _json(self, {"erro": "Informe um nome."}, 400)
            # repasse por outro dispositivo: alerta o dono
            if perfis and device != perfis[0].get("device"):
                security.log_acesso("alerta_repasse", f"Novo perfil '{nome}' criado a partir de outro dispositivo ({device}) — dono deve aprovar ou apagar.")
            prof = {"id": f"p{int(time.time())}", "nome": nome, "device": device,
                    "status": "autorizado" if not perfis else "pendente",
                    "dono": not perfis, "criado": time.strftime("%Y-%m-%d %H:%M")}
            perfis.append(prof); store.save("profiles", perfis)
            tok = security.criar_token(prof["id"], device) if prof["status"] == "autorizado" else None
            return _json(self, {"ok": True, "perfil": prof, "token": tok})
        # --- resto exige token ---
        t = _auth(self)
        if not t: return _json(self, {"erro": "App bloqueado: digite a senha de acesso para continuar."}, 401)
        if p == "/api/approve":
            perfis = _perfis()
            dono = next((x for x in perfis if x.get("dono")), None)
            if not dono or dono["id"] != t["profile_id"]:
                return _json(self, {"erro": "Só o dono pode aprovar."}, 403)
            for x in perfis:
                if x["id"] == body.get("profile_id"): x["status"] = "autorizado"
            store.save("profiles", perfis)
            return _json(self, {"ok": True, "perfis": perfis})
        if p == "/api/chat":
            key, groq_key = _chaves()
            pergunta = body.get("pergunta", "")
            if not bool(body.get("rapido")):
                # Consenso das 5 IAs: debate completo em segundo plano (assíncrono).
                # Responder na hora evita o timeout 502 do proxy do Render.
                job_id = f"job-{int(time.time() * 1000)}-{random.randint(0, 9999)}"
                _registrar_job(job_id, {"status": "pensando"})
                threading.Thread(target=_executar_job_consenso,
                                 args=(job_id, pergunta, key, body.get("area", ""), t["profile_id"], groq_key),
                                 daemon=True).start()
                return _json(self, {"job_id": job_id, "status": "pensando"})
            # Modo rápido/direto: 1 IA, síncrono como antes.
            try:
                res = council.perguntar(pergunta, key, rapido=True, demo=not bool(key or groq_key),
                                        area=body.get("area", ""), groq_key=groq_key)
            except Exception:
                return _json(self, {"erro": "A IA rápida demorou demais — pergunte de novo."}, 504)
            mem = store.load("memories", [])
            mem.append({"quando": time.strftime("%Y-%m-%d %H:%M"), "pergunta": pergunta,
                        "resposta": res["resposta_final"], "acordo": res["acordo"], "perfil": t["profile_id"]})
            store.save("memories", mem[-200:])
            return _json(self, res)
        if p == "/api/image":
            # Imagem de verdade, grátis, via Pollinations (sem chave de API).
            prompt = str(body.get("prompt", "") or "").strip()
            if not prompt:
                return _json(self, {"erro": "Digite um prompt para gerar a imagem."}, 400)
            prompt = prompt[:500]
            seed = random.randint(0, 999999)
            url = ("https://image.pollinations.ai/prompt/" + urllib.parse.quote(prompt)
                   + f"?width=1024&height=1024&nologo=true&seed={seed}")
            return _json(self, {"image_url": url})
        if p == "/api/media":
            key, groq_key = _chaves()
            return _json(self, council.prompt_midias(body.get("tema", ""), key, demo=not bool(key or groq_key),
                                                     duracao_min=int(body.get("duracao_min", 1) or 1), groq_key=groq_key))
        if p == "/api/video":
            # Vídeo REAL (MP4): roteiro das 5 -> slides -> ffmpeg. Sem ffmpeg, só roteiro.
            key, groq_key = _chaves()
            roteiro = council.prompt_midias(body.get("tema", ""), key, demo=not bool(key or groq_key),
                                            duracao_min=int(body.get("duracao_min", 1) or 1), groq_key=groq_key)
            try:
                nome_arq, duracao = video.gerar_video(roteiro["roteiro_video"], body.get("tema", ""), int(body.get("duracao_min", 1) or 1))
                roteiro["video_url"] = "/videos/" + nome_arq
                roteiro["video_duracao_seg"] = duracao
                roteiro["aviso"] = ("Vídeo MP4 real gerado (slideshow das cenas, 10 s por cena). "
                                    "Não é vídeo gerado por IA cena a cena — é o roteiro montado em vídeo.")
            except Exception as e:
                roteiro["video_url"] = None
                roteiro["video_erro"] = str(e)
                roteiro["aviso"] = ("Não foi possível montar o arquivo de vídeo aqui (" + str(e) +
                                    "). O roteiro continua disponível para montar em outro editor.")
            return _json(self, roteiro)
        if p == "/api/pdf":
            # Análise de PDF: extrai o texto e as 5 respondem sobre ele.
            b64 = body.get("pdf_base64", "")
            if "," in b64:
                b64 = b64.split(",", 1)[1]
            try:
                dados = base64.b64decode(b64, validate=False)
            except Exception:
                return _json(self, {"erro": "Arquivo PDF inválido (não consegui decodificar)."}, 400)
            if len(dados) > 10 * 1024 * 1024:
                return _json(self, {"erro": "PDF muito grande (limite 10 MB)."}, 400)
            try:
                texto, paginas, metodo, aviso = pdf_text.extrair_texto(dados)
            except ValueError as e:
                return _json(self, {"erro": str(e)}, 400)
            if not texto.strip():
                return _json(self, {"erro": aviso or "Não consegui extrair texto deste PDF."}, 400)
            pergunta = (body.get("pergunta") or "Resuma este documento e liste os pontos principais.").strip()
            key, groq_key = _chaves()
            contexto = f"Documento PDF (método {metodo}, {paginas or '?'} páginas):\n\n{texto}\n\nPergunta do usuário: {pergunta}"
            res = council.perguntar(contexto, key, rapido=bool(body.get("rapido")), demo=not bool(key or groq_key), groq_key=groq_key)
            mem = store.load("memories", [])
            mem.append({"quando": time.strftime("%Y-%m-%d %H:%M"), "pergunta": f"[PDF] {pergunta}",
                        "resposta": res["resposta_final"], "acordo": res["acordo"], "perfil": t["profile_id"]})
            store.save("memories", mem[-200:])
            return _json(self, {"resposta_final": res["resposta_final"], "acordo": res["acordo"],
                                "paginas": paginas, "caracteres": len(texto), "metodo": metodo,
                                "aviso": aviso, "trecho": texto[:1500]})
        if p == "/api/restore":
            # Só o dono restaura backup (apaga os dados atuais e coloca os do arquivo).
            perfis = _perfis()
            dono = next((x for x in perfis if x.get("dono")), None)
            if not dono or dono["id"] != t["profile_id"]:
                return _json(self, {"erro": "Só o dono pode restaurar backup."}, 403)
            try:
                store.restaurar(body.get("backup", {}))
            except ValueError as e:
                return _json(self, {"erro": str(e)}, 400)
            security.log_acesso("backup_restaurado", "Dono restaurou um backup dos dados.")
            return _json(self, {"ok": True})
        if p == "/api/add":
            colecao = body.get("colecao")
            if colecao not in ("lessons", "clients", "quotes", "tasks", "projects"):
                return _json(self, {"erro": "coleção inválida"}, 400)
            itens = store.load(colecao, [])
            item = body.get("item", {}); item["id"] = f"{colecao}-{int(time.time())}"
            itens.append(item); store.save(colecao, itens)
            return _json(self, {"ok": True, "item": item})
        return _json(self, {"erro": "rota desconhecida"}, 404)

if __name__ == "__main__":
    print(f"Assistente 5 IAs — standalone em http://localhost:{PORT}")
    print("Sem OPENROUTER_API_KEY nem GROQ_API_KEY, o chat roda em modo DEMO (simulado).")
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
