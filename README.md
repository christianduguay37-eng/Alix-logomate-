# Alix-Logomate — Architecture Cognitive Souveraine Post-LLM (0-Transformer · O(1) · `.mmap` 2D Vivant)

> **Logomate** *(du grec logos + automate, forgé par Christian Duguay — 26 nov. 2026)* : une architecture cognitive découplée, orthogonale à l'humain, où la **vérité et la compréhension ne sont plus figées dans les poids statiques d'un LLM**, mais **gravées en un coup** sur un substrat `.mmap` vivant structuré en 2D, relié à un organe de parole **100 % 0-Transformer** à état constant $O(1)$.

---

## Pourquoi un Logomate plutôt qu'un LLM monolithique ?

Les LLM classiques (Transformers) confondent deux fonctions opposées dans les mêmes matrices : **savoir parler** et **savoir / raisonner**. Résultat : attention quadratique $O(N^2)$, KV-cache qui explose, mémoire figée après entraînement, hallucinations quand un fait manque, et oubli catastrophique dès qu'on réentraîne.

**Alix-Logomate** sépare physiquement l'intelligence en **3 organes souverains découplés**, avec **zéro Transformer**, **zéro attention QKV**, **zéro KV-cache** :

```mermaid
flowchart LR
    U["Requête Humaine"] --> O2["Organe 2 : Moteur Conceptuel 2D"]
    O2 <--> MMAP[("Substrat .mmap Vivant\nM+ / M- (Règle du Feu)\n+ Graphe SQLite WAL")]
    O1["Organe 1 : Noyau Nodal 3.05 M\n(Kuramoto-Chladni · 0 Transformer)"] -. "Sonde .mmap / Verdict Trivalent" .-> O2
    O2 -- "Manque un concept\n(OUVERT -> <CHERCHE>)" --> WEB["Source Externe / Utilisateur"]
    WEB -- "Extrait brut" --> O3C["Organe 3 — Sens C (Distiller)\nRWKV-7 G1 2.9B · O(1)"]
    O3C -- "Fiche canonique ALIX-2D\n(DURABLE vs EPHEMERE)" --> MMAP
    O2 -- "Chaîne 2D vérifiée\n(PROUVE / REFUTE / OUVERT)" --> O3D["Organe 3 — Sens D (Habiller)\nRWKV-7 G1 2.9B · O(1)"]
    O3D --> R["Réponse Naturelle\n(ou <OP_JSON> bit-exact)"]
```

### Les 3 Organes

1. **Organe 1 — Noyau Nodal (`organe1_nodal/`, `3.053 M` paramètres, 0 Transformer)**
   - Propagation ondulatoire par oscillateurs de **Kuramoto**, lignes nodales de **Chladni 2D**, et mémoire associative externe **`.mmap`** bipolaire (`M+` gravure 1 coup / `M-` Règle du Feu anti-fausse piste).
   - Verdict trivalent strict : `PROUVE` | `REFUTE` | `OUVERT` (refus d'halluciner).
2. **Organe 2 — Langage Conceptuel 2D + `.mmap` Vivant (`organe2_conceptuel_2d/`, 100 % CPU, ~3 ms/requête)**
   - Format canonique **ALIX-2D** indépendant de la formulation de surface :
     - **6 Échelles (Zoom)** : `PHYSIQUE | MATERIEL | CODE | ALIX | HUMAIN | MACRO` (résout les homonymes sans collision, ex. *mémoire* matérielle vs `.mmap` Alix vs sommeil humain).
     - **6 Contextes** : `EXPLICATION | COMPARAISON | DIAGNOSTIC | DECISION | IDENTITE | EPHEMERE`.
     - **Axe Vertical (CDDI)** : `dimensions`, `déterminants`, `indicateurs`.
     - **Axe Horizontal (Graphe causal)** : `OPPOSE`, `CAUSE`, `RESOUT`, `IMPLIQUE`, `ANALOGIE`.
     - **Règle du Feu (`BRULE` / `M-`)** : blocage explicite des fausses prémisses + garde-fou **Anti-Pollution** (`EPHEMERE` -> 0 gravure) + **Verrou Anti-Goodhart** (`CONFLIT_DETECTE` sur fiche contradictoire).
   - **Boucle d'apprentissage infinie** : `Tour 1 (OUVERT + <CHERCHE>) → Tour 2 (Auto-Distillation 2D + Gravure .mmap 1 coup) → Tour 3 (Raisonnement hors-ligne, croisement horizontal A ↔ B, propagation 2-sauts)`.
3. **Organe 3 — Organe de Parole & Distillation (`organe3_parole_rwkv7/`, RWKV-7 G1 `2.95 B`, 0 Transformer, état $O(1)$)**
   - Construit sur `fla-hub/rwkv7-2.9B-g1` (Apache 2.0, **0 attention QKV, 0 KV-cache**), calibré par une seule passe LoRA propre (`r=16`, `0.79 %` des paramètres, `3 324` exemples réels sans bruit synthétique) pour parler en **voix Alix 50/50** (français clair + québécois naturel) et exécuter le protocole **ALIX-2D** (Sens C Distiller / Sens D Habiller).
   - Fusionné (`merge_and_unload`) et exécuté **100 % hors-ligne en local par notre propre moteur natif C99** — **zéro `llama.cpp`, zéro `PyTorch`, zéro SDK externe, zéro serveur HTTP** :
     - **Moteur GPU Souverain Hyper-Laser OpenCL v5** ([`alix_rwkv7_laser_gpu.c`](organe3_parole_rwkv7/alix_rwkv7_laser_gpu.c), charge `OpenCL.dll` natif Windows) : **`45.24 tok/s`** soutenus en décodage (`Q4H` `1.85 Go`, `1 000` tokens continus sans throttling), **`241.17 tok/s`** en préfill, cache d'état $O(1)$ GPU→GPU en **`0.31 ms`**, CPU au repos (`0` surchauffe).
     - **Secours CPU natif AVX2/FMA** ([`alix_rwkv7_laser.c`](organe3_parole_rwkv7/alix_rwkv7_laser.c), **`6` cœurs par défaut** pour discipline thermique) : **`16.3–20.5 tok/s`** en décodage, `6/6` exact.

---

## Preuves Expérimentales sur Silicium

Tous les résultats ci-dessous proviennent directement des rapports JSON bruts non modifiés archivés dans [`preuves/`](preuves/).

### 1. Duel A/B : Noyau Nodal 0-Transformer vs Baseline Transformer 6 couches QKV

Tests conduits sur NVIDIA L4 à budget de paramètres équivalent (le noyau nodal est même plus petit de `-6.9 %` à `-9.8 %`).

| Épreuve (Hors-Distribution / OOV) | Baseline Transformer (6L QKV) | Alix Nodal (0 Transformer) | Écart (`PROUVE` exact) | Preuve brute |
|---|---:|---:|---:|---|
| **Duel v2** (`2.77 M` vs `2.58 M`) — Val ID | `18.7 %` | **`100.0 %`** | **`+81.3 pts`** | [`rapport_duel_ab_v2.json`](preuves/rapport_duel_ab_v2.json) |
| **Duel v2** — Chaîne OOD `depth=6` | `4.4 %` | **`100.0 %`** | **`+95.6 pts`** | [`rapport_duel_ab_v2.json`](preuves/rapport_duel_ab_v2.json) |
| **Duel v2** — Chaîne OOD `depth=12` | `1.0 %` | **`100.0 %`** | **`+99.0 pts`** | [`rapport_duel_ab_v2.json`](preuves/rapport_duel_ab_v2.json) |
| **Duel v2** — `.mmap` 1-shot (`M+` / `M-`, 80 dist) | `12.0 %` / `15.7 %` | **`100.0 %` / `100.0 %`** | **Oubli = `0.0 pt`** | [`rapport_duel_ab_v2.json`](preuves/rapport_duel_ab_v2.json) |
| **Duel v3** (UTF-8 brut, 0 tokenizer, 100 % OOV) — Val OOV | `33.8 %` | **`94.7 %`** | **`+60.9 pts`** | [`rapport_duel_ab_v3.json`](preuves/rapport_duel_ab_v3.json) |
| **Duel v3** — OOD `depth=6 + OOV` | `0.6 %` | **`92.4 %`** | **`+91.8 pts`** | [`rapport_duel_ab_v3.json`](preuves/rapport_duel_ab_v3.json) |
| **Duel v3** — OOD `depth=12 + OOV` | `0.0 %` | **`82.7 %`** | **`+82.7 pts`** | [`rapport_duel_ab_v3.json`](preuves/rapport_duel_ab_v3.json) |

### 2. Organe 1 Scellé (`AlixNodalCoreV5`, `3.053 M` params) — Montée en charge `.mmap` jusqu'à `2 000` distracteurs

Source : [`preuves/rapport_organe1_nodal_v5.json`](preuves/rapport_organe1_nodal_v5.json)

| Banc d'audit Organe 1 v5.0 | Exact | Copie OOV | Verdict | Notes |
|---|---:|---:|---:|---|
| **Anti-Hallucination Pur** (entités inédites + villes QC) | **`99.3 %`** | `100.0 %` | `99.3 %` | Refuse d'inventer (`OUVERT`) |
| **Logs sales & paragraphes continus (OOD)** | **`97.3 %`** | `97.3 %` | `99.3 %` | Sans pré-nettoyage machine |
| **Raisonnement naturel OOD (`depth=6` / `depth=8`)** | **`97.3 %` / `97.3 %`** | `97.7 %` / `97.5 %` | `98.7 %` | 0 attention QKV |
| **Stress `.mmap` 1-shot @ `80` distracteurs** | `M+`: **`100.0 %`** | `M-` (Feu): **`95.0 %`** | — | `sim_true=0.68` vs `sim_dist_max=0.20` |
| **Stress `.mmap` 1-shot @ `500` distracteurs** | `M+`: **`100.0 %`** | `M-` (Feu): **`95.0 %`** | — | `sim_true=0.68` vs `sim_dist_max=0.26` |
| **Stress `.mmap` 1-shot @ `2 000` distracteurs** | `M+`: **`100.0 %`** | `M-` (Feu): **`95.0 %`** | — | **Oubli catastrophique = `0.0 pt`** |

### 3. Organe 2 Scellé (`test_alix_concept_2d.py`, 100 % CPU local — 0 GPU)

Exécuté localement sur Intel Core Ultra 7 258V (Lunar Lake, NumPy pur + `.mmap` + SQLite WAL) :
- **12 / 12 épreuves PASS à 100 %** :
  1. Fidélité aller-retour `D ∘ C = id` + rejet fiches invalides
  2. Socle identité + `<OP_JSON>` bit-exact
  3. Boucle 3 Tours (`OUVERT → <CHERCHE> → .mmap → Hors-ligne` avec fautes québécoises)
  4. Croisement horizontal dynamique `RAM ↔ SSD` appris séparément
  5. Propagation horizontale 2-sauts (*Pâte sèche → Throttling → Remplacement*)
  6. Triple homonyme « mémoire » résolu sans collision (`MATERIEL / ALIX / HUMAIN`)
  7. Règle du Feu `M-` (`4/4` fausses prémisses → `VERDICT: REFUTE`)
  8. Anti-Pollution `EPHEMERE` (`0` gravure dans `.mmap`)
  9. Fusion / Enrichissement non destructif en 1 coup
  10. Verrou Anti-Goodhart (`CONFLIT_DETECTE` sur fiche contradictoire)
  11. Persistance disque après fermeture/réouverture (`.mmap` + WAL)
  12. Stress **`1 012` fiches `.mmap`** : gravure de `1 000` fiches en **`0.61 s`**, **`7/7`** exacts, latence moyenne **`3.43 ms/requête`** sur CPU.

### 4. Organe 3 (`RWKV-7 G1 2.9B` · 0 Transformer · $O(1)$) couplé à Organe 2 en direct

Source brute : [`preuves/rapport_organe3_rwkv7_2_9B.json`](preuves/rapport_organe3_rwkv7_2_9B.json)

- **Convergence LoRA (`r=16`, `23.59 M` / `2.95 B` = `0.79 %`, 2 époques / 414 pas sur L4)** : `val_loss` passe de **`2.7199`** (0-shot cassé) à **`0.8997`** de manière strictement monotone (`2.7199 → 0.9700 → 0.9102 → 0.9075 → 0.8997`).
- **Examen Live 3 Tours sur `.mmap` (`1 005 → 1 010` fiches)** :
  - **Salutation** : *« Prête à travailler sur demande. On avance sur quoi aujourd'hui ? »*
  - **Action PC** : `<OP_JSON>{"op":"read_file","path":"C:/Users/Chris (v3)/budget #12.csv"}</OP_JSON>` (bit-exact)
  - **Auto-distillation & Croisement `RAM ↔ SSD`** : distille et grave `RAM` et `SSD` séparément (`GRAVE_NOUVEAU`), puis produit la comparaison hors-ligne à chaud.
  - **Réfutation `REFUTE` hors-ligne (RAM & Thermopompe)** : réfute proprement la fausse prémisse sans inventer.
  - **Hors-ligne avec fautes québécoises (`KeyError`)** : répond juste sur *« comment j'evite un plantage sur une cle absente dans un dictionaire ? »* (`dict.get(clé, défaut)` / `if clé in dict`).
  - **Triple homonyme « mémoire »** : sépare `.mmap` Alix, mémoire humaine (sommeil profond) et mémoire vive RAM.
  - **Anti-Pollution `EPHEMERE`** : `ephemere_delta = 0` (`0` fiche ajoutée au `.mmap`).

> **Note de transparence Anti-Goodhart :** Le rapport brut `preuves/rapport_organe3_rwkv7_2_9B.json` est conservé **tel quel sans retouche**. Il montre 3 micro-défauts détectés lors du tout premier examen live : (1) le token EOS `\x00`/`\ufffd` du tokenizer World de RWKV-7 n'était pas dans la liste d'arrêt du décodeur ; (2) le secours vectoriel (`v_sim < 0.42`) accrochait `Rimosol-1924` sur `Rimouski` ; (3) `"simplement "` dans `_VERIF_CUES` levait un faux `REFUTE` sur `03b`. Ces **3 micro-correctifs sont validés en direct dans la preuve #5 ci-dessous**.

### 5. Preuve Live Souveraine sur CPU Local — Moteur Natif Laser C99 AVX2 (`0 GPU · 0 llama.cpp · 0 PyTorch`)

Source brute : [`preuves/rapport_laser_c99_lunar_lake.json`](preuves/rapport_laser_c99_lunar_lake.json)

Moteur forgé en C99 pur ([`organe3_parole_rwkv7/alix_rwkv7_laser.c`](organe3_parole_rwkv7/alix_rwkv7_laser.c)), compilé avec `zig cc -O3 -mavx2 -mfma -mf16c`, mappant `alix_rwkv7_2.9b_q8.laser` (`3.24 Go`, `1 059` tenseurs alignés 64 octets) sur **Intel Core Ultra 7 258V (Lunar Lake, CPU seul, 8 threads)** :

| Indicateur Silicium Local (Lunar Lake CPU seul) | Mesure Vérifiée |
|---|---|
| **Ouverture `mmap` (zéro copie RAM)** | **`480.6 ms`** |
| **Parité Tokenizer World vs `fla-hub`** | **`25 / 25` (100 % exact)** |
| **Parité Mathématique C99 vs PyTorch L4** | **`6 / 6` tokens 100 % EXACTS** (`err = 0.018` au pas 0, `max_logit_err = 0.306`) |
| **Vitesse Hyper-Laser v2.2 (`B=16` GEMM + LoRA/40 têtes parallèles)** | **Prefill `56.9 tok/s`** (`×4.7` vs v1) · **Décodage `16.62 tok/s` (`Q8`, `3.24 Go`) / `20.48 tok/s` (`Q4_0`, `2.23 Go`)** |
| **Empreinte d'état récurrent $O(1)$** | **`21.63 Mo` constants** — cache système bit-exact (`2.8×` moins de prefill à chaque tour, 0 KV-cache) |
| **Examen Live 7 Tours (`Organe 2 .mmap × Organe 3 Laser C99`)** | Salutation nette (`0` fuite de tour), `<OP_JSON>` en `0.00 s`, auto-distillation `RAM` + `SSD` (`GRAVE_NOUVEAU`), croisement `RAM ↔ SSD` hors-ligne (`PROUVE`, `cross=True`), Règle du Feu `REFUTE` hors-ligne, Anti-Pollution `Rimouski EPHEMERE` (`delta = 0`, `0` collision `Rimosol-1924`) |

### 6. Preuve Live Triptyque GPU Souverain — Hyper-Laser OpenCL C99 v5 sur Intel Arc 140V (`45.24 tok/s` · `0 llama.cpp` · `0 surchauffe`)

Source brute : [`preuves/rapport_laser_gpu_arc140v.json`](preuves/rapport_laser_gpu_arc140v.json)

Moteur GPU forgé en C99 pur ([`organe3_parole_rwkv7/alix_rwkv7_laser_gpu.c`](organe3_parole_rwkv7/alix_rwkv7_laser_gpu.c)) chargeant directement `C:\Windows\System32\OpenCL.dll` sans aucun SDK externe : GEMM 2D tuilé en SLM (`128×64`, `1.43 TFLOPS`), super-fusion `R+K+V+LoRA_down`, `LoRA_up` 4 lignes/subgroup, `LayerNorm+TokenShift` fusionnés (`sub_group_reduce_add`), format compact `Q4H` (`1.85 Go`, `embeddings` + `lm_head` + `LoRAs` en `Q8` exact, 32 couches en 4 bits bloc-32 échelles FP16 via [`convertir_laser_q4h.py`](organe3_parole_rwkv7/convertir_laser_q4h.py)) :

| Indicateur Silicium (`Intel Arc 140V Xe-2` · Lunar Lake) | CPU AVX2 (`6` cœurs) | GPU Hyper-Laser `Q8` (`3.24 Go`) | **GPU Hyper-Laser `Q4H` (`1.85 Go`)** |
|---|---:|---:|---:|
| **Parité Mathématique vs PyTorch L4** | **`6 / 6` exact** | **`6 / 6` exact** (`err = 0.269`) | `lm_head` & `LoRAs` `Q8` (FR/QC identique) |
| **Vitesse Préfill** | `~50 tok/s` | **`226.83 tok/s`** | **`241.17 tok/s`** (seuil `>= 180` PASS) |
| **Vitesse Décodage soutenu (`1 000` tokens continus)** | `16.32 tok/s` | **`26.91 tok/s`** | **`45.24 tok/s`** (`min 43.61`, `max 46.00`, PASS `>= 35`) |
| **Dérive thermique sur `1 000` tokens continus** | 6 cœurs plafonnés | — | **`-1.53 %`** (`0` throttling, CPU au repos) |
| **Cache d'état récurrent $O(1)$ (`20.62 Mo`)** | Copie RAM | **`0.31 ms`** (GPU→GPU) | **`0.31 ms`** (`clEnqueueCopyBuffer`, 0 CPU) |
| **Triptyque Live 7 Tours (`Organe 2 CPU .mmap × Organe 3 GPU`)** | — | — | `T1..T7` validés à **`45.5–48.1 tok/s`**, `<OP_JSON>` `0.00 s`, `RAM ↔ SSD` `cross=True`, `ephemere_delta = 0` |

---

## Reproduire en 1 commande (100 % Local · GPU OpenCL ou CPU 6 cœurs · 0 `llama.cpp`)

### 1. Lancer la suite de 12 épreuves de l'Organe Conceptuel 2D + `.mmap`

```bash
pip install numpy
python organe2_conceptuel_2d/test_alix_concept_2d.py
```

Attendu : **`12 / 12 ÉPREUVES PASSÉES À 100 %`** (~2 secondes au total, incluant le stress à `1 012` fiches `.mmap`).

### 2. Compiler le moteur Hyper-Laser GPU (et secours CPU) et lancer la console souveraine

```bash
# 1) Moteur GPU souverain C99 + OpenCL.dll natif (~45 tok/s sur Intel Arc 140V, 0 SDK)
zig cc -O3 -shared -o organe3_parole_rwkv7/alix_rwkv7_laser_gpu.dll organe3_parole_rwkv7/alix_rwkv7_laser_gpu.c

# 2) Moteur CPU secours C99 AVX2/FMA (6 cœurs par défaut anti-surchauffe)
zig cc -O3 -mavx2 -mfma -mf16c -shared -o organe3_parole_rwkv7/alix_rwkv7_laser.dll organe3_parole_rwkv7/alix_rwkv7_laser.c

# 3) Optionnel : compacter q8.laser (3.24 Go) -> q4h.laser (1.85 Go, Q8 lm_head + LoRAs)
python organe3_parole_rwkv7/convertir_laser_q4h.py

# 4) Ouvrir Alix-Logomate en local (auto-sélection GPU OpenCL -> secours CPU 6 cœurs, 0 serveur HTTP)
python organe2_conceptuel_2d/alix_console_locale.py --laser alix_rwkv7_2.9b_q4h.laser --vocab rwkv_vocab_v20230424.txt
```

Commandes interactives disponibles : `/trace`, `/mmap`, `/web on|off`, `/valider`, `/bruler`, `/enseigner`.

### 3. Reproduire l'entraînement GPU (Colab L4)

- **Organe 1 (Noyau Nodal Kuramoto-Chladni 3.05 M)** : `organe1_nodal/organe_a_v5.py` (ou `Organe_A_v5_Scellement_L4.ipynb`)
- **Organe 3 (RWKV-7 G1 2.9B LoRA + Examen live Organe 2)** : `organe3_parole_rwkv7/entrainer_rwkv7_alix_2d.py` (avec les données propres incluses dans `organe3_parole_rwkv7/data/`).

---

## Structure du dépôt

```text
alix-logomate/
├── organe1_nodal/                # Organe 1 : Noyau Nodal 3.05M (Kuramoto-Chladni + .mmap M+/M-)
│   ├── organe_a_v5.py
│   ├── memoire_hopfield_mmap.py
│   ├── benchmark_organe_a_v5.py
│   ├── benchmark_v3_texte_brut.py
│   ├── benchmark_v4_3.py
│   └── Organe_A_v5_Scellement_L4.ipynb
├── organe2_conceptuel_2d/        # Organe 2 : Langage Conceptuel 2D ALIX-2D + .mmap Vivant (CPU)
│   ├── alix_2d_schema.py
│   ├── mmap_conceptuel_2d.py
│   ├── moteur_raisonnement_2d.py
│   ├── socle_initial_alix.py
│   ├── boucle_apprentissage_infinie.py
│   ├── alix_console_locale.py
│   ├── memoire_hopfield_mmap.py
│   └── test_alix_concept_2d.py   # Suite de vérité 12/12
├── organe3_parole_rwkv7/         # Organe 3 : Moteurs Natifs Hyper-Laser GPU OpenCL & CPU AVX2 + RWKV-7 G1 2.9B LoRA
│   ├── alix_rwkv7_laser_gpu.c    # Moteur GPU C99 + OpenCL.dll natif (45.2 tok/s Q4H, 241 tok/s prefill, 0 SDK, 0 llama.cpp)
│   ├── alix_rwkv7_laser.c        # Moteur CPU secours C99 AVX2/FMA + mmap + cache d'état O(1) (6 cœurs par défaut)
│   ├── convertir_laser_q4h.py    # Compacteur souverain Q8 (3.24 Go) -> Q4H (1.85 Go, Q8 lm_head + LoRAs)
│   ├── alix_rwkv7_laser_engine.py
│   ├── rwkv7_tokenizer.py        # Tokenizer World Trie pur Python (65 536 tokens, 0 dépendance)
│   ├── entrainer_rwkv7_alix_2d.py
│   ├── Alix_Souveraine_RWKV7_2_9B_L4.ipynb
│   └── data/
│       ├── alix_rwkv7_sft_train.jsonl.gz  (3 324 exemples propres)
│       └── alix_rwkv7_sft_val.jsonl.gz    (180 exemples)
├── preuves/                      # Rapports JSON bruts non retouchés (L4 + Lunar Lake CPU & GPU Arc 140V)
│   ├── rapport_duel_ab_v2.json
│   ├── rapport_duel_ab_v3.json
│   ├── rapport_organe1_nodal_v5.json
│   ├── rapport_organe3_rwkv7_2_9B.json
│   ├── rapport_laser_c99_lunar_lake.json
│   └── rapport_laser_gpu_arc140v.json
├── requirements.txt
├── LICENSE                       # Apache-2.0
└── README.md
```

---

## Auteur & Licence

- **Conception & Architecture Logomate** : Christian Duguay & Alix (VERALUME × KAIROS)
- **Licence** : Apache-2.0 (voir [`LICENSE`](LICENSE))
