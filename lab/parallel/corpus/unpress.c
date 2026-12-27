/* unpress.c: Apple's three own packings, unpacked: LZFSE, LZVN (disk images, compressed files of HFS+ and APFS, packages) and ADC (old disk images).
   Written for this project after the published descriptions of the formats (LZFSE's was published by Apple under a BSD licence, github.com/lzfse/lzfse, README and file format); no code of it is in here.
   Built by macimage.py with: cc -O2 -shared -fPIC. Every read and every copy is checked against the ends of both buffers: images come from strangers.
   Each function returns the number of bytes written, or -1. */
#include <stdint.h>
#include <string.h>
#include <stddef.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef uint64_t u64; typedef int64_t i64;

static u16 r16(const u8 *p) { u16 v; memcpy(&v, p, 2); return v; }
static u32 r32(const u8 *p) { u32 v; memcpy(&v, p, 4); return v; }
static u64 r64(const u8 *p) { u64 v; memcpy(&v, p, 8); return v; }

/* L literals from *in, then M bytes from D back. */
static int run(const u8 **in, const u8 *in_end, u8 **out, u8 *start, u8 *out_end, size_t L, size_t M, size_t D) {
    if ((size_t)(in_end - *in) < L || (size_t)(out_end - *out) < L) return -1;
    memcpy(*out, *in, L); *in += L; *out += L;
    if (M) {
        if (!D || D > (size_t)(*out - start) || (size_t)(out_end - *out) < M) return -1;
        u8 *o = *out;
        if (D >= M) memcpy(o, o - D, M); else for (size_t i = 0; i < M; i++) o[i] = o[i - D];
        *out = o + M;
    }
    return 0;
}

/* one LZVN stream; START: how far matches may reach back */
static i64 lzvn(const u8 *in, const u8 *end, u8 *out, u8 *start, u8 *out_end) {
    u8 *o = out; size_t D = 0;
    while (in < end) {
        u8 op = *in; size_t L = 0, M = 0, left = end - in;
        if (op == 0x06) return o - out;
        if (op == 0x0E || op == 0x16) { in++; continue; }
        if (op >= 0xF0) {
            if (op == 0xF0) { if (left < 2) return -1; M = in[1] + 16u; in += 2; } else { M = op & 15; in++; }
        } else if (op >= 0xE0) {
            if (op == 0xE0) { if (left < 2) return -1; L = in[1] + 16u; in += 2; } else { L = op & 15; in++; }
        } else if (op >= 0xD0 || (op >= 0x70 && op < 0x80) || op == 0x1E || op == 0x26 || op == 0x2E || op == 0x36 || op == 0x3E) return -1;
        else if (op >= 0xA0 && op < 0xC0) {
            if (left < 3) return -1;
            u16 v = r16(in + 1); L = (op >> 3) & 3; M = ((op & 7u) << 2 | (v & 3)) + 3; D = v >> 2; in += 3;
        } else {
            L = op >> 6; M = ((op >> 3) & 7) + 3;
            if ((op & 7) == 6) in++;
            else if ((op & 7) == 7) { if (left < 3) return -1; D = r16(in + 1); in += 3; }
            else { if (left < 2) return -1; D = (op & 7u) << 8 | in[1]; in += 2; }
        }
        if (run(&in, end, &o, start, out_end, L, M, D)) return -1;
    }
    return o - out;
}
i64 lzvn_unpress(const u8 *in, size_t n, u8 *out, size_t room) { return lzvn(in, in + n, out, out, out + room); }

/* ---- LZFSE ---- */
typedef struct { const u8 *p, *start; u64 acc; int n; int bad; } bits;   /* read from the end backwards */
static void fill(bits *b) {
    int want = (63 - b->n) & ~7;
    if (want <= 0) return;
    int have = 0; 
    while (have < want) {
        if (b->p > b->start) { b->acc = b->acc << 8 | *--b->p; } else { b->acc <<= 8; b->bad++; }
        have += 8;
    }
    b->n += want;
}
static u64 pull(bits *b, int n) {
    b->n -= n; if (b->n < 0) { b->n = 0; b->bad = 99; return 0; }
    u64 v = b->n >= 64 ? 0 : b->acc >> b->n;
    b->acc &= b->n >= 64 ? ~0ull : (1ull << b->n) - 1;
    return v;
}
static int begin(bits *b, const u8 *start, const u8 *end, int spare) {   /* spare: -7..0, unused bits at the end */
    b->p = end; b->start = start; b->acc = 0; b->n = 0; b->bad = 0;
    if (spare > 0 || spare < -7) return -1;
    if (spare) { if (end <= start) return -1; b->acc = *--b->p; b->n = 8 + spare; if (b->acc >> b->n) return -1; }
    fill(b); return 0;
}
typedef struct { u8 k, vbits; u16 sym; int delta; u32 base; } entry;
static int table(entry *t, int states, const u16 *freq, int symbols, const u8 *extra, const u32 *base) {
    int sum = 0, lead = __builtin_clz(states);
    for (int i = 0; i < symbols; i++) {
        int f = freq[i]; if (!f) continue;
        if ((sum += f) > states) return -1;
        int k = __builtin_clz(f) - lead, j0 = ((2 * states) >> k) - f;
        for (int j = 0; j < f; j++, t++) {
            t->sym = i; t->vbits = extra ? extra[i] : 0; t->base = base ? base[i] : 0;
            if (j < j0) { t->k = k; t->delta = ((f + j) << k) - states; } else { t->k = k - 1; t->delta = (j - j0) << (k - 1); }
        }
    }
    return sum == states || sum == 0 ? 0 : -1;
}
static const u8 Lx[20] = {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,2,3,5,8}, Mx[20] = {0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,3,5,8,11};
static const u32 Lb[20] = {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,20,28,60}, Mb[20] = {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,24,56,312};

static u32 value(const entry *t, int *state, bits *b) {
    entry e = t[*state]; *state = e.delta + (int)pull(b, e.k);
    return e.base + (u32)pull(b, e.vbits);
}
#define F(w, at, n) ((u32)((w) >> (at) & ((1ull << (n)) - 1)))

i64 lzfse_unpress(const u8 *in, size_t n, u8 *out, size_t room) {
    const u8 *end = in + n; u8 *o = out, *out_end = out + room;
    static __thread entry tl[64], tm[64], td[256], tt[1024]; static __thread u8 lit[40004];
    while (end - in >= 4) {
        u32 magic = r32(in);
        if (magic == 0x24787662) return o - out;                                  /* bvx$ */
        if (magic == 0x2d787662) {                                                /* bvx-: as it is */
            if (end - in < 8) return -1;
            u32 raw = r32(in + 4); in += 8;
            if ((size_t)(end - in) < raw || (size_t)(out_end - o) < raw) return -1;
            memcpy(o, in, raw); in += raw; o += raw; continue;
        }
        if (magic == 0x6e787662) {                                                /* bvxn: LZVN */
            if (end - in < 12) return -1;
            u32 raw = r32(in + 4), packed = r32(in + 8); in += 12;
            if ((size_t)(end - in) < packed || (size_t)(out_end - o) < raw) return -1;
            if (lzvn(in, in + packed, o, out, o + raw) != raw) return -1;
            in += packed; o += raw; continue;
        }
        u32 raw, nlit, nlitb, nmatch, nlmd; int litbits, lmdbits, ls[4], l, m, d; u16 freq[360] = {0};
        if (magic == 0x32787662) {                                                /* bvx2: packed tables */
            if (end - in < 32) return -1;
            u64 a = r64(in + 8), b = r64(in + 16), c = r64(in + 24); raw = r32(in + 4);
            nlit = F(a, 0, 20); nlitb = F(a, 20, 20); nmatch = F(a, 40, 20); litbits = (int)F(a, 60, 3) - 7;
            for (int i = 0; i < 4; i++) ls[i] = F(b, 10 * i, 10);
            nlmd = F(b, 40, 20); lmdbits = (int)F(b, 60, 3) - 7;
            u32 head = (u32)c; l = F(c, 32, 10); m = F(c, 42, 10); d = F(c, 52, 10);
            if (head < 32 || (size_t)(end - in) < head) return -1;
            static const signed char nb[32] = {2,3,2,5,2,3,2,8,2,3,2,5,2,3,2,14,2,3,2,5,2,3,2,8,2,3,2,5,2,3,2,14}, val[32] = {0,2,1,4,0,3,1,-1,0,2,1,5,0,3,1,-1,0,2,1,6,0,3,1,-1,0,2,1,7,0,3,1,-1};
            const u8 *p = in + 32, *stop = in + head; u32 acc = 0; int have = 0;
            if (p < stop) for (int i = 0; i < 360; i++) {
                while (p < stop && have <= 24) { acc |= (u32)*p++ << have; have += 8; }
                int w = nb[acc & 31]; if (w > have) return -1;
                freq[i] = w == 8 ? 8 + (acc >> 4 & 15) : w == 14 ? 24 + (acc >> 4 & 1023) : (u16)val[acc & 31];
                acc >>= w; have -= w;
            }
            in += head;
        } else if (magic == 0x31787662) {                                         /* bvx1: plain tables */
            if (end - in < 772) return -1;
            raw = r32(in + 4); nlit = r32(in + 12); nmatch = r32(in + 16); nlitb = r32(in + 20); nlmd = r32(in + 24); litbits = (int)r32(in + 28);
            for (int i = 0; i < 4; i++) ls[i] = r16(in + 32 + 2 * i);
            lmdbits = (int)r32(in + 40); l = r16(in + 44); m = r16(in + 46); d = r16(in + 48);
            for (int i = 0; i < 360; i++) freq[i] = r16(in + 50 + 2 * i);
            in += 772;
        } else return -1;
        u8 dx[64]; u32 db[64]; for (u32 i = 0, at = 0; i < 64; i++) { dx[i] = i / 4; db[i] = at; at += 1u << (i / 4); }
        if (table(tl, 64, freq, 20, Lx, Lb) || table(tm, 64, freq + 20, 20, Mx, Mb) || table(td, 256, freq + 40, 64, dx, db) || table(tt, 1024, freq + 104, 256, 0, 0)) return -1;
        if (nlit > 40000 || nlit & 3 || l > 63 || m > 63 || d > 255 || (size_t)(end - in) < (size_t)nlitb + nlmd || (size_t)(out_end - o) < raw) return -1;
        bits b; if (nlit && begin(&b, in, in + nlitb, litbits)) return -1;
        for (u32 i = 0; i < nlit; i += 4) {
            fill(&b);
            for (int j = 0; j < 4; j++) { if (ls[j] > 1023) return -1; entry e = tt[ls[j]]; lit[i + j] = (u8)e.sym; ls[j] = e.delta + (int)pull(&b, e.k); }
            if (b.bad > 8) return -1;
        }
        in += nlitb;
        if (nmatch && begin(&b, in, in + nlmd, lmdbits)) return -1;
        const u8 *lp = lit; u8 *stop = o + raw; u32 D = 0;
        for (u32 i = 0; i < nmatch; i++) {
            fill(&b); if (b.bad > 8) return -1;
            u32 L = value(tl, &l, &b), M = value(tm, &m, &b), nd = value(td, &d, &b); if (nd) D = nd;
            if (l > 63 || m > 63 || d > 255 || l < 0 || m < 0 || d < 0 || run(&lp, lit + nlit, &o, out, stop, L, M, D)) return -1;
        }
        size_t rest = stop - o; if (rest > (size_t)(lit + nlit - lp)) return -1;  /* literals after the last match */
        memcpy(o, lp, rest); o = stop; in += nlmd;
    }
    return o - out;
}

i64 adc_unpress(const u8 *in, size_t n, u8 *out, size_t room) {
    const u8 *end = in + n; u8 *o = out;
    while (in < end && o < out + room) {
        u8 c = *in; size_t left = end - in, L = 0, M = 0, D = 0;
        if (c & 0x80) { L = (c & 0x7f) + 1u; in++; }
        else if (c & 0x40) { if (left < 3) return -1; M = (c & 0x3f) + 4u; D = ((size_t)in[1] << 8 | in[2]) + 1; in += 3; }
        else { if (left < 2) return -1; M = ((c >> 2) & 0xf) + 3u; D = ((size_t)(c & 3) << 8 | in[1]) + 1; in += 2; }
        if (run(&in, end, &o, out, out + room, L, M, D)) return -1;
    }
    return o - out;
}
