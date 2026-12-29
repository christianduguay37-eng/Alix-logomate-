/*
 * Alix-Logomate — Moteur Natif Laser RWKV-7 G1 2.9B (C99 + AVX2/FMA + ThreadPool Windows + mmap)
 * 100 % 0-Transformer · 0 attention QKV · 0 KV-cache · 0 llama.cpp · 0 PyTorch · État O(1) constant (~21 Mo)
 *
 * Format binaire souverain `ALIXRW7\x01` (`alix_rwkv7_2.9b_q8.laser`, 64-byte aligned, mmap instantané).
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
#define RWKV7_DECAY_SCALE (-0.6065306597126334f)

typedef struct {
    const float  *sc;   /* [R] */
    const int8_t *q8;   /* [R * C] */
    int R;
    int C;
} Q8Mat;

typedef struct {
    const float *w0;    /* [rank * D] */
    const float *w2;    /* [D * rank] */
    const float *b2;    /* [D] ou NULL */
    int rank;
    int D;
} F32LoRA;

typedef struct {
    /* pre_norm (uniquement couche 0) */
    const float *pre_norm_w, *pre_norm_b;

    /* attn_norm */
    const float *attn_norm_w, *attn_norm_b;

    /* token shift mixing */
    const float *x_r, *x_w, *x_k, *x_v, *x_a, *x_g;

    /* projections Q8 */
    Q8Mat r_proj, k_proj, v_proj, o_proj;

    /* LoRAs FP32 */
    F32LoRA w_lora, a_lora, g_lora;
    int has_v_lora;
    F32LoRA v_lora;

    /* vecteurs RWKV-7 */
    const float *k_k, *k_a, *r_k;
    const float *g_norm_w, *g_norm_b;

    /* FFN */
    const float *ffn_norm_w, *ffn_norm_b;
    const float *ffn_x_k;
    Q8Mat ffn_key, ffn_value;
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
    /* Mapping mmap */
    HANDLE hFile;
    HANDLE hMap;
    const uint8_t *base;
    size_t file_size;

    /* Hyperparamètres */
    int vocab_size;
    int D;          /* 2560 */
    int I;          /* 10240 */
    int L;          /* 32 */
    int H;          /* 40 */
    int K;          /* 64 */
    int r_w, r_a, r_v, r_g;
    float norm_eps;
    float g_norm_eps;

    /* Poids globaux */
    Q8Mat embeddings;
    Q8Mat lm_head;
    const float *final_norm_w, *final_norm_b;
    LayerW *layers;

    /* État récurrent O(1) constant (indépendant de la longueur de séquence!) */
    float *conv_state;  /* [L * D] */
    float *ffn_state;   /* [L * D] */
    float *rec_state;   /* [L * H * K * K] = 20.97 Mo */

    /* Buffers scratch (zéro malloc en inférence) */
    float *x, *xn, *delta, *v_first;
    float *xr, *xw, *xk, *xv, *xa, *xg;
    float *r, *w, *k, *v, *a, *g, *kk, *o, *tmp_d;
    float *lora_buf;    /* [max(r_w, r_a, r_v, r_g)] */
    float *ff_buf;      /* [I] */
    float *logits;      /* [vocab_size] */

    /* Thread pool */
    int n_threads;
    Worker workers[MAX_THREADS];
    volatile int stop_flag;
    int job_kind; /* 0 = Q8 matvec */
    const Q8Mat *job_mat;
    const float *job_x;
    float *job_y;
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

static int find_tensor(const char *hdr, const uint8_t *data_base, const char *tname,
                       int *is_q8, uint64_t *off, uint64_t *sc_off) {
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

    *is_q8 = (strstr(obj, "\"dtype\":\"q8\"") != NULL) ? 1 : 0;
    if (!parse_u64_after(obj, "\"offset\":", off)) return 0;
    *sc_off = 0;
    if (*is_q8) {
        if (!parse_u64_after(obj, "\"scale_offset\":", sc_off)) return 0;
    }
    (void)data_base;
    return 1;
}

static const float *load_f32_tensor(const char *hdr, const uint8_t *data_base, const char *tname) {
    int is_q8 = 0;
    uint64_t off = 0, sc_off = 0;
    if (!find_tensor(hdr, data_base, tname, &is_q8, &off, &sc_off) || is_q8) {
        return NULL;
    }
    return (const float *)(data_base + off);
}

static int load_q8_tensor(const char *hdr, const uint8_t *data_base, const char *tname, int R, int C, Q8Mat *out) {
    int is_q8 = 0;
    uint64_t off = 0, sc_off = 0;
    if (!find_tensor(hdr, data_base, tname, &is_q8, &off, &sc_off) || !is_q8) {
        return 0;
    }
    out->R = R;
    out->C = C;
    out->sc = (const float *)(data_base + sc_off);
    out->q8 = (const int8_t *)(data_base + off);
    return 1;
}

/* ---------------- Primitives Math AVX2 + FMA ---------------- */

static inline float hsum256_ps(__m256 v) {
    __m128 lo = _mm256_castps256_ps128(v);
    __m128 hi = _mm256_extractf128_ps(v, 1);
    __m128 s4 = _mm_add_ps(lo, hi);
    s4 = _mm_hadd_ps(s4, s4);
    s4 = _mm_hadd_ps(s4, s4);
    return _mm_cvtss_f32(s4);
}

static inline float dot_q8_f32_avx2(const int8_t *q, const float *x, int n) {
    __m256 acc0 = _mm256_setzero_ps();
    __m256 acc1 = _mm256_setzero_ps();
    __m256 acc2 = _mm256_setzero_ps();
    __m256 acc3 = _mm256_setzero_ps();
    int i = 0;
    for (; i + 32 <= n; i += 32) {
        __m256 qf0 = _mm256_cvtepi32_ps(_mm256_cvtepi8_epi32(_mm_loadl_epi64((const __m128i *)(q + i))));
        acc0 = _mm256_fmadd_ps(qf0, _mm256_loadu_ps(x + i), acc0);

        __m256 qf1 = _mm256_cvtepi32_ps(_mm256_cvtepi8_epi32(_mm_loadl_epi64((const __m128i *)(q + i + 8))));
        acc1 = _mm256_fmadd_ps(qf1, _mm256_loadu_ps(x + i + 8), acc1);

        __m256 qf2 = _mm256_cvtepi32_ps(_mm256_cvtepi8_epi32(_mm_loadl_epi64((const __m128i *)(q + i + 16))));
        acc2 = _mm256_fmadd_ps(qf2, _mm256_loadu_ps(x + i + 16), acc2);

        __m256 qf3 = _mm256_cvtepi32_ps(_mm256_cvtepi8_epi32(_mm_loadl_epi64((const __m128i *)(q + i + 24))));
        acc3 = _mm256_fmadd_ps(qf3, _mm256_loadu_ps(x + i + 24), acc3);
    }
    for (; i + 8 <= n; i += 8) {
        __m256 qf = _mm256_cvtepi32_ps(_mm256_cvtepi8_epi32(_mm_loadl_epi64((const __m128i *)(q + i))));
        acc0 = _mm256_fmadd_ps(qf, _mm256_loadu_ps(x + i), acc0);
    }
    acc0 = _mm256_add_ps(_mm256_add_ps(acc0, acc1), _mm256_add_ps(acc2, acc3));
    float sum = hsum256_ps(acc0);
    for (; i < n; i++) sum += (float)q[i] * x[i];
    return sum;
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

static void matvec_q8_range(const Q8Mat *m, const float *x, float *y, int r0, int r1) {
    const int C = m->C;
    for (int r = r0; r < r1; r++) {
        y[r] = dot_q8_f32_avx2(m->q8 + (size_t)r * C, x, C) * m->sc[r];
    }
}

static DWORD WINAPI worker_loop(LPVOID arg) {
    Worker *w = (Worker *)arg;
    LaserRwkv7Ctx *c = w->ctx;
    for (;;) {
        WaitForSingleObject(w->evStart, INFINITE);
        if (c->stop_flag) break;
        int R = c->job_mat->R;
        int chunk = (R + c->n_threads - 1) / c->n_threads;
        int r0 = w->tid * chunk;
        int r1 = r0 + chunk;
        if (r1 > R) r1 = R;
        if (r0 < r1) {
            matvec_q8_range(c->job_mat, c->job_x, c->job_y, r0, r1);
        }
        SetEvent(w->evDone);
    }
    return 0;
}

static void matvec_q8(LaserRwkv7Ctx *c, const Q8Mat *m, const float *x, float *y) {
    if (c->n_threads <= 1 || m->R < 256) {
        matvec_q8_range(m, x, y, 0, m->R);
        return;
    }
    c->job_mat = m;
    c->job_x = x;
    c->job_y = y;
    for (int t = 1; t < c->n_threads; t++) {
        SetEvent(c->workers[t].evStart);
    }
    int chunk = (m->R + c->n_threads - 1) / c->n_threads;
    int r1 = chunk < m->R ? chunk : m->R;
    matvec_q8_range(m, x, y, 0, r1);

    HANDLE dones[MAX_THREADS];
    for (int t = 1; t < c->n_threads; t++) dones[t - 1] = c->workers[t].evDone;
    WaitForMultipleObjects((DWORD)(c->n_threads - 1), dones, TRUE, INFINITE);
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

/* LayerNorm exact (mean + variance + affine) */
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
        __m256 vw = _mm256_loadu_ps(w + i);
        __m256 vb = _mm256_loadu_ps(b + i);
        _mm256_storeu_ps(out + i, _mm256_fmadd_ps(_mm256_mul_ps(d, vinv), vw, vb));
    }
    for (; i < n; i++) {
        out[i] = (x[i] - mean) * inv * w[i] + b[i];
    }
}

/* GroupNorm exact par tête (H=40 groupes de taille K=64, eps=6.4e-4) */
static void group_norm_heads(float *o, const float *w, const float *b, int H, int K, float eps) {
    for (int h = 0; h < H; h++) {
        float *oh = o + h * K;
        const float *wh = w + h * K;
        const float *bh = b + h * K;
        layer_norm(oh, oh, wh, bh, K, eps);
    }
}

/* F32 LoRA : act_kind = 0 (Identity), 1 (tanh), 2 (sigmoid) */
static void run_lora(const F32LoRA *lr, const float *x, float *mid, float *out, int act_kind) {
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

static void embed_row_q8(const Q8Mat *m, int row, float *out) {
    const int C = m->C;
    const int8_t *q = m->q8 + (size_t)row * C;
    const float sc = m->sc[row];
    __m256 vsc = _mm256_set1_ps(sc);
    int i = 0;
    for (; i + 8 <= C; i += 8) {
        __m256 qf = _mm256_cvtepi32_ps(_mm256_cvtepi8_epi32(_mm_loadl_epi64((const __m128i *)(q + i))));
        _mm256_storeu_ps(out + i, _mm256_mul_ps(qf, vsc));
    }
    for (; i < C; i++) out[i] = (float)q[i] * sc;
}

/* ---------------- Cycle RWKV-7 sur 1 tête (K=64, V=64) en AVX2 pur ---------------- */
static void rwkv7_head_step_64(
    float *S,           /* [64 * 64] row-major S[i*64 + j] */
    const float *r,     /* [64] */
    const float *w,     /* [64] log-decay */
    const float *k,     /* [64] */
    const float *v,     /* [64] */
    const float *kk,    /* [64] L2-normalized k*k_k */
    const float *a,     /* [64] */
    float *o            /* [64] output */
) {
    /* 1) sa[j] = sum_i (-kk[i]) * S[i, j] (64 floats = 8 registres AVX2!) */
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

    /* 2) Charger v[0..63] et accumuler o[0..63] en registres AVX2 */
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

/* ---------------- API DLL EXPORTÉE ---------------- */

LASER_API LaserRwkv7Ctx *rwkv7_laser_open(const char *path, int n_threads) {
    HANDLE hFile = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hFile == INVALID_HANDLE_VALUE) return NULL;

    LARGE_INTEGER fsz;
    if (!GetFileSizeEx(hFile, &fsz) || fsz.QuadPart < 64) {
        CloseHandle(hFile);
        return NULL;
    }
    HANDLE hMap = CreateFileMappingA(hFile, NULL, PAGE_READONLY, 0, 0, NULL);
    if (!hMap) {
        CloseHandle(hFile);
        return NULL;
    }
    const uint8_t *base = (const uint8_t *)MapViewOfFile(hMap, FILE_MAP_READ, 0, 0, 0);
    if (!base) {
        CloseHandle(hMap);
        CloseHandle(hFile);
        return NULL;
    }

    if (memcmp(base, "ALIXRW7\x01", 8) != 0) {
        UnmapViewOfFile(base); CloseHandle(hMap); CloseHandle(hFile);
        return NULL;
    }
    uint64_t hlen = 0;
    memcpy(&hlen, base + 8, 8);
    if (16 + hlen >= (uint64_t)fsz.QuadPart) {
        UnmapViewOfFile(base); CloseHandle(hMap); CloseHandle(hFile);
        return NULL;
    }

    char *hdr = (char *)malloc((size_t)hlen + 1);
    if (!hdr) {
        UnmapViewOfFile(base); CloseHandle(hMap); CloseHandle(hFile);
        return NULL;
    }
    memcpy(hdr, base + 16, (size_t)hlen);
    hdr[hlen] = '\0';

    size_t data_off = (size_t)((16 + hlen + 63) & ~((uint64_t)63));
    const uint8_t *data_base = base + data_off;

    LaserRwkv7Ctx *c = (LaserRwkv7Ctx *)calloc(1, sizeof(LaserRwkv7Ctx));
    c->hFile = hFile;
    c->hMap = hMap;
    c->base = base;
    c->file_size = (size_t)fsz.QuadPart;

    /* Hyperparamètres */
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
    ok &= load_q8_tensor(hdr, data_base, "model.embeddings.weight", c->vocab_size, c->D, &c->embeddings);
    ok &= load_q8_tensor(hdr, data_base, "lm_head.weight", c->vocab_size, c->D, &c->lm_head);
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

        snprintf(key, sizeof(key), "model.layers.%d.attn.r_proj.weight", l); ok &= load_q8_tensor(hdr, data_base, key, c->D, c->D, &lw->r_proj);
        snprintf(key, sizeof(key), "model.layers.%d.attn.k_proj.weight", l); ok &= load_q8_tensor(hdr, data_base, key, c->D, c->D, &lw->k_proj);
        snprintf(key, sizeof(key), "model.layers.%d.attn.v_proj.weight", l); ok &= load_q8_tensor(hdr, data_base, key, c->D, c->D, &lw->v_proj);
        snprintf(key, sizeof(key), "model.layers.%d.attn.o_proj.weight", l); ok &= load_q8_tensor(hdr, data_base, key, c->D, c->D, &lw->o_proj);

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
        snprintf(key, sizeof(key), "model.layers.%d.ffn.key.weight",   l); ok &= load_q8_tensor(hdr, data_base, key, c->I, c->D, &lw->ffn_key);
        snprintf(key, sizeof(key), "model.layers.%d.ffn.value.weight", l); ok &= load_q8_tensor(hdr, data_base, key, c->D, c->I, &lw->ffn_value);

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

    if (!ok || c->K != 64) {
        free(c->layers);
        UnmapViewOfFile(base); CloseHandle(hMap); CloseHandle(hFile);
        free(c);
        return NULL;
    }

    /* États O(1) */
    c->conv_state = (float *)calloc((size_t)c->L * c->D, sizeof(float));
    c->ffn_state  = (float *)calloc((size_t)c->L * c->D, sizeof(float));
    c->rec_state  = (float *)calloc((size_t)c->L * c->H * c->K * c->K, sizeof(float));

    /* Scratch */
    int max_r = c->r_g;
    if (c->r_w > max_r) max_r = c->r_w;
    if (c->r_a > max_r) max_r = c->r_a;
    if (c->r_v > max_r) max_r = c->r_v;
    c->x        = (float *)calloc((size_t)c->D, sizeof(float));
    c->xn       = (float *)calloc((size_t)c->D, sizeof(float));
    c->delta    = (float *)calloc((size_t)c->D, sizeof(float));
    c->v_first  = (float *)calloc((size_t)c->D, sizeof(float));
    c->xr       = (float *)calloc((size_t)c->D, sizeof(float));
    c->xw       = (float *)calloc((size_t)c->D, sizeof(float));
    c->xk       = (float *)calloc((size_t)c->D, sizeof(float));
    c->xv       = (float *)calloc((size_t)c->D, sizeof(float));
    c->xa       = (float *)calloc((size_t)c->D, sizeof(float));
    c->xg       = (float *)calloc((size_t)c->D, sizeof(float));
    c->r        = (float *)calloc((size_t)c->D, sizeof(float));
    c->w        = (float *)calloc((size_t)c->D, sizeof(float));
    c->k        = (float *)calloc((size_t)c->D, sizeof(float));
    c->v        = (float *)calloc((size_t)c->D, sizeof(float));
    c->a        = (float *)calloc((size_t)c->D, sizeof(float));
    c->g        = (float *)calloc((size_t)c->D, sizeof(float));
    c->kk       = (float *)calloc((size_t)c->D, sizeof(float));
    c->o        = (float *)calloc((size_t)c->D, sizeof(float));
    c->tmp_d    = (float *)calloc((size_t)c->D, sizeof(float));
    c->lora_buf = (float *)calloc((size_t)max_r, sizeof(float));
    c->ff_buf   = (float *)calloc((size_t)c->I, sizeof(float));
    c->logits   = (float *)calloc((size_t)c->vocab_size, sizeof(float));

    /* Thread pool */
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
    const int D = c->D;
    const int I = c->I;
    const int H = c->H;
    const int K = c->K;

    embed_row_q8(&c->embeddings, token_id, c->x);

    for (int l = 0; l < c->L; l++) {
        const LayerW *lw = &c->layers[l];
        if (l == 0) {
            layer_norm(c->x, c->x, lw->pre_norm_w, lw->pre_norm_b, D, c->norm_eps);
        }

        /* ---- 1) Time-Mix (RWKV-7 Attention sans QKV) ---- */
        layer_norm(c->xn, c->x, lw->attn_norm_w, lw->attn_norm_b, D, c->norm_eps);

        float *cs = c->conv_state + (size_t)l * D;
        for (int d = 0; d < D; d++) {
            float xn_d = c->xn[d];
            float dl = cs[d] - xn_d;
            cs[d] = xn_d;
            c->xr[d] = xn_d + dl * lw->x_r[d];
            c->xw[d] = xn_d + dl * lw->x_w[d];
            c->xk[d] = xn_d + dl * lw->x_k[d];
            c->xv[d] = xn_d + dl * lw->x_v[d];
            c->xa[d] = xn_d + dl * lw->x_a[d];
            c->xg[d] = xn_d + dl * lw->x_g[d];
        }

        matvec_q8(c, &lw->r_proj, c->xr, c->r);
        matvec_q8(c, &lw->k_proj, c->xk, c->k);
        matvec_q8(c, &lw->v_proj, c->xv, c->v);

        /* w = -exp(-0.5) * sigmoid(w_lora(xw)) */
        run_lora(&lw->w_lora, c->xw, c->lora_buf, c->w, 1 /* tanh */);
        for (int d = 0; d < D; d++) {
            c->w[d] = RWKV7_DECAY_SCALE * sigmoidf_safe(c->w[d]);
        }

        /* v_first & v_lora */
        if (l == 0) {
            memcpy(c->v_first, c->v, (size_t)D * sizeof(float));
        } else {
            run_lora(&lw->v_lora, c->xv, c->lora_buf, c->tmp_d, 0 /* identity */);
            for (int d = 0; d < D; d++) {
                float vg = sigmoidf_safe(c->tmp_d[d]);
                c->v[d] = c->v[d] + (c->v_first[d] - c->v[d]) * vg;
            }
        }

        /* a = sigmoid(a_lora(xa)) */
        run_lora(&lw->a_lora, c->xa, c->lora_buf, c->a, 0 /* identity */);
        for (int d = 0; d < D; d++) c->a[d] = sigmoidf_safe(c->a[d]);

        /* g = g_lora(xg) */
        run_lora(&lw->g_lora, c->xg, c->lora_buf, c->g, 2 /* sigmoid */);

        /* kk = L2_norm_per_head(k * k_k) et k = k * (1 + (a - 1) * k_a) */
        for (int h = 0; h < H; h++) {
            float ss = 0.0f;
            int base_h = h * K;
            for (int j = 0; j < K; j++) {
                float vkk = c->k[base_h + j] * lw->k_k[base_h + j];
                c->kk[base_h + j] = vkk;
                ss += vkk * vkk;
            }
            float inv = 1.0f / fmaxf(sqrtf(ss), 1e-12f);
            for (int j = 0; j < K; j++) {
                c->kk[base_h + j] *= inv;
                int idx = base_h + j;
                c->k[idx] = c->k[idx] * (1.0f + (c->a[idx] - 1.0f) * lw->k_a[idx]);
            }
        }

        /* Récurrence d'état 2D O(1) par tête (H=40, K=64) */
        float *Sl = c->rec_state + (size_t)l * H * K * K;
        for (int h = 0; h < H; h++) {
            int bh = h * K;
            rwkv7_head_step_64(
                Sl + (size_t)h * K * K,
                c->r + bh, c->w + bh, c->k + bh, c->v + bh, c->kk + bh, c->a + bh,
                c->o + bh
            );
        }

        /* GroupNorm(H=40, eps=64*1e-5) */
        group_norm_heads(c->o, lw->g_norm_w, lw->g_norm_b, H, K, c->g_norm_eps);

        /* Gate output correction: o = (o + sum(r * k * r_k) * v) * g */
        for (int h = 0; h < H; h++) {
            int bh = h * K;
            float corr = 0.0f;
            for (int j = 0; j < K; j++) {
                corr += c->r[bh + j] * c->k[bh + j] * lw->r_k[bh + j];
            }
            for (int j = 0; j < K; j++) {
                c->o[bh + j] = (c->o[bh + j] + corr * c->v[bh + j]) * c->g[bh + j];
            }
        }

        matvec_q8(c, &lw->o_proj, c->o, c->tmp_d);
        for (int d = 0; d < D; d++) c->x[d] += c->tmp_d[d];

        /* ---- 2) Channel-Mix (FFN sqReLU) ---- */
        layer_norm(c->xn, c->x, lw->ffn_norm_w, lw->ffn_norm_b, D, c->norm_eps);

        float *fs = c->ffn_state + (size_t)l * D;
        for (int d = 0; d < D; d++) {
            float xn_d = c->xn[d];
            float dl = fs[d] - xn_d;
            fs[d] = xn_d;
            c->xk[d] = xn_d + dl * lw->ffn_x_k[d];
        }

        matvec_q8(c, &lw->ffn_key, c->xk, c->ff_buf);
        for (int i = 0; i < I; i++) {
            float v_i = c->ff_buf[i];
            c->ff_buf[i] = (v_i > 0.0f) ? (v_i * v_i) : 0.0f;
        }
        matvec_q8(c, &lw->ffn_value, c->ff_buf, c->tmp_d);
        for (int d = 0; d < D; d++) c->x[d] += c->tmp_d[d];
    }

    if (!compute_logits) return NULL;

    layer_norm(c->xn, c->x, c->final_norm_w, c->final_norm_b, D, c->norm_eps);
    matvec_q8(c, &c->lm_head, c->xn, c->logits);
    return c->logits;
}

LASER_API void rwkv7_laser_close(LaserRwkv7Ctx *c) {
    if (!c) return;
    c->stop_flag = 1;
    for (int t = 1; t < c->n_threads; t++) {
        SetEvent(c->workers[t].evStart);
        WaitForSingleObject(c->workers[t].hThread, INFINITE);
        CloseHandle(c->workers[t].hThread);
        CloseHandle(c->workers[t].evStart);
        CloseHandle(c->workers[t].evDone);
    }
    free(c->layers);
    free(c->conv_state); free(c->ffn_state); free(c->rec_state);
    free(c->x); free(c->xn); free(c->delta); free(c->v_first);
    free(c->xr); free(c->xw); free(c->xk); free(c->xv); free(c->xa); free(c->xg);
    free(c->r); free(c->w); free(c->k); free(c->v); free(c->a); free(c->g);
    free(c->kk); free(c->o); free(c->tmp_d);
    free(c->lora_buf); free(c->ff_buf); free(c->logits);
    UnmapViewOfFile(c->base);
    CloseHandle(c->hMap);
    CloseHandle(c->hFile);
    free(c);
}
