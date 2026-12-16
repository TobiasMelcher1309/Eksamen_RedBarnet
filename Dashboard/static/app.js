(() => {
  'use strict';
  const $ = (id) => document.getElementById(id);
  let apiKey = '';
  let donors = [];
  let predictions = [];
  let workflowCases = [];
  let selectedDonorId = null;
  let chart = null;
  const money = (value) => value == null || value === '' ? '—' : `${Number(value).toLocaleString('da-DK',{maximumFractionDigits:0})} kr./md.`;
  const dateText = (value) => value ? new Date(value).toLocaleDateString('da-DK') : '—';
  const riskName = (level) => ({high:'Høj risiko',medium:'Middel risiko',low:'Lav risiko'}[level] || 'Ikke beregnet');
  const score = (p) => p && p.churn_probability != null ? Number(p.churn_probability) * 100 : null;
  const predictionFor = (id) => predictions.find((p) => Number(p.donor_id) === Number(id));
  const escapeHtml = (value) => String(value ?? '').replace(/[&<>"']/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

  async function request(path, options = {}) {
    const response = await fetch(path, { credentials: 'same-origin', ...options, headers: { ...(options.headers || {}) } });
    if (response.status === 401) throw new Error('Din session er udløbet. Log ind igen.');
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
    const [donorData, predictionData, caseData] = await Promise.all([
      request('/api/donors?limit=200&offset=0'),
      request('/api/churn/predictions'),
      request('/api/workflow/cases')
    ]);
    donors = donorData;
    predictions = predictionData.predictions || [];
    workflowCases = caseData || [];
    renderAll(predictionData.note || '');
    setConnection(true, 'Forbundet');
    $('lastUpdated').textContent = `Opdateret ${new Date().toLocaleTimeString('da-DK',{hour:'2-digit',minute:'2-digit'})}`;

  }
  function renderAll(note) {
    renderKpis(); renderChart(); renderInactive(); renderWorkflowCases();
    if (!selectedDonorId || !donors.some(d => Number(d.id) === Number(selectedDonorId))) {
      selectedDonorId = donors.find(d => String(d.status).toLowerCase() === 'active')?.id ?? null;
    }
    renderDonors();
    if (selectedDonorId != null) selectDonor(Number(selectedDonorId));
    $('modelNote').textContent=note;
  }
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
    selectedDonorId=id;
    const d=donors.find(x=>Number(x.id)===id);
    const p=predictionFor(id);
    if(!d)return;
    const s=score(p);
    const isActive=String(d.status).toLowerCase()==='active';
    const activeCase=workflowCases.find(c=>Number(c.donor_id)===Number(id)&&['open','in_progress'].includes(c.status));
    const actionText = p?.risk_level === 'high'
      ? 'Prioritér personlig kontakt. Undersøg betalingsproblemer, ændringer i donationsønsker og om aftalen stadig passer.'
      : p?.risk_level === 'medium'
        ? 'Overvej en venlig opfølgning og spørg, om donor ønsker hjælp eller ændringer i aftalen.'
        : 'Fortsæt almindelig donorpleje og følg udviklingen ved næste analyse.';
    const caseStatus = activeCase ? (activeCase.status==='open'?'Åben':'Under behandling') : '';
    $('selectedDonorLabel').textContent=d.full_name;
    $('donorDetail').innerHTML=`
      <div class="profile-head">
        <div><div class="profile-name">${escapeHtml(d.full_name)}</div>
          <div class="profile-meta">${escapeHtml(d.email||'Ingen e-mail registreret')}<br>${escapeHtml(d.phone||'Intet telefonnummer registreret')}</div>
          <span class="risk-tag risk-${p?.risk_level||'low'}">${riskName(p?.risk_level)}</span>
        </div>
        <div class="profile-score ${p?.risk_level==='high'?'score-high':p?.risk_level==='medium'?'score-medium':'score-low'}">${s==null?'—':Math.round(s)}<small>CHURN / 100</small></div>
      </div>
      <div class="profile-section-title">Donoroplysninger</div>
      <div class="profile-info-grid">
        <div><span>Fast bidrag</span><strong>${money(d.regular_amount)}</strong></div>
        <div><span>Betalingsfrekvens</span><strong>${escapeHtml(d.payment_frequency||'—')}</strong></div>
        <div><span>Donor siden</span><strong>${dateText(d.donor_since)}</strong></div>
        <div><span>Donorstatus</span><strong>${escapeHtml(d.status)}</strong></div>
        <div><span>Donor-ID</span><strong>#${d.id}</strong></div>
        <div><span>Churn-vurdering</span><strong>${s==null?'Ikke beregnet':`${Math.round(s)} / 100`}</strong></div>
      </div>
      <div class="recommendation-card"><div class="recommendation-label">ANBEFALET NÆSTE SKRIDT</div><p>${escapeHtml(actionText)}</p></div>
      ${activeCase?`<div class="existing-case"><b>Der findes allerede en opfølgningssag</b><span>Status: ${caseStatus}</span></div>`:''}
      <button class="btn btn-primary create-case-cta" id="createCaseBtn" ${!isActive||activeCase?'disabled':''}>
        ${activeCase?'Opfølgningssag allerede oprettet':isActive?'＋ Opret opfølgningssag':'Inaktiv donor – sag kan ikke oprettes'}
      </button>
      ${activeCase?'<p class="cta-hint">Du kan følge sagen under fanen “Donoropfølgning”.</p>':isActive?'<p class="cta-hint">Opret en sag for at registrere og følge medarbejderens indsats.</p>':''}`;
    const createCaseButton=$('createCaseBtn');
    if(createCaseButton && !createCaseButton.disabled) createCaseButton.addEventListener('click',()=>createWorkflowCase(d.id));

    renderDonors();
  }
  function renderWorkflowCases() {
    $('caseCount').textContent=`${workflowCases.length} sager`;
    $('workflowRows').innerHTML=workflowCases.length?workflowCases.map(c=>{
      const statusLabel={open:'Åben',in_progress:'Under behandling',closed:'Afsluttet'}[c.status]||c.status;
      const nextStatus=c.status==='open'?'in_progress':'closed';
      const actionLabel=c.status==='open'?'Start behandling':c.status==='in_progress'?'Afslut sag':'Afsluttet';
      return `<tr><td class="donor-cell">${escapeHtml(c.donor_name)}</td><td>${escapeHtml(c.reason||'—')}</td><td>${escapeHtml(c.recommendation||'—')}</td><td>${escapeHtml(statusLabel)}</td><td>${c.status==='closed'?'—':`<button class="btn btn-quiet case-status-btn" data-id="${c.id}" data-status="${nextStatus}">${actionLabel}</button>`}</td></tr>`;
    }).join(''):'<tr><td colspan="5" class="empty">Der er endnu ikke oprettet opfølgningssager.</td></tr>';
    $('workflowRows').querySelectorAll('.case-status-btn').forEach(button=>button.addEventListener('click',()=>updateWorkflowCase(Number(button.dataset.id),button.dataset.status)));
  }
  async function createWorkflowCase(donorId) {
    $('workflowResult').textContent='Opretter opfølgningssag …';
    try {
      await request('/api/workflow/cases',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({donor_id:donorId})});
      workflowCases=await request('/api/workflow/cases');
      renderWorkflowCases();
      if (Number(selectedDonorId) === Number(donorId)) selectDonor(Number(donorId));
      $('workflowResult').textContent='Opfølgningssagen er oprettet.';
      toast('Opfølgningssag oprettet');
    } catch(error) { $('workflowResult').textContent=error.message; }
  }
  async function updateWorkflowCase(caseId,status) {
    try {
      await request(`/api/workflow/cases/${caseId}`,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({status})});
      workflowCases=await request('/api/workflow/cases');
      renderWorkflowCases();
      $('workflowResult').textContent='Sagens status er opdateret.';
    } catch(error) { $('workflowResult').textContent=error.message; }
  }
  function renderInactive() {
    const inactive=donors.filter(d=>['inactive','cancelled','canceled','terminated'].includes(String(d.status).toLowerCase()));
    $('inactiveCount').textContent=`${inactive.length} registreret`;
    $('inactiveRows').innerHTML=inactive.length?inactive.map(d=>`<tr><td class="donor-cell">${escapeHtml(d.full_name)}</td><td>${escapeHtml(d.status)}</td><td>${dateText(d.donor_since)}</td><td>${money(d.regular_amount)}</td></tr>`).join(''):'<tr><td colspan="4" class="empty">Ingen inaktive donorer er registreret.</td></tr>';
  }
  function showApplication(user) {
    $('loginScreen').classList.add('hidden');
    $('appContent').classList.remove('hidden');
    $('signedInUser').textContent = `${user.full_name} · ${user.email}`;
    $('userRole').textContent = user.role === 'admin' ? 'Administrator' : 'Medarbejder';
    $('adminPanel').classList.toggle('hidden', user.role !== 'admin');
    setConnection(true, 'Logget ind');
    loadData().catch(error => {
      setConnection(false, 'Forbindelsesfejl');
      toast(error.message);
    });
  }
  async function checkSession() {
    try {
      const user = await request('/api/auth/me');
      showApplication(user);
    } catch (_) {
      $('loginScreen').classList.remove('hidden');
      $('appContent').classList.add('hidden');
      setConnection(false, 'Ikke logget ind');
    }
  }
  $('loginForm').addEventListener('submit', async event => {
    event.preventDefault();
    const button = $('loginButton');
    setBusy(button, true, 'Logger ind …');
    $('authError').textContent = '';
    try {
      const response = await fetch('/api/auth/login', {
        method: 'POST', credentials: 'same-origin',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({email:$('loginEmail').value.trim(), password:$('loginPassword').value})
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || 'Login mislykkedes.');
      $('loginPassword').value = '';
      showApplication(result);
      toast('Du er logget ind');
    } catch (error) {
      $('authError').textContent = error.message;
    } finally { setBusy(button, false); }
  });
  $('logoutBtn').addEventListener('click', async () => {
    try { await fetch('/api/auth/logout', {method:'POST', credentials:'same-origin'}); }
    finally {
      $('appContent').classList.add('hidden');
      $('loginScreen').classList.remove('hidden');
      $('loginPassword').value = '';
      setConnection(false, 'Ikke logget ind');
      toast('Du er logget ud');
    }
  });
  $('createUserForm').addEventListener('submit', async event => {
    event.preventDefault();
    $('userResult').textContent = 'Opretter konto …';
    try {
      const result = await request('/api/auth/users', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({
          full_name:$('newUserName').value.trim(),
          email:$('newUserEmail').value.trim(),
          password:$('newUserPassword').value,
          role:$('newUserRole').value
        })
      });
      $('userResult').textContent = `Konto oprettet til ${result.full_name} (${result.email}).`;
      $('createUserForm').reset();
    } catch(error) { $('userResult').textContent = error.message; }
  });
  $('refreshCasesBtn').addEventListener('click',async()=>{try{workflowCases=await request('/api/workflow/cases');renderWorkflowCases();$('workflowResult').textContent='Sager opdateret.';}catch(e){$('workflowResult').textContent=e.message;}});
  $('refreshBtn').addEventListener('click',async()=>{try{await loadData();toast('Dashboard opdateret');}catch(e){toast(e.message);}});
  $('searchInput').addEventListener('input',renderDonors);$('riskFilter').addEventListener('change',renderDonors);$('sortSelect').addEventListener('change',renderDonors);
  document.querySelectorAll('.tab').forEach(button=>button.addEventListener('click',()=>{document.querySelectorAll('.tab').forEach(b=>b.classList.toggle('active',b===button));document.querySelectorAll('.tab-panel').forEach(p=>p.classList.toggle('hidden',p.id!==`panel-${button.dataset.tab}`));}));
  $('predictBtn').addEventListener('click',async()=>{const btn=$('predictBtn');setBusy(btn,true,'Beregner …');$('predictResult').textContent='';try{const result=await request('/api/churn/predictions',{method:'POST'});await loadData();$('predictResult').textContent=`Beregningen er gemt for ${(result.predictions||[]).length} donorer.`;}catch(e){$('predictResult').textContent=e.message;}finally{setBusy(btn,false);}});
  $('trainBtn').addEventListener('click',async()=>{const btn=$('trainBtn');setBusy(btn,true,'Træner …');$('trainResult').textContent='';try{const result=await request('/api/churn/train',{method:'POST'});$('trainResult').innerHTML=`<div class="factor"><span>Træningsdata</span><b>${result.training_records}</b></div><div class="factor"><span>Accuracy / balanced accuracy</span><b>${(result.accuracy*100).toFixed(1)}% / ${(result.balanced_accuracy*100).toFixed(1)}%</b></div><div class="factor"><span>Precision / Recall / Specificity / F1</span><b>${(result.precision*100).toFixed(1)}% / ${(result.recall*100).toFixed(1)}% / ${(result.specificity*100).toFixed(1)}% / ${(result.f1_score*100).toFixed(1)}%</b></div><div class="factor"><span>Forvekslingsmatrix (TN / FP / FN / TP)</span><b>${result.true_negatives} / ${result.false_positives} / ${result.false_negatives} / ${result.true_positives}</b></div><p class="muted"><b>Vigtigste modelvariable</b></p>${(result.feature_importance||[]).slice(0,5).map(f=>`<div class="factor"><span>${escapeHtml(f.feature)}</span><b>${(Number(f.importance)*100).toFixed(1)}%</b></div>`).join('')}<p class="muted">${escapeHtml(result.note||'')}</p>`;}catch(e){$('trainResult').textContent=e.message;}finally{setBusy(btn,false);}});
  // The browser uses the HttpOnly session cookie; no API key is entered or stored in JavaScript.\n  checkSession();
})();
