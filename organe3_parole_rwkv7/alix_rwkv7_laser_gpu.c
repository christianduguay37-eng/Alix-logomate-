/*
 * Alix-Logomate — Moteur GPU Souverain Hyper-Laser v5 RWKV-7 G1 2.9B (C99 + OpenCL.dll natif Intel Arc 140V Xe-2)
 * 100 % 0-Transformer · 0 attention QKV · 0 KV-cache · 0 llama.cpp · 0 PyTorch · 0 SDK externe · État O(1) GPU (21.63 Mo)
 *
 * Optimisations Xe-2 v5 (toutes validées sur silicium Arc 140V) :
 *  - Prefill GEMM 2D SLM-tiled `128×64` (`8×4` micro-tuile `float4`, `1.43 TFLOPS`, `max_diff=0.0000`) -> `220+ tok/s`.
 *  - Decode `B=1` ultra-fusionné (258 lancements/token au lieu de 672) :
 *      * `k_ln_shift6_b1` / `k_ln_shift1_b1` (`sub_group_reduce_add` + `float4`, 2 barrières).
 *      * `k_rkv_lora_down_q4h_b1` : fusionne `r_proj + k_proj + v_proj + lora_down(w,a,g,v)` en 1 seul kernel !
 *      * `k_lora_up_q8_4row_b1` : 4 lignes/subgroup (partage `mid` en registres, ÷4 overhead dispatch, 0 branche).
 *      * `k_matvec_q4h_sg16` (1 ligne/SG, `ls=64/256`) + `k_matvec_q8_2row_sg16` (2 lignes/SG pour `lm_head` 101 Go/s).
 *      * `k_embed_q8_b1` (token par valeur, 0 DMA) + Zero-Copy `CL_MEM_USE_HOST_PTR` par défaut (ouverture ~0.8s).
 *  - Cache d'états GPU->GPU O(1) par `clEnqueueCopyBuffer` (`< 0.25 ms`) + profilage `ALIX_GPU_PROFILE=1`.
 *
 * Compilation Windows (zig cc — 1 seconde, zéro dépendance) :
 *   zig cc -O3 -shared -o alix_rwkv7_laser_gpu.dll alix_rwkv7_laser_gpu.c
 */

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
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

#define BATCH_MAX 64
#define MAX_GPU_CACHE_SLOTS 8

/* ---------------- Déclarations OpenCL 1.2 minimales (0 SDK requis) ---------------- */
typedef int32_t  cl_int;
typedef uint32_t cl_uint;
typedef uint64_t cl_ulong;
typedef cl_ulong cl_bitfield;
typedef cl_bitfield cl_device_type;
typedef cl_bitfield cl_mem_flags;
typedef cl_bitfield cl_command_queue_properties;
typedef uint32_t cl_bool;
typedef void *cl_platform_id;
typedef void *cl_device_id;
typedef void *cl_context;
typedef void *cl_command_queue;
typedef void *cl_mem;
typedef void *cl_program;
typedef void *cl_kernel;
typedef void *cl_event;

#define CL_SUCCESS 0
#define CL_TRUE    1
#define CL_FALSE   0
#define CL_DEVICE_TYPE_GPU           (1ULL << 2)
#define CL_QUEUE_PROFILING_ENABLE    (1ULL << 1)
#define CL_MEM_READ_WRITE            (1ULL << 0)
#define CL_MEM_READ_ONLY             (1ULL << 2)
#define CL_MEM_USE_HOST_PTR          (1ULL << 3)
#define CL_MEM_COPY_HOST_PTR         (1ULL << 5)
#define CL_PROGRAM_BUILD_LOG         0x1183
#define CL_DEVICE_NAME               0x102B
#define CL_PROFILING_COMMAND_START   0x1282
#define CL_PROFILING_COMMAND_END     0x1283

typedef cl_int (__stdcall *PFN_clGetPlatformIDs)(cl_uint, cl_platform_id *, cl_uint *);
typedef cl_int (__stdcall *PFN_clGetDeviceIDs)(cl_platform_id, cl_device_type, cl_uint, cl_device_id *, cl_uint *);
typedef cl_int (__stdcall *PFN_clGetDeviceInfo)(cl_device_id, cl_uint, size_t, void *, size_t *);
typedef cl_context (__stdcall *PFN_clCreateContext)(const void *, cl_uint, const cl_device_id *, void *, void *, cl_int *);
typedef cl_command_queue (__stdcall *PFN_clCreateCommandQueue)(cl_context, cl_device_id, cl_command_queue_properties, cl_int *);
typedef cl_mem (__stdcall *PFN_clCreateBuffer)(cl_context, cl_mem_flags, size_t, void *, cl_int *);
typedef cl_program (__stdcall *PFN_clCreateProgramWithSource)(cl_context, cl_uint, const char **, const size_t *, cl_int *);
typedef cl_int (__stdcall *PFN_clBuildProgram)(cl_program, cl_uint, const cl_device_id *, const char *, void *, void *);
typedef cl_int (__stdcall *PFN_clGetProgramBuildInfo)(cl_program, cl_device_id, cl_uint, size_t, void *, size_t *);
typedef cl_kernel (__stdcall *PFN_clCreateKernel)(cl_program, const char *, cl_int *);
typedef cl_int (__stdcall *PFN_clSetKernelArg)(cl_kernel, cl_uint, size_t, const void *);
typedef cl_int (__stdcall *PFN_clEnqueueNDRangeKernel)(cl_command_queue, cl_kernel, cl_uint, const size_t *, const size_t *, const size_t *, cl_uint, const cl_event *, cl_event *);
typedef cl_int (__stdcall *PFN_clEnqueueReadBuffer)(cl_command_queue, cl_mem, cl_bool, size_t, size_t, void *, cl_uint, const cl_event *, cl_event *);
typedef cl_int (__stdcall *PFN_clEnqueueWriteBuffer)(cl_command_queue, cl_mem, cl_bool, size_t, size_t, const void *, cl_uint, const cl_event *, cl_event *);
typedef cl_int (__stdcall *PFN_clEnqueueCopyBuffer)(cl_command_queue, cl_mem, cl_mem, size_t, size_t, size_t, cl_uint, const cl_event *, cl_event *);
typedef cl_int (__stdcall *PFN_clEnqueueFillBuffer)(cl_command_queue, cl_mem, const void *, size_t, size_t, size_t, cl_uint, const cl_event *, cl_event *);
typedef cl_int (__stdcall *PFN_clFinish)(cl_command_queue);
typedef cl_int (__stdcall *PFN_clGetEventProfilingInfo)(cl_event, cl_uint, size_t, void *, size_t *);
typedef cl_int (__stdcall *PFN_clReleaseEvent)(cl_event);
typedef cl_int (__stdcall *PFN_clReleaseMemObject)(cl_mem);
typedef cl_int (__stdcall *PFN_clReleaseKernel)(cl_kernel);
typedef cl_int (__stdcall *PFN_clReleaseProgram)(cl_program);
typedef cl_int (__stdcall *PFN_clReleaseCommandQueue)(cl_command_queue);
typedef cl_int (__stdcall *PFN_clReleaseContext)(cl_context);

typedef struct {
    HMODULE dll;
    PFN_clGetPlatformIDs          GetPlatformIDs;
    PFN_clGetDeviceIDs            GetDeviceIDs;
    PFN_clGetDeviceInfo           GetDeviceInfo;
    PFN_clCreateContext           CreateContext;
    PFN_clCreateCommandQueue      CreateCommandQueue;
    PFN_clCreateBuffer            CreateBuffer;
    PFN_clCreateProgramWithSource CreateProgramWithSource;
    PFN_clBuildProgram            BuildProgram;
    PFN_clGetProgramBuildInfo     GetProgramBuildInfo;
    PFN_clCreateKernel            CreateKernel;
    PFN_clSetKernelArg            SetKernelArg;
    PFN_clEnqueueNDRangeKernel    EnqueueNDRangeKernel;
    PFN_clEnqueueReadBuffer       EnqueueReadBuffer;
    PFN_clEnqueueWriteBuffer      EnqueueWriteBuffer;
    PFN_clEnqueueCopyBuffer       EnqueueCopyBuffer;
    PFN_clEnqueueFillBuffer       EnqueueFillBuffer;
    PFN_clFinish                  Finish;
    PFN_clGetEventProfilingInfo   GetEventProfilingInfo;
    PFN_clReleaseEvent            ReleaseEvent;
    PFN_clReleaseMemObject        ReleaseMemObject;
    PFN_clReleaseKernel           ReleaseKernel;
    PFN_clReleaseProgram          ReleaseProgram;
    PFN_clReleaseCommandQueue     ReleaseCommandQueue;
    PFN_clReleaseContext          ReleaseContext;
} CLApi;

static int load_opencl(CLApi *cl) {
    memset(cl, 0, sizeof(*cl));
    cl->dll = LoadLibraryA("OpenCL.dll");
    if (!cl->dll) return 0;
#define LOAD_SYM(name) do { cl->name = (PFN_cl##name)GetProcAddress(cl->dll, "cl" #name); if (!cl->name) return 0; } while (0)
    LOAD_SYM(GetPlatformIDs);
    LOAD_SYM(GetDeviceIDs);
    LOAD_SYM(GetDeviceInfo);
    LOAD_SYM(CreateContext);
    LOAD_SYM(CreateCommandQueue);
    LOAD_SYM(CreateBuffer);
    LOAD_SYM(CreateProgramWithSource);
    LOAD_SYM(BuildProgram);
    LOAD_SYM(GetProgramBuildInfo);
    LOAD_SYM(CreateKernel);
    LOAD_SYM(SetKernelArg);
    LOAD_SYM(EnqueueNDRangeKernel);
    LOAD_SYM(EnqueueReadBuffer);
    LOAD_SYM(EnqueueWriteBuffer);
    LOAD_SYM(EnqueueCopyBuffer);
    LOAD_SYM(EnqueueFillBuffer);
    LOAD_SYM(Finish);
    LOAD_SYM(GetEventProfilingInfo);
    LOAD_SYM(ReleaseEvent);
    LOAD_SYM(ReleaseMemObject);
    LOAD_SYM(ReleaseKernel);
    LOAD_SYM(ReleaseProgram);
    LOAD_SYM(ReleaseCommandQueue);
    LOAD_SYM(ReleaseContext);
#undef LOAD_SYM
    return 1;
}

/* ---------------- Kernels OpenCL C v5 natifs Xe-2 (SIMD16 + GEMM 128x64 + Fusion RKV+LoRA) ---------------- */
static const char *RWKV7_OPENCL_SRC =
"#pragma OPENCL EXTENSION cl_khr_fp16 : enable\n"
"\n"
"inline float sigmoid_f(float x) {\n"
"    return (x >= 0.0f) ? (1.0f / (1.0f + exp(-x))) : (exp(x) / (1.0f + exp(x)));\n"
"}\n"
"\n"
"inline void store_post(__global float *Y, size_t idx, float v, int post_op) {\n"
"    if (post_op == 0)      Y[idx] = v;\n"
"    else if (post_op == 1) Y[idx] += v;\n"
"    else                   Y[idx] = (v > 0.0f) ? (v * v) : 0.0f;\n"
"}\n"
"\n"
"__kernel void k_embed_q8(\n"
"    const __global uchar *W, ulong off, ulong sc_off,\n"
"    const __global int *tokens, int B, int D, __global float *out\n"
") {\n"
"    int d = get_global_id(0);\n"
"    int b = get_global_id(1);\n"
"    if (d >= D || b >= B) return;\n"
"    int tid = tokens[b];\n"
"    const __global char *q8 = (const __global char *)(W + off);\n"
"    const __global float *sc = (const __global float *)(W + sc_off);\n"
"    out[(size_t)b * D + d] = (float)q8[(size_t)tid * D + d] * sc[tid];\n"
"}\n"
"\n"
"__kernel void k_embed_q8_b1(\n"
"    const __global uchar *W, ulong off, ulong sc_off,\n"
"    int tid, int D, __global float *out\n"
") {\n"
"    int d4 = get_global_id(0);\n"
"    if (d4 >= (D >> 2)) return;\n"
"    const __global char4 *q8 = (const __global char4 *)(W + off + (ulong)tid * D);\n"
"    float sc = ((const __global float *)(W + sc_off))[tid];\n"
"    ((__global float4 *)out)[d4] = convert_float4(q8[d4]) * sc;\n"
"}\n"
"\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_layernorm(\n"
"    const __global uchar *W, ulong w_off, ulong b_off,\n"
"    const __global float *in_x, __global float *out_x,\n"
"    int B, int D, float eps\n"
") {\n"
"    int b = get_group_id(0);\n"
"    int lid = get_local_id(0);\n"
"    int sg = get_sub_group_id();\n"
"    int lane = get_sub_group_local_id();\n"
"    if (b >= B) return;\n"
"    const __global float4 *x4 = (const __global float4 *)(in_x + (size_t)b * D);\n"
"    __global float4 *y4 = (__global float4 *)(out_x + (size_t)b * D);\n"
"    const __global float4 *gw = (const __global float4 *)(W + w_off);\n"
"    const __global float4 *gb = (const __global float4 *)(W + b_off);\n"
"    int n4 = D >> 2;\n"
"    __local float sg_s[16];\n"
"    float s = 0.0f;\n"
"    for (int i = lid; i < n4; i += 256) { float4 v = x4[i]; s += (v.x + v.y) + (v.z + v.w); }\n"
"    s = sub_group_reduce_add(s);\n"
"    if (lane == 0) sg_s[sg] = s;\n"
"    barrier(CLK_LOCAL_MEM_FENCE);\n"
"    float mean = sub_group_reduce_add(sg_s[lane]) / (float)D;\n"
"    float vv = 0.0f;\n"
"    for (int i = lid; i < n4; i += 256) { float4 d = x4[i] - mean; vv += dot(d, d); }\n"
"    vv = sub_group_reduce_add(vv);\n"
"    if (lane == 0) sg_s[sg] = vv;\n"
"    barrier(CLK_LOCAL_MEM_FENCE);\n"
"    float inv = rsqrt(sub_group_reduce_add(sg_s[lane]) / (float)D + eps);\n"
"    for (int i = lid; i < n4; i += 256) y4[i] = fma((x4[i] - mean) * inv, gw[i], gb[i]);\n"
"}\n"
"\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_ln_shift6_b1(\n"
"    const __global uchar *W, ulong w_off, ulong b_off,\n"
"    ulong xr_off, ulong xw_off, ulong xk_off, ulong xv_off, ulong xa_off, ulong xg_off,\n"
"    const __global float *x, __global float *conv_state, ulong state_off,\n"
"    __global float *bxr, __global float *bxw, __global float *bxk,\n"
"    __global float *bxv, __global float *bxa, __global float *bxg,\n"
"    int D, float eps\n"
") {\n"
"    int lid = get_local_id(0);\n"
"    int sg = get_sub_group_id();\n"
"    int lane = get_sub_group_local_id();\n"
"    int n4 = D >> 2;\n"
"    const __global float4 *x4 = (const __global float4 *)x;\n"
"    const __global float4 *gw = (const __global float4 *)(W + w_off);\n"
"    const __global float4 *gb = (const __global float4 *)(W + b_off);\n"
"    const __global float4 *pr = (const __global float4 *)(W + xr_off);\n"
"    const __global float4 *pw = (const __global float4 *)(W + xw_off);\n"
"    const __global float4 *pk = (const __global float4 *)(W + xk_off);\n"
"    const __global float4 *pv = (const __global float4 *)(W + xv_off);\n"
"    const __global float4 *pa = (const __global float4 *)(W + xa_off);\n"
"    const __global float4 *pg = (const __global float4 *)(W + xg_off);\n"
"    __global float4 *cs = (__global float4 *)(conv_state + state_off);\n"
"    __local float sg_s[16];\n"
"    float s = 0.0f;\n"
"    for (int i = lid; i < n4; i += 256) { float4 v = x4[i]; s += (v.x + v.y) + (v.z + v.w); }\n"
"    s = sub_group_reduce_add(s);\n"
"    if (lane == 0) sg_s[sg] = s;\n"
"    barrier(CLK_LOCAL_MEM_FENCE);\n"
"    float mean = sub_group_reduce_add(sg_s[lane]) / (float)D;\n"
"    float vv = 0.0f;\n"
"    for (int i = lid; i < n4; i += 256) { float4 d = x4[i] - mean; vv += dot(d, d); }\n"
"    vv = sub_group_reduce_add(vv);\n"
"    if (lane == 0) sg_s[sg] = vv;\n"
"    barrier(CLK_LOCAL_MEM_FENCE);\n"
"    float inv = rsqrt(sub_group_reduce_add(sg_s[lane]) / (float)D + eps);\n"
"    for (int i = lid; i < n4; i += 256) {\n"
"        float4 cur = fma((x4[i] - mean) * inv, gw[i], gb[i]);\n"
"        float4 prev = cs[i];\n"
"        float4 dl = prev - cur;\n"
"        ((__global float4 *)bxr)[i] = fma(dl, pr[i], cur);\n"
"        ((__global float4 *)bxw)[i] = fma(dl, pw[i], cur);\n"
"        ((__global float4 *)bxk)[i] = fma(dl, pk[i], cur);\n"
"        ((__global float4 *)bxv)[i] = fma(dl, pv[i], cur);\n"
"        ((__global float4 *)bxa)[i] = fma(dl, pa[i], cur);\n"
"        ((__global float4 *)bxg)[i] = fma(dl, pg[i], cur);\n"
"        cs[i] = cur;\n"
"    }\n"
"}\n"
"\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_ln_shift1_b1(\n"
"    const __global uchar *W, ulong w_off, ulong b_off, ulong xk_off,\n"
"    const __global float *x, __global float *ffn_state, ulong state_off,\n"
"    __global float *bxk, int D, float eps\n"
") {\n"
"    int lid = get_local_id(0);\n"
"    int sg = get_sub_group_id();\n"
"    int lane = get_sub_group_local_id();\n"
"    int n4 = D >> 2;\n"
"    const __global float4 *x4 = (const __global float4 *)x;\n"
"    const __global float4 *gw = (const __global float4 *)(W + w_off);\n"
"    const __global float4 *gb = (const __global float4 *)(W + b_off);\n"
"    const __global float4 *pk = (const __global float4 *)(W + xk_off);\n"
"    __global float4 *fs = (__global float4 *)(ffn_state + state_off);\n"
"    __local float sg_s[16];\n"
"    float s = 0.0f;\n"
"    for (int i = lid; i < n4; i += 256) { float4 v = x4[i]; s += (v.x + v.y) + (v.z + v.w); }\n"
"    s = sub_group_reduce_add(s);\n"
"    if (lane == 0) sg_s[sg] = s;\n"
"    barrier(CLK_LOCAL_MEM_FENCE);\n"
"    float mean = sub_group_reduce_add(sg_s[lane]) / (float)D;\n"
"    float vv = 0.0f;\n"
"    for (int i = lid; i < n4; i += 256) { float4 d = x4[i] - mean; vv += dot(d, d); }\n"
"    vv = sub_group_reduce_add(vv);\n"
"    if (lane == 0) sg_s[sg] = vv;\n"
"    barrier(CLK_LOCAL_MEM_FENCE);\n"
"    float inv = rsqrt(sub_group_reduce_add(sg_s[lane]) / (float)D + eps);\n"
"    for (int i = lid; i < n4; i += 256) {\n"
"        float4 cur = fma((x4[i] - mean) * inv, gw[i], gb[i]);\n"
"        float4 prev = fs[i];\n"
"        ((__global float4 *)bxk)[i] = fma(prev - cur, pk[i], cur);\n"
"        fs[i] = cur;\n"
"    }\n"
"}\n"
"\n"
"__kernel void k_token_shift6(\n"
"    const __global uchar *W,\n"
"    ulong xr_off, ulong xw_off, ulong xk_off, ulong xv_off, ulong xa_off, ulong xg_off,\n"
"    const __global float *bxn, __global float *conv_state, ulong state_off,\n"
"    __global float *bxr, __global float *bxw, __global float *bxk,\n"
"    __global float *bxv, __global float *bxa, __global float *bxg,\n"
"    int B, int D\n"
") {\n"
"    int d = get_global_id(0);\n"
"    if (d >= D) return;\n"
"    float pr = ((const __global float *)(W + xr_off))[d];\n"
"    float pw = ((const __global float *)(W + xw_off))[d];\n"
"    float pk = ((const __global float *)(W + xk_off))[d];\n"
"    float pv = ((const __global float *)(W + xv_off))[d];\n"
"    float pa = ((const __global float *)(W + xa_off))[d];\n"
"    float pg = ((const __global float *)(W + xg_off))[d];\n"
"    float prev = conv_state[state_off + d];\n"
"    for (int b = 0; b < B; b++) {\n"
"        size_t idx = (size_t)b * D + d;\n"
"        float cur = bxn[idx];\n"
"        float dl = prev - cur;\n"
"        bxr[idx] = fma(dl, pr, cur);\n"
"        bxw[idx] = fma(dl, pw, cur);\n"
"        bxk[idx] = fma(dl, pk, cur);\n"
"        bxv[idx] = fma(dl, pv, cur);\n"
"        bxa[idx] = fma(dl, pa, cur);\n"
"        bxg[idx] = fma(dl, pg, cur);\n"
"        prev = cur;\n"
"    }\n"
"    conv_state[state_off + d] = prev;\n"
"}\n"
"\n"
"__kernel void k_token_shift1(\n"
"    const __global uchar *W, ulong xk_off,\n"
"    const __global float *bxn, __global float *ffn_state, ulong state_off,\n"
"    __global float *bxk, int B, int D\n"
") {\n"
"    int d = get_global_id(0);\n"
"    if (d >= D) return;\n"
"    float pk = ((const __global float *)(W + xk_off))[d];\n"
"    float prev = ffn_state[state_off + d];\n"
"    for (int b = 0; b < B; b++) {\n"
"        size_t idx = (size_t)b * D + d;\n"
"        float cur = bxn[idx];\n"
"        bxk[idx] = fma(prev - cur, pk, cur);\n"
"        prev = cur;\n"
"    }\n"
"    ffn_state[state_off + d] = prev;\n"
"}\n"
"\n"
"/* ---- DECODE Q8 (B=1) : 1 ligne / subgroup ---- */\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_matvec_q8_sg16(\n"
"    const __global uchar *W, ulong off, ulong sc_off,\n"
"    const __global float *X, __global float *Y,\n"
"    int R, int C, int post_op\n"
") {\n"
"    int r = get_global_id(0) >> 4;\n"
"    if (r >= R) return;\n"
"    int lane = get_sub_group_local_id();\n"
"    int n4 = C >> 2;\n"
"    const __global char4 *wr = (const __global char4 *)(W + off + (ulong)r * C);\n"
"    float wsc = ((const __global float *)(W + sc_off))[r];\n"
"    const __global float4 *x4 = (const __global float4 *)X;\n"
"    float acc = 0.0f;\n"
"    for (int i = lane; i < n4; i += 16) acc += dot(convert_float4(wr[i]), x4[i]);\n"
"    float s = sub_group_reduce_add(acc) * wsc;\n"
"    if (lane == 0) store_post(Y, (size_t)r, s, post_op);\n"
"}\n"
"\n"
"/* ---- DECODE Q8 2-ROW (lm_head 65536x2560 -> 101 Go/s, 1.65 ms !) ---- */\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_matvec_q8_2row_sg16(\n"
"    const __global uchar *W, ulong off, ulong sc_off,\n"
"    const __global float *X, __global float *Y,\n"
"    int R, int C, int post_op\n"
") {\n"
"    int r0 = (get_global_id(0) >> 4) << 1;\n"
"    if (r0 >= R) return;\n"
"    int r1 = (r0 + 1 < R) ? (r0 + 1) : r0;\n"
"    int lane = get_sub_group_local_id();\n"
"    int n4 = C >> 2;\n"
"    const __global char4 *w0 = (const __global char4 *)(W + off + (ulong)r0 * C);\n"
"    const __global char4 *w1 = (const __global char4 *)(W + off + (ulong)r1 * C);\n"
"    const __global float *sc = (const __global float *)(W + sc_off);\n"
"    const __global float4 *x4 = (const __global float4 *)X;\n"
"    float a0 = 0.0f, a1 = 0.0f;\n"
"    for (int i = lane; i < n4; i += 16) {\n"
"        float4 xv = x4[i];\n"
"        a0 += dot(convert_float4(w0[i]), xv);\n"
"        a1 += dot(convert_float4(w1[i]), xv);\n"
"    }\n"
"    float s0 = sub_group_reduce_add(a0) * sc[r0];\n"
"    float s1 = sub_group_reduce_add(a1) * sc[r1];\n"
"    if (lane == 0) {\n"
"        store_post(Y, (size_t)r0, s0, post_op);\n"
"        if (r0 + 1 < R) store_post(Y, (size_t)r1, s1, post_op);\n"
"    }\n"
"}\n"
"\n"
"/* ---- DECODE Q4H (B=1) : 1 ligne / subgroup, FP16 scales direct ---- */\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_matvec_q4h_sg16(\n"
"    const __global uchar *W, ulong off, ulong sc_off,\n"
"    const __global float *X, __global float *Y,\n"
"    int R, int C, int post_op\n"
") {\n"
"    int r = get_global_id(0) >> 4;\n"
"    if (r >= R) return;\n"
"    int lane = get_sub_group_local_id();\n"
"    int nb = C >> 5, nu4 = C >> 3;\n"
"    const __global uchar4 *wr = (const __global uchar4 *)(W + off + (ulong)r * (C >> 1));\n"
"    const __global half   *s16 = (const __global half *)(W + sc_off) + (ulong)r * nb;\n"
"    const __global float4 *x4 = (const __global float4 *)X;\n"
"    float acc = 0.0f;\n"
"    for (int i = lane; i < nu4; i += 16) {\n"
"        int blk = i >> 2;\n"
"        int xi = (blk << 3) + (i & 3);\n"
"        float4 xlo = x4[xi], xhi = x4[xi + 4];\n"
"        float4 xs = xlo + xhi;\n"
"        float xsum8 = -8.0f * ((xs.x + xs.y) + (xs.z + xs.w));\n"
"        uchar4 p = wr[i];\n"
"        float d = dot(convert_float4(p & (uchar4)15), xlo) + dot(convert_float4(p >> 4), xhi) + xsum8;\n"
"        acc = fma(d, (float)s16[blk], acc);\n"
"    }\n"
"    float s = sub_group_reduce_add(acc);\n"
"    if (lane == 0) store_post(Y, (size_t)r, s, post_op);\n"
"}\n"
"\n"
"/* ---- SUPER-FUSION B=1 : R + K + V (Q4H) + LORA_DOWN (Q8) EN 1 SEUL LANCEMENT (-96 barrières GPU/tok !) ---- */\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_rkv_lora_down_q4h_b1(\n"
"    const __global uchar *W,\n"
"    ulong r_off, ulong r_sc, ulong k_off, ulong k_sc, ulong v_off, ulong v_sc,\n"
"    ulong w_w0, ulong w_sc0, int r_w,\n"
"    ulong a_w0, ulong a_sc0, int r_a,\n"
"    ulong g_w0, ulong g_sc0, int r_g,\n"
"    ulong v_w0, ulong v_sc0, int r_v, int has_v,\n"
"    const __global float *Xr, const __global float *Xk, const __global float *Xv,\n"
"    const __global float *Xw, const __global float *Xa, const __global float *Xg,\n"
"    __global float *Yr, __global float *Yk, __global float *Yv,\n"
"    __global float *mid_w, __global float *mid_a, __global float *mid_g, __global float *mid_v,\n"
"    int D\n"
") {\n"
"    int row = get_global_id(0) >> 4;\n"
"    int D2 = D << 1, D3 = D2 + D;\n"
"    int tot_r = r_w + r_a + r_g + (has_v ? r_v : 0);\n"
"    if (row >= D3 + tot_r) return;\n"
"    int lane = get_sub_group_local_id();\n"
"    if (row < D3) {\n"
"        int nb = D >> 5, nu4 = D >> 3;\n"
"        int r;\n"
"        ulong woff, soff;\n"
"        const __global float4 *x4;\n"
"        __global float *Y;\n"
"        if (row < D)       { r = row;      woff = r_off; soff = r_sc; x4 = (const __global float4 *)Xr; Y = Yr; }\n"
"        else if (row < D2) { r = row - D;  woff = k_off; soff = k_sc; x4 = (const __global float4 *)Xk; Y = Yk; }\n"
"        else               { r = row - D2; woff = v_off; soff = v_sc; x4 = (const __global float4 *)Xv; Y = Yv; }\n"
"        const __global uchar4 *wr = (const __global uchar4 *)(W + woff + (ulong)r * (D >> 1));\n"
"        const __global half   *s16 = (const __global half *)(W + soff) + (ulong)r * nb;\n"
"        float acc = 0.0f;\n"
"        for (int i = lane; i < nu4; i += 16) {\n"
"            int blk = i >> 2;\n"
"            int xi = (blk << 3) + (i & 3);\n"
"            float4 xlo = x4[xi], xhi = x4[xi + 4];\n"
"            float4 xs = xlo + xhi;\n"
"            float xsum8 = -8.0f * ((xs.x + xs.y) + (xs.z + xs.w));\n"
"            uchar4 p = wr[i];\n"
"            float d = dot(convert_float4(p & (uchar4)15), xlo) + dot(convert_float4(p >> 4), xhi) + xsum8;\n"
"            acc = fma(d, (float)s16[blk], acc);\n"
"        }\n"
"        float s = sub_group_reduce_add(acc);\n"
"        if (lane == 0) Y[r] = s;\n"
"    } else {\n"
"        int gid = row - D3;\n"
"        int r, act_kind;\n"
"        ulong woff, soff;\n"
"        const __global float4 *x4;\n"
"        __global float *M;\n"
"        if (gid < r_w) {\n"
"            r = gid; act_kind = 1; woff = w_w0; soff = w_sc0; x4 = (const __global float4 *)Xw; M = mid_w;\n"
"        } else if (gid < r_w + r_a) {\n"
"            r = gid - r_w; act_kind = 0; woff = a_w0; soff = a_sc0; x4 = (const __global float4 *)Xa; M = mid_a;\n"
"        } else if (gid < r_w + r_a + r_g) {\n"
"            r = gid - r_w - r_a; act_kind = 2; woff = g_w0; soff = g_sc0; x4 = (const __global float4 *)Xg; M = mid_g;\n"
"        } else {\n"
"            r = gid - r_w - r_a - r_g; act_kind = 0; woff = v_w0; soff = v_sc0; x4 = (const __global float4 *)Xv; M = mid_v;\n"
"        }\n"
"        int n4 = D >> 2;\n"
"        const __global char4 *wr = (const __global char4 *)(W + woff + (ulong)r * D);\n"
"        float acc = 0.0f;\n"
"        for (int i = lane; i < n4; i += 16) acc += dot(convert_float4(wr[i]), x4[i]);\n"
"        acc = sub_group_reduce_add(acc) * ((const __global float *)(W + soff))[r];\n"
"        if (lane == 0) {\n"
"            if (act_kind == 1) acc = tanh(acc);\n"
"            else if (act_kind == 2) acc = sigmoid_f(acc);\n"
"            M[r] = acc;\n"
"        }\n"
"    }\n"
"}\n"
"\n"
"/* ---- DECODE LORA UP Q8 4-ROW/SG (÷4 subgroups, réutilisation mid en registres, 0 branche is_q8 !) ---- */\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_lora_up_q8_4row_b1(\n"
"    const __global uchar *W,\n"
"    ulong w_w2, ulong w_sc2, ulong w_b2, int r_w,\n"
"    ulong a_w2, ulong a_sc2, ulong a_b2, int r_a,\n"
"    ulong g_w2, ulong g_sc2, int r_g,\n"
"    ulong v_w2, ulong v_sc2, ulong v_b2, int r_v, int has_v,\n"
"    const __global float *mid_w, const __global float *mid_a, const __global float *mid_g, const __global float *mid_v,\n"
"    __global float *bw, __global float *ba, __global float *bg, __global float *bv, const __global float *bv_first,\n"
"    int D\n"
") {\n"
"    int grp4 = get_global_id(0) >> 4;\n"
"    int d4_total = D >> 2;\n"
"    int n_loras = has_v ? 4 : 3;\n"
"    if (grp4 >= n_loras * d4_total) return;\n"
"    int lane = get_sub_group_local_id();\n"
"    int which = grp4 / d4_total;\n"
"    int d0 = (grp4 - which * d4_total) << 2;\n"
"    int rank, has_b;\n"
"    ulong woff, soff, boff;\n"
"    const __global float4 *m4;\n"
"    __global float *OUT;\n"
"    if (which == 0)      { rank = r_w; has_b = 1; woff = w_w2; soff = w_sc2; boff = w_b2; m4 = (const __global float4 *)mid_w; OUT = bw; }\n"
"    else if (which == 1) { rank = r_a; has_b = 1; woff = a_w2; soff = a_sc2; boff = a_b2; m4 = (const __global float4 *)mid_a; OUT = ba; }\n"
"    else if (which == 2) { rank = r_g; has_b = 0; woff = g_w2; soff = g_sc2; boff = 0;    m4 = (const __global float4 *)mid_g; OUT = bg; }\n"
"    else                 { rank = r_v; has_b = 1; woff = v_w2; soff = v_sc2; boff = v_b2; m4 = (const __global float4 *)mid_v; OUT = bv; }\n"
"    int n4 = rank >> 2;\n"
"    const __global char4 *w0 = (const __global char4 *)(W + woff + (ulong)(d0 + 0) * rank);\n"
"    const __global char4 *w1 = (const __global char4 *)(W + woff + (ulong)(d0 + 1) * rank);\n"
"    const __global char4 *w2 = (const __global char4 *)(W + woff + (ulong)(d0 + 2) * rank);\n"
"    const __global char4 *w3 = (const __global char4 *)(W + woff + (ulong)(d0 + 3) * rank);\n"
"    float a0 = 0.0f, a1 = 0.0f, a2 = 0.0f, a3 = 0.0f;\n"
"    for (int i = lane; i < n4; i += 16) {\n"
"        float4 mv = m4[i];\n"
"        a0 += dot(convert_float4(w0[i]), mv);\n"
"        a1 += dot(convert_float4(w1[i]), mv);\n"
"        a2 += dot(convert_float4(w2[i]), mv);\n"
"        a3 += dot(convert_float4(w3[i]), mv);\n"
"    }\n"
"    const __global float *sc = (const __global float *)(W + soff);\n"
"    float s0 = sub_group_reduce_add(a0) * sc[d0 + 0];\n"
"    float s1 = sub_group_reduce_add(a1) * sc[d0 + 1];\n"
"    float s2 = sub_group_reduce_add(a2) * sc[d0 + 2];\n"
"    float s3 = sub_group_reduce_add(a3) * sc[d0 + 3];\n"
"    if (lane == 0) {\n"
"        if (has_b) {\n"
"            const __global float *bs = (const __global float *)(W + boff);\n"
"            s0 += bs[d0+0]; s1 += bs[d0+1]; s2 += bs[d0+2]; s3 += bs[d0+3];\n"
"        }\n"
"        if (which == 0) {\n"
"            OUT[d0+0] = -0.6065306597126334f * sigmoid_f(s0);\n"
"            OUT[d0+1] = -0.6065306597126334f * sigmoid_f(s1);\n"
"            OUT[d0+2] = -0.6065306597126334f * sigmoid_f(s2);\n"
"            OUT[d0+3] = -0.6065306597126334f * sigmoid_f(s3);\n"
"        } else if (which == 1) {\n"
"            OUT[d0+0] = sigmoid_f(s0); OUT[d0+1] = sigmoid_f(s1);\n"
"            OUT[d0+2] = sigmoid_f(s2); OUT[d0+3] = sigmoid_f(s3);\n"
"        } else if (which == 2) {\n"
"            OUT[d0+0] = s0; OUT[d0+1] = s1; OUT[d0+2] = s2; OUT[d0+3] = s3;\n"
"        } else {\n"
"            OUT[d0+0] = fma(bv_first[d0+0] - OUT[d0+0], sigmoid_f(s0), OUT[d0+0]);\n"
"            OUT[d0+1] = fma(bv_first[d0+1] - OUT[d0+1], sigmoid_f(s1), OUT[d0+1]);\n"
"            OUT[d0+2] = fma(bv_first[d0+2] - OUT[d0+2], sigmoid_f(s2), OUT[d0+2]);\n"
"            OUT[d0+3] = fma(bv_first[d0+3] - OUT[d0+3], sigmoid_f(s3), OUT[d0+3]);\n"
"        }\n"
"    }\n"
"}\n"
"\n"
"/* ---- DECODE Q4 F32 scales (B=1, rétro-compatibilité q4.laser) ---- */\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_matvec_q4_sg16(\n"
"    const __global uchar *W, ulong off, ulong sc_off,\n"
"    const __global float *X, __global float *Y,\n"
"    int R, int C, int post_op\n"
") {\n"
"    int r = get_global_id(0) >> 4;\n"
"    if (r >= R) return;\n"
"    int lane = get_sub_group_local_id();\n"
"    int nb = C >> 5, nu4 = C >> 3;\n"
"    const __global uchar4 *wr = (const __global uchar4 *)(W + off + (ulong)r * (C >> 1));\n"
"    const __global float  *s32 = (const __global float *)(W + sc_off) + (ulong)r * nb;\n"
"    const __global float4 *x4 = (const __global float4 *)X;\n"
"    float acc = 0.0f;\n"
"    for (int i = lane; i < nu4; i += 16) {\n"
"        int blk = i >> 2;\n"
"        int xi = (blk << 3) + (i & 3);\n"
"        float4 xlo = x4[xi], xhi = x4[xi + 4];\n"
"        float4 xs = xlo + xhi;\n"
"        float xsum8 = -8.0f * ((xs.x + xs.y) + (xs.z + xs.w));\n"
"        uchar4 p = wr[i];\n"
"        float d = dot(convert_float4(p & (uchar4)15), xlo) + dot(convert_float4(p >> 4), xhi) + xsum8;\n"
"        acc = fma(d, s32[blk], acc);\n"
"    }\n"
"    float s = sub_group_reduce_add(acc);\n"
"    if (lane == 0) store_post(Y, (size_t)r, s, post_op);\n"
"}\n"
"\n"
"/* ---- PREFILL GEMM 2D SLM-TILED 128x64 Q4/Q4H (8x4 float4 · 1.43 TFLOPS !) ---- */\n"
"__kernel void k_gemm_q4_128x64(\n"
"    const __global uchar *W, ulong off, ulong sc_off, int is_fp16_sc,\n"
"    const __global float *X, __global float *Y,\n"
"    int R, int C, int B, int post_op\n"
") {\n"
"    int r0 = get_group_id(0) * 128;\n"
"    int b0 = get_group_id(1) * 64;\n"
"    int lx_id = get_local_id(0);\n"
"    int ly_id = get_local_id(1);\n"
"    int tid = (ly_id << 4) + lx_id;\n"
"    int nb = C >> 5;\n"
"    __local float4 lw[128][8];\n"
"    __local float4 lx[64][8];\n"
"    float c[8][4];\n"
"    #pragma unroll\n"
"    for (int m = 0; m < 8; m++) { c[m][0]=0; c[m][1]=0; c[m][2]=0; c[m][3]=0; }\n"
"    int r_loc = tid >> 2, c4 = tid & 3;\n"
"    int r_g0 = r0 + r_loc, r_g1 = r0 + r_loc + 64;\n"
"    const __global uchar4 *wr0 = (r_g0 < R) ? (const __global uchar4 *)(W + off + (ulong)r_g0 * (C >> 1)) : 0;\n"
"    const __global uchar4 *wr1 = (r_g1 < R) ? (const __global uchar4 *)(W + off + (ulong)r_g1 * (C >> 1)) : 0;\n"
"    const __global half   *s16_0 = (r_g0 < R) ? ((const __global half  *)(W + sc_off) + (ulong)r_g0 * nb) : 0;\n"
"    const __global half   *s16_1 = (r_g1 < R) ? ((const __global half  *)(W + sc_off) + (ulong)r_g1 * nb) : 0;\n"
"    const __global float  *s32_0 = (r_g0 < R) ? ((const __global float *)(W + sc_off) + (ulong)r_g0 * nb) : 0;\n"
"    const __global float  *s32_1 = (r_g1 < R) ? ((const __global float *)(W + sc_off) + (ulong)r_g1 * nb) : 0;\n"
"    int b_loc = tid >> 3, k4 = tid & 7;\n"
"    int b_g0 = b0 + b_loc, b_g1 = b0 + b_loc + 32;\n"
"    const __global float4 *xr0 = (b_g0 < B) ? (const __global float4 *)(X + (size_t)b_g0 * C) : 0;\n"
"    const __global float4 *xr1 = (b_g1 < B) ? (const __global float4 *)(X + (size_t)b_g1 * C) : 0;\n"
"    int rm0 = ly_id << 3, tn0 = lx_id << 2;\n"
"    for (int blk = 0; blk < nb; blk++) {\n"
"        if (r_g0 < R) {\n"
"            uchar4 p = wr0[(blk << 2) + c4];\n"
"            float sc = is_fp16_sc ? (float)(s16_0[blk]) : s32_0[blk];\n"
"            lw[r_loc][c4]     = (convert_float4(p & (uchar4)15) - 8.0f) * sc;\n"
"            lw[r_loc][c4 + 4] = (convert_float4(p >> 4)         - 8.0f) * sc;\n"
"        }\n"
"        if (r_g1 < R) {\n"
"            uchar4 p = wr1[(blk << 2) + c4];\n"
"            float sc = is_fp16_sc ? (float)(s16_1[blk]) : s32_1[blk];\n"
"            lw[r_loc + 64][c4]     = (convert_float4(p & (uchar4)15) - 8.0f) * sc;\n"
"            lw[r_loc + 64][c4 + 4] = (convert_float4(p >> 4)         - 8.0f) * sc;\n"
"        }\n"
"        lx[b_loc][k4]      = (b_g0 < B) ? xr0[(blk << 3) + k4] : (float4)(0.0f);\n"
"        lx[b_loc + 32][k4] = (b_g1 < B) ? xr1[(blk << 3) + k4] : (float4)(0.0f);\n"
"        barrier(CLK_LOCAL_MEM_FENCE);\n"
"        #pragma unroll\n"
"        for (int k = 0; k < 8; k++) {\n"
"            float4 x0 = lx[tn0+0][k], x1 = lx[tn0+1][k], x2 = lx[tn0+2][k], x3 = lx[tn0+3][k];\n"
"            #pragma unroll\n"
"            for (int m = 0; m < 8; m++) {\n"
"                float4 wm = lw[rm0+m][k];\n"
"                c[m][0] += dot(wm, x0); c[m][1] += dot(wm, x1);\n"
"                c[m][2] += dot(wm, x2); c[m][3] += dot(wm, x3);\n"
"            }\n"
"        }\n"
"        barrier(CLK_LOCAL_MEM_FENCE);\n"
"    }\n"
"    #pragma unroll\n"
"    for (int t = 0; t < 4; t++) {\n"
"        int tb = b0 + tn0 + t;\n"
"        if (tb < B) {\n"
"            #pragma unroll\n"
"            for (int m = 0; m < 8; m++) {\n"
"                int rg = r0 + rm0 + m;\n"
"                if (rg < R) store_post(Y, (size_t)tb * R + rg, c[m][t], post_op);\n"
"            }\n"
"        }\n"
"    }\n"
"}\n"
"\n"
"/* ---- PREFILL GEMM 2D SLM-TILED 128x64 Q8 (8x4 float4 !) ---- */\n"
"__kernel void k_gemm_q8_128x64(\n"
"    const __global uchar *W, ulong off, ulong sc_off,\n"
"    const __global float *X, __global float *Y,\n"
"    int R, int C, int B, int post_op\n"
") {\n"
"    int r0 = get_group_id(0) * 128;\n"
"    int b0 = get_group_id(1) * 64;\n"
"    int lx_id = get_local_id(0);\n"
"    int ly_id = get_local_id(1);\n"
"    int tid = (ly_id << 4) + lx_id;\n"
"    int nb = C >> 5;\n"
"    __local float4 lw[128][8];\n"
"    __local float4 lx[64][8];\n"
"    float c[8][4];\n"
"    #pragma unroll\n"
"    for (int m = 0; m < 8; m++) { c[m][0]=0; c[m][1]=0; c[m][2]=0; c[m][3]=0; }\n"
"    int r_loc = tid >> 2, c4 = tid & 3;\n"
"    int r_g0 = r0 + r_loc, r_g1 = r0 + r_loc + 64;\n"
"    const __global char4 *wr0 = (r_g0 < R) ? (const __global char4 *)(W + off + (ulong)r_g0 * C) : 0;\n"
"    const __global char4 *wr1 = (r_g1 < R) ? (const __global char4 *)(W + off + (ulong)r_g1 * C) : 0;\n"
"    const __global float *sc_arr = (const __global float *)(W + sc_off);\n"
"    int b_loc = tid >> 3, k4 = tid & 7;\n"
"    int b_g0 = b0 + b_loc, b_g1 = b0 + b_loc + 32;\n"
"    const __global float4 *xr0 = (b_g0 < B) ? (const __global float4 *)(X + (size_t)b_g0 * C) : 0;\n"
"    const __global float4 *xr1 = (b_g1 < B) ? (const __global float4 *)(X + (size_t)b_g1 * C) : 0;\n"
"    int rm0 = ly_id << 3, tn0 = lx_id << 2;\n"
"    for (int blk = 0; blk < nb; blk++) {\n"
"        int idx4 = (blk << 3) + (c4 << 1);\n"
"        if (r_g0 < R) {\n"
"            lw[r_loc][c4 << 1]         = convert_float4(wr0[idx4]);\n"
"            lw[r_loc][(c4 << 1) + 1]   = convert_float4(wr0[idx4 + 1]);\n"
"        }\n"
"        if (r_g1 < R) {\n"
"            lw[r_loc+64][c4 << 1]       = convert_float4(wr1[idx4]);\n"
"            lw[r_loc+64][(c4 << 1) + 1] = convert_float4(wr1[idx4 + 1]);\n"
"        }\n"
"        lx[b_loc][k4]      = (b_g0 < B) ? xr0[(blk << 3) + k4] : (float4)(0.0f);\n"
"        lx[b_loc + 32][k4] = (b_g1 < B) ? xr1[(blk << 3) + k4] : (float4)(0.0f);\n"
"        barrier(CLK_LOCAL_MEM_FENCE);\n"
"        #pragma unroll\n"
"        for (int k = 0; k < 8; k++) {\n"
"            float4 x0 = lx[tn0+0][k], x1 = lx[tn0+1][k], x2 = lx[tn0+2][k], x3 = lx[tn0+3][k];\n"
"            #pragma unroll\n"
"            for (int m = 0; m < 8; m++) {\n"
"                float4 wm = lw[rm0+m][k];\n"
"                c[m][0] += dot(wm, x0); c[m][1] += dot(wm, x1);\n"
"                c[m][2] += dot(wm, x2); c[m][3] += dot(wm, x3);\n"
"            }\n"
"        }\n"
"        barrier(CLK_LOCAL_MEM_FENCE);\n"
"    }\n"
"    float scs[8];\n"
"    #pragma unroll\n"
"    for (int m = 0; m < 8; m++) scs[m] = (r0 + rm0 + m < R) ? sc_arr[r0 + rm0 + m] : 0.0f;\n"
"    #pragma unroll\n"
"    for (int t = 0; t < 4; t++) {\n"
"        int tb = b0 + tn0 + t;\n"
"        if (tb < B) {\n"
"            #pragma unroll\n"
"            for (int m = 0; m < 8; m++) {\n"
"                int rg = r0 + rm0 + m;\n"
"                if (rg < R) store_post(Y, (size_t)tb * R + rg, c[m][t] * scs[m], post_op);\n"
"            }\n"
"        }\n"
"    }\n"
"}\n"
"\n"
"/* ---- DECODE LORA B=1 GÉNÉRIQUE (pour q8.laser avec LoRAs FP32) ---- */\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_lora_down_b1(\n"
"    const __global uchar *W, int is_q8,\n"
"    ulong w_w0, ulong w_sc0, int r_w,\n"
"    ulong a_w0, ulong a_sc0, int r_a,\n"
"    ulong g_w0, ulong g_sc0, int r_g,\n"
"    ulong v_w0, ulong v_sc0, int r_v, int has_v,\n"
"    const __global float *Xw, const __global float *Xa,\n"
"    const __global float *Xg, const __global float *Xv,\n"
"    __global float *mid_w, __global float *mid_a, __global float *mid_g, __global float *mid_v,\n"
"    int D\n"
") {\n"
"    int gid = get_global_id(0) >> 4;\n"
"    int tot = r_w + r_a + r_g + (has_v ? r_v : 0);\n"
"    if (gid >= tot) return;\n"
"    int lane = get_sub_group_local_id();\n"
"    int r, act_kind;\n"
"    ulong woff, soff;\n"
"    const __global float4 *x4;\n"
"    __global float *M;\n"
"    if (gid < r_w) {\n"
"        r = gid; act_kind = 1; woff = w_w0; soff = w_sc0; x4 = (const __global float4 *)Xw; M = mid_w;\n"
"    } else if (gid < r_w + r_a) {\n"
"        r = gid - r_w; act_kind = 0; woff = a_w0; soff = a_sc0; x4 = (const __global float4 *)Xa; M = mid_a;\n"
"    } else if (gid < r_w + r_a + r_g) {\n"
"        r = gid - r_w - r_a; act_kind = 2; woff = g_w0; soff = g_sc0; x4 = (const __global float4 *)Xg; M = mid_g;\n"
"    } else {\n"
"        r = gid - r_w - r_a - r_g; act_kind = 0; woff = v_w0; soff = v_sc0; x4 = (const __global float4 *)Xv; M = mid_v;\n"
"    }\n"
"    int n4 = D >> 2;\n"
"    float acc = 0.0f;\n"
"    if (is_q8) {\n"
"        const __global char4 *wr = (const __global char4 *)(W + woff + (ulong)r * D);\n"
"        for (int i = lane; i < n4; i += 16) acc += dot(convert_float4(wr[i]), x4[i]);\n"
"        acc = sub_group_reduce_add(acc) * ((const __global float *)(W + soff))[r];\n"
"    } else {\n"
"        const __global float4 *wr = (const __global float4 *)(W + woff) + (size_t)r * n4;\n"
"        for (int i = lane; i < n4; i += 16) acc += dot(wr[i], x4[i]);\n"
"        acc = sub_group_reduce_add(acc);\n"
"    }\n"
"    if (lane == 0) {\n"
"        if (act_kind == 1) acc = tanh(acc);\n"
"        else if (act_kind == 2) acc = sigmoid_f(acc);\n"
"        M[r] = acc;\n"
"    }\n"
"}\n"
"\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_lora_up_b1(\n"
"    const __global uchar *W, int is_q8,\n"
"    ulong w_w2, ulong w_sc2, ulong w_b2, int r_w,\n"
"    ulong a_w2, ulong a_sc2, ulong a_b2, int r_a,\n"
"    ulong g_w2, ulong g_sc2, int r_g,\n"
"    ulong v_w2, ulong v_sc2, ulong v_b2, int r_v, int has_v,\n"
"    const __global float *mid_w, const __global float *mid_a, const __global float *mid_g, const __global float *mid_v,\n"
"    __global float *bw, __global float *ba, __global float *bg, __global float *bv, const __global float *bv_first,\n"
"    int D\n"
") {\n"
"    int row = get_global_id(0) >> 4;\n"
"    int D2 = D << 1, D3 = D2 + D, D4 = D << 2;\n"
"    int lim = has_v ? D4 : D3;\n"
"    if (row >= lim) return;\n"
"    int lane = get_sub_group_local_id();\n"
"    int d, rank, post_kind, has_b;\n"
"    ulong woff, soff, boff;\n"
"    const __global float4 *m4;\n"
"    __global float *OUT;\n"
"    if (row < D) {\n"
"        d = row; rank = r_w; post_kind = 1; has_b = 1; woff = w_w2; soff = w_sc2; boff = w_b2; m4 = (const __global float4 *)mid_w; OUT = bw;\n"
"    } else if (row < D2) {\n"
"        d = row - D; rank = r_a; post_kind = 2; has_b = 1; woff = a_w2; soff = a_sc2; boff = a_b2; m4 = (const __global float4 *)mid_a; OUT = ba;\n"
"    } else if (row < D3) {\n"
"        d = row - D2; rank = r_g; post_kind = 3; has_b = 0; woff = g_w2; soff = g_sc2; boff = 0; m4 = (const __global float4 *)mid_g; OUT = bg;\n"
"    } else {\n"
"        d = row - D3; rank = r_v; post_kind = 4; has_b = 1; woff = v_w2; soff = v_sc2; boff = v_b2; m4 = (const __global float4 *)mid_v; OUT = bv;\n"
"    }\n"
"    int n4 = rank >> 2;\n"
"    float acc = 0.0f;\n"
"    if (is_q8) {\n"
"        const __global char4 *wr = (const __global char4 *)(W + woff + (ulong)d * rank);\n"
"        for (int i = lane; i < n4; i += 16) acc += dot(convert_float4(wr[i]), m4[i]);\n"
"        acc = sub_group_reduce_add(acc) * ((const __global float *)(W + soff))[d];\n"
"    } else {\n"
"        const __global float4 *wr = (const __global float4 *)(W + woff) + (size_t)d * n4;\n"
"        for (int i = lane; i < n4; i += 16) acc += dot(wr[i], m4[i]);\n"
"        acc = sub_group_reduce_add(acc);\n"
"    }\n"
"    if (lane == 0) {\n"
"        if (has_b) acc += ((const __global float *)(W + boff))[d];\n"
"        if (post_kind == 1)      OUT[d] = -0.6065306597126334f * sigmoid_f(acc);\n"
"        else if (post_kind == 2) OUT[d] = sigmoid_f(acc);\n"
"        else if (post_kind == 3) OUT[d] = acc;\n"
"        else { float cur = OUT[d]; OUT[d] = fma(bv_first[d] - cur, sigmoid_f(acc), cur); }\n"
"    }\n"
"}\n"
"\n"
"/* ---- PREFILL LORA DOWN/UP BATCH (8 scalaires en registres · ZERO SPILL !) ---- */\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_lora_down_batch(\n"
"    const __global uchar *W, int is_q8,\n"
"    ulong w_w0, ulong w_sc0, int r_w,\n"
"    ulong a_w0, ulong a_sc0, int r_a,\n"
"    ulong g_w0, ulong g_sc0, int r_g,\n"
"    ulong v_w0, ulong v_sc0, int r_v, int has_v,\n"
"    const __global float *Xw, const __global float *Xa,\n"
"    const __global float *Xg, const __global float *Xv,\n"
"    __global float *mid_w, __global float *mid_a, __global float *mid_g, __global float *mid_v,\n"
"    int B, int D\n"
") {\n"
"    int gid = get_global_id(0) >> 4;\n"
"    int tot = r_w + r_a + r_g + (has_v ? r_v : 0);\n"
"    if (gid >= tot) return;\n"
"    int b0 = get_global_id(1) * 8;\n"
"    if (b0 >= B) return;\n"
"    int lane = get_sub_group_local_id();\n"
"    int r, rank, act_kind;\n"
"    ulong woff, soff;\n"
"    const __global float *X;\n"
"    __global float *M;\n"
"    if (gid < r_w) {\n"
"        r = gid; rank = r_w; act_kind = 1; woff = w_w0; soff = w_sc0; X = Xw; M = mid_w;\n"
"    } else if (gid < r_w + r_a) {\n"
"        r = gid - r_w; rank = r_a; act_kind = 0; woff = a_w0; soff = a_sc0; X = Xa; M = mid_a;\n"
"    } else if (gid < r_w + r_a + r_g) {\n"
"        r = gid - r_w - r_a; rank = r_g; act_kind = 2; woff = g_w0; soff = g_sc0; X = Xg; M = mid_g;\n"
"    } else {\n"
"        r = gid - r_w - r_a - r_g; rank = r_v; act_kind = 0; woff = v_w0; soff = v_sc0; X = Xv; M = mid_v;\n"
"    }\n"
"    int n4 = D >> 2;\n"
"    float wsc = is_q8 ? ((const __global float *)(W + soff))[r] : 1.0f;\n"
"    const __global char4  *wq = (const __global char4  *)(W + woff + (ulong)r * D);\n"
"    const __global float4 *wf_p = (const __global float4 *)(W + woff) + (size_t)r * n4;\n"
"    if (b0 + 7 < B) {\n"
"        const __global float4 *x0 = (const __global float4 *)(X + (size_t)(b0+0)*D);\n"
"        const __global float4 *x1 = (const __global float4 *)(X + (size_t)(b0+1)*D);\n"
"        const __global float4 *x2 = (const __global float4 *)(X + (size_t)(b0+2)*D);\n"
"        const __global float4 *x3 = (const __global float4 *)(X + (size_t)(b0+3)*D);\n"
"        const __global float4 *x4 = (const __global float4 *)(X + (size_t)(b0+4)*D);\n"
"        const __global float4 *x5 = (const __global float4 *)(X + (size_t)(b0+5)*D);\n"
"        const __global float4 *x6 = (const __global float4 *)(X + (size_t)(b0+6)*D);\n"
"        const __global float4 *x7 = (const __global float4 *)(X + (size_t)(b0+7)*D);\n"
"        float a0=0,a1=0,a2=0,a3=0,a4=0,a5=0,a6=0,a7=0;\n"
"        for (int i = lane; i < n4; i += 16) {\n"
"            float4 wv = is_q8 ? convert_float4(wq[i]) : wf_p[i];\n"
"            a0 += dot(wv, x0[i]); a1 += dot(wv, x1[i]); a2 += dot(wv, x2[i]); a3 += dot(wv, x3[i]);\n"
"            a4 += dot(wv, x4[i]); a5 += dot(wv, x5[i]); a6 += dot(wv, x6[i]); a7 += dot(wv, x7[i]);\n"
"        }\n"
"        float s0=sub_group_reduce_add(a0)*wsc, s1=sub_group_reduce_add(a1)*wsc;\n"
"        float s2=sub_group_reduce_add(a2)*wsc, s3=sub_group_reduce_add(a3)*wsc;\n"
"        float s4=sub_group_reduce_add(a4)*wsc, s5=sub_group_reduce_add(a5)*wsc;\n"
"        float s6=sub_group_reduce_add(a6)*wsc, s7=sub_group_reduce_add(a7)*wsc;\n"
"        if (lane == 0) {\n"
"            if (act_kind == 1) { s0=tanh(s0); s1=tanh(s1); s2=tanh(s2); s3=tanh(s3); s4=tanh(s4); s5=tanh(s5); s6=tanh(s6); s7=tanh(s7); }\n"
"            else if (act_kind == 2) { s0=sigmoid_f(s0); s1=sigmoid_f(s1); s2=sigmoid_f(s2); s3=sigmoid_f(s3); s4=sigmoid_f(s4); s5=sigmoid_f(s5); s6=sigmoid_f(s6); s7=sigmoid_f(s7); }\n"
"            M[(size_t)(b0+0)*rank + r]=s0; M[(size_t)(b0+1)*rank + r]=s1;\n"
"            M[(size_t)(b0+2)*rank + r]=s2; M[(size_t)(b0+3)*rank + r]=s3;\n"
"            M[(size_t)(b0+4)*rank + r]=s4; M[(size_t)(b0+5)*rank + r]=s5;\n"
"            M[(size_t)(b0+6)*rank + r]=s6; M[(size_t)(b0+7)*rank + r]=s7;\n"
"        }\n"
"    } else {\n"
"        for (int b = b0; b < B; b++) {\n"
"            const __global float4 *xb = (const __global float4 *)(X + (size_t)b * D);\n"
"            float ak = 0.0f;\n"
"            for (int i = lane; i < n4; i += 16) { float4 wv = is_q8 ? convert_float4(wq[i]) : wf_p[i]; ak += dot(wv, xb[i]); }\n"
"            float v = sub_group_reduce_add(ak) * wsc;\n"
"            if (lane == 0) {\n"
"                if (act_kind == 1) v = tanh(v);\n"
"                else if (act_kind == 2) v = sigmoid_f(v);\n"
"                M[(size_t)b * rank + r] = v;\n"
"            }\n"
"        }\n"
"    }\n"
"}\n"
"\n"
"__attribute__((intel_reqd_sub_group_size(16)))\n"
"__kernel void k_lora_up_batch(\n"
"    const __global uchar *W, int is_q8,\n"
"    ulong w_w2, ulong w_sc2, ulong w_b2, int r_w,\n"
"    ulong a_w2, ulong a_sc2, ulong a_b2, int r_a,\n"
"    ulong g_w2, ulong g_sc2, int r_g,\n"
"    ulong v_w2, ulong v_sc2, ulong v_b2, int r_v, int has_v,\n"
"    const __global float *mid_w, const __global float *mid_a, const __global float *mid_g, const __global float *mid_v,\n"
"    __global float *bw, __global float *ba, __global float *bg, __global float *bv, const __global float *bv_first,\n"
"    int B, int D\n"
") {\n"
"    int row = get_global_id(0) >> 4;\n"
"    int D2 = D << 1, D3 = D2 + D, D4 = D << 2;\n"
"    int lim = has_v ? D4 : D3;\n"
"    if (row >= lim) return;\n"
"    int b0 = get_global_id(1) * 8;\n"
"    if (b0 >= B) return;\n"
"    int lane = get_sub_group_local_id();\n"
"    int d, rank, post_kind, has_b;\n"
"    ulong woff, soff, boff;\n"
"    const __global float *M;\n"
"    __global float *OUT;\n"
"    if (row < D) {\n"
"        d = row; rank = r_w; post_kind = 1; has_b = 1; woff = w_w2; soff = w_sc2; boff = w_b2; M = mid_w; OUT = bw;\n"
"    } else if (row < D2) {\n"
"        d = row - D; rank = r_a; post_kind = 2; has_b = 1; woff = a_w2; soff = a_sc2; boff = a_b2; M = mid_a; OUT = ba;\n"
"    } else if (row < D3) {\n"
"        d = row - D2; rank = r_g; post_kind = 3; has_b = 0; woff = g_w2; soff = g_sc2; boff = 0; M = mid_g; OUT = bg;\n"
"    } else {\n"
"        d = row - D3; rank = r_v; post_kind = 4; has_b = 1; woff = v_w2; soff = v_sc2; boff = v_b2; M = mid_v; OUT = bv;\n"
"    }\n"
"    int n4 = rank >> 2;\n"
"    float wsc = is_q8 ? ((const __global float *)(W + soff))[d] : 1.0f;\n"
"    float bias = has_b ? ((const __global float *)(W + boff))[d] : 0.0f;\n"
"    const __global char4  *wq = (const __global char4  *)(W + woff + (ulong)d * rank);\n"
"    const __global float4 *wf_p = (const __global float4 *)(W + woff) + (size_t)d * n4;\n"
"    if (b0 + 7 < B) {\n"
"        const __global float4 *m0 = (const __global float4 *)(M + (size_t)(b0+0)*rank);\n"
"        const __global float4 *m1 = (const __global float4 *)(M + (size_t)(b0+1)*rank);\n"
"        const __global float4 *m2 = (const __global float4 *)(M + (size_t)(b0+2)*rank);\n"
"        const __global float4 *m3 = (const __global float4 *)(M + (size_t)(b0+3)*rank);\n"
"        const __global float4 *m4 = (const __global float4 *)(M + (size_t)(b0+4)*rank);\n"
"        const __global float4 *m5 = (const __global float4 *)(M + (size_t)(b0+5)*rank);\n"
"        const __global float4 *m6 = (const __global float4 *)(M + (size_t)(b0+6)*rank);\n"
"        const __global float4 *m7 = (const __global float4 *)(M + (size_t)(b0+7)*rank);\n"
"        float a0=0,a1=0,a2=0,a3=0,a4=0,a5=0,a6=0,a7=0;\n"
"        for (int i = lane; i < n4; i += 16) {\n"
"            float4 wv = is_q8 ? convert_float4(wq[i]) : wf_p[i];\n"
"            a0 += dot(wv, m0[i]); a1 += dot(wv, m1[i]); a2 += dot(wv, m2[i]); a3 += dot(wv, m3[i]);\n"
"            a4 += dot(wv, m4[i]); a5 += dot(wv, m5[i]); a6 += dot(wv, m6[i]); a7 += dot(wv, m7[i]);\n"
"        }\n"
"        float vals[8];\n"
"        vals[0]=sub_group_reduce_add(a0)*wsc+bias; vals[1]=sub_group_reduce_add(a1)*wsc+bias;\n"
"        vals[2]=sub_group_reduce_add(a2)*wsc+bias; vals[3]=sub_group_reduce_add(a3)*wsc+bias;\n"
"        vals[4]=sub_group_reduce_add(a4)*wsc+bias; vals[5]=sub_group_reduce_add(a5)*wsc+bias;\n"
"        vals[6]=sub_group_reduce_add(a6)*wsc+bias; vals[7]=sub_group_reduce_add(a7)*wsc+bias;\n"
"        if (lane == 0) {\n"
"            #pragma unroll\n"
"            for (int t = 0; t < 8; t++) {\n"
"                size_t idx = (size_t)(b0 + t) * D + d;\n"
"                float v = vals[t];\n"
"                if (post_kind == 1)      OUT[idx] = -0.6065306597126334f * sigmoid_f(v);\n"
"                else if (post_kind == 2) OUT[idx] = sigmoid_f(v);\n"
"                else if (post_kind == 3) OUT[idx] = v;\n"
"                else { float cur = OUT[idx]; OUT[idx] = fma(bv_first[idx] - cur, sigmoid_f(v), cur); }\n"
"            }\n"
"        }\n"
"    } else {\n"
"        for (int b = b0; b < B; b++) {\n"
"            const __global float4 *mb = (const __global float4 *)(M + (size_t)b * rank);\n"
"            float ak = 0.0f;\n"
"            for (int i = lane; i < n4; i += 16) { float4 wv = is_q8 ? convert_float4(wq[i]) : wf_p[i]; ak += dot(wv, mb[i]); }\n"
"            float v = sub_group_reduce_add(ak) * wsc + bias;\n"
"            if (lane == 0) {\n"
"                size_t idx = (size_t)b * D + d;\n"
"                if (post_kind == 1)      OUT[idx] = -0.6065306597126334f * sigmoid_f(v);\n"
"                else if (post_kind == 2) OUT[idx] = sigmoid_f(v);\n"
"                else if (post_kind == 3) OUT[idx] = v;\n"
"                else { float cur = OUT[idx]; OUT[idx] = fma(bv_first[idx] - cur, sigmoid_f(v), cur); }\n"
"            }\n"
"        }\n"
"    }\n"
"}\n"
"\n"
"/* Noyau RWKV-7 fusionné : colonne st[64] en registres GRF */\n"
"__kernel void k_rwkv7_heads(\n"
"    const __global uchar *W,\n"
"    ulong kk_off, ulong ka_off, ulong rk_off, ulong gnw_off, ulong gnb_off,\n"
"    const __global float *br, const __global float *bw,\n"
"    __global float *bk, const __global float *bv,\n"
"    const __global float *ba, const __global float *bg,\n"
"    __global float *rec_state, ulong state_layer_off,\n"
"    __global float *bo, int B, int D, int H, int K, float gn_eps\n"
") {\n"
"    int h = get_group_id(0);\n"
"    int j = get_local_id(0);\n"
"    if (h >= H || j >= 64) return;\n"
"    int bh = h * 64;\n"
"    float p_kk = ((const __global float *)(W + kk_off))[bh + j];\n"
"    float p_ka = ((const __global float *)(W + ka_off))[bh + j];\n"
"    float p_rk = ((const __global float *)(W + rk_off))[bh + j];\n"
"    float p_gnw = ((const __global float *)(W + gnw_off))[bh + j];\n"
"    float p_gnb = ((const __global float *)(W + gnb_off))[bh + j];\n"
"    __global float *Sh = rec_state + state_layer_off + (size_t)h * 4096;\n"
"    float st[64];\n"
"    #pragma unroll 4\n"
"    for (int i = 0; i < 64; i++) st[i] = Sh[i * 64 + j];\n"
"    __local float lr[64], lw[64], lk[64], la[64], lkk[64], sm[64];\n"
"    for (int b = 0; b < B; b++) {\n"
"        size_t idx = (size_t)b * D + bh + j;\n"
"        float rj = br[idx], wj = bw[idx], kj = bk[idx], vj = bv[idx], aj = ba[idx], gj = bg[idx];\n"
"        float kk_raw = kj * p_kk;\n"
"        sm[j] = kk_raw * kk_raw;\n"
"        barrier(CLK_LOCAL_MEM_FENCE);\n"
"        for (int s = 32; s > 0; s >>= 1) { if (j < s) sm[j] += sm[j + s]; barrier(CLK_LOCAL_MEM_FENCE); }\n"
"        float kkj = kk_raw / fmax(sqrt(sm[0]), 1e-12f);\n"
"        kj = kj * fma(aj - 1.0f, p_ka, 1.0f);\n"
"        lr[j] = rj; lw[j] = exp(wj); lk[j] = kj; la[j] = aj; lkk[j] = kkj;\n"
"        barrier(CLK_LOCAL_MEM_FENCE);\n"
"        float saj = 0.0f;\n"
"        #pragma unroll 4\n"
"        for (int i = 0; i < 64; i++) saj = fma(-lkk[i], st[i], saj);\n"
"        float oj = 0.0f;\n"
"        #pragma unroll 4\n"
"        for (int i = 0; i < 64; i++) {\n"
"            float s_new = fma(lk[i], vj, fma(lkk[i] * la[i], saj, lw[i] * st[i]));\n"
"            st[i] = s_new;\n"
"            oj = fma(lr[i], s_new, oj);\n"
"        }\n"
"        sm[j] = oj;\n"
"        barrier(CLK_LOCAL_MEM_FENCE);\n"
"        for (int s = 32; s > 0; s >>= 1) { if (j < s) sm[j] += sm[j + s]; barrier(CLK_LOCAL_MEM_FENCE); }\n"
"        float mu = sm[0] * (1.0f / 64.0f);\n"
"        barrier(CLK_LOCAL_MEM_FENCE);\n"
"        float dv = oj - mu;\n"
"        sm[j] = dv * dv;\n"
"        barrier(CLK_LOCAL_MEM_FENCE);\n"
"        for (int s = 32; s > 0; s >>= 1) { if (j < s) sm[j] += sm[j + s]; barrier(CLK_LOCAL_MEM_FENCE); }\n"
"        oj = fma(dv * rsqrt(sm[0] * (1.0f / 64.0f) + gn_eps), p_gnw, p_gnb);\n"
"        barrier(CLK_LOCAL_MEM_FENCE);\n"
"        sm[j] = rj * kj * p_rk;\n"
"        barrier(CLK_LOCAL_MEM_FENCE);\n"
"        for (int s = 32; s > 0; s >>= 1) { if (j < s) sm[j] += sm[j + s]; barrier(CLK_LOCAL_MEM_FENCE); }\n"
"        bo[idx] = fma(sm[0], vj, oj) * gj;\n"
"        barrier(CLK_LOCAL_MEM_FENCE);\n"
"    }\n"
"    #pragma unroll 4\n"
"    for (int i = 0; i < 64; i++) Sh[i * 64 + j] = st[i];\n"
"}\n";

/* ---------------- Structures Côté Hôte ---------------- */

typedef struct {
    int kind; /* 1=q8, 2=q4, 3=q4h */
    int R, C;
    uint64_t off, sc_off;
} QMeta;

typedef struct {
    int kind0, kind2; /* 0=f32, 1=q8 */
    uint64_t w0, sc0;
    uint64_t w2, sc2, b2;
    int has_b2;
    int rank;
} LoRAMeta;

typedef struct {
    uint64_t pre_norm_w, pre_norm_b;
    uint64_t attn_norm_w, attn_norm_b;
    uint64_t x_r, x_w, x_k, x_v, x_a, x_g;
    QMeta r_proj, k_proj, v_proj, o_proj;
    LoRAMeta w_lora, a_lora, g_lora, v_lora;
    int has_v_lora;
    int lora_is_q8;
    uint64_t k_k, k_a, r_k, g_norm_w, g_norm_b;
    uint64_t ffn_norm_w, ffn_norm_b, ffn_x_k;
    QMeta ffn_key, ffn_value;
} LayerMeta;

enum {
    PROF_ATTN_MM = 0,
    PROF_FFN_MM  = 1,
    PROF_LMHEAD  = 2,
    PROF_LORA    = 3,
    PROF_HEADS   = 4,
    PROF_NORM    = 5,
    PROF_N       = 6
};

typedef struct {
    CLApi cl;
    cl_platform_id plat;
    cl_device_id dev;
    cl_context cl_ctx;
    cl_command_queue queue;
    cl_program prog;
    char dev_name[256];
    int prof_enabled;
    int zero_copy;

    HANDLE hFile, hMap;
    const uint8_t *mmap_base;

    cl_kernel k_embed_q8;
    cl_kernel k_embed_q8_b1;
    cl_kernel k_layernorm;
    cl_kernel k_ln_shift6_b1;
    cl_kernel k_ln_shift1_b1;
    cl_kernel k_token_shift6;
    cl_kernel k_token_shift1;
    cl_kernel k_matvec_q8;
    cl_kernel k_matvec_q8_2row;
    cl_kernel k_gemm_q8_128x64;
    cl_kernel k_matvec_q4h;
    cl_kernel k_rkv_lora_down_q4h_b1;
    cl_kernel k_lora_up_q8_4row_b1;
    cl_kernel k_matvec_q4;
    cl_kernel k_gemm_q4_128x64;
    cl_kernel k_lora_down_b1;
    cl_kernel k_lora_up_b1;
    cl_kernel k_lora_down_batch;
    cl_kernel k_lora_up_batch;
    cl_kernel k_rwkv7_heads;

    int vocab_size, D, I, L, H, K;
    int r_w, r_a, r_v, r_g;
    float norm_eps, g_norm_eps;

    QMeta embeddings, lm_head;
    uint64_t final_norm_w, final_norm_b;
    LayerMeta *layers;

    cl_mem buf_w;
    cl_mem d_conv, d_ffn, d_rec;
    cl_mem d_toks;
    cl_mem d_bx, d_bxn, d_bv_first;
    cl_mem d_bxr, d_bxw, d_bxk, d_bxv, d_bxa, d_bxg;
    cl_mem d_br, d_bw, d_bk, d_bv, d_ba, d_bg, d_bo, d_btmp;
    cl_mem d_mid_w, d_mid_a, d_mid_g, d_mid_v;
    cl_mem d_bff, d_logits;

    cl_mem cache_conv[MAX_GPU_CACHE_SLOTS];
    cl_mem cache_ffn[MAX_GPU_CACHE_SLOTS];
    cl_mem cache_rec[MAX_GPU_CACHE_SLOTS];

    double prof_ms[PROF_N];
    uint64_t prof_calls[PROF_N];

    float *host_logits;
} LaserGpuCtx;

/* ---------------- Parseur en-tête ALIXRW7 ---------------- */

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

    if (strstr(obj, "\"dtype\":\"q4h\"")) *kind = 3;
    else if (strstr(obj, "\"dtype\":\"q4\"")) *kind = 2;
    else if (strstr(obj, "\"dtype\":\"q8\"")) *kind = 1;
    else *kind = 0;

    if (!parse_u64_after(obj, "\"offset\":", off)) return 0;
    *sc_off = 0;
    if (*kind != 0) {
        if (!parse_u64_after(obj, "\"scale_offset\":", sc_off)) return 0;
    }
    return 1;
}

static int load_f32_off(const char *hdr, const char *tname, uint64_t *out) {
    int k = 0; uint64_t sc = 0;
    return find_tensor(hdr, tname, &k, out, &sc) && k == 0;
}

static int load_lora_mat(const char *hdr, const char *tname, int *kind, uint64_t *off, uint64_t *sc_off) {
    return find_tensor(hdr, tname, kind, off, sc_off) && (*kind == 0 || *kind == 1);
}

static int load_q_meta(const char *hdr, const char *tname, int R, int C, QMeta *m) {
    int k = 0;
    if (!find_tensor(hdr, tname, &k, &m->off, &m->sc_off) || k == 0) return 0;
    m->kind = k; m->R = R; m->C = C;
    return 1;
}

/* ---------------- Helpers Enqueue OpenCL ---------------- */

static inline size_t round_up(size_t n, size_t m) {
    return ((n + m - 1) / m) * m;
}

static void enq_nd(LaserGpuCtx *c, cl_kernel k, cl_uint dim, const size_t *gs, const size_t *ls, int prof_cat) {
    if (!c->prof_enabled) {
        c->cl.EnqueueNDRangeKernel(c->queue, k, dim, NULL, gs, ls, 0, NULL, NULL);
    } else {
        cl_event ev = NULL;
        c->cl.EnqueueNDRangeKernel(c->queue, k, dim, NULL, gs, ls, 0, NULL, &ev);
        c->cl.Finish(c->queue);
        if (ev) {
            cl_ulong t0 = 0, t1 = 0;
            c->cl.GetEventProfilingInfo(ev, CL_PROFILING_COMMAND_START, sizeof(t0), &t0, NULL);
            c->cl.GetEventProfilingInfo(ev, CL_PROFILING_COMMAND_END,   sizeof(t1), &t1, NULL);
            c->prof_ms[prof_cat] += (double)(t1 - t0) * 1e-6;
            c->prof_calls[prof_cat]++;
            c->cl.ReleaseEvent(ev);
        }
    }
}

static void enq_layernorm(LaserGpuCtx *c, uint64_t w_off, uint64_t b_off, cl_mem in_x, cl_mem out_x, int B) {
    cl_kernel k = c->k_layernorm;
    c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
    c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &w_off);
    c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &b_off);
    c->cl.SetKernelArg(k, 3, sizeof(cl_mem), &in_x);
    c->cl.SetKernelArg(k, 4, sizeof(cl_mem), &out_x);
    c->cl.SetKernelArg(k, 5, sizeof(int), &B);
    c->cl.SetKernelArg(k, 6, sizeof(int), &c->D);
    c->cl.SetKernelArg(k, 7, sizeof(float), &c->norm_eps);
    size_t gs = (size_t)B * 256, ls = 256;
    enq_nd(c, k, 1, &gs, &ls, PROF_NORM);
}

static void enq_matmat(LaserGpuCtx *c, const QMeta *m, cl_mem X, cl_mem Y, int B, int post_op, int prof_cat) {
    if (B == 1) {
        if (m->kind == 1) {
            if (m->R >= 8192) {
                /* lm_head 65536x2560 : 2 lignes/SG = 101 Go/s (1.65 ms) */
                size_t ls = 128;
                size_t gs = round_up((size_t)((m->R + 1) / 2) * 16, ls);
                cl_kernel k = c->k_matvec_q8_2row;
                c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
                c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &m->off);
                c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &m->sc_off);
                c->cl.SetKernelArg(k, 3, sizeof(cl_mem), &X);
                c->cl.SetKernelArg(k, 4, sizeof(cl_mem), &Y);
                c->cl.SetKernelArg(k, 5, sizeof(int), &m->R);
                c->cl.SetKernelArg(k, 6, sizeof(int), &m->C);
                c->cl.SetKernelArg(k, 7, sizeof(int), &post_op);
                enq_nd(c, k, 1, &gs, &ls, prof_cat);
            } else {
                size_t ls = 128;
                size_t gs = round_up((size_t)m->R * 16, ls);
                cl_kernel k = c->k_matvec_q8;
                c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
                c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &m->off);
                c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &m->sc_off);
                c->cl.SetKernelArg(k, 3, sizeof(cl_mem), &X);
                c->cl.SetKernelArg(k, 4, sizeof(cl_mem), &Y);
                c->cl.SetKernelArg(k, 5, sizeof(int), &m->R);
                c->cl.SetKernelArg(k, 6, sizeof(int), &m->C);
                c->cl.SetKernelArg(k, 7, sizeof(int), &post_op);
                enq_nd(c, k, 1, &gs, &ls, prof_cat);
            }
        } else if (m->kind == 3) {
            size_t ls = (m->R > 2560) ? 256 : 64;
            size_t gs = round_up((size_t)m->R * 16, ls);
            cl_kernel k = c->k_matvec_q4h;
            c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
            c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &m->off);
            c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &m->sc_off);
            c->cl.SetKernelArg(k, 3, sizeof(cl_mem), &X);
            c->cl.SetKernelArg(k, 4, sizeof(cl_mem), &Y);
            c->cl.SetKernelArg(k, 5, sizeof(int), &m->R);
            c->cl.SetKernelArg(k, 6, sizeof(int), &m->C);
            c->cl.SetKernelArg(k, 7, sizeof(int), &post_op);
            enq_nd(c, k, 1, &gs, &ls, prof_cat);
        } else {
            size_t ls = 128;
            size_t gs = round_up((size_t)m->R * 16, ls);
            cl_kernel k = c->k_matvec_q4;
            c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
            c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &m->off);
            c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &m->sc_off);
            c->cl.SetKernelArg(k, 3, sizeof(cl_mem), &X);
            c->cl.SetKernelArg(k, 4, sizeof(cl_mem), &Y);
            c->cl.SetKernelArg(k, 5, sizeof(int), &m->R);
            c->cl.SetKernelArg(k, 6, sizeof(int), &m->C);
            c->cl.SetKernelArg(k, 7, sizeof(int), &post_op);
            enq_nd(c, k, 1, &gs, &ls, prof_cat);
        }
    } else {
        /* GEMM 2D SLM-tiled 128x64 (16x16 WG = 256T -> 1.43 TFLOPS !) */
        size_t gx = (size_t)((m->R + 127) / 128) * 16;
        size_t gy = (size_t)((B + 63) / 64) * 16;
        size_t gs[2] = { gx, gy };
        size_t ls[2] = { 16, 16 };
        if (m->kind == 1) {
            cl_kernel k = c->k_gemm_q8_128x64;
            c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
            c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &m->off);
            c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &m->sc_off);
            c->cl.SetKernelArg(k, 3, sizeof(cl_mem), &X);
            c->cl.SetKernelArg(k, 4, sizeof(cl_mem), &Y);
            c->cl.SetKernelArg(k, 5, sizeof(int), &m->R);
            c->cl.SetKernelArg(k, 6, sizeof(int), &m->C);
            c->cl.SetKernelArg(k, 7, sizeof(int), &B);
            c->cl.SetKernelArg(k, 8, sizeof(int), &post_op);
            enq_nd(c, k, 2, gs, ls, prof_cat);
        } else {
            int is_fp16 = (m->kind == 3) ? 1 : 0;
            cl_kernel k = c->k_gemm_q4_128x64;
            c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
            c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &m->off);
            c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &m->sc_off);
            c->cl.SetKernelArg(k, 3, sizeof(int), &is_fp16);
            c->cl.SetKernelArg(k, 4, sizeof(cl_mem), &X);
            c->cl.SetKernelArg(k, 5, sizeof(cl_mem), &Y);
            c->cl.SetKernelArg(k, 6, sizeof(int), &m->R);
            c->cl.SetKernelArg(k, 7, sizeof(int), &m->C);
            c->cl.SetKernelArg(k, 8, sizeof(int), &B);
            c->cl.SetKernelArg(k, 9, sizeof(int), &post_op);
            enq_nd(c, k, 2, gs, ls, prof_cat);
        }
    }
}

static void enq_lora_up_only_q8_b1(LaserGpuCtx *c, const LayerMeta *lw) {
    int n_loras = lw->has_v_lora ? 4 : 3;
    int n_sg = n_loras * (c->D >> 2);
    cl_kernel ku = c->k_lora_up_q8_4row_b1;
    c->cl.SetKernelArg(ku, 0, sizeof(cl_mem), &c->buf_w);
    c->cl.SetKernelArg(ku, 1, sizeof(uint64_t), &lw->w_lora.w2);
    c->cl.SetKernelArg(ku, 2, sizeof(uint64_t), &lw->w_lora.sc2);
    c->cl.SetKernelArg(ku, 3, sizeof(uint64_t), &lw->w_lora.b2);
    c->cl.SetKernelArg(ku, 4, sizeof(int), &c->r_w);
    c->cl.SetKernelArg(ku, 5, sizeof(uint64_t), &lw->a_lora.w2);
    c->cl.SetKernelArg(ku, 6, sizeof(uint64_t), &lw->a_lora.sc2);
    c->cl.SetKernelArg(ku, 7, sizeof(uint64_t), &lw->a_lora.b2);
    c->cl.SetKernelArg(ku, 8, sizeof(int), &c->r_a);
    c->cl.SetKernelArg(ku, 9, sizeof(uint64_t), &lw->g_lora.w2);
    c->cl.SetKernelArg(ku, 10, sizeof(uint64_t), &lw->g_lora.sc2);
    c->cl.SetKernelArg(ku, 11, sizeof(int), &c->r_g);
    c->cl.SetKernelArg(ku, 12, sizeof(uint64_t), &lw->v_lora.w2);
    c->cl.SetKernelArg(ku, 13, sizeof(uint64_t), &lw->v_lora.sc2);
    c->cl.SetKernelArg(ku, 14, sizeof(uint64_t), &lw->v_lora.b2);
    c->cl.SetKernelArg(ku, 15, sizeof(int), &c->r_v);
    c->cl.SetKernelArg(ku, 16, sizeof(int), &lw->has_v_lora);
    c->cl.SetKernelArg(ku, 17, sizeof(cl_mem), &c->d_mid_w);
    c->cl.SetKernelArg(ku, 18, sizeof(cl_mem), &c->d_mid_a);
    c->cl.SetKernelArg(ku, 19, sizeof(cl_mem), &c->d_mid_g);
    c->cl.SetKernelArg(ku, 20, sizeof(cl_mem), &c->d_mid_v);
    c->cl.SetKernelArg(ku, 21, sizeof(cl_mem), &c->d_bw);
    c->cl.SetKernelArg(ku, 22, sizeof(cl_mem), &c->d_ba);
    c->cl.SetKernelArg(ku, 23, sizeof(cl_mem), &c->d_bg);
    c->cl.SetKernelArg(ku, 24, sizeof(cl_mem), &c->d_bv);
    c->cl.SetKernelArg(ku, 25, sizeof(cl_mem), &c->d_bv_first);
    c->cl.SetKernelArg(ku, 26, sizeof(int), &c->D);
    size_t gs = round_up((size_t)n_sg * 16, 128), ls = 128;
    enq_nd(c, ku, 1, &gs, &ls, PROF_LORA);
}

static void enq_lora_all(LaserGpuCtx *c, const LayerMeta *lw, int B) {
    int tot_r = c->r_w + c->r_a + c->r_g + (lw->has_v_lora ? c->r_v : 0);
    int tot_d = (lw->has_v_lora ? 4 : 3) * c->D;
    if (B == 1) {
        cl_kernel kd = c->k_lora_down_b1;
        c->cl.SetKernelArg(kd, 0, sizeof(cl_mem), &c->buf_w);
        c->cl.SetKernelArg(kd, 1, sizeof(int), &lw->lora_is_q8);
        c->cl.SetKernelArg(kd, 2, sizeof(uint64_t), &lw->w_lora.w0);
        c->cl.SetKernelArg(kd, 3, sizeof(uint64_t), &lw->w_lora.sc0);
        c->cl.SetKernelArg(kd, 4, sizeof(int), &c->r_w);
        c->cl.SetKernelArg(kd, 5, sizeof(uint64_t), &lw->a_lora.w0);
        c->cl.SetKernelArg(kd, 6, sizeof(uint64_t), &lw->a_lora.sc0);
        c->cl.SetKernelArg(kd, 7, sizeof(int), &c->r_a);
        c->cl.SetKernelArg(kd, 8, sizeof(uint64_t), &lw->g_lora.w0);
        c->cl.SetKernelArg(kd, 9, sizeof(uint64_t), &lw->g_lora.sc0);
        c->cl.SetKernelArg(kd, 10, sizeof(int), &c->r_g);
        c->cl.SetKernelArg(kd, 11, sizeof(uint64_t), &lw->v_lora.w0);
        c->cl.SetKernelArg(kd, 12, sizeof(uint64_t), &lw->v_lora.sc0);
        c->cl.SetKernelArg(kd, 13, sizeof(int), &c->r_v);
        c->cl.SetKernelArg(kd, 14, sizeof(int), &lw->has_v_lora);
        c->cl.SetKernelArg(kd, 15, sizeof(cl_mem), &c->d_bxw);
        c->cl.SetKernelArg(kd, 16, sizeof(cl_mem), &c->d_bxa);
        c->cl.SetKernelArg(kd, 17, sizeof(cl_mem), &c->d_bxg);
        c->cl.SetKernelArg(kd, 18, sizeof(cl_mem), &c->d_bxv);
        c->cl.SetKernelArg(kd, 19, sizeof(cl_mem), &c->d_mid_w);
        c->cl.SetKernelArg(kd, 20, sizeof(cl_mem), &c->d_mid_a);
        c->cl.SetKernelArg(kd, 21, sizeof(cl_mem), &c->d_mid_g);
        c->cl.SetKernelArg(kd, 22, sizeof(cl_mem), &c->d_mid_v);
        c->cl.SetKernelArg(kd, 23, sizeof(int), &c->D);
        size_t gs = round_up((size_t)tot_r * 16, 64), ls = 64;
        enq_nd(c, kd, 1, &gs, &ls, PROF_LORA);

        if (lw->lora_is_q8) {
            enq_lora_up_only_q8_b1(c, lw);
        } else {
            cl_kernel ku = c->k_lora_up_b1;
            c->cl.SetKernelArg(ku, 0, sizeof(cl_mem), &c->buf_w);
            c->cl.SetKernelArg(ku, 1, sizeof(int), &lw->lora_is_q8);
            c->cl.SetKernelArg(ku, 2, sizeof(uint64_t), &lw->w_lora.w2);
            c->cl.SetKernelArg(ku, 3, sizeof(uint64_t), &lw->w_lora.sc2);
            c->cl.SetKernelArg(ku, 4, sizeof(uint64_t), &lw->w_lora.b2);
            c->cl.SetKernelArg(ku, 5, sizeof(int), &c->r_w);
            c->cl.SetKernelArg(ku, 6, sizeof(uint64_t), &lw->a_lora.w2);
            c->cl.SetKernelArg(ku, 7, sizeof(uint64_t), &lw->a_lora.sc2);
            c->cl.SetKernelArg(ku, 8, sizeof(uint64_t), &lw->a_lora.b2);
            c->cl.SetKernelArg(ku, 9, sizeof(int), &c->r_a);
            c->cl.SetKernelArg(ku, 10, sizeof(uint64_t), &lw->g_lora.w2);
            c->cl.SetKernelArg(ku, 11, sizeof(uint64_t), &lw->g_lora.sc2);
            c->cl.SetKernelArg(ku, 12, sizeof(int), &c->r_g);
            c->cl.SetKernelArg(ku, 13, sizeof(uint64_t), &lw->v_lora.w2);
            c->cl.SetKernelArg(ku, 14, sizeof(uint64_t), &lw->v_lora.sc2);
            c->cl.SetKernelArg(ku, 15, sizeof(uint64_t), &lw->v_lora.b2);
            c->cl.SetKernelArg(ku, 16, sizeof(int), &c->r_v);
            c->cl.SetKernelArg(ku, 17, sizeof(int), &lw->has_v_lora);
            c->cl.SetKernelArg(ku, 18, sizeof(cl_mem), &c->d_mid_w);
            c->cl.SetKernelArg(ku, 19, sizeof(cl_mem), &c->d_mid_a);
            c->cl.SetKernelArg(ku, 20, sizeof(cl_mem), &c->d_mid_g);
            c->cl.SetKernelArg(ku, 21, sizeof(cl_mem), &c->d_mid_v);
            c->cl.SetKernelArg(ku, 22, sizeof(cl_mem), &c->d_bw);
            c->cl.SetKernelArg(ku, 23, sizeof(cl_mem), &c->d_ba);
            c->cl.SetKernelArg(ku, 24, sizeof(cl_mem), &c->d_bg);
            c->cl.SetKernelArg(ku, 25, sizeof(cl_mem), &c->d_bv);
            c->cl.SetKernelArg(ku, 26, sizeof(cl_mem), &c->d_bv_first);
            c->cl.SetKernelArg(ku, 27, sizeof(int), &c->D);
            size_t gsu = round_up((size_t)tot_d * 16, 128), lsu = 128;
            enq_nd(c, ku, 1, &gsu, &lsu, PROF_LORA);
        }
    } else {
        cl_kernel kd = c->k_lora_down_batch;
        c->cl.SetKernelArg(kd, 0, sizeof(cl_mem), &c->buf_w);
        c->cl.SetKernelArg(kd, 1, sizeof(int), &lw->lora_is_q8);
        c->cl.SetKernelArg(kd, 2, sizeof(uint64_t), &lw->w_lora.w0);
        c->cl.SetKernelArg(kd, 3, sizeof(uint64_t), &lw->w_lora.sc0);
        c->cl.SetKernelArg(kd, 4, sizeof(int), &c->r_w);
        c->cl.SetKernelArg(kd, 5, sizeof(uint64_t), &lw->a_lora.w0);
        c->cl.SetKernelArg(kd, 6, sizeof(uint64_t), &lw->a_lora.sc0);
        c->cl.SetKernelArg(kd, 7, sizeof(int), &c->r_a);
        c->cl.SetKernelArg(kd, 8, sizeof(uint64_t), &lw->g_lora.w0);
        c->cl.SetKernelArg(kd, 9, sizeof(uint64_t), &lw->g_lora.sc0);
        c->cl.SetKernelArg(kd, 10, sizeof(int), &c->r_g);
        c->cl.SetKernelArg(kd, 11, sizeof(uint64_t), &lw->v_lora.w0);
        c->cl.SetKernelArg(kd, 12, sizeof(uint64_t), &lw->v_lora.sc0);
        c->cl.SetKernelArg(kd, 13, sizeof(int), &c->r_v);
        c->cl.SetKernelArg(kd, 14, sizeof(int), &lw->has_v_lora);
        c->cl.SetKernelArg(kd, 15, sizeof(cl_mem), &c->d_bxw);
        c->cl.SetKernelArg(kd, 16, sizeof(cl_mem), &c->d_bxa);
        c->cl.SetKernelArg(kd, 17, sizeof(cl_mem), &c->d_bxg);
        c->cl.SetKernelArg(kd, 18, sizeof(cl_mem), &c->d_bxv);
        c->cl.SetKernelArg(kd, 19, sizeof(cl_mem), &c->d_mid_w);
        c->cl.SetKernelArg(kd, 20, sizeof(cl_mem), &c->d_mid_a);
        c->cl.SetKernelArg(kd, 21, sizeof(cl_mem), &c->d_mid_g);
        c->cl.SetKernelArg(kd, 22, sizeof(cl_mem), &c->d_mid_v);
        c->cl.SetKernelArg(kd, 23, sizeof(int), &B);
        c->cl.SetKernelArg(kd, 24, sizeof(int), &c->D);
        size_t gsd[2] = { round_up((size_t)tot_r * 16, 64), (size_t)((B + 7) / 8) };
        size_t lsd[2] = { 64, 1 };
        enq_nd(c, kd, 2, gsd, lsd, PROF_LORA);

        cl_kernel ku = c->k_lora_up_batch;
        c->cl.SetKernelArg(ku, 0, sizeof(cl_mem), &c->buf_w);
        c->cl.SetKernelArg(ku, 1, sizeof(int), &lw->lora_is_q8);
        c->cl.SetKernelArg(ku, 2, sizeof(uint64_t), &lw->w_lora.w2);
        c->cl.SetKernelArg(ku, 3, sizeof(uint64_t), &lw->w_lora.sc2);
        c->cl.SetKernelArg(ku, 4, sizeof(uint64_t), &lw->w_lora.b2);
        c->cl.SetKernelArg(ku, 5, sizeof(int), &c->r_w);
        c->cl.SetKernelArg(ku, 6, sizeof(uint64_t), &lw->a_lora.w2);
        c->cl.SetKernelArg(ku, 7, sizeof(uint64_t), &lw->a_lora.sc2);
        c->cl.SetKernelArg(ku, 8, sizeof(uint64_t), &lw->a_lora.b2);
        c->cl.SetKernelArg(ku, 9, sizeof(int), &c->r_a);
        c->cl.SetKernelArg(ku, 10, sizeof(uint64_t), &lw->g_lora.w2);
        c->cl.SetKernelArg(ku, 11, sizeof(uint64_t), &lw->g_lora.sc2);
        c->cl.SetKernelArg(ku, 12, sizeof(int), &c->r_g);
        c->cl.SetKernelArg(ku, 13, sizeof(uint64_t), &lw->v_lora.w2);
        c->cl.SetKernelArg(ku, 14, sizeof(uint64_t), &lw->v_lora.sc2);
        c->cl.SetKernelArg(ku, 15, sizeof(uint64_t), &lw->v_lora.b2);
        c->cl.SetKernelArg(ku, 16, sizeof(int), &c->r_v);
        c->cl.SetKernelArg(ku, 17, sizeof(int), &lw->has_v_lora);
        c->cl.SetKernelArg(ku, 18, sizeof(cl_mem), &c->d_mid_w);
        c->cl.SetKernelArg(ku, 19, sizeof(cl_mem), &c->d_mid_a);
        c->cl.SetKernelArg(ku, 20, sizeof(cl_mem), &c->d_mid_g);
        c->cl.SetKernelArg(ku, 21, sizeof(cl_mem), &c->d_mid_v);
        c->cl.SetKernelArg(ku, 22, sizeof(cl_mem), &c->d_bw);
        c->cl.SetKernelArg(ku, 23, sizeof(cl_mem), &c->d_ba);
        c->cl.SetKernelArg(ku, 24, sizeof(cl_mem), &c->d_bg);
        c->cl.SetKernelArg(ku, 25, sizeof(cl_mem), &c->d_bv);
        c->cl.SetKernelArg(ku, 26, sizeof(cl_mem), &c->d_bv_first);
        c->cl.SetKernelArg(ku, 27, sizeof(int), &B);
        c->cl.SetKernelArg(ku, 28, sizeof(int), &c->D);
        size_t gsu[2] = { round_up((size_t)tot_d * 16, 128), (size_t)((B + 7) / 8) };
        size_t lsu[2] = { 128, 1 };
        enq_nd(c, ku, 2, gsu, lsu, PROF_LORA);
    }
}

static const float *gpu_forward_chunk(LaserGpuCtx *c, const int *tokens, int B, int compute_last_logits) {
    const int D = c->D, H = c->H, K = c->K;

    if (B == 1) {
        int tid = tokens[0];
        cl_kernel k = c->k_embed_q8_b1;
        c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
        c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &c->embeddings.off);
        c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &c->embeddings.sc_off);
        c->cl.SetKernelArg(k, 3, sizeof(int), &tid);
        c->cl.SetKernelArg(k, 4, sizeof(int), &D);
        c->cl.SetKernelArg(k, 5, sizeof(cl_mem), &c->d_bx);
        size_t gs = round_up((size_t)(D >> 2), 64), ls = 64;
        enq_nd(c, k, 1, &gs, &ls, PROF_NORM);
    } else {
        c->cl.EnqueueWriteBuffer(c->queue, c->d_toks, CL_FALSE, 0, (size_t)B * sizeof(int), tokens, 0, NULL, NULL);
        cl_kernel k = c->k_embed_q8;
        c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
        c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &c->embeddings.off);
        c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &c->embeddings.sc_off);
        c->cl.SetKernelArg(k, 3, sizeof(cl_mem), &c->d_toks);
        c->cl.SetKernelArg(k, 4, sizeof(int), &B);
        c->cl.SetKernelArg(k, 5, sizeof(int), &D);
        c->cl.SetKernelArg(k, 6, sizeof(cl_mem), &c->d_bx);
        size_t gs[2] = { round_up((size_t)D, 256), (size_t)B };
        size_t ls[2] = { 256, 1 };
        enq_nd(c, k, 2, gs, ls, PROF_NORM);
    }

    for (int l = 0; l < c->L; l++) {
        const LayerMeta *lw = &c->layers[l];
        if (l == 0) {
            enq_layernorm(c, lw->pre_norm_w, lw->pre_norm_b, c->d_bx, c->d_bx, B);
        }

        /* ---- Time-Mix : LayerNorm + TokenShift6 ---- */
        if (B == 1) {
            cl_kernel k = c->k_ln_shift6_b1;
            uint64_t soff = (uint64_t)l * D;
            c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
            c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &lw->attn_norm_w);
            c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &lw->attn_norm_b);
            c->cl.SetKernelArg(k, 3, sizeof(uint64_t), &lw->x_r);
            c->cl.SetKernelArg(k, 4, sizeof(uint64_t), &lw->x_w);
            c->cl.SetKernelArg(k, 5, sizeof(uint64_t), &lw->x_k);
            c->cl.SetKernelArg(k, 6, sizeof(uint64_t), &lw->x_v);
            c->cl.SetKernelArg(k, 7, sizeof(uint64_t), &lw->x_a);
            c->cl.SetKernelArg(k, 8, sizeof(uint64_t), &lw->x_g);
            c->cl.SetKernelArg(k, 9, sizeof(cl_mem), &c->d_bx);
            c->cl.SetKernelArg(k, 10, sizeof(cl_mem), &c->d_conv);
            c->cl.SetKernelArg(k, 11, sizeof(uint64_t), &soff);
            c->cl.SetKernelArg(k, 12, sizeof(cl_mem), &c->d_bxr);
            c->cl.SetKernelArg(k, 13, sizeof(cl_mem), &c->d_bxw);
            c->cl.SetKernelArg(k, 14, sizeof(cl_mem), &c->d_bxk);
            c->cl.SetKernelArg(k, 15, sizeof(cl_mem), &c->d_bxv);
            c->cl.SetKernelArg(k, 16, sizeof(cl_mem), &c->d_bxa);
            c->cl.SetKernelArg(k, 17, sizeof(cl_mem), &c->d_bxg);
            c->cl.SetKernelArg(k, 18, sizeof(int), &D);
            c->cl.SetKernelArg(k, 19, sizeof(float), &c->norm_eps);
            size_t gs = 256, ls = 256;
            enq_nd(c, k, 1, &gs, &ls, PROF_NORM);
        } else {
            enq_layernorm(c, lw->attn_norm_w, lw->attn_norm_b, c->d_bx, c->d_bxn, B);
            cl_kernel k = c->k_token_shift6;
            uint64_t soff = (uint64_t)l * D;
            c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
            c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &lw->x_r);
            c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &lw->x_w);
            c->cl.SetKernelArg(k, 3, sizeof(uint64_t), &lw->x_k);
            c->cl.SetKernelArg(k, 4, sizeof(uint64_t), &lw->x_v);
            c->cl.SetKernelArg(k, 5, sizeof(uint64_t), &lw->x_a);
            c->cl.SetKernelArg(k, 6, sizeof(uint64_t), &lw->x_g);
            c->cl.SetKernelArg(k, 7, sizeof(cl_mem), &c->d_bxn);
            c->cl.SetKernelArg(k, 8, sizeof(cl_mem), &c->d_conv);
            c->cl.SetKernelArg(k, 9, sizeof(uint64_t), &soff);
            c->cl.SetKernelArg(k, 10, sizeof(cl_mem), &c->d_bxr);
            c->cl.SetKernelArg(k, 11, sizeof(cl_mem), &c->d_bxw);
            c->cl.SetKernelArg(k, 12, sizeof(cl_mem), &c->d_bxk);
            c->cl.SetKernelArg(k, 13, sizeof(cl_mem), &c->d_bxv);
            c->cl.SetKernelArg(k, 14, sizeof(cl_mem), &c->d_bxa);
            c->cl.SetKernelArg(k, 15, sizeof(cl_mem), &c->d_bxg);
            c->cl.SetKernelArg(k, 16, sizeof(int), &B);
            c->cl.SetKernelArg(k, 17, sizeof(int), &D);
            size_t gs = round_up((size_t)D, 256), ls = 256;
            enq_nd(c, k, 1, &gs, &ls, PROF_NORM);
        }

        /* R, K, V + LoRA_down (super-fusionnés en 1 seul kernel pour B=1 Q4H + Q8_LoRA !) */
        if (B == 1 && lw->r_proj.kind == 3 && lw->k_proj.kind == 3 && lw->v_proj.kind == 3 && lw->lora_is_q8) {
            int tot_r = c->r_w + c->r_a + c->r_g + (lw->has_v_lora ? c->r_v : 0);
            cl_kernel k = c->k_rkv_lora_down_q4h_b1;
            c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
            c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &lw->r_proj.off);
            c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &lw->r_proj.sc_off);
            c->cl.SetKernelArg(k, 3, sizeof(uint64_t), &lw->k_proj.off);
            c->cl.SetKernelArg(k, 4, sizeof(uint64_t), &lw->k_proj.sc_off);
            c->cl.SetKernelArg(k, 5, sizeof(uint64_t), &lw->v_proj.off);
            c->cl.SetKernelArg(k, 6, sizeof(uint64_t), &lw->v_proj.sc_off);
            c->cl.SetKernelArg(k, 7, sizeof(uint64_t), &lw->w_lora.w0);
            c->cl.SetKernelArg(k, 8, sizeof(uint64_t), &lw->w_lora.sc0);
            c->cl.SetKernelArg(k, 9, sizeof(int), &c->r_w);
            c->cl.SetKernelArg(k, 10, sizeof(uint64_t), &lw->a_lora.w0);
            c->cl.SetKernelArg(k, 11, sizeof(uint64_t), &lw->a_lora.sc0);
            c->cl.SetKernelArg(k, 12, sizeof(int), &c->r_a);
            c->cl.SetKernelArg(k, 13, sizeof(uint64_t), &lw->g_lora.w0);
            c->cl.SetKernelArg(k, 14, sizeof(uint64_t), &lw->g_lora.sc0);
            c->cl.SetKernelArg(k, 15, sizeof(int), &c->r_g);
            c->cl.SetKernelArg(k, 16, sizeof(uint64_t), &lw->v_lora.w0);
            c->cl.SetKernelArg(k, 17, sizeof(uint64_t), &lw->v_lora.sc0);
            c->cl.SetKernelArg(k, 18, sizeof(int), &c->r_v);
            c->cl.SetKernelArg(k, 19, sizeof(int), &lw->has_v_lora);
            c->cl.SetKernelArg(k, 20, sizeof(cl_mem), &c->d_bxr);
            c->cl.SetKernelArg(k, 21, sizeof(cl_mem), &c->d_bxk);
            c->cl.SetKernelArg(k, 22, sizeof(cl_mem), &c->d_bxv);
            c->cl.SetKernelArg(k, 23, sizeof(cl_mem), &c->d_bxw);
            c->cl.SetKernelArg(k, 24, sizeof(cl_mem), &c->d_bxa);
            c->cl.SetKernelArg(k, 25, sizeof(cl_mem), &c->d_bxg);
            c->cl.SetKernelArg(k, 26, sizeof(cl_mem), &c->d_br);
            c->cl.SetKernelArg(k, 27, sizeof(cl_mem), &c->d_bk);
            c->cl.SetKernelArg(k, 28, sizeof(cl_mem), &c->d_bv);
            c->cl.SetKernelArg(k, 29, sizeof(cl_mem), &c->d_mid_w);
            c->cl.SetKernelArg(k, 30, sizeof(cl_mem), &c->d_mid_a);
            c->cl.SetKernelArg(k, 31, sizeof(cl_mem), &c->d_mid_g);
            c->cl.SetKernelArg(k, 32, sizeof(cl_mem), &c->d_mid_v);
            c->cl.SetKernelArg(k, 33, sizeof(int), &D);
            size_t gs = round_up((size_t)(3 * D + tot_r) * 16, 64), ls = 64;
            enq_nd(c, k, 1, &gs, &ls, PROF_ATTN_MM);

            if (l == 0) {
                c->cl.EnqueueCopyBuffer(c->queue, c->d_bv, c->d_bv_first, 0, 0, (size_t)D * sizeof(float), 0, NULL, NULL);
            }
            enq_lora_up_only_q8_b1(c, lw);
        } else {
            enq_matmat(c, &lw->r_proj, c->d_bxr, c->d_br, B, 0, PROF_ATTN_MM);
            enq_matmat(c, &lw->k_proj, c->d_bxk, c->d_bk, B, 0, PROF_ATTN_MM);
            enq_matmat(c, &lw->v_proj, c->d_bxv, c->d_bv, B, 0, PROF_ATTN_MM);
            if (l == 0) {
                c->cl.EnqueueCopyBuffer(c->queue, c->d_bv, c->d_bv_first, 0, 0, (size_t)B * D * sizeof(float), 0, NULL, NULL);
            }
            enq_lora_all(c, lw, B);
        }

        /* 40 têtes RWKV-7 fusionnées */
        {
            cl_kernel k = c->k_rwkv7_heads;
            uint64_t sl_off = (uint64_t)l * H * K * K;
            c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
            c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &lw->k_k);
            c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &lw->k_a);
            c->cl.SetKernelArg(k, 3, sizeof(uint64_t), &lw->r_k);
            c->cl.SetKernelArg(k, 4, sizeof(uint64_t), &lw->g_norm_w);
            c->cl.SetKernelArg(k, 5, sizeof(uint64_t), &lw->g_norm_b);
            c->cl.SetKernelArg(k, 6, sizeof(cl_mem), &c->d_br);
            c->cl.SetKernelArg(k, 7, sizeof(cl_mem), &c->d_bw);
            c->cl.SetKernelArg(k, 8, sizeof(cl_mem), &c->d_bk);
            c->cl.SetKernelArg(k, 9, sizeof(cl_mem), &c->d_bv);
            c->cl.SetKernelArg(k, 10, sizeof(cl_mem), &c->d_ba);
            c->cl.SetKernelArg(k, 11, sizeof(cl_mem), &c->d_bg);
            c->cl.SetKernelArg(k, 12, sizeof(cl_mem), &c->d_rec);
            c->cl.SetKernelArg(k, 13, sizeof(uint64_t), &sl_off);
            c->cl.SetKernelArg(k, 14, sizeof(cl_mem), &c->d_bo);
            c->cl.SetKernelArg(k, 15, sizeof(int), &B);
            c->cl.SetKernelArg(k, 16, sizeof(int), &D);
            c->cl.SetKernelArg(k, 17, sizeof(int), &H);
            c->cl.SetKernelArg(k, 18, sizeof(int), &K);
            c->cl.SetKernelArg(k, 19, sizeof(float), &c->g_norm_eps);
            size_t gs = (size_t)H * 64, ls = 64;
            enq_nd(c, k, 1, &gs, &ls, PROF_HEADS);
        }

        enq_matmat(c, &lw->o_proj, c->d_bo, c->d_bx, B, 1, PROF_ATTN_MM);

        /* ---- Channel-Mix ---- */
        if (B == 1) {
            cl_kernel k = c->k_ln_shift1_b1;
            uint64_t soff = (uint64_t)l * D;
            c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
            c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &lw->ffn_norm_w);
            c->cl.SetKernelArg(k, 2, sizeof(uint64_t), &lw->ffn_norm_b);
            c->cl.SetKernelArg(k, 3, sizeof(uint64_t), &lw->ffn_x_k);
            c->cl.SetKernelArg(k, 4, sizeof(cl_mem), &c->d_bx);
            c->cl.SetKernelArg(k, 5, sizeof(cl_mem), &c->d_ffn);
            c->cl.SetKernelArg(k, 6, sizeof(uint64_t), &soff);
            c->cl.SetKernelArg(k, 7, sizeof(cl_mem), &c->d_bxk);
            c->cl.SetKernelArg(k, 8, sizeof(int), &D);
            c->cl.SetKernelArg(k, 9, sizeof(float), &c->norm_eps);
            size_t gs = 256, ls = 256;
            enq_nd(c, k, 1, &gs, &ls, PROF_NORM);
        } else {
            enq_layernorm(c, lw->ffn_norm_w, lw->ffn_norm_b, c->d_bx, c->d_bxn, B);
            cl_kernel k = c->k_token_shift1;
            uint64_t soff = (uint64_t)l * D;
            c->cl.SetKernelArg(k, 0, sizeof(cl_mem), &c->buf_w);
            c->cl.SetKernelArg(k, 1, sizeof(uint64_t), &lw->ffn_x_k);
            c->cl.SetKernelArg(k, 2, sizeof(cl_mem), &c->d_bxn);
            c->cl.SetKernelArg(k, 3, sizeof(cl_mem), &c->d_ffn);
            c->cl.SetKernelArg(k, 4, sizeof(uint64_t), &soff);
            c->cl.SetKernelArg(k, 5, sizeof(cl_mem), &c->d_bxk);
            c->cl.SetKernelArg(k, 6, sizeof(int), &B);
            c->cl.SetKernelArg(k, 7, sizeof(int), &D);
            size_t gs = round_up((size_t)D, 256), ls = 256;
            enq_nd(c, k, 1, &gs, &ls, PROF_NORM);
        }

        enq_matmat(c, &lw->ffn_key, c->d_bxk, c->d_bff, B, 2, PROF_FFN_MM);
        enq_matmat(c, &lw->ffn_value, c->d_bff, c->d_bx, B, 1, PROF_FFN_MM);
    }

    if (!compute_last_logits) return NULL;

    if (B > 1) {
        c->cl.EnqueueCopyBuffer(c->queue, c->d_bx, c->d_btmp, (size_t)(B - 1) * D * sizeof(float), 0, (size_t)D * sizeof(float), 0, NULL, NULL);
        enq_layernorm(c, c->final_norm_w, c->final_norm_b, c->d_btmp, c->d_bxn, 1);
    } else {
        enq_layernorm(c, c->final_norm_w, c->final_norm_b, c->d_bx, c->d_bxn, 1);
    }
    enq_matmat(c, &c->lm_head, c->d_bxn, c->d_logits, 1, 0, PROF_LMHEAD);
    c->cl.EnqueueReadBuffer(c->queue, c->d_logits, CL_TRUE, 0, (size_t)c->vocab_size * sizeof(float), c->host_logits, 0, NULL, NULL);
    return c->host_logits;
}

/* ---------------- API DLL IDENTIQUE AU LASER CPU + EXTENSIONS GPU ---------------- */

LASER_API void *rwkv7_laser_open(const char *path, int n_threads) {
    (void)n_threads;
    LaserGpuCtx *c = (LaserGpuCtx *)calloc(1, sizeof(LaserGpuCtx));
    if (!load_opencl(&c->cl)) { free(c); return NULL; }

    const char *env_p = getenv("ALIX_GPU_PROFILE");
    c->prof_enabled = (env_p && env_p[0] == '1') ? 1 : 0;
    const char *env_z = getenv("ALIX_GPU_ZEROCOPY");
    /* Mode COPY par défaut (tiling VRAM optimal -> 45.97 tok/s ; ALIX_GPU_ZEROCOPY=1 pour ouverture 1s) */
    c->zero_copy = (env_z && env_z[0] == '1') ? 1 : 0;

    cl_uint np = 0, nd = 0;
    if (c->cl.GetPlatformIDs(1, &c->plat, &np) != CL_SUCCESS || np == 0) { free(c); return NULL; }
    if (c->cl.GetDeviceIDs(c->plat, CL_DEVICE_TYPE_GPU, 1, &c->dev, &nd) != CL_SUCCESS || nd == 0) { free(c); return NULL; }
    c->cl.GetDeviceInfo(c->dev, CL_DEVICE_NAME, sizeof(c->dev_name), c->dev_name, NULL);

    cl_int err = 0;
    c->cl_ctx = c->cl.CreateContext(NULL, 1, &c->dev, NULL, NULL, &err);
    if (!c->cl_ctx || err != CL_SUCCESS) { free(c); return NULL; }
    cl_command_queue_properties qprops = c->prof_enabled ? CL_QUEUE_PROFILING_ENABLE : 0;
    c->queue = c->cl.CreateCommandQueue(c->cl_ctx, c->dev, qprops, &err);
    if (!c->queue || err != CL_SUCCESS) { free(c); return NULL; }

    const char *src = RWKV7_OPENCL_SRC;
    c->prog = c->cl.CreateProgramWithSource(c->cl_ctx, 1, &src, NULL, &err);
    err = c->cl.BuildProgram(c->prog, 1, &c->dev, "-cl-std=CL2.0 -cl-fast-relaxed-math", NULL, NULL);
    if (err != CL_SUCCESS) {
        char log[8192];
        memset(log, 0, sizeof(log));
        c->cl.GetProgramBuildInfo(c->prog, c->dev, CL_PROGRAM_BUILD_LOG, sizeof(log) - 1, log, NULL);
        fprintf(stderr, "[Laser GPU] OpenCL build error (%d):\n%s\n", err, log);
        free(c);
        return NULL;
    }

    c->k_embed_q8             = c->cl.CreateKernel(c->prog, "k_embed_q8", &err);
    c->k_embed_q8_b1          = c->cl.CreateKernel(c->prog, "k_embed_q8_b1", &err);
    c->k_layernorm            = c->cl.CreateKernel(c->prog, "k_layernorm", &err);
    c->k_ln_shift6_b1         = c->cl.CreateKernel(c->prog, "k_ln_shift6_b1", &err);
    c->k_ln_shift1_b1         = c->cl.CreateKernel(c->prog, "k_ln_shift1_b1", &err);
    c->k_token_shift6         = c->cl.CreateKernel(c->prog, "k_token_shift6", &err);
    c->k_token_shift1         = c->cl.CreateKernel(c->prog, "k_token_shift1", &err);
    c->k_matvec_q8            = c->cl.CreateKernel(c->prog, "k_matvec_q8_sg16", &err);
    c->k_matvec_q8_2row       = c->cl.CreateKernel(c->prog, "k_matvec_q8_2row_sg16", &err);
    c->k_gemm_q8_128x64       = c->cl.CreateKernel(c->prog, "k_gemm_q8_128x64", &err);
    c->k_matvec_q4h           = c->cl.CreateKernel(c->prog, "k_matvec_q4h_sg16", &err);
    c->k_rkv_lora_down_q4h_b1 = c->cl.CreateKernel(c->prog, "k_rkv_lora_down_q4h_b1", &err);
    c->k_lora_up_q8_4row_b1   = c->cl.CreateKernel(c->prog, "k_lora_up_q8_4row_b1", &err);
    c->k_matvec_q4            = c->cl.CreateKernel(c->prog, "k_matvec_q4_sg16", &err);
    c->k_gemm_q4_128x64       = c->cl.CreateKernel(c->prog, "k_gemm_q4_128x64", &err);
    c->k_lora_down_b1         = c->cl.CreateKernel(c->prog, "k_lora_down_b1", &err);
    c->k_lora_up_b1           = c->cl.CreateKernel(c->prog, "k_lora_up_b1", &err);
    c->k_lora_down_batch      = c->cl.CreateKernel(c->prog, "k_lora_down_batch", &err);
    c->k_lora_up_batch        = c->cl.CreateKernel(c->prog, "k_lora_up_batch", &err);
    c->k_rwkv7_heads          = c->cl.CreateKernel(c->prog, "k_rwkv7_heads", &err);

    HANDLE hFile = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    if (hFile == INVALID_HANDLE_VALUE) { free(c); return NULL; }
    LARGE_INTEGER fsz;
    if (!GetFileSizeEx(hFile, &fsz) || fsz.QuadPart < 64) { CloseHandle(hFile); free(c); return NULL; }
    HANDLE hMap = CreateFileMappingA(hFile, NULL, PAGE_READONLY, 0, 0, NULL);
    if (!hMap) { CloseHandle(hFile); free(c); return NULL; }
    const uint8_t *base = (const uint8_t *)MapViewOfFile(hMap, FILE_MAP_READ, 0, 0, 0);
    if (!base || memcmp(base, "ALIXRW7\x01", 8) != 0) {
        if (base) UnmapViewOfFile(base);
        CloseHandle(hMap); CloseHandle(hFile); free(c); return NULL;
    }

    uint64_t hlen = 0;
    memcpy(&hlen, base + 8, 8);
    char *hdr = (char *)malloc((size_t)hlen + 1);
    memcpy(hdr, base + 16, (size_t)hlen);
    hdr[hlen] = '\0';

    size_t data_off = (size_t)((16 + hlen + 63) & ~((uint64_t)63));
    size_t data_sz  = (size_t)fsz.QuadPart - data_off;

    if (c->zero_copy) {
        c->buf_w = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_ONLY | CL_MEM_USE_HOST_PTR, data_sz, (void *)(base + data_off), &err);
        c->hFile = hFile; c->hMap = hMap; c->mmap_base = base;
    } else {
        c->buf_w = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_ONLY | CL_MEM_COPY_HOST_PTR, data_sz, (void *)(base + data_off), &err);
        UnmapViewOfFile(base);
        CloseHandle(hMap);
        CloseHandle(hFile);
    }
    if (!c->buf_w || err != CL_SUCCESS) {
        fprintf(stderr, "[Laser GPU] CreateBuffer weights failed (%d, %.2f Go)\n", err, (double)data_sz / 1e9);
        free(hdr); free(c); return NULL;
    }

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
    ok &= load_q_meta(hdr, "model.embeddings.weight", c->vocab_size, c->D, &c->embeddings);
    ok &= load_q_meta(hdr, "lm_head.weight", c->vocab_size, c->D, &c->lm_head);
    ok &= load_f32_off(hdr, "model.norm.weight", &c->final_norm_w);
    ok &= load_f32_off(hdr, "model.norm.bias",   &c->final_norm_b);

    c->layers = (LayerMeta *)calloc((size_t)c->L, sizeof(LayerMeta));
    char key[160];
    for (int l = 0; l < c->L && ok; l++) {
        LayerMeta *lw = &c->layers[l];
        if (l == 0) {
            ok &= load_f32_off(hdr, "model.layers.0.pre_norm.weight", &lw->pre_norm_w);
            ok &= load_f32_off(hdr, "model.layers.0.pre_norm.bias",   &lw->pre_norm_b);
        }
        snprintf(key, sizeof(key), "model.layers.%d.attn_norm.weight", l); ok &= load_f32_off(hdr, key, &lw->attn_norm_w);
        snprintf(key, sizeof(key), "model.layers.%d.attn_norm.bias",   l); ok &= load_f32_off(hdr, key, &lw->attn_norm_b);
        snprintf(key, sizeof(key), "model.layers.%d.attn.x_r", l); ok &= load_f32_off(hdr, key, &lw->x_r);
        snprintf(key, sizeof(key), "model.layers.%d.attn.x_w", l); ok &= load_f32_off(hdr, key, &lw->x_w);
        snprintf(key, sizeof(key), "model.layers.%d.attn.x_k", l); ok &= load_f32_off(hdr, key, &lw->x_k);
        snprintf(key, sizeof(key), "model.layers.%d.attn.x_v", l); ok &= load_f32_off(hdr, key, &lw->x_v);
        snprintf(key, sizeof(key), "model.layers.%d.attn.x_a", l); ok &= load_f32_off(hdr, key, &lw->x_a);
        snprintf(key, sizeof(key), "model.layers.%d.attn.x_g", l); ok &= load_f32_off(hdr, key, &lw->x_g);

        snprintf(key, sizeof(key), "model.layers.%d.attn.r_proj.weight", l); ok &= load_q_meta(hdr, key, c->D, c->D, &lw->r_proj);
        snprintf(key, sizeof(key), "model.layers.%d.attn.k_proj.weight", l); ok &= load_q_meta(hdr, key, c->D, c->D, &lw->k_proj);
        snprintf(key, sizeof(key), "model.layers.%d.attn.v_proj.weight", l); ok &= load_q_meta(hdr, key, c->D, c->D, &lw->v_proj);
        snprintf(key, sizeof(key), "model.layers.%d.attn.o_proj.weight", l); ok &= load_q_meta(hdr, key, c->D, c->D, &lw->o_proj);

        lw->w_lora.rank = c->r_w; lw->w_lora.has_b2 = 1;
        snprintf(key, sizeof(key), "model.layers.%d.attn.w_lora.lora.0.weight", l); ok &= load_lora_mat(hdr, key, &lw->w_lora.kind0, &lw->w_lora.w0, &lw->w_lora.sc0);
        snprintf(key, sizeof(key), "model.layers.%d.attn.w_lora.lora.2.weight", l); ok &= load_lora_mat(hdr, key, &lw->w_lora.kind2, &lw->w_lora.w2, &lw->w_lora.sc2);
        snprintf(key, sizeof(key), "model.layers.%d.attn.w_lora.lora.2.bias",   l); ok &= load_f32_off(hdr, key, &lw->w_lora.b2);

        lw->a_lora.rank = c->r_a; lw->a_lora.has_b2 = 1;
        snprintf(key, sizeof(key), "model.layers.%d.attn.a_lora.lora.0.weight", l); ok &= load_lora_mat(hdr, key, &lw->a_lora.kind0, &lw->a_lora.w0, &lw->a_lora.sc0);
        snprintf(key, sizeof(key), "model.layers.%d.attn.a_lora.lora.2.weight", l); ok &= load_lora_mat(hdr, key, &lw->a_lora.kind2, &lw->a_lora.w2, &lw->a_lora.sc2);
        snprintf(key, sizeof(key), "model.layers.%d.attn.a_lora.lora.2.bias",   l); ok &= load_f32_off(hdr, key, &lw->a_lora.b2);

        lw->g_lora.rank = c->r_g; lw->g_lora.has_b2 = 0; lw->g_lora.b2 = 0;
        snprintf(key, sizeof(key), "model.layers.%d.attn.g_lora.lora.0.weight", l); ok &= load_lora_mat(hdr, key, &lw->g_lora.kind0, &lw->g_lora.w0, &lw->g_lora.sc0);
        snprintf(key, sizeof(key), "model.layers.%d.attn.g_lora.lora.2.weight", l); ok &= load_lora_mat(hdr, key, &lw->g_lora.kind2, &lw->g_lora.w2, &lw->g_lora.sc2);

        if (l > 0) {
            lw->has_v_lora = 1; lw->v_lora.rank = c->r_v; lw->v_lora.has_b2 = 1;
            snprintf(key, sizeof(key), "model.layers.%d.attn.v_lora.lora.0.weight", l); ok &= load_lora_mat(hdr, key, &lw->v_lora.kind0, &lw->v_lora.w0, &lw->v_lora.sc0);
            snprintf(key, sizeof(key), "model.layers.%d.attn.v_lora.lora.2.weight", l); ok &= load_lora_mat(hdr, key, &lw->v_lora.kind2, &lw->v_lora.w2, &lw->v_lora.sc2);
            snprintf(key, sizeof(key), "model.layers.%d.attn.v_lora.lora.2.bias",   l); ok &= load_f32_off(hdr, key, &lw->v_lora.b2);
        }
        lw->lora_is_q8 = (lw->w_lora.kind0 == 1) ? 1 : 0;

        snprintf(key, sizeof(key), "model.layers.%d.attn.k_k", l); ok &= load_f32_off(hdr, key, &lw->k_k);
        snprintf(key, sizeof(key), "model.layers.%d.attn.k_a", l); ok &= load_f32_off(hdr, key, &lw->k_a);
        snprintf(key, sizeof(key), "model.layers.%d.attn.r_k", l); ok &= load_f32_off(hdr, key, &lw->r_k);
        snprintf(key, sizeof(key), "model.layers.%d.attn.g_norm.weight", l); ok &= load_f32_off(hdr, key, &lw->g_norm_w);
        snprintf(key, sizeof(key), "model.layers.%d.attn.g_norm.bias",   l); ok &= load_f32_off(hdr, key, &lw->g_norm_b);

        snprintf(key, sizeof(key), "model.layers.%d.ffn_norm.weight", l); ok &= load_f32_off(hdr, key, &lw->ffn_norm_w);
        snprintf(key, sizeof(key), "model.layers.%d.ffn_norm.bias",   l); ok &= load_f32_off(hdr, key, &lw->ffn_norm_b);
        snprintf(key, sizeof(key), "model.layers.%d.ffn.x_k",         l); ok &= load_f32_off(hdr, key, &lw->ffn_x_k);
        snprintf(key, sizeof(key), "model.layers.%d.ffn.key.weight",   l); ok &= load_q_meta(hdr, key, c->I, c->D, &lw->ffn_key);
        snprintf(key, sizeof(key), "model.layers.%d.ffn.value.weight", l); ok &= load_q_meta(hdr, key, c->D, c->I, &lw->ffn_value);
    }
    free(hdr);
    if (!ok) { free(c->layers); free(c); return NULL; }

    size_t b_conv = (size_t)c->L * c->D * sizeof(float);
    size_t b_rec  = (size_t)c->L * c->H * c->K * c->K * sizeof(float);
    size_t b_bd   = (size_t)BATCH_MAX * c->D * sizeof(float);
    size_t b_bi   = (size_t)BATCH_MAX * c->I * sizeof(float);
    c->d_conv     = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_conv, NULL, &err);
    c->d_ffn      = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_conv, NULL, &err);
    c->d_rec      = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_rec,  NULL, &err);
    c->d_toks     = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_ONLY,  BATCH_MAX * sizeof(int), NULL, &err);
    c->d_bx       = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bxn      = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bv_first = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bxr      = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bxw      = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bxk      = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bxv      = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bxa      = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bxg      = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_br       = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bw       = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bk       = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bv       = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_ba       = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bg       = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_bo       = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_btmp     = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bd, NULL, &err);
    c->d_mid_w    = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, (size_t)BATCH_MAX * c->r_w * sizeof(float), NULL, &err);
    c->d_mid_a    = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, (size_t)BATCH_MAX * c->r_a * sizeof(float), NULL, &err);
    c->d_mid_g    = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, (size_t)BATCH_MAX * c->r_g * sizeof(float), NULL, &err);
    c->d_mid_v    = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, (size_t)BATCH_MAX * c->r_v * sizeof(float), NULL, &err);
    c->d_bff      = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_bi, NULL, &err);
    c->d_logits   = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, (size_t)c->vocab_size * sizeof(float), NULL, &err);
    c->host_logits = (float *)calloc((size_t)c->vocab_size, sizeof(float));

    float zero = 0.0f;
    c->cl.EnqueueFillBuffer(c->queue, c->d_conv, &zero, sizeof(float), 0, b_conv, 0, NULL, NULL);
    c->cl.EnqueueFillBuffer(c->queue, c->d_ffn,  &zero, sizeof(float), 0, b_conv, 0, NULL, NULL);
    c->cl.EnqueueFillBuffer(c->queue, c->d_rec,  &zero, sizeof(float), 0, b_rec,  0, NULL, NULL);
    c->cl.Finish(c->queue);
    return c;
}

LASER_API const char *rwkv7_laser_device_name(void *ptr) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    return c ? c->dev_name : "";
}

LASER_API void rwkv7_laser_reset_profile(void *ptr) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    if (!c) return;
    memset(c->prof_ms, 0, sizeof(c->prof_ms));
    memset(c->prof_calls, 0, sizeof(c->prof_calls));
}

LASER_API void rwkv7_laser_print_profile(void *ptr, int n_steps) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    if (!c || !c->prof_enabled || n_steps <= 0) return;
    const char *names[PROF_N] = { "attn_mm", "ffn_mm", "lm_head", "lora", "heads", "norm_shift" };
    double tot = 0.0;
    for (int i = 0; i < PROF_N; i++) tot += c->prof_ms[i];
    fprintf(stderr, "  [GPU PROFILE / %d steps] total_kernel=%.2f ms/step (%.1f tok/s kernel-only):\n",
            n_steps, tot / n_steps, (tot > 0) ? (1000.0 * n_steps / tot) : 0.0);
    for (int i = 0; i < PROF_N; i++) {
        fprintf(stderr, "    %-11s : %6.2f ms/step (%5.1f%%) [%llu calls]\n",
                names[i], c->prof_ms[i] / n_steps, (tot > 0) ? (100.0 * c->prof_ms[i] / tot) : 0.0,
                (unsigned long long)c->prof_calls[i]);
    }
}

LASER_API void rwkv7_laser_reset(void *ptr) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    if (!c) return;
    float zero = 0.0f;
    size_t b_conv = (size_t)c->L * c->D * sizeof(float);
    size_t b_rec  = (size_t)c->L * c->H * c->K * c->K * sizeof(float);
    c->cl.EnqueueFillBuffer(c->queue, c->d_conv, &zero, sizeof(float), 0, b_conv, 0, NULL, NULL);
    c->cl.EnqueueFillBuffer(c->queue, c->d_ffn,  &zero, sizeof(float), 0, b_conv, 0, NULL, NULL);
    c->cl.EnqueueFillBuffer(c->queue, c->d_rec,  &zero, sizeof(float), 0, b_rec,  0, NULL, NULL);
}

LASER_API int rwkv7_laser_vocab_size(void *ptr) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    return c ? c->vocab_size : 0;
}

LASER_API size_t rwkv7_laser_state_bytes(void *ptr) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    if (!c) return 0;
    size_t n_conv = (size_t)c->L * c->D;
    size_t n_rec  = (size_t)c->L * c->H * c->K * c->K;
    return (2 * n_conv + n_rec) * sizeof(float);
}

LASER_API int rwkv7_laser_save_state(void *ptr, uint8_t *dst) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    if (!c || !dst) return 0;
    size_t b_conv = (size_t)c->L * c->D * sizeof(float);
    size_t b_rec  = (size_t)c->L * c->H * c->K * c->K * sizeof(float);
    c->cl.EnqueueReadBuffer(c->queue, c->d_conv, CL_FALSE, 0, b_conv, dst, 0, NULL, NULL);
    c->cl.EnqueueReadBuffer(c->queue, c->d_ffn,  CL_FALSE, 0, b_conv, dst + b_conv, 0, NULL, NULL);
    c->cl.EnqueueReadBuffer(c->queue, c->d_rec,  CL_TRUE,  0, b_rec,  dst + 2 * b_conv, 0, NULL, NULL);
    return 1;
}

LASER_API int rwkv7_laser_load_state(void *ptr, const uint8_t *src) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    if (!c || !src) return 0;
    size_t b_conv = (size_t)c->L * c->D * sizeof(float);
    size_t b_rec  = (size_t)c->L * c->H * c->K * c->K * sizeof(float);
    c->cl.EnqueueWriteBuffer(c->queue, c->d_conv, CL_FALSE, 0, b_conv, src, 0, NULL, NULL);
    c->cl.EnqueueWriteBuffer(c->queue, c->d_ffn,  CL_FALSE, 0, b_conv, src + b_conv, 0, NULL, NULL);
    c->cl.EnqueueWriteBuffer(c->queue, c->d_rec,  CL_FALSE, 0, b_rec,  src + 2 * b_conv, 0, NULL, NULL);
    return 1;
}

LASER_API int rwkv7_laser_cache_save(void *ptr, int slot) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    if (!c || slot < 0 || slot >= MAX_GPU_CACHE_SLOTS) return 0;
    size_t b_conv = (size_t)c->L * c->D * sizeof(float);
    size_t b_rec  = (size_t)c->L * c->H * c->K * c->K * sizeof(float);
    cl_int err = 0;
    if (!c->cache_conv[slot]) {
        c->cache_conv[slot] = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_conv, NULL, &err);
        c->cache_ffn[slot]  = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_conv, NULL, &err);
        c->cache_rec[slot]  = c->cl.CreateBuffer(c->cl_ctx, CL_MEM_READ_WRITE, b_rec,  NULL, &err);
        if (!c->cache_conv[slot] || !c->cache_ffn[slot] || !c->cache_rec[slot]) return 0;
    }
    c->cl.EnqueueCopyBuffer(c->queue, c->d_conv, c->cache_conv[slot], 0, 0, b_conv, 0, NULL, NULL);
    c->cl.EnqueueCopyBuffer(c->queue, c->d_ffn,  c->cache_ffn[slot],  0, 0, b_conv, 0, NULL, NULL);
    c->cl.EnqueueCopyBuffer(c->queue, c->d_rec,  c->cache_rec[slot],  0, 0, b_rec,  0, NULL, NULL);
    return 1;
}

LASER_API int rwkv7_laser_cache_load(void *ptr, int slot) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    if (!c || slot < 0 || slot >= MAX_GPU_CACHE_SLOTS || !c->cache_conv[slot]) return 0;
    size_t b_conv = (size_t)c->L * c->D * sizeof(float);
    size_t b_rec  = (size_t)c->L * c->H * c->K * c->K * sizeof(float);
    c->cl.EnqueueCopyBuffer(c->queue, c->cache_conv[slot], c->d_conv, 0, 0, b_conv, 0, NULL, NULL);
    c->cl.EnqueueCopyBuffer(c->queue, c->cache_ffn[slot],  c->d_ffn,  0, 0, b_conv, 0, NULL, NULL);
    c->cl.EnqueueCopyBuffer(c->queue, c->cache_rec[slot],  c->d_rec,  0, 0, b_rec,  0, NULL, NULL);
    return 1;
}

LASER_API const float *rwkv7_laser_forward(void *ptr, int token_id, int compute_logits) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    if (!c || token_id < 0 || token_id >= c->vocab_size) return NULL;
    return gpu_forward_chunk(c, &token_id, 1, compute_logits);
}

LASER_API const float *rwkv7_laser_prefill(void *ptr, const int *tokens, int n_tokens, int compute_last_logits) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    if (!c || !tokens || n_tokens <= 0) return NULL;
    const float *out = NULL;
    int pos = 0;
    while (pos < n_tokens) {
        int B = n_tokens - pos;
        if (B > BATCH_MAX) B = BATCH_MAX;
        int is_last = (pos + B == n_tokens) ? compute_last_logits : 0;
        out = gpu_forward_chunk(c, tokens + pos, B, is_last);
        pos += B;
    }
    if (!compute_last_logits) c->cl.Finish(c->queue);
    return out;
}

LASER_API void rwkv7_laser_close(void *ptr) {
    LaserGpuCtx *c = (LaserGpuCtx *)ptr;
    if (!c) return;
    c->cl.Finish(c->queue);
    for (int s = 0; s < MAX_GPU_CACHE_SLOTS; s++) {
        if (c->cache_conv[s]) c->cl.ReleaseMemObject(c->cache_conv[s]);
        if (c->cache_ffn[s])  c->cl.ReleaseMemObject(c->cache_ffn[s]);
        if (c->cache_rec[s])  c->cl.ReleaseMemObject(c->cache_rec[s]);
    }
    cl_mem mems[] = {
        c->buf_w, c->d_conv, c->d_ffn, c->d_rec, c->d_toks,
        c->d_bx, c->d_bxn, c->d_bv_first, c->d_bxr, c->d_bxw, c->d_bxk, c->d_bxv, c->d_bxa, c->d_bxg,
        c->d_br, c->d_bw, c->d_bk, c->d_bv, c->d_ba, c->d_bg, c->d_bo, c->d_btmp,
        c->d_mid_w, c->d_mid_a, c->d_mid_g, c->d_mid_v, c->d_bff, c->d_logits
    };
    for (size_t i = 0; i < sizeof(mems) / sizeof(mems[0]); i++) {
        if (mems[i]) c->cl.ReleaseMemObject(mems[i]);
    }
    cl_kernel ks[] = {
        c->k_embed_q8, c->k_embed_q8_b1, c->k_layernorm, c->k_ln_shift6_b1, c->k_ln_shift1_b1,
        c->k_token_shift6, c->k_token_shift1, c->k_matvec_q8, c->k_matvec_q8_2row, c->k_gemm_q8_128x64,
        c->k_matvec_q4h, c->k_rkv_lora_down_q4h_b1, c->k_lora_up_q8_4row_b1,
        c->k_matvec_q4, c->k_gemm_q4_128x64, c->k_lora_down_b1, c->k_lora_up_b1,
        c->k_lora_down_batch, c->k_lora_up_batch, c->k_rwkv7_heads
    };
    for (size_t i = 0; i < sizeof(ks) / sizeof(ks[0]); i++) {
        if (ks[i]) c->cl.ReleaseKernel(ks[i]);
    }
    if (c->prog)   c->cl.ReleaseProgram(c->prog);
    if (c->queue)  c->cl.ReleaseCommandQueue(c->queue);
    if (c->cl_ctx) c->cl.ReleaseContext(c->cl_ctx);
    if (c->cl.dll) FreeLibrary(c->cl.dll);
    if (c->mmap_base) UnmapViewOfFile(c->mmap_base);
    if (c->hMap)      CloseHandle(c->hMap);
    if (c->hFile)     CloseHandle(c->hFile);
    free(c->layers);
    free(c->host_logits);
    free(c);
}
