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
    const j = await r.json();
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
  const j = await r.json();
  if(st) st.innerText = j.ok ? ('✅ ' + j.msg) : ('⚠️ ' + j.err);
  refreshTacMap();
}

async function refreshTacMap(){
  const st = document.getElementById('rmStatus');
  if(st) st.innerText = 'Обновление радара и карты...';
  const r = await fetch('/api/map_data'); const j = await r.json();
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
    const r = await fetch('/api/servers'); const j = await r.json();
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
    const r = await fetch('/api/server'); const j = await r.json();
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
    const r = await fetch('/api/smart'); const j = await r.json();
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
    const r = await fetch('/api/farm'); const j = await r.json();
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
  const j = await r.json();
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
    const j = await r.json();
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
  const j = await r.json();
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
  const r = await fetch('/api/intel'); const j = await r.json();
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
  const r = await fetch('/api/items?q=' + encodeURIComponent(document.getElementById('itemQ').value)); const j = await r.json();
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
  const r = await fetch('/api/ai', {method:'POST', body:JSON.stringify({q:document.getElementById('aiQ').value})}); const j = await r.json();
  document.getElementById('aiOut').innerText = j.ans;
}
async function loadMute(){
  try{
    const r = await fetch('/api/mute'); const j = await r.json();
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
    const r = await fetch('/api/genes/scanned'); const j = await r.json();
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
    const j = await r.json();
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
  const j = await r.json();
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
  const j = await r.json();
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
