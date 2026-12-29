
(function(){
  if(document.getElementById('sachelkoPcAutoRemember')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoPcAutoRemember';
  document.body.appendChild(mk);

  async function restoreOrSavePcSession(){
    const tok = localStorage.getItem('sachelko_tok') || '';
    const sid = localStorage.getItem('sachelko_my_steamid') || '';
    const nick = localStorage.getItem('sachelko_voice_nick') || '';

    if(tok){
      // ????????? ??????? ?????? ?? ??, ????? ??? ????????? ??????? .exe ??? ???????????? ????
      fetch('/api/pc_remember_session', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({token: tok, steamid: sid, nick: nick})
      }).catch(()=>{});
      return;
    }

    // ???? localStorage ?????? ??? ????? ??????? .exe ? ??????????????? ?????? ? ??!
    try{
      const r = await fetch('/api/pc_remember_session');
      const j = await r.json();
      if(j && j.ok && j.session && j.session.token){
        localStorage.setItem('sachelko_tok', j.session.token);
        if(j.session.steamid) localStorage.setItem('sachelko_my_steamid', j.session.steamid);
        if(j.session.nick) localStorage.setItem('sachelko_voice_nick', j.session.nick);
        const gate = document.getElementById('authGate');
        if(gate) gate.style.display = 'none';
        location.reload();
      }
    }catch(e){}
  }

  // ???? ???????????? ??? ????? "????? ?? ????????" ? ??????? ??????????? ?????? ?? ??
  document.addEventListener('click', (e)=>{
    const btn = e.target && e.target.closest('button');
    if(btn && (btn.textContent || '').includes('\u0412\u044b\u0439\u0442\u0438 \u0438\u0437 \u0430\u043a\u043a\u0430\u0443\u043d\u0442\u0430')){
      fetch('/api/pc_remember_session', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({clear: true})
      }).catch(()=>{});
    }
  }, true);

  restoreOrSavePcSession();
})();


(function(){
  if(document.getElementById('sachelkoRustyAlertModal')) return;

  const overlay = document.createElement('div');
  overlay.id = 'sachelkoRustyAlertModal';
  overlay.style.cssText = 'display:none;position:fixed;inset:0;z-index:999999;background:rgba(6,4,3,0.78);backdrop-filter:blur(4px);align-items:center;justify-content:center;padding:16px;animation:fadeIn .15s ease';
  overlay.innerHTML =
    '<div style="width:100%;max-width:410px;background:linear-gradient(180deg,#17110e 0%,#0d0907 100%);border:1px solid rgba(232,93,42,0.55);border-radius:14px;box-shadow:0 20px 50px rgba(0,0,0,0.85),0 0 24px rgba(232,93,42,0.18);overflow:hidden;font-family:inherit">' +
      '<div style="display:flex;align-items:center;justify-content:space-between;padding:12px 16px;background:rgba(232,93,42,0.12);border-bottom:1px solid rgba(232,93,42,0.28)">' +
        '<div style="display:flex;align-items:center;gap:8px;font-weight:900;font-size:13px;letter-spacing:.5px;color:#ff9e7d">\u26a0\ufe0f SACHELKO RUST HUD</div>' +
        '<button type="button" id="rustyAlertCloseX" style="background:none;border:none;color:#b59d92;font-size:16px;cursor:pointer;padding:0 4px">\u2715</button>' +
      '</div>' +
      '<div id="rustyAlertMsg" style="padding:18px 16px;color:#f4e4dc;font-size:13.5px;line-height:1.45;word-break:break-word"></div>' +
      '<div style="padding:10px 16px 14px;display:flex;justify-content:flex-end">' +
        '<button type="button" id="rustyAlertOkBtn" class="btn btn-on" style="min-width:96px;font-weight:800;letter-spacing:.4px">OK</button>' +
      '</div>' +
    '</div>';

  const attachModal = ()=>{
    if(!document.body) return setTimeout(attachModal, 50);
    document.body.appendChild(overlay);
    const closeFn = ()=>{ overlay.style.display = 'none'; };
    document.getElementById('rustyAlertOkBtn').onclick = closeFn;
    document.getElementById('rustyAlertCloseX').onclick = closeFn;
    overlay.onclick = (e)=>{ if(e.target === overlay) closeFn(); };
    document.addEventListener('keydown', (e)=>{
      if(overlay.style.display === 'flex' && (e.key === 'Escape' || e.key === 'Enter')){
        e.preventDefault(); closeFn();
      }
    });
  };
  attachModal();

  window.alert = function(msg){
    if(!document.getElementById('sachelkoRustyAlertModal')) attachModal();
    const box = document.getElementById('rustyAlertMsg');
    if(box) box.textContent = String(msg || '');
    overlay.style.display = 'flex';
    try{ if(typeof window.playUiClickSfx === 'function') window.playUiClickSfx(true); }catch(e){}
    setTimeout(()=>{ document.getElementById('rustyAlertOkBtn')?.focus(); }, 30);
  };
})();

(function(){
  const p = new URLSearchParams(location.search);
  if(p.get('auth_token')){
    localStorage.setItem('sachelko_tok', p.get('auth_token'));
    history.replaceState({}, '', '/');
  }
  const origFetch = window.fetch;
  window.fetch = function(url, opts){
    opts = opts || {};
    const tok = localStorage.getItem('sachelko_tok');
    if(tok){
      opts.headers = Object.assign({'X-Auth-Token': tok}, opts.headers || {});
    }
    return origFetch(url, opts);
  };
})();

function tab(id, el){
  for(const p of document.querySelectorAll('.page')) p.classList.remove('active');
  for(const b of document.querySelectorAll('nav button')) b.classList.remove('active');
  const pg = document.getElementById('p-'+id);
  if(pg) pg.classList.add('active');
  if(el) el.classList.add('active');
}

function goMapTab(){
  const btn = document.getElementById('navMapBtn');
  if(btn) btn.click();
}

let mapCache = null, mapLayers = {spawn: true, ore: true, hemp: false, grid: true};

function toggleLayer(k, el){
  mapLayers[k] = !mapLayers[k];
  el.classList.toggle('active', mapLayers[k]);
  drawTacMap();
}

async function uploadMapFile(file){
  if(!file) return;
  const st = document.getElementById('rmStatus');
  if(st) st.innerText = 'Сохранение карты для текущего сервера...';
  const reader = new FileReader();
  reader.onload = async () => {
    const r = await fetch('/api/upload_map', {
      method: 'POST',
      body: JSON.stringify({img: reader.result, size: (mapCache && mapCache.size) || 4200})
    });
    const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
    if(st) st.innerText = j.ok ? ('✅ ' + j.msg) : ('⚠️ ' + j.err);
    refreshTacMap();
  };
  reader.readAsDataURL(file);
}

window.addEventListener('paste', (e) => {
  const mapPage = document.getElementById('p-map');
  if(!mapPage || !mapPage.classList.contains('active')) return;
  const items = (e.clipboardData || {}).items || [];
  for(const it of items){
    if(it.type.indexOf('image') !== -1){
      uploadMapFile(it.getAsFile());
      break;
    }
  }
});

async function loadRustMapUrl(){
  const inp = document.getElementById('rmUrl');
  const u = inp ? inp.value : '';
  const st = document.getElementById('rmStatus');
  if(st) st.innerText = 'Загрузка карты с RustMaps...';
  const r = await fetch('/api/set_rustmap', {method:'POST', body:JSON.stringify({url:u})});
  const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
  if(st) st.innerText = j.ok ? ('✅ ' + j.msg) : ('⚠️ ' + j.err);
  refreshTacMap();
}

async function refreshTacMap(){
  const st = document.getElementById('rmStatus');
  if(st) st.innerText = 'Обновление радара и карты...';
  const r = await fetch('/api/map_data'); const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
  if(!j.ok){ if(st) st.innerText = '⚠️ ' + j.err; return; }
  mapCache = j.data;
  const ttl = document.getElementById('mapSrvTitle');
  if(ttl && mapCache.srv) ttl.innerText = '🗺️ ' + mapCache.srv.slice(0, 26);
  if(st) st.innerText = 'Слои (Heatmaps) — вставьте картинку Ctrl+V или 📁 Файл:';
  drawTacMap();
}

function gridToNorm(sq, msize){
  const m = String(sq || '').trim().toUpperCase().match(/^([A-Z]+)(\d+)$/);
  if(!m) return null;
  let col = 0;
  for(let i = 0; i < m[1].length; i++) col = col * 26 + (m[1].charCodeAt(i) - 64);
  col -= 1;
  const row = parseInt(m[2], 10), cells = msize / 146.3;
  return {nx: Math.min(0.97, Math.max(0.03, (col + 0.5) / cells)), ny: Math.min(0.97, Math.max(0.03, (row + 0.5) / cells))};
}

function drawTacMap(){
  if(!mapCache) return;
  const cv = document.getElementById('tacCanvas'), ctx = cv.getContext('2d');
  const img = new Image();
  img.onload = () => {
    ctx.clearRect(0, 0, 600, 600);
    ctx.drawImage(img, 0, 0, 600, 600);

    if(mapLayers.spawn || mapLayers.ore || mapLayers.hemp){
      const idata = ctx.getImageData(0, 0, 600, 600), d = idata.data;
      for(let i = 0; i < d.length; i += 4){
        const r = d[i], g = d[i+1], b = d[i+2];
        const isSand = (r > 170 && g > 150 && b > 95 && b < 165 && (r - b) > 30);
        const isSnowOrRock = (r > 185 && g > 185 && b > 190 && Math.abs(r - b) < 22) || (r > 130 && r < 175 && Math.abs(r - g) < 18 && (r - b) > 20);
        const isGrass = (g > r + 12 && g > b + 15 && g > 75 && g < 175);
        if(mapLayers.spawn && isSand){
          d[i] = Math.min(255, r * 0.4 + 20); d[i+1] = Math.min(255, g * 0.7 + 95); d[i+2] = 255;
        } else if(mapLayers.ore && isSnowOrRock){
          d[i] = Math.min(255, r * 0.65 + 100); d[i+1] = Math.floor(g * 0.4); d[i+2] = Math.min(255, b * 0.65 + 115);
        } else if(mapLayers.hemp && isGrass){
          d[i] = Math.floor(r * 0.5); d[i+1] = Math.min(255, g * 0.8 + 75); d[i+2] = Math.floor(b * 0.5);
        }
      }
      ctx.putImageData(idata, 0, 0);
    }

    const msize = mapCache.size || 4200;
    if(mapLayers.grid){
      const cells = Math.floor(msize / 146.3), step = 600 / cells;
      ctx.strokeStyle = 'rgba(255,255,255,0.22)'; ctx.lineWidth = 1;
      ctx.font = '10px monospace'; ctx.fillStyle = 'rgba(255,255,255,0.65)';
      for(let i = 0; i <= cells; i++){
        const p = i * step;
        ctx.beginPath(); ctx.moveTo(p, 0); ctx.lineTo(p, 600); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(0, p); ctx.lineTo(600, p); ctx.stroke();
        if(i < cells){
          const lbl = i < 26 ? String.fromCharCode(65 + i) : ('A' + String.fromCharCode(65 + i - 26));
          ctx.fillText(lbl + '0', p + 2, 10);
          if(i > 0) ctx.fillText('A' + i, 2, p + 10);
        }
      }
    }

    ctx.font = 'bold 12px sans-serif';
    for(const t of (mapCache.targets || [])){
      const pos = gridToNorm(t.sq, msize);
      if(!pos) continue;
      const x = pos.nx * 600, y = pos.ny * 600;
      ctx.fillStyle = '#ff9800'; ctx.beginPath(); ctx.arc(x, y, 7, 0, Math.PI*2); ctx.fill();
      ctx.strokeStyle = '#000'; ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = '#ffcc80'; ctx.fillText('🎯 ' + t.sq + ' ' + (t.owners || ''), x + 10, y + 4);
    }

    const gridStack = {};
    for(const m of (mapCache.team || [])){
      const cnt = gridStack[m.grid] || 0;
      gridStack[m.grid] = cnt + 1;
      const x = m.nx * 600, y = m.ny * 600 + cnt * 15;
      ctx.fillStyle = m.on ? '#00ff55' : '#9aa5b1';
      ctx.beginPath(); ctx.arc(x, y, 6, 0, Math.PI*2); ctx.fill(); ctx.strokeStyle = '#000'; ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = '#000'; ctx.fillText(m.name + ' [' + m.grid + ']', x + 10, y + 5);
      ctx.fillStyle = m.on ? '#ffffff' : '#cbd5e1'; ctx.fillText(m.name + ' [' + m.grid + ']', x + 9, y + 4);
    }

    for(const e of (mapCache.events || [])){
      const x = e.nx * 600, y = e.ny * 600;
      ctx.fillStyle = '#ff3b30';
      ctx.beginPath(); ctx.arc(x, y, 8, 0, Math.PI*2); ctx.fill(); ctx.strokeStyle = '#ffeb3b'; ctx.lineWidth = 2; ctx.stroke();
      ctx.fillStyle = '#ffeb3b'; ctx.fillText(e.type + ' [' + e.grid + ']', x + 11, y + 4);
    }
  };
  img.src = 'data:image/jpeg;base64,' + mapCache.img;
}

async function loadServersList(){
  try{
    const r = await fetch('/api/servers'); const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
    if(!j.ok) return;
    const sel = document.getElementById('srvSelect');
    if(!sel) return;
    sel.innerHTML = j.servers.map(s => '<option value="' + s.id + '"' + (s.id === j.active ? ' selected' : '') + '>' + s.name + '</option>').join('') || '<option value="">Нет привязанных серверов</option>';
    const cur = j.servers.find(s => s.id === j.active);
    if(cur && document.querySelector('header h1')) document.querySelector('header h1').innerText = '☢️ ' + cur.name.slice(0, 20);
  }catch(e){}
}

async function switchServer(sid){
  if(!sid) return;
  document.getElementById('srvBox').innerText = 'Переключение сервера...';
  await fetch('/api/servers', {method:'POST', body:JSON.stringify({act:'select', id:sid})});
  await loadServersList();
  loadServer();
  loadSmart();
  refreshTacMap();
}

async function deleteServer(){
  const sel = document.getElementById('srvSelect');
  if(!sel || !sel.value) return;
  await fetch('/api/servers', {method:'POST', body:JSON.stringify({act:'delete', id:sel.value})});
  await loadServersList();
  loadServer();
}

async function loadServer(){
  try{
    const r = await fetch('/api/server'); const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
    if(!j.ok){ document.getElementById('srvBox').innerText = 'Ошибка: ' + j.err; return; }
    const d = j.data;
    document.getElementById('topOnline').innerText = d.players + '/' + d.max;
    if(d.name && document.querySelector('header h1')) document.querySelector('header h1').innerText = '☢️ ' + d.name.slice(0, 20);
    let h = '<div class="row"><b>Онлайн:</b><span>' + d.players + ' / ' + d.max + ' (карта ' + d.size + ')</span></div>';
    for(const m of (d.members || [])) h += '<div class="row"><span>' + (m.online?'🟢 ':'⚫ ') + m.name + (m.alive?'':' 💀') + '</span><b>' + m.grid + '</b></div>';
    document.getElementById('srvBox').innerHTML = h;
    document.getElementById('evBox').innerHTML = (d.events && d.events.length) ? d.events.map(e => '<div class="row"><span>🚨 ' + e.type + '</span><b>' + e.grid + '</b></div>').join('') : 'Активных ивентов сейчас нет.';
  }catch(e){ document.getElementById('srvBox').innerText = 'Ошибка сети: ' + e; }
}
async function loadSmart(){
  try{
    const r = await fetch('/api/smart'); const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
    if(!j.ok){ document.getElementById('smartBox').innerText = 'Ошибка: ' + j.err; return; }
    const d = j.data;
    let h = d.switches.map(sw => '<div class="row"><span>' + sw.name + ' (' + (sw.state==='on'?'🟢 ВКЛ':'🔴 ВЫКЛ') + ')</span><div><button class="btn btn-sm btn-on" onclick="swSet(' + sw.id + ',true)">ВКЛ</button> <button class="btn btn-sm btn-off" onclick="swSet(' + sw.id + ',false)">ВЫКЛ</button></div></div>').join('');
    for(const tc of d.tcs) h += '<div class="row"><span>🏠 ' + tc + '</span></div>';
    const L = d.loot, totS = L.sulfur + L.sulfur_ore + L.gunpowder*2;
    h += '<div class="row"><b>Сера в ящиках:</b><span>' + totS + ' (' + Math.floor(totS/2200) + ' C4)</span></div>';
    h += '<div class="row"><b>Взрывчатка:</b><span>C4: ' + L.c4 + ' | Ракеты: ' + L.rocket + ' | Сачели: ' + L.satchel + '</span></div>';
    document.getElementById('smartBox').innerHTML = h || 'Устройства не привязаны.';
  }catch(e){}
}

async function addDevice(act){
  const id = document.getElementById('devId').value, name = document.getElementById('devName').value || 'Устройство';
  if(!id) return;
  await fetch('/api/smart', {method:'POST', body:JSON.stringify({act:act, id:id, name:name})});
  document.getElementById('devId').value = ''; document.getElementById('devName').value = '';
  loadSmart();
}

async function swSet(id, on){ await fetch('/api/switch', {method:'POST', body:JSON.stringify({id:id, on:on})}); loadSmart(); }

async function loadFarm(){
  try{
    const r = await fetch('/api/farm'); const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
    if(!j.ok) return;
    const t = j.tot;
    document.getElementById('farmTot').innerHTML = '<div class="row"><b>🏦 Общак:</b><span>🟡 ' + t.sulfur + ' серы (' + Math.floor(t.sulfur/2200) + ' C4) | 🟤 ' + t.scrap + ' скрапа</span></div>';
    document.getElementById('farmTop').innerHTML = j.users.map(u => '<div class="row"><b>' + u.name + '</b><span>🟡 ' + u.sulfur + ' | 🔩 ' + u.metal + ' | 🟤 ' + u.scrap + '</span></div>').join('');
  }catch(e){}
}

async function addFarm(){
  const nm = document.getElementById('fName').value || localStorage.getItem('rust_nick') || 'Игрок';
  localStorage.setItem('rust_nick', nm);
  await fetch('/api/farm', {method:'POST', body:JSON.stringify({act:'add', name:nm, sulfur:document.getElementById('fSul').value, metal:document.getElementById('fMet').value, hqm:document.getElementById('fHqm').value, scrap:document.getElementById('fScr').value})});
  ['fSul','fMet','fHqm','fScr'].forEach(id => document.getElementById(id).value = '');
  loadFarm();
}

let curGeneTrg = 'GGGYYY';
function setGeneTrg(t, el){ curGeneTrg = t; for(const b of document.querySelectorAll('#geneTrgRow .pill')) b.classList.remove('active'); el.classList.add('active'); }

async function calcGenes(){
  const r = await fetch('/api/genes', {method:'POST', body:JSON.stringify({seeds:document.getElementById('geneSeeds').value, target:curGeneTrg})});
  const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
  document.getElementById('geneOut').innerText = j.msg;
  const gBox = document.getElementById('geneGrid'); gBox.innerHTML = '';
  const step = (j.steps && j.steps.length) ? j.steps[j.steps.length - 1] : null;
  if(step && step.grid) step.grid.forEach((cell, idx) => { const d = document.createElement('div'); d.className = 'pcell' + (idx===4?' center':''); d.innerText = cell ? (idx===4?'🎯 '+cell:cell) : 'Пусто'; gBox.appendChild(d); });
}

function calcTea(){
  const el = document.getElementById('teaCnt'), out = document.getElementById('teaOut');
  if(!el || !out) return;
  const n = Math.max(1, parseInt(el.value || '1'));
  out.innerHTML =
    '<div class="row"><span>⛏️ Рудный (+50%):</span><b>' + (32*n) + ' Желтых + ' + (32*n) + ' Синих</b></div>' +
    '<div class="row"><span>🟤 Скрап (+100%):</span><b>' + (32*n) + ' Желтых + ' + (32*n) + ' Белых</b></div>' +
    '<div class="row"><span>❤️ Макс. ХП (+20%):</span><b>' + (48*n) + ' Красных + ' + (16*n) + ' Желтых</b></div>';
}

function calcElec(){
  const out = document.getElementById('elecOut');
  if(!out || !document.getElementById('elTur')) return;
  const nt = +document.getElementById('elTur').value||0, ns = +document.getElementById('elSam').value||0, nd = +document.getElementById('elDrs').value||0, nh = +document.getElementById('elHtr').value||0;
  const cnt = nt + ns + nd + nh, raw = nt*10 + ns*25 + nd*1 + nh*3, br = Math.max(0, cnt - 1), tot = raw + br;
  const bats = tot > 0 ? Math.max(1, Math.ceil(tot / 100)) : 0, winds = tot > 0 ? Math.max(1, Math.ceil((tot * 1.25) / 110)) : 0;
  out.innerHTML =
    '<div class="row"><span>⚡ Нагрузка (+разветв.):</span><b>' + tot + ' rWm</b></div>' +
    '<div class="row"><span>🔋 Бол. аккумуляторов:</span><b>' + bats + ' шт.</b></div>' +
    '<div class="row"><span>🌬️ Ветряков (с запасом):</span><b>' + winds + ' шт.</b></div>';
}

const COST = {c4:2200, rocket:1400, hv:200, inc:250, satchel:480, explo:25, bean:120, molotov:0};
const NAMES = {c4:'C4', rocket:'Ракеты', hv:'Скоростные', inc:'Зажиг. ракеты', satchel:'Сачели', explo:'Разрывные 5.56', bean:'Бобовки', molotov:'Молотовы'};
const R_DATA = {
  wood_door:['Деревянная дверь',{c4:1,rocket:1,hv:9,inc:1,satchel:2,explo:20,bean:6,molotov:2}],
  sheet_door:['Железная дверь',{c4:1,rocket:2,hv:11,satchel:4,explo:63,bean:18}],
  garage_door:['Гаражная дверь',{c4:2,rocket:3,hv:25,satchel:9,explo:150,bean:42}],
  armored_door:['МВК дверь',{c4:3,rocket:5,hv:42,satchel:15,explo:250,bean:69}],
  ladder_hatch:['Люк (Ladder Hatch)',{c4:1,rocket:2,hv:11,satchel:4,explo:63,bean:18}],
  wood_wall:['Деревянная стена',{c4:1,rocket:2,hv:9,inc:1,satchel:3,explo:50,bean:13,molotov:4}],
  stone_wall:['Каменная стена',{c4:2,rocket:4,hv:32,satchel:10,explo:185,bean:46}],
  metal_wall:['Железная стена',{c4:4,rocket:8,hv:67,satchel:23,explo:400,bean:112}],
  hqm_wall:['МВК стена',{c4:8,rocket:15,hv:134,satchel:46,explo:800,bean:223}],
  ext_stone:['Внешн. кам. стена',{c4:2,rocket:4,hv:32,satchel:10,explo:185,bean:46}],
  wood_bars:['Дерев. решетка',{c4:1,rocket:2,hv:9,inc:1,satchel:3,explo:50,bean:13,molotov:4}],
  metal_bars:['Железн. решетка',{c4:2,rocket:3,hv:24,satchel:12,explo:140,bean:39}],
  hqm_bars:['МВК решетка',{c4:2,rocket:4,hv:34,satchel:12,explo:200,bean:56}],
  prison_wall:['Тюремная решетка',{c4:2,rocket:3,hv:28,satchel:13,explo:173,bean:59}],
  chainlink:['Сетка рабица',{c4:1,rocket:1,hv:8,inc:1,satchel:3,explo:46,bean:15,molotov:4}],
  auto_turret:['Автотурель',{c4:1,rocket:4,hv:3,satchel:2,explo:112,bean:16}],
  sam_site:['ПВО (SAM Site)',{c4:1,rocket:4,hv:4,satchel:2,explo:112,bean:16}],
  shotgun_trap:['Гантрап',{c4:1,rocket:2,hv:1,satchel:1,explo:34,bean:7}],
  flame_turret:['Огнеметная турель',{c4:1,rocket:2,hv:1,satchel:2,explo:35,bean:12,molotov:2}],
  tc:['Шкаф (TC)',{c4:1,rocket:1,hv:3,inc:1,satchel:1,explo:15,bean:5,molotov:1}]
};
const R_ORDER = ['hqm_wall','metal_wall','armored_door','stone_wall','ext_stone','hqm_bars','garage_door','prison_wall','metal_bars','sheet_door','ladder_hatch','auto_turret','sam_site','wood_wall','wood_bars','chainlink','flame_turret','shotgun_trap','wood_door','tc'];
let raidBag = {}, raidCombo = true;

function toggleCombo(){
  raidCombo = !raidCombo;
  const b = document.getElementById('comboBtn');
  if(!b) return;
  b.innerText = raidCombo ? '⚡ Комбо: ВКЛ' : '📦 Комбо: ВЫКЛ';
  b.className = 'btn btn-sm ' + (raidCombo ? 'btn-on' : 'btn-off');
  calcFullRaid();
}

async function fillFromBoxes(){
  try{
    // 1. Сначала пробуем получить данные из привязанных Storage Monitor
    const r = await fetch('/api/smart');
    const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
    let sul = 0, c4 = 0, rk = 0, sat = 0;

    if(j.ok && j.monitors){
      for(const m of j.monitors){
        sul += Number(m.sulfur || 0);
        c4 += Number(m.c4 || 0);
        rk += Number(m.rockets || 0);
        sat += Number(m.satchels || 0);
      }
    }

    // 2. Если Storage Monitor'ы пусты или не привязаны — берём последний скан экрана (Alt+1) из /api/stash
    if(sul === 0 && c4 === 0 && rk === 0){
      const rs = await fetch('/api/stash');
      const js = await rs.json();
      if(js.ok && js.data){
        sul = Number(js.data.sulfur || 0);
        c4 = Number(js.data.c4 || 0);
        rk = Number(js.data.rockets || 0);
        sat = Number(js.data.satchels || 0);
      }
    }

    // 3. Подставляем найденные ресурсы в поля "Ваш арсенал (в наличии)"
    const setVal = (id, v) => { const el = document.getElementById(id); if(el) el.value = v; };
    setVal('haveSulfur', sul);
    setVal('haveC4', c4);
    setVal('haveRockets', rk);
    setVal('haveSatchels', sat);

    if(typeof calcRaidPlan === 'function') calcRaidPlan();
  }catch(e){}
}


function addRaidTrg(){ const s = document.getElementById('raidSel'); if(s){ raidBag[s.value] = (raidBag[s.value] || 0) + 1; calcFullRaid(); } }
function clearRaidTrg(){ raidBag = {}; calcFullRaid(); }

function calcFullRaid(){
  const stk = {};
  for(const k of Object.keys(COST)) stk[k] = Math.max(0, parseInt((document.getElementById('inv_'+k)||{}).value || '0'));
  const tKeys = Object.keys(raidBag);
  if(!tKeys.length){
    document.getElementById('raidList').innerText = 'Цели не выбраны.';
    document.getElementById('raidTotal').innerHTML = '';
    return;
  }
  document.getElementById('raidList').innerHTML = tKeys.map(k => '<div class="row"><span>' + R_DATA[k][0] + '</span><b>× ' + raidBag[k] + ' шт.</b></div>').join('');
  let ok = [], no = [], sul = 0;
  for(const k of R_ORDER){
    const c = raidBag[k] || 0;
    if(!c) continue;
    const [name, reqFull] = R_DATA[k];
    const order = Object.keys(COST).filter(e => reqFull[e]).sort((a,b) => reqFull[a]*COST[a] - reqFull[b]*COST[b]);
    let hpLeft = c, used = {};
    for(const e of order){
      if(hpLeft <= 1e-6) break;
      if(stk[e] <= 0) continue;
      const dmg = 1.0 / reqFull[e];
      if(!raidCombo){
        const cb = Math.min(Math.floor(hpLeft + 1e-6), Math.floor(stk[e] / reqFull[e]));
        if(cb > 0){ used[e] = (used[e]||0) + cb*reqFull[e]; stk[e] -= cb*reqFull[e]; hpLeft -= cb; }
      } else {
        const nc = Math.min(stk[e], Math.ceil(hpLeft / dmg - 1e-6));
        if((e === 'c4' || e === 'rocket') && hpLeft < 1.0 && nc * dmg > hpLeft + 0.05){
          const restDmg = order.filter(x => x !== e).reduce((acc, x) => acc + stk[x]*(1.0/reqFull[x]), 0);
          if(restDmg >= hpLeft - 1e-6) continue;
        }
        if(nc > 0){ used[e] = (used[e]||0) + nc; stk[e] -= nc; hpLeft = Math.max(0, hpLeft - nc*dmg); }
      }
    }
    const broken = Math.floor(c - hpLeft + 1e-6);
    if(Object.keys(used).length){
      const uTxt = Object.entries(used).map(([e,v]) => v + ' ' + NAMES[e]).join(', ');
            const rOk = mkEl('div', 'row'); rOk.style.color = '#7ee787';
      rOk.appendChild(mkEl('span', '', '✅ ' + name + ' (' + broken + '/' + c + ')'));
      rOk.appendChild(mkEl('b', '', uTxt));
      ok.push(rOk);
    }
    if(hpLeft > 1e-6){
      const be = order[0], nm = Math.ceil(hpLeft * reqFull[be] - 1e-6), cost = nm * COST[be];
      sul += cost;
      const rNo = mkEl('div', 'row'); rNo.style.color = '#ff785a';
      rNo.appendChild(mkEl('span', '', '❌ ' + name + ' (' + Math.ceil(hpLeft*100) + '%)'));
      rNo.appendChild(mkEl('b', '', '+' + nm + ' ' + NAMES[be] + ' (' + cost + ' серы)'));
      no.push(rNo);
    }
  }
  const box = document.getElementById('raidTotal');
  box.innerHTML = '';
  for(const el of ok) box.appendChild(el);
  for(const el of no) box.appendChild(el);
  const sum = mkEl('div');
  sum.style.cssText = 'margin-top:8px;font-weight:700';
  if(!no.length){
    const lft = Object.entries(stk).filter(([,v]) => v > 0).map(([k,v]) => NAMES[k] + ': ' + v).join(', ');
    sum.style.color = '#7ee787';
    sum.textContent = '🎉 ВСЕГО ХВАТАЕТ НА РЕЙД!' + (lft ? ' Останется: ' + lft : '');
  } else {
    sum.style.color = '#ff785a';
    sum.textContent = '🟡 Дофармить серы: ' + sul.toLocaleString();
  }
  box.appendChild(sum);
}

function calcCraft(){
  const c4 = +document.getElementById('crfC4').value||0, rk = +document.getElementById('crfRk').value||0;
  const st = +document.getElementById('crfSt').value||0, ex = +document.getElementById('crfEx').value||0;
  const hv = +document.getElementById('crfHv').value||0, out = document.getElementById('craftOut');
  if(!out) return;
  if(!c4 && !rk && !st && !ex && !hv){ out.innerText = 'Введите количество взрывчатки для расчета ресурсов.'; return; }
  const sul = c4*2200 + rk*1400 + st*480 + ex*25 + hv*200, ch = c4*3000 + rk*1950 + st*720 + ex*30 + hv*300;
  const met = c4*200 + rk*100 + st*80 + ex*5, pip = rk*2 + hv*1, tech = c4*2, lgf = c4*60 + rk*30, cloth = c4*5 + st*10, rope = st*1;
  out.innerHTML = '';
  const rows = [
    ['🟡 Сера / ⚫ Уголь:', sul.toLocaleString() + ' / ' + ch.toLocaleString()],
    ['🔩 Металл / 🧪 Трубы:', met.toLocaleString() + ' / ' + pip + ' шт.'],
    ['💻 Микросхемы / 🛢️ ТНК:', tech + ' шт. / ' + lgf],
    ['🧶 Ткань / 🪢 Веревки:', cloth + ' / ' + rope + ' шт.']
  ];
  for(const [k, v] of rows){ const r = mkEl('div', 'row'); r.appendChild(mkEl('span', '', k)); r.appendChild(mkEl('b', '', v)); out.appendChild(r); }
}

function calcRec(){
  const tc = +document.getElementById('recTech').value||0, cc = +document.getElementById('recCctv').value||0;
  const pp = +document.getElementById('recPipe').value||0, sp = +document.getElementById('recSpr').value||0;
  const gr = +document.getElementById('recGear').value||0, out = document.getElementById('recOut');
  if(!out) return;
  if(!tc && !cc && !pp && !sp && !gr){ out.innerText = 'Введите компоненты на переработку.'; return; }
  const sc = tc*20 + cc*40 + pp*5 + sp*10 + gr*10, hq = tc*2 + cc*2 + pp*1 + sp*1;
  out.innerHTML = '';
  const rows = [
    ['🏭 Обычный (РТ):', sc.toLocaleString() + ' скрапа и ' + hq + ' МВК'],
    ['🛡️ Сейв-зона (-20%):', Math.floor(sc*0.8).toLocaleString() + ' скрапа и ' + Math.floor(hq*0.8) + ' МВК']
  ];
  for(const [k, v] of rows){ const r = mkEl('div', 'row'); r.appendChild(mkEl('span', '', k)); r.appendChild(mkEl('b', '', v)); out.appendChild(r); }
}

const ECO_DB = {stone_wall:'🛠️ 1 Бур (4 заправки, ~1.5 мин) или 7 Ледорубов / 7 Жел. кирок',metal_wall:'🛠️ 1 Бур (12 заправок, ~5 мин) или 30 Ледорубов',hqm_wall:'🛠️ 1 Бур (24 заправки, ~10 мин) или 59 Ледорубов',wood_wall:'🛠️ 1 Бур (~30 сек) или 1 Меч / 2 Жел. топора',tc:'🛠️ 1 Бур (~12 сек) или 1 Меч / 3 Кувалды'};
function calcEco(){ const s = document.getElementById('ecoSel'), o = document.getElementById('ecoOut'); if(s && o) o.innerText = ECO_DB[s.value]; }

function mkEl(tag, cls, txt){
  const el = document.createElement(tag);
  if(cls) el.className = cls;
  if(txt !== undefined) el.textContent = txt;
  return el;
}

async function calcPrice(){
  const r = await fetch('/api/price?q=' + encodeURIComponent(document.getElementById('priceQ').value));
  const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
  const out = document.getElementById('priceOut');
  out.innerHTML = '';
  if(!j.ok){ out.textContent = j.msg; return; }
  out.appendChild(mkEl('b', '', j.name + ' (онлайн ' + j.players + ')'));
  out.appendChild(mkEl('div', '', '💰 Цена: ' + j.scrap + ' скрапа или ' + j.sulfur + ' серы'));
}

const CCTV_DB = {
  oil:'Большая вышка (Пейджер 4768):\nOILRIG2DOCK, OILRIG2HELI, OILRIG2EXHAUST, OILRIG2L1..L6D\n\nМалая вышка (Пейджер 4765):\nOILRIG1DOCK, OILRIG1HELI, OILRIG1L1..L4',
  cargo:'Карго: CARGODECK, CARGOBRIDGE, CARGOSTERN, CARGOHOLD1, CARGOHOLD2\nПаром: FERRYDOCK, FERRYLOGISTICS, FERRYPARKING',
  mil:'Космодром: LAUNCHCOBALT, LAUNCHHELIPAD\nАэропорт: AIRFIELDHELIPAD\nТуннели: MILTUNNEL1..4',
  labs:'Подводные лабы: AUXPOWER1..4, BRIG1..4, CANTINA1..4, LAB1..4\nШахта: SILOEXIT1, SILOEXIT2, SILOMISSILE, SILOSHIPPING, SILOTOWER',
  town:'Город: COMPOUNDSTREET, COMPOUNDMUSIC, COMPOUNDCRUDE, COMPOUNDCHILL\nБандиты: CASINO, TOWNWEAPONS | Сфера: DOME1, DOMETOP',
  binds:'bind q forward;sprint\nbind z attack;duck\nbind f2 consoletoggle;combatlog\nbind x craft.add -2072273936 1 (шприц)\ngc.buffer 2048\nphysics.steps 60'
};
function showCctv(){ const s = document.getElementById('cctvSel'), o = document.getElementById('cctvOut'); if(s && o) o.innerText = CCTV_DB[s.value] || ''; }

async function loadIntel(){
  const r = await fetch('/api/intel'); const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
  const out = document.getElementById('intelOut');
  out.innerHTML = '';
  for(const e of (j.enemies || [])){
    const row = mkEl('div', 'row');
    row.appendChild(mkEl('b', '', e.name || e.sid));
    row.appendChild(mkEl('span', '', e.status || '⏳'));
    out.appendChild(row);
  }
  for(const t of (j.targets || [])){
    const row = mkEl('div', 'row');
    row.appendChild(mkEl('span', '', '📍 ' + t.sq + ' — ' + t.owners));
    row.appendChild(mkEl('b', '', t.cost));
    out.appendChild(row);
  }
  if(!out.children.length) out.textContent = 'Список целей и врагов пуст.';
}

async function addTarget(){
  await fetch('/api/intel', {method:'POST', body:JSON.stringify({act:'add_target', sq:document.getElementById('trgSq').value, owners:document.getElementById('trgOwn').value, cost:document.getElementById('trgCost').value})});
  ['trgSq','trgOwn','trgCost'].forEach(id => document.getElementById(id).value = ''); loadIntel();
}

async function addEnemy(){
  await fetch('/api/intel', {method:'POST', body:JSON.stringify({act:'add_enemy', sid:document.getElementById('enSid').value, tag:document.getElementById('enTag').value})});
  document.getElementById('enSid').value = ''; document.getElementById('enTag').value = ''; loadIntel();
}

async function checkEnemies(){ document.getElementById('intelOut').innerText = 'Проверка Steam...'; await fetch('/api/intel', {method:'POST', body:JSON.stringify({act:'check'})}); loadIntel(); }

async function searchItems(){
  const r = await fetch('/api/items?q=' + encodeURIComponent(document.getElementById('itemQ').value)); const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
  const out = document.getElementById('itemsOut');
  out.innerHTML = '';
  for(const it of j.items){
    const box = mkEl('div');
    box.style.cssText = 'padding:8px 0;border-bottom:1px solid #2b343b';
    box.appendChild(mkEl('b', '', it.name + ' '));
    box.appendChild(mkEl('span', 'badge', it.cat));
    box.appendChild(mkEl('div', 'muted', it.desc));
    const cr = mkEl('div', '', '🔨 ' + it.craft);
    cr.style.cssText = 'color:#7ee787;font-size:12px';
    box.appendChild(cr);
    out.appendChild(box);
  }
  if(!out.children.length) out.textContent = 'Не найдено.';
}

async function askAi(){
  document.getElementById('aiOut').innerText = 'Думаю...';
  const r = await fetch('/api/ai', {method:'POST', body:JSON.stringify({q:document.getElementById('aiQ').value})}); const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
  document.getElementById('aiOut').innerText = j.ans;
}
async function loadMute(){
  try{
    const r = await fetch('/api/mute'); const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
    const b = document.getElementById('muteBtn');
    if(!b || !j.ok) return;
    b.innerText = j.muted ? '🔇 Мут: ВКЛ' : '🔊 Пинги: ВКЛ';
    b.className = 'btn ' + (j.muted ? 'btn-on' : 'btn-off');
  }catch(e){}
}

async function toggleMute(){
  await fetch('/api/mute', {method:'POST'});
  loadMute();
}
async function loadWebGenes(){
  try{
    const r = await fetch('/api/genes/scanned'); const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
    const box = document.getElementById('genesBox');
    const ta = document.getElementById('geneSeeds');
    if(!j.ok || !j.data) return;
    const cl = j.data.clones || [];
    if(!cl.length){
      if(box) box.innerHTML = 'База пуста. Откройте клон в игре и нажмите <b>Alt+2</b>.';
      return;
    }
    const best = j.data.best_child || '—';
    const par = (j.data.parents || []).join(' + ');
    if(box){
      box.innerHTML =
        '<div class="row"><span>Отсканировано клонов:</span><b>' + cl.length + ' шт.</b></div>' +
        '<div class="row"><span>Список в базе:</span><b>' + cl.join(', ') + '</b></div>' +
        '<div class="row" style="color:#4ade80"><span>Лучший итог скрещивания:</span><b>' + best + '</b></div>' +
        (j.data.parents && j.data.parents.length > 1
          ? '<div class="row"><span>Кого скрестить:</span><b>' + par + '</b></div>'
          : '');
    }
    if(ta && !ta.value.trim()){
      ta.value = cl.join(', ');
      if(typeof calcGenes === 'function') calcGenes();
    }
  }catch(e){}
}

async function resetWebGenes(){
  await fetch('/api/genes/reset', {method:'POST'});
  const ta = document.getElementById('geneSeeds');
  if(ta) ta.value = '';
  const out = document.getElementById('geneOut');
  if(out) out.innerText = '';
  const grid = document.getElementById('geneGrid');
  if(grid) grid.innerHTML = '';
  loadWebGenes();
}

document.addEventListener('DOMContentLoaded', () => {
  if(typeof loadServersList === 'function') loadServersList();
  if(typeof loadServer === 'function') loadServer();
  if(typeof loadSmart === 'function') loadSmart();
  if(typeof loadFarm === 'function') loadFarm();
  if(typeof loadIntel === 'function') loadIntel();
  if(typeof loadMute === 'function') loadMute();
  if(typeof loadWebGenes === 'function'){
    loadWebGenes();
    setInterval(loadWebGenes, 4000);
  }
});

(function initEmbers(){
  const c = document.getElementById('emberCanvas');
  if(!c) return;
  const ctx = c.getContext('2d');
  let w, h, pts = [];
  const resize = () => { w = c.width = window.innerWidth; h = c.height = window.innerHeight; };
  window.addEventListener('resize', resize); resize();
  for(let i = 0; i < 38; i++){
    pts.push({
      x: Math.random() * w,
      y: Math.random() * h,
      r: 1 + Math.random() * 2.2,
      vx: -0.3 + Math.random() * 0.6,
      vy: -0.5 - Math.random() * 1.1,
      a: 0.3 + Math.random() * 0.7
    });
  }
  function loop(){
    ctx.clearRect(0, 0, w, h);
    for(const p of pts){
      p.x += p.vx + Math.sin(p.y * 0.02) * 0.25;
      p.y += p.vy;
      if(p.y < -10){ p.y = h + 10; p.x = Math.random() * w; }
      ctx.fillStyle = `rgba(255, ${100 + Math.floor(p.a * 80)}, 45, ${p.a})`;
      ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2); ctx.fill();
    }
    requestAnimationFrame(loop);
  }
  loop();
})();
let deferredInstallPrompt = null;
window.addEventListener('beforeinstallprompt', (e) => {
  e.preventDefault();
  deferredInstallPrompt = e;
  const sub = document.querySelector('.fp-hero-sub');
  if(sub) sub.innerHTML = '📲 <b>Нажмите сюда, чтобы установить приложение на телефон!</b>';
  const hero = document.querySelector('.fp-hero');
  if(hero){
    hero.style.cursor = 'pointer';
    hero.onclick = async () => {
      if(!deferredInstallPrompt) return;
      deferredInstallPrompt.prompt();
      await deferredInstallPrompt.userChoice;
      deferredInstallPrompt = null;
    };
  }
});


async function checkAuth(){
  try{
    const p = new URLSearchParams(location.search);
    if(p.get('owner_sid')){
      const s = document.getElementById('loginSid');
      const e = document.getElementById('authErr');
      if(s) s.value = p.get('owner_sid');
      if(e){ e.style.color = '#a3e635'; e.innerText = 'Steam \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043d! \u0412\u0432\u0435\u0434\u0438\u0442\u0435 PIN \u0432\u043b\u0430\u0434\u0435\u043b\u044c\u0446\u0430:'; }
    }
    const r = await fetch('/api/me');
    const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
    const gate = document.getElementById('authGate');
    const bar = document.getElementById('userBar');
    if(!j.logged_in){
      if(gate) gate.style.display = 'block';
      if(bar) bar.style.display = 'none';
      return false;
    }
    if(gate) gate.style.display = 'none';
    if(bar){
      bar.style.display = 'flex';
      document.getElementById('userLabel').innerText = j.name + ' (' + j.uid + ')';
    }
    return true;
  }catch(e){ return true; }
}
async function loginWithPin(){
  const sid = document.getElementById('loginSid').value;
  const pin = document.getElementById('loginPin').value;
  const err = document.getElementById('authErr');
  err.style.color = '#fbbf24';
  err.innerText = '\u0412\u0445\u043e\u0434...';
  const r = await fetch('/api/auth/pin', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({sid, pin})});
  const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
  if(j.ok){
    if(j.token) localStorage.setItem('sachelko_tok', j.token);
    location.href = '/';
  } else {
    err.style.color = '#ff5252';
    err.innerText = j.err || '\u041e\u0448\u0438\u0431\u043a\u0430 \u0432\u0445\u043e\u0434\u0430';
  }
}
async function logoutUser(){
  await fetch('/api/auth/logout', {method:'POST'});
  localStorage.removeItem('sachelko_tok');
  location.href = '/';
}
async function saveManualPair(){
  const ip = document.getElementById('pairIp').value;
  const port = document.getElementById('pairPort').value;
  const playerToken = document.getElementById('pairToken').value;
  const out = document.getElementById('pairOut');
  out.innerText = '\u0421\u043e\u0445\u0440\u0430\u043d\u0435\u043d\u0438\u0435...';
  const r = await fetch('/api/rustplus/pair_manual', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({ip, port, playerToken, data: playerToken})});
  const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
  out.innerText = j.ok ? ('\u2705 ' + j.msg) : ('\u26a0\ufe0f ' + j.err);
  if(j.ok && typeof loadServers === 'function') loadServers();
}
window.addEventListener('DOMContentLoaded', checkAuth);

function downloadPairScript(){
  if(window.pywebview && window.pywebview.api){
    const out = document.getElementById('pairOut');
    if(out) out.innerText = '\u23f3 \u041e\u0442\u043a\u0440\u044b\u0432\u0430\u0435\u043c \u043e\u043a\u043d\u043e \u043f\u0440\u0438\u0432\u044f\u0437\u043a\u0438 Rust+ \u043d\u0430 \u041f\u041a...';
    window.pywebview.api.pair_rustplus();
    return;
  }
  const t = localStorage.getItem('sachelko_tok') || '';
  location.href = '/api/pair_script?auth_token=' + encodeURIComponent(t);
}
function updPcPairBtn(){
  if(window.pywebview){
    const b = document.querySelector('#pairCard button');
    if(b) b.innerHTML = '\u{1F517} \u041f\u0420\u0418\u0412\u042f\u0417\u0410\u0422\u042c \u041c\u041e\u0419 RUST+ (\u0412 1 \u041a\u041b\u0418\u041a)'; const sub=document.querySelector('#pairCard .muted'); if(sub) sub.innerHTML='\u041d\u0430\u0436\u043c\u0438\u0442\u0435 \u043a\u043d\u043e\u043f\u043a\u0443 \u043d\u0438\u0436\u0435 \u0438 \u0432 \u0438\u0433\u0440\u0435 \u043d\u0430\u0436\u043c\u0438\u0442\u0435 <b>Esc \u2192 Rust+ \u2192 \u041f\u0440\u0438\u0432\u044f\u0437\u0430\u0442\u044c</b>:';
  }
}
window.addEventListener('pywebviewready', updPcPairBtn);
setTimeout(updPcPairBtn, 400);


(function(){
  if(document.getElementById('sachelkoRustStatsUI')) return;
  const mark = document.createElement('div');
  mark.id = 'sachelkoRustStatsUI';
  document.body.appendChild(mark);

  const st = document.createElement('style');
  st.textContent = `
    .rs-panel{margin-top:14px;background:#111319;border:1px solid #262b38;border-top:2px solid #ff5722;border-radius:12px;padding:16px;color:#f3f4f6;font-family:'Segoe UI',sans-serif}
    .rs-head{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:14px;padding-bottom:12px;border-bottom:1px solid #1e222d}
    .rs-user{display:flex;align-items:center;gap:12px}
    .rs-ava{width:48px;height:48px;border-radius:10px;border:1px solid #ff5722;object-fit:cover;background:#1a1e29}
    .rs-badge{display:inline-block;padding:3px 9px;border-radius:6px;font-size:11px;font-weight:800;letter-spacing:.5px;background:rgba(255,87,34,.16);color:#ff8a65;border:1px solid rgba(255,87,34,.4)}
    .rs-ban-ok{background:rgba(34,197,94,.14);color:#4ade80;border:1px solid rgba(34,197,94,.35)}
    .rs-ban-bad{background:rgba(239,68,68,.18);color:#f87171;border:1px solid rgba(239,68,68,.45)}
    .rs-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:10px;margin-bottom:12px}
    .rs-metric{background:#161922;border:1px solid #232836;border-radius:10px;padding:11px 12px}
    .rs-val{font-size:20px;font-weight:800;color:#ffffff;line-height:1.2}
    .rs-lbl{font-size:11px;color:#9ca3af;margin-top:3px;text-transform:uppercase;letter-spacing:.4px}
    .rs-bar-wrap{background:#161922;border:1px solid #232836;border-radius:10px;padding:10px 12px}
    .rs-bar-bg{height:7px;background:#0b0d12;border-radius:99px;overflow:hidden;margin-top:6px}
    .rs-bar-fill{height:100%;background:linear-gradient(90deg,#e64a19,#ff7043)}
    .rs-btn-mini{margin-left:6px;padding:4px 9px;border-radius:7px;border:1px solid #ff5722;background:rgba(255,87,34,.15);color:#ff8a65;font-size:11px;font-weight:700;cursor:pointer}
    .rs-btn-mini:hover{background:#ff5722;color:#fff}
  `;
  document.head.appendChild(st);

  window.openRustStatsProfile = async function(sid){
    let box = document.getElementById('rustStatsCardBox');
    if(!box){
      const trkBox = document.getElementById('trkListBox') || document.body;
      box = document.createElement('div');
      box.id = 'rustStatsCardBox';
      trkBox.parentElement.appendChild(box);
    }
    box.innerHTML = '<div class="rs-panel" style="text-align:center;color:#9ca3af">\u23f3 \u0417\u0430\u0433\u0440\u0443\u0436\u0430\u0435\u043c \u0434\u043e\u0441\u044c\u0435 RustStats...</div>';
    try{
      const tok = localStorage.getItem('sachelko_tok') || ''; const r = await fetch('/api/ruststats/' + encodeURIComponent(sid), {headers: tok ? {'X-Auth-Token': tok} : {}});
      const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
      if(!j.ok){ box.innerHTML = '<div class="rs-panel" style="color:#f87171">' + (j.err || 'Error') + '</div>'; return; }
      const d = j.stats;
      const banTotal = (d.vac_bans || 0) + (d.game_bans || 0);
      const banHtml = banTotal > 0
        ? '<span class="rs-badge rs-ban-bad">\u26a0 VAC/GAME BANS: ' + banTotal + ' (' + d.days_since_ban + ' \u0434\u043d. \u043d\u0430\u0437\u0430\u0434)</span>'
        : '<span class="rs-badge rs-ban-ok">\u2705 \u0411\u0410\u041d\u041e\u0412 \u041d\u0415\u0422</span>';
      const srvHtml = d.current_server
        ? '<div style="font-size:12px;color:#38bdf8;margin-top:4px;background:#161b26;padding:6px 10px;border-radius:7px;border:1px solid #26354d">' + d.current_server + '</div>'
        : '<div style="font-size:11px;color:#9ca3af;margin-top:3px">\ud83c\udfae \u0421\u0435\u0440\u0432\u0435\u0440 \u0441\u043a\u0440\u044b\u0442 \u043d\u0430\u0441\u0442\u0440\u043e\u0439\u043a\u0430\u043c\u0438 Steam / Streamer Mode</div>';
      const archNote = d.from_archive ? '<div style="font-size:11px;color:#fbbf24;margin-top:4px">\ud83d\udcc2 \u041f\u0440\u043e\u0444\u0438\u043b\u044c \u0441\u043a\u0440\u044b\u0442 \u2014 \u043f\u043e\u043a\u0430\u0437\u0430\u043d \u0441\u043d\u0438\u043c\u043e\u043a \u0438\u0437 \u0430\u0440\u0445\u0438\u0432\u0430 (' + d.updated_at + ')</div>' : '';
      const privNote = (d.private && !d.from_archive) ? '<div style="font-size:12px;color:#f87171;margin-bottom:10px">\ud83d\udd12 \u0418\u0433\u0440\u043e\u0432\u0430\u044f \u0441\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 Steam \u0441\u043a\u0440\u044b\u0442\u0430 \u0438\u0433\u0440\u043e\u043a\u043e\u043c.</div>' : '';
      const pct = Math.min(100, Math.round(((d.ach_done || 0) / Math.max(1, d.ach_total || 102)) * 100));

      box.innerHTML =
        '<div class="rs-panel">' +
          '<div class="rs-head">' +
            '<div class="rs-user">' +
              '<img class="rs-ava" src="' + (d.avatar || '') + '" onerror="this.style.display=\'none\'">' +
              '<div>' +
                '<div style="font-size:16px;font-weight:800;color:#fff">' + d.name + '</div>' +
                '<div style="font-size:12px;color:#9ca3af">' + d.sid + ' \u2022 ' + d.status + '</div>' +
                srvHtml + archNote +
              '</div>' +
            '</div>' +
            '<div style="display:flex;gap:6px;flex-wrap:wrap">' +
              '<span class="rs-badge">\ud83c\udfaf ' + d.playstyle + '</span>' + banHtml +
            '</div>' +
          '</div>' +
          privNote +
          '<div class="rs-grid">' +
            '<div class="rs-metric"><div class="rs-val" style="color:#ff7043">' + d.kd + '</div><div class="rs-lbl">K/D Ratio</div></div>' +
            '<div class="rs-metric"><div class="rs-val">' + d.hs_rate + '%</div><div class="rs-lbl">Headshot Rate</div></div>' +
            '<div class="rs-metric"><div class="rs-val">' + (d.kills||0).toLocaleString() + '</div><div class="rs-lbl">\u0423\u0431\u0438\u0439\u0441\u0442\u0432 PvP</div></div>' +
            '<div class="rs-metric"><div class="rs-val">' + (d.hours||0).toLocaleString() + ' \u0447</div><div class="rs-lbl">\u0412\u0441\u0435\u0433\u043e \u0432 Rust</div></div>' +
            '<div class="rs-metric"><div class="rs-val">' + d.accuracy + '%</div><div class="rs-lbl">\u0422\u043e\u0447\u043d\u043e\u0441\u0442\u044c</div></div>' +
            '<div class="rs-metric"><div class="rs-val">' + (d.rockets||0).toLocaleString() + '</div><div class="rs-lbl">\u0420\u0430\u043a\u0435\u0442 \u0432\u044b\u043f\u0443\u0449\u0435\u043d\u043e</div></div>' +
          '</div>' +
          '<div class="rs-bar-wrap">' +
            '<div style="display:flex;justify-content:space-between;font-size:12px">' +
              '<span>\ud83c\udfc6 \u0414\u043e\u0441\u0442\u0438\u0436\u0435\u043d\u0438\u044f Rust: <b>' + d.ach_done + ' \u0438\u0437 ' + d.ach_total + '</b> (' + pct + '%)</span>' +
              '<span style="color:#9ca3af">\u0421\u043d\u0438\u043c\u043e\u043a: ' + d.updated_at + '</span>' +
            '</div>' +
            '<div class="rs-bar-bg"><div class="rs-bar-fill" style="width:' + pct + '%"></div></div>' +
          '</div>' +
        '</div>';
    }catch(e){ box.innerHTML = '<div class="rs-panel" style="color:#f87171">JS ERR: ' + String(e) + '</div>'; }
  };

  setInterval(()=>{
    document.querySelectorAll('div, li, tr').forEach(row=>{
      if(row.children.length > 6 || row.querySelector('.rs-btn-mini')) return;
      const m = (row.innerText || '').match(/\b(7656119\d{10})\b/);
      if(m && (row.innerHTML.includes('delTracker') || row.innerHTML.includes('remove') || row.className.includes('trk'))){
        const btn = document.createElement('button');
        btn.type = 'button'; btn.className = 'rs-btn-mini';
        btn.innerText = '\ud83d\udcca \u0414\u041e\u0421\u042c\u0415';
        btn.onclick = (e)=>{ e.stopPropagation(); window.openRustStatsProfile(m[1]); };
        row.appendChild(btn);
      }
    });
  }, 1000);
})();




(function(){
  if(document.getElementById('sachelkoTrackerBinder')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoTrackerBinder';
  document.body.appendChild(mk);

  window._trkPlayers = [];
  window._trkActiveGroup = 'ALL';

  function authHdr(){
    const t = localStorage.getItem('sachelko_tok') || '';
    return t ? {'Content-Type':'application/json', 'X-Auth-Token': t} : {'Content-Type':'application/json'};
  }

  window.renderTrackerList = function(){
    const listEl = document.getElementById('trkListBox');
    const sumEl = document.getElementById('trkSummary');
    const tabsEl = document.getElementById('trkGroupTabs');
    const q = ((document.getElementById('trkSearch') || {}).value || '').toLowerCase().trim();
    if(!listEl) return;

    const all = window._trkPlayers || [];
    const onlineCnt = all.filter(p => (p.status||'').toLowerCase().includes('\u0432 \u0441\u0435\u0442\u0438') || (p.status||'').toLowerCase().includes('rust') || (p.status||'').toLowerCase().includes('online')).length;
    if(sumEl) sumEl.innerHTML = `\u0412\u0441\u0435\u0433\u043e \u0432 \u0442\u0440\u0435\u043a\u0435\u0440\u0435: <b>${all.length}</b> \u2022 \u0421\u0435\u0439\u0447\u0430\u0441 \u0432 \u0441\u0435\u0442\u0438: <b style="color:#4ade80">${onlineCnt}</b>`;

    if(tabsEl){
      const grps = ['ALL', ...Array.from(new Set(all.map(p => p.group || '\u041e\u0431\u0449\u0430\u044f')))];
      tabsEl.innerHTML = grps.map(g => {
        const active = window._trkActiveGroup === g;
        const label = g === 'ALL' ? `\u0412\u0441\u0435 (${all.length})` : g;
        return `<button type="button" onclick="window._trkActiveGroup='${g.replace(/'/g,"\\'")}'; renderTrackerList()" style="padding:4px 10px;border-radius:6px;font-size:11px;font-weight:700;cursor:pointer;border:1px solid ${active?'#ff5722':'#2a2f3d'};background:${active?'rgba(255,87,34,.2)':'#161922'};color:${active?'#ff8a65':'#9ca3af'}">${label}</button>`;
      }).join('');
    }

    const filtered = all.filter(p => {
      if(window._trkActiveGroup !== 'ALL' && (p.group || '\u041e\u0431\u0449\u0430\u044f') !== window._trkActiveGroup) return false;
      if(q && !(`${p.name} ${p.sid} ${p.tag} ${p.group}`.toLowerCase().includes(q))) return false;
      return true;
    });

    if(filtered.length === 0){
      listEl.innerHTML = '<div style="color:#9ca3af;font-size:12px;padding:12px;text-align:center">\u0421\u043f\u0438\u0441\u043e\u043a \u043f\u0443\u0441\u0442 \u2014 \u0432\u0432\u0435\u0434\u0438\u0442\u0435 SteamID64 \u0438\u043b\u0438 \u0441\u0441\u044b\u043b\u043a\u0443 \u0432\u044b\u0448\u0435</div>';
      return;
    }

    listEl.innerHTML = filtered.map(p => {
      const isOn = (p.status||'').toLowerCase().includes('\u0432 \u0441\u0435\u0442\u0438') || (p.status||'').toLowerCase().includes('rust');
      const stCol = isOn ? '#4ade80' : '#9ca3af';
      const tagBadge = p.tag ? `<span style="background:#232836;color:#fbbf24;padding:1px 6px;border-radius:4px;font-size:10px;margin-left:5px">${p.tag}</span>` : '';
      return `
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;background:#141720;border:1px solid #242938;border-radius:9px;padding:8px 10px">
          <div style="display:flex;align-items:center;gap:9px;min-width:0">
            <img src="${p.avatar||''}" style="width:34px;height:34px;border-radius:7px;object-fit:cover;background:#1e222d" onerror="this.style.display='none'">
            <div style="overflow:hidden">
              <div style="font-size:13px;font-weight:700;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${p.name||p.sid}${tagBadge}</div>
              <div style="font-size:11px;color:${stCol}">${p.status||'\u041e\u0444\u043b\u0430\u0439\u043d'} <span style="color:#6b7280">\u2022 ${p.group||'\u041e\u0431\u0449\u0430\u044f'}</span></div>
            </div>
          </div>
          <div style="display:flex;align-items:center;gap:5px;flex-shrink:0">
            <button type="button" class="rs-btn-mini" onclick="window.openRustStatsProfile('${p.sid}')">\ud83d\udcca \u0414\u041e\u0421\u042c\u0415</button>
            <button type="button" onclick="window.delTrackerPlayer('${p.sid}')" style="background:#26181a;border:1px solid #5c262c;color:#f87171;border-radius:6px;padding:4px 8px;font-size:11px;cursor:pointer">\u2715</button>
          </div>
        </div>
      `;
    }).join('');
  };

  window.trkCheckGroup = async function(){
    const sumEl = document.getElementById('trkSummary');
    if(sumEl) sumEl.innerText = '\u23f3 \u041e\u0431\u043d\u043e\u0432\u043b\u044f\u0435\u043c \u0441\u0442\u0430\u0442\u0443\u0441\u044b Steam...';
    try{
      const r = await fetch('/api/tracker', {headers: authHdr()});
      const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
      if(j.ok){
        window._trkPlayers = j.players || [];
        renderTrackerList();
      }
    }catch(e){}
  };

  window.trkAddEnemy = async function(){
    const sidInp = document.getElementById('trkSid');
    const grpInp = document.getElementById('trkGroup');
    const tagInp = document.getElementById('trkTag');
    const q = (sidInp ? sidInp.value : '').trim();
    if(!q){ alert('\u0412\u0432\u0435\u0434\u0438\u0442\u0435 SteamID64 \u0438\u043b\u0438 \u0441\u0441\u044b\u043b\u043a\u0443 \u043d\u0430 \u043f\u0440\u043e\u0444\u0438\u043b\u044c Steam!'); return; }
    const sumEl = document.getElementById('trkSummary');
    if(sumEl) sumEl.innerText = '\u23f3 \u0418\u0449\u0435\u043c \u0438\u0433\u0440\u043e\u043a\u0430 \u0432 Steam...';
    try{
      const r = await fetch('/api/tracker', {
        method: 'POST',
        headers: authHdr(),
        body: JSON.stringify({
          query: q,
          group: (grpInp ? grpInp.value : '').trim(),
          tag: (tagInp ? tagInp.value : '').trim()
        })
      });
      const rawTxt = await r.text(); let j; try { j = JSON.parse(rawTxt); } catch(pe) { throw new Error('HTTP ' + r.status + ': ' + rawTxt.slice(0, 120)); }
      if(j.ok && j.player){
        if(sidInp) sidInp.value = '';
        if(tagInp) tagInp.value = '';
        await window.trkCheckGroup();
        if(window.openRustStatsProfile) window.openRustStatsProfile(j.player.sid);
      } else {
        alert(j.err || '\u041e\u0448\u0438\u0431\u043a\u0430 \u0434\u043e\u0431\u0430\u0432\u043b\u0435\u043d\u0438\u044f');
        renderTrackerList();
      }
    }catch(e){}
  };

  window.delTrackerPlayer = async function(sid){
    await fetch('/api/tracker', {method:'DELETE', headers: authHdr(), body: JSON.stringify({sid})});
    await window.trkCheckGroup();
  };

  setTimeout(()=>{ if(document.getElementById('trkListBox')) window.trkCheckGroup(); }, 400);
})();




(function(){
  if(document.getElementById('sachelkoMacChrome')) return;
  const mark = document.createElement('div');
  mark.id = 'sachelkoMacChrome';
  document.body.appendChild(mark);

  const st = document.createElement('style');
  st.textContent = `
    ::-webkit-scrollbar { width: 5px !important; height: 5px !important; background: transparent !important; }
    ::-webkit-scrollbar-track { background: rgba(12, 14, 20, 0.5) !important; }
    ::-webkit-scrollbar-thumb { background: rgba(255, 87, 34, 0.4) !important; border-radius: 99px !important; }
    ::-webkit-scrollbar-thumb:hover { background: rgba(255, 87, 34, 0.85) !important; }

    #sachelkoMacBar {
      position: fixed; top: 0; left: 0; right: 0; height: 34px; z-index: 999999;
      background: linear-gradient(180deg, #171922 0%, #101218 100%);
      border-bottom: 1px solid #232734;
      display: flex; align-items: center; justify-content: space-between;
      padding: 0 14px; user-select: none; cursor: grab; font-family: 'Segoe UI', sans-serif;
    }
    #sachelkoMacBar:active { cursor: grabbing; }
    .mac-dots { display: flex; align-items: center; gap: 8px; z-index: 5; }
    .mac-dot { width: 12px; height: 12px; border-radius: 50%; border: none; padding: 0; cursor: pointer; transition: .12s; }
    .mac-dot:hover { transform: scale(1.15); filter: brightness(1.15); }
    .mac-close { background: #ff5f56; box-shadow: 0 0 6px rgba(255,95,86,.45); }
    .mac-min { background: #ffbd2e; box-shadow: 0 0 6px rgba(255,189,46,.4); }
    .mac-max { background: #27c93f; box-shadow: 0 0 6px rgba(39,201,63,.4); }
    .mac-title { font-size: 12px; font-weight: 600; color: #8b92a5; letter-spacing: .3px; pointer-events: none; }

    /* ???????? ?????, ??????? ? ???????? ????????? ????? ?? 34px ??? ????????? */
    html, body { margin-top: 0 !important; padding-top: 34px !important; height: calc(100vh - 34px) !important; box-sizing: border-box !important; }
    .sidebar, nav, .nav, aside, .topbar, header, .app-shell, .layout { top: 34px !important; }
  `;
  document.head.appendChild(st);

  const bar = document.createElement('div');
  bar.id = 'sachelkoMacBar';
  bar.innerHTML = `
    <div class="mac-dots">
      <button type="button" class="mac-dot mac-close" title="\u0417\u0430\u043a\u0440\u044b\u0442\u044c" onclick="if(window.pywebview)window.pywebview.api.win_close();else window.close()"></button>
      <button type="button" class="mac-dot mac-min" title="\u0421\u0432\u0435\u0440\u043d\u0443\u0442\u044c" onclick="if(window.pywebview)window.pywebview.api.win_min()"></button>
      <button type="button" class="mac-dot mac-max" title="\u0420\u0430\u0437\u0432\u0435\u0440\u043d\u0443\u0442\u044c" onclick="if(window.pywebview)window.pywebview.api.win_max()"></button>
    </div>
    <div class="mac-title">Sachelko Rust HUD \u2022 Safe & Lite</div>
    <div style="width:48px"></div>
  `;
  document.body.prepend(bar);

  // ??????? ?????????????? ???? ?? ??????? ?????? macOS (????????????? ????? ??? ??????? DPI)
  let dragging = false, sx = 0, sy = 0, busy = false;
  bar.addEventListener('mousedown', (e)=>{
    if(e.target.tagName === 'BUTTON' || e.button !== 0) return;
    dragging = true;
    sx = e.screenX;
    sy = e.screenY;
  });
  window.addEventListener('mousemove', (e)=>{
    if(!dragging || busy || !window.pywebview) return;
    const dx = Math.round(e.screenX - sx);
    const dy = Math.round(e.screenY - sy);
    if(dx === 0 && dy === 0) return;
    sx = e.screenX;
    sy = e.screenY;
    busy = true;
    window.pywebview.api.win_move(dx, dy).finally(()=>{ busy = false; });
  });
  window.addEventListener('mouseup', ()=>{ dragging = false; });
})();


(function(){
  if(document.getElementById('sachelkoSmartPoll5s')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoSmartPoll5s';
  document.body.appendChild(mk);

  let busy = false;
  let tick = 0;

  async function lightSync(){
    // 0% ???????? ?? ??????, ????? ???? ???????? ??? ?????? Rust ?????? ????
    if(document.hidden || busy) return;
    busy = true;
    tick++;
    try {
      // ?????? 5 ??? ????????? ?????? ? ???????? ???????? ??????? (?? ???????? 8-??? ???? A2S)
      if(typeof loadServer === 'function') await loadServer();

      // ???? ??????? ??????? "??????" ? ???????? ??????? ??????? ??? ? 15 ??? (?????? 3-? ???), ????? ?? ??????? Steam API
      const trkPage = document.getElementById('p-tracker');
      if(trkPage && trkPage.classList.contains('active') && tick % 3 === 0){
        if(typeof window.trkCheckGroup === 'function') await window.trkCheckGroup();
      }

      // ???? ??????? ??????? "?????" ? ????????? ????? ????? ????? ??? ? 10 ???
      const mapPage = document.getElementById('p-map');
      if(mapPage && mapPage.classList.contains('active') && tick % 2 === 0){
        if(typeof window.refreshTacMap === 'function') await window.refreshTacMap();
      }
    } catch(e) {}
    busy = false;
  }

  // ????????? ?????????? ????????? LIVE 5s ? ?????? ???? ?????? macOS
  setTimeout(()=>{
    const bar = document.getElementById('sachelkoMacBar');
    if(bar && bar.lastElementChild){
      bar.lastElementChild.style.width = 'auto';
      bar.lastElementChild.innerHTML = '<span style="font-size:10px;font-weight:700;color:#4ade80;background:rgba(34,197,94,.12);border:1px solid rgba(34,197,94,.3);padding:2px 7px;border-radius:99px;letter-spacing:.4px">\u25cf LIVE 5s</span>';
    }
  }, 600);

  document.addEventListener('visibilitychange', ()=>{ if(!document.hidden) lightSync(); });
  setInterval(lightSync, 5000);
})();


(function(){
  if(document.getElementById('sachelkoModernGlassTheme')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoModernGlassTheme';
  document.body.appendChild(mk);

  const st = document.createElement('style');
  st.textContent = `
    :root {
      --bg-base: #0b0d12;
      --bg-card: rgba(16, 19, 28, 0.72);
      --bg-card-hover: rgba(26, 30, 43, 0.94);
      --border-soft: rgba(255, 255, 255, 0.07);
      --border-accent: rgba(255, 87, 34, 0.45);
      --rust-orange: #ff5722;
      --rust-glow: rgba(255, 87, 34, 0.22);
      --text-main: #f3f4f6;
      --text-muted: #9ca3af;
    }

    body {
      background: radial-gradient(circle at 85% 10%, rgba(255, 87, 34, 0.07) 0%, transparent 42%),
                  radial-gradient(circle at 15% 90%, rgba(56, 189, 248, 0.05) 0%, transparent 45%),
                  transparent !important;
      color: var(--text-main) !important;
      font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, sans-serif !important;
      -webkit-font-smoothing: antialiased;
    }

    /* ??????? ???????? ????????? ??????? */
    @keyframes tabSmoothIn {
      from { opacity: 0; transform: translateY(7px) scale(0.995); }
      to   { opacity: 1; transform: translateY(0) scale(1); }
    }
    .page.active {
      animation: tabSmoothIn 0.22s cubic-bezier(0.22, 1, 0.36, 1) forwards !important;
    }

    /* ????? ?????????? ??????? ? ?????? ????????? */
    .sidebar, nav, aside {
      background: rgba(14, 16, 23, 0.92) !important;
      backdrop-filter: blur(14px) !important;
      border-right: 1px solid var(--border-soft) !important;
      padding: 10px 8px !important;
    }
    .sidebar button, nav button, aside button {
      border-radius: 10px !important;
      margin-bottom: 4px !important;
      padding: 10px 12px !important;
      color: #9ca3af !important;
      font-weight: 600 !important;
      transition: all 0.18s cubic-bezier(0.22, 1, 0.36, 1) !important;
      border: 1px solid transparent !important;
    }
    .sidebar button:hover, nav button:hover, aside button:hover {
      background: rgba(255, 255, 255, 0.05) !important;
      color: #ffffff !important;
      transform: translateX(2px);
    }
    .sidebar button.active, nav button.active, aside button.active {
      background: linear-gradient(90deg, rgba(255, 87, 34, 0.18) 0%, rgba(255, 87, 34, 0.06) 100%) !important;
      color: #ff8a65 !important;
      border: 1px solid rgba(255, 87, 34, 0.35) !important;
      box-shadow: 0 4px 14px rgba(255, 87, 34, 0.12) !important;
    }

    /* ?????????? ???????? ? ?????? */
    .card, section.card, .box, .panel {
      background: var(--bg-card) !important;
      backdrop-filter: blur(12px) !important;
      border: 1px solid var(--border-soft) !important;
      border-radius: 14px !important;
      box-shadow: 0 8px 28px rgba(0, 0, 0, 0.28) !important;
      transition: border-color 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease !important;
    }
    .card:hover {
      border-color: rgba(255, 255, 255, 0.13) !important;
    }

    /* ????????? ?????? */
    h1, h2, h3 {
      letter-spacing: -0.2px !important;
      font-weight: 800 !important;
    }

    /* ???? ????? ? ?????? ??????? */
    input.inp, select.inp, textarea.inp, input[type="text"], input[type="number"], select {
      background: rgba(11, 13, 19, 0.85) !important;
      border: 1px solid rgba(255, 255, 255, 0.1) !important;
      border-radius: 10px !important;
      color: #f9fafb !important;
      padding: 9px 12px !important;
      transition: border-color 0.18s ease, box-shadow 0.18s ease, background 0.18s ease !important;
      outline: none !important;
    }
    input.inp:focus, select.inp:focus, textarea.inp:focus, input:focus, select:focus {
      border-color: var(--rust-orange) !important;
      box-shadow: 0 0 0 3px var(--rust-glow) !important;
      background: #0e1017 !important;
    }

    /* ?????????? ?????? ???????? */
    .btn {
      border-radius: 10px !important;
      font-weight: 700 !important;
      letter-spacing: 0.2px !important;
      padding: 9px 14px !important;
      transition: transform 0.14s cubic-bezier(0.22, 1, 0.36, 1), filter 0.16s ease, box-shadow 0.18s ease !important;
      cursor: pointer !important;
    }
    .btn:hover {
      transform: translateY(-1px) !important;
      filter: brightness(1.08) !important;
      box-shadow: 0 6px 16px rgba(0, 0, 0, 0.3) !important;
    }
    .btn:active {
      transform: translateY(0) scale(0.98) !important;
    }
    .btn-on {
      background: linear-gradient(135deg, #ff5722 0%, #e64a19 100%) !important;
      border: 1px solid rgba(255, 138, 101, 0.4) !important;
      color: #ffffff !important;
      box-shadow: 0 4px 14px rgba(255, 87, 34, 0.25) !important;
    }
    .btn-blue {
      background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%) !important;
      border: 1px solid rgba(96, 165, 250, 0.35) !important;
      color: #ffffff !important;
    }

    /* ??????? ????? ??????? */
    .topbar, header {
      background: rgba(15, 17, 25, 0.88) !important;
      backdrop-filter: blur(12px) !important;
      border-bottom: 1px solid var(--border-soft) !important;
    }
  `;
  document.head.appendChild(st);
})();


(function(){
  if(document.getElementById('sachelkoBgGifLayer')) return;
  const bg = document.createElement('div');
  bg.id = 'sachelkoBgGifLayer';
  bg.style.cssText = [
    'position:fixed', 'inset:0', 'z-index:-1', 'pointer-events:none',
    'background: linear-gradient(180deg, rgba(11,13,18,0.62) 0%, rgba(11,13,18,0.78) 100%), url("/static/bg.gif") center/cover no-repeat',
    'transition: opacity 0.35s ease'
  ].join(';');
  document.documentElement.style.background = '#0b0d12';
  document.body.prepend(bg);

  // ????? ???? ???????? ? ????????? ????????? 10?? GIF ??? 0% ???????? ?? GPU ? Rust
  document.addEventListener('visibilitychange', ()=>{
    bg.style.display = document.hidden ? 'none' : 'block';
  });
})();


(function(){
  if(document.getElementById('sachelkoRustyMetalTheme')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoRustyMetalTheme';
  document.body.appendChild(mk);

  const st = document.createElement('style');
  st.textContent = `
    :root {
      --rust-primary: #ce422b;
      --rust-bright: #e85d2a;
      --rust-amber: #d97724;
      --rust-metal-bg: rgba(22, 16, 14, 0.78);
      --rust-sidebar-bg: rgba(18, 13, 11, 0.90);
      --rust-border: rgba(196, 82, 42, 0.28);
      --rust-border-hot: rgba(232, 93, 42, 0.62);
    }

    /* ?????? ?????-???????? ???????? ?????? bg.gif */
    #sachelkoBgGifLayer {
      background:
        radial-gradient(circle at 80% 15%, rgba(206, 66, 43, 0.16) 0%, transparent 48%),
        linear-gradient(180deg, rgba(16, 11, 9, 0.58) 0%, rgba(14, 10, 8, 0.78) 100%),
        url("/static/bg.gif") center/cover no-repeat !important;
    }

    /* ??????? ?????? macOS ? ????? ??????? ??????? */
    #sachelkoMacBar {
      background: linear-gradient(180deg, #1d1512 0%, #140e0c 100%) !important;
      border-bottom: 1px solid rgba(206, 66, 43, 0.35) !important;
    }
    .mac-title { color: #c7a99b !important; }

    /* ?????? ?????? ????????? */
    ::-webkit-scrollbar-thumb { background: rgba(206, 66, 43, 0.5) !important; }
    ::-webkit-scrollbar-thumb:hover { background: rgba(232, 93, 42, 0.9) !important; }

    /* ????? ??????? ?? ?????? ?????????? ????? */
    .sidebar, nav, aside {
      background: var(--rust-sidebar-bg) !important;
      border-right: 1px solid var(--rust-border) !important;
    }
    .sidebar button, nav button, aside button {
      color: #b59d92 !important;
      border-left: 3px solid transparent !important;
    }
    .sidebar button:hover, nav button:hover, aside button:hover {
      background: rgba(206, 66, 43, 0.1) !important;
      color: #f5e6df !important;
    }
    .sidebar button.active, nav button.active, aside button.active {
      background: linear-gradient(90deg, rgba(206, 66, 43, 0.26) 0%, rgba(138, 43, 25, 0.08) 100%) !important;
      color: #ff9e7d !important;
      border: 1px solid rgba(206, 66, 43, 0.42) !important;
      border-left: 3px solid #e85d2a !important;
      box-shadow: 0 4px 16px rgba(206, 66, 43, 0.18) !important;
    }

    /* ???????? ? ????????? ??????? ??????? ? ?????? ??????? */
    .card, section.card, .box, .panel, .rs-panel {
      background:
        linear-gradient(145deg, rgba(32, 22, 18, 0.82) 0%, rgba(18, 13, 11, 0.86) 100%) !important;
      border: 1px solid var(--rust-border) !important;
      border-top: 1px solid rgba(232, 108, 62, 0.36) !important;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 160, 120, 0.06) !important;
    }
    .card:hover, .rs-panel:hover {
      border-color: var(--rust-border-hot) !important;
    }

    /* ?????????? ????? ? ??????? */
    .rs-metric, .rs-bar-wrap {
      background: rgba(15, 11, 9, 0.78) !important;
      border: 1px solid rgba(196, 82, 42, 0.24) !important;
    }

    /* ????????? ? ?????? ????????????? ???????? */
    h1, h2, h3 {
      color: #f4e4dc !important;
      text-shadow: 0 2px 10px rgba(206, 66, 43, 0.2);
    }

    /* ???? ????? ? ?????-???????? ?????? */
    input.inp, select.inp, textarea.inp, input[type="text"], input[type="number"], select {
      background: rgba(14, 10, 9, 0.88) !important;
      border: 1px solid rgba(196, 82, 42, 0.3) !important;
      color: #f7ebe6 !important;
    }
    input.inp:focus, select.inp:focus, textarea.inp:focus, input:focus, select:focus {
      border-color: #e85d2a !important;
      box-shadow: 0 0 0 3px rgba(206, 66, 43, 0.25) !important;
    }

    /* ????????? ?????? ?????? Rust */
    .btn-on {
      background: linear-gradient(135deg, #ce422b 0%, #992b19 100%) !important;
      border: 1px solid rgba(245, 124, 81, 0.45) !important;
      box-shadow: 0 4px 15px rgba(206, 66, 43, 0.32) !important;
    }
    .btn-on:hover {
      background: linear-gradient(135deg, #e04d34 0%, #ad321e 100%) !important;
    }

    /* ??????? ????? ??????? */
    .topbar, header {
      background: rgba(20, 14, 12, 0.88) !important;
      border-bottom: 1px solid var(--rust-border) !important;
    }
  `;
  document.head.appendChild(st);
})();


(function(){
  if(document.getElementById('sachelkoBurgerPhoneMenu')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoBurgerPhoneMenu';
  document.body.appendChild(mk);

  const st = document.createElement('style');
  st.textContent = `
    /* ??????? ?????? ??????? ?????? ???????? ????? ?? ???????? ??????? */
    .topbar > button:first-child, header > button:first-child, #mobBtn, .mob-btn {
      display: none !important;
    }
    .topbar, header {
      display: flex !important;
      align-items: center !important;
      justify-content: space-between !important;
      gap: 12px !important;
      padding-left: 16px !important;
      padding-right: 16px !important;
    }

    /* ?????? ??????-???? ?????? ? ????? */
    #rustBurgerBtn {
      display: inline-flex; align-items: center; justify-content: center; gap: 6px;
      height: 32px; padding: 0 11px; border-radius: 8px;
      background: linear-gradient(135deg, rgba(206, 66, 43, 0.22), rgba(28, 19, 16, 0.9));
      border: 1px solid rgba(232, 93, 42, 0.45);
      color: #ff9e7d; font-size: 15px; font-weight: 800; cursor: pointer;
      transition: all 0.18s ease; flex-shrink: 0;
    }
    #rustBurgerBtn:hover {
      background: linear-gradient(135deg, #ce422b, #992b19);
      color: #fff; transform: translateY(-1px);
      box-shadow: 0 4px 14px rgba(206, 66, 43, 0.35);
    }

    /* ?????????? ?????? ??????-???? (??????? + PIN + ??????) */
    #rustBurgerDrawer {
      position: fixed; top: 88px; right: 18px; width: 320px; z-index: 99998;
      background: linear-gradient(155deg, rgba(28, 19, 16, 0.96) 0%, rgba(16, 12, 10, 0.98) 100%);
      backdrop-filter: blur(16px);
      border: 1px solid rgba(232, 93, 42, 0.45);
      border-top: 2px solid #e85d2a;
      border-radius: 14px; padding: 16px;
      box-shadow: 0 18px 45px rgba(0, 0, 0, 0.65);
      color: #f4e4dc; font-family: 'Segoe UI', sans-serif;
      opacity: 0; transform: translateY(-8px) scale(0.98);
      pointer-events: none; transition: all 0.2s cubic-bezier(0.22, 1, 0.36, 1);
    }
    #rustBurgerDrawer.open {
      opacity: 1; transform: translateY(0) scale(1); pointer-events: auto;
    }
    .rb-row {
      background: rgba(12, 9, 8, 0.8); border: 1px solid rgba(196, 82, 42, 0.26);
      border-radius: 9px; padding: 9px 11px; margin-bottom: 9px; font-size: 12px;
    }
  `;
  document.head.appendChild(st);

  // ??????? ?????????? ?????? ? ???????? ? ???????? ? PIN
  const drawer = document.createElement('div');
  drawer.id = 'rustBurgerDrawer';
  drawer.innerHTML = `
    <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;padding-bottom:8px;border-bottom:1px solid rgba(196,82,42,.25)">
      <span style="font-size:13px;font-weight:800;color:#ff9e7d;letter-spacing:.3px">\ud83d\udcf1 \u0414\u041e\u0421\u0422\u0423\u041f \u0421 \u0422\u0415\u041b\u0415\u0424\u041e\u041d\u0410 \u0418 \u041c\u0415\u041d\u042e</span>
      <button type="button" onclick="document.getElementById('rustBurgerDrawer').classList.remove('open')" style="background:none;border:none;color:#b59d92;font-size:16px;cursor:pointer">\u2715</button>
    </div>
    <div id="rbPhoneContent" class="rb-row" style="text-align:center;color:#b59d92">
      \u23f3 \u0417\u0430\u0433\u0440\u0443\u0436\u0430\u0435\u043c PIN \u0438 \u0430\u0434\u0440\u0435\u0441 \u0434\u043b\u044f \u0442\u0435\u043b\u0435\u0444\u043e\u043d\u0430...
    </div>
    <div class="rb-row" style="margin-bottom:0">
      <div style="font-size:11px;font-weight:800;color:#e85d2a;margin-bottom:6px;text-transform:uppercase">\u2328\ufe0f \u0413\u043e\u0440\u044f\u0447\u0438\u0435 \u043a\u043b\u0430\u0432\u0438\u0448\u0438 \u0432 \u0438\u0433\u0440\u0435</div>
      <div style="display:flex;justify-content:space-between;margin-bottom:3px"><span>\u0421\u043a\u0430\u043d\u0435\u0440 \u044f\u0449\u0438\u043a\u0430 (\u0441\u0435\u0440\u0430/\u0440\u0435\u0439\u0434):</span><b style="color:#fff">Alt + 1</b></div>
      <div style="display:flex;justify-content:space-between;margin-bottom:3px"><span>\u0421\u043a\u0430\u043d\u0435\u0440 \u0433\u0435\u043d\u043e\u0432 \u0440\u0430\u0441\u0442\u0435\u043d\u0438\u0439:</span><b style="color:#fff">Alt + 2</b></div>
      <div style="display:flex;justify-content:space-between;margin-bottom:3px"><span>\u0412\u0435\u0440\u0445\u043d\u044f\u044f \u043f\u043b\u0430\u0448\u043a\u0430 \u0432 \u0438\u0433\u0440\u0435:</span><b style="color:#fff">Alt + 3</b></div>
      <div style="display:flex;justify-content:space-between"><span>\u0421\u043d\u044f\u0442\u044c \u043a\u0430\u0440\u0442\u0443 \u0438\u0437 \u0438\u0433\u0440\u044b (G):</span><b style="color:#fff">F8</b></div>
    </div>
  `;
  document.body.appendChild(drawer);

  async function loadPhoneConnectInfo(){
    const box = document.getElementById('rbPhoneContent');
    if(!box) return;
    try{
      let pin = '';
      const domPin = Array.from(document.querySelectorAll('*')).find(el => el.children.length === 0 && /^\d{4,6}$/.test((el.innerText||'').trim()) && (el.parentElement?.innerText||'').toLowerCase().includes('pin'));
      if(domPin) pin = domPin.innerText.trim();
      if(!pin){
        const tok = localStorage.getItem('sachelko_tok') || '';
        const r = await fetch('/api/phone_pin', {headers: tok ? {'X-Auth-Token': tok} : {}});
        const j = await r.json();
        if(j && j.pin) pin = j.pin;
      }
      box.innerHTML = renderPhoneCard(pin || '----');
    }catch(e){
      box.innerHTML = renderPhoneCard('----');
    }
  }

  function renderPhoneCard(pin){
    return `
      <div style="font-size:12px;color:#c7a99b;margin-bottom:8px;font-weight:600">\ud83d\udcf1 \u041a\u043e\u0434 \u0434\u043b\u044f \u0442\u0435\u043b\u0435\u0444\u043e\u043d\u0430:</div>
      <div style="display:inline-block;background:rgba(206,66,43,.22);border:1px solid #e85d2a;color:#fff;font-weight:900;font-size:22px;letter-spacing:5px;padding:6px 18px;border-radius:9px;box-shadow:0 4px 14px rgba(206,66,43,.25)">${pin}</div>
    `;
  }

  // ?????????? ?????? ??????-???? ? ? ?????? ????? ?????
  function mountBurger(){
    const topbar = document.querySelector('.topbar') || document.querySelector('header');
    if(!topbar || document.getElementById('rustBurgerBtn')) return;
    const btn = document.createElement('button');
    btn.id = 'rustBurgerBtn';
    btn.type = 'button';
    btn.title = '\u041c\u0435\u043d\u044e \u0438 \u043f\u043e\u0434\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u0435 \u0441 \u0442\u0435\u043b\u0435\u0444\u043e\u043d\u0430';
    btn.innerHTML = '&#9776;';
    btn.onclick = (e)=>{
      e.stopPropagation();
      const dr = document.getElementById('rustBurgerDrawer');
      const willOpen = !dr.classList.contains('open');
      dr.classList.toggle('open', willOpen);
      if(willOpen) loadPhoneConnectInfo();
    };
    topbar.appendChild(btn);
  }

  document.addEventListener('click', (e)=>{
    const dr = document.getElementById('rustBurgerDrawer');
    if(dr && dr.classList.contains('open') && !dr.contains(e.target) && e.target.id !== 'rustBurgerBtn'){
      dr.classList.remove('open');
    }
  });

  setTimeout(mountBurger, 300);
  setInterval(mountBurger, 1200);
})();


(function(){
  if(document.getElementById('sachelkoHeaderPolish')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoHeaderPolish';
  document.body.appendChild(mk);

  const st = document.createElement('style');
  st.textContent = `
    /* ????????? ????? ??????? (39/150) ?????? ????? ? ??????? ??????? */
    .topbar > *:nth-child(2), header > *:nth-child(2), #srvOnline, .online-pill {
      margin-left: auto !important;
      margin-right: 4px !important;
    }

    /* ??????? ???????? ?????? ?????? ????????/??????? ????? ??? ?????? */
    .lan-bar, .tunnel-bar, #lanBar, #tunnelBar, .subbar, .topbar + .bar {
      display: none !important;
    }
  `;
  document.head.appendChild(st);

  // ????????????? ???????? ?????? ???-?????? ??? ??????, ???? ? ??? ??? ??????
  setTimeout(()=>{
    const topbar = document.querySelector('.topbar') || document.querySelector('header');
    if(topbar && topbar.nextElementSibling){
      const nxt = topbar.nextElementSibling;
      const txt = (nxt.innerText || '').toLowerCase();
      if(nxt.offsetHeight > 0 && nxt.offsetHeight < 46 && (txt.includes('pin') || txt.includes('http') || txt.includes('tuna') || txt.includes('???????'))){
        nxt.style.display = 'none';
      }
    }
  }, 350);
})();


(function(){
  if(document.getElementById('sachelkoHideExitSubbar')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoHideExitSubbar';
  document.body.appendChild(mk);

  function removeSubbar(){
    // ???? ?????? "?????" ? ??????? ????? ?????? ? ???????? ?? ???????????? ??????
    const exitBtn = Array.from(document.querySelectorAll('button, a')).find(el => {
      const t = (el.innerText || '').trim().toLowerCase();
      return (t === '\u0432\u044b\u0445\u043e\u0434' || t.includes('\u0432\u044b\u0445\u043e\u0434')) && el.getBoundingClientRect().top < 160;
    });
    if(exitBtn){
      let bar = exitBtn.parentElement;
      while(bar && bar.parentElement && bar.parentElement !== document.body && bar.offsetHeight < 70 && !bar.classList.contains('topbar')){
        if(bar.offsetWidth > 300) break;
        bar = bar.parentElement;
      }
      if(bar && bar !== document.body && !bar.classList.contains('topbar')){
        bar.style.display = 'none';
      }
    }

    // ????????? ?????? "?????" ? ????? ??? ??????????? ??????-???? ?
    const drawer = document.getElementById('rustBurgerDrawer');
    if(drawer && !document.getElementById('rbExitBtn')){
      const btn = document.createElement('button');
      btn.id = 'rbExitBtn';
      btn.type = 'button';
      btn.style.cssText = 'width:100%;margin-top:10px;padding:8px;border-radius:8px;background:rgba(239,68,68,.15);border:1px solid rgba(239,68,68,.4);color:#f87171;font-size:12px;font-weight:700;cursor:pointer';
      btn.innerText = '\ud83d\udeaa \u0412\u044b\u0439\u0442\u0438 \u0438\u0437 \u0430\u043a\u043a\u0430\u0443\u043d\u0442\u0430';
      btn.onclick = ()=>{
        if(exitBtn) exitBtn.click();
        else { localStorage.removeItem('sachelko_tok'); location.reload(); }
      };
      drawer.appendChild(btn);
    }
  }

  setTimeout(removeSubbar, 200);
  setInterval(removeSubbar, 1000);
})();


(function(){
  if(document.getElementById('sachelkoExactHeaderLayout')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoExactHeaderLayout';
  document.body.appendChild(mk);

  const st = document.createElement('style');
  st.textContent = `
    #userBar { display: none !important; }
    header {
      position: fixed !important;
      top: 34px !important;
      left: 200px !important;
      right: 0 !important;
      height: 54px !important;
      margin: 0 !important;
      padding: 0 18px !important;
      display: flex !important;
      align-items: center !important;
      gap: 10px !important;
      z-index: 900 !important;
      box-sizing: border-box !important;
    }
    header .fp-brand {
      display: flex !important;
      align-items: center !important;
      gap: 10px !important;
      min-width: 0 !important;
    }
    header .fp-brand h1 {
      font-size: 16px !important;
      white-space: nowrap !important;
      overflow: hidden !important;
      text-overflow: ellipsis !important;
    }
    #topOnline {
      margin-left: auto !important;
      margin-right: 4px !important;
      flex-shrink: 0 !important;
    }
    body {
      padding-top: 94px !important;
    }
    nav {
      top: 34px !important;
      width: 200px !important;
      height: calc(100vh - 34px) !important;
    }
  `;
  document.head.appendChild(st);

  setInterval(()=>{
    const ex = document.getElementById('rbExitBtn');
    if(ex && !ex.dataset.wired){
      ex.dataset.wired = '1';
      ex.onclick = ()=>{ if(typeof logoutUser==='function') logoutUser(); else { localStorage.removeItem('sachelko_tok'); location.reload(); } };
    }
  }, 800);
})();

(function(){
  if(document.getElementById('sachelkoTacticalSuitePro')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoTacticalSuitePro';
  document.body.appendChild(mk);

  window.REC_ITEMS = [
    { id: 'tech', name: 'Микросхема (Tech Trash)', scrap60: 24, hqm60: 2, metal60: 0, cloth60: 0 },
    { id: 'laptop', name: 'Ноутбук (Targeting Comp)', scrap60: 0, hqm60: 2, metal60: 60, cloth60: 0 },
    { id: 'cctv', name: 'Камера (CCTV Camera)', scrap60: 0, hqm60: 2, metal60: 0, cloth60: 0 },
    { id: 'rifle', name: 'Корпус винтовки (Rifle)', scrap60: 30, hqm60: 2, metal60: 0, cloth60: 0 },
    { id: 'smg', name: 'Корпус SMG (SMG Body)', scrap60: 18, hqm60: 2, metal60: 0, cloth60: 0 },
    { id: 'semi', name: 'Корпус полуавтомата', scrap60: 18, hqm60: 2, metal60: 90, cloth60: 0 },
    { id: 'gears', name: 'Шестерёнки (Gears)', scrap60: 12, hqm60: 0, metal60: 15, cloth60: 0 },
    { id: 'spring', name: 'Пружина (Spring)', scrap60: 12, hqm60: 1, metal60: 0, cloth60: 0 },
    { id: 'pipe', name: 'Труба (Metal Pipe)', scrap60: 6, hqm60: 1, metal60: 0, cloth60: 0 },
    { id: 'sheet', name: 'Лист металла (Sheet)', scrap60: 9, hqm60: 1, metal60: 120, cloth60: 0 },
    { id: 'road', name: 'Дорожные знаки', scrap60: 6, hqm60: 1, metal60: 0, cloth60: 0 },
    { id: 'blade', name: 'Лезвия (Metal Blade)', scrap60: 2, hqm60: 0, metal60: 18, cloth60: 0 },
    { id: 'fuse', name: 'Предохранитель (Fuse)', scrap60: 24, hqm60: 0, metal60: 0, cloth60: 0 },
    { id: 'sewing', name: 'Швейный набор', scrap60: 0, hqm60: 0, metal60: 0, cloth60: 12 },
    { id: 'tarp', name: 'Брезент (Tarp)', scrap60: 0, hqm60: 0, metal60: 0, cloth60: 60 },
    { id: 'rope', name: 'Верёвка (Rope)', scrap60: 0, hqm60: 0, metal60: 0, cloth60: 18 }
  ];

  let activeTimers = JSON.parse(localStorage.getItem('sachelko_timers') || '[]');
  function saveTimers(){ localStorage.setItem('sachelko_timers', JSON.stringify(activeTimers)); }

  window.startRustTimer = function(label, seconds){
    activeTimers.unshift({ id: Date.now() + Math.random(), label, endAt: Date.now() + seconds * 1000 });
    saveTimers(); renderTimers();
  };
  window.removeRustTimer = function(id){
    activeTimers = activeTimers.filter(t => t.id !== id);
    saveTimers(); renderTimers();
  };

  window.renderTimers = function(){
    const box = document.getElementById('rustTimersList');
    if(!box) return;
    const now = Date.now();
    if(!activeTimers.length){
      box.innerHTML = '<div class="muted" style="font-size:12px">Запустите таймер закрытого ящика (15:00), респавна лута или трупа.</div>';
      return;
    }
    box.innerHTML = activeTimers.map(t => {
      const rem = Math.max(0, Math.floor((t.endAt - now) / 1000));
      const mm = String(Math.floor(rem / 60)).padStart(2, '0');
      const ss = String(rem % 60).padStart(2, '0');
      const col = rem === 0 ? '#22c55e' : (rem <= 60 ? '#f87171' : '#ff9e7d');
      return '<div style="display:flex;align-items:center;justify-content:space-between;background:rgba(12,9,8,.85);border:1px solid rgba(196,82,42,.3);border-radius:9px;padding:8px 12px;margin-bottom:6px"><div><div style="font-weight:800;color:#fff;font-size:13px">' + t.label + '</div><div style="font-size:11px;color:#b59d92">' + (rem===0 ? '\u2705 Готово!' : 'Обратный отсчёт') + '</div></div><div style="display:flex;align-items:center;gap:10px"><span style="font-family:monospace;font-size:18px;font-weight:900;color:' + col + '">' + mm + ':' + ss + '</span><button type="button" class="btn btn-sm btn-off" onclick="removeRustTimer(' + t.id + ')">\u2715</button></div></div>';
    }).join('');
  };
  setInterval(window.renderTimers, 1000);

  window.calcRecyclerOut = function(){
    const isSafe = document.getElementById('recSafeZone')?.checked;
    const mult = isSafe ? (40 / 60) : 1.0;
    let scrap = 0, hqm = 0, metal = 0, cloth = 0;
    for(const it of (window.REC_ITEMS || [])){
      const q = Math.max(0, parseInt(document.getElementById('rec_q_' + it.id)?.value || '0', 10) || 0);
      if(!q) continue;
      scrap += Math.floor(it.scrap60 * mult) * q;
      hqm += Math.floor(it.hqm60 * mult) * q;
      metal += Math.floor(it.metal60 * mult) * q;
      cloth += Math.floor(it.cloth60 * mult) * q;
    }
    const out = document.getElementById('recSummaryBox');
    if(out){
      out.innerHTML = '<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px;text-align:center">' +
        '<div class="rs-metric"><div class="rs-val" style="color:#fbbf24">' + scrap + '</div><div class="rs-lbl">Скрап</div></div>' +
        '<div class="rs-metric"><div class="rs-val" style="color:#38bdf8">' + hqm + '</div><div class="rs-lbl">МВК</div></div>' +
        '<div class="rs-metric"><div class="rs-val" style="color:#cbd5e1">' + metal + '</div><div class="rs-lbl">Металл</div></div>' +
        '<div class="rs-metric"><div class="rs-val" style="color:#4ade80">' + cloth + '</div><div class="rs-lbl">Ткань</div></div></div>';
    }
  };
  window.resetRecycler = function(){
    for(const it of (window.REC_ITEMS || [])){ const el = document.getElementById('rec_q_' + it.id); if(el) el.value = ''; }
    window.calcRecyclerOut();
  };

  window.renderWipeIntel = function(){
    const box = document.getElementById('wipeIntelList');
    if(!box) return;
    const list = JSON.parse(localStorage.getItem('sachelko_wipe_intel') || '[]');
    if(!list.length){ box.innerHTML = '<div class="muted" style="font-size:12px">Записывайте квадраты соседей, материал стен и статус.</div>'; return; }
    box.innerHTML = list.map((x, idx) => '<div style="display:flex;align-items:center;justify-content:space-between;background:rgba(12,9,8,.85);border:1px solid rgba(196,82,42,.3);border-radius:9px;padding:8px 10px;margin-bottom:6px"><div><span style="background:rgba(206,66,43,.25);border:1px solid #e85d2a;color:#fff;font-weight:900;padding:2px 7px;border-radius:6px;font-size:12px;margin-right:6px">' + x.sq + '</span><b style="color:#ff9e7d;font-size:13px">' + x.tag + '</b><div style="font-size:11px;color:#b59d92;margin-top:3px">' + x.note + '</div></div><button type="button" class="btn btn-sm btn-off" onclick="delWipeIntel(' + idx + ')">\u2715</button></div>').join('');
  };
  window.addWipeIntel = function(){
    const sq = (document.getElementById('wiSq')?.value || '').trim().toUpperCase();
    const tag = (document.getElementById('wiTag')?.value || 'Враг').trim();
    const note = (document.getElementById('wiNote')?.value || '').trim();
    if(!sq) return;
    const list = JSON.parse(localStorage.getItem('sachelko_wipe_intel') || '[]');
    list.unshift({sq, tag, note});
    localStorage.setItem('sachelko_wipe_intel', JSON.stringify(list));
    document.getElementById('wiSq').value = ''; document.getElementById('wiNote').value = '';
    window.renderWipeIntel();
  };
  window.delWipeIntel = function(idx){
    const list = JSON.parse(localStorage.getItem('sachelko_wipe_intel') || '[]');
    list.splice(idx, 1); localStorage.setItem('sachelko_wipe_intel', JSON.stringify(list));
    window.renderWipeIntel();
  };

  function mountTacticalToolsTab(){
    const nav = document.querySelector('nav');
    if(!nav || document.getElementById('navToolsBtn')) return;
    const btn = document.createElement('button');
    btn.id = 'navToolsBtn'; btn.type = 'button'; btn.innerHTML = '\u23f1\ufe0f ТАЙМЕРЫ / ПЕРЕРАБ';
    btn.onclick = ()=>{
      document.querySelectorAll('nav button').forEach(b => b.classList.remove('active')); btn.classList.add('active');
      document.querySelectorAll('.page').forEach(p => p.classList.remove('active')); document.getElementById('p-tools').classList.add('active');
    };
    nav.appendChild(btn);

    const page = document.createElement('div');
    page.id = 'p-tools'; page.className = 'page';
    const recHtml = (window.REC_ITEMS || []).map(it => '<div style="display:flex;align-items:center;justify-content:space-between;background:rgba(12,9,8,.75);border:1px solid rgba(196,82,42,.22);border-radius:8px;padding:5px 9px"><span style="font-size:12px;color:#e5d3cb">' + it.name + '</span><input id="rec_q_' + it.id + '" type="number" min="0" placeholder="0" oninput="calcRecyclerOut()" class="inp" style="width:68px;margin:0;padding:4px 7px;text-align:center;font-size:12px"></div>').join('');

    page.innerHTML =
      '<div class="card"><h2>\u23f1\ufe0f Тактические таймеры событий и ящиков</h2>' +
        '<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px">' +
          '<button type="button" class="btn btn-sm btn-on" onclick="startRustTimer(\'\ud83d\udce6 Закрытый ящик (Вышка / Чинук)\', 900)">+15:00 Ящик</button>' +
          '<button type="button" class="btn btn-sm btn-off" onclick="startRustTimer(\'\ud83d\udc80 Исчезновение трупа / рюкзака\', 1800)">+30:00 Труп</button>' +
          '<button type="button" class="btn btn-sm btn-off" onclick="startRustTimer(\'\ud83c\udfed Респавн элитных ящиков\', 2700)">+45:00 Респавн</button>' +
        '</div><div id="rustTimersList"></div></div>' +
      '<div class="card">' +
        '<div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:10px">' +
          '<h2 style="margin:0">\u267b\ufe0f Калькулятор переработчика (Recycler)</h2>' +
          '<div style="display:flex;align-items:center;gap:10px">' +
            '<label style="font-size:12px;color:#c7a99b;cursor:pointer;display:flex;align-items:center;gap:5px"><input id="recSafeZone" type="checkbox" onchange="calcRecyclerOut()"> Город / Бандитка (40%)</label>' +
            '<button type="button" class="btn btn-sm btn-off" onclick="resetRecycler()">Сброс</button>' +
          '</div></div>' +
        '<div id="recSummaryBox" style="margin-bottom:10px"></div>' +
        '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:6px">' + recHtml + '</div></div>' +
      '<div class="card"><h2>\ud83d\udcd3 Журнал соседей и разведки (Wipe Intel)</h2>' +
        '<div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:10px">' +
          '<input id="wiSq" class="inp" style="width:85px;margin:0;text-transform:uppercase" placeholder="H14">' +
          '<select id="wiTag" class="inp" style="width:145px;margin:0"><option value="\u2694\ufe0f Враг">\u2694\ufe0f Враг</option><option value="\ud83d\udca3 Цель рейда">\ud83d\udca3 Цель рейда</option><option value="\ud83e\udd1d Союзник">\ud83e\udd1d Союзник</option><option value="\ud83c\udfe0 Сосед">\ud83c\udfe0 Сосед</option></select>' +
          '<input id="wiNote" class="inp" style="flex:1;min-width:150px;margin:0" placeholder="Клан 3 чел., 2 двери МВК...">' +
          '<button type="button" class="btn btn-on" onclick="addWipeIntel()">\u2795 Записать</button>' +
        '</div><div id="wipeIntelList"></div></div>';
    document.body.appendChild(page);
    window.renderTimers(); window.calcRecyclerOut(); window.renderWipeIntel();
  }
  setTimeout(mountTacticalToolsTab, 450);
})();


(function(){
  if(document.getElementById('sachelkoMobileResponsiveFix')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoMobileResponsiveFix';
  document.body.appendChild(mk);

  const st = document.createElement('style');
  st.textContent = `
    @media (max-width: 768px) {
      /* 1. ??????? ?????????? ?????? macOS ?? ???????? */
      #sachelkoMacBar { display: none !important; }

      /* 2. ??????????? ????? ?? 100% ?????? ???????? ??? ?????? ?? 200px */
      header {
        left: 0 !important;
        right: 0 !important;
        top: 0 !important;
        width: 100% !important;
        height: 52px !important;
        padding: 0 12px !important;
      }
      header .fp-brand h1 { font-size: 15px !important; }

      /* 3. ????????? ???? ? ??????? ?????? ?????? (Bottom Navigation Bar) */
      nav {
        position: fixed !important;
        top: auto !important;
        bottom: 0 !important;
        left: 0 !important;
        right: 0 !important;
        width: 100% !important;
        height: 62px !important;
        display: flex !important;
        flex-direction: row !important;
        align-items: center !important;
        justify-content: flex-start !important;
        gap: 6px !important;
        padding: 6px 8px !important;
        overflow-x: auto !important;
        overflow-y: hidden !important;
        border-right: none !important;
        border-top: 1px solid rgba(232, 93, 42, 0.4) !important;
        background: rgba(16, 11, 9, 0.96) !important;
        z-index: 9999 !important;
      }
      nav button {
        flex: 0 0 auto !important;
        width: auto !important;
        min-width: 72px !important;
        height: 46px !important;
        margin: 0 !important;
        padding: 4px 10px !important;
        font-size: 10px !important;
        line-height: 1.15 !important;
        text-align: center !important;
        border-left: none !important;
        border-bottom: 2px solid transparent !important;
        white-space: nowrap !important;
      }
      nav button.active {
        border-left: none !important;
        border-bottom: 2px solid #e85d2a !important;
      }

      /* 4. ???????? ??????? ?? ??? ?????? ? ????????? ??? ??????? ????? ? ?????? ???? */
      html, body {
        margin-left: 0 !important;
        padding-left: 0 !important;
        padding-top: 58px !important;
        padding-bottom: 74px !important;
        height: auto !important;
        min-height: 100vh !important;
      }
      .page {
        margin-left: 0 !important;
        width: 100% !important;
        max-width: 100% !important;
        padding: 8px 10px !important;
        box-sizing: border-box !important;
      }
      .grid2, .rs-grid {
        grid-template-columns: 1fr !important;
      }
      #rustBurgerDrawer {
        top: 58px !important;
        right: 10px !important;
        left: 10px !important;
        width: auto !important;
      }
    }
  `;
  document.head.appendChild(st);
})();


(function(){
  if(document.getElementById('sachelkoDeclutterPro')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoDeclutterPro';
  document.body.appendChild(mk);

  const st = document.createElement('style');
  st.textContent = `
    /* 1. ??????? ?????? ????????????? ?????? ?????? ?? ?????? ??????? */
    .fp-hero { display: none !important; }

    /* 2. ???????? ?????????? ???? ???????? Rust+ ?? ??????? ?????? */
    #pairCard { display: none !important; }

    /* 3. ??????????? ???????? ? 2 ?????? ??????? ?????????? ?????? */
    .page.active {
      display: grid !important;
      grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
      gap: 14px !important;
      align-items: stretch !important;
      padding: 14px 18px !important;
    }
    .page.active > .card {
      margin: 0 !important;
      display: flex !important;
      flex-direction: column !important;
      justify-content: space-between !important;
    }
    /* ????? RustStats ? ??????? ????? ?? ??? ?????? */
    #rustStatsCardBox, .page.active > #rustStatsCardBox {
      grid-column: 1 / -1 !important;
    }

    /* 4. ?????? ?????? ?????? ???? ? ???? ?????? ?????? ??? ????????? */
    nav button {
      white-space: nowrap !important;
      overflow: hidden !important;
      text-overflow: ellipsis !important;
      font-size: 12px !important;
      padding: 10px 12px !important;
    }

    @media (max-width: 900px) {
      .page.active { grid-template-columns: 1fr !important; }
    }
  `;
  document.head.appendChild(st);

  function cleanDuplicateCards(){
    // ?? ??????? ???? ???????? ?????? ????? (???????? Steam ? ?????? ???? ?????), ????????? ?????? ???? ????????? ? ??
    const infoPage = document.getElementById('p-info');
    if(infoPage){
      infoPage.querySelectorAll('.card').forEach(c => {
        const t = (c.querySelector('h2')?.innerText || '').toLowerCase();
        if(t.includes('????????') || t.includes('???? ?????')){
          c.style.display = 'none';
        }
      });
    }
    // ?? ??????? ???? ???????? ??????????? ????-???????????? (?? ????????? ? ??????? / ???????)
    const raidPage = document.getElementById('p-raid');
    if(raidPage){
      raidPage.querySelectorAll('.card').forEach(c => {
        const t = (c.querySelector('h2')?.innerText || '').toLowerCase();
        if(t.includes('????????????')){
          c.style.display = 'none';
        }
      });
    }
  }

  setTimeout(cleanDuplicateCards, 300);
  setInterval(cleanDuplicateCards, 1500);
})();


(function(){
  if(document.getElementById('sachelkoGroupedNav')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoGroupedNav';
  document.body.appendChild(mk);

  const st = document.createElement('style');
  st.textContent = `
    .nav-sec-title {
      font-size: 10px;
      font-weight: 800;
      letter-spacing: 0.9px;
      color: #9c7c70;
      text-transform: uppercase;
      padding: 10px 10px 4px 10px;
      margin-top: 4px;
      border-top: 1px solid rgba(196, 82, 42, 0.18);
      user-select: none;
    }
    .nav-sec-title:first-child { border-top: none; margin-top: 0; padding-top: 4px; }
    @media (max-width: 768px) { .nav-sec-title { display: none !important; } }
  `;
  document.head.appendChild(st);

  function addSecHeader(nav, beforeBtn, titleUnicode){
    if(!beforeBtn || beforeBtn.previousElementSibling?.classList.contains('nav-sec-title')) return;
    const lbl = document.createElement('div');
    lbl.className = 'nav-sec-title';
    lbl.textContent = titleUnicode;
    nav.insertBefore(lbl, beforeBtn);
  }

  function organizeNavSections(){
    const nav = document.querySelector('nav');
    if(!nav) return;
    const btns = Array.from(nav.querySelectorAll('button'));
    if(!btns.length) return;

    const findBtn = (kw) => btns.find(b => (b.textContent || '').toLowerCase().includes(kw));
    const bSrv  = findBtn('\u0441\u0435\u0440\u0432\u0435\u0440'); // ??????
    const bRaid = findBtn('\u0440\u0435\u0439\u0434');             // ????
    const bBase = findBtn('\u0431\u0430\u0437\u0430');             // ????
    const bInfo = findBtn('\u0438\u043d\u0444\u043e');             // ????

    if(bInfo && !bInfo.dataset.renamed){
      bInfo.dataset.renamed = '1';
      bInfo.textContent = '\ud83e\udd16 \u0418\u0418 / \u041f\u0420\u0415\u0414\u041c\u0415\u0422\u042b';
    }

    // ????????? ????????? ????????? ?????? ????? ???????????????? ???????? ?????? (?? ?????? nav!)
    addSecHeader(nav, bSrv,  '\ud83d\udce1 \u041c\u043e\u043d\u0438\u0442\u043e\u0440\u0438\u043d\u0433');
    addSecHeader(nav, bRaid, '\u2694\ufe0f \u0422\u0430\u043a\u0442\u0438\u043a\u0430 \u0438 \u0420\u0435\u0439\u0434');
    addSecHeader(nav, bBase, '\ud83c\udfe0 \u0411\u0430\u0437\u0430 \u0438 \u0424\u0435\u0440\u043c\u0430');

    const basePage = document.getElementById('p-base');
    if(basePage){
      basePage.querySelectorAll('.card').forEach(c => {
        const t = (c.querySelector('h2')?.textContent || '').toLowerCase();
        if(t.includes('\u0443\u043c\u043d\u044b\u0439 \u0434\u043e\u043c')) c.style.display = 'none';
      });
    }
  }

  setTimeout(organizeNavSections, 500);
  setInterval(organizeNavSections, 1200);
})();


(function(){
  if(document.getElementById('sachelkoRemoveRecyclerDup')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoRemoveRecyclerDup';
  document.body.appendChild(mk);

  setInterval(()=>{
    // 1. ??????????????? ??????? ? ?????????? "??????? ? ?????"
    const tBtn = document.getElementById('navToolsBtn');
    if(tBtn && !tBtn.dataset.cleanTitle){
      tBtn.dataset.cleanTitle = '1';
      tBtn.textContent = '\u23f1\ufe0f \u0422\u0410\u0419\u041c\u0415\u0420\u042b / \u0418\u041d\u0422\u0415\u041b';
    }

    // 2. ??????? ??????????? ???? ????????????? ?? #p-tools
    const toolsPage = document.getElementById('p-tools');
    if(toolsPage){
      toolsPage.querySelectorAll('.card').forEach(c => {
        if((c.textContent || '').toLowerCase().includes('\u043f\u0435\u0440\u0435\u0440\u0430\u0431\u043e\u0442\u0447\u0438\u043a\u0430')){
          c.remove();
        }
      });
    }

    // 3. ?????????? ???????????? ???????????? ?? ??????? ????
    const raidPage = document.getElementById('p-raid');
    if(raidPage){
      raidPage.querySelectorAll('.card').forEach(c => {
        if((c.querySelector('h2')?.textContent || '').toLowerCase().includes('\u043f\u0435\u0440\u0435\u0440\u0430\u0431\u043e\u0442\u0447\u0438\u043a')){
          c.style.display = '';
        }
      });
    }
  }, 600);
})();


(function(){
  if(document.getElementById('sachelkoRaidBoxSync')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoRaidBoxSync';
  document.body.appendChild(mk);

  async function syncScannedLootToRaid(forceFill){
    try{
      const tok = localStorage.getItem('sachelko_tok') || '';
      const r = await fetch('/api/box_scan_save', {headers: tok ? {'X-Auth-Token': tok} : {}});
      const j = await r.json();
      const L = j.loot || {};
      const totalSulfur = (L.sulfur || 0) + (L.gunpowder || 0) * 2;

      // ?????????? ?????? ???????????????? ???? ????? ?????? ???????? "??????????? ?????"
      const raidCard = document.querySelector('#p-raid .card');
      if(raidCard){
        let badge = document.getElementById('scannedLootBanner');
        if(!badge){
          badge = document.createElement('div');
          badge.id = 'scannedLootBanner';
          badge.style.cssText = 'background:rgba(12,9,8,.88);border:1px solid rgba(232,93,42,.42);border-radius:10px;padding:9px 12px;margin-bottom:10px;display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;font-size:12px';
          raidCard.insertBefore(badge, raidCard.children[1]);
        }
        badge.innerHTML =
          '<div>\ud83d\udce6 <b>\u0412 \u044f\u0449\u0438\u043a\u0430\u0445 (Alt+1):</b> ' +
          '<span style="color:#ff9e7d;font-weight:800">' + (L.rockets||0) + ' \u0440\u0430\u043a\u0435\u0442</span> \u2022 ' +
          '<span style="color:#f87171;font-weight:800">' + (L.c4||0) + ' C4</span> \u2022 ' +
          '<span style="color:#fbbf24;font-weight:800">' + totalSulfur.toLocaleString() + ' \u0441\u0435\u0440\u044b</span></div>' +
          '<button type="button" class="btn btn-sm btn-off" style="padding:4px 8px;font-size:11px" onclick="resetScannedBoxes()">\ud83e\uddf9 \u0421\u0431\u0440\u043e\u0441 \u0441\u043a\u0430\u043d\u0430</button>';
      }

      if(forceFill || (L.rockets || L.c4 || L.satchels || totalSulfur)){
        const inps = Array.from(document.querySelectorAll('#p-raid input'));
        const setByPh = (kw, val) => {
          const el = inps.find(i => (i.placeholder||'').toLowerCase().includes(kw));
          if(el && (forceFill || !el.dataset.userEdited)){
            el.value = val;
            el.dispatchEvent(new Event('input', {bubbles:true}));
          }
        };
        setByPh('c4', L.c4 || 0);
        setByPh('\u0440\u0430\u043a\u0435\u0442', L.rockets || 0);
        setByPh('\u0441\u0430\u0447\u0435\u043b', L.satchels || 0);
        setByPh('\u0441\u0435\u0440\u0430', totalSulfur);
      }
    }catch(e){}
  }

  window.resetScannedBoxes = async function(){
    const tok = localStorage.getItem('sachelko_tok') || '';
    await fetch('/api/box_scan_save', {
      method: 'POST',
      headers: {'Content-Type':'application/json', ...(tok ? {'X-Auth-Token': tok} : {})},
      body: JSON.stringify({reset: true})
    });
    document.querySelectorAll('#p-raid input').forEach(i => { delete i.dataset.userEdited; });
    syncScannedLootToRaid(true);
  };

  setInterval(()=>{
    const raidPage = document.getElementById('p-raid');
    if(raidPage && raidPage.classList.contains('active')){
      syncScannedLootToRaid(false);
    }
    const btn = Array.from(document.querySelectorAll('#p-raid button')).find(b => (b.textContent||'').includes('\u0418\u0417 \u042f\u0429\u0418\u041a\u041e\u0412'));
    if(btn && !btn.dataset.boxSynced){
      btn.dataset.boxSynced = '1';
      btn.onclick = (e)=>{ e.preventDefault(); syncScannedLootToRaid(true); };
    }
  }, 1500);
})();

(function(){
  if(document.getElementById('sachelkoDiscordVoicePro')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoDiscordVoicePro';
  document.body.appendChild(mk);

  const MY_PEER_ID = 'p_' + Math.random().toString(36).slice(2, 10);
  if(!localStorage.getItem('sachelko_team_key')){
    localStorage.setItem('sachelko_team_key', 'clan_' + Math.random().toString(36).slice(2, 10));
  }
  let curRoom = '';
  let localStream = null;
  let micMuted = false;
  let deafened = false;
  let peersConn = {};
  let remoteAudios = {};

  const ROOMS = [
    { id: 'raid', name: '\ud83d\udca3 \u041e\u0441\u043d\u043e\u0432\u043d\u043e\u0439 (\u0420\u0435\u0439\u0434)' },
    { id: 'farm', name: '\ud83c\udf32 \u0424\u0430\u0440\u043c / \u041d\u0435\u0444\u0442\u044f\u043d\u043a\u0430' },
    { id: 'scout', name: '\ud83d\udc41\ufe0f \u0420\u0430\u0437\u0432\u0435\u0434\u043a\u0430 / \u0410\u0424\u041a' }
  ];

  function getTeamKey(){ return localStorage.getItem('sachelko_team_key') || ''; }
  function getMyNick(){ return (document.getElementById('voiceNickInp')?.value || localStorage.getItem('sachelko_voice_nick') || 'Sachelko').trim(); }

  async function sigPost(payload){
    payload.team_key = getTeamKey();
    const r = await fetch('/api/voice_signal', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload)
    });
    return await r.json();
  }

  function createPeer(remoteId, initiator){
    if(peersConn[remoteId]) return peersConn[remoteId];
    const stunUrl = 'stun:stun.l.' + 'google.com:19302';
    const pc = new RTCPeerConnection({ iceServers: [{ urls: stunUrl }] });
    peersConn[remoteId] = pc;
    if(localStream) localStream.getTracks().forEach(tr => pc.addTrack(tr, localStream));
    pc.onicecandidate = (e)=>{ if(e.candidate && curRoom) sigPost({ action: 'send', room: curRoom, peer_id: MY_PEER_ID, to: remoteId, signal: { candidate: e.candidate } }); };
    pc.ontrack = (e)=>{
      let au = remoteAudios[remoteId];
      if(!au){ au = document.createElement('audio'); au.autoplay = true; document.body.appendChild(au); remoteAudios[remoteId] = au; }
      au.srcObject = e.streams[0]; au.muted = deafened;
    };
    if(initiator){
      pc.createOffer().then(o => pc.setLocalDescription(o)).then(()=>{
        sigPost({ action: 'send', room: curRoom, peer_id: MY_PEER_ID, to: remoteId, signal: { sdp: pc.localDescription } });
      });
    }
    return pc;
  }

  window.joinVoiceRoom = async function(roomId){
    localStorage.setItem('sachelko_voice_nick', getMyNick());
    if(curRoom === roomId) return;
    await window.leaveVoiceRoom(true);
    try{ localStream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false }); }
    catch(err){ alert('\u041d\u0435\u0442 \u0434\u043e\u0441\u0442\u0443\u043f\u0430 \u043a \u043c\u0438\u043a\u0440\u043e\u0444\u043e\u043d\u0443: ' + err.message); return; }
    curRoom = roomId;
    updateVoiceControls();
    pollVoice();
  };

  window.leaveVoiceRoom = async function(silent){
    const oldRoom = curRoom;
    curRoom = '';
    const myNode = document.getElementById('vp_' + MY_PEER_ID);
    if(myNode) myNode.remove();
    Object.values(peersConn).forEach(pc => { try{ pc.close(); }catch(e){} }); peersConn = {};
    Object.values(remoteAudios).forEach(au => { try{ au.remove(); }catch(e){} }); remoteAudios = {};
    if(localStream){ localStream.getTracks().forEach(t => t.stop()); localStream = null; }
    if(!silent) updateVoiceControls();
    if(oldRoom){ try{ await sigPost({ action: 'leave', room: oldRoom, peer_id: MY_PEER_ID }); }catch(e){} }
  };

  window.toggleVoiceMic = function(){ micMuted = !micMuted; if(localStream) localStream.getAudioTracks().forEach(t => t.enabled = !micMuted); updateVoiceControls(); };
  window.toggleVoiceDeafen = function(){ deafened = !deafened; Object.values(remoteAudios).forEach(au => au.muted = deafened); updateVoiceControls(); };
  window.copyVoiceInviteLink = function(roomId){
    const r = roomId || curRoom || 'raid';
    const url = location.origin + '/voice/' + encodeURIComponent(getTeamKey()) + '/' + encodeURIComponent(r);
    navigator.clipboard.writeText(url).catch(()=>{});
    const st = document.getElementById('voiceInviteStatus');
    if(st){ st.textContent = '\u2705 \u041f\u0440\u0438\u0432\u0430\u0442\u043d\u0430\u044f \u0441\u0441\u044b\u043b\u043a\u0430 \u0441\u043a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u043d\u0430: ' + url; setTimeout(()=>st.textContent='', 4000); }
  };
  window.applyTeamKeyManual = function(){
    const v = (document.getElementById('teamKeyInp')?.value || '').trim();
    if(!v) return;
    localStorage.setItem('sachelko_team_key', v);
    window.leaveVoiceRoom(false);
    pollVoice();
  };

  function updateVoiceControls(){
    const bar = document.getElementById('voiceActiveBar');
    if(bar) bar.style.display = curRoom ? 'flex' : 'none';
    const mBtn = document.getElementById('vMicBtn');
    if(mBtn){ mBtn.textContent = micMuted ? '\ud83d\udd07 \u041c\u0438\u043a\u0440. \u0412\u042b\u041a\u041b' : '\ud83c\udf99\ufe0f \u041c\u0438\u043a\u0440. \u0412\u041a\u041b'; mBtn.className = 'btn btn-sm ' + (micMuted ? 'btn-off' : 'btn-on'); }
    const dBtn = document.getElementById('vDeafBtn');
    if(dBtn){ dBtn.textContent = deafened ? '\ud83d\udd15 \u0417\u0432\u0443\u043a \u0412\u042b\u041a\u041b' : '\ud83c\udfa7 \u0417\u0432\u0443\u043a \u0412\u041a\u041b'; }
  }

  async function pollVoice(){
    try{
      const activeR = curRoom || 'raid';
      const res = await sigPost({ action: 'join_or_poll', room: activeR, peer_id: MY_PEER_ID, nick: getMyNick(), muted: micMuted, in_voice: !!curRoom });
      if(!res || !res.ok) return;
      if(curRoom){
        for(const p of (res.peers || [])){ if(p.peer_id !== MY_PEER_ID && !peersConn[p.peer_id]) createPeer(p.peer_id, MY_PEER_ID < p.peer_id); }
        for(const msg of (res.inbox || [])){
          const pc = createPeer(msg.from, false);
          if(msg.signal.sdp){
            await pc.setRemoteDescription(new RTCSessionDescription(msg.signal.sdp));
            if(msg.signal.sdp.type === 'offer'){ const ans = await pc.createAnswer(); await pc.setLocalDescription(ans); sigPost({ action: 'send', room: curRoom, peer_id: MY_PEER_ID, to: msg.from, signal: { sdp: pc.localDescription } }); }
          }else if(msg.signal.candidate){ try{ await pc.addIceCandidate(new RTCIceCandidate(msg.signal.candidate)); }catch(e){} }
        }
      }
      for(const r of ROOMS){
        const box = document.getElementById('rm_members_' + r.id);
        if(!box) continue;
        const list = (res.rooms || {})[r.id] || [];
        box.innerHTML = list.map(u => '<div id="vp_' + u.peer_id + '" style="display:flex;align-items:center;justify-content:space-between;background:rgba(12,9,8,.85);border:1px solid rgba(196,82,42,.3);border-radius:8px;padding:6px 10px;margin-top:5px"><span style="font-size:12px;font-weight:700;color:#fff">\ud83c\udfa7 ' + u.nick + '</span><span style="font-size:11px;color:' + (u.muted ? '#f87171' : '#4ade80') + '">' + (u.muted ? '\ud83d\udd07 \u041c\u044c\u044e\u0442' : '\ud83d\udd0a \u0412 \u044d\u0444\u0438\u0440\u0435') + '</span></div>').join('');
      }
    }catch(e){}
  }

  window.renderTeamRoster = function(){
    const box = document.getElementById('voiceTeamRoster');
    if(!box) return;
    const team = JSON.parse(localStorage.getItem('sachelko_team_roster') || '[]');
    if(!team.length){ box.innerHTML = '<div class="muted" style="font-size:12px">\u0414\u043e\u0431\u0430\u0432\u044c\u0442\u0435 \u0442\u0438\u043c\u043c\u0435\u0439\u0442\u043e\u0432 (до 5 чел.) и отправьте им приватную ссылку.</div>'; return; }
    box.innerHTML = team.map((m, i) => '<div style="display:flex;align-items:center;justify-content:space-between;background:rgba(12,9,8,.85);border:1px solid rgba(196,82,42,.28);border-radius:8px;padding:7px 10px;margin-bottom:5px"><div><b style="color:#ff9e7d;font-size:13px">' + m.name + '</b> <span style="font-size:11px;color:#b59d92">(' + (m.role || '\u0422\u0438\u043c\u043c\u0435\u0439\u0442') + ')</span></div><div style="display:flex;gap:6px"><button type="button" class="btn btn-sm btn-on" onclick="copyVoiceInviteLink(\'raid\')">\ud83d\udd17 \u041f\u043e\u0437\u0432\u0430\u0442\u044c</button><button type="button" class="btn btn-sm btn-off" onclick="delTeamMember(' + i + ')">\u2715</button></div></div>').join('');
  };
  window.addTeamMember = function(){
    const n = (document.getElementById('tmNameInp')?.value || '').trim();
    const r = (document.getElementById('tmRoleInp')?.value || '').trim();
    if(!n) return;
    const team = JSON.parse(localStorage.getItem('sachelko_team_roster') || '[]');
    team.push({name: n, role: r}); localStorage.setItem('sachelko_team_roster', JSON.stringify(team));
    document.getElementById('tmNameInp').value = ''; document.getElementById('tmRoleInp').value = '';
    window.renderTeamRoster();
  };
  window.delTeamMember = function(i){
    const team = JSON.parse(localStorage.getItem('sachelko_team_roster') || '[]');
    team.splice(i, 1); localStorage.setItem('sachelko_team_roster', JSON.stringify(team));
    window.renderTeamRoster();
  };

  function mountVoiceTab(){
    const nav = document.querySelector('nav');
    if(!nav || document.getElementById('navVoiceBtn')) return;
    const btn = document.createElement('button');
    btn.id = 'navVoiceBtn'; btn.type = 'button'; btn.textContent = '\ud83c\udfa7 \u0412\u041e\u0419\u0421 / \u0422\u0418\u041c\u0410';
    btn.onclick = ()=>{ document.querySelectorAll('nav button').forEach(b => b.classList.remove('active')); btn.classList.add('active'); document.querySelectorAll('.page').forEach(p => p.classList.remove('active')); document.getElementById('p-voice').classList.add('active'); };
    const bTrk = Array.from(nav.querySelectorAll('button')).find(b => (b.textContent||'').toLowerCase().includes('\u0442\u0440\u0435\u043a\u0435\u0440'));
    if(bTrk && bTrk.nextSibling) nav.insertBefore(btn, bTrk.nextSibling); else nav.appendChild(btn);

    const mPriv = location.pathname.match(/^\/voice\/([a-zA-Z0-9_-]+)\/([a-zA-Z0-9_-]+)/);
    if(mPriv) localStorage.setItem('sachelko_team_key', mPriv[1]);

    const savedNick = localStorage.getItem('sachelko_voice_nick') || 'Sachelko';
    const roomsHtml = ROOMS.map(r => '<div style="background:rgba(15,11,9,.85);border:1px solid rgba(196,82,42,.3);border-radius:10px;padding:10px;margin-bottom:8px"><div style="display:flex;align-items:center;justify-content:space-between;gap:8px"><span style="font-weight:800;font-size:13px;color:#f4e4dc">' + r.name + '</span><div style="display:flex;gap:6px"><button type="button" class="btn btn-sm btn-off" onclick="copyVoiceInviteLink(\'' + r.id + '\')">\ud83d\udd17</button><button type="button" class="btn btn-sm btn-on" onclick="joinVoiceRoom(\'' + r.id + '\')">\u0412\u043e\u0439\u0442\u0438</button></div></div><div id="rm_members_' + r.id + '"></div></div>').join('');
    const page = document.createElement('div');
    page.id = 'p-voice'; page.className = 'page';
    page.innerHTML = '<div class="card"><h2>\ud83c\udfa7 \u041f\u0440\u0438\u0432\u0430\u0442\u043d\u044b\u0435 \u043a\u0430\u043d\u0430\u043b\u044b \u0442\u0438\u043c\u044b</h2><div style="display:flex;gap:6px;margin-bottom:10px;flex-wrap:wrap"><input id="voiceNickInp" class="inp" style="flex:1;min-width:120px;margin:0" value="' + savedNick + '" placeholder="\u0412\u0430\u0448 \u043d\u0438\u043a"><button type="button" class="btn btn-sm btn-blue" onclick="copyVoiceInviteLink()">\ud83d\udd17 \u041f\u0440\u0438\u0433\u043b\u0430\u0441\u0438\u0442\u044c \u0432 \u0442\u0438\u043c\u0443</button></div><div id="voiceInviteStatus" style="font-size:11px;color:#4ade80;margin-bottom:6px"></div>' + roomsHtml + '<div id="voiceActiveBar" style="display:none;gap:6px;flex-wrap:wrap;margin-top:8px"><button id="vMicBtn" type="button" class="btn btn-sm btn-on" onclick="toggleVoiceMic()">\ud83c\udf99\ufe0f \u041c\u0438\u043a\u0440. \u0412\u041a\u041b</button><button id="vDeafBtn" type="button" class="btn btn-sm btn-off" onclick="toggleVoiceDeafen()">\ud83c\udfa7 \u0417\u0432\u0443\u043a \u0412\u041a\u041b</button><button type="button" class="btn btn-sm btn-off" style="border-color:#ef4444;color:#f87171" onclick="leaveVoiceRoom()">\ud83d\udcde \u0412\u044b\u0439\u0442\u0438</button></div></div><div class="card"><h2>\ud83d\udd10 \u041a\u043e\u0434 \u0434\u043e\u0441\u0442\u0443\u043f\u0430 \u0442\u0438\u043c\u044b \u0438 \u0441\u043e\u0441\u0442\u0430\u0432</h2><div style="display:flex;gap:6px;margin-bottom:8px"><input id="teamKeyInp" class="inp" style="margin:0;flex:1;font-family:monospace" value="' + getTeamKey() + '" placeholder="\u041a\u043e\u0434 \u0442\u0438\u043c\u044b (clan_...)"><button type="button" class="btn btn-sm btn-off" onclick="applyTeamKeyManual()">\ud83d\udd11 \u041f\u0440\u0438\u043c\u0435\u043d\u0438\u0442\u044c</button></div><div style="display:flex;gap:6px;margin-bottom:10px;flex-wrap:wrap"><input id="tmNameInp" class="inp" style="flex:1;min-width:110px;margin:0" placeholder="\u041d\u0438\u043a \u0434\u0440\u0443\u0433\u0430"><input id="tmRoleInp" class="inp" style="width:115px;margin:0" placeholder="\u0420\u043e\u043b\u044c"><button type="button" class="btn btn-on" onclick="addTeamMember()">\u2795 \u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c</button></div><div id="voiceTeamRoster"></div></div>';
    document.body.appendChild(page);
    window.renderTeamRoster();

    setInterval(pollVoice, 1500);
    if(mPriv){ btn.click(); setTimeout(()=>window.joinVoiceRoom(mPriv[2]), 500); }
  }
  setTimeout(mountVoiceTab, 550);
})();


(function(){
  if(document.getElementById('sachelkoVoiceDiscordSfx')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoVoiceDiscordSfx';
  document.body.appendChild(mk);

  // ?????????? ?????? ?????? ?????, ?????? ? ????? ??? ? Discord (0 ?????? ?? SSD)
  window.playVoiceSfx = function(type){
    try{
      const Ctx = window.AudioContext || window.webkitAudioContext;
      const ctx = new Ctx();
      const now = ctx.currentTime;
      const playTone = (freq, start, dur, vol) => {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = 'sine';
        osc.frequency.setValueAtTime(freq, now + start);
        gain.gain.setValueAtTime(0.001, now + start);
        gain.gain.exponentialRampToValueAtTime(vol, now + start + 0.015);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + start + dur);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start(now + start);
        osc.stop(now + start + dur + 0.02);
      };
      if(type === 'join'){ playTone(440, 0, 0.12, 0.36); playTone(659.25, 0.09, 0.15, 0.38); }
      else if(type === 'leave'){ playTone(523.25, 0, 0.12, 0.36); playTone(349.23, 0.09, 0.16, 0.38); }
      else if(type === 'mute'){ playTone(310, 0, 0.08, 0.32); playTone(240, 0.06, 0.09, 0.30); }
      else if(type === 'unmute'){ playTone(380, 0, 0.08, 0.32); playTone(540, 0.06, 0.09, 0.34); }
    }catch(e){}
  };

  // ??????????? ??????? ?????, ??????, ????? ? ????? ??? ????????? ?????????????
  const _origJoin = window.joinVoiceRoom;
  if(_origJoin){
    window.joinVoiceRoom = async function(r){
      await _origJoin(r);
      window.playVoiceSfx('join');
    };
  }
  const _origLeave = window.leaveVoiceRoom;
  if(_origLeave){
    window.leaveVoiceRoom = async function(silent){
      if(!silent) window.playVoiceSfx('leave');
      await _origLeave(silent);
    };
  }
  const _origMic = window.toggleVoiceMic;
  if(_origMic){
    window.toggleVoiceMic = function(){
      _origMic();
      const btn = document.getElementById('vMicBtn');
      const isOff = btn && btn.textContent.includes('\u0412\u042b\u041a\u041b');
      window.playVoiceSfx(isOff ? 'mute' : 'unmute');
    };
  }
  const _origDeaf = window.toggleVoiceDeafen;
  if(_origDeaf){
    window.toggleVoiceDeafen = function(){
      _origDeaf();
      const btn = document.getElementById('vDeafBtn');
      const isOff = btn && btn.textContent.includes('\u0412\u042b\u041a\u041b');
      window.playVoiceSfx(isOff ? 'mute' : 'unmute');
    };
  }

  // ???????? ?????????? ??? ?????/?????? ????????? ? ???????? ????? + ??????? ?????????? ?????? "?? 5 ???."
  let prevPeerCount = -1;
  setInterval(()=>{
    const roster = document.getElementById('voiceTeamRoster');
    if(roster && roster.innerHTML.includes('?? 5 ???.')){
      roster.innerHTML = roster.innerHTML.replace('(?? 5 ???.)', '(??? ?????? ?? ??????????)');
    }
    const activeBar = document.getElementById('voiceActiveBar');
    if(activeBar && activeBar.style.display !== 'none'){
      const curCount = document.querySelectorAll('[id^="vp_"]').length;
      if(prevPeerCount >= 0 && curCount > prevPeerCount) window.playVoiceSfx('join');
      else if(prevPeerCount >= 0 && curCount < prevPeerCount) window.playVoiceSfx('leave');
      prevPeerCount = curCount;
    } else {
      prevPeerCount = -1;
    }
  }, 1000);
})();

(function(){
  if(document.getElementById('sachelkoVoiceAudioSettings')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoVoiceAudioSettings';
  document.body.appendChild(mk);

  let testStream = null;
  let testCtx = null;
  let testActive = false;

  window.loadAudioDevicesList = async function(){
    try{
      const devs = await navigator.mediaDevices.enumerateDevices();
      const micSel = document.getElementById('voiceMicSelect');
      const spkSel = document.getElementById('voiceSpkSelect');
      if(!micSel || !spkSel) return;
      const savedMic = localStorage.getItem('sachelko_mic_id') || '';
      const savedSpk = localStorage.getItem('sachelko_spk_id') || '';
      const mics = devs.filter(d => d.kind === 'audioinput');
      const spks = devs.filter(d => d.kind === 'audiooutput');
      micSel.innerHTML = '<option value="">\u041f\u043e \u0443\u043c\u043e\u043b\u0447\u0430\u043d\u0438\u044e (\u0421\u0438\u0441\u0442\u0435\u043c\u043d\u044b\u0439)</option>' +
        mics.map((m, i) => `<option value="${m.deviceId}" ${m.deviceId===savedMic?'selected':''}>${m.label || ('\u041c\u0438\u043a\u0440\u043e\u0444\u043e\u043d ' + (i+1))}</option>`).join('');
      spkSel.innerHTML = '<option value="">\u041f\u043e \u0443\u043c\u043e\u043b\u0447\u0430\u043d\u0438\u044e (\u041d\u0430\u0443\u0448\u043d\u0438\u043a\u0438)</option>' +
        spks.map((s, i) => `<option value="${s.deviceId}" ${s.deviceId===savedSpk?'selected':''}>${s.label || ('\u0414\u0438\u043d\u0430\u043c\u0438\u043a\u0438 ' + (i+1))}</option>`).join('');
    }catch(e){}
  };

  window.saveAudioSettings = function(){
    const micId = document.getElementById('voiceMicSelect')?.value || '';
    const spkId = document.getElementById('voiceSpkSelect')?.value || '';
    const outVol = document.getElementById('voiceOutVol')?.value || '100';
    localStorage.setItem('sachelko_mic_id', micId);
    localStorage.setItem('sachelko_spk_id', spkId);
    localStorage.setItem('sachelko_out_vol', outVol);
    document.querySelectorAll('audio').forEach(a => {
      a.volume = Math.min(1, parseInt(outVol, 10) / 100);
      if(spkId && typeof a.setSinkId === 'function'){ a.setSinkId(spkId).catch(()=>{}); }
    });
  };

  window.toggleMicLoopbackTest = async function(){
    const btn = document.getElementById('micTestBtn');
    const bar = document.getElementById('micTestLevelBar');
    const st = document.getElementById('micTestStatus');
    if(testActive){
      testActive = false;
      if(testStream){ testStream.getTracks().forEach(t => t.stop()); testStream = null; }
      if(testCtx){ try{ testCtx.close(); }catch(e){} testCtx = null; }
      if(btn){ btn.textContent = '\ud83c\udf99\ufe0f \u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u043c\u0438\u043a\u0440\u043e\u0444\u043e\u043d (\u042d\u0445\u043e)'; btn.className = 'btn btn-sm btn-on'; }
      if(bar) bar.style.width = '0%';
      if(st) st.textContent = '';
      return;
    }
    try{
      const micId = localStorage.getItem('sachelko_mic_id') || '';
      const constraints = { audio: micId ? { deviceId: { exact: micId }, echoCancellation: false, noiseSuppression: true } : { echoCancellation: false, noiseSuppression: true } };
      testStream = await navigator.mediaDevices.getUserMedia(constraints);
      window.loadAudioDevicesList();
      const Ctx = window.AudioContext || window.webkitAudioContext;
      testCtx = new Ctx();
      const src = testCtx.createMediaStreamSource(testStream);
      const analyser = testCtx.createAnalyser();
      analyser.fftSize = 256;
      // Небольшая задержка 0.18с, чтобы слышать свой голос чётко без акустического свиста
      const delay = testCtx.createDelay();
      delay.delayTime.value = 0.18;
      src.connect(analyser);
      src.connect(delay);
      delay.connect(testCtx.destination);

      testActive = true;
      if(btn){ btn.textContent = '\u23f9 \u041e\u0441\u0442\u0430\u043d\u043e\u0432\u0438\u0442\u044c \u043f\u0440\u043e\u0432\u0435\u0440\u043a\u0443'; btn.className = 'btn btn-sm btn-off'; }
      if(st){ st.textContent = '\u2705 \u0413\u043e\u0432\u043e\u0440\u0438\u0442\u0435 \u2014 \u0432\u044b \u0441\u043b\u044b\u0448\u0438\u0442\u0435 \u0441\u0435\u0431\u044f \u0442\u0430\u043a \u0436\u0435, \u043a\u0430\u043a \u0438 \u0442\u0438\u043c\u043c\u0435\u0439\u0442\u044b!'; st.style.color = '#4ade80'; }

      const data = new Uint8Array(analyser.frequencyBinCount);
      const tick = ()=>{
        if(!testActive) return;
        analyser.getByteFrequencyData(data);
        let sum = 0;
        for(let i=0;i<data.length;i++) sum += data[i];
        const pct = Math.min(100, Math.round((sum / data.length) * 2.4));
        if(bar) bar.style.width = pct + '%';
        requestAnimationFrame(tick);
      };
      tick();
    }catch(err){
      if(st){ st.textContent = '\u274c \u041e\u0448\u0438\u0431\u043a\u0430 \u043c\u0438\u043a\u0440\u043e\u0444\u043e\u043d\u0430: ' + err.message; st.style.color = '#f87171'; }
    }
  };

  function mountAudioSettingsCard(){
    const voicePage = document.getElementById('p-voice');
    if(!voicePage || document.getElementById('voiceAudioSettingsCard')) return;
    const savedVol = localStorage.getItem('sachelko_out_vol') || '100';
    const card = document.createElement('div');
    card.id = 'voiceAudioSettingsCard';
    card.className = 'card';
    card.style.gridColumn = '1 / -1';
    card.innerHTML =
      '<h2>\ud83c\udf9a\ufe0f \u041d\u0430\u0441\u0442\u0440\u043e\u0439\u043a\u0430 \u0437\u0432\u0443\u043a\u0430 \u0438 \u043f\u0440\u043e\u0432\u0435\u0440\u043a\u0430 \u043c\u0438\u043a\u0440\u043e\u0444\u043e\u043d\u0430</h2>' +
      '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin-bottom:10px">' +
        '<div><div class="muted" style="font-size:11px;margin-bottom:4px">\ud83c\udf99\ufe0f \u041c\u0438\u043a\u0440\u043e\u0444\u043e\u043d (\u0412\u0432\u043e\u0434):</div><select id="voiceMicSelect" class="inp" style="margin:0;width:100%" onchange="saveAudioSettings()"></select></div>' +
        '<div><div class="muted" style="font-size:11px;margin-bottom:4px">\ud83c\udfa7 \u041d\u0430\u0443\u0448\u043d\u0438\u043a\u0438 (\u0412\u044b\u0432\u043e\u0434):</div><select id="voiceSpkSelect" class="inp" style="margin:0;width:100%" onchange="saveAudioSettings()"></select></div>' +
        '<div><div class="muted" style="font-size:11px;margin-bottom:4px">\ud83d\udd0a \u0413\u0440\u043e\u043c\u043a\u043e\u0441\u0442\u044c \u0442\u0438\u043c\u043c\u0435\u0439\u0442\u043e\u0432: <b id="voiceOutVolLbl">' + savedVol + '%</b></div><input id="voiceOutVol" type="range" min="0" max="100" value="' + savedVol + '" style="width:100%;accent-color:#e85d2a;margin-top:8px" oninput="document.getElementById(\'voiceOutVolLbl\').textContent=this.value+\'%\';saveAudioSettings()"></div>' +
      '</div>' +
      '<div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">' +
        '<button id="micTestBtn" type="button" class="btn btn-sm btn-on" onclick="toggleMicLoopbackTest()">\ud83c\udf99\ufe0f \u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u043c\u0438\u043a\u0440\u043e\u0444\u043e\u043d (\u042d\u0445\u043e)</button>' +
        '<div style="flex:1;min-width:140px;height:10px;background:#0a0706;border:1px solid rgba(196,82,42,.35);border-radius:6px;overflow:hidden"><div id="micTestLevelBar" style="width:0%;height:100%;background:linear-gradient(90deg,#22c55e,#eab308,#ef4444);transition:width 0.08s"></div></div>' +
      '</div>' +
      '<div id="micTestStatus" style="font-size:11px;margin-top:6px"></div>';
    voicePage.appendChild(card);
    window.loadAudioDevicesList();
  }

  setTimeout(mountAudioSettingsCard, 800);
  setInterval(mountAudioSettingsCard, 1500);
})();



(function(){
  if(document.getElementById('sachelkoUnifiedKrispAudio')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoUnifiedKrispAudio';
  document.body.appendChild(mk);

  window.getMicGainVal = ()=> (parseInt(localStorage.getItem('sachelko_mic_gain') || '100', 10) || 100) / 100.0;
  window.setMicGainVal = (v)=>{
    localStorage.setItem('sachelko_mic_gain', String(v));
    const l = document.getElementById('voiceMicGainLbl'); if(l) l.textContent = v + '%';
    if(window._dspGain) window._dspGain.gain.value = v / 100.0;
  };
  window.setNoiseGateVal = (v)=>{
    localStorage.setItem('sachelko_noise_gate', String(v));
    const l = document.getElementById('voiceGateLbl'); if(l) l.textContent = v + '%';
  };
  window.getNoiseMode = ()=> localStorage.getItem('sachelko_noise_mode') || 'krisp';
  window.setNoiseMode = (m)=>{
    localStorage.setItem('sachelko_noise_mode', m);
    if(window._dspHp && window._dspLp){
      window._dspHp.frequency.value = (m === 'krisp') ? 105 : 10;
      window._dspLp.frequency.value = (m === 'krisp') ? 7500 : 20000;
    }
  };
  window.setPeerLocalVolume = (pid, pct)=>{
    const map = JSON.parse(localStorage.getItem('sachelko_peer_vols') || '{}');
    map[pid] = parseInt(pct, 10); localStorage.setItem('sachelko_peer_vols', JSON.stringify(map));
    const au = document.getElementById('au_' + pid);
    const gv = (parseInt(localStorage.getItem('sachelko_out_vol') || '100', 10) || 100) / 100.0;
    if(au) au.volume = Math.min(1, Math.max(0, (pct / 100.0) * gv));
    const lbl = document.getElementById('pvol_lbl_' + pid); if(lbl) lbl.textContent = pct + '%';
  };

  if(navigator.mediaDevices && navigator.mediaDevices.getUserMedia){
    const rawGUM = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices.getUserMedia = async function(constraints){
      const mode = window.getNoiseMode();
      if(constraints && constraints.audio){
        const a = typeof constraints.audio === 'object' ? Object.assign({}, constraints.audio) : {};
        a.noiseSuppression = (mode !== 'off');
        a.echoCancellation = (mode !== 'off');
        a.autoGainControl = (mode === 'krisp');
        constraints = Object.assign({}, constraints, { audio: a });
      }
      const stream = await rawGUM(constraints);
      if(!constraints || !constraints.audio) return stream;
      try{
        const Ctx = window.AudioContext || window.webkitAudioContext;
        const ctx = new Ctx();
        if(ctx.state === 'suspended') await ctx.resume();
        const src = ctx.createMediaStreamSource(stream);
        const hp = ctx.createBiquadFilter(); hp.type = 'highpass'; hp.frequency.value = (mode === 'krisp') ? 105 : 10;
        const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = (mode === 'krisp') ? 7500 : 20000;
        const comp = ctx.createDynamicsCompressor(); comp.threshold.value = -24; comp.ratio.value = 4;
        const analyser = ctx.createAnalyser(); analyser.fftSize = 256;
        const gate = ctx.createGain(); gate.gain.value = 1.0;
        const micGain = ctx.createGain(); micGain.gain.value = window.getMicGainVal();
        const dest = ctx.createMediaStreamDestination();

        window._dspHp = hp; window._dspLp = lp; window._dspGain = micGain;
        src.connect(hp); hp.connect(lp); lp.connect(comp); comp.connect(analyser); analyser.connect(gate); gate.connect(micGain); micGain.connect(dest);

        const data = new Uint8Array(analyser.frequencyBinCount);
        let holdUntil = 0, alive = true;
        const tick = ()=>{
          if(!alive) return;
          analyser.getByteFrequencyData(data);
          let s = 0; for(let i=0;i<data.length;i++) s += data[i];
          const lvl = Math.min(100, (s / data.length) * 2.5);
          const th = (mode === 'off') ? 0 : (parseInt(localStorage.getItem('sachelko_noise_gate') || '12', 10) || 0);
          const now = performance.now();
          if(th <= 0 || lvl >= th) holdUntil = now + 240;
          gate.gain.setTargetAtTime(now <= holdUntil ? 1.0 : 0.0, ctx.currentTime, 0.02);
          requestAnimationFrame(tick);
        };
        tick();

        const out = dest.stream;
        const tr = out.getTracks()[0];
        const stop0 = tr.stop.bind(tr);
        tr.stop = ()=>{ alive = false; try{ stream.getTracks().forEach(t=>t.stop()); }catch(e){} try{ ctx.close(); }catch(e){} stop0(); };
        return out;
      }catch(e){ return stream; }
    };
  }

  setInterval(()=>{
    const card = document.getElementById('voiceAudioSettingsCard');
    if(card){
      const grid = card.querySelector('div');
      if(grid && !document.getElementById('krispModeWrap')){
        const cur = window.getNoiseMode();
        const w = document.createElement('div'); w.id = 'krispModeWrap';
        w.innerHTML = '<div class="muted" style="font-size:11px;margin-bottom:4px">\ud83e\udde0 \u0428\u0443\u043c\u043e\u043f\u043e\u0434\u0430\u0432 (Krisp):</div>' +
          '<select class="inp" style="margin:0;width:100%" onchange="setNoiseMode(this.value)">' +
          '<option value="krisp" ' + (cur==='krisp'?'selected':'') + '>\ud83e\udde0 Krisp AI-\u0444\u0438\u043b\u044c\u0442\u0440</option>' +
          '<option value="std" ' + (cur==='std'?'selected':'') + '>\ud83d\udee1\ufe0f \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442</option>' +
          '<option value="off" ' + (cur==='off'?'selected':'') + '>\u26aa \u0412\u044b\u043a\u043b\u044e\u0447\u0435\u043d</option></select>';
        grid.appendChild(w);
      }
      if(grid && !document.getElementById('voiceMicGainWrap')){
        const mg = localStorage.getItem('sachelko_mic_gain') || '100';
        const d1 = document.createElement('div'); d1.id = 'voiceMicGainWrap';
        d1.innerHTML = '<div class="muted" style="font-size:11px;margin-bottom:4px">\ud83c\udf99\ufe0f \u0413\u0440\u043e\u043c\u043a\u043e\u0441\u0442\u044c \u043c\u0438\u043a\u0440\u043e\u0444\u043e\u043d\u0430: <b id="voiceMicGainLbl">' + mg + '%</b></div><input type="range" min="0" max="200" value="' + mg + '" style="width:100%;accent-color:#e85d2a;margin-top:8px" oninput="setMicGainVal(this.value)">';
        grid.appendChild(d1);
      }
      if(grid && !document.getElementById('voiceGateWrap')){
        const gt = localStorage.getItem('sachelko_noise_gate') || '12';
        const d2 = document.createElement('div'); d2.id = 'voiceGateWrap';
        d2.innerHTML = '<div class="muted" style="font-size:11px;margin-bottom:4px">\ud83d\udee1\ufe0f \u041f\u043e\u0440\u043e\u0433 \u0433\u0435\u0439\u0442\u0430: <b id="voiceGateLbl">' + gt + '%</b></div><input type="range" min="0" max="80" value="' + gt + '" style="width:100%;accent-color:#e85d2a;margin-top:8px" oninput="setNoiseGateVal(this.value)">';
        grid.appendChild(d2);
      }
    }
  }, 600);
})();


(function(){
  if(document.getElementById('sachelkoUiButtonClickSfx')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoUiButtonClickSfx';
  document.body.appendChild(mk);

  let uiAudioCtx = null;
  window.playUiClickSfx = function(isNav){
    try{
      if(!uiAudioCtx){
        const Ctx = window.AudioContext || window.webkitAudioContext;
        uiAudioCtx = new Ctx();
      }
      if(uiAudioCtx.state === 'suspended') uiAudioCtx.resume();
      const now = uiAudioCtx.currentTime;
      const osc = uiAudioCtx.createOscillator();
      const gain = uiAudioCtx.createGain();
      osc.type = isNav ? 'triangle' : 'sine';
      osc.frequency.setValueAtTime(isNav ? 680 : 820, now);
      osc.frequency.exponentialRampToValueAtTime(isNav ? 420 : 520, now + 0.025);
      gain.gain.setValueAtTime(0.001, now);
      gain.gain.exponentialRampToValueAtTime(isNav ? 0.07 : 0.055, now + 0.004);
      gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.028);
      osc.connect(gain);
      gain.connect(uiAudioCtx.destination);
      osc.start(now);
      osc.stop(now + 0.03);
    }catch(e){}
  };

  document.addEventListener('click', (e)=>{
    const btn = e.target && e.target.closest('button');
    if(!btn) return;
    // ?? ????????? ???? ?? ??????? ?????, ? ??????? ???? ???? ??????? Discord-????
    if(['vMicBtn', 'vDeafBtn'].includes(btn.id)) return;
    const oc = (btn.getAttribute('onclick') || '');
    if(oc.includes('joinVoiceRoom') || oc.includes('leaveVoiceRoom')) return;
    const isNav = !!btn.closest('nav');
    window.playUiClickSfx(isNav);
  }, true);
})();


(function(){
  if(document.getElementById('sachelkoKeySteamBindSync')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoKeySteamBindSync';
  document.body.appendChild(mk);

  async function pullSteamByActiveKey(){
    const tok = localStorage.getItem('sachelko_tok') || '';
    if(!tok) return;
    try{
      const r = await fetch('/api/phone_pin', {headers: {'X-Auth-Token': tok, 'X-Steam-Id': localStorage.getItem('sachelko_my_steamid') || ''}});
      const j = await r.json();
      if(j && j.steamid && /^\d{17}$/.test(j.steamid)){
        localStorage.setItem('sachelko_my_steamid', j.steamid);
        window._mySteamId64 = j.steamid;
        if(j.persona && !j.persona.startsWith('Player_')){
          localStorage.setItem('sachelko_voice_nick', j.persona);
          const inp = document.getElementById('voiceNickInp');
          if(inp) inp.value = j.persona;
        }
        const row = document.getElementById('rbSteamIdRow');
        if(row && row.dataset.lockedSid !== j.steamid){
          row.dataset.lockedSid = j.steamid;
          row.innerHTML = '<div style="font-size:11px;color:#c7a99b;margin-bottom:4px">\ud83c\udfae \u0412\u0430\u0448 SteamID64 (\u043f\u0440\u0438\u0432\u044f\u0437\u0430\u043d \u043a \u043a\u043b\u044e\u0447\u0443):</div>' +
            '<div style="display:flex;align-items:center;justify-content:space-between;gap:6px;background:#0a0706;border:1px solid rgba(196,82,42,.35);border-radius:7px;padding:5px 8px">' +
            '<span style="font-family:monospace;font-size:12px;color:#ff9e7d;font-weight:700">' + j.steamid + '</span>' +
            '<button type="button" class="btn btn-sm btn-off" style="padding:2px 7px;font-size:10px" onclick="navigator.clipboard.writeText(\'' + j.steamid + '\');this.textContent=\'\u2705\';setTimeout(()=>this.textContent=\'\ud83d\udccb\',1000)">\ud83d\udccb</button></div>';
        }
      }
    }catch(e){}
  }

  setTimeout(pullSteamByActiveKey, 600);
  setInterval(pullSteamByActiveKey, 3000);
})();

(function(){
  if(document.getElementById('sachelkoMyStatsAndBurgerSid')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoMyStatsAndBurgerSid';
  document.body.appendChild(mk);

  window.ensureBurgerSteamRow = async function(){
    const phoneBox = document.getElementById('rbPhoneContent');
    if(!phoneBox) return;

    let sid = localStorage.getItem('sachelko_my_steamid') || '';
    if(!/^\d{17}$/.test(sid)){
      try{
        const tok = localStorage.getItem('sachelko_tok') || '';
        const r = await fetch('/api/phone_pin', {headers: tok ? {'X-Auth-Token': tok} : {}});
        const j = await r.json();
        if(j && j.steamid && /^\d{17}$/.test(j.steamid)){
          sid = j.steamid;
          localStorage.setItem('sachelko_my_steamid', sid);
          if(j.persona && !j.persona.startsWith('Player_')) localStorage.setItem('sachelko_voice_nick', j.persona);
        }
      }catch(e){}
    }

    let row = document.getElementById('rbSteamIdRow');
    if(!row){
      row = document.createElement('div');
      row.id = 'rbSteamIdRow';
      row.style.cssText = 'margin-top:10px;padding-top:8px;border-top:1px solid rgba(196,82,42,.3)';
      phoneBox.appendChild(row);
    }

    const dispSid = /^\d{17}$/.test(sid) ? sid : '\u041d\u0435 \u043f\u0440\u0438\u0432\u044f\u0437\u0430\u043d';
    if(row.dataset.renderedSid !== dispSid){
      row.dataset.renderedSid = dispSid;
      row.innerHTML = '<div style="font-size:11px;color:#c7a99b;margin-bottom:4px">\ud83c\udfae \u0412\u0430\u0448 SteamID64:</div>' +
        '<div style="display:flex;align-items:center;justify-content:space-between;gap:6px;background:#0a0706;border:1px solid rgba(196,82,42,.4);border-radius:7px;padding:6px 8px">' +
        '<span style="font-family:monospace;font-size:12px;color:#ff9e7d;font-weight:800;user-select:all">' + dispSid + '</span>' +
        (/^\d{17}$/.test(sid)
          ? '<button type="button" class="btn btn-sm btn-off" style="padding:2px 8px;font-size:11px" onclick="navigator.clipboard.writeText(\'' + sid + '\');this.textContent=\'\u2705\';setTimeout(()=>this.textContent=\'\ud83d\udccb\',1000)">\ud83d\udccb</button>'
          : '<button type="button" class="btn btn-sm btn-on" style="padding:2px 8px;font-size:10px;background:#16a34a" onclick="location.href=\'/auth/steam\'">Steam</button>') +
        '</div>';
    }
  };

  window.loadMyPersonalRustStats = async function(){
    const out = document.getElementById('myPersonalRustStatsBody');
    if(!out) return;
    let sid = localStorage.getItem('sachelko_my_steamid') || '';
    if(!/^\d{17}$/.test(sid)){
      await window.ensureBurgerSteamRow();
      sid = localStorage.getItem('sachelko_my_steamid') || '';
    }
    if(!/^\d{17}$/.test(sid)){
      out.innerHTML = '<div class="muted" style="font-size:12px">\u041f\u0440\u0438\u0432\u044f\u0436\u0438\u0442\u0435 Steam \u0432 \u043c\u0435\u043d\u044e \u2630, \u0447\u0442\u043e\u0431\u044b \u0432\u0438\u0434\u0435\u0442\u044c \u0441\u0432\u043e\u044e \u0441\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0443 Rust.</div>';
      return;
    }
    out.innerHTML = '<div class="muted" style="font-size:12px">\u23f3 \u0417\u0430\u0433\u0440\u0443\u0436\u0430\u044e \u0441\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0443 \u0434\u043b\u044f ' + sid + '...</div>';
    try{
      const r = await fetch('/api/ruststats/' + sid);
      const j = await r.json();
      const nick = localStorage.getItem('sachelko_voice_nick') || j.personaname || sid;
      const hrs = j.hours !== undefined ? j.hours + ' \u0447.' : (j.playtime_hours !== undefined ? j.playtime_hours + ' \u0447.' : '\u0421\u043a\u0440\u044b\u0442\u043e');
      const kills = j.kills !== undefined ? j.kills : (j.pvp_kills !== undefined ? j.pvp_kills : '\u2014');
      const deaths = j.deaths !== undefined ? j.deaths : '\u2014';
      const kd = (typeof kills === 'number' && typeof deaths === 'number' && deaths > 0) ? (kills / deaths).toFixed(2) : (j.kd || '\u2014');
      const hs = j.headshots !== undefined ? j.headshots : '\u2014';

      out.innerHTML =
        '<div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;margin-bottom:8px">' +
          '<div><b style="color:#ff9e7d;font-size:14px">' + nick + '</b> <span style="font-family:monospace;font-size:11px;color:#b59d92">(' + sid + ')</span></div>' +
          '<a href="https://steamcommunity.com' + sid + '" target="_blank" class="btn btn-sm btn-off" style="text-decoration:none;font-size:11px">\ud83c\udfae \u041f\u0440\u043e\u0444\u0438\u043b\u044c Steam</a>' +
        '</div>' +
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:8px">' +
          '<div style="background:rgba(12,9,8,.88);border:1px solid rgba(196,82,42,.3);border-radius:8px;padding:8px;text-align:center"><div class="muted" style="font-size:10px">\u23f1 \u0427\u0410\u0421\u042b \u0412 RUST</div><div style="font-size:15px;font-weight:900;color:#fff;margin-top:2px">' + hrs + '</div></div>' +
          '<div style="background:rgba(12,9,8,.88);border:1px solid rgba(196,82,42,.3);border-radius:8px;padding:8px;text-align:center"><div class="muted" style="font-size:10px">\ud83d\udc80 K/D</div><div style="font-size:15px;font-weight:900;color:#4ade80;margin-top:2px">' + kd + '</div></div>' +
          '<div style="background:rgba(12,9,8,.88);border:1px solid rgba(196,82,42,.3);border-radius:8px;padding:8px;text-align:center"><div class="muted" style="font-size:10px">\u2694\ufe0f \u0423\u0411\u0418\u0419\u0421\u0422\u0412\u0410</div><div style="font-size:15px;font-weight:900;color:#ff9e7d;margin-top:2px">' + kills + '</div></div>' +
          '<div style="background:rgba(12,9,8,.88);border:1px solid rgba(196,82,42,.3);border-radius:8px;padding:8px;text-align:center"><div class="muted" style="font-size:10px">\ud83c\udfaf \u0425\u0415\u0414\u0428\u041e\u0422\u042b</div><div style="font-size:15px;font-weight:900;color:#fbbf24;margin-top:2px">' + hs + '</div></div>' +
        '</div>';
    }catch(e){
      out.innerHTML = '<div class="muted" style="font-size:12px">\u041d\u0435 \u0443\u0434\u0430\u043b\u043e\u0441\u044c \u0437\u0430\u0433\u0440\u0443\u0437\u0438\u0442\u044c \u0441\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0443 (\u043f\u0440\u043e\u0444\u0438\u043b\u044c Steam \u043c\u043e\u0436\u0435\u0442 \u0431\u044b\u0442\u044c \u0441\u043a\u0440\u044b\u0442).</div>';
    }
  };

  function mountMyStatsCardInTracker(){
    const trkPage = document.getElementById('p-tracker') || Array.from(document.querySelectorAll('.page')).find(p => (p.innerHTML||'').includes('\u0422\u0440\u0435\u043a\u0435\u0440 Steam'));
    if(!trkPage || document.getElementById('myPersonalRustStatsCard')) return;
    const card = document.createElement('div');
    card.id = 'myPersonalRustStatsCard';
    card.className = 'card';
    card.style.gridColumn = '1 / -1';
    card.innerHTML =
      '<div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:8px">' +
        '<h2 style="margin:0">\ud83d\udcca \u041c\u043e\u044f \u0441\u0442\u0430\u0442\u0438\u0441\u0442\u0438\u043a\u0430 Steam \u0438 Rust</h2>' +
        '<button type="button" class="btn btn-sm btn-off" onclick="loadMyPersonalRustStats()">\ud83d\udd04 \u041e\u0431\u043d\u043e\u0432\u0438\u0442\u044c</button>' +
      '</div>' +
      '<div id="myPersonalRustStatsBody"></div>';
    trkPage.insertBefore(card, trkPage.firstChild);
    window.loadMyPersonalRustStats();
  }

  setInterval(()=>{ window.ensureBurgerSteamRow(); mountMyStatsCardInTracker(); }, 900);
})();


(function(){
  if(document.getElementById('sachelkoForceSteamNickVoice')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoForceSteamNickVoice';
  document.body.appendChild(mk);

  setInterval(async ()=>{
    const inp = document.getElementById('voiceNickInp');
    const curVal = (inp ? inp.value : localStorage.getItem('sachelko_voice_nick') || '').trim();
    if(!curVal || curVal === 'Sachelko' || curVal.startsWith('Player_')){
      try{
        const tok = localStorage.getItem('sachelko_tok') || '';
        const sid = localStorage.getItem('sachelko_my_steamid') || '';
        const r = await fetch('/api/phone_pin', {headers: {'X-Auth-Token': tok, 'X-Steam-Id': sid}});
        const j = await r.json();
        if(j && j.persona && j.persona !== 'Sachelko' && !j.persona.startsWith('Player_')){
          localStorage.setItem('sachelko_voice_nick', j.persona);
          if(inp && document.activeElement !== inp) inp.value = j.persona;
        }
      }catch(e){}
    }
  }, 1200);
})();

(function(){
  if(document.getElementById('sachelkoWebRtcVoiceCoreV2')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoWebRtcVoiceCoreV2';
  document.body.appendChild(mk);

  const MY_PEER_ID = 'p_' + Math.random().toString(36).slice(2, 10);
  if(!localStorage.getItem('sachelko_team_key')){
    localStorage.setItem('sachelko_team_key', 'clan_' + Math.random().toString(36).slice(2, 10));
  }

  let curRoom = '';
  let localStream = null;
  let micMuted = false;
  let deafened = false;
  let peersConn = {};
  let iceQueues = {};
  let remoteAudios = {};

  const ROOMS = [
    { id: 'raid', name: '\ud83d\udca3 \u041e\u0441\u043d\u043e\u0432\u043d\u043e\u0439 (\u0420\u0435\u0439\u0434)' },
    { id: 'farm', name: '\ud83c\udf32 \u0424\u0430\u0440\u043c / \u041d\u0435\u0444\u0442\u044f\u043d\u043a\u0430' },
    { id: 'scout', name: '\ud83d\udc41\ufe0f \u0420\u0430\u0437\u0432\u0435\u0434\u043a\u0430 / \u0410\u0424\u041a' }
  ];

  function getTeamKey(){ return localStorage.getItem('sachelko_team_key') || ''; }
  function getMySid(){ return localStorage.getItem('sachelko_my_steamid') || ''; }
  function getMyNick(){
    const inp = document.getElementById('voiceNickInp');
    const v = (inp ? inp.value : localStorage.getItem('sachelko_voice_nick') || '').trim();
    return (v && v !== 'Sachelko') ? v : (localStorage.getItem('sachelko_voice_nick') || 'Игрок');
  }

  async function sigPost(payload){
    payload.team_key = getTeamKey();
    payload.steamid = getMySid();
    const r = await fetch('/api/voice_signal', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(payload)
    });
    return await r.json();
  }

  function createPeer(remoteId, initiator){
    if(peersConn[remoteId]) return peersConn[remoteId];
    const pc = new RTCPeerConnection({
      iceServers: [
        { urls: 'stun:stun.l.' + 'google.com:19302' },
        { urls: 'stun:stun1.l.' + 'google.com:19302' },
        { urls: 'stun:https://cloudflare.com' }
      ]
    });
    peersConn[remoteId] = pc;
    iceQueues[remoteId] = [];

    if(localStream){
      localStream.getTracks().forEach(tr => pc.addTrack(tr, localStream));
    }

    pc.onicecandidate = (e)=>{
      if(e.candidate && curRoom){
        sigPost({ action: 'send', room: curRoom, peer_id: MY_PEER_ID, to: remoteId, signal: { candidate: e.candidate } });
      }
    };

    pc.ontrack = (e)=>{
      let au = remoteAudios[remoteId];
      if(!au){
        au = document.createElement('audio');
        au.id = 'au_' + remoteId;
        au.autoplay = true;
        au.playsInline = true;
        document.body.appendChild(au);
        remoteAudios[remoteId] = au;
      }
      au.srcObject = e.streams[0];
      au.muted = deafened;
      const vols = JSON.parse(localStorage.getItem('sachelko_peer_vols') || '{}');
      const gv = (parseInt(localStorage.getItem('sachelko_out_vol') || '100', 10) || 100) / 100.0;
      const pv = (vols[remoteId] !== undefined ? vols[remoteId] : 100) / 100.0;
      au.volume = Math.min(1, Math.max(0, gv * pv));
      au.play().catch(()=>{});
    };

    pc.onconnectionstatechange = ()=>{
      if(['failed', 'closed', 'disconnected'].includes(pc.connectionState)){
        try{ pc.close(); }catch(e){}
        delete peersConn[remoteId];
        delete iceQueues[remoteId];
        if(remoteAudios[remoteId]){ try{ remoteAudios[remoteId].remove(); }catch(e){} delete remoteAudios[remoteId]; }
      }
    };

    if(initiator){
      pc.createOffer({ offerToReceiveAudio: true }).then(o => pc.setLocalDescription(o)).then(()=>{
        sigPost({ action: 'send', room: curRoom, peer_id: MY_PEER_ID, to: remoteId, signal: { sdp: pc.localDescription } });
      });
    }
    return pc;
  }

  window.joinVoiceRoom = async function(roomId){
    const sid = getMySid();
    if(!/^\d{17}$/.test(sid)){
      alert('\u0414\u043b\u044f \u0432\u0445\u043e\u0434\u0430 \u0432 \u0433\u043e\u043b\u043e\u0441\u043e\u0432\u043e\u0439 \u043a\u0430\u043d\u0430\u043b \u0441\u043d\u0430\u0447\u0430\u043b\u0430 \u043f\u0440\u0438\u0432\u044f\u0436\u0438\u0442\u0435 Steam \u0432 \u043c\u0435\u043d\u044e \u2630!');
      return;
    }
    if(curRoom === roomId) return;
    await window.leaveVoiceRoom(true);
    try{
      const micId = localStorage.getItem('sachelko_mic_id') || '';
      const audioCfg = micId ? { deviceId: { exact: micId } } : true;
      const mid = localStorage.getItem('sachelko_mic_id') || '';
      localStream = window.createFilteredMicStream ? await window.createFilteredMicStream(mid, true) : await navigator.mediaDevices.getUserMedia({ audio: audioCfg, video: false });
    }catch(err){
      alert('\u041d\u0435\u0442 \u0434\u043e\u0441\u0442\u0443\u043f\u0430 \u043a \u043c\u0438\u043a\u0440\u043e\u0444\u043e\u043d\u0443: ' + err.message);
      return;
    }
    curRoom = roomId;
    if(typeof window.playVoiceSfx === 'function') window.playVoiceSfx('join');
    updateVoiceControls();
    pollVoice();
  };

  window.leaveVoiceRoom = async function(silent){
    const oldRoom = curRoom;
    curRoom = '';
    const myNode = document.getElementById('vp_' + MY_PEER_ID);
    if(myNode) myNode.remove();
    Object.values(peersConn).forEach(pc => { try{ pc.close(); }catch(e){} });
    peersConn = {}; iceQueues = {};
    Object.values(remoteAudios).forEach(au => { try{ au.remove(); }catch(e){} });
    remoteAudios = {};
    if(localStream){ localStream.getTracks().forEach(t => t.stop()); localStream = null; }
    if(!silent){
      if(typeof window.playVoiceSfx === 'function') window.playVoiceSfx('leave');
      updateVoiceControls();
    }
    if(oldRoom){ try{ await sigPost({ action: 'leave', room: oldRoom, peer_id: MY_PEER_ID }); }catch(e){} }
  };

  window.toggleVoiceMic = function(){
    micMuted = !micMuted;
    if(localStream) localStream.getAudioTracks().forEach(t => t.enabled = !micMuted);
    if(typeof window.playVoiceSfx === 'function') window.playVoiceSfx(micMuted ? 'mute' : 'unmute');
    updateVoiceControls();
  };

  window.toggleVoiceDeafen = function(){
    deafened = !deafened;
    Object.values(remoteAudios).forEach(au => au.muted = deafened);
    if(typeof window.playVoiceSfx === 'function') window.playVoiceSfx(deafened ? 'mute' : 'unmute');
    updateVoiceControls();
  };

  function updateVoiceControls(){
    const bar = document.getElementById('voiceActiveBar');
    if(bar) bar.style.display = curRoom ? 'flex' : 'none';
    const mBtn = document.getElementById('vMicBtn');
    if(mBtn){ mBtn.textContent = micMuted ? '\ud83d\udd07 \u041c\u0438\u043a\u0440. \u0412\u042b\u041a\u041b' : '\ud83c\udf99\ufe0f \u041c\u0438\u043a\u0440. \u0412\u041a\u041b'; mBtn.className = 'btn btn-sm ' + (micMuted ? 'btn-off' : 'btn-on'); }
    const dBtn = document.getElementById('vDeafBtn');
    if(dBtn){ dBtn.textContent = deafened ? '\ud83d\udd15 \u0417\u0432\u0443\u043a \u0412\u042b\u041a\u041b' : '\ud83c\udfa7 \u0417\u0432\u0443\u043a \u0412\u041a\u041b'; }
  }

  async function pollVoice(){
    try{
      const activeR = curRoom || 'raid';
      const res = await sigPost({ action: 'join_or_poll', room: activeR, peer_id: MY_PEER_ID, nick: getMyNick(), muted: micMuted, in_voice: !!curRoom });
      if(!res || !res.ok){
        if(res && res.err === 'not_in_team_whitelist' && curRoom){
          await window.leaveVoiceRoom(false);
          alert('\u0412\u0430\u0448 SteamID64 \u043d\u0435 \u0434\u043e\u0431\u0430\u0432\u043b\u0435\u043d \u0432 \u044d\u0442\u0443 \u043a\u043e\u043c\u0430\u043d\u0434\u0443!');
        }
        return;
      }
      if(curRoom){
        const activePeers = new Set((res.peers || []).map(p => p.peer_id));
        Object.keys(peersConn).forEach(pid => {
          if(!activePeers.has(pid)){
            try{ peersConn[pid].close(); }catch(e){}
            delete peersConn[pid];
            if(remoteAudios[pid]){ try{ remoteAudios[pid].remove(); }catch(e){} delete remoteAudios[pid]; }
          }
        });
        for(const p of (res.peers || [])){
          if(p.peer_id !== MY_PEER_ID && !peersConn[p.peer_id]) createPeer(p.peer_id, MY_PEER_ID < p.peer_id);
        }
        for(const msg of (res.inbox || [])){
          const pc = createPeer(msg.from, false);
          if(msg.signal.sdp){
            await pc.setRemoteDescription(new RTCSessionDescription(msg.signal.sdp));
            const q = iceQueues[msg.from] || [];
            while(q.length){ try{ await pc.addIceCandidate(new RTCIceCandidate(q.shift())); }catch(e){} }
            if(msg.signal.sdp.type === 'offer'){
              const ans = await pc.createAnswer();
              await pc.setLocalDescription(ans);
              sigPost({ action: 'send', room: curRoom, peer_id: MY_PEER_ID, to: msg.from, signal: { sdp: pc.localDescription } });
            }
          }else if(msg.signal.candidate){
            if(pc.remoteDescription && pc.remoteDescription.type){
              try{ await pc.addIceCandidate(new RTCIceCandidate(msg.signal.candidate)); }catch(e){}
            }else{
              (iceQueues[msg.from] = iceQueues[msg.from] || []).push(msg.signal.candidate);
            }
          }
        }
      }
      for(const r of ROOMS){
        const box = document.getElementById('rm_members_' + r.id);
        if(!box) continue;
        const list = (res.rooms || {})[r.id] || [];
        box.innerHTML = list.map(u => {
          const sidBadge = u.steamid ? `<span style="font-family:monospace;font-size:10px;color:#b59d92;margin-left:6px">(${u.steamid})</span>` : '';
          return `<div id="vp_${u.peer_id}" style="display:flex;align-items:center;justify-content:space-between;background:rgba(12,9,8,.85);border:1px solid rgba(196,82,42,.3);border-radius:8px;padding:6px 10px;margin-top:5px"><span style="font-size:12px;font-weight:700;color:#fff">\ud83c\udfa7 ${u.nick}${sidBadge}</span><span style="font-size:11px;color:${u.muted ? '#f87171' : '#4ade80'}">${u.muted ? '\ud83d\udd07 \u041c\u044c\u044e\u0442' : '\ud83d\udd0a \u0412 \u044d\u0444\u0438\u0440\u0435'}</span></div>`;
        }).join('');
      }
    }catch(e){}
  }

  window.syncServerTeamRoster = async function(payload){
    const box = document.getElementById('voiceTeamRoster');
    try{
      const reqBody = Object.assign({ team_key: getTeamKey() }, payload || { action: 'get' });
      const r = await fetch('/api/team_roster', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(reqBody)
      });
      const j = await r.json();
      if(!j || !j.ok || !box) return;
      const list = j.members || [];
      if(!list.length){
        box.innerHTML = '<div class="muted" style="font-size:12px">\u0412\u0432\u0435\u0434\u0438\u0442\u0435 SteamID64 \u0442\u0438\u043c\u043c\u0435\u0439\u0442\u0430 (17 \u0446\u0438\u0444\u0440), \u0447\u0442\u043e\u0431\u044b \u0440\u0430\u0437\u0440\u0435\u0448\u0438\u0442\u044c \u0435\u043c\u0443 \u0432\u0445\u043e\u0434 \u0432 \u0432\u043e\u0439\u0441 \u043f\u043e \u0441\u0441\u044b\u043b\u043a\u0435.</div>';
        return;
      }
      box.innerHTML = list.map(m =>
        `<div style="display:flex;align-items:center;justify-content:space-between;background:rgba(12,9,8,.85);border:1px solid rgba(196,82,42,.28);border-radius:8px;padding:7px 10px;margin-bottom:5px">` +
          `<div><b style="color:#ff9e7d;font-size:13px">${m.nick}</b> <span style="font-family:monospace;font-size:11px;color:#b59d92">[${m.steamid}]</span> <span style="font-size:11px;color:#eab308">(${m.role})</span></div>` +
          `<div style="display:flex;gap:6px"><button type="button" class="btn btn-sm btn-on" onclick="copyVoiceInviteLink('raid')">\ud83d\udd17 \u041f\u043e\u0437\u0432\u0430\u0442\u044c</button><button type="button" class="btn btn-sm btn-off" onclick="syncServerTeamRoster({action:'remove',steamid:'${m.steamid}'})">\u2715</button></div>` +
        `</div>`
      ).join('');
    }catch(e){}
  };

  window.addTeamMember = function(){
    const sid = (document.getElementById('tmNameInp')?.value || '').replace(/\D/g, '');
    const role = (document.getElementById('tmRoleInp')?.value || '').trim();
    if(sid.length !== 17){
      alert('\u0412\u0432\u0435\u0434\u0438\u0442\u0435 \u043a\u043e\u0440\u0440\u0435\u043a\u0442\u043d\u044b\u0439 SteamID64 (17 \u0446\u0438\u0444\u0440, \u043d\u0430\u043f\u0440\u0438\u043c\u0435\u0440 7656119...)');
      return;
    }
    document.getElementById('tmNameInp').value = '';
    document.getElementById('tmRoleInp').value = '';
    window.syncServerTeamRoster({ action: 'add', steamid: sid, role: role || '\u0422\u0438\u043c\u043c\u0435\u0439\u0442' });
  };

  setTimeout(()=>{
    const mySid = getMySid();
    if(/^\d{17}$/.test(mySid)) window.syncServerTeamRoster({ action: 'set_owner', steamid: mySid });
    else window.syncServerTeamRoster({ action: 'get' });
    setInterval(pollVoice, 1200);
  }, 900);
})();

(function(){
  if(document.getElementById('sachelkoVadAndKrispFix')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoVadAndKrispFix';
  document.body.appendChild(mk);

  window._speakingPeers = {};

  // Создает очищенный от шума аудиопоток + запускает детектор речи для зеленой точки
  window.createFilteredMicStream = async function(micId, trackLevelBar){
    const mode = localStorage.getItem('sachelko_noise_mode') || 'krisp';
    const baseAudio = {
      noiseSuppression: (mode !== 'off'),
      echoCancellation: (mode !== 'off'),
      autoGainControl: (mode === 'krisp')
    };
    if(micId) baseAudio.deviceId = { exact: micId };

    const gumFn = navigator.mediaDevices.__rawGUM || navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    const rawStream = await gumFn({ audio: baseAudio, video: false });
    const Ctx = window.AudioContext || window.webkitAudioContext;
    const ctx = new Ctx();
    if(ctx.state === 'suspended') await ctx.resume();

    const src = ctx.createMediaStreamSource(rawStream);
    const hp = ctx.createBiquadFilter();
    hp.type = 'highpass';
    hp.frequency.value = (mode === 'krisp') ? 165 : 10; hp.Q.value = 1.4;

    const lp = ctx.createBiquadFilter();
    lp.type = 'lowpass';
    lp.frequency.value = (mode === 'krisp') ? 4600 : 20000; lp.Q.value = 1.4;

    const comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -24;
    comp.knee.value = 18;
    comp.ratio.value = 4.5;
    comp.attack.value = 0.004;
    comp.release.value = 0.14;

    const analyser = ctx.createAnalyser();
    analyser.fftSize = 256;

    const gate = ctx.createGain();
    gate.gain.value = 1.0;

    const gainNode = ctx.createGain();
    gainNode.gain.value = (parseInt(localStorage.getItem('sachelko_mic_gain') || '100', 10) || 100) / 100.0;

    const dest = ctx.createMediaStreamDestination();
    window._dspHp = hp;
    window._dspLp = lp;
    window._dspGain = gainNode;

    src.connect(hp);
    hp.connect(lp);
    lp.connect(comp);
    comp.connect(analyser);
    analyser.connect(gate);
    gate.connect(gainNode);
    gainNode.connect(dest);

    const data = new Uint8Array(analyser.frequencyBinCount);
    let holdUntil = 0;
    let alive = true;

    const loop = ()=>{
      if(!alive) return;
      analyser.getByteFrequencyData(data);
      let sum = 0;
      for(let i = 0; i < data.length; i++) sum += data[i];
      const lvl = Math.min(100, Math.round((sum / data.length) * 2.6));

      if(trackLevelBar){
        const bar = document.getElementById('micTestLevelBar');
        if(bar) bar.style.width = lvl + '%';
      }

      const curMode = localStorage.getItem('sachelko_noise_mode') || 'krisp';
      const thresh = (curMode === 'off') ? 0 : (parseInt(localStorage.getItem('sachelko_noise_gate') || '12', 10) || 0);
      const now = performance.now();
      if(thresh <= 0 || lvl >= thresh){
        holdUntil = now + 230;
      }
      const openGate = (now <= holdUntil);
      gate.gain.setTargetAtTime(openGate ? 1.0 : 0.0, ctx.currentTime, 0.018);

      // Зажигаем зеленую точку у себя, когда голос проходит через гейт
      const isSpeaking = openGate && lvl > Math.max(6, thresh);
      window._iAmSpeaking = isSpeaking;
      const myNick = (document.getElementById('voiceNickInp')?.value || localStorage.getItem('sachelko_voice_nick') || '').trim();
      document.querySelectorAll('[id^="vp_"]').forEach(row => {
        if(myNick && (row.textContent || '').includes(myNick)){
          window.setVoiceRowSpeaking(row, isSpeaking);
        }
      });

      requestAnimationFrame(loop);
    };
    loop();

    const outStream = dest.stream;
    const tr = outStream.getTracks()[0];
    const origStop = tr.stop.bind(tr);
    tr.stop = ()=>{
      alive = false;
      window._iAmSpeaking = false;
      try{ rawStream.getTracks().forEach(t => t.stop()); }catch(e){}
      try{ ctx.close(); }catch(e){}
      origStop();
    };
    return outStream;
  };

  window.setVoiceRowSpeaking = function(row, active){
    if(!row) return;
    let dot = row.querySelector('.voice-speak-dot');
    if(!dot){
      dot = document.createElement('span');
      dot.className = 'voice-speak-dot';
      dot.style.cssText = 'display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px;vertical-align:middle;transition:all .12s;background:#4b5563';
      const firstSpan = row.querySelector('span');
      if(firstSpan) firstSpan.insertBefore(dot, firstSpan.firstChild);
    }
    if(active){
      dot.style.background = '#22c55e';
      dot.style.boxShadow = '0 0 8px #22c55e, 0 0 14px rgba(34,197,94,0.8)';
      row.style.borderColor = '#22c55e';
    } else {
      dot.style.background = '#4b5563';
      dot.style.boxShadow = 'none';
      row.style.borderColor = 'rgba(196,82,42,.3)';
    }
  };

  // Отслеживаем громкость входящих аудио-элементов тиммейтов для зажигания зеленой точки у собеседников
  const hookedAudios = new WeakSet();
  setInterval(()=>{
    document.querySelectorAll('audio[id^="au_"]').forEach(au => {
      if(hookedAudios.has(au) || !au.srcObject) return;
      hookedAudios.add(au);
      try{
        const pid = au.id.replace('au_', '');
        const Ctx = window.AudioContext || window.webkitAudioContext;
        const ctx = new Ctx();
        const src = ctx.createMediaStreamSource(au.srcObject);
        const an = ctx.createAnalyser();
        an.fftSize = 128;
        src.connect(an);
        const arr = new Uint8Array(an.frequencyBinCount);
        const checkPeer = ()=>{
          if(!document.body.contains(au)){ try{ ctx.close(); }catch(e){} return; }
          an.getByteFrequencyData(arr);
          let s = 0; for(let i = 0; i < arr.length; i++) s += arr[i];
          const speaking = (s / arr.length) > 10;
          const row = document.getElementById('vp_' + pid);
          if(row) window.setVoiceRowSpeaking(row, speaking);
          requestAnimationFrame(checkPeer);
        };
        checkPeer();
      }catch(e){}
    });
  }, 800);

  // Переключаем вход в войс и эхо-тест на очищенный DSP-поток createFilteredMicStream
  const prevJoin = window.joinVoiceRoom;
  if(prevJoin){
    const rawGUM = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices);
    navigator.mediaDevices._unusedGUM = async function(c){
      if(c && c.audio){
        const mid = (typeof c.audio === 'object' && c.audio.deviceId && c.audio.deviceId.exact) ? c.audio.deviceId.exact : (localStorage.getItem('sachelko_mic_id') || '');
        return await window.createFilteredMicStream(mid, true);
      }
      return await rawGUM(c);
    };
  }
})();


(function(){
  window.__showRustyAlert = function(msg){
    let ov = document.getElementById('sachelkoRustyAlertModal');
    if(!ov){
      ov = document.createElement('div');
      ov.id = 'sachelkoRustyAlertModal';
      ov.style.cssText = 'display:flex;position:fixed;inset:0;z-index:999999;background:rgba(6,4,3,0.82);backdrop-filter:blur(4px);align-items:center;justify-content:center;padding:16px';
      ov.innerHTML =
        '<div style="width:100%;max-width:410px;background:linear-gradient(180deg,#18110e 0%,#0c0806 100%);border:1px solid rgba(232,93,42,0.65);border-radius:14px;box-shadow:0 20px 50px rgba(0,0,0,0.9),0 0 28px rgba(232,93,42,0.22);overflow:hidden">' +
          '<div style="display:flex;align-items:center;justify-content:space-between;padding:12px 16px;background:rgba(232,93,42,0.14);border-bottom:1px solid rgba(232,93,42,0.3)">' +
            '<span style="font-weight:900;font-size:13px;letter-spacing:.5px;color:#ff9e7d">\u26a0\ufe0f SACHELKO RUST HUD</span>' +
            '<button type="button" id="rAlertX" style="background:none;border:none;color:#b59d92;font-size:16px;cursor:pointer">\u2715</button>' +
          '</div>' +
          '<div id="rustyAlertMsg" style="padding:18px 16px;color:#f4e4dc;font-size:13.5px;line-height:1.45;word-break:break-word"></div>' +
          '<div style="padding:10px 16px 14px;display:flex;justify-content:flex-end">' +
            '<button type="button" id="rAlertOk" class="btn btn-on" style="min-width:96px;font-weight:800">OK</button>' +
          '</div>' +
        '</div>';
      document.body.appendChild(ov);
      const hide = ()=>{ ov.style.display = 'none'; };
      document.getElementById('rAlertOk').onclick = hide;
      document.getElementById('rAlertX').onclick = hide;
      ov.onclick = (e)=>{ if(e.target === ov) hide(); };
    }
    const box = document.getElementById('rustyAlertMsg');
    if(box) box.textContent = String(msg || '');
    ov.style.display = 'flex';
    document.getElementById('rAlertOk')?.focus();
  };
  if(Array.isArray(window.__rustyAlertQueue) && window.__rustyAlertQueue.length){
    window.__showRustyAlert(window.__rustyAlertQueue.shift());
  }
})();


(function(){
  if(document.getElementById('sachelkoVadVisualBoost')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoVadVisualBoost';
  document.body.appendChild(mk);

  window.setVoiceRowSpeaking = function(row, active){
    if(!row) return;
    let dot = row.querySelector('.voice-speak-dot');
    if(!dot){
      dot = document.createElement('span');
      dot.className = 'voice-speak-dot';
      dot.style.cssText = 'display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:8px;vertical-align:middle;transition:all .1s;background:#4b5563';
      const firstSpan = row.querySelector('span');
      if(firstSpan) firstSpan.insertBefore(dot, firstSpan.firstChild);
    }
    const statusSpan = row.lastElementChild;
    if(active){
      dot.style.background = '#22c55e';
      dot.style.boxShadow = '0 0 10px #22c55e, 0 0 18px #22c55e';
      row.style.borderColor = '#22c55e';
      row.style.background = 'rgba(34,197,94,0.12)';
      if(statusSpan && !statusSpan.textContent.includes('\u041c\u044c\u044e\u0442')){
        statusSpan.innerHTML = '\ud83d\udfe2 \u0413\u043e\u0432\u043e\u0440\u0438\u0442';
        statusSpan.style.color = '#4ade80';
      }
    } else {
      dot.style.background = '#4b5563';
      dot.style.boxShadow = 'none';
      row.style.borderColor = 'rgba(196,82,42,.3)';
      row.style.background = 'rgba(12,9,8,.85)';
      if(statusSpan && statusSpan.textContent.includes('\u0413\u043e\u0432\u043e\u0440\u0438\u0442')){
        statusSpan.innerHTML = '\ud83d\udd0a \u0412 \u044d\u0444\u0438\u0440\u0435';
      }
    }
  };

  // ????????? ????????? ???? ????? ???????????? ??????????? ?????? ?????????? pollVoice
  setInterval(()=>{
    const mySid = localStorage.getItem('sachelko_my_steamid') || '';
    const myNick = (document.getElementById('voiceNickInp')?.value || localStorage.getItem('sachelko_voice_nick') || '').trim();
    document.querySelectorAll('[id^="vp_"]').forEach(row => {
      const txt = row.textContent || '';
      if((mySid && txt.includes(mySid)) || (myNick && txt.includes(myNick))){
        window.setVoiceRowSpeaking(row, !!window._iAmSpeaking);
      }
    });
  }, 120);
})();





(function(){
  if(document.getElementById('sachelkoDirectPinLoginFix')) return;
  const mk = document.createElement('div');
  mk.id = 'sachelkoDirectPinLoginFix';
  document.body.appendChild(mk);

  setInterval(()=>{
    const gate = document.getElementById('authGate');
    if(!gate) return;
    const sub = Array.from(gate.querySelectorAll('div,p,span')).find(el => (el.textContent||'').includes('\u0412\u0441\u0442\u0430\u0432\u044c\u0442\u0435 \u0441\u0441\u044b\u043b\u043a\u0443'));
    if(sub) sub.textContent = '\u0412\u043e\u0439\u0434\u0438\u0442\u0435 \u0447\u0435\u0440\u0435\u0437 Steam \u0432 1 \u043a\u043b\u0438\u043a \u0438\u043b\u0438 \u0432\u0432\u0435\u0434\u0438\u0442\u0435 \u0432\u0430\u0448 \u043f\u0435\u0440\u0441\u043e\u043d\u0430\u043b\u044c\u043d\u044b\u0439 PIN-\u043a\u043e\u0434:';

    const pinBtn = Array.from(gate.querySelectorAll('button')).find(b => (b.textContent||'').toUpperCase().includes('\u0412\u041e\u0419\u0422\u0418 \u0412 \u041b\u0418\u0427\u041d\u042b\u0419'));
    if(pinBtn && !pinBtn.dataset.pinWired){
      pinBtn.dataset.pinWired = '1';
      pinBtn.onclick = async (e)=>{
        e.preventDefault(); e.stopPropagation();
        const pinInp = Array.from(gate.querySelectorAll('input')).find(i => i.style.display !== 'none');
        const pinVal = (pinInp?.value || '').trim();
        if(pinVal.length < 4){ alert('\u0412\u0432\u0435\u0434\u0438\u0442\u0435 PIN-\u043a\u043e\u0434 (\u043c\u0438\u043d\u0438\u043c\u0443\u043c 4 \u0446\u0438\u0444\u0440\u044b)!'); return; }
        try{
          const r = await fetch('/api/sachelko_pin_enter', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ pin: pinVal })
          });
          const j = await r.json();
          if(j && j.ok && j.token){
            localStorage.setItem('sachelko_tok', j.token);
            if(j.steamid) localStorage.setItem('sachelko_my_steamid', j.steamid);
            gate.style.display = 'none';
            location.reload();
          } else {
            alert(j.err === 'bruteforce_blocked' ? '\u0421\u043b\u0438\u0448\u043a\u043e\u043c \u043c\u043d\u043e\u0433\u043e \u043f\u043e\u043f\u044b\u0442\u043e\u043a! \u041f\u043e\u0434\u043e\u0436\u0434\u0438\u0442\u0435 1 \u043c\u0438\u043d\u0443\u0442\u0443.' : '\u041d\u0435\u0432\u0435\u0440\u043d\u044b\u0439 PIN-\u043a\u043e\u0434 \u0438\u043b\u0438 \u043a\u043b\u044e\u0447!');
          }
        }catch(err){ alert('\u041e\u0448\u0438\u0431\u043a\u0430 \u0441\u043e\u0435\u0434\u0438\u043d\u0435\u043d\u0438\u044f \u0441 \u0441\u0435\u0440\u0432\u0435\u0440\u043e\u043c'); }
      };
    }
  }, 300);
})();


window.submitPinLoginDirect = async function(){
  const pinVal = (document.getElementById('authPinInp')?.value || '').trim();
  if(pinVal.length < 4){ alert('??????? PIN-??? (??????? 4 ?????)!'); return; }
  try{
    const r = await fetch('/api/sachelko_pin_enter', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ pin: pinVal })
    });
    const j = await r.json();
    if(j && j.ok && j.token){
      localStorage.setItem('sachelko_tok', j.token);
      if(j.steamid) localStorage.setItem('sachelko_my_steamid', j.steamid);
      document.getElementById('authGate').style.display = 'none';
      location.reload();
    } else {
      alert('???????? PIN-???!');
    }
  }catch(e){ alert('?????? ?????????? ? ????????'); }
};




