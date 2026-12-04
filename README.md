# Assistente 5 IAs — versão standalone (fora do Muse)

ATLAS, NOVA, LOGOS, GÊNESE e VERITAS debatem até o consenso, com memória
contínua, senha de acesso, perfis separados e limite de 10 usuários.
Projeto completo em arquivos, pronto para hospedar fora do Muse e depois
virar APK. **Não foi criada nenhuma conta, não foi gasto dinheiro e não há
credenciais reais neste projeto.**

> ✅ Atualizado em 04/12/2026: hospedagem pronta para deploy, busca de
> livros corrigida (Open Library + Gutenberg), vídeo MP4 real, análise
> de PDF, backup/restauração em SQLite e APK **privado** (sem Play
> Store). Testes reais feitos — ver "Testes realizados" no fim.
> O que ainda depende de passos externos com a conta do WOLF: criar
> a conta grátis no GitHub/Render para hospedar e gerar o APK no
> Android Studio. Nada foi publicado e nada foi gasto.

## O que tem dentro

| Parte | Arquivo | O que faz |
|---|---|---|
| Chat das 5 | `frontend/` + `backend/council.py` | Debate em até 3 rodadas, voto, acordo por maioria (3+), síntese da coordenadora ATLAS |
| Imagem/Vídeo | `POST /api/media` e `POST /api/video` | Prompt sequencial: GÊNESE cria → VERITAS revisa; **vídeo MP4 real** (slideshow das cenas, 10 s por cena, até 5 min) gerado com Pillow + ffmpeg — baixe em `/videos/*.mp4` |
| Análise de PDF | `POST /api/pdf` | Extrai o texto do PDF (pypdf, com extrator próprio de reserva) e as 5 respondem sobre o conteúdo |
| Projetos 2D/3D | aba Projetos | Quadro 2D para desenhar + cubo 3D giratório (arrastar) |
| Livros | `GET /api/books?q=` | Busca real na **Open Library**, com Project Gutenberg (Gutendex) como reserva |
| Domingues Inox | aba Negócios | Clientes, orçamentos e valores — só o que você cadastrar (nada inventado) |
| Agenda | aba Agenda | Tarefas |
| Memória | `data/app.db` (SQLite) + aba Memória | Histórico, lições ensinadas, registro de acessos — visível e editável |
| Backup | `GET /api/backup` + `POST /api/restore` | Exportar/importar todos os dados em JSON (botões na aba Memória; só o dono restaura) |
| Segurança | `backend/security.py` | Senha forte (PBKDF2, 8+ caracteres), sessão de 7 dias, 5 erros = bloqueio de 15 min + invalida todas as sessões e gira as chaves (defesa adaptativa), registro de acessos |
| Limite de 10 | `backend/app.py` | Máximo 10 perfis. Novo perfil fica **pendente** até o dono aprovar. Repasse por outro aparelho gera alerta ao dono. **11ª pessoa = wipe: todos os dados são apagados permanentemente.** |
| Áreas | `council.AREAS` | Filosofia, sociologia, engenharia, medicina, medicina da floresta, arquitetura, direito, economia, temas alternativos (VERITAS separa crença / fato / sem comprovação). Medicina é só informação — não substitui um médico. |

Modelos (OpenRouter, grátis): Llama 3.3 70B (ATLAS), DeepSeek Chat v3 (NOVA),
Qwen3 235B (LOGOS), Gemma 3 27B (GÊNESE), Mistral Small 3.1 (VERITAS).
Base: `assistente-5-ias.py` original (5 modelos via OpenRouter, modo demo).

## 1. Rodar no seu computador (teste local, 5 minutos)

Pré-requisito: Python 3.10+ instalado (`python3 --version`).

```bash
cd assistente-5-ias-standalone
cp .env.example .env          # opcional: edite e coloque sua chave
chmod +x run.sh
./run.sh                      # Windows: clique em run.bat
```

Abra **http://localhost:8000**. Sem chave, o chat roda em **modo DEMO**
(respostas simuladas, para testar o fluxo). Para respostas reais:

1. Crie a conta grátis em https://openrouter.ai
2. Pegue a chave em https://openrouter.ai/keys
3. Coloque no `.env`: `OPENROUTER_API_KEY=sua-chave-aqui`
4. Rode de novo.

Limite real do plano grátis do OpenRouter: ~50 pedidos/dia, ~20/min.
Consenso gasta 11 pedidos por pergunta; modo rápido gasta 1.

Primeiro acesso: crie a senha (8+ caracteres, letra e número) e depois
crie seu perfil com seu nome — o primeiro perfil é o **dono**.

## 2. Hospedar de graça no Render (passo a passo — recomendado)

O Render tem plano gratuito para web service. O projeto já vem pronto
para deploy: `render.yaml` (Blueprint) + `Procfile` + `requirements.txt`
(pypdf + Pillow).

### Opção A — Deploy com 1 clique (Blueprint, o mais rápido)
1. Suba esta pasta para um repositório no GitHub (passo 0 abaixo).
2. No Render, clique **New + → Blueprint** e escolha o repositório.
3. O Render lê o `render.yaml` e cria o serviço sozinho (plano Free,
   `pip install -r requirements.txt`, `python -m backend.app`).
4. Adicione a variável `OPENROUTER_API_KEY` (seção "Passo 2" abaixo).
5. Pronto: o endereço será `https://assistente-5-ias.onrender.com`.

### Passo 0 — subir o código para o GitHub (grátis)
1. Crie uma conta em https://github.com (se ainda não tiver). É a única
   conta de terceiros necessária para hospedar no Render — não há jeito
   de publicar na internet sem uma conta em algum provedor.
2. Crie um repositório novo, por exemplo `assistente-5-ias`.
3. Suba esta pasta inteira para ele:
   ```bash
   cd assistente-5-ias-standalone
   git init
   git add .
   git commit -m "Assistente 5 IAs standalone"
   git branch -M main
   git remote add origin https://github.com/SEU-USUARIO/assistente-5-ias.git
   git push -u origin main
   ```
   (Troque `SEU-USUARIO` pelo seu usuário do GitHub.)

### Passo 1 — criar o serviço no Render
1. Crie a conta grátis em https://render.com (pode entrar com o GitHub).
2. No painel, clique **New + → Web Service**.
3. Escolha **Build and deploy from a Git repository** e selecione o
   repositório `assistente-5-ias`.
4. O Render detecta o `render.yaml` e preenche sozinho:
   - **Name:** `assistente-5-ias`
   - **Environment:** `Python`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python -m backend.app`
   - **Plan:** `Free`
   - **Health Check Path:** `/api/status`
5. Clique **Create Web Service** e aguarde o deploy (alguns minutos).
6. O endereço será algo como `https://assistente-5-ias.onrender.com` —
   anote-o, é o link do seu app.

### Passo 2 — configurar a chave (variável de ambiente)
1. No Render, abra o serviço → aba **Environment**.
2. Clique **Add Environment Variable**:
   - **Key:** `OPENROUTER_API_KEY`
   - **Value:** sua chave de https://openrouter.ai/keys
3. Salve. O Render reinicia o serviço sozinho.
4. Sem essa variável, o app funciona em modo DEMO.

### Passo 3 — testar no ar
1. Abra `https://assistente-5-ias.onrender.com`.
2. Crie a senha de acesso e seu perfil (dono).
3. Faça uma pergunta no chat e confira o debate.
4. **Faça o primeiro backup** (aba Memória → Exportar backup) e guarde
   o arquivo — veja a seção "Backup" abaixo.

> 💡 Plano grátis do Render: o serviço "dorme" após ~15 min sem uso e
> demora ~30–60 s para acordar no primeiro acesso. É normal. Os dados
> agora ficam num único arquivo SQLite (`data/app.db`) — no plano
> grátis o disco pode ser apagado se o serviço for recriado. Por isso
> existe o backup: exporte com frequência e restaure quando precisar
> (aba Memória, só o dono restaura). Para dados permanentes de verdade,
> use um banco externo (ex: Render Postgres gratuito ou Supabase).

### Alternativa (se preferir): outro host gratuito
- **Fly.io / Railway / PythonAnywhere:** mesmo código, suba a pasta e
  rode `python -m backend.app` com a variável `PORT` do provedor
  (o app já lê `PORT` do ambiente) e `OPENROUTER_API_KEY`.
- **No seu próprio PC/servidor:** rode `./run.sh` e libere a porta 8000.

## Backup e restauração dos dados (SQLite)

Os dados ficam em **um único arquivo**: `data/app.db` (SQLite). Isso
facilita o backup:
- **Exportar:** na aba Memória, clique **Exportar backup (JSON)** — baixa
  um arquivo `backup-assistente-5-ias-AAAA-MM-DD.json` com tudo (perfis,
  memórias, clientes, orçamentos, tarefas, lições, acessos).
- **Restaurar:** na aba Memória, escolha o arquivo e clique **Restaurar
  backup**. Só o dono pode restaurar; os dados atuais são substituídos
  pelos do arquivo (confirme antes — não há desfazer).
- **Backup manual:** copie o arquivo `data/app.db` para um lugar seguro.
- O formato antigo em `data/*.json` continua sendo lido: na primeira
  vez que o servidor novo roda, os JSONs antigos são importados para o
  SQLite automaticamente.

## 3. APK privado — instalação direta no celular (sem Play Store, sem taxa)

O APK é **privado**: não será publicado na Play Store, não há taxa de
US$ 25 e não há conta de desenvolvedor Google. O arquivo `.apk` é
instalado direto no celular (sideload). O APK **não** sai sozinho
deste projeto — precisa de passos externos no computador, explicados
abaixo. Do mais simples ao completo:

### Caminho A — instalar como PWA (grátis, 5 minutos, sem APK)
1. Com o app já hospedado (seção 2), abra o link no Chrome do celular.
2. Menu (⋮) → **Adicionar à tela inicial** / **Instalar app**.
3. Pronto: fica com ícone na tela inicial, tela cheia, como app.
   O projeto já tem `manifest.json` e `sw.js` para isso.
   Limite: não é um arquivo APK, e só funciona com internet
   (o app é sempre online — modo offline foi removido a pedido).

### Caminho B — APK privado com Capacitor (recomendado para ter o arquivo .apk)
1. Instale Node.js (https://nodejs.org) e o Android Studio
   (https://developer.android.com/studio) no computador.
2. No projeto, edite `capacitor.config.json` e troque
   `https://SEU-APP.onrender.com` pelo endereço real do seu app
   hospedado (seção 2).
3. Rode no terminal, dentro da pasta do projeto:
   ```bash
   npm install @capacitor/core @capacitor/cli
   npx cap add android
   npx cap sync
   npx cap open android
   ```
4. No Android Studio, clique em **Build → Build App Bundle(s) / APK(s)
   → Build APK(s)**. Use o APK **debug** (não precisa de chave de
   assinatura nem de conta Google — é só para instalar direto).
   O arquivo sai em `android/app/build/outputs/apk/debug/app-debug.apk`.
5. Passe o arquivo `.apk` para o celular (cabo USB, WhatsApp, e-mail
   ou pen drive) e toque nele para instalar. O celular vai pedir para
   permitir **"instalar de fontes desconhecidas"** — permita só para
   esse arquivo.
6. Pronto: o app abre como aplicativo normal, com ícone. Para atualizar,
   gere um novo APK e instale por cima.
   ⚠️ Envie o APK **só para quem você autorizar** — o limite de 10
   usuários do app continua valendo, e a 11ª pessoa apaga tudo.

### Caminho C — PWABuilder (atalho online, grátis, sem Android Studio)
1. Abra https://www.pwabuilder.com, cole o link do seu app hospedado.
2. Clique em **Package for Android** e baixe o pacote gerado.
3. O pacote vem com o APK pronto para instalar direto (sideload).
   Não publique na Play Store — o objetivo aqui é o APK privado.

## Estrutura de arquivos

```
assistente-5-ias-standalone/
├── README.md                  ← este guia
├── run.sh / run.bat           ← rodar localmente
├── requirements.txt           ← só biblioteca padrão (vazio)
├── .env.example               ← modelo de configuração (sem credencial real)
├── .gitignore                 ← não sobe data/ nem .env
├── render.yaml                ← deploy automático no Render
├── Procfile                   ← comando de início (Render/Heroku)
├── capacitor.config.json      ← base para gerar o APK (troque a URL)
├── backend/
│   ├── app.py                 ← servidor HTTP + API + segurança/limite de 10
│   ├── council.py             ← debate das 5 IAs via OpenRouter (+ demo)
│   ├── security.py            ← senha PBKDF2, tokens, bloqueio adaptativo
│   ├── store.py               ← dados em SQLite (data/app.db) + backup/restore
│   ├── books.py               ← busca de livros: Open Library + Gutenberg (fallback)
│   ├── pdf_text.py            ← extração de texto de PDF (pypdf + extrator próprio)
│   └── video.py               ← vídeo MP4 real: slides Pillow + ffmpeg
├── frontend/
│   ├── index.html             ← abas: Chat, Imagem/Vídeo, Projetos, Livros,
│   │                            Domingues Inox, Agenda, Memória (+ PDF e backup)
│   ├── styles.css
│   ├── app.js                 ← chama a API, chat com debate, 2D/3D, PDF, vídeo, backup
│   ├── manifest.json          ← PWA (instalar na tela inicial)
│   ├── sw.js                  ← service worker (app sempre online)
│   └── icon.svg
└── data/                      ← criado ao rodar (não versionado): app.db
                                 (SQLite com senha, perfis, tokens, memórias,
                                 clientes, etc.) e videos/ (MP4 gerados).
```

## Limitações honestas

- **Sem chave OpenRouter, o chat é simulado (demo).** A chave grátis tem
  cota de ~50 pedidos/dia; consenso gasta 11 por pergunta.
- **O vídeo real é um slideshow das cenas** (texto/imagem por cena, 10 s
  cada), montado com Pillow + ffmpeg — não é vídeo gerado por IA cena a
  cena. Se o servidor não tiver ffmpeg, o app devolve só o roteiro e
  avisa. No Render, o ffmpeg está disponível no ambiente.
- **PDF escaneado (só imagem) não tem texto para extrair** — nesse caso
  o app avisa e sugere enviar foto ou PDF com texto selecionável.
- **Rotação multi-provedor externa não existe aqui**: a IA roda via
  OpenRouter; trocar de provedor exige trocar a chave/código em
  `backend/council.py`.
- **Dados no plano grátis do Render não são permanentes** — use o
  backup (aba Memória) com frequência. O backup em JSON e o arquivo
  `data/app.db` resolvem isso.
- **Nenhuma segurança é 100% inviolável.** As camadas (senha, bloqueio,
  tokens, limite de 10, wipe) dificultam muito a invasão, mas não há
  garantia absoluta.
- **APK privado depende de passos externos** (Android Studio ou
  PWABuilder) com a conta do WOLF — não dá para gerar o `.apk` daqui.
  Não há publicação na Play Store nem taxa de US$ 25: o APK é só para
  instalação direta.

## Testes realizados (04/12/2026, modo demo, sem chave)

- `py_compile` de todos os módulos: OK.
- `render.yaml` validado (YAML válido, plano Free, health check
  `/api/status`); `capacitor.config.json` válido.
- **Livros ao vivo:** Open Library retornou 200 com 10 resultados para
  "machado de assis" (1º: Dom Casmurro, 1899). Gutendex deu timeout no
  teste — por isso virou reserva, não fonte única.
- **Servidor em demo (porta 8001):** status 200; senha fraca recusada;
  senha forte criada; perfil dono criado e autorizado; chat rápido demo
  OK; roteiro de mídia OK.
- **Vídeo real:** `POST /api/video` (1 min, 6 cenas) gerou
  `video_33291055.mp4` — 163.799 bytes, 60 s, servido em 200 como
  `video/mp4` e baixável no frontend.
- **PDF:** PDF de teste com texto ("Relatório de vendas da Domingues
  Inox…") extraído pelo extrator próprio (144 caracteres) e respondido
  pelas 5 em modo demo.
- **Backup/restore:** `GET /api/backup` devolveu as 5 coleções;
  `POST /api/restore` (dono) retornou OK.
- **Wipe da 11ª pessoa — testado em CÓPIA ISOLADA** (`/tmp/wipe-test`,
  nunca nos dados reais): 10 perfis criados (1 dono + 9 pendentes);
  a 11ª tentativa retornou 403 "dados apagados permanentemente";
  depois do wipe: senha apagada (`tem_senha: false`), 0 perfis, e só
  o registro do wipe restou no `access_log`. **Nenhum dado real foi
  apagado** — os dados de teste foram limpos e `data/` ficou só com
  `.gitkeep` ao final.
- **Pendente (não testado aqui):** deploy real no Render e geração do
  APK no Android Studio — dependem das contas do WOLF, conforme a
  seção 2 e 3.
