
let rmState = {
  zoom: 1.0, panX: 0, panY: 0, tool: 'pan', dragging: false,
  lastX: 0, lastY: 0, measurePts: [], strokes: [], curStroke: null,
  monMode: 2, highlightMon: ''
};

window.toggleLayer = function(k){
  mapLayers[k] = !mapLayers[k];
  const btn = document.getElementById('btnL_' + k);
  if(btn) btn.className = 'btn btn-sm ' + (mapLayers[k] ? 'btn-on' : 'btn-off');
  window.drawTacMap();
};

function rmZoom(delta){
  rmState.zoom = Math.max(1.0, Math.min(4.0, +(rmState.zoom + delta).toFixed(1)));
  if(rmState.zoom === 1.0){ rmState.panX = 0; rmState.panY = 0; }
  const lbl = document.getElementById('rmZoomLbl');
  if(lbl) lbl.innerText = rmState.zoom.toFixed(1) + 'x';
  window.drawTacMap();
}

function rmResetView(){
  rmState.zoom = 1.0; rmState.panX = 0; rmState.panY = 0;
  const lbl = document.getElementById('rmZoomLbl');
  if(lbl) lbl.innerText = '1.0x';
  window.drawTacMap();
}

function setMapTool(t){
  rmState.tool = t;
  for(const k of ['pan','measure','draw']){
    const b = document.getElementById('tool' + k[0].toUpperCase() + k.slice(1));
    if(b) b.className = 'btn btn-sm ' + (t === k ? 'btn-on' : 'btn-off');
  }
  const cv = document.getElementById('tacCanvas');
  if(cv) cv.style.cursor = (t === 'pan') ? 'grab' : 'crosshair';
  if(t !== 'measure'){ rmState.measurePts = []; const mo = document.getElementById('rmMeasureOut'); if(mo) mo.innerText = ''; }
  window.drawTacMap();
}

function clearMapDrawings(){
  rmState.strokes = []; rmState.measurePts = [];
  const mo = document.getElementById('rmMeasureOut');
  if(mo) mo.innerText = '';
  window.drawTacMap();
}

function cycleMonMode(){
  rmState.monMode = (rmState.monMode + 2) % 3;
  const b = document.getElementById('btnMonMode');
  const names = ['??????', '?????? ??????', '?????? + ?????'];
  if(b) b.innerText = names[rmState.monMode];
  window.drawTacMap();
}

function filterMonuments(){
  const q = (document.getElementById('monSearch')?.value || '').toLowerCase().trim();
  const box = document.getElementById('monListBox');
  if(!box) return;
  const raw = window.mapCache || (typeof mapCache !== 'undefined' ? mapCache : null);
  const mc = raw ? (raw.data || raw) : {};
  const mons = Array.isArray(mc.monuments) ? mc.monuments : [];
  const list = mons.filter(m => !q || String(m.name||'').toLowerCase().includes(q));
  box.innerHTML = list.map(m => {
    const nm = String(m.name||'').replace(/_/g, ' ');
    return `<button class="btn btn-sm ${rmState.highlightMon===nm?'btn-on':'btn-off'}" style="padding:3px 7px;font-size:11px" onclick="selectMonument('${nm}')">??? ${nm}</button>`;
  }).join('');
}

function selectMonument(name){
  rmState.highlightMon = (rmState.highlightMon === name) ? '' : name;
  filterMonuments(); window.drawTacMap();
}

function canvasToMapCoords(cv, clientX, clientY){
  const rect = cv.getBoundingClientRect();
  const sx = (clientX - rect.left) * (600 / rect.width);
  const sy = (clientY - rect.top) * (600 / rect.height);
  return {
    x: Math.max(0, Math.min(600, (sx - rmState.panX) / rmState.zoom)),
    y: Math.max(0, Math.min(600, (sy - rmState.panY) / rmState.zoom))
  };
}

function bindTacCanvasEvents(){
  const cv = document.getElementById('tacCanvas');
  if(!cv || cv.dataset.rmBound) return;
  cv.dataset.rmBound = '1';
  cv.addEventListener('wheel', (e) => { e.preventDefault(); rmZoom(e.deltaY < 0 ? 0.3 : -0.3); }, {passive: false});
  cv.addEventListener('mousedown', (e) => {
    const pt = canvasToMapCoords(cv, e.clientX, e.clientY);
    if(rmState.tool === 'pan'){
      rmState.dragging = true; rmState.lastX = e.clientX; rmState.lastY = e.clientY; cv.style.cursor = 'grabbing';
    } else if(rmState.tool === 'measure'){
      if(rmState.measurePts.length >= 2) rmState.measurePts = [];
      rmState.measurePts.push(pt);
      if(rmState.measurePts.length === 2){
        const raw = window.mapCache || (typeof mapCache !== 'undefined' ? mapCache : null);
        const mc = raw ? (raw.data || raw) : {};
        const msize = mc.size || 4200;
        const dist = Math.round(Math.hypot((rmState.measurePts[1].x - rmState.measurePts[0].x)/600*msize, (rmState.measurePts[1].y - rmState.measurePts[0].y)/600*msize));
        const mo = document.getElementById('rmMeasureOut');
        if(mo) mo.innerText = `?? ${dist} ? (~${(dist/146.3).toFixed(1)} ??.)`;
      }
      window.drawTacMap();
    } else if(rmState.tool === 'draw'){
      rmState.curStroke = [pt]; rmState.strokes.push(rmState.curStroke);
    }
  });
  window.addEventListener('mousemove', (e) => {
    if(rmState.dragging && rmState.tool === 'pan'){
      const rect = cv.getBoundingClientRect();
      rmState.panX += (e.clientX - rmState.lastX) * (600 / rect.width);
      rmState.panY += (e.clientY - rmState.lastY) * (600 / rect.height);
      rmState.lastX = e.clientX; rmState.lastY = e.clientY; window.drawTacMap();
    } else if(rmState.curStroke && rmState.tool === 'draw'){
      rmState.curStroke.push(canvasToMapCoords(cv, e.clientX, e.clientY)); window.drawTacMap();
    }
  });
  window.addEventListener('mouseup', () => {
    if(rmState.dragging){ rmState.dragging = false; cv.style.cursor = 'grab'; }
    rmState.curStroke = null;
  });
}

window.drawTacMap = function(passedMc){
  bindTacCanvasEvents();
  const raw = passedMc || window.mapCache || (typeof mapCache !== 'undefined' ? mapCache : null);
  if(!raw) return;
  const mc = raw.data ? raw.data : raw;
  if(!mc || !mc.img) return;
  const cv = document.getElementById('tacCanvas');
  if(!cv) return;
  const ctx = cv.getContext('2d');
  const img = new Image();
  img.onload = () => {
    ctx.save();
    ctx.clearRect(0, 0, 600, 600);
    ctx.translate(rmState.panX, rmState.panY);
    ctx.scale(rmState.zoom, rmState.zoom);
    ctx.drawImage(img, 0, 0, 600, 600);

    const msize = mc.size || 4200, pxPerMeter = 600 / msize;
    let cWater=0, cSand=0, cSnow=0, cForest=0, cJungle=0, cTundra=0;

    try {
      const idata = ctx.getImageData(0, 0, 600, 600), d = idata.data;
      const orig = new Uint8ClampedArray(d);
      const water = new Uint8Array(360000);
      for(let p = 0; p < 360000; p++){
        const i = p * 4, r = orig[i], g = orig[i+1], b = orig[i+2];
        if(b > r + 14 && b > g + 4 && b > 52) water[p] = 1;
      }

      const distToLand = new Float32Array(360000), distToWater = new Float32Array(360000);
      distToLand.fill(9999); distToWater.fill(9999);
      for(let p = 0; p < 360000; p++){ if(water[p]) distToWater[p] = 0; else distToLand[p] = 0; }
      for(let y = 1; y < 599; y++){
        for(let x = 1; x < 599; x++){
          const p = y * 600 + x;
          distToLand[p] = Math.min(distToLand[p], distToLand[p-1]+1, distToLand[p-600]+1, distToLand[p-601]+1.41);
          distToWater[p] = Math.min(distToWater[p], distToWater[p-1]+1, distToWater[p-600]+1, distToWater[p-601]+1.41);
        }
      }
      for(let y = 598; y > 0; y--){
        for(let x = 598; x > 0; x--){
          const p = y * 600 + x;
          distToLand[p] = Math.min(distToLand[p], distToLand[p+1]+1, distToLand[p+600]+1, distToLand[p+601]+1.41);
          distToWater[p] = Math.min(distToWater[p], distToWater[p+1]+1, distToWater[p+600]+1, distToWater[p+601]+1.41);
        }
      }

      const needPixel = mapLayers.spawn || mapLayers.ore || mapLayers.hemp || mapLayers.animals || mapLayers.cargo || mapLayers.nobuild || mapLayers.tracks;
      for(let y = 0; y < 600; y++){
        for(let x = 0; x < 600; x++){
          const p = y * 600 + x, i = p * 4;
          const r = orig[i], g = orig[i+1], b = orig[i+2];
          const isW = water[p] === 1;
          const isSand = !isW && (r > 155 && g > 135 && b > 80 && b < 175 && (r - b) > 20);
          const isSnow = !isW && (r > 188 && g > 188 && b > 192 && Math.abs(r - b) < 20);
          const isJungle = !isW && (g > r + 18 && g > b + 22 && g < 125);
          const isGrass = !isW && !isJungle && (g > r + 8 && g > b + 10 && g >= 75);
          const isRoad = !isW && !isSnow && Math.abs(r - g) < 9 && Math.abs(g - b) < 9 && r > 78 && r < 142;

          if(isW) cWater++; else if(isSnow) cSnow++; else if(isSand) cSand++; else if(isJungle) cJungle++; else if(isGrass) cForest++; else cTundra++;
          if(!needPixel) continue;

          if(mapLayers.cargo && isW){
            const mOff = distToLand[p] / pxPerMeter;
            if(mOff >= 185 && mOff <= 215 && ((x + y) % 12 < 7)){ d[i] = 56; d[i+1] = 189; d[i+2] = 248; }
          }
          if(isW) continue;

          if(mapLayers.spawn && !isSnow && y > 180){
            const mSea = distToWater[p] / pxPerMeter;
            if(isSand && mSea >= 2 && mSea <= 32){ d[i] = 34; d[i+1] = 211; d[i+2] = 238; }
          }
          if(mapLayers.nobuild && isRoad){ d[i] = Math.min(255, r + 110); d[i+1] = Math.round(g * 0.4); d[i+2] = Math.round(b * 0.4); }
          if(mapLayers.tracks && Math.abs(r - g) < 10 && Math.abs(g - b) < 10 && r >= 50 && r <= 76){ d[i] = 245; d[i+1] = 158; d[i+2] = 11; }
          if(mapLayers.ore && x > 1 && x < 598 && y > 1 && y < 598){
            const lum = (r + g + b) / 3;
            const slope = Math.abs(lum - (orig[i+4]+orig[i+5]+orig[i+6])/3) + Math.abs(lum - (orig[i+2400]+orig[i+2401]+orig[i+2402])/3);
            if(slope > 15 || (isSnow && slope > 9)){ d[i] = Math.min(255, Math.round(r * 0.65 + 110)); d[i+1] = Math.min(255, Math.round(g * 0.55 + 55)); d[i+2] = Math.round(b * 0.35); }
          } else if(mapLayers.hemp && (isGrass || isJungle)){ d[i] = Math.round(r * 0.55); d[i+1] = Math.min(255, Math.round(g * 0.75 + 65)); d[i+2] = Math.round(b * 0.55); }
          else if(mapLayers.animals && (isGrass || isTundra)){ d[i] = Math.min(255, Math.round(r * 0.75 + 65)); d[i+1] = Math.min(255, Math.round(g * 0.65 + 35)); d[i+2] = Math.round(b * 0.45); }
        }
      }
      if(needPixel) ctx.putImageData(idata, 0, 0);
    } catch(e) {}
﻿    const tot = 360000, land = Math.max(1, tot - cWater);
    const bBox = document.getElementById('rmBiomeStats');
    if(bBox && (cWater + cForest + cSnow + cSand + cTundra + cJungle) > 0){
      bBox.innerHTML = `Size: <b>${msize}</b> | Суша: <b>${Math.round(land/tot*100)}%</b><br>🌲 Лес: <b>${(cForest/land*100).toFixed(1)}%</b> • ❄️ Снег: <b>${(cSnow/land*100).toFixed(1)}%</b> • 🏜️ Пустыня: <b>${(cSand/land*100).toFixed(1)}%</b><br>🏔️ Тундра: <b>${(cTundra/land*100).toFixed(1)}%</b> • 🌴 Джунгли: <b>${(cJungle/land*100).toFixed(1)}%</b>`;
    }

    const mons = Array.isArray(mc.monuments) ? mc.monuments : [];
    const nbRadiusPx = Math.max(16, 150 * pxPerMeter);
    for(const mon of mons){
      const mx = (mon.x / msize) * 600, my = (1 - mon.y / msize) * 600;
      const mname = String(mon.name || '').replace(/_/g, ' ');
      const isHi = (rmState.highlightMon && mname.toLowerCase().includes(rmState.highlightMon.toLowerCase()));
      if(mapLayers.nobuild){
        ctx.fillStyle = 'rgba(239, 68, 68, 0.25)'; ctx.strokeStyle = 'rgba(239, 68, 68, 0.85)'; ctx.lineWidth = 1.2;
        ctx.beginPath(); ctx.arc(mx, my, nbRadiusPx, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
      }
      if((rmState.monMode === 2 || isHi) && mname){
        ctx.font = isHi ? 'bold 12px sans-serif' : 'bold 10px sans-serif'; ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(0,0,0,0.95)';
        ctx.strokeText(mname, mx + 6, my + 4); ctx.fillStyle = isHi ? '#fde047' : '#ffffff'; ctx.fillText(mname, mx + 6, my + 4);
      }
    }

    if(mapLayers.grid){
      const gCol = document.getElementById('rmGridColor')?.value || '255,255,255';
      const gOp = (parseInt(document.getElementById('rmGridOp')?.value || '28', 10)) / 100;
      const cells = Math.floor(msize / 146.3), step = 600 / cells;
      ctx.strokeStyle = `rgba(${gCol},${gOp})`; ctx.lineWidth = 1; ctx.font = 'bold 9px monospace';
      for(let i = 0; i <= cells; i++){
        const p = i * step; ctx.beginPath(); ctx.moveTo(p,0); ctx.lineTo(p,600); ctx.stroke(); ctx.beginPath(); ctx.moveTo(0,p); ctx.lineTo(600,p); ctx.stroke();
        if(i < cells){ const lbl = i<26 ? String.fromCharCode(65+i) : ('A'+String.fromCharCode(65+i-26)); ctx.fillStyle = `rgba(${gCol},${Math.min(1, gOp+0.4)})`; ctx.fillText(lbl+'0', p+2, 10); if(i>0) ctx.fillText('A'+i, 2, p+10); }
      }
    }

    ctx.strokeStyle = '#ef4444'; ctx.lineWidth = 3; ctx.lineCap = 'round';
    for(const st of rmState.strokes){ if(st.length<2) continue; ctx.beginPath(); ctx.moveTo(st[0].x,st[0].y); for(let i=1;i<st.length;i++) ctx.lineTo(st[i].x,st[i].y); ctx.stroke(); }
    if(rmState.measurePts.length > 0){
      ctx.fillStyle = '#38bdf8'; for(const p of rmState.measurePts){ ctx.beginPath(); ctx.arc(p.x,p.y,5,0,Math.PI*2); ctx.fill(); }
      if(rmState.measurePts.length === 2){ ctx.strokeStyle='#38bdf8'; ctx.lineWidth=2; ctx.beginPath(); ctx.moveTo(rmState.measurePts[0].x,rmState.measurePts[0].y); ctx.lineTo(rmState.measurePts[1].x,rmState.measurePts[1].y); ctx.stroke(); }
    }

    ctx.font = 'bold 11px sans-serif'; ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(0,0,0,0.92)';
    for(const t of (mc.targets || [])){ const pos = typeof gridToNorm === 'function' ? gridToNorm(t.sq, msize) : null; if(!pos) continue; const x = pos.nx*600, y = pos.ny*600; ctx.fillStyle = '#ff9800'; ctx.beginPath(); ctx.arc(x,y,6,0,Math.PI*2); ctx.fill(); ctx.stroke(); const txt = '🎯 ' + t.sq + ' ' + (t.owners || ''); ctx.strokeText(txt, x+9, y+4); ctx.fillStyle = '#ffcc80'; ctx.fillText(txt, x+9, y+4); }
    for(const m of (mc.team || [])){ const x = (m.x/msize)*600, y = (1 - m.y/msize)*600; ctx.fillStyle = m.online ? '#22c55e' : '#94a3b8'; ctx.beginPath(); ctx.arc(x,y,6,0,Math.PI*2); ctx.fill(); ctx.stroke(); const txt = m.name || 'Тимейт'; ctx.strokeText(txt, x+9, y+4); ctx.fillStyle = '#ffffff'; ctx.fillText(txt, x+9, y+4); }
    for(const ev of (mc.events || [])){ const x = (ev.x/msize)*600, y = (1 - ev.y/msize)*600; ctx.fillStyle = '#ef4444'; ctx.beginPath(); ctx.arc(x,y,7,0,Math.PI*2); ctx.fill(); ctx.stroke(); const txt = ev.label || 'Ивент'; ctx.strokeText(txt, x+9, y+4); ctx.fillStyle = '#fca5a5'; ctx.fillText(txt, x+9, y+4); }
    ctx.restore();
  };
  let s = String(mc.img || '').replace(/\s+/g, '');
  if(s && !s.startsWith('data:') && !s.startsWith('http') && !s.startsWith('/')){ s = 'data:image/jpeg;base64,' + s; }
  if(s){
    img.onerror = ()=>{ img.onload(); };
    img.src = s;
  } else {
    img.onload();
  }
};


window.refreshTacMap = async function(){
  const st = document.getElementById('rmStatus');
  if(st) st.innerText = '\u23f3 \u0417\u0430\u0433\u0440\u0443\u0437\u043a\u0430 \u043a\u0430\u0440\u0442\u044b...';
  try {
    const tok = localStorage.getItem('sachelko_tok') || '';
    const r = await fetch('/api/map_data', { headers: { 'X-Auth-Token': tok } });
    const j = await r.json();
    if(!j.ok){ if(st) st.innerText = '\u26a0\ufe0f ' + (j.err || 'Err'); return; }
    window.mapCache = j.data || j;
    if(st) st.innerText = '\u0421\u043b\u043e\u0438 (Heatmaps) \u2014 \u0432\u0441\u0442\u0430\u0432\u044c\u0442\u0435 \u043a\u0430\u0440\u0442\u0438\u043d\u043a\u0443 Ctrl+V \u0438\u043b\u0438 \u{1F4C1} \u0424\u0430\u0439\u043b:';
    window.drawTacMap(window.mapCache);
  } catch(e) {
    if(st) st.innerText = 'Err: ' + e;
  }
};

document.addEventListener('change', (e) => {
  if(e.target && e.target.tagName === 'SELECT'){
    setTimeout(() => window.refreshTacMap(), 600);
  }
});

setTimeout(() => { window.refreshTacMap(); }, 600);


(function(){
  if(document.getElementById('rmUrlBinder')) return;
  const mk = document.createElement('div');
  mk.id = 'rmUrlBinder';
  document.body.appendChild(mk);

  setInterval(()=>{
    const inp = Array.from(document.querySelectorAll('input')).find(i => (i.placeholder||'').toLowerCase().includes('rustmaps'));
    if(!inp || inp.dataset.rmBound) return;
    const btn = inp.parentElement ? inp.parentElement.querySelector('button') : null;
    if(!btn) return;
    inp.dataset.rmBound = '1';
    btn.onclick = async (e)=>{
      e.preventDefault();
      const url = (inp.value || '').trim();
      const st = document.getElementById('rmStatus');
      if(st) st.innerText = '\u23f3 \u0417\u0430\u0433\u0440\u0443\u0436\u0430\u0435\u043c \u043a\u0430\u0440\u0442\u0443 RustMaps...';
      try{
        const tok = localStorage.getItem('sachelko_tok') || '';
        const r = await fetch('/api/map_rustmaps', {
          method: 'POST',
          headers: {'Content-Type':'application/json', 'X-Auth-Token': tok},
          body: JSON.stringify({url})
        });
        const j = await r.json();
        if(j.ok && j.data){
          window.mapCache = j.data;
          if(st) st.innerText = '\u2705 \u041a\u0430\u0440\u0442\u0430 \u0437\u0430\u0433\u0440\u0443\u0436\u0435\u043d\u0430 (' + (j.data.size || 4250) + ')';
          if(window.drawTacMap) window.drawTacMap(j.data);
        } else {
          if(st) st.innerText = '\u26a0\ufe0f ' + (j.err || '?????? ????????');
        }
      }catch(err){
        if(st) st.innerText = 'Err: ' + err;
      }
    };
  }, 800);
})();


(function(){
  if(document.getElementById('rmCapBtnInjected')) return;
  const mk = document.createElement('div'); mk.id = 'rmCapBtnInjected'; document.body.appendChild(mk);
  setInterval(()=>{
    const refBtn = Array.from(document.querySelectorAll('button')).find(b => (b.innerText||'').includes('\u041e\u0411\u041d\u041e\u0412\u0418\u0422\u042c \u041f\u041e\u0417\u0418\u0426\u0418\u0418'));
    if(!refBtn || document.getElementById('btnCaptureMapNow')) return;
    const b = document.createElement('button');
    b.id = 'btnCaptureMapNow';
    b.type = 'button';
    b.className = 'btn btn-on';
    b.style.cssText = 'width:100%;margin-top:8px;background:linear-gradient(90deg,#16a34a,#22c55e);border:none;font-weight:800';
    b.innerText = '\ud83d\udcf8 \u0421\u041d\u042f\u0422\u042c \u041a\u0410\u0420\u0422\u0423 \u0418\u0417 \u0418\u0413\u0420\u042b (Alt + M)';
    b.onclick = ()=>{
      if(window.pywebview && window.pywebview.api && window.pywebview.api.capture_map){
        window.pywebview.api.capture_map();
      } else {
        alert('\u041e\u0442\u043a\u0440\u043e\u0439\u0442\u0435 \u043a\u0430\u0440\u0442\u0443 \u0432 Rust (G) \u0438 \u043d\u0430\u0436\u043c\u0438\u0442\u0435 Alt + M!');
      }
    };
    refBtn.parentElement.appendChild(b);
  }, 800);
})();
