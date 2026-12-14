(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  let apiKey = '';
  let donors = [];
  let predictions = [];
  let selectedDonorId = null;
  let chart = null;
  const money = (value) => value == null || value === '' ? '—' : `${Number(value).toLocaleString('da-DK',{maximumFractionDigits:0})} kr./md.`;
  const dateText = (value) => value ? new Date(value).toLocaleDateString('da-DK') : '—';
  const riskName = (level) => ({high:'Høj risiko',medium:'Middel risiko',low:'Lav risiko'}[level] || 'Ikke beregnet');
  const score = (p) => p && p.churn_probability != null ? Number(p.churn_probability) * 100 : null;
  const predictionFor = (id) => predictions.find((p) => Number(p.donor_id) === Number(id));
  const escapeHtml = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

  async function request(path, options = {}) {
    const response = await fetch(path, { ...options, headers: { 'X-API-Key': apiKey, ...(options.headers || {}) } });
    if (response.status === 401) throw new Error('API-nøglen blev afvist. Kontrollér, at den er identisk med API_KEY i .env.');
    if (response.status === 503) throw new Error('API-adgangskontrol er ikke konfigureret korrekt i backend.');
    if (!response.ok) {
      let detail = `HTTP ${response.status}`;
      try { const body = await response.json(); detail = body.detail || detail; } catch (_) { /* no JSON body */ }
      throw new Error(detail);
    }
    return response.json();
  }
  function setConnection(ok, text) { $('connectionDot').classList.toggle('online', ok); $('connectionText').textContent = text; }
  function toast(message) { const el=$('toast'); el.textContent=message; el.classList.add('show'); setTimeout(()=>el.classList.remove('show'),2800); }
  function setBusy(button, busy, text) { button.disabled=busy; if (busy) { button.dataset.original=button.textContent; button.textContent=text; } else if (button.dataset.original) { button.textContent=button.dataset.original; } }

  async function loadData() {
    setConnection(false, 'Henter data …');
    const [donorData, predictionData] = await Promise.all([
      request('/api/donors?limit=200&offset=0'),
      request('/api/churn/predictions')
    ]);
    donors = donorData;
    predictions = predictionData.predictions || [];
    renderAll(predictionData.note || '');
    setConnection(true, 'Forbundet');
    $('lastUpdated').textContent = `Opdateret ${new Date().toLocaleTimeString('da-DK',{hour:'2-digit',minute:'2-digit'})}`;
    $('authPanel').classList.add('connected');
  }
  function renderAll(note) { renderKpis(); renderChart(); renderDonors(); renderInactive(); $('modelNote').textContent=note; }
  function renderKpis() {
    const active = donors.filter(d => String(d.status).toLowerCase()==='active');
    const scored = active.map(d=>predictionFor(d.id)).filter(Boolean);
    const high = scored.filter(p=>p.risk_level==='high').length;
    const medium = scored.filter(p=>p.risk_level==='medium').length;
    const low = scored.filter(p=>p.risk_level==='low').length;
    const avg = scored.length ? scored.reduce((sum,p)=>sum+score(p),0)/scored.length : null;
    $('kpiDonors').textContent=active.length;
    $('kpiHigh').textContent=high;
    $('kpiMedium').textContent=medium;
    $('kpiAverage').textContent=avg==null?'—':`${Math.round(avg)} / 100`;
    $('activeCount').textContent=active.length;
    $('scoredCount').textContent=scored.length;
    $('runHigh').textContent=high;
    $('runMedium').textContent=medium;
    $('chartTotal').textContent=active.length;
    $('runTitle').textContent=scored.length ? 'Churn-analyse gennemført' : 'Ingen beregning endnu';
    $('runDescription').textContent=scored.length ? `${scored.length} aktive donorer har en gemt churn-vurdering.` : 'Kør en churn-analyse for at se de seneste resultater.';
    $('runStatus').textContent=scored.length ? 'Resultater tilgængelige' : 'Afventer';
  }
  function renderChart() {
    const active=donors.filter(d=>String(d.status).toLowerCase()==='active');
    const scored=active.map(d=>predictionFor(d.id)).filter(Boolean);
    const values=['high','medium','low'].map(level=>scored.filter(p=>p.risk_level===level).length);
    const ctx=$('riskChart');
    if(chart) chart.destroy();
    chart=new Chart(ctx,{type:'doughnut',data:{labels:['Høj risiko','Middel risiko','Lav risiko'],datasets:[{data:values,backgroundColor:['#ef5264','#e9bd3f','#18c58f'],borderColor:'#1b2532',borderWidth:3,hoverOffset:5}]},options:{responsive:true,maintainAspectRatio:false,cutout:'68%',plugins:{legend:{display:false},tooltip:{callbacks:{label:(c)=>`${c.label}: ${c.raw}`}}}}});
    $('chartLegend').innerHTML=[['Høj risiko',values[0],'#ef5264'],['Middel risiko',values[1],'#e9bd3f'],['Lav risiko',values[2],'#18c58f']].map(([label,n,color])=>`<span><i class="legend-dot" style="background:${color}"></i>${label}: ${n}</span>`).join('');
  }
  function renderDonors() {
    const query=$('searchInput').value.trim().toLocaleLowerCase('da-DK');
    const risk=$('riskFilter').value; const sort=$('sortSelect').value;
    let rows=donors.filter(d=>String(d.status).toLowerCase()==='active').map(d=>({...d,prediction:predictionFor(d.id)})).filter(d=>String(d.full_name).toLocaleLowerCase('da-DK').includes(query));
    rows=rows.filter(d=>risk==='all'||(risk==='none'?!d.prediction:d.prediction?.risk_level===risk));
    rows.sort((a,b)=>sort==='name'?a.full_name.localeCompare(b.full_name,'da'):sort==='asc'?(score(a.prediction)??-1)-(score(b.prediction)??-1):(score(b.prediction)??-1)-(score(a.prediction)??-1));
    const activeCount=donors.filter(d=>String(d.status).toLowerCase()==='active').length;
    $('donorCountLabel').textContent=`${rows.length} af ${activeCount} aktive donorer`;
    $('donorRows').innerHTML=rows.length?rows.map(d=>{const s=score(d.prediction);const level=d.prediction?.risk_level;return `<tr data-id="${d.id}" class="${Number(selectedDonorId)===Number(d.id)?'selected':''}"><td class="donor-cell">${escapeHtml(d.full_name)}</td><td>${money(d.regular_amount)}</td><td>${s==null?'—':`<span class="score-number">${Math.round(s)} / 100</span><div class="score-track"><div class="score-fill" style="width:${Math.max(0,Math.min(100,s))}%"></div></div>`}</td><td>${level?`<span class="risk-tag risk-${level}">${riskName(level)}</span>`:'<span class="muted">Ikke beregnet</span>'}<div class="muted" style="font-size:10px;margin-top:4px">${escapeHtml(d.status)}</div></td></tr>`}).join(''):'<tr><td colspan="4" class="empty">Ingen donorer matcher søgningen.</td></tr>';
    $('donorRows').querySelectorAll('tr[data-id]').forEach(row=>row.addEventListener('click',()=>selectDonor(Number(row.dataset.id))));
  }
  function selectDonor(id) {
    selectedDonorId=id; const d=donors.find(x=>Number(x.id)===id); const p=predictionFor(id); if(!d)return;
    const s=score(p);
    $('donorDetail').innerHTML=`<div class="profile-head"><div><div class="profile-name">${escapeHtml(d.full_name)}</div><div class="profile-meta">${escapeHtml(d.email||'Ingen e-mail')} · ${escapeHtml(d.phone||'Intet telefonnummer')}</div><span class="risk-tag risk-${p?.risk_level||'low'}">${riskName(p?.risk_level)}</span></div><div class="profile-score">${s==null?'—':Math.round(s)}<small>SCORE / 100</small></div></div><div class="profile-stats"><div><span>Fast bidrag</span><strong>${money(d.regular_amount)}</strong></div><div><span>Betalingsfrekvens</span><strong>${escapeHtml(d.payment_frequency||'—')}</strong></div><div><span>Status</span><strong>${escapeHtml(d.status)}</strong></div></div><p class="profile-meta">Donor siden: ${dateText(d.donor_since)} · Donor-ID: ${d.id}</p>`;
    const factors=p?.positive_factors||[];
    $('explanationDetail').innerHTML=p?(factors.length?`<p class="muted">Forhold modellen forbinder med øget churn-risiko:</p>${factors.slice(0,5).map(f=>`<div class="factor"><span>${escapeHtml(f.label||'Modelvariabel')}</span><b>${Number(f.shap_value||0)>=0?'+':''}${Number(f.shap_value||0).toFixed(3)}</b></div>`).join('')}`:'<p class="muted">Der er ikke gemt strukturerede SHAP-forklaringer for denne beregning. Kør en ny churn-analyse for at opdatere dem.</p>'):'<p class="muted">Der findes endnu ingen churn-score for denne donor.</p>';
    renderDonors();
  }
  function renderInactive() {
    const inactive=donors.filter(d=>['inactive','cancelled','canceled','terminated'].includes(String(d.status).toLowerCase()));
    $('inactiveCount').textContent=`${inactive.length} registreret`;
    $('inactiveRows').innerHTML=inactive.length?inactive.map(d=>`<tr><td class="donor-cell">${escapeHtml(d.full_name)}</td><td>${escapeHtml(d.status)}</td><td>${dateText(d.donor_since)}</td><td>${money(d.regular_amount)}</td></tr>`).join(''):'<tr><td colspan="4" class="empty">Ingen inaktive donorer er registreret.</td></tr>';
  }
  async function connect(key) {
    apiKey=key.trim();
    try { await loadData(); $('authError').textContent=''; $('authPanel').querySelector('p').textContent='Forbindelsen er aktiv. API-nøglen opbevares kun i denne browsersession.'; toast('Forbundet til donor-API’et'); }
    catch(err){apiKey='';setConnection(false,'Ikke forbundet');$('authError').textContent=err.message;}
  }
  $('authForm').addEventListener('submit',e=>{e.preventDefault();connect($('apiKeyInput').value);});
  $('refreshBtn').addEventListener('click',async()=>{if(!apiKey){toast('Indtast API-nøglen først');return;}try{await loadData();toast('Dashboard opdateret');}catch(e){toast(e.message);}});
  $('searchInput').addEventListener('input',renderDonors);$('riskFilter').addEventListener('change',renderDonors);$('sortSelect').addEventListener('change',renderDonors);
  document.querySelectorAll('.tab').forEach(button=>button.addEventListener('click',()=>{document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('active',b===button));document.querySelectorAll('.tab-panel').forEach(p=>p.classList.toggle('hidden',p.id!==`panel-${button.dataset.tab}`));}));
  $('predictBtn').addEventListener('click',async()=>{const btn=$('predictBtn');setBusy(btn,true,'Beregner …');$('predictResult').textContent='';try{const result=await request('/api/churn/predictions',{method:'POST'});await loadData();$('predictResult').textContent=`Beregningen er gemt for ${(result.predictions||[]).length} donorer.`;}catch(e){$('predictResult').textContent=e.message;}finally{setBusy(btn,false);}});
  $('trainBtn').addEventListener('click',async()=>{const btn=$('trainBtn');setBusy(btn,true,'Træner …');$('trainResult').textContent='';try{const result=await request('/api/churn/train',{method:'POST'});$('trainResult').innerHTML=`<div class="factor"><span>Træningsdata</span><b>${result.training_records}</b></div><div class="factor"><span>Accuracy</span><b>${(result.accuracy*100).toFixed(1)}%</b></div><div class="factor"><span>Precision / Recall / F1</span><b>${(result.precision*100).toFixed(1)}% / ${(result.recall*100).toFixed(1)}% / ${(result.f1_score*100).toFixed(1)}%</b></div><p class="muted">${escapeHtml(result.note||'')}</p>`;}catch(e){$('trainResult').textContent=e.message;}finally{setBusy(btn,false);}});
  // Session-only: no API key is persisted to localStorage, cookies or source files.
})();
