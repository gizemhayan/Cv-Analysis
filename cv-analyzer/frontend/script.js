// script.js — sade & düzeltmeli

const $ = s => document.querySelector(s);
const API = window.location.origin;

const $file = $('#cvFile'), $strict = $('#strictMode'), $btn = $('#uploadBtn');
const $alert = $('#alert'), $preview = $('#profilePreview'), $full = $('#fullText');
const $toggle = $('#toggleFullBtn'), $grid = $('#sectionsGrid'), $gaps = $('#gapsList');

function ok(m){ $alert.className='alert ok'; $alert.textContent=m; $alert.classList.remove('hidden'); }
function err(m){ $alert.className='alert err'; $alert.textContent='Hata: '+m; $alert.classList.remove('hidden'); }
function clear(){ $alert.className='alert hidden'; $alert.textContent=''; }
const esc = (s='') => String(s).replace(/[&<>"']/g,m=>({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;' }[m]));

let TEXT_FULL = "";

/* ---------- Metinden akıllı özetler ---------- */
const RE_ANY_HEAD = /^\s*(summary|profile|about me|objective|ozet|özet|hakkimda|profil|skills|technical skills|tech stack|yetenekler|beceriler|teknik|education|egitim|eğitim|university|universite|faculty|fakulte|experience|work experience|employment|deneyim|is deneyimi|çalışma|calisma|projects?|projeler?|certifications?|sertifikalar?|contact|iletisim|iletişim)\s*:?\s*$/im;
function block(text, alias){ 
  const m = alias.exec(text||""); if(!m) return "";
  const start = m.index + m[0].length; const tail = text.slice(start);
  const n = RE_ANY_HEAD.exec(tail); const end = n ? start + n.index : text.length;
  return text.slice(start, end).trim();
}
const TECH = /(python|javascript|typescript|react|node\.?js|express|spring|html|css|sass|tailwind|sql|mysql|postgres|mongodb|docker|kubernetes|linux|git(hub)?|flask|django|fastapi|rest|api|aws|gcp|azure|redux|vite|webpack|nlp)/i;

function skillsFromText(t){
  const b = block(t, /^\s*(skills|technical skills|tech stack|yetenekler|beceriler|teknik)\s*:?\s*$/im);
  if(!b) return "";
  const raw = b.split(/\r?\n|,|•|·|\//).map(s=>s.trim()).filter(Boolean);
  const seen = new Set(), out=[];
  for(const x of raw){ 
    if(TECH.test(x) && x.length<40){ const k=x.toLowerCase(); if(!seen.has(k)){ seen.add(k); out.push(x); } }
    if(out.length>=24) break;
  }
  return out.join(" · ");
}
function projectsFromText(t){
  const urls = [...(t||"").matchAll(/https?:\/\/\S+/g)].map(m=>m[0]).filter(u=>/github\.com|gitlab\.com/i.test(u));
  if(urls.length) return urls.slice(0,3).join(" | ");
  const b = block(t, /^\s*(projects?|projeler?)\s*:?\s*$/im);
  if(!b) return "";
  return b.split(/\r?\n/).map(s=>s.trim()).filter(Boolean).slice(0,6).join("\n");
}

/* ---------- Yükleme ---------- */
$btn.addEventListener('click', async () => {
  clear();
  if(!$file.files[0]) return err('Dosya seçilmedi.');

  const fd = new FormData();
  fd.append('cvFile', $file.files[0]);
  if ($strict.checked) fd.append('strict','1');

  try{
    $btn.disabled = true; $btn.textContent = 'Yükleniyor…';
    const r = await fetch(`${API}/upload`, { method:'POST', body: fd });
    if(!r.ok) throw new Error(`${r.status} ${r.statusText}`);
    const resp = await r.json();

    const a = resp.analysis || {};
    TEXT_FULL = a.text_full || "";

    // profil & full
    $preview.textContent = a.profile_preview || '—';
    $full.textContent = TEXT_FULL;
    $toggle.disabled = !TEXT_FULL;

    // --- BÖLÜMLERİ RENDER ET (DÜZELTİLMİŞ) ---
const sections = a.sections || {};
const sugg = a.suggestions || {};
$grid.innerHTML = '';

const titles = {
  summary:'Özet / Summary', skills:'Beceriler / Skills', education:'Eğitim / Education',
  experience:'Deneyim / Experience', projects:'Projeler / Projects',
  certifications:'Sertifikalar / Certifications', contact:'İletişim / Contact'
};

['summary','skills','education','experience','projects','certifications','contact'].forEach(k=>{
  const s = sections[k] || {};
  // snippet; yoksa skills/projects için metinden tahmin et
  let snip = s.detail?.snippet || "";
  if(!snip && k==='skills')   snip = skillsFromText(TEXT_FULL);
  if(!snip && k==='projects') snip = projectsFromText(TEXT_FULL);

  const div = document.createElement('div');
  div.className = 'box';

  // DİKKAT: boolean'ı yazdırmıyoruz (false görünmesin)
  const badge = `<span class="badge ${s.present?'ok':'miss'}">${s.present?'Var':'Eksik'}</span>`;
  const content = snip
    ? esc(snip).replace(/\n/g,'<br>')
    : (!s.present ? 'Bulunamadı — bu bölümü eklemen önerilir.' : '');

  // öneriler (sadece eksikse göster)
  const tips = !s.present && Array.isArray(sugg[k]) && sugg[k].length
    ? `<ul class="mini-sugg">${sugg[k].map(t=>`<li>${esc(t)}</li>`).join('')}</ul>`
    : '';

  div.innerHTML = `
    <h3>${titles[k]} ${badge}</h3>
    <div class="meta">${content}</div>
    ${tips}
  `;
  $grid.appendChild(div);
});

    // boşluklar
    $gaps.innerHTML = '';
    const gaps = a.gaps || [];
    if(!gaps.length){
      const li=document.createElement('li'); li.textContent='Boşluk bulunamadı.'; $gaps.appendChild(li);
    } else {
      gaps.forEach(g=>{
        const li=document.createElement('li');
        li.innerHTML = `<span class="pill">${g.months} ay</span> ${esc(g.from)} → ${esc(g.to)}`;
        $gaps.appendChild(li);
      });
    }

    ok('Analiz tamam.');
  }catch(e){ err(e.message || e); }
  finally{ $btn.disabled = false; $btn.textContent = 'Yükle'; }
});

/* ---------- Önizleme toggle ---------- */
$toggle.addEventListener('click', ()=>{
  const hidden = $full.classList.toggle('hidden');
  $preview.classList.toggle('hidden', !hidden);
  $toggle.textContent = hidden ? 'Tamamını göster' : 'Önizlemeyi göster';
});
/* =========================
   AUTH + Yüklemelerim (dinamik)
   ========================= */

// ---- Küçük yardımcılar ----
const API_ORIGIN = window.location.origin;
async function apiGET(url){
  const r = await fetch(url, { credentials: 'include' });
  if(!r.ok) throw new Error(`${r.status} ${r.statusText}`);
  return r.json();
}
async function apiPOST(url, data){
  const r = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'include',
    body: JSON.stringify(data || {})
  });
  const json = await r.json().catch(()=> ({}));
  if(!r.ok) throw new Error(json.error || `${r.status} ${r.statusText}`);
  return json;
}

// ---- Üstte küçük bir auth bar ve modal oluştur ----
(function mountAuthUI(){
  const container = document.querySelector('.container');

  // auth bar
  const bar = document.createElement('div');
  bar.id = 'authBar';
  bar.className = 'auth-bar';
  bar.innerHTML = `
    <div class="auth-left"></div>
    <div class="auth-right">
      <span id="authUser" class="muted hidden"></span>
      <button id="openAuthBtn" class="btn-sm">Giriş / Kayıt</button>
      <button id="myUploadsBtn" class="btn-sm hidden">Yüklemelerim</button>
      <button id="logoutBtn" class="btn-sm danger hidden">Çıkış</button>
    </div>`;
  container.prepend(bar);

  // modal
  const modal = document.createElement('div');
  modal.id = 'authModal';
  modal.className = 'auth-modal hidden';
  modal.innerHTML = `
    <div class="auth-dialog">
      <div class="auth-tabs">
        <button data-tab="login" class="tab active">Giriş Yap</button>
        <button data-tab="register" class="tab">Kayıt Ol</button>
        <button id="authClose" class="x">✕</button>
      </div>

      <form id="loginForm" class="form-grid" data-tab="login">
        <label><span>E-posta</span><input type="email" id="loginEmail" required /></label>
        <label><span>Şifre</span><input type="password" id="loginPassword" required minlength="4" /></label>
        <button class="btn primary" type="submit">Giriş Yap</button>
      </form>

      <form id="registerForm" class="form-grid hidden" data-tab="register">
        <label><span>Ad (opsiyonel)</span><input type="text" id="regName" /></label>
        <label><span>E-posta</span><input type="email" id="regEmail" required /></label>
        <label><span>Şifre</span><input type="password" id="regPassword" required minlength="4" /></label>
        <button class="btn primary" type="submit">Kayıt Ol</button>
      </form>
    </div>`;
  document.body.appendChild(modal);

  // Yüklemelerim paneli (dinamik section)
  const uploadsSec = document.createElement('section');
  uploadsSec.id = 'myUploadsSec';
  uploadsSec.className = 'card hidden';
  uploadsSec.innerHTML = `
    <div class="card-head">
      <h2>Yüklemelerim</h2>
      <button id="refreshUploads" class="btn-sm">Yenile</button>
    </div>
    <div id="uploadsList" class="uploads-list"></div>`;
  container.appendChild(uploadsSec);

  // ---- Events ----
  const openBtn = document.getElementById('openAuthBtn');
  const logoutBtn = document.getElementById('logoutBtn');
  const myUploadsBtn = document.getElementById('myUploadsBtn');
  const authUser = document.getElementById('authUser');
  const authClose = document.getElementById('authClose');
  const tabs = modal.querySelectorAll('.auth-tabs .tab');
  const loginForm = document.getElementById('loginForm');
  const registerForm = document.getElementById('registerForm');
  const uploadsList = document.getElementById('uploadsList');
  const refreshUploads = document.getElementById('refreshUploads');

  function showModal(show=true){ modal.classList.toggle('hidden', !show); }
  function setTab(name){
    tabs.forEach(t=>t.classList.toggle('active', t.dataset.tab===name));
    loginForm.classList.toggle('hidden', name!=='login');
    registerForm.classList.toggle('hidden', name!=='register');
  }

  tabs.forEach(t => t.addEventListener('click', ()=> setTab(t.dataset.tab)));
  openBtn.addEventListener('click', ()=> showModal(true));
  authClose.addEventListener('click', ()=> showModal(false));

  logoutBtn.addEventListener('click', async ()=>{
    try { await apiPOST(`${API_ORIGIN}/auth/logout`); } catch{}
    state.user = null; renderAuth();
  });

  loginForm.addEventListener('submit', async (e)=>{
    e.preventDefault();
    try{
      await apiPOST(`${API_ORIGIN}/auth/login`, {
        email: document.getElementById('loginEmail').value.trim(),
        password: document.getElementById('loginPassword').value
      });
      const me = await apiGET(`${API_ORIGIN}/auth/me`);
      state.user = me.user || null;
      showModal(false);
      renderAuth();
    }catch(err){ err && alert('Giriş hatası: ' + err.message); }
  });

  registerForm.addEventListener('submit', async (e)=>{
    e.preventDefault();
    try{
      await apiPOST(`${API_ORIGIN}/auth/register`, {
        name: document.getElementById('regName').value.trim(),
        email: document.getElementById('regEmail').value.trim(),
        password: document.getElementById('regPassword').value
      });
      const me = await apiGET(`${API_ORIGIN}/auth/me`);
      state.user = me.user || null;
      showModal(false);
      renderAuth();
    }catch(err){ err && alert('Kayıt hatası: ' + err.message); }
  });

  myUploadsBtn.addEventListener('click', async ()=>{
    await loadUploads();
    uploadsSec.classList.remove('hidden');
    // Bölüm Denetimi kartından sonra görünsün diye zaten en sona ekledik
    window.scrollTo({ top: uploadsSec.offsetTop - 12, behavior: 'smooth' });
  });
  refreshUploads.addEventListener('click', loadUploads);

  async function loadUploads(){
    uploadsList.innerHTML = '<div class="muted">Yükleniyor…</div>';
    try{
      const data = await apiGET(`${API_ORIGIN}/uploads`);
      if(!data.items || !data.items.length){
        uploadsList.innerHTML = '<div class="muted">Henüz kayıt yok.</div>';
        return;
      }
      uploadsList.innerHTML = data.items.map(it => `
        <div class="upload-row">
          <div class="name">${esc(it.filename)}</div>
          <div class="meta">${(it.size/1024).toFixed(1)} KB • ${esc(it.created_at)}</div>
        </div>
      `).join('');
    }catch(e){
      uploadsList.innerHTML = `<div class="muted">Liste alınamadı: ${esc(e.message||e)}</div>`;
    }
  }

  // ---- State & render ----
  const state = { user: null };

  async function bootstrap(){
    try{
      const me = await apiGET(`${API_ORIGIN}/auth/me`);
      state.user = me.user || null;
    }catch{}
    renderAuth();
  }

  function renderAuth(){
    const logged = !!state.user;
    authUser.textContent = logged
      ? `${state.user.name ? state.user.name+' • ' : ''}${state.user.email}`
      : '';
    authUser.classList.toggle('hidden', !logged);
    myUploadsBtn.classList.toggle('hidden', !logged);
    logoutBtn.classList.toggle('hidden', !logged);
    openBtn.classList.toggle('hidden', logged);

    // Yüklemelerim bölümü sadece girişliyken gösterilsin
    document.getElementById('myUploadsSec')
      .classList.toggle('hidden', !logged);
  }

  bootstrap();
})();
