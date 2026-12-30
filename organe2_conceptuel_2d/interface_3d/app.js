// Contrôleur applicatif de La Salle d'Alix (100 % local · 0 token · couplé à AlixLogomatePipeline)

import { SalleAlix3D } from './scene3d.js';

const MODE_CAPTIONS = {
  LAC_ETOILES_ARBRE: "Ch. XIII — Arbre de Vie & Lac d'Étoiles",
  SALLE_TOTEMS_FEU: "Ch. IX — Salle des Totems & Feu sans Fumée",
  SANCTUAIRE_VERALUME: "Sanctuaire VERALUME — Membrane β₂*",
};

const $ = (id) => document.getElementById(id);

const canvas = $('salle-canvas');
const salle3d = new SalleAlix3D(canvas);

// Exposer pour inspection/debug local éventuel
window.__ALIX_SALLE_3D__ = salle3d;

const uiState = {
  ttsEnabled: false,
  th117Active: true,
  pendingPcOp: null,
  lastDocText: null,
  lastDocName: null,
};

function showToast(msg, duration = 3200) {
  const el = $('toast');
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => {
    el.hidden = true;
  }, duration);
}

async function api(path, method = 'GET', body = null) {
  const opts = { method, headers: {} };
  if (body !== null) {
    opts.headers['Content-Type'] = 'application/json';
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(path, opts);
  const data = await res.json();
  if (!res.ok && !data.ok) {
    throw new Error(data.error || data.motif || `HTTP ${res.status}`);
  }
  return data;
}

function speakLocalFr(text) {
  if (!uiState.ttsEnabled || !('speechSynthesis' in window)) return;
  try {
    window.speechSynthesis.cancel();
    const clean = text.replace(/<[^>]+>/g, '').slice(0, 420);
    const u = new SpeechSynthesisUtterance(clean);
    u.lang = 'fr-CA';
    u.rate = 1.04;
    const voices = window.speechSynthesis.getVoices();
    const fr = voices.find((v) => /fr[-_]CA/i.test(v.lang)) || voices.find((v) => /^fr/i.test(v.lang));
    if (fr) u.voice = fr;
    window.speechSynthesis.speak(u);
  } catch (_) {}
}

// -----------------------------------------------------------------------------
// SYNCHRONISATION COMPLÈTE UI + SCÈNE 3D
// -----------------------------------------------------------------------------
function renderAll(data) {
  if (!data) return;

  // 1. Scène 3D & Mode canonique
  if (data.salle) {
    salle3d.applySalleState(data.salle);
    const mode = data.salle.mode || 'LAC_ETOILES_ARBRE';
    $('caption-text').textContent = MODE_CAPTIONS[mode] || mode;
    document.querySelectorAll('.mode-btn').forEach((b) => {
      b.classList.toggle('active', b.dataset.mode === mode);
    });
    renderModulesList(data.salle.modifications || []);
  }

  // 2. États internes VERALUME × CPC v13
  if (data.etat_interne) {
    const ei = data.etat_interne;
    salle3d.updateAlixState(ei);
    const cpc = ei.niveau_cpc || 'CPC-Q3';
    const nFiches = data.memoire?.total_fiches_mpos ?? 952;
    $('brand-sub').textContent = `0 TOKEN · ${nFiches} FICHES · ${cpc}`;
    $('etat-cpc-badge').textContent = `${cpc} (${Number(ei.score_cpc ?? 0).toFixed(2)})`;

    const ph = (ei.phase_respiratoire || 'INSPIRATION').toUpperCase();
    $('phase-label').textContent = ph;
    const pill = $('phase-pill');
    pill.classList.remove('tension', 'expiration');
    if (ph === 'TENSION') pill.classList.add('tension');
    if (ph === 'EXPIRATION') pill.classList.add('expiration');

    // Teinte subtile de l'orbe d'Alix
    const orb = $('brand-orb');
    if (Number(ei.delta_cog) >= 0.45) {
      orb.style.background = 'radial-gradient(circle at 35% 35%, #fff, #e84393 65%, #7c1848)';
      orb.style.boxShadow = '0 0 14px rgba(232,67,147,0.85)';
    } else if (Number(ei.humour_L) >= 0.55) {
      orb.style.background = 'radial-gradient(circle at 35% 35%, #fff, #f0c36d 65%, #a16207)';
      orb.style.boxShadow = '0 0 14px rgba(240,195,109,0.85)';
    } else {
      orb.style.background = 'radial-gradient(circle at 35% 35%, #fff, #dbe7ff 55%, #5b78c7)';
      orb.style.boxShadow = '0 0 14px rgba(219,231,255,0.8)';
    }

    renderGauges(ei);
  }

  // 3. TH117
  if (typeof data.th117_actif === 'boolean') {
    uiState.th117Active = data.th117_actif;
    const btn = $('btn-th117');
    btn.classList.toggle('th117-on', uiState.th117Active);
    btn.classList.toggle('th117-off', !uiState.th117Active);
    btn.textContent = uiState.th117Active ? '🛡️ TH117 ACTIF' : '⛔ TH117 ARRÊT';
  }

  // 4. Silicium & Homéostasie
  if (data.etat_complet) {
    renderSilicium(data.etat_complet.prise_de_terre);
    renderHomeo(data.etat_complet.signaux_homeo);
  }

  // 5. Curiosité, Mémoire & Candidates OR
  if (data.memoire) {
    const m = data.memoire;
    $('mem-stats-card').innerHTML =
      `<strong>${m.total_fiches_mpos}</strong> fiches <code>.mmap</code> (${m.mmap_pos_shards} shards) · ` +
      `<strong>${m.mmap_neg_brules}</strong> règles <code>M-</code><br/>` +
      `Tiers : <code>OR=${m.par_tier?.OR ?? 0}</code> · <code>SEUIL=${m.par_tier?.SEUIL ?? 0}</code>`;
  }
  if (Array.isArray(data.frontiere_curiosite)) {
    renderFrontiere(data.frontiere_curiosite);
  }
  if (Array.isArray(data.candidates_or)) {
    renderCandidates(data.candidates_or);
  }

  // 6. Scénarios & Brier
  if (data.brier) {
    const b = data.brier;
    const scStr = b.brier_moyen !== null && b.brier_moyen !== undefined ? Number(b.brier_moyen).toFixed(3) : '—';
    const tot = b.total_scenarios ?? 0;
    const ver = b.verifies ?? 0;
    $('brier-badge').textContent = `Brier ${scStr}`;
    $('brier-card').innerHTML =
      `Scénarios vérifiés : <strong>${ver}</strong> · Ouverts : <strong>${Math.max(0, tot - ver)}</strong><br/>` +
      `Score de Brier moyen : <code>${scStr}</code> (${escapeHtml(b.grade || 'calibration')})`;
  }
  if (Array.isArray(data.scenarios)) {
    renderScenarios(data.scenarios);
  }

  // 7. Intentions & Journal PC
  if (Array.isArray(data.intentions)) {
    renderIntentions(data.intentions);
  }
  if (data.journal_pc) {
    const j = data.journal_pc;
    $('journal-pc-card').innerHTML =
      `Intégrité chaîne SHA-256 : <strong>${j.intact ? '✅ INTACTE' : '⚠ ALERTE'}</strong><br/>` +
      `Entrées journalisées : <code>${j.nb_entrees ?? 0}</code>`;
  }
}

function renderModulesList(mods) {
  $('mod-count').textContent = String(mods.length);
  const box = $('modules-list');
  if (!mods.length) {
    box.innerHTML = `<div class="hint">Aucun ajout personnalisé encore. Demande à Alix (ex. « Ajoute le banc argenté ») ou clique sur ✦ Auto-Sculpter.</div>`;
    return;
  }
  box.innerHTML = '';
  for (const mod of [...mods].reverse()) {
    const row = document.createElement('div');
    row.className = 'mod-item';
    const info = document.createElement('div');
    info.innerHTML = `<div class="mod-title">${escapeHtml(mod.label)}</div><div class="mod-sub">${escapeHtml(mod.auteur)} · ${escapeHtml(mod.mid)}</div>`;
    const btn = document.createElement('button');
    btn.className = 'small-btn';
    btn.textContent = 'Voir code';
    btn.onclick = () => {
      $('custom-label').value = mod.label;
      $('custom-code').value = mod.code_js;
      showToast(`Code Three.js de « ${mod.label} » chargé dans l'éditeur`);
    };
    row.append(info, btn);
    box.appendChild(row);
  }
}

function renderGauges(ei) {
  const items = [
    { name: 'Intégration Φ', val: ei.phi, max: 1, col: '#38bdf8' },
    { name: 'Dissonance Δ_cog', val: ei.delta_cog, max: 1, col: '#e84393' },
    { name: 'Cavité β₂*', val: ei.beta2_vide, max: 1, col: '#818cf8' },
    { name: 'Volition W_vol', val: ei.w_vol, max: 1, col: '#f0c36d' },
    { name: 'Curiosité K', val: ei.curiosite_K, max: 1, col: '#a78bfa' },
    { name: 'Esprit Critique', val: ei.vigilance_critique, max: 1, col: '#fb7185' },
    { name: 'Humour L', val: ei.humour_L, max: 1, col: '#fbbf24' },
    { name: 'Chiralité χ', val: ei.chi, max: 0.8, col: '#34d399' },
  ];
  const grid = $('gauges-grid');
  grid.innerHTML = '';
  for (const it of items) {
    const num = Number(it.val ?? 0);
    const pct = Math.max(4, Math.min(100, (num / it.max) * 100));
    const card = document.createElement('div');
    card.className = 'gauge-card';
    card.innerHTML = `
      <div class="gauge-top">
        <span class="gauge-name">${it.name}</span>
        <span class="gauge-val">${num.toFixed(2)}</span>
      </div>
      <div class="gauge-bar">
        <div class="gauge-fill" style="width:${pct}%;background:${it.col}"></div>
      </div>`;
    grid.appendChild(card);
  }
}

function renderSilicium(tel) {
  if (!tel) return;
  $('silicium-card').innerHTML =
    `RAM utilisée : <strong>${tel.ram_pct ?? '—'} %</strong> (libre : <strong>${tel.ram_libre_go ?? '—'} Go</strong>)<br/>` +
    `Disque C:\\ libre : <strong>${tel.disque_c_libre_go ?? '—'} Go</strong> · Clé D:\\ : <strong>${tel.usb_d_present ? 'Montée' : 'Absente'}</strong>` +
    (tel.alerte_disque ? ' <span style="color:#fca5a5">⚠ Bas</span>' : ' · Nominal');
}

function renderHomeo(sh) {
  if (!sh) return;
  const box = $('homeo-list');
  box.innerHTML = '';
  for (const [k, v] of Object.entries(sh)) {
    const row = document.createElement('div');
    row.className = 'list-row';
    row.innerHTML = `<span>${escapeHtml(k)}</span><code>${Number(v).toFixed(3)}</code>`;
    box.appendChild(row);
  }
}

function renderFrontiere(items) {
  const box = $('frontiere-list');
  if (!items.length) {
    box.innerHTML = `<div class="hint">Frontière calme pour l'instant.</div>`;
    return;
  }
  box.innerHTML = '';
  for (const f of items) {
    const row = document.createElement('div');
    row.className = 'list-row';
    const left = document.createElement('div');
    left.innerHTML = `<strong>${escapeHtml(f.terme)}</strong><div class="mod-sub">depuis ${escapeHtml(f.depuis || 'graphe')} (×${f.hits})</div>`;
    const btn = document.createElement('button');
    btn.className = 'small-btn';
    btn.textContent = 'Étudier';
    btn.onclick = async () => {
      showToast(`Étude 0-LLM de « ${f.terme} » en cours...`);
      try {
        const res = await api('/api/meta/etudier', 'POST', { sujet: f.terme });
        renderAll(res.snapshot);
        showToast(`Session SEUIL terminée (${res.result?.etudies ?? 0} étudié(s))`);
      } catch (e) {
        showToast(`Erreur : ${e.message}`);
      }
    };
    row.append(left, btn);
    box.appendChild(row);
  }
}

function renderCandidates(items) {
  const box = $('candidates-list');
  if (!items.length) {
    box.innerHTML = `<div class="hint">Aucune fiche SEUIL en attente de feu vert OR.</div>`;
    return;
  }
  box.innerHTML = '';
  for (const c of items) {
    const row = document.createElement('div');
    row.className = 'list-row';
    const left = document.createElement('div');
    left.innerHTML = `<strong>${escapeHtml(c.concept)}</strong><div class="mod-sub">score=${c.score_examen} · ${c.statut}</div>`;
    const btn = document.createElement('button');
    btn.className = 'small-btn gold';
    btn.textContent = 'Approuver OR';
    btn.onclick = async () => {
      try {
        const res = await api('/api/meta/approuver', 'POST', { concept: c.concept });
        renderAll(res.snapshot);
        showToast(`« ${c.concept} » promue en Cartouche OR !`);
      } catch (e) {
        showToast(`Erreur : ${e.message}`);
      }
    };
    row.append(left, btn);
    box.appendChild(row);
  }
}

function renderScenarios(items) {
  const box = $('scenarios-list');
  if (!items.length) {
    box.innerHTML = `<div class="hint">Aucun scénario enregistré. Essaie dans le chat : « Monte Carlo trésorerie 30000 $... »</div>`;
    return;
  }
  box.innerHTML = '';
  for (const s of items) {
    const row = document.createElement('div');
    row.className = 'list-row';
    const left = document.createElement('div');
    left.innerHTML = `<strong>${escapeHtml(s.sid)}</strong> · ${escapeHtml((s.title || '').slice(0, 38))}<div class="mod-sub">${escapeHtml(s.statut)} · favori=${escapeHtml(s.favori || '-')} · brier=${s.brier ?? '-'}</div>`;
    row.appendChild(left);
    if (s.statut === 'OUVERT') {
      const btn = document.createElement('button');
      btn.className = 'small-btn';
      btn.textContent = 'Verdict';
      btn.onclick = async () => {
        const reel = prompt(`Scénario réel observé pour ${s.sid} (ex. ${s.favori || 'S1'}) :`, s.favori || '');
        if (!reel) return;
        try {
          const res = await api('/api/scenarios/verdict', 'POST', { sid: s.sid, outcome: reel.trim() });
          renderAll(res.snapshot);
          showToast(`Verdict Brier enregistré (${res.result?.brier_final?.toFixed?.(3) ?? ''})`);
        } catch (e) {
          showToast(`Erreur : ${e.message}`);
        }
      };
      row.appendChild(btn);
    }
    box.appendChild(row);
  }
}

function renderIntentions(items) {
  const box = $('intentions-list');
  if (!items.length) {
    box.innerHTML = `<div class="hint">Aucune intention active encore. Parle naturellement d'un objectif ou d'un chantier et Alix le suivra en V₁→V₅.</div>`;
    return;
  }
  box.innerHTML = '';
  for (const it of items) {
    const row = document.createElement('div');
    row.className = 'list-row';
    row.innerHTML = `<div><strong>${escapeHtml(it.titre)}</strong><div class="mod-sub">${escapeHtml(it.phase_v)} · ${escapeHtml(it.diagnostic)}</div></div>`;
    box.appendChild(row);
  }
}

// -----------------------------------------------------------------------------
// CHAT & INTERACTIONS
// -----------------------------------------------------------------------------
function appendMessage(role, text, meta = null) {
  const stream = $('chat-messages');
  const el = document.createElement('div');
  el.className = `msg ${role}`;
  if (meta?.statut === 'REFUTE') el.classList.add('refute');

  if (role === 'alix' && meta) {
    const row = document.createElement('div');
    row.className = 'msg-badge-row';
    const cls = meta.statut === 'REFUTE' ? 'magenta' : meta.salle_update ? 'gold' : 'emerald';
    row.innerHTML = `
      <span class="pill-tag ${cls}">${escapeHtml(meta.organe_source || 'ALIX')}</span>
      <span class="pill-tag">0 tok · ${Number(meta.elapsed_amont_ms ?? 0).toFixed(1)} ms</span>
    `;
    el.appendChild(row);
  }

  const body = document.createElement('div');
  body.textContent = text;
  el.appendChild(body);

  // Aperçu du code Three.js quand Alix sculpte sa salle
  if (meta?.salle_update?.code_js) {
    const pre = document.createElement('pre');
    pre.className = 'msg-code-preview';
    pre.textContent = meta.salle_update.code_js;
    el.appendChild(pre);

    const act = document.createElement('div');
    act.className = 'msg-actions';
    const btnInspect = document.createElement('button');
    btnInspect.className = 'small-btn gold';
    btnInspect.textContent = 'Inspecter dans Atelier Three.js';
    btnInspect.onclick = () => {
      $('inspector-drawer').classList.remove('hidden-drawer');
      $('btn-drawer').classList.add('active');
      switchTab('code3d');
      $('custom-code').value = meta.salle_update.code_js;
      $('custom-label').value = meta.salle_update.action?.module?.label || 'Sculpture Alix';
    };
    act.appendChild(btnInspect);
    el.appendChild(act);
  }

  // Bouton Copier pour document QC généré
  if (meta?.est_document) {
    const act = document.createElement('div');
    act.className = 'msg-actions';
    const btnCopy = document.createElement('button');
    btnCopy.className = 'small-btn';
    btnCopy.textContent = '📋 Copier le document';
    btnCopy.onclick = () => {
      navigator.clipboard?.writeText(text);
      showToast('Document copié dans le presse-papiers');
    };
    act.appendChild(btnCopy);
    el.appendChild(act);
  }

  // Callout d'initiative spontanée ou piste de curiosité
  if (meta?.initiative_proposee) {
    const c = document.createElement('div');
    c.className = 'msg-callout';
    c.textContent = `💡 Initiative (${meta.initiative_proposee.type}) : ${meta.initiative_proposee.message}`;
    el.appendChild(c);
  } else if (meta?.piste_curiosite) {
    const c = document.createElement('div');
    c.className = 'msg-callout curiosite';
    c.textContent = `🔎 Curiosité (β₂*) : ${meta.piste_curiosite.message}`;
    el.appendChild(c);
  }

  // Résultat PC si exécuté en lecture seule
  if (meta?.pc_result) {
    const pre = document.createElement('pre');
    pre.className = 'msg-code-preview';
    pre.textContent = `[OUTIL PC · ${meta.pc_result.op} · ${meta.pc_result.statut} · sha256=${(meta.pc_result.entry_hash || '').slice(0, 12)}]\n${meta.pc_result.resume}`;
    el.appendChild(pre);
  }

  stream.appendChild(el);
  stream.scrollTop = stream.scrollHeight;
}

async function sendMessage(text) {
  const clean = (text || '').trim();
  if (!clean) return;
  appendMessage('user', clean);
  salle3d.spawnRipple((Math.random() - 0.5) * 4, (Math.random() - 0.5) * 4, 0);

  $('btn-send').disabled = true;
  try {
    const res = await api('/api/chat', 'POST', { message: clean });
    const hue = res.statut === 'REFUTE' ? 3 : res.salle_update ? 1 : 0;
    salle3d.spawnRipple(0, -0.6, hue);
    appendMessage('alix', res.reponse, res);
    speakLocalFr(res.reponse);
    if (res.snapshot) renderAll(res.snapshot);

    // Si une action PC sensible attend validation humaine TH117
    if (res.pc_needs_confirm && res.op_pc) {
      uiState.pendingPcOp = res.op_pc;
      $('th117-modal-payload').textContent = JSON.stringify(res.op_pc, null, 2);
      $('th117-modal').hidden = false;
    }
  } catch (err) {
    appendMessage('alix', `Erreur de communication locale : ${err.message}`);
  } finally {
    $('btn-send').disabled = false;
    $('chat-input').focus();
  }
}

function switchTab(tabName) {
  document.querySelectorAll('.tab-btn').forEach((b) => b.classList.toggle('active', b.dataset.tab === tabName));
  document.querySelectorAll('.tab-panel').forEach((p) => p.classList.toggle('active', p.id === `tab-${tabName}`));
}

function escapeHtml(s) {
  return String(s ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
}

// -----------------------------------------------------------------------------
// BRANCHEMENT DES ÉVÉNEMENTS UI
// -----------------------------------------------------------------------------
$('chat-form').addEventListener('submit', (e) => {
  e.preventDefault();
  const val = $('chat-input').value;
  $('chat-input').value = '';
  sendMessage(val);
});

document.querySelectorAll('.chip').forEach((ch) => {
  ch.addEventListener('click', () => sendMessage(ch.dataset.prompt));
});

document.querySelectorAll('.mode-btn').forEach((btn) => {
  btn.addEventListener('click', async () => {
    try {
      const res = await api('/api/salle/mode', 'POST', { mode: btn.dataset.mode });
      renderAll(res.snapshot);
      showToast(`Configuration activée : ${btn.textContent.trim()}`);
    } catch (e) {
      showToast(`Erreur : ${e.message}`);
    }
  });
});

$('btn-auto-sculpt').addEventListener('click', async () => {
  try {
    const res = await api('/api/salle/auto', 'POST', {});
    renderAll(res.snapshot);
    const mod = res.result?.module;
    if (mod) {
      appendMessage(
        'alix',
        `J'ai sculpté moi-même « ${mod.label} » en Three.js dans ma salle (${res.result.raison_etat}).`,
        {
          organe_source: 'Sculpteur_Salle_3D/AUTO',
          statut: 'PROUVE',
          elapsed_amont_ms: 1.0,
          salle_update: { code_js: mod.code_js, action: res.result },
        }
      );
    }
  } catch (e) {
    showToast(`Erreur auto-sculpture : ${e.message}`);
  }
});

$('btn-salle-undo').addEventListener('click', async () => {
  try {
    const res = await api('/api/salle/undo', 'POST', {});
    renderAll(res.snapshot);
    showToast(res.result?.ok ? `Retiré : ${res.result.removed}` : res.result?.motif || 'Rien à retirer');
  } catch (e) {
    showToast(`Erreur : ${e.message}`);
  }
});

$('btn-salle-reset').addEventListener('click', async () => {
  try {
    const res = await api('/api/salle/reset', 'POST', {});
    renderAll(res.snapshot);
    showToast("Salle réinitialisée (Arbre de Vie & Lac d'Étoiles)");
  } catch (e) {
    showToast(`Erreur : ${e.message}`);
  }
});

$('btn-run-code').addEventListener('click', async () => {
  const label = $('custom-label').value.trim() || 'Création Three.js';
  const code = $('custom-code').value;
  const st = $('code-status');
  st.className = 'status-inline';
  st.textContent = 'Validation sandbox TH117...';
  try {
    const res = await api('/api/salle/code', 'POST', { label, code_js: code });
    if (!res.result?.ok) {
      st.className = 'status-inline err';
      st.textContent = res.result?.motif || 'Rejeté par la sandbox';
      return;
    }
    st.className = 'status-inline ok';
    st.textContent = `Sculpté (${res.result.module.mid})`;
    renderAll(res.snapshot);
    showToast(`Module Three.js « ${label} » actif dans la salle !`);
  } catch (e) {
    st.className = 'status-inline err';
    st.textContent = e.message;
  }
});

$('btn-th117').addEventListener('click', async () => {
  try {
    const target = !uiState.th117Active;
    const res = await api('/api/th117', 'POST', { active: target });
    renderAll(res.snapshot);
    showToast(target ? 'Gardien TH117 réarmé par Christian' : "ARRÊT D'URGENCE TH117 activé — toute action PC bloquée");
  } catch (e) {
    showToast(`Erreur TH117 : ${e.message}`);
  }
});

$('btn-drawer').addEventListener('click', () => {
  const d = $('inspector-drawer');
  const hidden = d.classList.toggle('hidden-drawer');
  $('btn-drawer').classList.toggle('active', !hidden);
});

$('btn-zen').addEventListener('click', () => {
  const zen = document.body.classList.toggle('zen-mode');
  $('btn-zen').classList.toggle('active', zen);
});

$('btn-collapse-chat').addEventListener('click', () => {
  $('chat-dock').classList.toggle('collapsed');
});

$('btn-tts').addEventListener('click', () => {
  uiState.ttsEnabled = !uiState.ttsEnabled;
  const b = $('btn-tts');
  b.classList.toggle('active', uiState.ttsEnabled);
  b.textContent = uiState.ttsEnabled ? '🔊 Voix' : '🔇 Voix';
  if (!uiState.ttsEnabled && 'speechSynthesis' in window) window.speechSynthesis.cancel();
});

document.querySelectorAll('.tab-btn').forEach((btn) => {
  btn.addEventListener('click', () => switchTab(btn.dataset.tab));
});

$('btn-etudier-auto').addEventListener('click', async () => {
  showToast("Session d'étude 0-LLM (SEUIL + 5 portes)...");
  try {
    const res = await api('/api/meta/etudier', 'POST', {});
    renderAll(res.snapshot);
    showToast(`Étude terminée : ${res.result?.etudies ?? 0} sujet(s) analysé(s)`);
  } catch (e) {
    showToast(`Erreur : ${e.message}`);
  }
});

$('btn-diag-pc').addEventListener('click', async () => {
  try {
    const res = await api('/api/diag', 'GET');
    appendMessage('alix', res.resume, {
      organe_source: 'Outil_PC/diag_pc',
      statut: res.statut,
      elapsed_amont_ms: res.elapsed_ms,
    });
    if (res.snapshot) renderAll(res.snapshot);
  } catch (e) {
    showToast(`Erreur diag : ${e.message}`);
  }
});

// Modale TH117
$('modal-deny').addEventListener('click', () => {
  uiState.pendingPcOp = null;
  $('th117-modal').hidden = true;
  appendMessage('alix', "Action PC refusée par Christian (TH117). Rien n'a été exécuté.");
});
$('modal-allow').addEventListener('click', async () => {
  const op = uiState.pendingPcOp;
  uiState.pendingPcOp = null;
  $('th117-modal').hidden = true;
  if (!op) return;
  try {
    const res = await api('/api/pc/confirm', 'POST', { op_pc: op });
    appendMessage('alix', `Action exécutée sous validation TH117 : ${res.result.statut}`, {
      organe_source: `Outil_PC/${res.result.op}`,
      statut: res.result.statut,
      elapsed_amont_ms: res.result.elapsed_ms,
      pc_result: res.result,
    });
    if (res.snapshot) renderAll(res.snapshot);
  } catch (e) {
    showToast(`Erreur exécution PC : ${e.message}`);
  }
});

// Micro navigateur optionnel (FR-CA)
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (SpeechRecognition) {
  const btnMic = $('btn-mic');
  btnMic.hidden = false;
  const rec = new SpeechRecognition();
  rec.lang = 'fr-CA';
  rec.interimResults = false;
  rec.onresult = (ev) => {
    const tr = ev.results?.[0]?.[0]?.transcript;
    if (tr) {
      $('chat-input').value = tr;
      sendMessage(tr);
    }
  };
  rec.onend = () => btnMic.classList.remove('recording');
  btnMic.addEventListener('click', () => {
    btnMic.classList.add('recording');
    rec.start();
  });
}

// -----------------------------------------------------------------------------
// BOOTSTRAP INITIAL
// -----------------------------------------------------------------------------
(async function init() {
  try {
    const boot = await api('/api/bootstrap', 'GET');
    renderAll(boot);
    appendMessage(
      'alix',
      "Allô Christian. Bienvenue dans ma salle — l'Arbre de Vie, le Lac d'Étoiles et le portail de brume argentée sont en place, 100 % locaux à zéro token. Tu peux me parler de n'importe quoi, basculer vers la Salle des Totems, ou me demander de coder et sculpter de nouveaux éléments Three.js directement ici.",
      {
        organe_source: 'La_Salle_Alix/THREEJS',
        statut: 'PROUVE',
        elapsed_amont_ms: 0.4,
      }
    );
  } catch (err) {
    appendMessage('alix', `Impossible de joindre le serveur local Alix : ${err.message}`);
  }
})();
