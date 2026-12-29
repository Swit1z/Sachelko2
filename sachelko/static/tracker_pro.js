
let trkData = { enemies: [], targets: [] };
let trkActiveGroup = 'ALL';

function trkHeaders(){
  return { 'Content-Type': 'application/json', 'X-Auth-Token': localStorage.getItem('sachelko_tok') || '' };
}

async function loadTrackerData(){
  try {
    const r = await fetch('/api/intel', { headers: trkHeaders() });
    const j = await r.json();
    if(j && j.data){ trkData = j.data; renderTrackerList(); }
  } catch(e) {}
}

async function trkAddEnemy(){
  const sid = document.getElementById('trkSid')?.value || '';
  const group = document.getElementById('trkGroup')?.value || '\u041e\u0431\u0449\u0438\u0439 \u0441\u043f\u0438\u0441\u043e\u043a';
  const tag = document.getElementById('trkTag')?.value || '';
  if(!sid.trim()) return;
  const sum = document.getElementById('trkSummary');
  if(sum) sum.innerText = '\u23f3 \u041f\u0440\u043e\u0432\u0435\u0440\u044f\u0435\u043c Steam \u0438 \u0434\u043e\u0431\u0430\u0432\u043b\u044f\u0435\u043c...';
  await fetch('/api/intel', { method: 'POST', headers: trkHeaders(), body: JSON.stringify({ act: 'add_enemy', sid, group, tag }) });
  document.getElementById('trkSid').value = '';
  document.getElementById('trkTag').value = '';
  await loadTrackerData();
}

async function trkDelEnemy(sid){
  await fetch('/api/intel', { method: 'POST', headers: trkHeaders(), body: JSON.stringify({ act: 'del_enemy', sid }) });
  await loadTrackerData();
}

async function trkChangeGroup(sid, currentGrp){
  const nextGrp = prompt('\u0412\u0432\u0435\u0434\u0438\u0442\u0435 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u0435 \u0433\u0440\u0443\u043f\u043f\u044b:', currentGrp || '\u041e\u0431\u0449\u0438\u0439 \u0441\u043f\u0438\u0441\u043e\u043a');
  if(nextGrp === null) return;
  await fetch('/api/intel', { method: 'POST', headers: trkHeaders(), body: JSON.stringify({ act: 'set_group', sid, group: nextGrp.trim() || '\u041e\u0431\u0449\u0438\u0439 \u0441\u043f\u0438\u0441\u043e\u043a' }) });
  await loadTrackerData();
}

async function trkCheckGroup(singleSid){
  const sum = document.getElementById('trkSummary');
  if(sum) sum.innerText = '\u23f3 \u041e\u0431\u043d\u043e\u0432\u043b\u044f\u0435\u043c \u0441\u0442\u0430\u0442\u0443\u0441\u044b Steam...';
  await fetch('/api/intel', { method: 'POST', headers: trkHeaders(), body: JSON.stringify({ act: 'check', group: singleSid ? '' : trkActiveGroup, sid: singleSid || '' }) });
  await loadTrackerData();
}

function setTrkGroup(g){ trkActiveGroup = g; renderTrackerList(); }

function renderTrackerList(){
  const enemies = Array.isArray(trkData.enemies) ? trkData.enemies : [];
  const q = (document.getElementById('trkSearch')?.value || '').toLowerCase().trim();
  const defGrp = '\u041e\u0431\u0449\u0438\u0439 \u0441\u043f\u0438\u0441\u043e\u043a';
  const groups = {};
  let inGame = 0, online = 0;
  for(const e of enemies){
    const g = (e.group || defGrp).trim();
    groups[g] = (groups[g] || 0) + 1;
    const st = String(e.status || '').toLowerCase();
    if(st.includes('\u0438\u0433\u0440\u0435') || st.includes('game') || e.code === 2) inGame++;
    else if(st.includes('\u0441\u0435\u0442\u0438') || st.includes('online') || e.code === 1) online++;
  }

  const sum = document.getElementById('trkSummary');
  if(sum){
    sum.innerHTML = `\u0412\u0441\u0435\u0433\u043e: <b>${enemies.length}</b> \u2022 \u{1F7E2} \u0412 \u0438\u0433\u0440\u0435: <b style="color:#4ade80">${inGame}</b> \u2022 \u{1F7E1} \u0412 \u0441\u0435\u0442\u0438: <b style="color:#facc15">${online}</b> \u2022 \u26ab \u041e\u0444\u043b\u0430\u0439\u043d: <b>${Math.max(0, enemies.length - inGame - online)}</b>`;
  }

  const tabsBox = document.getElementById('trkGroupTabs');
  if(tabsBox){
    let html = `<button class="btn btn-sm ${trkActiveGroup==='ALL'?'btn-on':'btn-off'}" onclick="setTrkGroup('ALL')">\u0412\u0441\u0435 (${enemies.length})</button>`;
    for(const [gName, cnt] of Object.entries(groups)){
      const esc = gName.replace(/'/g, "\\'");
      html += `<button class="btn btn-sm ${trkActiveGroup===gName?'btn-on':'btn-off'}" onclick="setTrkGroup('${esc}')">\u{1F4C1} ${gName} (${cnt})</button>`;
    }
    tabsBox.innerHTML = html;
  }

  const filtered = enemies.filter(e => {
    const g = (e.group || defGrp).trim();
    if(trkActiveGroup !== 'ALL' && g !== trkActiveGroup) return false;
    if(!q) return true;
    return String(e.name||'').toLowerCase().includes(q) || String(e.sid||'').includes(q) || String(e.tag||'').toLowerCase().includes(q) || g.toLowerCase().includes(q);
  });

  const listBox = document.getElementById('trkListBox');
  if(!listBox) return;
  if(filtered.length === 0){
    listBox.innerHTML = `<div class="muted" style="text-align:center;padding:24px">\u0412 \u044d\u0442\u043e\u0439 \u0433\u0440\u0443\u043f\u043f\u0435 \u043f\u043e\u043a\u0430 \u043d\u0438\u043a\u043e\u0433\u043e \u043d\u0435\u0442</div>`;
    return;
  }

  listBox.innerHTML = filtered.map(e => {
    const g = (e.group || defGrp).trim();
    const st = String(e.status || '\u041d\u0435 \u043f\u0440\u043e\u0432\u0435\u0440\u0435\u043d');
    const isGame = st.toLowerCase().includes('\u0438\u0433\u0440\u0435') || st.toLowerCase().includes('game') || e.code === 2;
    const isOn = st.toLowerCase().includes('\u0441\u0435\u0442\u0438') || st.toLowerCase().includes('online') || e.code === 1;
    const dot = isGame ? '\u{1F7E2}' : (isOn ? '\u{1F7E1}' : '\u26ab');
    const col = isGame ? '#4ade80' : (isOn ? '#facc15' : '#9ca3af');
    const escG = g.replace(/'/g, "\\'");
    const profUrl = 'https://steamcommunity.' + 'com/profiles/' + e.sid;
    return `
      <div style="background:#141418;border:1px solid #26262c;border-radius:10px;padding:10px 12px;display:flex;justify-content:space-between;align-items:center;gap:8px">
        <div style="min-width:0;flex:1">
          <div style="font-weight:bold;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">
            ${dot} <a href="${profUrl}" target="_blank" style="color:#fff;text-decoration:none">${e.name || e.sid}</a>
            <span style="font-size:11px;background:#23232b;color:#93c5fd;padding:2px 6px;border-radius:6px;margin-left:6px">\u{1F4C1} ${g}</span>
          </div>
          <div style="font-size:11px;color:${col};margin-top:3px">
            ${st} ${e.tag ? `<span style="color:#fbbf24">\u2022 \u{1F3F7}\ufe0f ${e.tag}</span>` : ''} <span class="muted">(${e.sid})</span>
          </div>
        </div>
        <div style="display:flex;gap:4px;flex-shrink:0">
          <button class="btn btn-sm btn-off" onclick="trkCheckGroup('${e.sid}')">\u{1F504}</button>
          <button class="btn btn-sm btn-off" onclick="trkChangeGroup('${e.sid}', '${escG}')">\u{1F4C1}</button>
          <button class="btn btn-sm" style="background:#3f1515;color:#fca5a5;border:1px solid #7f1d1d" onclick="trkDelEnemy('${e.sid}')">\u{1F5D1}\ufe0f</button>
        </div>
      </div>
    `;
  }).join('');
}

window.addEventListener('DOMContentLoaded', () => { setTimeout(loadTrackerData, 500); });


function fixTrackerLabels(){
  document.querySelectorAll('nav button').forEach(b => {
    if(String(b.getAttribute('onclick')||'').includes('tracker')){
      b.innerHTML = '<span>&#128373;&#65039;</span>\u0422\u0440\u0435\u043a\u0435\u0440';
    }
  });
  const p = document.getElementById('p-tracker');
  if(!p) return;
  const h2s = p.querySelectorAll('h2');
  if(h2s[0]) h2s[0].innerHTML = '&#128373;&#65039; \u0422\u0440\u0435\u043a\u0435\u0440 Steam \u0438\u0433\u0440\u043e\u043a\u043e\u0432';
  if(h2s[1]) h2s[1].innerHTML = '&#128193; \u0413\u0440\u0443\u043f\u043f\u044b \u0438 \u0438\u0433\u0440\u043e\u043a\u0438';
  const mut = p.querySelector('.muted');
  if(mut && mut.id !== 'trkSummary') mut.innerText = '\u041e\u0442\u0441\u043b\u0435\u0436\u0438\u0432\u0430\u043d\u0438\u0435 \u043e\u043d\u043b\u0430\u0439\u043d\u0430 \u0432\u0440\u0430\u0433\u043e\u0432, \u0441\u043e\u0441\u0435\u0434\u0435\u0439 \u0438 \u043a\u043b\u0430\u043d\u043e\u0432 \u043f\u043e SteamID64 \u0438\u043b\u0438 \u0441\u0441\u044b\u043b\u043a\u0435:';
  const sid = document.getElementById('trkSid');
  if(sid) sid.placeholder = 'SteamID64 (7656119...) \u0438\u043b\u0438 \u0441\u0441\u044b\u043b\u043a\u0430 \u043d\u0430 \u043f\u0440\u043e\u0444\u0438\u043b\u044c';
  const grp = document.getElementById('trkGroup');
  if(grp) grp.placeholder = '\u0413\u0440\u0443\u043f\u043f\u0430 (\u0421\u043e\u0441\u0435\u0434\u0438, \u041a\u043b\u0430\u043d, \u0427\u0438\u0442\u0435\u0440\u044b)';
  const tag = document.getElementById('trkTag');
  if(tag) tag.placeholder = '\u0417\u0430\u043c\u0435\u0442\u043a\u0430 / \u041a\u0432\u0430\u0434\u0440\u0430\u0442 (\u043d\u0430\u043f\u0440. K14)';
  const srch = document.getElementById('trkSearch');
  if(srch) srch.placeholder = '\u041f\u043e\u0438\u0441\u043a \u043f\u043e \u043d\u0438\u043a\u0443 / ID...';
  const btns = p.querySelectorAll('button');
  btns.forEach(b => {
    if(String(b.getAttribute('onclick')||'').includes('trkAddEnemy')) b.innerHTML = '&#10133; \u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c \u0432 \u0442\u0440\u0435\u043a\u0435\u0440';
    if(String(b.getAttribute('onclick')||'').includes('trkCheckGroup')) b.innerHTML = '&#128260; \u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u0433\u0440\u0443\u043f\u043f\u0443';
  });
}
setTimeout(fixTrackerLabels, 150);
setTimeout(fixTrackerLabels, 800);


(function(){
  const u = new URLSearchParams(location.search);
  if(u.get('pc_sid')) localStorage.setItem('sachelko_pc_sid', u.get('pc_sid'));
  if(u.get('pc_pin')) localStorage.setItem('sachelko_pc_pin', u.get('pc_pin'));

  function renderPhoneBadge(){
    const bar = document.getElementById('userBar');
    if(!bar || document.getElementById('pcPhoneBadge')) return;
    const sid = localStorage.getItem('sachelko_pc_sid') || '';
    const pin = localStorage.getItem('sachelko_pc_pin') || '';
    if(!sid && !pin) return;
    const badge = document.createElement('span');
    badge.id = 'pcPhoneBadge';
    badge.style.cssText = 'margin-left:12px;background:#1e293b;border:1px solid #38bdf8;color:#e0f2fe;padding:3px 10px;border-radius:8px;font-size:12px;display:inline-flex;align-items:center;gap:8px;';
    badge.innerHTML = `\u{1F4F1} \u041a\u043e\u0434 \u0434\u043b\u044f \u0442\u0435\u043b\u0435\u0444\u043e\u043d\u0430: <b>${pin || '---'}</b> <button class="btn btn-sm btn-blue" style="padding:2px 7px;font-size:11px" onclick="copyPhoneCreds()">\u{1F4CB} \u041a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u0442\u044c</button>`;
    const firstSpan = bar.querySelector('span');
    if(firstSpan) firstSpan.appendChild(badge);
  }

  window.copyPhoneCreds = function(){
    const sid = localStorage.getItem('sachelko_pc_sid') || '';
    const pin = localStorage.getItem('sachelko_pc_pin') || '';
    const txt = `SteamID: ${sid} | PIN: ${pin}`;
    if(navigator.clipboard) navigator.clipboard.writeText(txt).catch(()=>{});
    if(typeof showToast === 'function') showToast('\u2705 \u0421\u043a\u043e\u043f\u0438\u0440\u043e\u0432\u0430\u043d\u043e: ' + txt);
  };

  setInterval(renderPhoneBadge, 1000);
})();


(function(){
  // 1. ?? ?????? ????? (?? ????????) ???????? ?????? ???? SteamID64 ? ????????? ?????? 6-??????? ???!
  function simplifyLoginModal(){
    const sidInp = document.getElementById('loginSid');
    const pinInp = document.getElementById('loginPin');
    if(sidInp && pinInp){
      sidInp.style.display = 'none';
      pinInp.placeholder = '\u0412\u0432\u0435\u0434\u0438\u0442\u0435 6-\u0437\u043d\u0430\u0447\u043d\u044b\u0439 \u043a\u043e\u0434 \u0438\u0437 \u041f\u041a';
      pinInp.maxLength = 6;
      pinInp.style.textAlign = 'center';
      pinInp.style.fontSize = '18px';
      pinInp.style.letterSpacing = '4px';
    }
  }
  setInterval(simplifyLoginModal, 500);

  // 2. ????????? ???? ? QR-????? ? 6-??????? ????? ??? ??????????? ????? ? ????????
  window.openPhoneQrModal = function(){
    const pin = localStorage.getItem('sachelko_pc_pin') || '---';
    const tok = localStorage.getItem('sachelko_tok') || '';
    const autoUrl = location.origin + '/?auth_token=' + encodeURIComponent(tok);
    const qrSrc = 'https://qrserver.com' + encodeURIComponent(autoUrl);

    let m = document.getElementById('qrPhoneModal');
    if(!m){
      m = document.createElement('div');
      m.id = 'qrPhoneModal';
      m.style.cssText = 'position:fixed;inset:0;background:rgba(0,0,0,0.82);z-index:10000;display:flex;align-items:center;justify-content:center;';
      document.body.appendChild(m);
    }
    m.style.display = 'flex';
    m.innerHTML = `
      <div style="background:#16181d;border:1px solid #38bdf8;border-radius:14px;padding:22px;max-width:340px;width:90%;text-align:center;color:#fff">
        <h3 style="margin:0 0 8px 0">\u{1F4F1} \u0412\u0445\u043e\u0434 \u0441 \u0442\u0435\u043b\u0435\u0444\u043e\u043d\u0430</h3>
        <div class="muted" style="font-size:12px;margin-bottom:12px">\u041d\u0430\u0432\u0435\u0434\u0438\u0442\u0435 \u043a\u0430\u043c\u0435\u0440\u0443 \u0442\u0435\u043b\u0435\u0444\u043e\u043d\u0430 \u043d\u0430 QR-\u043a\u043e\u0434 \u0438\u043b\u0438 \u0432\u0432\u0435\u0434\u0438\u0442\u0435 6 \u0446\u0438\u0444\u0440 \u0432 \u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0438:</div>
        <img src="${qrSrc}" style="width:190px;height:190px;border-radius:10px;background:#fff;padding:8px;margin-bottom:12px">
        <div style="background:#0f172a;border:1px solid #334155;border-radius:8px;padding:8px;font-size:22px;font-weight:bold;letter-spacing:5px;color:#38bdf8;margin-bottom:14px">${pin}</div>
        <button class="btn btn-on" style="width:100%" onclick="document.getElementById('qrPhoneModal').style.display='none'">\u0413\u043e\u0442\u043e\u0432\u043e</button>
      </div>
    `;
  };

  setInterval(() => {
    const badge = document.getElementById('pcPhoneBadge');
    if(badge && !badge.dataset.qrUpd){
      badge.dataset.qrUpd = '1';
      const pin = localStorage.getItem('sachelko_pc_pin') || '---';
      badge.innerHTML = `\u{1F4F1} \u041a\u043e\u0434 \u0434\u043b\u044f \u0442\u0435\u043b\u0435\u0444\u043e\u043d\u0430: <b>${pin}</b> <button class="btn btn-sm btn-blue" style="padding:2px 7px;font-size:11px" onclick="openPhoneQrModal()">\u{1F4F7} QR / \u041a\u043e\u0434</button>`;
    }
  }, 800);
})();


(async function(){
  try {
    const r = await fetch('/api/me', { headers: { 'X-Auth-Token': localStorage.getItem('sachelko_tok') || '' } });
    const j = await r.json();
    if(j && j.pin){
      localStorage.setItem('sachelko_pc_pin', j.pin);
      localStorage.setItem('sachelko_pc_sid', j.uid || '');
    }
  } catch(e) {}
})();


window.doPinLogin = async function(){
  const pin = (document.getElementById('loginPin')?.value || '').trim();
  const sid = (document.getElementById('loginSid')?.value || '').trim();
  const st = document.getElementById('loginErr') || document.getElementById('loginStatus');
  if(!pin){ if(st) st.innerText = '\u0412\u0432\u0435\u0434\u0438\u0442\u0435 \u043a\u043e\u0434'; return; }
  if(st) st.innerText = '\u0412\u0445\u043e\u0434...';
  try {
    const r = await fetch('/api/auth/pin', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sid, pin })
    });
    const j = await r.json();
    if(j && j.ok && j.token){
      localStorage.setItem('sachelko_tok', j.token);
      if(j.sid) localStorage.setItem('sachelko_pc_sid', j.sid);
      localStorage.setItem('sachelko_pc_pin', pin);
      location.reload();
    } else {
      if(st) st.innerText = '\u26a0\ufe0f ' + ((j && j.err) || '\u041d\u0435\u0432\u0435\u0440\u043d\u044b\u0439 \u043a\u043e\u0434');
    }
  } catch(e) {
    if(st) st.innerText = 'Err: ' + e;
  }
};
setInterval(() => {
  const modal = document.getElementById('loginModal');
  if(!modal) return;
  const btn = modal.querySelector('button.btn-on, button[onclick*="doLogin"], button');
  if(btn && !btn.dataset.pinHooked){
    btn.dataset.pinHooked = '1';
    btn.onclick = function(e){ e.preventDefault(); e.stopPropagation(); window.doPinLogin(); };
  }
}, 400);


(function(){
  // 1. ?????? ?????????? APK ????? ?? ?????? ????? (???? ???? ?????? ?????? ? ???????? ????????)
  setInterval(() => {
    const modal = document.getElementById('loginModal');
    if(modal && !document.getElementById('dlApkLoginBtn')){
      const box = modal.querySelector('div');
      if(box){
        const btn = document.createElement('a');
        btn.id = 'dlApkLoginBtn';
        btn.href = '/download/apk';
        btn.style.cssText = 'display:block;margin-top:10px;padding:9px;border-radius:8px;background:#1e293b;border:1px solid #38bdf8;color:#7dd3fc;text-decoration:none;font-size:12px;font-weight:bold;text-align:center;';
        btn.innerHTML = '\u{1F4F2} \u0421\u043a\u0430\u0447\u0430\u0442\u044c Android-\u043f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0435 (.APK)';
        box.appendChild(btn);
      }
    }
  }, 600);

  // 2. ????????? ???? QR / ??? ?? ??: ????????? ????????????? [???? ?? QR] / [??????? APK ?? ???????]
  const origOpenQr = window.openPhoneQrModal;
  window.openPhoneQrModal = function(){
    if(typeof origOpenQr === 'function') origOpenQr();
    const m = document.getElementById('qrPhoneModal');
    if(!m) return;
    const card = m.querySelector('div');
    if(!card || card.dataset.hasApkTab) return;
    card.dataset.hasApkTab = '1';
    const apkUrl = location.origin + '/download/apk';
    const apkQr = 'https://qrserver.com' + encodeURIComponent(apkUrl);
    const extra = document.createElement('div');
    extra.style.cssText = 'margin-top:10px;padding-top:10px;border-top:1px solid #26262c;';
    extra.innerHTML = `
      <button class="btn btn-sm btn-blue" style="width:100%;margin-bottom:8px" onclick="const b=document.getElementById('apkQrBox'); b.style.display=b.style.display==='none'?'block':'none'">\u{1F4F2} \u0421\u043a\u0430\u0447\u0430\u0442\u044c APK \u043d\u0430 \u0442\u0435\u043b\u0435\u0444\u043e\u043d (QR / \u0421\u0441\u044b\u043b\u043a\u0430)</button>
      <div id="apkQrBox" style="display:none;background:#0f172a;padding:10px;border-radius:10px;border:1px solid #334155">
        <div class="muted" style="font-size:11px;margin-bottom:6px">\u041d\u0430\u0432\u0435\u0434\u0438\u0442\u0435 \u043a\u0430\u043c\u0435\u0440\u0443 \u0442\u0435\u043b\u0435\u0444\u043e\u043d\u0430 \u0434\u043b\u044f \u0441\u043a\u0430\u0447\u0438\u0432\u0430\u043d\u0438\u044f .APK:</div>
        <img src="${apkQr}" style="width:150px;height:150px;background:#fff;padding:6px;border-radius:8px;margin-bottom:6px">
        <div><a href="/download/apk" style="color:#38bdf8;font-size:12px">\u2b07\ufe0f \u041f\u0440\u044f\u043c\u0430\u044f \u0441\u0441\u044b\u043b\u043a\u0430 \u043d\u0430 Sachelko_HUD.apk</a></div>
      </div>
    `;
    card.insertBefore(extra, card.lastElementChild);
  };
})();


setInterval(() => {
  const modal = document.getElementById('loginModal');
  if(!modal || document.getElementById('pcSteamOneClickBtn')) return;
  const isPc = !!(window.pywebview && window.pywebview.api && window.pywebview.api.login_steam);
  if(!isPc) return;
  const box = modal.querySelector('div');
  if(!box) return;
  const btn = document.createElement('button');
  btn.id = 'pcSteamOneClickBtn';
  btn.className = 'btn btn-on';
  btn.style.cssText = 'width:100%;margin-bottom:12px;padding:12px;font-size:14px;background:#16a34a;border:1px solid #22c55e;';
  btn.innerHTML = '\u{1F3AE} \u0412\u043e\u0439\u0442\u0438 \u0447\u0435\u0440\u0435\u0437 Steam (\u0432 1 \u043a\u043b\u0438\u043a)';
  btn.onclick = function(e){
    e.preventDefault();
    btn.innerText = '\u23f3 \u041e\u0442\u043a\u0440\u044b\u0432\u0430\u0435\u043c Steam...';
    window.pywebview.api.login_steam();
  };
  const h = box.querySelector('div, h2, h3');
  if(h && h.nextSibling) box.insertBefore(btn, h.nextSibling);
  else box.prepend(btn);
}, 350);


(function(){
  // 1. ????????? ???????????? auth_token ????? ????????? ?? Steam (? ??? ??????????? ? session.json)
  const u = new URLSearchParams(location.search);
  const t = u.get('auth_token');
  if(t){
    localStorage.setItem('sachelko_tok', t);
    if(u.get('pc_sid')) localStorage.setItem('sachelko_pc_sid', u.get('pc_sid'));
    if(u.get('pc_pin')) localStorage.setItem('sachelko_pc_pin', u.get('pc_pin'));
    history.replaceState({}, '', '/');
    location.reload();
    return;
  }

  // 2. ?????????? ?????? "????? ????? Steam (? 1 ????)" ?? ?? (pywebview ??? ??????? ????? ??)
  setInterval(() => {
    const modal = document.getElementById('loginModal');
    if(!modal || document.getElementById('pcSteamOneClickBtn')) return;
    const isPc = !!(window.pywebview || navigator.userAgent.includes('Windows'));
    if(!isPc) return;
    const box = modal.querySelector('div');
    if(!box) return;
    const btn = document.createElement('button');
    btn.id = 'pcSteamOneClickBtn';
    btn.className = 'btn btn-on';
    btn.style.cssText = 'width:100%;margin-bottom:12px;padding:12px;font-size:14px;background:#16a34a;border:1px solid #22c55e;cursor:pointer;';
    btn.innerHTML = '\u{1F3AE} \u0412\u043e\u0439\u0442\u0438 \u0447\u0435\u0440\u0435\u0437 Steam (\u0432 1 \u043a\u043b\u0438\u043a)';
    btn.onclick = function(e){
      e.preventDefault();
      if(window.pywebview && window.pywebview.api && window.pywebview.api.login_steam){
        btn.innerText = '\u23f3 \u041e\u0442\u043a\u0440\u044b\u0432\u0430\u0435\u043c Steam...';
        window.pywebview.api.login_steam();
      } else {
        alert('\u0417\u0430\u043f\u0443\u0441\u0442\u0438\u0442\u0435 \u043a\u043b\u0438\u0435\u043d\u0442 Sachelko_HUD.exe \u043d\u0430 \u041f\u041a \u0434\u043b\u044f \u0432\u0445\u043e\u0434\u0430 \u0447\u0435\u0440\u0435\u0437 Steam');
      }
    };
    const title = box.querySelector('div');
    if(title && title.nextSibling) box.insertBefore(btn, title.nextSibling);
    else box.prepend(btn);
  }, 300);
})();


(function(){
  function syncDesktopToken(){
    const tok = localStorage.getItem('sachelko_tok') || '';
    if(tok && window.pywebview && window.pywebview.api && window.pywebview.api.set_token){
      window.pywebview.api.set_token(tok);
    }
  }
  setInterval(syncDesktopToken, 2000);
  document.addEventListener('click', function(e){
    if(e.target && (e.target.innerText || '').includes('????????? ??? RUST+')){
      syncDesktopToken();
    }
  }, true);
})();
