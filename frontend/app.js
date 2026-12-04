// Assistente 5 IAs — frontend standalone (sem dependências externas)
let token = localStorage.getItem('token5ias') || '';
let device = localStorage.getItem('device5ias') || ('dev-' + Math.random().toString(36).slice(2, 10));
localStorage.setItem('device5ias', device);
const $ = id => document.getElementById(id);
const headers = () => ({ 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token, 'X-Device-Id': device });
async function api(path, body) {
  const r = await fetch(path, { method: body ? 'POST' : 'GET', headers: headers(), body: body ? JSON.stringify(body) : undefined });
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(d.erro || ('Erro ' + r.status));
  return d;
}
function mostrarApp() { $('telaSenha').classList.add('hidden'); $('telaNome').classList.add('hidden'); $('app').classList.remove('hidden'); carregarTudo(); }
async function init() {
  const s = await api('/api/status');
  $('statusDemo').textContent = s.demo ? '⚠ MODO DEMO (sem chave OpenRouter)' : '✅ Chave OpenRouter ativa';
  $('selArea').innerHTML = s.areas.map(a => `<option>${a}</option>`).join('');
  if (!s.tem_senha) { $('txtSenha').textContent = 'Crie sua senha de acesso (8+ caracteres, com letra e número).'; }
  else { $('txtSenha').textContent = 'Digite sua senha de acesso para entrar.'; }
  if (token) { try { await api('/api/memory'); mostrarApp(); } catch { token = ''; } }
}
$('btnSenha').onclick = async () => {
  const senha = $('inpSenha').value;
  try {
    const s = await api('/api/status');
    if (!s.tem_senha) { await api('/api/setup-password', { senha }); alert('Senha criada! Agora crie seu perfil (nome).'); $('telaSenha').classList.add('hidden'); $('telaNome').classList.remove('hidden'); }
    else {
      // tenta entrar com perfil existente; se não houver, pede nome
      const perfis = await (async () => { try { const r = await api('/api/unlock', { senha }); return r; } catch (e) { throw e; } })();
      if (perfis.token) { token = perfis.token; localStorage.setItem('token5ias', token); mostrarApp(); }
    }
  } catch (e) { alert(e.message); }
};
$('btnNome').onclick = async () => {
  const senha = $('inpSenha').value, nome = $('inpNome').value.trim();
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
$('btnPerguntar').onclick = async () => {
  const q = $('inpPergunta').value.trim(); if (!q) return;
  $('chat').innerHTML += `<div class="msg user">${q}</div><div class="msg ia">⏳ As 5 estão debatendo...</div>`;
  $('inpPergunta').value = '';
  try {
    const r = await api('/api/chat', { pergunta: q, area: $('selArea').value, rapido: $('chkRapido').checked });
    document.querySelectorAll('.msg.ia').forEach(e => { if (e.textContent.includes('debatendo')) e.remove(); });
    $('chat').innerHTML += `<div class="msg ia">${r.resposta_final} ${r.acordo ? '\n\n✅ Acordo por maioria' : '\n\n⚠ Sem acordo total — coordenadora decidiu.'}</div>`;
    $('debate').textContent = JSON.stringify(r.debate, null, 2);
  } catch (e) { alert(e.message); }
};
$('btnMidia').onclick = async () => {
  try { const r = await api('/api/media', { tema: $('inpTema').value, duracao_min: +$('inpDur').value || 1 });
    $('outMidia').textContent = `PROMPT (GÊNESE):\n${r.prompt_imagem}\n\nREVISÃO (VERITAS):\n${r.revisao_veritas}\n\nROTEIRO (${r.roteiro_video.length} cenas):\n` + r.roteiro_video.map(c => `Cena ${c.cena} (${c.duracao_seg}s): ${c.texto}`).join('\n') + `\n\n${r.aviso}`; }
  catch (e) { alert(e.message); }
};
$('btnVideo').onclick = async () => {
  $('outVideo').innerHTML = '⏳ Montando o vídeo MP4 (slides das cenas)... pode levar alguns segundos.';
  try {
    const r = await api('/api/video', { tema: $('inpTema').value, duracao_min: +$('inpDur').value || 1 });
    if (r.video_url) $('outVideo').innerHTML = `✅ Vídeo pronto (${r.video_duracao_seg}s): <a href="${r.video_url}" download>⬇️ Baixar MP4</a><br><video src="${r.video_url}" controls style="max-width:100%"></video><br><span class="muted">${r.aviso}</span>`;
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
$('btnLivro').onclick = async () => {
  const d = await api('/api/books?q=' + encodeURIComponent($('inpLivro').value));
  $('fonteLivros').textContent = d.fonte ? ('Fonte: ' + d.fonte) : (d.erro || '');
  $('listaLivros').innerHTML = (d.livros || []).map(l => `<li><b>${l.titulo}</b> — ${(l.autores || []).join(', ')} ${l.ano ? '(' + l.ano + ')' : ''} ${l.url ? `<a href="${l.url}" target="_blank">ler</a>` : ''}</li>`).join('') || '<li>Nenhum livro encontrado.</li>';
};
async function carregarTudo() {
  try {
    const [mem, perf, log, cli, quo, tas] = await Promise.all([
      api('/api/memory'), api('/api/profiles'), api('/api/access_log'), api('/api/clients'), api('/api/quotes'), api('/api/tasks')]);
    $('listaMemoria').innerHTML = (mem.itens || []).slice(-20).reverse().map(m => `<li><b>${m.pergunta}</b> — ${String(m.resposta).slice(0, 120)}...</li>`).join('');
    $('contPerfis').textContent = (perf.itens || []).length;
    $('listaPerfis').innerHTML = (perf.itens || []).map(p => `<li>${p.nome} ${p.dono ? '(dono)' : ''} — ${p.status}</li>`).join('');
    $('listaAcessos').innerHTML = (log.itens || []).slice(-20).reverse().map(a => `<li>${a.quando} — ${a.evento}: ${a.detalhe}</li>`).join('');
    $('listaNegocios').innerHTML = [...(cli.itens || []).map(c => `<li>Cliente: ${c.nome || c.item} — ${c.valor || ''}</li>`), ...(quo.itens || []).map(q => `<li>Orçamento: ${q.texto || q.item}</li>`)].join('');
    $('listaTarefas').innerHTML = (tas.itens || []).map(t => `<li>${t.texto || t.item}</li>`).join('');
  } catch (e) { console.warn(e.message); }
}
$('btnCliente').onclick = async () => { await api('/api/add', { colecao: 'clients', item: { nome: $('inpCliente').value, valor: $('inpValor').value } }); carregarTudo(); };
$('btnOrc').onclick = async () => { await api('/api/add', { colecao: 'quotes', item: { texto: $('inpOrc').value } }); carregarTudo(); };
$('btnTarefa').onclick = async () => { await api('/api/add', { colecao: 'tasks', item: { texto: $('inpTarefa').value } }); carregarTudo(); };
$('btnLicao').onclick = async () => { await api('/api/add', { colecao: 'lessons', item: { texto: $('inpLicao').value } }); alert('Lição salva na memória contínua.'); carregarTudo(); };
// 2D: desenhar no canvas
const cv = $('cv2d'), ctx = cv.getContext('2d'); let des = false;
cv.addEventListener('pointerdown', e => { des = true; ctx.beginPath(); ctx.moveTo(e.offsetX, e.offsetY); });
cv.addEventListener('pointermove', e => { if (des) { ctx.lineTo(e.offsetX, e.offsetY); ctx.stroke(); } });
cv.addEventListener('pointerup', () => des = false);
$('btnLimpar2d').onclick = () => ctx.clearRect(0, 0, cv.width, cv.height);
// 3D: girar cubo arrastando
let rx = -20, ry = 30, arr = false, lx = 0, ly = 0;
const cubo = $('cubo');
cubo.addEventListener('pointerdown', e => { arr = true; lx = e.clientX; ly = e.clientY; });
window.addEventListener('pointermove', e => { if (!arr) return; ry += e.clientX - lx; rx -= e.clientY - ly; lx = e.clientX; ly = e.clientY; cubo.style.transform = `rotateX(${rx}deg) rotateY(${ry}deg)`; });
window.addEventListener('pointerup', () => arr = false);
cubo.style.transform = `rotateX(${rx}deg) rotateY(${ry}deg)`;
if ('serviceWorker' in navigator) navigator.serviceWorker.register('sw.js').catch(() => {});
init();
