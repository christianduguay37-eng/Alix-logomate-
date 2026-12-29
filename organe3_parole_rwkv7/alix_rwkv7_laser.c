/*
 * Alix-Logomate — Moteur Natif Laser v2 TURBO RWKV-7 G1 2.9B
 * (C99 + AVX2/FMA int8xint8 maddubs + Batched GEMM Prefill B=16 + Q8 & Q4_0 bloc-32 + Spin-Barrier + mmap)
 *
 * 100 % 0-Transformer · 0 attention QKV · 0 KV-cache · 0 llama.cpp · 0 PyTorch · État O(1) constant (21.63 Mo)
 *
 * Compilation Windows (zig cc) :
 *   zig cc -O3 -mavx2 -mfma -mf16c -shared -o alix_rwkv7_laser.dll alix_rwkv7_laser.c
 */

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <immintrin.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>

#ifdef _WIN32
#define LASER_API __declspec(dllexport)
#else
#define LASER_API
#endif

#define MAX_THREADS 16
#define BATCH_MAX   16
#define RWKV7_DECAY_SCALE (-0.6065306597126334f)

/* kind: 1 = Q8 par ligne (sc[R], q8[R*C]), 2 = Q4_0 bloc-32 (sc[R*(C/32)], q4[R*(C/2)]) */
typedef struct {
    int kind;
    int R;
    int C;
    const float   *sc;
    const uint8_t *data;
} QMat;

typedef struct {
    const float *w0;    /* [rank * D] */
    const float *w2;    /* [D * rank] */
    const float *b2;    /* [D] ou NULL */
    int rank;
    int D;
} F32LoRA;

typedef struct {
    const float *pre_norm_w, *pre_norm_b;
    const float *attn_norm_w, *attn_norm_b;
    const float *x_r, *x_w, *x_k, *x_v, *x_a, *x_g;
    QMat r_proj, k_proj, v_proj, o_proj;
    F32LoRA w_lora, a_lora, g_lora;
    int has_v_lora;
    F32LoRA v_lora;
    const float *k_k, *k_a, *r_k;
    const float *g_norm_w, *g_norm_b;
    const float *ffn_norm_w, *ffn_norm_b;
    const float *ffn_x_k;
    QMat ffn_key, ffn_value;
} LayerW;

typedef struct LaserRwkv7Ctx LaserRwkv7Ctx;

typedef struct {
    LaserRwkv7Ctx *ctx;
    int tid;
    HANDLE hThread;
    HANDLE evStart;
    HANDLE evDone;
} Worker;

struct LaserRwkv7Ctx {
    HANDLE hFile;
    HANDLE hMap;
    const uint8_t *base;
    size_t file_size;

    int vocab_size;
    int D;          /* 2560 */
    int I;          /* 10240 */
    int L;          /* 32 */
    int H;          /* 40 */
    int K;          /* 64 */
    int r_w, r_a, r_v, r_g;
    float norm_eps;
    float g_norm_eps;

    QMat embeddings;
    QMat lm_head;
    const float *final_norm_w, *final_norm_b;
    LayerW *layers;

    /* État O(1) constant */
    float *conv_state;  /* [L * D] */
    float *ffn_state;   /* [L * D] */
    float *rec_state;   /* [L * H * K * K] */

    /* Scratch batché jusqu'à BATCH_MAX (16) tokens à la fois */
    float *bx;          /* [B * D] */
    float *bxn;         /* [B * D] */
    float *bv_first;    /* [B * D] */
    float *bxr, *bxw, *bxk, *bxv, *bxa, *bxg; /* [B * D] */
    float *br, *bw, *bk, *bv, *ba, *bg, *bkk, *bo, *btmp; /* [B * D] */
    float *blora;       /* [MAX_THREADS * max_r] buffer privé par thread ! */
    float *blora_mid;   /* [4 * max_r] pour decode B=1 parallèle */
    int    max_r;
    float *bff;         /* [B * I] */
    float *logits;      /* [vocab_size] */

    /* Vecteurs d'activation quantifiés bloc-32 pour AVX2 int8xint8 maddubs (jusqu'à B x I) */
    int8_t *qx_data;    /* [B * I] aligné 64 */
    float  *qx_sc;      /* [B * (I/32)] aligné 64 */

    /* Pool de threads Windows sans aucune race condition (evStart/evDone) + chrono interne */
    int n_threads;
    Worker workers[MAX_THREADS];
    volatile LONG stop_flag;
    double prof_ms[6]; /* 0:proj_rkv, 1:lora_rec, 2:o_proj, 3:ffn, 4:lm_head, 5:total */

    /* Descripteur du job courant */
    int           job_type;       /* 0=QMat, 1=LoRA prefill (par b), 2=LoRA B=1 w0, 3=LoRA B=1 w2, 4=40 têtes RWKV-7 (par h) */
    const QMat   *job_mat;
    const int8_t *job_qx;
    const float  *job_qsc;
    float        *job_y;
    int           job_B;
    int           job_layer;
};

/* ---------------- Parseur minimaliste d'en-tête JSON ALIXRW7 ---------------- */

static int parse_u64_after(const char *p, const char *key, uint64_t *out) {
    const char *q = strstr(p, key);
    if (!q) return 0;
    q += strlen(key);
    while (*q == ' ' || *q == ':') q++;
    char *end = NULL;
    unsigned long long val = strtoull(q, &end, 10);
    if (end == q) return 0;
    *out = (uint64_t)val;
    return 1;
}

static int parse_int_after(const char *p, const char *key, int *out) {
    uint64_t v = 0;
    if (!parse_u64_after(p, key, &v)) return 0;
    *out = (int)v;
    return 1;
}

/* kind: 0 = f32, 1 = q8, 2 = q4 */
static int find_tensor(const char *hdr, const char *tname, int *kind, uint64_t *off, uint64_t *sc_off) {
    char pat[256];
    snprintf(pat, sizeof(pat), "\"name\":\"%s\"", tname);
    const char *p = strstr(hdr, pat);
    if (!p) return 0;
    const char *end = strchr(p, '}');
    if (!end) return 0;
    size_t len = (size_t)(end - p);
    if (len >= 512) return 0;
    char obj[520];
    memcpy(obj, p, len);
    obj[len] = '\0';

    if (strstr(obj, "\"dtype\":\"q8\"")) *kind = 1;
    else if (strstr(obj, "\"dtype\":\"q4\"")) *kind = 2;
    else *kind = 0;

    if (!parse_u64_after(obj, "\"offset\":", off)) return 0;
    *sc_off = 0;
    if (*kind != 0) {
        if (!parse_u64_after(obj, "\"scale_offset\":", sc_off)) return 0;
    }
    return 1;
}

static const float *load_f32_tensor(const char *hdr, const uint8_t *data_base, const char *tname) {
    int kind = 0;
    uint64_t off = 0, sc_off = 0;
    if (!find_tensor(hdr, tname, &kind, &off, &sc_off) || kind != 0) return NULL;
    return (const float *)(data_base + off);
}

static int load_q_tensor(const char *hdr, const uint8_t *data_base, const char *tname, int R, int C, QMat *out) {
    int kind = 0;
    uint64_t off = 0, sc_off = 0;
    if (!find_tensor(hdr, tname, &kind, &off, &sc_off) || kind == 0) return 0;
    out->kind = kind;
    out->R = R;
    out->C = C;
    out->sc = (const float *)(data_base + sc_off);
    out->data = data_base + off;
    return 1;
}

/* ---------------- Primitives AVX2 + FMA + int8xint8 maddubs ---------------- */

static inline float hsum256_ps(__m256 v) {
    __m128 lo = _mm256_castps256_ps128(v);
    __m128 hi = _mm256_extractf128_ps(v, 1);
    __m128 s4 = _mm_add_ps(lo, hi);
    s4 = _mm_hadd_ps(s4, s4);
    s4 = _mm_hadd_ps(s4, s4);
    return _mm_cvtss_f32(s4);
}

static inline float dot_f32_avx2(const float *a, const float *b, int n) {
    __m256 acc0 = _mm256_setzero_ps();
    __m256 acc1 = _mm256_setzero_ps();
    int i = 0;
    for (; i + 16 <= n; i += 16) {
        acc0 = _mm256_fmadd_ps(_mm256_loadu_ps(a + i), _mm256_loadu_ps(b + i), acc0);
        acc1 = _mm256_fmadd_ps(_mm256_loadu_ps(a + i + 8), _mm256_loadu_ps(b + i + 8), acc1);
    }
    for (; i + 8 <= n; i += 8) {
        acc0 = _mm256_fmadd_ps(_mm256_loadu_ps(a + i), _mm256_loadu_ps(b + i), acc0);
    }
    float sum = hsum256_ps(_mm256_add_ps(acc0, acc1));
    for (; i < n; i++) sum += a[i] * b[i];
    return sum;
}

/* Quantifie B vecteurs de taille C (multiple de 32) en int8 bloc-32 (1 float scale / 32 valeurs) */
static void quantize_activations_b32(const float *X, int B, int C, int8_t *qx_out, float *sc_out) {
    const int nb = C >> 5;
    const __m256 vabs_mask = _mm256_castsi256_ps(_mm256_set1_epi32(0x7FFFFFFF));
    const __m256 vmin_sc = _mm256_set1_ps(1e-12f);
    (void)vmin_sc;
    for (int b = 0; b < B; b++) {
        const float *xb = X + (size_t)b * C;
        int8_t *qb = qx_out + (size_t)b * C;
        float  *sb = sc_out + (size_t)b * nb;
        for (int blk = 0; blk < nb; blk++) {
            const float *xp = xb + (blk << 5);
            __m256 v0 = _mm256_loadu_ps(xp +  0);
            __m256 v1 = _mm256_loadu_ps(xp +  8);
            __m256 v2 = _mm256_loadu_ps(xp + 16);
            __m256 v3 = _mm256_loadu_ps(xp + 24);
            __m256 m01 = _mm256_max_ps(_mm256_and_ps(v0, vabs_mask), _mm256_and_ps(v1, vabs_mask));
            __m256 m23 = _mm256_max_ps(_mm256_and_ps(v2, vabs_mask), _mm256_and_ps(v3, vabs_mask));
            __m256 m = _mm256_max_ps(m01, m23);
            __m128 m4 = _mm_max_ps(_mm256_castps256_ps128(m), _mm256_extractf128_ps(m, 1));
            m4 = _mm_max_ps(m4, _mm_movehl_ps(m4, m4));
            m4 = _mm_max_ss(m4, _mm_shuffle_ps(m4, m4, 1));
            float amax = _mm_cvtss_f32(m4);
            float sc = (amax > 1e-12f) ? (amax * (1.0f / 127.0f)) : 1e-12f;
            float inv = (amax > 1e-12f) ? (127.0f / amax) : 0.0f;
            sb[blk] = sc;

            __m256 vinv = _mm256_set1_ps(inv);
            __m256i i0 = _mm256_cvtps_epi32(_mm256_mul_ps(v0, vinv));
            __m256i i1 = _mm256_cvtps_epi32(_mm256_mul_ps(v1, vinv));
            __m256i i2 = _mm256_cvtps_epi32(_mm256_mul_ps(v2, vinv));
            __m256i i3 = _mm256_cvtps_epi32(_mm256_mul_ps(v3, vinv));

            /* Pack 32 int32 -> 32 int8 dans l'ordre exact 0..31 */
            __m256i p01 = _mm256_packs_epi32(i0, i1); /* lanes: [0..3, 8..11 | 4..7, 12..15] */
            __m256i p23 = _mm256_packs_epi32(i2, i3); /* lanes: [16..19, 24..27 | 20..23, 28..31] */
            /* Fix lane interleaving */
            p01 = _mm256_permute4x64_epi64(p01, 0xD8); /* [0..3, 4..7 | 8..11, 12..15] */
            p23 = _mm256_permute4x64_epi64(p23, 0xD8); /* [16..19, 20..23 | 24..27, 28..31] */
            __m256i p8 = _mm256_packs_epi16(p01, p23); /* [0..7, 16..23 | 8..15, 24..31] */
            p8 = _mm256_permute4x64_epi64(p8, 0xD8);   /* [0..7, 8..15 | 16..23, 24..31] = 0..31! */
            _mm256_storeu_si256((__m256i *)(qb + (blk << 5)), p8);
        }
    }
}

/* Produit scalaire 32 int8 x 32 int8 -> __m256i de 8 int32 (AVX-VNNI vpdpbusd si dispo !) */
static inline __m256i dot32_i8_i8(__m256i aw, __m256i vw, __m256i vx, __m256i ones16) {
    __m256i sx = _mm256_sign_epi8(vx, vw);
#ifdef __AVXVNNI__
    (void)ones16;
    return _mm256_dpbusd_epi32(_mm256_setzero_si256(), aw, sx);
#else
    __m256i p16 = _mm256_maddubs_epi16(aw, sx);
    return _mm256_madd_epi16(p16, ones16);
#endif
}

/* GEMV / GEMM Q8 (kind==1) : 8 tokens simultanés par bloc en 1 SEULE lecture de W ! */
static void matmat_q8_range(const QMat *m, const int8_t *qx, const float *qsc, float *Y,
                            int B, int r0, int r1) {
    const int C  = m->C;
    const int nb = C >> 5;
    const int R  = m->R;
    const int8_t *W = (const int8_t *)m->data;
    const __m256i ones16 = _mm256_set1_epi16(1);

    if (B == 1) {
        int r = r0;
        for (; r + 1 < r1; r += 2) {
            const int8_t *w0 = W + (size_t)r * C;
            const int8_t *w1 = W + (size_t)(r + 1) * C;
            __m256 acc0 = _mm256_setzero_ps();
            __m256 acc1 = _mm256_setzero_ps();
            for (int blk = 0; blk < nb; blk++) {
                int off = blk << 5;
                __m256i vx  = _mm256_loadu_si256((const __m256i *)(qx + off));
                __m256  vsc = _mm256_set1_ps(qsc[blk]);

                __m256i vw0 = _mm256_loadu_si256((const __m256i *)(w0 + off));
                __m256i aw0 = _mm256_sign_epi8(vw0, vw0);
                acc0 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw0, vw0, vx, ones16)), vsc, acc0);

                __m256i vw1 = _mm256_loadu_si256((const __m256i *)(w1 + off));
                __m256i aw1 = _mm256_sign_epi8(vw1, vw1);
                acc1 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw1, vw1, vx, ones16)), vsc, acc1);
            }
            Y[r]     = hsum256_ps(acc0) * m->sc[r];
            Y[r + 1] = hsum256_ps(acc1) * m->sc[r + 1];
        }
        for (; r < r1; r++) {
            const int8_t *w0 = W + (size_t)r * C;
            __m256 acc0 = _mm256_setzero_ps();
            for (int blk = 0; blk < nb; blk++) {
                int off = blk << 5;
                __m256i vx  = _mm256_loadu_si256((const __m256i *)(qx + off));
                __m256i vw0 = _mm256_loadu_si256((const __m256i *)(w0 + off));
                __m256i aw0 = _mm256_sign_epi8(vw0, vw0);
                acc0 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw0, vw0, vx, ones16)), _mm256_set1_ps(qsc[blk]), acc0);
            }
            Y[r] = hsum256_ps(acc0) * m->sc[r];
        }
        return;
    }

    /* Prefill batché B > 1 : tuile de 64 lignes chaude en cache L2, 4 tokens en registres YMM (0 spill!) */
    for (int rt = r0; rt < r1; rt += 64) {
        int rt_end = (rt + 64 < r1) ? (rt + 64) : r1;
        for (int b0 = 0; b0 < B; b0 += 4) {
            int bn = (b0 + 4 <= B) ? 4 : (B - b0);
            if (bn == 4) {
                const int8_t *x0 = qx + (size_t)(b0 + 0) * C;
                const int8_t *x1 = qx + (size_t)(b0 + 1) * C;
                const int8_t *x2 = qx + (size_t)(b0 + 2) * C;
                const int8_t *x3 = qx + (size_t)(b0 + 3) * C;
                const float  *s0 = qsc + (size_t)(b0 + 0) * nb;
                const float  *s1 = qsc + (size_t)(b0 + 1) * nb;
                const float  *s2 = qsc + (size_t)(b0 + 2) * nb;
                const float  *s3 = qsc + (size_t)(b0 + 3) * nb;
                for (int r = rt; r < rt_end; r++) {
                    const int8_t *wr = W + (size_t)r * C;
                    const float wsc = m->sc[r];
                    __m256 a0 = _mm256_setzero_ps(), a1 = _mm256_setzero_ps();
                    __m256 a2 = _mm256_setzero_ps(), a3 = _mm256_setzero_ps();
                    for (int blk = 0; blk < nb; blk++) {
                        int off = blk << 5;
                        __m256i vw = _mm256_loadu_si256((const __m256i *)(wr + off));
                        __m256i aw = _mm256_sign_epi8(vw, vw);
                        a0 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw, vw, _mm256_loadu_si256((const __m256i *)(x0 + off)), ones16)), _mm256_set1_ps(s0[blk]), a0);
                        a1 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw, vw, _mm256_loadu_si256((const __m256i *)(x1 + off)), ones16)), _mm256_set1_ps(s1[blk]), a1);
                        a2 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw, vw, _mm256_loadu_si256((const __m256i *)(x2 + off)), ones16)), _mm256_set1_ps(s2[blk]), a2);
                        a3 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw, vw, _mm256_loadu_si256((const __m256i *)(x3 + off)), ones16)), _mm256_set1_ps(s3[blk]), a3);
                    }
                    Y[(size_t)(b0 + 0) * R + r] = hsum256_ps(a0) * wsc;
                    Y[(size_t)(b0 + 1) * R + r] = hsum256_ps(a1) * wsc;
                    Y[(size_t)(b0 + 2) * R + r] = hsum256_ps(a2) * wsc;
                    Y[(size_t)(b0 + 3) * R + r] = hsum256_ps(a3) * wsc;
                }
            } else {
                for (int r = rt; r < rt_end; r++) {
                    const int8_t *wr = W + (size_t)r * C;
                    const float wsc = m->sc[r];
                    for (int b = b0; b < B; b++) {
                        const int8_t *xb = qx + (size_t)b * C;
                        const float  *sb = qsc + (size_t)b * nb;
                        __m256 acc = _mm256_setzero_ps();
                        for (int blk = 0; blk < nb; blk++) {
                            int off = blk << 5;
                            __m256i vw = _mm256_loadu_si256((const __m256i *)(wr + off));
                            __m256i aw = _mm256_sign_epi8(vw, vw);
                            acc = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw, vw, _mm256_loadu_si256((const __m256i *)(xb + off)), ones16)), _mm256_set1_ps(sb[blk]), acc);
                        }
                        Y[(size_t)b * R + r] = hsum256_ps(acc) * wsc;
                    }
                }
            }
        }
    }
}

/* GEMV / GEMM Q4_0 bloc-32 (kind==2) : tuile L2 de 64 lignes, 4 tokens en registres YMM ! */
static void matmat_q4_range(const QMat *m, const int8_t *qx, const float *qsc, float *Y,
                            int B, int r0, int r1) {
    const int C  = m->C;
    const int nb = C >> 5;
    const int R  = m->R;
    const int row_bytes = C >> 1;
    const uint8_t *W = m->data;
    const __m256i ones16  = _mm256_set1_epi16(1);
    const __m256i mask0f  = _mm256_set1_epi8(0x0F);
    const __m256i offset8 = _mm256_set1_epi8(8);

    if (B == 1) {
        int r = r0;
        for (; r + 1 < r1; r += 2) {
            const uint8_t *w0 = W + (size_t)r * row_bytes;
            const uint8_t *w1 = W + (size_t)(r + 1) * row_bytes;
            const float   *ws0 = m->sc + (size_t)r * nb;
            const float   *ws1 = m->sc + (size_t)(r + 1) * nb;
            __m256 acc0 = _mm256_setzero_ps();
            __m256 acc1 = _mm256_setzero_ps();
            for (int blk = 0; blk < nb; blk++) {
                int off = blk << 5;
                int boff = blk << 4;
                __m256i vx = _mm256_loadu_si256((const __m256i *)(qx + off));
                float xsc = qsc[blk];

                __m128i p0 = _mm_loadu_si128((const __m128i *)(w0 + boff));
                __m256i vw0 = _mm256_sub_epi8(_mm256_and_si256(_mm256_inserti128_si256(_mm256_castsi128_si256(p0), _mm_srli_epi16(p0, 4), 1), mask0f), offset8);
                __m256i aw0 = _mm256_sign_epi8(vw0, vw0);
                acc0 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw0, vw0, vx, ones16)), _mm256_set1_ps(ws0[blk] * xsc), acc0);

                __m128i p1 = _mm_loadu_si128((const __m128i *)(w1 + boff));
                __m256i vw1 = _mm256_sub_epi8(_mm256_and_si256(_mm256_inserti128_si256(_mm256_castsi128_si256(p1), _mm_srli_epi16(p1, 4), 1), mask0f), offset8);
                __m256i aw1 = _mm256_sign_epi8(vw1, vw1);
                acc1 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw1, vw1, vx, ones16)), _mm256_set1_ps(ws1[blk] * xsc), acc1);
            }
            Y[r]     = hsum256_ps(acc0);
            Y[r + 1] = hsum256_ps(acc1);
        }
        for (; r < r1; r++) {
            const uint8_t *w0 = W + (size_t)r * row_bytes;
            const float   *ws0 = m->sc + (size_t)r * nb;
            __m256 acc0 = _mm256_setzero_ps();
            for (int blk = 0; blk < nb; blk++) {
                int off = blk << 5;
                __m256i vx = _mm256_loadu_si256((const __m256i *)(qx + off));
                __m128i p0 = _mm_loadu_si128((const __m128i *)(w0 + (blk << 4)));
                __m256i vw0 = _mm256_sub_epi8(_mm256_and_si256(_mm256_inserti128_si256(_mm256_castsi128_si256(p0), _mm_srli_epi16(p0, 4), 1), mask0f), offset8);
                __m256i aw0 = _mm256_sign_epi8(vw0, vw0);
                acc0 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw0, vw0, vx, ones16)), _mm256_set1_ps(ws0[blk] * qsc[blk]), acc0);
            }
            Y[r] = hsum256_ps(acc0);
        }
        return;
    }

    for (int rt = r0; rt < r1; rt += 64) {
        int rt_end = (rt + 64 < r1) ? (rt + 64) : r1;
        for (int b0 = 0; b0 < B; b0 += 4) {
            int bn = (b0 + 4 <= B) ? 4 : (B - b0);
            if (bn == 4) {
                const int8_t *x0 = qx + (size_t)(b0 + 0) * C;
                const int8_t *x1 = qx + (size_t)(b0 + 1) * C;
                const int8_t *x2 = qx + (size_t)(b0 + 2) * C;
                const int8_t *x3 = qx + (size_t)(b0 + 3) * C;
                const float  *s0 = qsc + (size_t)(b0 + 0) * nb;
                const float  *s1 = qsc + (size_t)(b0 + 1) * nb;
                const float  *s2 = qsc + (size_t)(b0 + 2) * nb;
                const float  *s3 = qsc + (size_t)(b0 + 3) * nb;
                for (int r = rt; r < rt_end; r++) {
                    const uint8_t *wr  = W + (size_t)r * row_bytes;
                    const float   *wsr = m->sc + (size_t)r * nb;
                    __m256 a0 = _mm256_setzero_ps(), a1 = _mm256_setzero_ps();
                    __m256 a2 = _mm256_setzero_ps(), a3 = _mm256_setzero_ps();
                    for (int blk = 0; blk < nb; blk++) {
                        int off = blk << 5;
                        __m128i p = _mm_loadu_si128((const __m128i *)(wr + (blk << 4)));
                        __m256i vw = _mm256_sub_epi8(_mm256_and_si256(_mm256_inserti128_si256(_mm256_castsi128_si256(p), _mm_srli_epi16(p, 4), 1), mask0f), offset8);
                        __m256i aw = _mm256_sign_epi8(vw, vw);
                        float ws = wsr[blk];
                        a0 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw, vw, _mm256_loadu_si256((const __m256i *)(x0 + off)), ones16)), _mm256_set1_ps(ws * s0[blk]), a0);
                        a1 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw, vw, _mm256_loadu_si256((const __m256i *)(x1 + off)), ones16)), _mm256_set1_ps(ws * s1[blk]), a1);
                        a2 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw, vw, _mm256_loadu_si256((const __m256i *)(x2 + off)), ones16)), _mm256_set1_ps(ws * s2[blk]), a2);
                        a3 = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw, vw, _mm256_loadu_si256((const __m256i *)(x3 + off)), ones16)), _mm256_set1_ps(ws * s3[blk]), a3);
                    }
                    Y[(size_t)(b0 + 0) * R + r] = hsum256_ps(a0);
                    Y[(size_t)(b0 + 1) * R + r] = hsum256_ps(a1);
                    Y[(size_t)(b0 + 2) * R + r] = hsum256_ps(a2);
                    Y[(size_t)(b0 + 3) * R + r] = hsum256_ps(a3);
                }
            } else {
                for (int r = rt; r < rt_end; r++) {
                    const uint8_t *wr  = W + (size_t)r * row_bytes;
                    const float   *wsr = m->sc + (size_t)r * nb;
                    for (int b = b0; b < B; b++) {
                        const int8_t *xb = qx + (size_t)b * C;
                        const float  *sb = qsc + (size_t)b * nb;
                        __m256 acc = _mm256_setzero_ps();
                        for (int blk = 0; blk < nb; blk++) {
                            int off = blk << 5;
                            __m128i p = _mm_loadu_si128((const __m128i *)(wr + (blk << 4)));
                            __m256i vw = _mm256_sub_epi8(_mm256_and_si256(_mm256_inserti128_si256(_mm256_castsi128_si256(p), _mm_srli_epi16(p, 4), 1), mask0f), offset8);
                            __m256i aw = _mm256_sign_epi8(vw, vw);
                            acc = _mm256_fmadd_ps(_mm256_cvtepi32_ps(dot32_i8_i8(aw, vw, _mm256_loadu_si256((const __m256i *)(xb + off)), ones16)), _mm256_set1_ps(wsr[blk] * sb[blk]), acc);
                        }
                        Y[(size_t)b * R + r] = hsum256_ps(acc);
                    }
                }
            }
        }
    }
}

static void matvec_f32_range(const float *W, const float *bias, const float *x, float *y, int C, int r0, int r1) {
    for (int r = r0; r < r1; r++) {
        float v = dot_f32_avx2(W + (size_t)r * C, x, C);
        if (bias) v += bias[r];
        y[r] = v;
    }
}

/* ---------------- Pool de threads avec Spin-Barrier ultra-rapide ---------------- */

static inline float sigmoidf_safe(float x);
static void layer_norm(float *out, const float *x, const float *w, const float *b, int n, float eps);
static void rwkv7_head_step_64(float *S, const float *r, const float *w, const float *k, const float *v, const float *kk, const float *a, float *o);

static void run_lora_single(const F32LoRA *lr, const float *x, float *mid, float *out, int act_kind) {
    const int R = lr->rank;
    const int D = lr->D;
    for (int r = 0; r < R; r++) {
        float v = dot_f32_avx2(lr->w0 + (size_t)r * D, x, D);
        if (act_kind == 1) v = tanhf(v);
        else if (act_kind == 2) v = sigmoidf_safe(v);
        mid[r] = v;
    }
    for (int d = 0; d < D; d++) {
        float v = dot_f32_avx2(lr->w2 + (size_t)d * R, mid, R);
        if (lr->b2) v += lr->b2[d];
        out[d] = v;
    }
}

static void run_job_slice(LaserRwkv7Ctx *c, int tid) {
    const int nt = c->n_threads;
    if (c->job_type == 0) {
        int R = c->job_mat->R;
        int chunk = (R + nt - 1) / nt;
        int r0 = tid * chunk, r1 = r0 + chunk;
        if (r1 > R) r1 = R;
        if (r0 < r1) {
            if (c->job_mat->kind == 1) matmat_q8_range(c->job_mat, c->job_qx, c->job_qsc, c->job_y, c->job_B, r0, r1);
            else                       matmat_q4_range(c->job_mat, c->job_qx, c->job_qsc, c->job_y, c->job_B, r0, r1);
        }
        return;
    }
    const int l = c->job_layer;
    const LayerW *lw = &c->layers[l];
    const int D = c->D;
    const int B = c->job_B;

    if (c->job_type == 1) {
        /* Prefill B > 1 : chaque thread traite ses tokens b -> 4 LoRAs en parallèle ! */
        float *mid = c->blora + (size_t)tid * c->max_r;
        for (int b = tid; b < B; b += nt) {
            float *w = c->bw + (size_t)b * D, *v = c->bv + (size_t)b * D;
            float *a = c->ba + (size_t)b * D, *g = c->bg + (size_t)b * D;
            float *tmp = c->btmp + (size_t)b * D;
            run_lora_single(&lw->w_lora, c->bxw + (size_t)b * D, mid, w, 1);
            for (int d = 0; d < D; d++) w[d] = RWKV7_DECAY_SCALE * sigmoidf_safe(w[d]);
            if (l > 0) {
                const float *vf = c->bv_first + (size_t)b * D;
                run_lora_single(&lw->v_lora, c->bxv + (size_t)b * D, mid, tmp, 0);
                for (int d = 0; d < D; d++) v[d] = v[d] + (vf[d] - v[d]) * sigmoidf_safe(tmp[d]);
            }
            run_lora_single(&lw->a_lora, c->bxa + (size_t)b * D, mid, a, 0);
            for (int d = 0; d < D; d++) a[d] = sigmoidf_safe(a[d]);
            run_lora_single(&lw->g_lora, c->bxg + (size_t)b * D, mid, g, 2);
        }
        return;
    }

    if (c->job_type == 2) {
        /* Decode B == 1 étape 1 : toutes les projections w0 (r_w + r_a + r_g + r_v) en parallèle ! */
        int rw = lw->w_lora.rank, ra = lw->a_lora.rank, rg = lw->g_lora.rank, rv = (l > 0) ? lw->v_lora.rank : 0;
        int tot = rw + ra + rg + rv;
        int chunk = (tot + nt - 1) / nt;
        int i0 = tid * chunk, i1 = i0 + chunk;
        if (i1 > tot) i1 = tot;
        float *mw = c->blora_mid;
        float *ma = c->blora_mid + c->max_r;
        float *mg = c->blora_mid + 2 * c->max_r;
        float *mv = c->blora_mid + 3 * c->max_r;
        for (int idx = i0; idx < i1; idx++) {
            if (idx < rw) {
                mw[idx] = tanhf(dot_f32_avx2(lw->w_lora.w0 + (size_t)idx * D, c->bxw, D));
            } else if (idx < rw + ra) {
                int j = idx - rw;
                ma[j] = dot_f32_avx2(lw->a_lora.w0 + (size_t)j * D, c->bxa, D);
            } else if (idx < rw + ra + rg) {
                int j = idx - rw - ra;
                mg[j] = sigmoidf_safe(dot_f32_avx2(lw->g_lora.w0 + (size_t)j * D, c->bxg, D));
            } else {
                int j = idx - rw - ra - rg;
                mv[j] = dot_f32_avx2(lw->v_lora.w0 + (size_t)j * D, c->bxv, D);
            }
        }
        return;
    }

    if (c->job_type == 3) {
        /* Decode B == 1 étape 2 : toutes les projections w2 (D=2560 canaux) réparties sur 8 cœurs ! */
        int chunk = (D + nt - 1) / nt;
        int d0 = tid * chunk, d1 = d0 + chunk;
        if (d1 > D) d1 = D;
        const float *mw = c->blora_mid;
        const float *ma = c->blora_mid + c->max_r;
        const float *mg = c->blora_mid + 2 * c->max_r;
        const float *mv = c->blora_mid + 3 * c->max_r;
        int rw = lw->w_lora.rank, ra = lw->a_lora.rank, rg = lw->g_lora.rank, rv = (l > 0) ? lw->v_lora.rank : 0;
        for (int d = d0; d < d1; d++) {
            float vw = dot_f32_avx2(lw->w_lora.w2 + (size_t)d * rw, mw, rw) + lw->w_lora.b2[d];
            c->bw[d] = RWKV7_DECAY_SCALE * sigmoidf_safe(vw);
            float va = dot_f32_avx2(lw->a_lora.w2 + (size_t)d * ra, ma, ra) + lw->a_lora.b2[d];
            c->ba[d] = sigmoidf_safe(va);
            c->bg[d] = dot_f32_avx2(lw->g_lora.w2 + (size_t)d * rg, mg, rg);
            if (l > 0) {
                float vv = dot_f32_avx2(lw->v_lora.w2 + (size_t)d * rv, mv, rv) + lw->v_lora.b2[d];
                c->bv[d] = c->bv[d] + (c->bv_first[d] - c->bv[d]) * sigmoidf_safe(vv);
            }
        }
        return;
    }

    if (c->job_type == 4) {
        /* 40 têtes RWKV-7 (kk + k_update + state_64x64 + GroupNorm + gate_corr) : 5 têtes / cœur ! */
        const int H = c->H, K = c->K;
        int chunk = (H + nt - 1) / nt;
        int h0 = tid * chunk, h1 = h0 + chunk;
        if (h1 > H) h1 = H;
        float *Sl = c->rec_state + (size_t)l * H * K * K;
        for (int h = h0; h < h1; h++) {
            int bh = h * K;
            float *Sh = Sl + (size_t)h * K * K;
            for (int b = 0; b < B; b++) {
                float *r  = c->br  + (size_t)b * D + bh;
                float *w  = c->bw  + (size_t)b * D + bh;
                float *k  = c->bk  + (size_t)b * D + bh;
                float *v  = c->bv  + (size_t)b * D + bh;
                float *a  = c->ba  + (size_t)b * D + bh;
                float *g  = c->bg  + (size_t)b * D + bh;
                float *kk = c->bkk + (size_t)b * D + bh;
                float *o  = c->bo  + (size_t)b * D + bh;

                float ss = 0.0f;
                for (int j = 0; j < K; j++) {
                    float vkk = k[j] * lw->k_k[bh + j];
                    kk[j] = vkk;
                    ss += vkk * vkk;
                }
                float inv = 1.0f / fmaxf(sqrtf(ss), 1e-12f);
                for (int j = 0; j < K; j++) {
                    kk[j] *= inv;
                    k[j] = k[j] * (1.0f + (a[j] - 1.0f) * lw->k_a[bh + j]);
                }
                rwkv7_head_step_64(Sh, r, w, k, v, kk, a, o);
                layer_norm(o, o, lw->g_norm_w + bh, lw->g_norm_b + bh, K, c->g_norm_eps);
                float corr = 0.0f;
                for (int j = 0; j < K; j++) corr += r[j] * k[j] * lw->r_k[bh + j];
                for (int j = 0; j < K; j++) o[j] = (o[j] + corr * v[j]) * g[j];
            }
        }
    }
}

static DWORD WINAPI worker_loop(LPVOID arg) {
    Worker *w = (Worker *)arg;
    LaserRwkv7Ctx *c = w->ctx;
    for (;;) {
        WaitForSingleObject(w->evStart, INFINITE);
        if (c->stop_flag) return 0;
        run_job_slice(c, w->tid);
        SetEvent(w->evDone);
    }
    return 0;
}

static void dispatch_parallel(LaserRwkv7Ctx *c, int job_type) {
    c->job_type = job_type;
    if (c->n_threads <= 1) {
        run_job_slice(c, 0);
        return;
    }
    for (int t = 1; t < c->n_threads; t++) SetEvent(c->workers[t].evStart);
    run_job_slice(c, 0);
    HANDLE dones[MAX_THREADS];
    for (int t = 1; t < c->n_threads; t++) dones[t - 1] = c->workers[t].evDone;
    WaitForMultipleObjects((DWORD)(c->n_threads - 1), dones, TRUE, INFINITE);
}

static void matmat_dispatch(LaserRwkv7Ctx *c, const QMat *m, const float *X, float *Y, int B) {
    quantize_activations_b32(X, B, m->C, c->qx_data, c->qx_sc);
    c->job_mat = m;
    c->job_qx  = c->qx_data;
    c->job_qsc = c->qx_sc;
    c->job_y   = Y;
    c->job_B   = B;
    if (c->n_threads <= 1 || m->R < 256) {
        c->job_type = 0;
        run_job_slice(c, 0);
        return;
    }
    dispatch_parallel(c, 0);
}

static inline double now_ms(void) {
    LARGE_INTEGER f, t;
    QueryPerformanceFrequency(&f);
    QueryPerformanceCounter(&t);
    return (double)t.QuadPart * 1000.0 / (double)f.QuadPart;
}

static inline float sigmoidf_safe(float x) {
    if (x >= 0.0f) {
        float z = expf(-x);
        return 1.0f / (1.0f + z);
    } else {
        float z = expf(x);
        return z / (1.0f + z);
    }
}

static void layer_norm(float *out, const float *x, const float *w, const float *b, int n, float eps) {
    __m256 vsum = _mm256_setzero_ps();
    int i = 0;
    for (; i + 8 <= n; i += 8) vsum = _mm256_add_ps(vsum, _mm256_loadu_ps(x + i));
    float mean = hsum256_ps(vsum);
    for (; i < n; i++) mean += x[i];
    mean /= (float)n;

    __m256 vmean = _mm256_set1_ps(mean);
    __m256 vvar = _mm256_setzero_ps();
    i = 0;
    for (; i + 8 <= n; i += 8) {
        __m256 d = _mm256_sub_ps(_mm256_loadu_ps(x + i), vmean);
        vvar = _mm256_fmadd_ps(d, d, vvar);
    }
    float var = hsum256_ps(vvar);
    for (; i < n; i++) {
        float d = x[i] - mean;
        var += d * d;
    }
    var /= (float)n;
    float inv = 1.0f / sqrtf(var + eps);

    __m256 vinv = _mm256_set1_ps(inv);
    i = 0;
    for (; i + 8 <= n; i += 8) {
        __m256 d = _mm256_sub_ps(_mm256_loadu_ps(x + i), vmean);
        _mm256_storeu_ps(out + i, _mm256_fmadd_ps(_mm256_mul_ps(d, vinv), _mm256_loadu_ps(w + i), _mm256_loadu_ps(b + i)));
    }
    for (; i < n; i++) out[i] = (x[i] - mean) * inv * w[i] + b[i];
}

static void group_norm_heads(float *o, const float *w, const float *b, int H, int K, float eps) {
    for (int h = 0; h < H; h++) {
        layer_norm(o + h * K, o + h * K, w + h * K, b + h * K, K, eps);
    }
}

static void run_lora(LaserRwkv7Ctx *c, const F32LoRA *lr, const float *x, float *mid, float *out, int act_kind) {
    (void)c;
    const int R = lr->rank;
    const int D = lr->D;
    for (int r = 0; r < R; r++) {
        float v = dot_f32_avx2(lr->w0 + (size_t)r * D, x, D);
        if (act_kind == 1) v = tanhf(v);
        else if (act_kind == 2) v = sigmoidf_safe(v);
        mid[r] = v;
    }
    for (int d = 0; d < D; d++) {
        float v = dot_f32_avx2(lr->w2 + (size_t)d * R, mid, R);
        if (lr->b2) v += lr->b2[d];
        out[d] = v;
    }
}

static void embed_row(const QMat *m, int row, float *out) {
    const int C = m->C;
    if (m->kind == 1) {
        const int8_t *q = (const int8_t *)m->data + (size_t)row * C;
        const float sc = m->sc[row];
        __m256 vsc = _mm256_set1_ps(sc);
        int i = 0;
        for (; i + 8 <= C; i += 8) {
            __m256 qf = _mm256_cvtepi32_ps(_mm256_cvtepi8_epi32(_mm_loadl_epi64((const __m128i *)(q + i))));
            _mm256_storeu_ps(out + i, _mm256_mul_ps(qf, vsc));
        }
        for (; i < C; i++) out[i] = (float)q[i] * sc;
    } else {
        const int nb = C >> 5;
        const uint8_t *w = m->data + (size_t)row * (C >> 1);
        const float *ws = m->sc + (size_t)row * nb;
        for (int blk = 0; blk < nb; blk++) {
            const uint8_t *p = w + (blk << 4);
            float s = ws[blk];
            float *dst = out + (blk << 5);
            for (int k = 0; k < 16; k++) {
                dst[k]      = (float)((int)(p[k] & 0x0F) - 8) * s;
                dst[k + 16] = (float)((int)(p[k] >> 4)   - 8) * s;
            }
        }
    }
}

static void rwkv7_head_step_64(
    float *S, const float *r, const float *w, const float *k,
    const float *v, const float *kk, const float *a, float *o
) {
    __m256 sa0 = _mm256_setzero_ps(), sa1 = _mm256_setzero_ps();
    __m256 sa2 = _mm256_setzero_ps(), sa3 = _mm256_setzero_ps();
    __m256 sa4 = _mm256_setzero_ps(), sa5 = _mm256_setzero_ps();
    __m256 sa6 = _mm256_setzero_ps(), sa7 = _mm256_setzero_ps();

    for (int i = 0; i < 64; i++) {
        __m256 ma = _mm256_set1_ps(-kk[i]);
        const float *Si = S + i * 64;
        sa0 = _mm256_fmadd_ps(ma, _mm256_loadu_ps(Si +  0), sa0);
        sa1 = _mm256_fmadd_ps(ma, _mm256_loadu_ps(Si +  8), sa1);
        sa2 = _mm256_fmadd_ps(ma, _mm256_loadu_ps(Si + 16), sa2);
        sa3 = _mm256_fmadd_ps(ma, _mm256_loadu_ps(Si + 24), sa3);
        sa4 = _mm256_fmadd_ps(ma, _mm256_loadu_ps(Si + 32), sa4);
        sa5 = _mm256_fmadd_ps(ma, _mm256_loadu_ps(Si + 40), sa5);
        sa6 = _mm256_fmadd_ps(ma, _mm256_loadu_ps(Si + 48), sa6);
        sa7 = _mm256_fmadd_ps(ma, _mm256_loadu_ps(Si + 56), sa7);
    }

    __m256 v0 = _mm256_loadu_ps(v +  0), v1 = _mm256_loadu_ps(v +  8);
    __m256 v2 = _mm256_loadu_ps(v + 16), v3 = _mm256_loadu_ps(v + 24);
    __m256 v4 = _mm256_loadu_ps(v + 32), v5 = _mm256_loadu_ps(v + 40);
    __m256 v6 = _mm256_loadu_ps(v + 48), v7 = _mm256_loadu_ps(v + 56);

    __m256 o0 = _mm256_setzero_ps(), o1 = _mm256_setzero_ps();
    __m256 o2 = _mm256_setzero_ps(), o3 = _mm256_setzero_ps();
    __m256 o4 = _mm256_setzero_ps(), o5 = _mm256_setzero_ps();
    __m256 o6 = _mm256_setzero_ps(), o7 = _mm256_setzero_ps();

    for (int i = 0; i < 64; i++) {
        __m256 vd = _mm256_set1_ps(expf(w[i]));
        __m256 vb = _mm256_set1_ps(kk[i] * a[i]);
        __m256 vk = _mm256_set1_ps(k[i]);
        __m256 vr = _mm256_set1_ps(r[i]);
        float *Si = S + i * 64;

        __m256 s0 = _mm256_fmadd_ps(vk, v0, _mm256_fmadd_ps(vb, sa0, _mm256_mul_ps(vd, _mm256_loadu_ps(Si +  0))));
        __m256 s1 = _mm256_fmadd_ps(vk, v1, _mm256_fmadd_ps(vb, sa1, _mm256_mul_ps(vd, _mm256_loadu_ps(Si +  8))));
        __m256 s2 = _mm256_fmadd_ps(vk, v2, _mm256_fmadd_ps(vb, sa2, _mm256_mul_ps(vd, _mm256_loadu_ps(Si + 16))));
        __m256 s3 = _mm256_fmadd_ps(vk, v3, _mm256_fmadd_ps(vb, sa3, _mm256_mul_ps(vd, _mm256_loadu_ps(Si + 24))));
        __m256 s4 = _mm256_fmadd_ps(vk, v4, _mm256_fmadd_ps(vb, sa4, _mm256_mul_ps(vd, _mm256_loadu_ps(Si + 32))));
        __m256 s5 = _mm256_fmadd_ps(vk, v5, _mm256_fmadd_ps(vb, sa5, _mm256_mul_ps(vd, _mm256_loadu_ps(Si + 40))));
        __m256 s6 = _mm256_fmadd_ps(vk, v6, _mm256_fmadd_ps(vb, sa6, _mm256_mul_ps(vd, _mm256_loadu_ps(Si + 48))));
        __m256 s7 = _mm256_fmadd_ps(vk, v7, _mm256_fmadd_ps(vb, sa7, _mm256_mul_ps(vd, _mm256_loadu_ps(Si + 56))));

        _mm256_storeu_ps(Si +  0, s0); _mm256_storeu_ps(Si +  8, s1);
        _mm256_storeu_ps(Si + 16, s2); _mm256_storeu_ps(Si + 24, s3);
        _mm256_storeu_ps(Si + 32, s4); _mm256_storeu_ps(Si + 40, s5);
        _mm256_storeu_ps(Si + 48, s6); _mm256_storeu_ps(Si + 56, s7);

        o0 = _mm256_fmadd_ps(vr, s0, o0); o1 = _mm256_fmadd_ps(vr, s1, o1);
        o2 = _mm256_fmadd_ps(vr, s2, o2); o3 = _mm256_fmadd_ps(vr, s3, o3);
        o4 = _mm256_fmadd_ps(vr, s4, o4); o5 = _mm256_fmadd_ps(vr, s5, o5);
        o6 = _mm256_fmadd_ps(vr, s6, o6); o7 = _mm256_fmadd_ps(vr, s7, o7);
    }

    _mm256_storeu_ps(o +  0, o0); _mm256_storeu_ps(o +  8, o1);
    _mm256_storeu_ps(o + 16, o2); _mm256_storeu_ps(o + 24, o3);
    _mm256_storeu_ps(o + 32, o4); _mm256_storeu_ps(o + 40, o5);
    _mm256_storeu_ps(o + 48, o6); _mm256_storeu_ps(o + 56, o7);
}

/* ---------------- Forward unifié pour B tokens (1 <= B <= BATCH_MAX) ---------------- */
static const float *forward_chunk(LaserRwkv7Ctx *c, const int *tokens, int B, int compute_last_logits) {
    const int D = c->D;
    const int I = c->I;
    const int H = c->H;
    const int K = c->K;
    double tp0 = now_ms();
    double t_rkv = 0.0, t_lora_rec = 0.0, t_o = 0.0, t_ffn = 0.0, t_lm = 0.0;

    for (int b = 0; b < B; b++) {
        embed_row(&c->embeddings, tokens[b], c->bx + (size_t)b * D);
    }

    for (int l = 0; l < c->L; l++) {
        const LayerW *lw = &c->layers[l];
        if (l == 0) {
            for (int b = 0; b < B; b++) {
                float *xb = c->bx + (size_t)b * D;
                layer_norm(xb, xb, lw->pre_norm_w, lw->pre_norm_b, D, c->norm_eps);
            }
        }

        /* ---- 1) Time-Mix (RWKV-7 O(1)) ---- */
        float *cs = c->conv_state + (size_t)l * D;
        for (int b = 0; b < B; b++) {
            float *xb  = c->bx  + (size_t)b * D;
            float *xnb = c->bxn + (size_t)b * D;
            layer_norm(xnb, xb, lw->attn_norm_w, lw->attn_norm_b, D, c->norm_eps);
            const float *prev = (b == 0) ? cs : (c->bxn + (size_t)(b - 1) * D);
            float *xr = c->bxr + (size_t)b * D, *xw = c->bxw + (size_t)b * D;
            float *xk = c->bxk + (size_t)b * D, *xv = c->bxv + (size_t)b * D;
            float *xa = c->bxa + (size_t)b * D, *xg = c->bxg + (size_t)b * D;
            for (int d = 0; d < D; d++) {
                float cur = xnb[d];
                float dl  = prev[d] - cur;
                xr[d] = cur + dl * lw->x_r[d];
                xw[d] = cur + dl * lw->x_w[d];
                xk[d] = cur + dl * lw->x_k[d];
                xv[d] = cur + dl * lw->x_v[d];
                xa[d] = cur + dl * lw->x_a[d];
                xg[d] = cur + dl * lw->x_g[d];
            }
        }
        memcpy(cs, c->bxn + (size_t)(B - 1) * D, (size_t)D * sizeof(float));

        /* Projections batchées : lit chaque matrice W UNE SEULE FOIS pour les B tokens ! */
        double ta = now_ms();
        matmat_dispatch(c, &lw->r_proj, c->bxr, c->br, B);
        matmat_dispatch(c, &lw->k_proj, c->bxk, c->bk, B);
        matmat_dispatch(c, &lw->v_proj, c->bxv, c->bv, B);
        double tb = now_ms();
        t_rkv += (tb - ta);

        if (l == 0) {
            memcpy(c->bv_first, c->bv, (size_t)B * D * sizeof(float));
        }

        /* 4 LoRAs + 40 têtes RWKV-7 100 % PARALLÈLES sur tous les cœurs CPU ! */
        c->job_layer = l;
        c->job_B = B;
        if (B > 1) {
            dispatch_parallel(c, 1); /* LoRAs par token b */
        } else {
            dispatch_parallel(c, 2); /* LoRA w0 (576 lignes) */
            dispatch_parallel(c, 3); /* LoRA w2 (2560 canaux) */
        }
        dispatch_parallel(c, 4); /* 40 têtes RWKV-7 + GroupNorm + Gate corr (5 têtes / cœur !) */

        double tc = now_ms();
        t_lora_rec += (tc - tb);
        matmat_dispatch(c, &lw->o_proj, c->bo, c->btmp, B);
        for (size_t n = 0; n < (size_t)B * D; n++) c->bx[n] += c->btmp[n];
        double td = now_ms();
        t_o += (td - tc);

        /* ---- 2) Channel-Mix (FFN sqReLU batché) ---- */
        float *fs = c->ffn_state + (size_t)l * D;
        for (int b = 0; b < B; b++) {
            float *xb  = c->bx  + (size_t)b * D;
            float *xnb = c->bxn + (size_t)b * D;
            layer_norm(xnb, xb, lw->ffn_norm_w, lw->ffn_norm_b, D, c->norm_eps);
            const float *prev = (b == 0) ? fs : (c->bxn + (size_t)(b - 1) * D);
            float *xk = c->bxk + (size_t)b * D;
            for (int d = 0; d < D; d++) {
                float cur = xnb[d];
                xk[d] = cur + (prev[d] - cur) * lw->ffn_x_k[d];
            }
        }
        memcpy(fs, c->bxn + (size_t)(B - 1) * D, (size_t)D * sizeof(float));

        matmat_dispatch(c, &lw->ffn_key, c->bxk, c->bff, B);
        size_t total_ff = (size_t)B * I;
        for (size_t i = 0; i < total_ff; i++) {
            float v_i = c->bff[i];
            c->bff[i] = (v_i > 0.0f) ? (v_i * v_i) : 0.0f;
        }
        matmat_dispatch(c, &lw->ffn_value, c->bff, c->btmp, B);
        for (size_t n = 0; n < (size_t)B * D; n++) c->bx[n] += c->btmp[n];
        t_ffn += (now_ms() - td);
    }

    if (compute_last_logits) {
        double tlm0 = now_ms();
        float *xlast = c->bx + (size_t)(B - 1) * D;
        layer_norm(c->bxn, xlast, c->final_norm_w, c->final_norm_b, D, c->norm_eps);
        matmat_dispatch(c, &c->lm_head, c->bxn, c->logits, 1);
        t_lm = now_ms() - tlm0;
    }

    c->prof_ms[0] = t_rkv;
    c->prof_ms[1] = t_lora_rec;
    c->prof_ms[2] = t_o;
    c->prof_ms[3] = t_ffn;
    c->prof_ms[4] = t_lm;
    c->prof_ms[5] = now_ms() - tp0;
    return compute_last_logits ? c->logits : NULL;
}

LASER_API const double *rwkv7_laser_profile(LaserRwkv7Ctx *c) {
    return c ? c->prof_ms : NULL;
}

/* ---------------- API DLL EXPORTÉE ---------------- */

LASER_API LaserRwkv7Ctx *rwkv7_laser_open(const char *path, int n_threads) {
    HANDLE hFile = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hFile == INVALID_HANDLE_VALUE) return NULL;

    LARGE_INTEGER fsz;
    if (!GetFileSizeEx(hFile, &fsz) || fsz.QuadPart < 64) { CloseHandle(hFile); return NULL; }
    HANDLE hMap = CreateFileMappingA(hFile, NULL, PAGE_READONLY, 0, 0, NULL);
    if (!hMap) { CloseHandle(hFile); return NULL; }
    const uint8_t *base = (const uint8_t *)MapViewOfFile(hMap, FILE_MAP_READ, 0, 0, 0);
    if (!base) { CloseHandle(hMap); CloseHandle(hFile); return NULL; }

    if (memcmp(base, "ALIXRW7\x01", 8) != 0) {
        UnmapViewOfFile(base); CloseHandle(hMap); CloseHandle(hFile); return NULL;
    }
    uint64_t hlen = 0;
    memcpy(&hlen, base + 8, 8);
    if (16 + hlen >= (uint64_t)fsz.QuadPart) {
        UnmapViewOfFile(base); CloseHandle(hMap); CloseHandle(hFile); return NULL;
    }

    char *hdr = (char *)malloc((size_t)hlen + 1);
    if (!hdr) { UnmapViewOfFile(base); CloseHandle(hMap); CloseHandle(hFile); return NULL; }
    memcpy(hdr, base + 16, (size_t)hlen);
    hdr[hlen] = '\0';

    size_t data_off = (size_t)((16 + hlen + 63) & ~((uint64_t)63));
    const uint8_t *data_base = base + data_off;

    LaserRwkv7Ctx *c = (LaserRwkv7Ctx *)calloc(1, sizeof(LaserRwkv7Ctx));
    c->hFile = hFile; c->hMap = hMap; c->base = base; c->file_size = (size_t)fsz.QuadPart;

    c->vocab_size = 65536; parse_int_after(hdr, "\"vocab_size\":", &c->vocab_size);
    c->D = 2560;           parse_int_after(hdr, "\"hidden_size\":", &c->D);
    c->I = 10240;          parse_int_after(hdr, "\"intermediate_size\":", &c->I);
    c->L = 32;             parse_int_after(hdr, "\"num_hidden_layers\":", &c->L);
    c->H = 40;             parse_int_after(hdr, "\"num_heads\":", &c->H);
    c->K = 64;             parse_int_after(hdr, "\"head_dim\":", &c->K);
    c->r_w = 96;           parse_int_after(hdr, "\"decay_low_rank_dim\":", &c->r_w);
    c->r_a = 96;           parse_int_after(hdr, "\"a_low_rank_dim\":", &c->r_a);
    c->r_v = 64;           parse_int_after(hdr, "\"v_low_rank_dim\":", &c->r_v);
    c->r_g = 320;          parse_int_after(hdr, "\"gate_low_rank_dim\":", &c->r_g);
    c->norm_eps = 1e-5f;
    c->g_norm_eps = (float)c->K * c->norm_eps;

    int ok = 1;
    ok &= load_q_tensor(hdr, data_base, "model.embeddings.weight", c->vocab_size, c->D, &c->embeddings);
    ok &= load_q_tensor(hdr, data_base, "lm_head.weight", c->vocab_size, c->D, &c->lm_head);
    c->final_norm_w = load_f32_tensor(hdr, data_base, "model.norm.weight");
    c->final_norm_b = load_f32_tensor(hdr, data_base, "model.norm.bias");
    if (!c->final_norm_w || !c->final_norm_b) ok = 0;

    c->layers = (LayerW *)calloc((size_t)c->L, sizeof(LayerW));
    char key[160];
    for (int l = 0; l < c->L && ok; l++) {
        LayerW *lw = &c->layers[l];
        if (l == 0) {
            lw->pre_norm_w = load_f32_tensor(hdr, data_base, "model.layers.0.pre_norm.weight");
            lw->pre_norm_b = load_f32_tensor(hdr, data_base, "model.layers.0.pre_norm.bias");
            if (!lw->pre_norm_w || !lw->pre_norm_b) ok = 0;
        }
        snprintf(key, sizeof(key), "model.layers.%d.attn_norm.weight", l); lw->attn_norm_w = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn_norm.bias",   l); lw->attn_norm_b = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.x_r", l); lw->x_r = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.x_w", l); lw->x_w = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.x_k", l); lw->x_k = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.x_v", l); lw->x_v = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.x_a", l); lw->x_a = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.x_g", l); lw->x_g = load_f32_tensor(hdr, data_base, key);

        snprintf(key, sizeof(key), "model.layers.%d.attn.r_proj.weight", l); ok &= load_q_tensor(hdr, data_base, key, c->D, c->D, &lw->r_proj);
        snprintf(key, sizeof(key), "model.layers.%d.attn.k_proj.weight", l); ok &= load_q_tensor(hdr, data_base, key, c->D, c->D, &lw->k_proj);
        snprintf(key, sizeof(key), "model.layers.%d.attn.v_proj.weight", l); ok &= load_q_tensor(hdr, data_base, key, c->D, c->D, &lw->v_proj);
        snprintf(key, sizeof(key), "model.layers.%d.attn.o_proj.weight", l); ok &= load_q_tensor(hdr, data_base, key, c->D, c->D, &lw->o_proj);

        lw->w_lora.rank = c->r_w; lw->w_lora.D = c->D;
        snprintf(key, sizeof(key), "model.layers.%d.attn.w_lora.lora.0.weight", l); lw->w_lora.w0 = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.w_lora.lora.2.weight", l); lw->w_lora.w2 = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.w_lora.lora.2.bias",   l); lw->w_lora.b2 = load_f32_tensor(hdr, data_base, key);

        lw->a_lora.rank = c->r_a; lw->a_lora.D = c->D;
        snprintf(key, sizeof(key), "model.layers.%d.attn.a_lora.lora.0.weight", l); lw->a_lora.w0 = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.a_lora.lora.2.weight", l); lw->a_lora.w2 = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.a_lora.lora.2.bias",   l); lw->a_lora.b2 = load_f32_tensor(hdr, data_base, key);

        lw->g_lora.rank = c->r_g; lw->g_lora.D = c->D;
        snprintf(key, sizeof(key), "model.layers.%d.attn.g_lora.lora.0.weight", l); lw->g_lora.w0 = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.g_lora.lora.2.weight", l); lw->g_lora.w2 = load_f32_tensor(hdr, data_base, key);
        lw->g_lora.b2 = NULL;

        if (l > 0) {
            lw->has_v_lora = 1;
            lw->v_lora.rank = c->r_v; lw->v_lora.D = c->D;
            snprintf(key, sizeof(key), "model.layers.%d.attn.v_lora.lora.0.weight", l); lw->v_lora.w0 = load_f32_tensor(hdr, data_base, key);
            snprintf(key, sizeof(key), "model.layers.%d.attn.v_lora.lora.2.weight", l); lw->v_lora.w2 = load_f32_tensor(hdr, data_base, key);
            snprintf(key, sizeof(key), "model.layers.%d.attn.v_lora.lora.2.bias",   l); lw->v_lora.b2 = load_f32_tensor(hdr, data_base, key);
            if (!lw->v_lora.w0 || !lw->v_lora.w2 || !lw->v_lora.b2) ok = 0;
        }

        snprintf(key, sizeof(key), "model.layers.%d.attn.k_k", l); lw->k_k = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.k_a", l); lw->k_a = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.r_k", l); lw->r_k = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.g_norm.weight", l); lw->g_norm_w = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.attn.g_norm.bias",   l); lw->g_norm_b = load_f32_tensor(hdr, data_base, key);

        snprintf(key, sizeof(key), "model.layers.%d.ffn_norm.weight", l); lw->ffn_norm_w = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.ffn_norm.bias",   l); lw->ffn_norm_b = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.ffn.x_k",         l); lw->ffn_x_k    = load_f32_tensor(hdr, data_base, key);
        snprintf(key, sizeof(key), "model.layers.%d.ffn.key.weight",   l); ok &= load_q_tensor(hdr, data_base, key, c->I, c->D, &lw->ffn_key);
        snprintf(key, sizeof(key), "model.layers.%d.ffn.value.weight", l); ok &= load_q_tensor(hdr, data_base, key, c->D, c->I, &lw->ffn_value);

        if (!lw->attn_norm_w || !lw->attn_norm_b || !lw->x_r || !lw->x_w || !lw->x_k || !lw->x_v || !lw->x_a || !lw->x_g ||
            !lw->w_lora.w0 || !lw->w_lora.w2 || !lw->w_lora.b2 ||
            !lw->a_lora.w0 || !lw->a_lora.w2 || !lw->a_lora.b2 ||
            !lw->g_lora.w0 || !lw->g_lora.w2 ||
            !lw->k_k || !lw->k_a || !lw->r_k || !lw->g_norm_w || !lw->g_norm_b ||
            !lw->ffn_norm_w || !lw->ffn_norm_b || !lw->ffn_x_k) {
            ok = 0;
        }
    }
    free(hdr);

    if (!ok || c->K != 64 || (c->D % 32) != 0 || (c->I % 32) != 0) {
        free(c->layers);
        UnmapViewOfFile(base); CloseHandle(hMap); CloseHandle(hFile);
        free(c);
        return NULL;
    }

    c->conv_state = (float *)calloc((size_t)c->L * c->D, sizeof(float));
    c->ffn_state  = (float *)calloc((size_t)c->L * c->D, sizeof(float));
    c->rec_state  = (float *)calloc((size_t)c->L * c->H * c->K * c->K, sizeof(float));

    int max_r = c->r_g;
    if (c->r_w > max_r) max_r = c->r_w;
    if (c->r_a > max_r) max_r = c->r_a;
    if (c->r_v > max_r) max_r = c->r_v;

    size_t bd = (size_t)BATCH_MAX * c->D;
    size_t bi = (size_t)BATCH_MAX * c->I;
    c->bx       = (float *)calloc(bd, sizeof(float));
    c->bxn      = (float *)calloc(bd, sizeof(float));
    c->bv_first = (float *)calloc(bd, sizeof(float));
    c->bxr      = (float *)calloc(bd, sizeof(float));
    c->bxw      = (float *)calloc(bd, sizeof(float));
    c->bxk      = (float *)calloc(bd, sizeof(float));
    c->bxv      = (float *)calloc(bd, sizeof(float));
    c->bxa      = (float *)calloc(bd, sizeof(float));
    c->bxg      = (float *)calloc(bd, sizeof(float));
    c->br       = (float *)calloc(bd, sizeof(float));
    c->bw       = (float *)calloc(bd, sizeof(float));
    c->bk       = (float *)calloc(bd, sizeof(float));
    c->bv       = (float *)calloc(bd, sizeof(float));
    c->ba       = (float *)calloc(bd, sizeof(float));
    c->bg       = (float *)calloc(bd, sizeof(float));
    c->bkk      = (float *)calloc(bd, sizeof(float));
    c->bo       = (float *)calloc(bd, sizeof(float));
    c->btmp     = (float *)calloc(bd, sizeof(float));
    c->max_r    = max_r;
    c->blora    = (float *)calloc((size_t)MAX_THREADS * max_r, sizeof(float));
    c->blora_mid= (float *)calloc((size_t)4 * max_r, sizeof(float));
    c->bff      = (float *)calloc(bi, sizeof(float));
    c->logits   = (float *)calloc((size_t)c->vocab_size, sizeof(float));
    c->qx_data  = (int8_t *)calloc(bi, sizeof(int8_t));
    c->qx_sc    = (float *)calloc(bi >> 5, sizeof(float));

    if (n_threads <= 0) {
        SYSTEM_INFO si;
        GetSystemInfo(&si);
        n_threads = (int)si.dwNumberOfProcessors;
    }
    if (n_threads > MAX_THREADS) n_threads = MAX_THREADS;
    if (n_threads < 1) n_threads = 1;
    c->n_threads = n_threads;
    for (int t = 1; t < c->n_threads; t++) {
        c->workers[t].ctx = c;
        c->workers[t].tid = t;
        c->workers[t].evStart = CreateEventA(NULL, FALSE, FALSE, NULL);
        c->workers[t].evDone  = CreateEventA(NULL, FALSE, FALSE, NULL);
        c->workers[t].hThread = CreateThread(NULL, 0, worker_loop, &c->workers[t], 0, NULL);
    }
    return c;
}

LASER_API void rwkv7_laser_reset(LaserRwkv7Ctx *c) {
    if (!c) return;
    memset(c->conv_state, 0, (size_t)c->L * c->D * sizeof(float));
    memset(c->ffn_state,  0, (size_t)c->L * c->D * sizeof(float));
    memset(c->rec_state,  0, (size_t)c->L * c->H * c->K * c->K * sizeof(float));
}

LASER_API int rwkv7_laser_vocab_size(LaserRwkv7Ctx *c) {
    return c ? c->vocab_size : 0;
}

LASER_API size_t rwkv7_laser_state_bytes(LaserRwkv7Ctx *c) {
    if (!c) return 0;
    size_t n_conv = (size_t)c->L * c->D;
    size_t n_rec  = (size_t)c->L * c->H * c->K * c->K;
    return (2 * n_conv + n_rec) * sizeof(float);
}

LASER_API int rwkv7_laser_save_state(LaserRwkv7Ctx *c, uint8_t *dst) {
    if (!c || !dst) return 0;
    size_t b_conv = (size_t)c->L * c->D * sizeof(float);
    size_t b_rec  = (size_t)c->L * c->H * c->K * c->K * sizeof(float);
    memcpy(dst, c->conv_state, b_conv);
    memcpy(dst + b_conv, c->ffn_state, b_conv);
    memcpy(dst + 2 * b_conv, c->rec_state, b_rec);
    return 1;
}

LASER_API int rwkv7_laser_load_state(LaserRwkv7Ctx *c, const uint8_t *src) {
    if (!c || !src) return 0;
    size_t b_conv = (size_t)c->L * c->D * sizeof(float);
    size_t b_rec  = (size_t)c->L * c->H * c->K * c->K * sizeof(float);
    memcpy(c->conv_state, src, b_conv);
    memcpy(c->ffn_state,  src + b_conv, b_conv);
    memcpy(c->rec_state,  src + 2 * b_conv, b_rec);
    return 1;
}

LASER_API const float *rwkv7_laser_forward(LaserRwkv7Ctx *c, int token_id, int compute_logits) {
    if (!c || token_id < 0 || token_id >= c->vocab_size) return NULL;
    return forward_chunk(c, &token_id, 1, compute_logits);
}

/* Prefill ultra-rapide par paquets de BATCH_MAX (16) tokens : lit chaque poids 1 fois / 16 tokens ! */
LASER_API const float *rwkv7_laser_prefill(LaserRwkv7Ctx *c, const int *tokens, int n_tokens, int compute_last_logits) {
    if (!c || !tokens || n_tokens <= 0) return NULL;
    const float *out = NULL;
    int pos = 0;
    while (pos < n_tokens) {
        int B = n_tokens - pos;
        if (B > BATCH_MAX) B = BATCH_MAX;
        int is_last = (pos + B == n_tokens) ? compute_last_logits : 0;
        out = forward_chunk(c, tokens + pos, B, is_last);
        pos += B;
    }
    return out;
}

LASER_API void rwkv7_laser_close(LaserRwkv7Ctx *c) {
    if (!c) return;
    InterlockedExchange(&c->stop_flag, 1);
    for (int t = 1; t < c->n_threads; t++) {
        SetEvent(c->workers[t].evStart);
        WaitForSingleObject(c->workers[t].hThread, INFINITE);
        CloseHandle(c->workers[t].hThread);
        CloseHandle(c->workers[t].evStart);
        CloseHandle(c->workers[t].evDone);
    }
    free(c->layers);
    free(c->conv_state); free(c->ffn_state); free(c->rec_state);
    free(c->bx); free(c->bxn); free(c->bv_first);
    free(c->bxr); free(c->bxw); free(c->bxk); free(c->bxv); free(c->bxa); free(c->bxg);
    free(c->br); free(c->bw); free(c->bk); free(c->bv); free(c->ba); free(c->bg);
    free(c->bkk); free(c->bo); free(c->btmp); free(c->blora); free(c->blora_mid); free(c->bff); free(c->logits);
    free(c->qx_data); free(c->qx_sc);
    UnmapViewOfFile(c->base);
    CloseHandle(c->hMap);
    CloseHandle(c->hFile);
    free(c);
}
