#!/usr/bin/env python3
"""Gera o site externo (docs/index.html, GitHub Pages) a partir do painel aditivos.html.

O painel do Claude usa window.claude.use('db'); aqui esse acesso é trocado por um
adaptador para o Supabase, com login por e-mail e senha (só convidados entram).
Uso: python3 tools/build_site.py   (lê supabase/site-config.json se existir)
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = open(os.path.join(ROOT, 'aditivos.html'), encoding='utf-8').read()
cfg_path = os.path.join(ROOT, 'supabase', 'site-config.json')
cfg = json.load(open(cfg_path)) if os.path.exists(cfg_path) else {}
URL = cfg.get('url', '__SUPABASE_URL__')
KEY = cfg.get('anonKey', '__SUPABASE_ANON_KEY__')

# Textos que falavam do claude.ai
for a, b in [
    ('Os dados ficam salvos na sua conta do claude.ai.', 'Buscando os dados no servidor.'),
    ('Sem conexão com o armazenamento. Abra logado no claude.ai.', 'Sem conexão com o servidor. Verifique a internet e recarregue a página.'),
    ('Abra este painel logado na sua conta do claude.ai para ver e salvar os aditivos.', 'Verifique a internet e recarregue a página.'),
]:
    assert a in src, a
    src = src.replace(a, b)

# O aviso de "cópia antiga" é só do painel do Claude
src = re.sub(r'<!--EXT-BANNER-->.*?<!--/EXT-BANNER-->\n?', '', src, flags=re.S)

# O script principal só roda depois do login
i = src.rindex('<script>'); j = src.rindex('</script>')
app_code = src[i + len('<script>'):j]
assert '</script' not in app_code
page = src[:i] + '<script type="text/plain" id="appCode">' + app_code + '</script>' + src[j + len('</script>'):]

HEAD = '''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex,nofollow">
<style>:root{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0;font:14px/1.45 system-ui,-apple-system,"Segoe UI",sans-serif}img{max-width:100%}[hidden]{display:none!important}</style>
</head><body>
'''

GATE = r'''
<style>
.gate{position:fixed;inset:0;z-index:50;background:var(--bg);display:grid;place-items:center;padding:24px max(16px,env(safe-area-inset-left,0px)) 24px max(16px,env(safe-area-inset-right,0px));overflow:auto}
.gate-box{width:min(380px,100%);background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:24px;display:grid;gap:14px}
.gate-box h1{font-size:1.4rem}
.gate-box p{margin:0;color:var(--muted)}
.gate-box form{display:grid;gap:12px}
.gate-msg{font-size:.88rem;color:var(--bad)}
.gate-msg.ok{color:var(--ok)}
.gate-links{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap}
.who-chip{display:inline-flex;align-items:center;gap:6px;font-size:.82rem;color:var(--muted)}
.eq-inv{display:grid;gap:10px;grid-template-columns:minmax(0,1fr) auto;align-items:end}
.eq-inv .check{grid-column:1/-1;white-space:normal}
@media (max-width:520px){.eq-inv{grid-template-columns:1fr}}
.eq-conv{display:grid;gap:8px;background:var(--ok-soft);border:1px solid var(--ok);border-radius:8px;padding:12px}
.eq-conv textarea{font-family:var(--f-mono);font-size:.82rem;min-height:130px}
.eq-row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.btn{display:inline-block;text-decoration:none;color:var(--ink)}
.eq-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:8px}
.eq-table{width:100%;border-collapse:collapse;font-size:.86rem;min-width:560px}
.eq-table th,.eq-table td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:middle}
.eq-table tr:last-child td{border-bottom:0}
.eq-table th{font-size:.7rem;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);font-weight:500;background:var(--surface-2)}
.eq-table td.acts{white-space:nowrap;text-align:right}
.eq-table td.acts button{padding:5px 8px;font-size:.8rem}
.tag{display:inline-block;font-size:.7rem;padding:1px 6px;border-radius:999px;background:var(--accent-soft);color:var(--accent);margin-left:6px;font-weight:600}
</style>
<div class="gate" id="gate">
  <div class="gate-box">
    <h1>Aditivos de Contrato</h1>
    <p id="gateSub">Acesso restrito à equipe convidada.</p>
    <form id="fLogin" hidden>
      <label class="field"><span class="label">E-mail</span><input id="gEmail" type="email" autocomplete="username" required></label>
      <label class="field"><span class="label">Senha</span><input id="gPass" type="password" autocomplete="current-password" required></label>
      <button class="primary" type="submit" id="gBtn">Entrar</button>
      <div class="gate-links"><button type="button" class="ghost" id="gForgot">Esqueci minha senha</button></div>
    </form>
    <form id="fNova" hidden>
      <p>Defina sua senha pessoal (mínimo 8 caracteres).</p>
      <label class="field"><span class="label">Nova senha</span><input id="gNova1" type="password" autocomplete="new-password" minlength="8" required></label>
      <label class="field"><span class="label">Repita a nova senha</span><input id="gNova2" type="password" autocomplete="new-password" minlength="8" required></label>
      <button class="primary" type="submit">Salvar senha e entrar</button>
    </form>
    <div id="fNegado" hidden>
      <p>Seu e-mail ainda não está autorizado a ver os aditivos. Peça acesso ao responsável.</p>
      <button type="button" id="gSair2">Sair</button>
    </div>
    <p class="gate-msg" id="gMsg" role="status"></p>
  </div>
</div>
<dialog id="eqDlg"><div class="dlg">
  <div class="dlg-head"><h2>Equipe</h2><button type="button" class="ghost" id="eqClose">Fechar</button></div>
  <div class="dlg-body">
    <form id="eqForm" class="eq-inv">
      <label class="field"><span class="label">Convidar por e-mail</span><input id="eqEmail" type="email" required placeholder="nome@adnconstrutora.com.br" autocomplete="off"></label>
      <button class="primary" type="submit" id="eqBtn">Convidar</button>
      <label class="check"><input type="checkbox" id="eqAdmin"> Administrador (também pode convidar e remover pessoas)</label>
    </form>
    <div id="eqConvite" class="eq-conv" hidden>
      <span class="label" id="eqConvTit">Convite pronto. Envie para a pessoa:</span>
      <textarea id="eqTxt" readonly></textarea>
      <div class="eq-row"><button type="button" class="primary" id="eqCopy">Copiar convite</button><a class="btn" id="eqMail" href="#" target="_blank" rel="noopener">Abrir no e-mail</a><span class="note">A senha provisória só aparece agora; depois, só gerando outra.</span></div>
    </div>
    <div class="field"><span class="label">Quem tem acesso</span>
      <div class="eq-wrap"><table class="eq-table"><thead><tr><th>E-mail</th><th>Situação</th><th>Último acesso</th><th></th></tr></thead><tbody id="eqList"><tr><td colspan="4">Carregando…</td></tr></tbody></table></div>
    </div>
    <p class="gate-msg" id="eqMsg" role="status"></p>
  </div>
</div></dialog>
<script src="https://cdn.jsdelivr.net/npm/@supabase/supabase-js@2.50.0/dist/umd/supabase.min.js"></script>
<script>
(function(){
const SUPABASE_URL=__URL__, SUPABASE_KEY=__KEY__;
const SITE_URL=location.origin+location.pathname;
const CACHE_KEY='aditivos-cache-v1';
const $g=id=>document.getElementById(id);
const views=['fLogin','fNova','fNegado'];
function view(v,sub){views.forEach(x=>$g(x).hidden=x!==v);if(sub)$g('gateSub').textContent=sub;msg('')}
function msg(t,ok){const m=$g('gMsg');m.textContent=t||'';m.className='gate-msg'+(ok?' ok':'')}
if(SUPABASE_URL.startsWith('__')||!window.supabase){$g('gateSub').textContent=!window.supabase?'Não foi possível carregar o sistema de login. Verifique a internet e recarregue.':'Site em configuração. Volte em breve.';return}
const sb=supabase.createClient(SUPABASE_URL,SUPABASE_KEY,{auth:{persistSession:true,autoRefreshToken:true,detectSessionInUrl:true}});
let started=false, checking=false, recovering=false;

/* ---------- Adaptador: mesma API do armazenamento do Claude, gravando no Supabase ---------- */
const E=(code,message)=>({code,message});
const deep=(a,b)=>{const o={...(a||{})};for(const[k,v]of Object.entries(b||{})){o[k]=(v&&typeof v==='object'&&!Array.isArray(v)&&o[k]&&typeof o[k]==='object'&&!Array.isArray(o[k]))?deep(o[k],v):v}return o};
const meta={fromCache:false,hasPendingWrites:false};
const sdoc=(id,d)=>({id,exists:d!==undefined,data:()=>d,metadata:meta});
const cache={}, subs={}, loading={}, chans={};
const emit=t=>(subs[t]||new Set()).forEach(f=>{try{f()}catch(e){console.error(e)}});
function load(t){return loading[t]||(loading[t]=sb.from(t).select('id,data').then(({data,error})=>{if(error){loading[t]=null;throw E('unavailable',error.message)}cache[t]=new Map(data.map(r=>[r.id,r.data]));live(t);return cache[t]}))}
function live(t){
  if(chans[t])return;
  chans[t]=sb.channel('rt-'+t).on('postgres_changes',{event:'*',schema:'public',table:t},p=>{const m=cache[t];if(!m)return;if(p.eventType==='DELETE')m.delete(p.old.id);else m.set(p.new.id,p.new.data);emit(t)}).subscribe();
  setInterval(()=>{if(document.hidden)return;sb.from(t).select('id,data').then(({data,error})=>{if(!error){cache[t]=new Map(data.map(r=>[r.id,r.data]));emit(t)}})},60000);
}
function listen(t,deliver,onErr){
  const f=()=>deliver(cache[t]);(subs[t]||(subs[t]=new Set())).add(f);
  load(t).then(()=>f()).catch(e=>onErr&&onErr(e));
  return()=>subs[t].delete(f);
}
async function put(t,id,data){
  const {error}=await sb.from(t).upsert({id,data,updated_at:new Date().toISOString()});
  if(error)throw E(/row-level|permission/i.test(error.message)?'invalid_argument':'unavailable',error.message);
  if(cache[t]){cache[t].set(id,data);emit(t)}
}
function docRef(t,id){return{id,path:t+'/'+id,
  get:async()=>{const {data,error}=await sb.from(t).select('data').eq('id',id).maybeSingle();if(error)throw E('unavailable',error.message);return sdoc(id,data?data.data:undefined)},
  set:d=>put(t,id,JSON.parse(JSON.stringify(d))),
  update:async d=>{const {data,error}=await sb.from(t).select('data').eq('id',id).maybeSingle();if(error)throw E('unavailable',error.message);if(!data)throw E('invalid_argument','documento não existe');return put(t,id,deep(data.data,JSON.parse(JSON.stringify(d))))},
  delete:async()=>{const {error}=await sb.from(t).delete().eq('id',id);if(error)throw E('unavailable',error.message);if(cache[t]){cache[t].delete(id);emit(t)}},
  onSnapshot:(next,onErr)=>listen(t,m=>next(sdoc(id,m.get(id))),onErr)}}
function colRef(t){return{path:t,
  doc:id=>docRef(t,id||Array.from(crypto.getRandomValues(new Uint8Array(15)),b=>'abcdefghijklmnopqrstuvwxyz0123456789'[b%36]).join('')),
  add:async d=>{const r=colRef(t).doc();await r.set(d);return r},
  get:async()=>{const m=await load(t);const docs=[...m].map(([id,d])=>sdoc(id,d));return{docs,size:docs.length,empty:!docs.length,metadata:meta,docChanges:()=>[]}},
  onSnapshot:(next,onErr)=>listen(t,m=>{const docs=[...m].map(([id,d])=>sdoc(id,d));next({docs,size:docs.length,empty:!docs.length,metadata:meta,docChanges:()=>[]})},onErr)}}
const db={doc:p=>{const s=p.split('/');return docRef(s[0],s[1])},collection:p=>colRef(p)};
const downloads={save:async({filename,data})=>{const u=URL.createObjectURL(data);const a=document.createElement('a');a.href=u;a.download=filename;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),5000)}};

/* ---------- Equipe (só administradores) ---------- */
let eqEu='', eqArm=null;
function eqMsg(t,ok){const m=$g('eqMsg');m.textContent=t||'';m.className='gate-msg'+(ok?' ok':'')}
async function eqCall(body){
  const {data,error}=await sb.functions.invoke('equipe',{body});
  if(error){let m=error.message||'erro';try{const j=await error.context.json();if(j&&j.erro)m=j.erro}catch(_){}
    if(/failed to send|fetch|not found|404/i.test(m))m='A função “equipe” ainda não está publicada no Supabase (veja o passo a passo).';throw new Error(m)}
  if(data&&data.erro)throw new Error(data.erro);return data;
}
const fmtDH=s=>s?new Date(s).toLocaleString('pt-BR',{day:'2-digit',month:'2-digit',year:'2-digit',hour:'2-digit',minute:'2-digit'}):'nunca';
const escH=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
async function eqLoad(){
  try{const r=await eqCall({acao:'listar'});eqEu=r.eu;
    $g('eqList').innerHTML=r.lista.map(p=>{
      const sit=!p.conta?'Sem conta criada':!p.autorizado?'Conta sem liberação':p.primeiroAcessoPendente?'Aguardando primeiro acesso':'Ativo';
      const me=p.email===eqEu;
      return`<tr><td>${escH(p.email)}${p.admin?'<span class="tag">Admin</span>':''}${me?' <span class="muted">(você)</span>':''}</td><td>${sit}</td><td>${fmtDH(p.ultimoAcesso)}</td>
        <td class="acts">${!p.conta||!p.autorizado?`<button type="button" data-eq="convidar" data-email="${escH(p.email)}">Liberar acesso</button>`:`<button type="button" data-eq="nova_senha" data-email="${escH(p.email)}">Nova senha</button>`}
        ${p.conta&&!me?`<button type="button" data-eq="admin" data-valor="${!p.admin}" data-email="${escH(p.email)}">${p.admin?'Tirar admin':'Tornar admin'}</button>`:''}
        ${me?'':`<button type="button" class="danger" data-eq="remover" data-email="${escH(p.email)}">Remover</button>`}</td></tr>`}).join('')||'<tr><td colspan="4">Ninguém ainda.</td></tr>';
  }catch(e){$g('eqList').innerHTML='<tr><td colspan="4"></td></tr>';eqMsg(e.message)}
}
function eqConvite(email,senha,novo){
  const txt=(novo?'Olá! Você recebeu acesso ao painel de Aditivos de Contrato.':'Olá! Sua senha do painel de Aditivos de Contrato foi redefinida.')+'\n\nEndereço: '+SITE_URL+'\nE-mail: '+email+'\nSenha provisória: '+senha+'\n\nNo primeiro acesso o site vai pedir para você criar a sua própria senha.';
  $g('eqConvTit').textContent=(novo?'Convite pronto para ':'Nova senha de ')+email+'. Envie para a pessoa:';
  $g('eqTxt').value=txt;$g('eqConvite').hidden=false;
  $g('eqMail').href='mailto:'+encodeURIComponent(email)+'?subject='+encodeURIComponent('Acesso ao painel de Aditivos de Contrato')+'&body='+encodeURIComponent(txt);
}
function setupEquipe(){
  const box=document.querySelector('.top-actions');if(!box||$g('btnEquipe'))return;
  const b=document.createElement('button');b.type='button';b.id='btnEquipe';b.textContent='Equipe';box.prepend(b);
  b.onclick=()=>{eqMsg('');$g('eqConvite').hidden=true;$g('eqDlg').showModal();eqLoad()};
  $g('eqClose').onclick=()=>$g('eqDlg').close();
  $g('eqForm').addEventListener('submit',async e=>{e.preventDefault();const bt=$g('eqBtn');bt.disabled=true;eqMsg('');
    try{const em=$g('eqEmail').value.trim().toLowerCase();const r=await eqCall({acao:'convidar',email:em,admin:$g('eqAdmin').checked});eqConvite(r.email,r.senha,true);$g('eqEmail').value='';$g('eqAdmin').checked=false;eqMsg('Acesso criado.',true);eqLoad()}
    catch(err){eqMsg(err.message)}finally{bt.disabled=false}});
  $g('eqCopy').onclick=async()=>{const t=$g('eqTxt');try{await navigator.clipboard.writeText(t.value);eqMsg('Convite copiado. Cole no Outlook ou no Teams.',true)}catch(_){t.select();try{document.execCommand('copy');eqMsg('Convite copiado.',true)}catch(__){eqMsg('Selecione o texto e copie com Ctrl+C.')}}};
  $g('eqList').addEventListener('click',async e=>{
    const t=e.target.closest('[data-eq]');if(!t)return;const acao=t.dataset.eq, email=t.dataset.email;
    if(acao==='remover'&&eqArm!==t){eqArm=t;t.textContent='Confirmar remoção';setTimeout(()=>{if(eqArm===t){eqArm=null;t.textContent='Remover'}},4000);return}
    eqArm=null;t.disabled=true;eqMsg('');
    try{const r=await eqCall({acao,email,valor:t.dataset.valor==='true'});
      if(r.senha)eqConvite(r.email,r.senha,acao==='convidar');
      eqMsg(acao==='remover'?'Acesso removido.':acao==='admin'?'Permissão atualizada.':'Pronto.',true);eqLoad()}
    catch(err){eqMsg(err.message);t.disabled=false}});
}

/* ---------- Login ---------- */
async function sair(){try{localStorage.removeItem(CACHE_KEY)}catch(e){}await sb.auth.signOut();location.replace(SITE_URL)}
function startApp(email){
  if(started)return;started=true;
  window.claude={use:async n=>n==='db'?db:n==='downloads'?downloads:null};
  const s=document.createElement('script');s.textContent=$g('appCode').textContent;document.body.appendChild(s);
  const box=document.querySelector('.top-actions');
  if(box){const c=document.createElement('span');c.className='who-chip';c.innerHTML='<span></span><button type="button" class="ghost">Sair</button>';c.firstChild.textContent=email;c.lastChild.onclick=sair;box.prepend(c)}
  $g('gate').hidden=true;
  sb.auth.getUser().then(({data})=>{if(data&&data.user&&data.user.app_metadata&&data.user.app_metadata.admin===true)setupEquipe()});
}
async function check(session){
  if(checking||started)return;checking=true;
  try{
    if(recovering||session.user.user_metadata?.trocar_senha){view('fNova','Primeiro acesso: troque a senha provisória.');return}
    const {data,error}=await sb.from('autorizados').select('email').limit(1);
    if(error){view('fLogin');msg('Não foi possível verificar seu acesso: '+error.message);return}
    if(!data.length){view('fNegado','Acesso não liberado.');return}
    startApp(session.user.email);
  }finally{checking=false}
}
sb.auth.onAuthStateChange((ev,session)=>{
  if(ev==='PASSWORD_RECOVERY'){recovering=true;view('fNova','Defina uma nova senha.');return}
  if(ev==='SIGNED_IN'&&session)setTimeout(()=>check(session),0);
  if(ev==='SIGNED_OUT'&&started)location.replace(SITE_URL);
});
sb.auth.getSession().then(({data:{session}})=>{if(session)check(session);else if(!recovering)view('fLogin')});

$g('fLogin').addEventListener('submit',async e=>{
  e.preventDefault();const b=$g('gBtn');b.disabled=true;msg('');
  const {error}=await sb.auth.signInWithPassword({email:$g('gEmail').value.trim(),password:$g('gPass').value});
  b.disabled=false;
  if(error)msg(/invalid login/i.test(error.message)?'E-mail ou senha incorretos.':/rate|too many/i.test(error.message)?'Muitas tentativas. Espere alguns minutos.':'Não foi possível entrar: '+error.message);
});
$g('gForgot').addEventListener('click',async()=>{
  const em=$g('gEmail').value.trim();if(!em){msg('Digite seu e-mail acima e clique de novo em “Esqueci minha senha”.');$g('gEmail').focus();return}
  const {error}=await sb.auth.resetPasswordForEmail(em,{redirectTo:SITE_URL});
  msg(error?(/rate/i.test(error.message)?'Limite de e-mails atingido. Tente em 1 hora ou peça uma senha provisória ao responsável.':'Não foi possível enviar: '+error.message):'Se o e-mail estiver cadastrado, você vai receber um link para criar uma nova senha.',!error);
});
$g('fNova').addEventListener('submit',async e=>{
  e.preventDefault();const p1=$g('gNova1').value,p2=$g('gNova2').value;
  if(p1.length<8){msg('A senha precisa ter pelo menos 8 caracteres.');return}
  if(p1!==p2){msg('As duas senhas não conferem.');return}
  const {data,error}=await sb.auth.updateUser({password:p1,data:{trocar_senha:false}});
  if(error){msg('Não foi possível salvar a senha: '+error.message);return}
  recovering=false;msg('Senha salva.',true);const {data:{session}}=await sb.auth.getSession();if(session)check(session);
});
$g('gSair2').addEventListener('click',sair);
})();
</script>
'''.replace('__URL__', json.dumps(URL)).replace('__KEY__', json.dumps(KEY))

out = HEAD + page + GATE + '</body></html>\n'
if cfg.get('standby'):
    # Modo de espera: publica só um aviso, sem login e sem acesso ao banco.
    out = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>Em pausa</title>
<style>:root{color-scheme:light dark}body{margin:0;min-height:100vh;display:grid;place-items:center;font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;background:#eef1f4;color:#16202a;padding:16px}
@media (prefers-color-scheme:dark){body{background:#0e1318;color:#e4eaf0}}main{max-width:420px;text-align:center}h1{font-size:1.3rem;margin:0 0 8px}p{margin:0;opacity:.75}</style></head>
<body><main><h1>Página em pausa</h1><p>Este endereço não está em uso no momento.</p></main></body></html>
"""
os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)
open(os.path.join(ROOT, 'docs', 'index.html'), 'w', encoding='utf-8').write(out)
open(os.path.join(ROOT, 'docs', '.nojekyll'), 'w').close()
print('docs/index.html gerado', len(out), 'bytes', '(config pendente)' if URL.startswith('__') else '')
