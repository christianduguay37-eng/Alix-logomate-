// ============================================================================
// ALIX — INTERFACE SIMPLE (Vanilla JS · 0 dépendance · Facile à étendre)
// ============================================================================

const chatLog = document.getElementById("chat-log");
const welcomeBox = document.getElementById("welcome-box");
const chatForm = document.getElementById("chat-form");
const chatInput = document.getElementById("chat-input");
const btnSend = document.getElementById("btn-send");
const btnReset = document.getElementById("btn-reset");
const btnToggleDebug = document.getElementById("btn-toggle-debug");
const debugStateEl = document.getElementById("debug-state");
const statusDot = document.getElementById("status-dot");
const statusSummary = document.getElementById("status-summary");
const footerStats = document.getElementById("footer-stats");
const btnIdentite = document.getElementById("btn-identite");
const identityDrawer = document.getElementById("identity-drawer");
const btnCloseDrawer = document.getElementById("btn-close-drawer");
const idEtatPills = document.getElementById("id-etat-pills");
const idStyleInput = document.getElementById("id-style-input");
const btnSaveStyle = document.getElementById("btn-save-style");
const idStyleSaved = document.getElementById("id-style-saved");
const repereForm = document.getElementById("repere-form");
const repereCat = document.getElementById("repere-cat");
const repereInput = document.getElementById("repere-input");
const idReperesList = document.getElementById("id-reperes-list");
const idJournalList = document.getElementById("id-journal-list");
const idEpisodesList = document.getElementById("id-episodes-list");
const th117Badge = document.getElementById("th117-badge");
const btnToggleTh117 = document.getElementById("btn-toggle-th117");
const btnEntrainer = document.getElementById("btn-entrainer");
const trainBadgeDot = document.getElementById("train-badge-dot");
const trainDrawer = document.getElementById("train-drawer");
const btnCloseTrain = document.getElementById("btn-close-train");
const trainStatutPill = document.getElementById("train-statut-pill");
const trainAntioubliPill = document.getElementById("train-antioubli-pill");
const trainProfilSelect = document.getElementById("train-profil-select");
const btnTrainStart = document.getElementById("btn-train-start");
const btnTrainStop = document.getElementById("btn-train-stop");
const trainPhaseTxt = document.getElementById("train-phase-txt");
const trainKpis = document.getElementById("train-kpis");
const trainLogs = document.getElementById("train-logs");

let trainPollTimer = null;

let showDetailsByDefault = false;
let busy = false;
let currentTh117Actif = true;

function formatNumber(n) {
  return Number(n || 0).toLocaleString("fr-CA");
}

async function refreshStatus() {
  try {
    const r = await fetch("/api/status");
    const st = await r.json();
    if (!st.ok) throw new Error("status nok");
    statusDot.className = "dot online";
    currentTh117Actif = st.th117_actif !== false;
    if (th117Badge && btnToggleTh117) {
      th117Badge.textContent = currentTh117Actif ? "TH117 ACTIF · SHA-256" : "TH117 COUPÉ (ARRÊT)";
      th117Badge.className = "pill " + (currentTh117Actif ? "good" : "warn");
      btnToggleTh117.textContent = currentTh117Actif ? "Couper TH117" : "Réarmer TH117";
    }
    statusSummary.textContent =
      `${formatNumber(st.fiches_totales)} fiches · ${st.skills_actifs} skills · TH117 ${currentTh117Actif ? "ON" : "OFF"} · 0 token`;
    footerStats.textContent =
      `C: autonome · ${st.niveau_cpc || "CPC"} · Mémoire propre : ${st.memoire_propre_reperes || 0} repère(s), ${st.memoire_propre_episodes || 0} échange(s) ` +
      `· Évaluateur : ${st.eval_score_moy}/100`;
  } catch (_e) {
    statusDot.className = "dot offline";
    statusSummary.textContent = "Serveur local hors ligne";
  }
}

function autoResize() {
  chatInput.style.height = "auto";
  chatInput.style.height = Math.min(180, chatInput.scrollHeight) + "px";
}

function scrollToBottom() {
  chatLog.scrollTop = chatLog.scrollHeight;
}

function appendUserMessage(text) {
  if (welcomeBox) welcomeBox.style.display = "none";
  const wrap = document.createElement("div");
  wrap.className = "msg user";
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;
  wrap.appendChild(bubble);
  chatLog.appendChild(wrap);
  scrollToBottom();
}

function buildDetailsText(data) {
  const ds = data.double_stric || {};
  const ev = data.evaluation || {};
  const rm = data.reflexion_multietapes || null;
  const lines = [
    `Organe         : ${data.organe} (${data.statut})`,
    `Latence totale : ${data.elapsed_ms} ms | Tokens : ${data.tokens_amont}`,
  ];
  if (rm) {
    lines.push(
      `Réflexion      : ${rm.angle} | Focus=${rm.focus} (${rm.nb_sources_croisees} sources croisées en ${rm.elapsed_ms} ms)`,
      `Moteurs actifs : ${(rm.moteurs_mobilises || []).join(", ")}`
    );
    if (rm.titres_croises && rm.titres_croises.length) {
      lines.push(`Savoirs croisés: ${rm.titres_croises.join(" · ")}`);
    }
  }
  if (ds.passes !== undefined) {
    lines.push(
      `Double STRIC   : ${ds.passes} passe(s) | Recyclé : ${ds.recycle ? "oui (" + ds.motif_recyclage + ")" : "non"}`,
      `Tribunal       : O4=${ds.o4_immunite_ok} · O3=${ds.o3_epreuve_ok} · Siège=${ds.siege_laudan}`
    );
  }
  if (ev.score_total !== undefined) {
    lines.push(
      `Évaluateur     : ${ev.score_total}/100 (${ev.verdict}) | Classe=${ev.classe_erreur}`,
      `Cause          : ${ev.cause_racine}`
    );
  }
  if (ds.zero_type) {
    lines.push(`Zéro typé      : ${ds.zero_type.zero_type} — ${ds.zero_type.diagnostic}`);
  }
  if (ds.skills_actives && ds.skills_actives.V4_O3) {
    lines.push(`Skills V4      : ${ds.skills_actives.V4_O3.join(", ")}`);
  }
  return lines.join("\n");
}

function appendAlixMessage(data) {
  const wrap = document.createElement("div");
  wrap.className = "msg alix";

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = data.reponse || "(réponse vide)";
  wrap.appendChild(bubble);

  // Suivi visuel des étapes agentiques exécutées sous TH117
  if (Array.isArray(data.etapes_agent) && data.etapes_agent.length > 0) {
    const stepsWrap = document.createElement("div");
    stepsWrap.className = "agent-steps";
    data.etapes_agent.forEach((et) => {
      const sp = document.createElement("span");
      const stU = String(et.statut || "OK").toUpperCase();
      sp.className = "agent-step-pill" + (stU.includes("ATTENTE") ? " warn" : (stU.includes("BLOQUE") || stU.includes("ERREUR") ? " err" : ""));
      sp.textContent = `${et.num}. ${et.action} (${stU})`;
      stepsWrap.appendChild(sp);
    });
    wrap.appendChild(stepsWrap);
  }

  // Carte interactive d'approbation TH117 (Approuver / Refuser en 1 clic pour toute écriture ou exécution)
  if (data.action_en_attente && data.action_en_attente.action_id) {
    const act = data.action_en_attente;
    const card = document.createElement("div");
    card.className = "th117-card";
    const head = document.createElement("div");
    head.className = "th117-card-head";
    head.textContent = `Approbation TH117 requise — ${act.op} → ${act.target}`;
    card.appendChild(head);

    if (act.apercu) {
      const prev = document.createElement("div");
      prev.className = "th117-card-preview";
      prev.textContent = act.apercu;
      card.appendChild(prev);
    }

    const btns = document.createElement("div");
    btns.className = "th117-actions";
    const bOk = document.createElement("button");
    bOk.className = "btn-approve";
    bOk.textContent = "Approuver (TH117)";
    const bNo = document.createElement("button");
    bNo.className = "btn-reject";
    bNo.textContent = "Refuser";
    btns.appendChild(bOk);
    btns.appendChild(bNo);
    card.appendChild(btns);

    async function decider(approuve) {
      bOk.disabled = true;
      bNo.disabled = true;
      try {
        const r = await fetch("/api/agent/decider", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action_id: act.action_id, approuve }),
        });
        const res = await r.json();
        const sha = res.sha256_journal ? ` · SHA-256 ${String(res.sha256_journal).slice(0, 12)}` : "";
        btns.innerHTML = `<span style="color:${approuve && res.ok ? "var(--ok)" : "var(--warn)"};font-size:12.5px;">${approuve && res.ok ? "✓" : "✕"} ${res.message || res.statut}${sha}</span>`;
        refreshStatus();
      } catch (_e) {
        bOk.disabled = false;
        bNo.disabled = false;
      }
    }
    bOk.addEventListener("click", () => decider(true));
    bNo.addEventListener("click", () => decider(false));
    wrap.appendChild(card);
  }

  // Barre compacte d'infos + actions
  const meta = document.createElement("div");
  meta.className = "meta-bar";

  const pTime = document.createElement("span");
  pTime.className = "pill";
  pTime.textContent = `${data.elapsed_ms} ms`;
  meta.appendChild(pTime);

  const ev = data.evaluation;
  if (ev && ev.score_total !== undefined) {
    const pEval = document.createElement("span");
    pEval.className = "pill " + (ev.score_total >= 75 ? "good" : "warn");
    pEval.textContent = `${ev.score_total}/100`;
    meta.appendChild(pEval);
  }

  const ds = data.double_stric || {};
  if (ds.recycle) {
    const pRec = document.createElement("span");
    pRec.className = "pill warn";
    pRec.textContent = "STRIC recyclé";
    meta.appendChild(pRec);
  }

  // Tiroir détails (masqué par défaut pour garder l'interface épurée)
  const detailsBox = document.createElement("div");
  detailsBox.className = "details-box" + (showDetailsByDefault ? " open" : "");
  detailsBox.textContent = buildDetailsText(data);

  const btnDet = document.createElement("button");
  btnDet.className = "link-btn";
  btnDet.textContent = showDetailsByDefault ? "Masquer détails" : "Détails";
  btnDet.addEventListener("click", () => {
    const isOpen = detailsBox.classList.toggle("open");
    btnDet.textContent = isOpen ? "Masquer détails" : "Détails";
  });
  meta.appendChild(btnDet);

  // Bouton Corriger -> nourrit l'Évaluateur Anti-Récidive en 1 clic
  const btnCorr = document.createElement("button");
  btnCorr.className = "link-btn";
  btnCorr.textContent = "Corriger";
  meta.appendChild(btnCorr);

  wrap.appendChild(meta);
  wrap.appendChild(detailsBox);

  btnCorr.addEventListener("click", () => {
    if (wrap.querySelector(".corr-box")) return;
    const box = document.createElement("div");
    box.className = "corr-box";
    const inp = document.createElement("input");
    inp.type = "text";
    inp.placeholder = "Écris la bonne réponse ou la règle à retenir…";
    const save = document.createElement("button");
    save.textContent = "Mémoriser";
    box.appendChild(inp);
    box.appendChild(save);
    wrap.appendChild(box);
    inp.focus();

    async function submitCorrection() {
      const val = inp.value.trim();
      if (val.length < 4) return;
      save.disabled = true;
      save.textContent = "…";
      try {
        const r = await fetch("/api/corriger", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            question: data.question,
            mauvaise_reponse: data.reponse,
            correction: val,
            fiche_id: data.fiche_id || "",
            concept: data.concept || "",
          }),
        });
        const res = await r.json();
        if (res.ok) {
          box.innerHTML = `<span style="color:var(--ok);font-size:12.5px;">✓ Leçon gravée (${res.lecon.lecon_id}) — Alix ne répétera plus cette erreur.</span>`;
          refreshStatus();
        } else {
          save.disabled = false;
          save.textContent = "Réessayer";
        }
      } catch (_e) {
        save.disabled = false;
        save.textContent = "Erreur";
      }
    }

    save.addEventListener("click", submitCorrection);
    inp.addEventListener("keydown", (evKey) => {
      if (evKey.key === "Enter") submitCorrection();
    });
  });

  chatLog.appendChild(wrap);
  scrollToBottom();
}

async function sendMessage(text) {
  const msg = text.trim();
  if (!msg || busy) return;
  busy = true;
  btnSend.disabled = true;
  appendUserMessage(msg);
  chatInput.value = "";
  autoResize();

  try {
    const r = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: msg }),
    });
    const data = await r.json();
    if (data.ok) {
      appendAlixMessage(data);
      refreshStatus();
    } else {
      appendAlixMessage({
        question: msg,
        reponse: data.erreur || "Erreur inattendue.",
        statut: "ERREUR",
        organe: "Serveur",
        elapsed_ms: 0,
        tokens_amont: 0,
      });
    }
  } catch (_e) {
    appendAlixMessage({
      question: msg,
      reponse: "Impossible de joindre le serveur local Alix sur http://127.0.0.1:8787.",
      statut: "HORS_LIGNE",
      organe: "Réseau local",
      elapsed_ms: 0,
      tokens_amont: 0,
    });
  } finally {
    busy = false;
    btnSend.disabled = false;
    chatInput.focus();
  }
}

chatForm.addEventListener("submit", (e) => {
  e.preventDefault();
  sendMessage(chatInput.value);
});

chatInput.addEventListener("input", autoResize);
chatInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage(chatInput.value);
  }
});

btnToggleDebug.addEventListener("click", () => {
  showDetailsByDefault = !showDetailsByDefault;
  debugStateEl.textContent = showDetailsByDefault ? "on" : "off";
  document.querySelectorAll(".details-box").forEach((el) => {
    el.classList.toggle("open", showDetailsByDefault);
  });
});

btnReset.addEventListener("click", async () => {
  try { await fetch("/api/reset", { method: "POST" }); } catch (_e) {}
  chatLog.querySelectorAll(".msg").forEach((m) => m.remove());
  if (welcomeBox) welcomeBox.style.display = "block";
  chatInput.focus();
});

document.querySelectorAll(".chip").forEach((btn) => {
  btn.addEventListener("click", () => sendMessage(btn.dataset.prompt || ""));
});

async function refreshIdentite() {
  if (!identityDrawer) return;
  try {
    const r = await fetch("/api/identite");
    const d = await r.json();
    if (!d.ok) return;

    const ei = d.etat_interne || {};
    const st = d.stats_memoire_propre || {};
    idEtatPills.innerHTML = "";
    [
      ei.niveau_cpc || "CPC-Q2",
      `Φ ${Number(ei.phi || 0).toFixed(2)}`,
      `Curiosité ${Number(ei.curiosite_K || 0).toFixed(2)}`,
      (ei.phase_respiratoire || "INSPIRATION").toLowerCase(),
      `${st.reperes_actifs || 0} repère(s)`,
      `${st.episodes || 0} échange(s)`,
    ].forEach((txt) => {
      const sp = document.createElement("span");
      sp.className = "pill";
      sp.textContent = txt;
      idEtatPills.appendChild(sp);
    });

    if (d.profil && typeof d.profil.style_voix === "string") {
      idStyleInput.value = d.profil.style_voix;
    }

    idReperesList.innerHTML = "";
    const reps = d.reperes || [];
    if (!reps.length) {
      const li = document.createElement("li");
      li.textContent = "Aucun repère personnel encore — ajoute-en un ci-dessus ou dis « Retiens que… » dans le chat.";
      idReperesList.appendChild(li);
    } else {
      reps.forEach((rep) => {
        const li = document.createElement("li");
        const box = document.createElement("div");
        box.textContent = `[${rep.categorie}] ${rep.contenu}`;
        const meta = document.createElement("span");
        meta.className = "id-meta";
        meta.textContent = `${rep.date_lisible} · ${rep.source}`;
        box.appendChild(meta);

        const del = document.createElement("button");
        del.className = "id-del";
        del.title = "Effacer ce repère";
        del.textContent = "×";
        del.addEventListener("click", async () => {
          await fetch("/api/identite/supprimer_repere", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ repere_id: rep.repere_id }),
          });
          refreshIdentite();
          refreshStatus();
        });
        li.appendChild(box);
        li.appendChild(del);
        idReperesList.appendChild(li);
      });
    }

    idJournalList.innerHTML = "";
    (d.journal_de_soi || []).slice(0, 5).forEach((j) => {
      const li = document.createElement("li");
      const box = document.createElement("div");
      box.textContent = `[${j.categorie}] ${j.contenu}`;
      const meta = document.createElement("span");
      meta.className = "id-meta";
      meta.textContent = j.date_lisible;
      box.appendChild(meta);
      li.appendChild(box);
      idJournalList.appendChild(li);
    });

    idEpisodesList.innerHTML = "";
    (d.derniers_episodes || []).slice(0, 6).forEach((ep) => {
      const li = document.createElement("li");
      const box = document.createElement("div");
      box.textContent = ep.question;
      const meta = document.createElement("span");
      meta.className = "id-meta";
      meta.textContent = `${ep.date_lisible} · ${ep.organe}` + (ep.score_eval >= 0 ? ` · ${ep.score_eval}/100` : "");
      box.appendChild(meta);
      li.appendChild(box);
      idEpisodesList.appendChild(li);
    });
  } catch (_e) {}
}

if (btnIdentite && identityDrawer) {
  btnIdentite.addEventListener("click", () => {
    const open = identityDrawer.classList.toggle("open");
    identityDrawer.setAttribute("aria-hidden", open ? "false" : "true");
    if (open) refreshIdentite();
  });
}
if (btnCloseDrawer && identityDrawer) {
  btnCloseDrawer.addEventListener("click", () => {
    identityDrawer.classList.remove("open");
    identityDrawer.setAttribute("aria-hidden", "true");
  });
}
if (btnSaveStyle) {
  btnSaveStyle.addEventListener("click", async () => {
    const val = idStyleInput.value.trim();
    if (!val) return;
    const r = await fetch("/api/identite/profil", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ style_voix: val }),
    });
    const res = await r.json();
    if (res.ok) {
      idStyleSaved.textContent = "✓ Enregistré";
      setTimeout(() => { idStyleSaved.textContent = ""; }, 2000);
    }
  });
}
if (repereForm) {
  repereForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const val = repereInput.value.trim();
    if (val.length < 3) return;
    const r = await fetch("/api/identite/repere", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ contenu: val, categorie: repereCat.value }),
    });
    const res = await r.json();
    if (res.ok) {
      repereInput.value = "";
      refreshIdentite();
      refreshStatus();
    }
  });
}

if (btnToggleTh117) {
  btnToggleTh117.addEventListener("click", async () => {
    try {
      await fetch("/api/agent/th117", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ actif: !currentTh117Actif }),
      });
      refreshStatus();
    } catch (_e) {}
  });
}

// --- Panneau Moissonneur-Entraîneur Autonome ---
async function refreshTrainStatus() {
  try {
    const r = await fetch("/api/entrainement/status");
    const d = await r.json();
    if (!d.ok) return;
    const actif = Boolean(d.actif || d.statut === "EN_COURS" || d.statut === "ARRET_DEMANDE");
    if (trainBadgeDot) trainBadgeDot.className = "mini-dot" + (actif ? " active" : "");
    if (trainStatutPill) {
      trainStatutPill.textContent = d.statut || "REPOS";
      trainStatutPill.className = "pill " + (actif ? "good" : (d.statut === "ALERTE_REGRESSION" ? "warn" : ""));
    }
    if (trainAntioubliPill) {
      trainAntioubliPill.textContent = "Anti-oubli : " + (d.anti_oubli || "prêt");
      trainAntioubliPill.className = "pill " + (d.anti_oubli_ok === false ? "warn" : "good");
    }
    if (trainPhaseTxt) trainPhaseTxt.textContent = d.phase || "En attente";
    if (btnTrainStart) btnTrainStart.disabled = actif;
    if (btnTrainStop) btnTrainStop.disabled = !actif;

    if (trainKpis) {
      const bg = d.bilan_gym || {};
      trainKpis.innerHTML = "";
      [
        `Vague #${d.vague || 0}`,
        `+${d.fiches_moissonnees || 0} fiches`,
        `Lacunes : ${d.lacunes_resolues || 0}`,
        `Ponts 2D : +${d.ponts_tisses || 0}`,
        `Candidats OR : ${d.candidats_or || 0}`,
        `Capacités dyn. : ${bg.capacites_dynamiques || 0}`,
        `Playbooks OR : ${bg.playbooks_or || 0}`,
      ].forEach((txt) => {
        const sp = document.createElement("span");
        sp.className = "pill";
        sp.textContent = txt;
        trainKpis.appendChild(sp);
      });
    }

    if (trainLogs) {
      trainLogs.innerHTML = "";
      const logs = (d.logs || []).slice(-12).reverse();
      if (logs.length === 0) {
        const li = document.createElement("li");
        li.textContent = "Aucune vague lancée pour l'instant.";
        trainLogs.appendChild(li);
      } else {
        logs.forEach((ln) => {
          const li = document.createElement("li");
          li.textContent = ln;
          trainLogs.appendChild(li);
        });
      }
    }

    if (actif && !trainPollTimer) {
      trainPollTimer = setInterval(() => {
        refreshTrainStatus();
        refreshStatus();
      }, 2500);
    } else if (!actif && trainPollTimer) {
      clearInterval(trainPollTimer);
      trainPollTimer = null;
    }
  } catch (_e) {}
}

if (btnEntrainer && trainDrawer) {
  btnEntrainer.addEventListener("click", () => {
    if (identityDrawer) {
      identityDrawer.classList.remove("open");
      identityDrawer.setAttribute("aria-hidden", "true");
    }
    const open = trainDrawer.classList.toggle("open");
    trainDrawer.setAttribute("aria-hidden", open ? "false" : "true");
    if (open) refreshTrainStatus();
  });
}
if (btnCloseTrain && trainDrawer) {
  btnCloseTrain.addEventListener("click", () => {
    trainDrawer.classList.remove("open");
    trainDrawer.setAttribute("aria-hidden", "true");
  });
}
if (btnTrainStart) {
  btnTrainStart.addEventListener("click", async () => {
    btnTrainStart.disabled = true;
    try {
      await fetch("/api/entrainement/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ profil: trainProfilSelect ? trainProfilSelect.value : "equilibre", max_vagues: 0 }),
      });
      await refreshTrainStatus();
    } catch (_e) {}
  });
}
if (btnTrainStop) {
  btnTrainStop.addEventListener("click", async () => {
    btnTrainStop.disabled = true;
    try {
      await fetch("/api/entrainement/stop", { method: "POST" });
      await refreshTrainStatus();
    } catch (_e) {}
  });
}

refreshStatus();
refreshTrainStatus();
chatInput.focus();
