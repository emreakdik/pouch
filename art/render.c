/* Tiny path tracer behind the README artwork.
   cc -O3 -march=native -ffast-math -o render render.c -lm -lpthread
   ./render deb out.ppm 640 480 200 0 640   (scenes: hero, deb, flatpak, appimage) */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
typedef struct { float x, y, z; } V;
static V v(float x, float y, float z) { return (V){x, y, z}; }
static V add(V a, V b) { return v(a.x + b.x, a.y + b.y, a.z + b.z); }
static V sub(V a, V b) { return v(a.x - b.x, a.y - b.y, a.z - b.z); }
static V mul(V a, float s) { return v(a.x * s, a.y * s, a.z * s); }
static V had(V a, V b) { return v(a.x * b.x, a.y * b.y, a.z * b.z); }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cross(V a, V b) { return v(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static V norm(V a) { return mul(a, 1 / sqrtf(dot(a, a))); }
static V hexc(unsigned h) { return v(powf((h >> 16) / 255.f, 2.2f), powf((h >> 8 & 255) / 255.f, 2.2f), powf((h & 255) / 255.f, 2.2f)); }

typedef struct { V r[3], t; } M;                       /* rows of rotation, translation */
static V rot(M m, V p) { return v(dot(m.r[0], p), dot(m.r[1], p), dot(m.r[2], p)); }
static V unrot(M m, V p) { return add(add(mul(m.r[0], p.x), mul(m.r[1], p.y)), mul(m.r[2], p.z)); }
static M place(float x, float y, float z, float rx, float ry, float rz) {
  float d = M_PI / 180, a = cosf(rx * d), b = sinf(rx * d), c = cosf(ry * d), e = sinf(ry * d), f = cosf(rz * d), g = sinf(rz * d);
  return (M){{v(c * f, -c * g, e), v(a * g + b * e * f, a * f - b * e * g, -b * c), v(b * g - a * e * f, b * f + a * e * g, a * c)}, v(x, y, z)};
}
static M in(M p, M c) {
  M o; V cx = v(c.r[0].x, c.r[1].x, c.r[2].x), cy = v(c.r[0].y, c.r[1].y, c.r[2].y), cz = v(c.r[0].z, c.r[1].z, c.r[2].z);
  cx = rot(p, cx); cy = rot(p, cy); cz = rot(p, cz);
  o.r[0] = v(cx.x, cy.x, cz.x); o.r[1] = v(cx.y, cy.y, cz.y); o.r[2] = v(cx.z, cy.z, cz.z);
  o.t = add(rot(p, c.t), p.t); return o;
}
typedef struct { int w, h; unsigned char *d; } Tex;
typedef struct { M m; V half; float r, e, R; V col; Tex *tex; } P;  /* r: corner radius in xy, e: edge rounding */
static P pr[64]; static int np;
static void slab(M m, float x, float y, float z, float r, float e, V col, Tex *t) {
  pr[np++] = (P){m, v(x, y, z), r, e, sqrtf(x * x + y * y + z * z), col, t};
}
static float sd(const P *q, V p) {
  V l = unrot(q->m, sub(p, q->m.t));
  float r = q->r, ax = fabsf(l.x) - q->half.x + r, ay = fabsf(l.y) - q->half.y + r;
  float mx = fmaxf(ax, 0), my = fmaxf(ay, 0);
  float a = sqrtf(mx * mx + my * my) + fminf(fmaxf(ax, ay), 0) - r + q->e, b = fabsf(l.z) - q->half.z + q->e;
  float ma = fmaxf(a, 0), mb = fmaxf(b, 0);
  return fminf(fmaxf(a, b), 0) + sqrtf(ma * ma + mb * mb) - q->e;
}
static Tex *load(const char *f) {
  FILE *h = fopen(f, "rb"); Tex *t = malloc(sizeof *t);
  if (!h || fscanf(h, "%d %d", &t->w, &t->h) != 2) { fprintf(stderr, "texture %s\n", f); exit(1); }
  fgetc(h); t->d = malloc(t->w * t->h * 3);
  if (fread(t->d, 3, t->w * t->h, h) != (size_t)(t->w * t->h)) exit(1);
  fclose(h); return t;
}
static V texel(Tex *t, int x, int y) {
  x = x < 0 ? 0 : x >= t->w ? t->w - 1 : x; y = y < 0 ? 0 : y >= t->h ? t->h - 1 : y;
  unsigned char *c = t->d + 3 * (y * t->w + x);
  return hexc(c[0] << 16 | c[1] << 8 | c[2]);
}
static V sample(Tex *t, float u, float w) {
  float x = u * t->w - .5f, y = w * t->h - .5f; int i = floorf(x), j = floorf(y); x -= i; y -= j;
  return add(mul(add(mul(texel(t, i, j), 1 - x), mul(texel(t, i + 1, j), x)), 1 - y),
             mul(add(mul(texel(t, i, j + 1), 1 - x), mul(texel(t, i + 1, j + 1), x)), y));
}
static float rnd(unsigned *s) { *s ^= *s << 13; *s ^= *s >> 17; *s ^= *s << 5; return (*s >> 8) / 16777216.f; }

static int hit(V o, V d, float *tt, V *n) {            /* -1 miss, -2 ground, else slab */
  int act[64], na = 0, id = -1; float tmax = 60;
  if (d.y < -1e-4f) { float t = -o.y / d.y; if (t > 1e-3f && t < tmax) { tmax = t; id = -2; } }
  float tmin = 1e9;
  for (int i = 0; i < np; i++) {
    V c = sub(pr[i].m.t, o); float b = dot(c, d), h = pr[i].R * pr[i].R - dot(c, c) + b * b;
    if (h > 0 && b + sqrtf(h) > 0) { act[na++] = i; float s = fmaxf(b - sqrtf(h), 0); if (s < tmin) tmin = s; }
  }
  if (na) for (float t = fmaxf(tmin, 2e-3f), k = 0; k < 140 && t < tmax; k++) {
    V p = add(o, mul(d, t)); float m = 1e9; int j = 0;
    for (int a = 0; a < na; a++) { float s = sd(&pr[act[a]], p); if (s < m) { m = s; j = act[a]; } }
    if (m < 4e-4f) {
      float h = 5e-4f; const P *q = &pr[j];
      *n = norm(v(sd(q, add(p, v(h, 0, 0))) - sd(q, sub(p, v(h, 0, 0))), sd(q, add(p, v(0, h, 0))) - sd(q, sub(p, v(0, h, 0))), sd(q, add(p, v(0, 0, h))) - sd(q, sub(p, v(0, 0, h)))));
      *tt = t; return j;
    }
    t += m;
  }
  if (id == -2) { *tt = tmax; *n = v(0, 1, 0); }
  return id;
}
static V BG; static V SUN = {-.55f, 1.f, .62f};
static V sky(V d) { return mul(v(1, 1, 1), .62f + .3f * fmaxf(d.y, 0)); }
static V trace(V o, V d, unsigned *s) {
  V thr = v(1, 1, 1), out = v(0, 0, 0);
  for (int b = 0; b < 4; b++) {
    float t; V n; int id = hit(o, d, &t, &n);
    if (id == -1) return add(out, had(thr, b ? sky(d) : BG));
    V p = add(o, mul(d, t)), alb = mul(BG, .77f); float fog = 0;
    if (id == -2) { if (!b) { float r = sqrtf(p.x * p.x + p.z * p.z); fog = fminf(fmaxf((r - 5) / 9, 0), 1); } }
    else {
      const P *q = &pr[id]; alb = mul(q->col, .86f);
      if (q->tex) {
        V l = unrot(q->m, sub(p, q->m.t));
        if (l.z > q->half.z - q->e * .6f) {
          V c = sample(q->tex, l.x / q->half.x * .5f + .5f, .5f - l.y / q->half.y * .5f);
          out = add(out, had(thr, mul(c, .55f))); alb = mul(c, .34f);   /* screens stay readable */
        }
      }
    }
    if (fog > 0) { out = add(out, had(thr, mul(BG, fog))); thr = mul(thr, 1 - fog); }
    thr = had(thr, alb); V q = add(p, mul(n, 2e-3f));
    V sd_ = norm(add(norm(SUN), mul(v(rnd(s) - .5f, rnd(s) - .5f, rnd(s) - .5f), .34f))); float c = dot(n, sd_), t2; V n2;
    if (c > 0 && hit(q, sd_, &t2, &n2) == -1) out = add(out, mul(had(thr, v(1.f, .97f, .92f)), c * .62f));
    float a = 6.2831853f * rnd(s), r2 = rnd(s), r = sqrtf(r2); V u = norm(cross(fabsf(n.x) > .5f ? v(0, 1, 0) : v(1, 0, 0), n)), w = cross(n, u);
    d = norm(add(add(mul(u, cosf(a) * r), mul(w, sinf(a) * r)), mul(n, sqrtf(1 - r2)))); o = q;
  }
  return out;
}
static int W, H, SPP, row, X0, X1; static float *img; static V ro, fw, rt, up; static float fl; static pthread_mutex_t mx = PTHREAD_MUTEX_INITIALIZER;
static void *work(void *x) {
  (void)x;
  for (;;) {
    pthread_mutex_lock(&mx); int y = row++; pthread_mutex_unlock(&mx);
    if (y >= H) return 0;
    unsigned s = 7919u * (y + 1) ^ 0x9e3779b9u;
    for (int i = X0; i < X1; i++) {
      V c = v(0, 0, 0);
      for (int k = 0; k < SPP; k++) {
        float a = (i + rnd(&s) - W * .5f) / H, b = (H * .5f - y - rnd(&s)) / H;
        V q = trace(ro, norm(add(add(mul(fw, fl), mul(rt, a)), mul(up, b))), &s);
        c = add(c, v(fminf(q.x, 1.2f), fminf(q.y, 1.2f), fminf(q.z, 1.2f)));
      }
      c = mul(c, 1.f / SPP); float *o = img + 3 * (y * W + i); o[0] = c.x; o[1] = c.y; o[2] = c.z;
    }
  }
}
#define KRAFT hexc(0xc99e70)
#define TAPE hexc(0xf0e6d4)
#define INK hexc(0x33312f)
static void parcel(M m, float x, float y, float z) {
  slab(m, x, y, z, .04, .03, KRAFT, 0);
  slab(in(m, place(0, y - .02, 0, 90, 0, 0)), .16, z + .012, .034, .01, .006, TAPE, 0);
  slab(in(m, place(0, y - .22, z, 0, 0, 0)), .16, .24, .012, .01, .006, TAPE, 0);
  slab(in(m, place(x * .58, -y * .52, z, 0, 0, 0)), x * .24, y * .2, .008, .02, .004, TAPE, 0);
}
/* render scene out.ppm width height spp x0 x1 [textures...]   (x0..x1: columns to render) */
int main(int c, char **a) {
  W = atoi(a[3]); H = atoi(a[4]); SPP = atoi(a[5]); X0 = atoi(a[6]); X1 = atoi(a[7]); BG = hexc(0xefeeec);
  Tex *tx[8]; for (int i = 8; i < c; i++) tx[i - 8] = load(a[i]);
  V at; float fov = 26;
  if (!strcmp(a[1], "hero")) {
    ro = v(0, 3.3, 13); at = v(0, 1.95, 0);
    M b = place(-2.35, 0, .1, 0, 30, 0); float w = 1.25, h = .72, d = .95, k = .045;
    slab(in(b, place(0, k, 0, 90, 0, 0)), w, d, k, .02, .015, KRAFT, 0);
    slab(in(b, place(0, h, d, 0, 0, 0)), w, h, k, .02, .015, KRAFT, 0);
    slab(in(b, place(0, h, -d, 0, 0, 0)), w, h, k, .02, .015, KRAFT, 0);
    slab(in(b, place(w, h, 0, 0, 90, 0)), d, h, k, .02, .015, KRAFT, 0);
    slab(in(b, place(-w, h, 0, 0, 90, 0)), d, h, k, .02, .015, KRAFT, 0);
    slab(in(b, place(0, 2 * h - .24, d + .39, -58, 0, 0)), w, .46, k * .8, .02, .015, KRAFT, 0);
    slab(in(b, place(0, 2 * h + .26, -d - .37, -52, 0, 0)), w, .46, k * .8, .02, .015, KRAFT, 0);
    slab(in(in(b, place(w + .36, 2 * h - .26, 0, 0, 90, 0)), place(0, 0, 0, -54, 0, 0)), d, .44, k * .8, .02, .015, KRAFT, 0);
    slab(in(in(b, place(-w - .36, 2 * h - .26, 0, 0, -90, 0)), place(0, 0, 0, -54, 0, 0)), d, .44, k * .8, .02, .015, KRAFT, 0);
    slab(place(-2.95, 2.0, .25, -8, 24, 10), .52, .52, .1, .13, .035, INK, tx[1]);
    slab(place(-1.75, 2.45, .0, -4, 10, -9), .46, .46, .09, .115, .035, hexc(0xf6f4f0), tx[2]);
    slab(place(-2.6, 3.42, -.1, 4, 22, -5), .38, .38, .08, .095, .03, KRAFT, tx[3]);
    slab(place(1.75, 2.13, .2, -3, -19, 0), 1.6, 2.0, .06, .056, .02, hexc(0xe4e2df), tx[0]);
    parcel(place(3.95, .36, 1.15, 0, -28, 0), .48, .36, .4);
  } else {
    ro = v(0, 3.1, 8.2); at = v(0, .82, 0); fov = 21;
    if (!strcmp(a[1], "deb")) parcel(place(0, .78, 0, 0, 33, 0), 1.02, .78, .8);
    else if (!strcmp(a[1], "flatpak"))
      for (int i = 0; i < 3; i++) parcel(place(i == 1 ? .1 : 0, .21 + i * .43, 0, 0, 33 + (i == 1 ? 9 : i == 2 ? -6 : 0), 0), 1.12, .2, .84);
    else slab(place(0, 1.02, 0, -9, 28, 0), .98, .98, .24, .24, .08, INK, tx[0]);
  }
  fw = norm(sub(at, ro)); rt = norm(cross(fw, v(0, 1, 0))); up = cross(rt, fw); fl = .5f / tanf(fov * M_PI / 360);
  img = calloc(3 * W * H, sizeof(float)); pthread_t th[7];
  for (int i = 0; i < 7; i++) pthread_create(th + i, 0, work, 0);
  for (int i = 0; i < 7; i++) pthread_join(th[i], 0);
  FILE *f = fopen(a[2], "wb"); fprintf(f, "P6\n%d %d\n255\n", W, H);
  for (int i = 0; i < W * H * 3; i++) fputc((int)(255 * powf(fminf(fmaxf(img[i], 0), 1), 1 / 2.2f) + .5f), f);
  return fclose(f);
}
