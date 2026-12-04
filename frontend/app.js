// Assistente 5 IAs — frontend standalone (sem dependências externas)
let token = localStorage.getItem('token5ias') || '';
let device = localStorage.getItem('device5ias') || ('dev-' + Math.random().toString(36).slice(2, 10));
localStorage.setItem('device5ias', device);
let modo = 'consenso'; // consenso | rapido | direto
let senhaAtual = '';
let digitandoTimer = null, digitandoCompleto = '';
const $ = id => document.getElementById(id);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const headers = () => ({ 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token, 'X-Device-Id': device });
async function api(path, body) {
  const r = await fetch(path, { method: body ? 'POST' : 'GET', headers: headers(), body: body ? JSON.stringify(body) : undefined });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.erro || ('Erro ' + r.status));
  return d;
}
function mostrarApp() { $('telaSenha').classList.add('hidden'); $('telaPerfil').classList.add('hidden'); $('telaNome').classList.add('hidden'); $('app').classList.remove('hidden'); carregarTudo(); }
async function init() {
  const s = await api('/api/status');
  const pill = $('statusDemo');
  pill.textContent = s.demo ? '⚠ MODO DEMO (sem chave OpenRouter)' : '✅ Chave OpenRouter ativa';
  pill.classList.add(s.demo ? 'warn' : 'ok');
  $('selArea').innerHTML = s.areas.map(a => `<option>${esc(a)}</option>`).join('');
  if (!s.tem_senha) { $('txtSenha').textContent = 'Crie sua senha de acesso (8+ caracteres, com letra e número).'; }
  else { $('txtSenha').textContent = 'Digite sua senha de acesso para entrar.'; }
  if (token) { try { await api('/api/memory'); mostrarApp(); } catch { token = ''; } }
}

// ---------- senha / perfis ----------
$('btnSenha').onclick = async () => {
  const senha = $('inpSenha').value;
  if (!senha) { alert('Digite a senha de acesso.'); return; }
  try {
    const s = await api('/api/status');
    if (!s.tem_senha) {
      await api('/api/setup-password', { senha });
      senhaAtual = senha;
      alert('Senha criada! Agora crie seu perfil (nome).');
      $('telaSenha').classList.add('hidden'); $('telaNome').classList.remove('hidden');
      $('inpNome').focus();
      return;
    }
    senhaAtual = senha;
    const r = await api('/api/unlock', { senha });
    if (r.token) { token = r.token; localStorage.setItem('token5ias', token); mostrarApp(); return; }
    if (r.precisa_perfil) { mostrarEscolhaPerfil(r.perfis || []); return; }
  } catch (e) { alert(e.message); }
};
function mostrarEscolhaPerfil(perfis) {
  $('telaSenha').classList.add('hidden');
  const tela = $('telaPerfil'); tela.classList.remove('hidden');
  $('listaPerfisLogin').innerHTML = '';
  if (!perfis.length) { tela.classList.add('hidden'); $('telaNome').classList.remove('hidden'); return; }
  perfis.forEach(p => {
    const b = document.createElement('button');
    b.innerHTML = `<b>${esc(p.nome)}</b> ${p.dono ? '· dono' : ''} — ${esc(p.status)}`;
    b.onclick = async () => {
      try {
        const r = await api('/api/unlock', { senha: senhaAtual, profile_id: p.id });
        if (r.token) { token = r.token; localStorage.setItem('token5ias', token); mostrarApp(); }
      } catch (e) { alert(e.message); }
    };
    $('listaPerfisLogin').appendChild(b);
  });
  const novo = document.createElement('button');
  novo.textContent = '＋ Criar um novo perfil';
  novo.onclick = () => { tela.classList.add('hidden'); $('telaNome').classList.remove('hidden'); };
  $('listaPerfisLogin').appendChild(novo);
}
$('btnNome').onclick = async () => {
  const senha = $('inpSenha').value || senhaAtual, nome = $('inpNome').value.trim();
  try {
    const r = await api('/api/profiles', { senha, nome });
    if (r.token) { token = r.token; localStorage.setItem('token5ias', token); mostrarApp(); }
    else alert('Perfil criado e pendente de aprovação do dono. Peça ao dono para aprovar.');
  } catch (e) { alert(e.message); }
};
document.querySelectorAll('#abas button').forEach(b => b.onclick = () => {
  document.querySelectorAll('#abas button').forEach(x => x.classList.remove('on')); b.classList.add('on');
  document.querySelectorAll('.aba').forEach(x => x.classList.add('hidden'));
  $('aba-' + b.dataset.aba).classList.remove('hidden');
});

// ---------- modos ----------
const CORES = { ATLAS: '#38bdf8', NOVA: '#a78bfa', LOGOS: '#34d399', 'GÊNESE': '#f59e0b', VERITAS: '#f472b6' };
const INICIAIS = { ATLAS: 'AT', NOVA: 'NO', LOGOS: 'LO', 'GÊNESE': 'GÊ', VERITAS: 'VE' };
document.querySelectorAll('.mode-btn').forEach(b => b.onclick = () => {
  document.querySelectorAll('.mode-btn').forEach(x => x.classList.remove('on')); b.classList.add('on');
  modo = b.dataset.modo;
  $('chkRapido').checked = modo !== 'consenso';
});

// ---------- chat ----------
function rolarChat() { const c = $('chat'); c.scrollTop = c.scrollHeight; }
function addMsgUser(texto) {
  const d = document.createElement('div'); d.className = 'msg user'; d.textContent = texto;
  $('chat').appendChild(d); rolarChat();
}
function addMsgIA() {
  const d = document.createElement('div'); d.className = 'msg ia';
  d.innerHTML = `<div class="msg-head"><span class="avatar mini" style="--cor:#38bdf8">AT</span><span class="avatar mini" style="--cor:#a78bfa">NO</span><span class="avatar mini" style="--cor:#34d399">LO</span><span class="avatar mini" style="--cor:#f59e0b">GÊ</span><span class="avatar mini" style="--cor:#f472b6">VE</span><b>Conselho das 5</b></div><div class="corpo"><span class="digitando"><i></i><i></i><i></i></span></div>`;
  $('chat').appendChild(d); rolarChat(); return d;
}
function mostrarStatusIAs(fase) {
  const box = $('statusIAs'); box.classList.remove('hidden');
  const nomes = Object.keys(CORES);
  const rotulo = { pensando: 'pensando…', debatendo: 'debatendo…', votando: 'votando…', sintetizando: 'sintetizando…' }[fase] || fase;
  box.innerHTML = nomes.map((n, i) => `<span class="st ${fase === 'sintetizando' && i === 0 ? 'feito' : 'ativo'}">${esc(n)} ${rotulo}</span>`).join('');
}
function esconderStatusIAs() { $('statusIAs').classList.add('hidden'); $('statusIAs').innerHTML = ''; }
function digitarResposta(el, texto) {
  const corpo = el.querySelector('.corpo');
  let i = 0; digitandoCompleto = texto;
  $('btnMostrarTudo').classList.remove('hidden');
  clearInterval(digitandoTimer);
  digitandoTimer = setInterval(() => {
    i += 3;
    corpo.innerHTML = esc(texto.slice(0, i)) + '<span class="cursor"></span>';
    rolarChat();
    if (i >= texto.length) { clearInterval(digitandoTimer); corpo.innerHTML = esc(texto); $('btnMostrarTudo').classList.add('hidden'); }
  }, 12);
}
$('btnMostrarTudo').onclick = () => {
  clearInterval(digitandoTimer);
  const ultimo = document.querySelector('#chat .msg.ia:last-child .corpo');
  if (ultimo) ultimo.innerHTML = esc(digitandoCompleto);
  $('btnMostrarTudo').classList.add('hidden');
};
function renderDebate(r) {
  const box = $('debate');
  if (!r.debate || !r.debate.length) {
    box.innerHTML = `<p class="muted">Modo ${modo === 'consenso' ? 'consenso' : modo} — resposta de 1 IA, sem debate.</p>`;
    return;
  }
  box.innerHTML = '';
  r.debate.forEach(rod => {
    const sec = document.createElement('div'); sec.className = 'rodada';
    const placar = Object.entries(rod.placar || {}).map(([n, v]) => `<span>${esc(n)}: ${v} voto${v === 1 ? '' : 's'}</span>`).join('');
    sec.innerHTML = `<h4>Rodada ${rod.rodada} ${rod.rodada === r.rodadas ? '· final' : ''}</h4><div class="placar">${placar}</div>`;
    Object.entries(rod.respostas || {}).forEach(([nome, txt]) => {
      const voto = (rod.votos || {})[nome] || '';
      const d = document.createElement('div'); d.className = 'resp'; d.style.setProperty('--cor', CORES[nome] || '#38bdf8');
      d.innerHTML = `<b>${esc(nome)}</b><p></p>${voto ? `<p class="muted"></p>` : ''}`;
      d.querySelector('p').textContent = txt;
      if (voto) d.querySelectorAll('p')[1].textContent = '🗳️ ' + voto.split('\n').slice(-2).join(' ');
      sec.appendChild(d);
    });
    box.appendChild(sec);
  });
  const fim = document.createElement('p');
  fim.className = 'muted';
  fim.textContent = `Rodadas: ${r.rodadas} · ${r.acordo ? '✅ Acordo por maioria' : '⚠ Sem acordo total — a coordenadora decidiu.'}`;
  box.appendChild(fim);
}
async function perguntar() {
  const q = $('inpPergunta').value.trim(); if (!q) return;
  const btn = $('btnPerguntar'); btn.disabled = true;
  addMsgUser(q); $('inpPergunta').value = '';
  const el = addMsgIA();
  mostrarStatusIAs('pensando');
  const etapas = setInterval(() => {
    const fase = $('statusIAs').textContent.includes('pensando') ? 'debatendo' : ($('statusIAs').textContent.includes('debatendo') ? 'votando' : 'sintetizando');
    mostrarStatusIAs(fase);
  }, 4000);
  try {
    if (modo === 'consenso') {
      // Chat assíncrono: o debate completo das 5 IAs roda no servidor e o
      // app consulta o resultado a cada 3 s (até ~5 min), sem o proxy cortar.
      const job = await api('/api/chat', { pergunta: q, area: $('selArea').value, rapido: false });
      el.querySelector('.corpo').innerHTML = 'As 5 IAs estão debatendo... <span class="digitando"><i></i><i></i><i></i></span>';
      const inicio = Date.now();
      let r = null;
      while (Date.now() - inicio < 5 * 60 * 1000) {
        await new Promise(res => setTimeout(res, 3000));
        r = await api('/api/chat/' + job.job_id);
        if (r.status === 'pronto') break;
        if (r.status === 'erro') throw new Error(r.erro || 'Erro no debate das 5 IAs.');
      }
      if (!r || r.status !== 'pronto') throw new Error('As 5 IAs demoraram demais — tente o modo rápido ou pergunte de novo.');
      clearInterval(etapas); esconderStatusIAs();
      const texto = r.resposta_final + (r.acordo ? '\n\n✅ Acordo por maioria' : '\n\n⚠ Sem acordo total — coordenadora decidiu.');
      digitarResposta(el, texto);
      renderDebate(r);
      $('debateBox').open = true;
      carregarTudo();
      return;
    }
    const r = await api('/api/chat', { pergunta: q, area: $('selArea').value, rapido: true });
    clearInterval(etapas); esconderStatusIAs();
    const texto = r.resposta_final + (r.acordo ? '\n\n✅ Acordo por maioria' : '\n\n⚠ Sem acordo total — coordenadora decidiu.');
    digitarResposta(el, texto);
    renderDebate(r);
    $('debateBox').open = true;
    carregarTudo();
  } catch (e) {
    clearInterval(etapas); esconderStatusIAs();
    el.querySelector('.corpo').textContent = '⚠ ' + e.message;
    alert(e.message);
  } finally { btn.disabled = false; }
}
$('btnPerguntar').onclick = perguntar;
$('inpPergunta').addEventListener('keydown', e => { if (e.key === 'Enter') perguntar(); });
document.querySelectorAll('.sugestoes button').forEach(b => b.onclick = () => { $('inpPergunta').value = b.dataset.q; perguntar(); });

// ---------- voz ----------
$('btnMic').onclick = () => {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { alert('Seu navegador não suporta voz. Digite a pergunta.'); return; }
  const rec = new SR(); rec.lang = 'pt-BR';
  rec.onstart = () => $('btnMic').classList.add('gravando');
  rec.onend = () => $('btnMic').classList.remove('gravando');
  rec.onresult = e => { $('inpPergunta').value = e.results[0][0].transcript; perguntar(); };
  rec.onerror = () => $('btnMic').classList.remove('gravando');
  rec.start();
};

// ---------- mídia ----------
$('btnMidia').onclick = async () => {
  try { const r = await api('/api/media', { tema: $('inpTema').value, duracao_min: +$('inpDur').value || 1 });
    $('outMidia').textContent = `PROMPT (GÊNESE):\n${r.prompt_imagem}\n\nREVISÃO (VERITAS):\n${r.revisao_veritas}\n\nROTEIRO (${r.roteiro_video.length} cenas):\n` + r.roteiro_video.map(c => `Cena ${c.cena} (${c.duracao_seg}s): ${c.texto}`).join('\n') + `\n\n${r.aviso}`;
    try {
      const img = await api('/api/image', { prompt: r.prompt_imagem });
      $('outMidia').innerHTML += `<br><br>🖼️ <b>Imagem gerada:</b><br><img src="${esc(img.image_url)}" alt="Imagem gerada" style="max-width:100%;border-radius:12px"><br><a href="${esc(img.image_url)}" download target="_blank">⬇️ Baixar imagem</a>`;
    } catch (e) { $('outMidia').textContent += '\n\n⚠ Não consegui gerar a imagem: ' + e.message; } }
  catch (e) { alert(e.message); }
};
$('btnVideo').onclick = async () => {
  $('outVideo').innerHTML = '⏳ Montando o vídeo MP4 (slides das cenas)... pode levar alguns segundos.';
  try {
    const r = await api('/api/video', { tema: $('inpTema').value, duracao_min: +$('inpDur').value || 1 });
    if (r.video_url) $('outVideo').innerHTML = `✅ Vídeo pronto (${r.video_duracao_seg}s): <a href="${esc(r.video_url)}" download>⬇️ Baixar MP4</a><br><video src="${esc(r.video_url)}" controls style="max-width:100%"></video><br><span class="muted">${esc(r.aviso)}</span>`;
    else $('outVideo').textContent = '⚠ ' + (r.video_erro || r.aviso);
  } catch (e) { $('outVideo').textContent = '⚠ ' + e.message; }
};
$('btnPdf').onclick = async () => {
  const f = $('inpPdf').files[0]; if (!f) { alert('Escolha um arquivo PDF primeiro.'); return; }
  $('outPdf').textContent = '⏳ Lendo o PDF e pedindo às 5...';
  const b64 = await new Promise((res, rej) => { const rd = new FileReader(); rd.onload = () => res(rd.result); rd.onerror = rej; rd.readAsDataURL(f); });
  try {
    const r = await api('/api/pdf', { pdf_base64: b64, pergunta: $('inpPdfPergunta').value });
    $('outPdf').textContent = `📄 ${f.name} — ${r.paginas || '?'} páginas, ${r.caracteres} caracteres (método: ${r.metodo})${r.aviso ? '\n⚠ ' + r.aviso : ''}\n\n${r.resposta_final}`;
    carregarTudo();
  } catch (e) { $('outPdf').textContent = '⚠ ' + e.message; }
};

// ---------- backup ----------
$('btnBackup').onclick = async () => {
  try {
    const r = await api('/api/backup');
    const blob = new Blob([JSON.stringify(r.backup, null, 2)], { type: 'application/json' });
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    a.download = 'backup-assistente-5-ias-' + new Date().toISOString().slice(0, 10) + '.json'; a.click();
    $('msgBackup').textContent = '✅ Backup exportado. Guarde o arquivo num lugar seguro.';
  } catch (e) { $('msgBackup').textContent = '⚠ ' + e.message; }
};
$('btnRestore').onclick = async () => {
  const f = $('inpBackup').files[0]; if (!f) { alert('Escolha o arquivo de backup (.json) primeiro.'); return; }
  if (!confirm('Restaurar o backup APAGA os dados atuais e coloca os do arquivo. Continuar?')) return;
  try {
    const backup = JSON.parse(await f.text());
    await api('/api/restore', { backup });
    $('msgBackup').textContent = '✅ Backup restaurado. Recarregue a página.';
    carregarTudo();
  } catch (e) { $('msgBackup').textContent = '⚠ ' + e.message; }
};

// ---------- livros ----------
$('btnLivro').onclick = async () => {
  const d = await api('/api/books?q=' + encodeURIComponent($('inpLivro').value));
  $('fonteLivros').textContent = d.fonte ? ('Fonte: ' + d.fonte) : (d.erro || '');
  $('listaLivros').innerHTML = (d.livros || []).map(l => `<li><b>${esc(l.titulo)}</b> — ${esc((l.autores || []).join(', '))} ${l.ano ? '(' + l.ano + ')' : ''} ${l.url ? `<a href="${esc(l.url)}" target="_blank">ler</a>` : ''}</li>`).join('') || '<li>Nenhum livro encontrado.</li>';
};

// ---------- carregar dados ----------
async function carregarTudo() {
  try {
    const [mem, perf, log, cli, quo, tas] = await Promise.all([
      api('/api/memory'), api('/api/profiles'), api('/api/access_log'), api('/api/clients'), api('/api/quotes'), api('/api/tasks')]);
    $('listaMemoria').innerHTML = (mem.itens || []).slice(-20).reverse().map(m => `<li><b>${esc(m.pergunta)}</b> — ${esc(String(m.resposta).slice(0, 120))}...</li>`).join('');
    $('contPerfis').textContent = (perf.itens || []).length;
    $('listaPerfis').innerHTML = '';
    (perf.itens || []).forEach(p => {
      const li = document.createElement('li');
      li.innerHTML = `<b>${esc(p.nome)}</b> ${p.dono ? '(dono)' : ''} — ${esc(p.status)}`;
      if (p.status === 'pendente') {
        const b = document.createElement('button'); b.className = 'btn-aprovar'; b.textContent = '✅ Aprovar';
        b.onclick = async () => { try { await api('/api/approve', { profile_id: p.id }); carregarTudo(); } catch (e) { alert(e.message); } };
        li.appendChild(b);
      }
      $('listaPerfis').appendChild(li);
    });
    $('listaAcessos').innerHTML = (log.itens || []).slice(-20).reverse().map(a => `<li>${esc(a.quando)} — ${esc(a.evento)}: ${esc(a.detalhe)}</li>`).join('');
    $('listaNegocios').innerHTML = [...(cli.itens || []).map(c => `<li>Cliente: ${esc(c.nome || c.item)} — ${esc(c.valor || '')}</li>`), ...(quo.itens || []).map(q => `<li>Orçamento: ${esc(q.texto || q.item)}</li>`)].join('');
    $('listaTarefas').innerHTML = (tas.itens || []).map(t => `<li>${esc(t.texto || t.item)}</li>`).join('');
  } catch (e) { console.warn(e.message); }
}
$('btnCliente').onclick = async () => { await api('/api/add', { colecao: 'clients', item: { nome: $('inpCliente').value, valor: $('inpValor').value } }); carregarTudo(); };
$('btnOrc').onclick = async () => { await api('/api/add', { colecao: 'quotes', item: { texto: $('inpOrc').value } }); carregarTudo(); };
$('btnTarefa').onclick = async () => { await api('/api/add', { colecao: 'tasks', item: { texto: $('inpTarefa').value } }); carregarTudo(); };
$('btnLicao').onclick = async () => { await api('/api/add', { colecao: 'lessons', item: { texto: $('inpLicao').value } }); alert('Lição salva na memória contínua.'); carregarTudo(); };

// ---------- 2D / 3D ----------
const cv = $('cv2d'), ctx = cv.getContext('2d'); let des = false;
cv.addEventListener('pointerdown', e => { des = true; ctx.beginPath(); ctx.moveTo(e.offsetX, e.offsetY); });
cv.addEventListener('pointermove', e => { if (des) { ctx.lineTo(e.offsetX, e.offsetY); ctx.stroke(); } });
cv.addEventListener('pointerup', () => des = false);
$('btnLimpar2d').onclick = () => ctx.clearRect(0, 0, cv.width, cv.height);
let rx = -20, ry = 30, arr = false, lx = 0, ly = 0;
const cubo = $('cubo');
cubo.addEventListener('pointerdown', e => { arr = true; lx = e.clientX; ly = e.clientY; });
window.addEventListener('pointermove', e => { if (!arr) return; ry += e.clientX - lx; rx -= e.clientY - ly; lx = e.clientX; ly = e.clientY; cubo.style.transform = `rotateX(${rx}deg) rotateY(${ry}deg)`; });
window.addEventListener('pointerup', () => arr = false);
cubo.style.transform = `rotateX(${rx}deg) rotateY(${ry}deg)`;
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
init();
