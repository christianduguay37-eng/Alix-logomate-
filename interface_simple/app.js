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

let showDetailsByDefault = false;
let busy = false;

function formatNumber(n) {
  return Number(n || 0).toLocaleString("fr-CA");
}

async function refreshStatus() {
  try {
    const r = await fetch("/api/status");
    const st = await r.json();
    if (!st.ok) throw new Error("status nok");
    statusDot.className = "dot online";
    statusSummary.textContent =
      `${formatNumber(st.fiches_totales)} fiches · ${st.skills_actifs} skills · 0 token`;
    footerStats.textContent =
      `C: autonome · ${formatNumber(st.fiches_or)} OR · Évaluateur : ${st.eval_score_moy}/100 ` +
      `(${st.lecons_erreurs} leçon(s), ${st.recidives_evitees} récidive(s) évitée(s))`;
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
  const lines = [
    `Organe         : ${data.organe} (${data.statut})`,
    `Latence totale : ${data.elapsed_ms} ms | Tokens : ${data.tokens_amont}`,
  ];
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

refreshStatus();
chatInput.focus();
