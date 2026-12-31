// Espace de dialogue simple entre Christian et Alix, relié en direct à sa salle Three.js

import { SalleAlix3D } from './scene3d.js';

const canvas = document.getElementById('salle-canvas');
const salle3d = new SalleAlix3D(canvas);
window.__ALIX_SALLE_3D__ = salle3d;

const wrap = document.getElementById('dialogue-wrap');
const messages = document.getElementById('chat-messages');
const form = document.getElementById('chat-form');
const input = document.getElementById('chat-input');
const sendBtn = document.getElementById('btn-send');
const statusDot = document.getElementById('status-dot');
const btnClearDoc = document.getElementById('btn-clear-doc');
const btnToggle = document.getElementById('btn-toggle-room');
const btnShow = document.getElementById('btn-show-chat');

function resizeInput() {
  input.style.height = 'auto';
  input.style.height = `${Math.min(input.scrollHeight, 140)}px`;
}

function syncDocBadge(active) {
  if (btnClearDoc) btnClearDoc.hidden = !active;
}

function addMessage(role, text) {
  const div = document.createElement('div');
  div.className = `msg ${role}`;
  div.textContent = text;
  messages.appendChild(div);
  messages.scrollTop = messages.scrollHeight;
  return div;
}

function syncRoom(snapshot) {
  if (!snapshot) return;
  if (snapshot.salle) salle3d.applySalleState(snapshot.salle);
  if (snapshot.etat_interne) salle3d.updateAlixState(snapshot.etat_interne);
  if (typeof snapshot.texte_en_memoire === 'boolean') syncDocBadge(snapshot.texte_en_memoire);
}

async function postJson(url, body) {
  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  });
  const data = await res.json();
  if (!res.ok && !data.ok) {
    throw new Error(data.error || `HTTP ${res.status}`);
  }
  return data;
}

async function sendCurrentMessage(overrideText = null) {
  const text = (overrideText !== null ? overrideText : input.value).trim();
  if (!text) return;

  if (overrideText === null) {
    input.value = '';
    resizeInput();
  }
  addMessage('user', text);
  salle3d.spawnRipple((Math.random() - 0.5) * 4, (Math.random() - 0.5) * 4, 0);

  const thinking = addMessage('alix typing', '...');
  sendBtn.disabled = true;

  try {
    const res = await postJson('/api/chat', { message: text });
    statusDot.classList.remove('offline');
    thinking.remove();

    const hue = res.statut === 'REFUTE' ? 3 : res.salle_update ? 1 : 0;
    salle3d.spawnRipple(0, -0.6, hue);

    let reply = res.reponse || '';
    if (res.pc_result && res.pc_result.resume) {
      reply = reply ? `${reply}\n\n${res.pc_result.resume}` : res.pc_result.resume;
    }
    const bubble = addMessage('alix', reply);

    // Si une action PC sensible attend le feu vert humain TH117
    if (res.pc_needs_confirm && res.op_pc) {
      const bar = document.createElement('div');
      bar.className = 'confirm-bar';

      const allowBtn = document.createElement('button');
      allowBtn.className = 'allow';
      allowBtn.textContent = `Autoriser (${res.op_pc.op})`;
      allowBtn.onclick = async () => {
        bar.remove();
        try {
          const r = await postJson('/api/pc/confirm', { op_pc: res.op_pc });
          addMessage('alix', r.result?.resume || 'Exécuté.');
          syncRoom(r.snapshot);
        } catch (e) {
          addMessage('alix', `Erreur : ${e.message}`);
        }
      };

      const denyBtn = document.createElement('button');
      denyBtn.textContent = 'Refuser';
      denyBtn.onclick = () => {
        bar.remove();
        addMessage('alix', "Correct, je n'y touche pas.");
      };

      bar.append(allowBtn, denyBtn);
      bubble.appendChild(bar);
    }

    if (typeof res.texte_en_memoire === 'boolean') syncDocBadge(res.texte_en_memoire);
    syncRoom(res.snapshot);
  } catch (err) {
    statusDot.classList.add('offline');
    thinking.className = 'msg alix';
    thinking.textContent = `Le serveur local d'Alix ne répond pas (${err.message}). Relance lancer_alix_3d.bat si besoin.`;
  } finally {
    sendBtn.disabled = false;
    input.focus();
  }
}

form.addEventListener('submit', (e) => {
  e.preventDefault();
  sendCurrentMessage();
});

input.addEventListener('input', resizeInput);
input.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendCurrentMessage();
  }
});

if (btnClearDoc) {
  btnClearDoc.addEventListener('click', () => {
    sendCurrentMessage('Oublie le texte');
  });
}

btnToggle.addEventListener('click', () => {
  wrap.classList.add('hidden');
  btnShow.hidden = false;
});

btnShow.addEventListener('click', () => {
  wrap.classList.remove('hidden');
  btnShow.hidden = true;
  input.focus();
});

// Connexion initiale au serveur local d'Alix
(async function init() {
  try {
    const res = await fetch('/api/bootstrap');
    const boot = await res.json();
    statusDot.classList.remove('offline');
    syncRoom(boot);
    addMessage('alix', 'Allô Christian, je suis là. De quoi tu veux qu’on jase ?');
  } catch (err) {
    statusDot.classList.add('offline');
    addMessage('alix', "Je n'arrive pas encore à joindre le serveur local. Recharge la page dans une seconde.");
  } finally {
    input.focus();
  }
})();
