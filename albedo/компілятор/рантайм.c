// Альбедо, М5: рантайм скомпільованої програми (компілятор.py дописує до нього саму програму). Без libc: памʼять — від
// господаря (імпортована), дії — лише імпорти «ngr». Облік той самий, що в еталона й Атанора: крок на вузол, «робота»
// (логічний розмір / 64), межі --кроки, --розмір і «сумарно створено». Чого рантайм не вміє (ціле понад 64 біти, рядок
// із символом поза простими абетками), він не вдає: увесь вивід і слід — у буфері до кінця, тож тоді модуль не пише
// нічого й каже 120 — програму виконає ядро.
typedef unsigned long size_t;
typedef long long i64;
typedef unsigned long long u64;
typedef unsigned char u8;
typedef int i32;

__attribute__((import_module("ngr"), import_name("out"))) void ngr_out(const u8 *p, size_t n);
__attribute__((import_module("ngr"), import_name("err"))) void ngr_err(const u8 *p, size_t n);
__attribute__((import_module("ngr"), import_name("body"))) void ngr_body(const u8 *p, size_t n);
__attribute__((import_module("ngr"), import_name("trace"))) void ngr_trace(const u8 *p, size_t n);

// ---- памʼять: проста купа над памʼяттю господаря (росте memory.grow; звільнення немає — межу дає «сумарно створено»)
extern u8 __heap_base;
static u8 *heap_top = 0, *heap_end = 0;
static int oom = 0;
__attribute__((export_name("ngr_alloc"))) void *ngr_alloc(size_t n) {
    if (!heap_top) { heap_top = &__heap_base; heap_end = (u8 *)(__builtin_wasm_memory_size(0) * 65536); }
    n = (n + 15) & ~(size_t)15;
    while ((size_t)(heap_end - heap_top) < n) {
        size_t pages = (n - (size_t)(heap_end - heap_top)) / 65536 + 16;
        if (__builtin_wasm_memory_grow(0, pages) == (size_t)-1) { oom = 1; return 0; }
        heap_end += pages * 65536;
    }
    void *p = heap_top;
    heap_top += n;
    return p;
}
void *memcpy(void *d, const void *s, size_t n) { u8 *a = d; const u8 *b = s; while (n--) *a++ = *b++; return d; }
void *memset(void *d, int c, size_t n) { u8 *a = d; while (n--) *a++ = (u8)c; return d; }
void *memmove(void *d, const void *s, size_t n) {
    u8 *a = d; const u8 *b = s;
    if (a < b) while (n--) *a++ = *b++; else { a += n; b += n; while (n--) *--a = *--b; }
    return d;
}
static size_t cstrlen(const char *s) { size_t n = 0; while (s[n]) n++; return n; }

// ---- буфер байтів
typedef struct { u8 *p; size_t n, cap; } Buf;
static void buf_put(Buf *b, const void *s, size_t n) {
    if (b->n + n > b->cap) {
        size_t c = b->cap ? b->cap * 2 : 4096;
        while (c < b->n + n) c *= 2;
        u8 *q = ngr_alloc(c);
        if (!q) return;
        if (b->n) memcpy(q, b->p, b->n);
        b->p = q; b->cap = c;
    }
    memcpy(b->p + b->n, s, n);
    b->n += n;
}
static void buf_s(Buf *b, const char *s) { buf_put(b, s, cstrlen(s)); }
static void buf_i(Buf *b, i64 x) {
    char t[24]; int i = 23; u64 u = x < 0 ? (u64)0 - (u64)x : (u64)x;
    t[i] = 0;
    do { t[--i] = (char)('0' + u % 10); u /= 10; } while (u);
    if (x < 0) t[--i] = '-';
    buf_s(b, t + i);
}

// ---- стан запуску
static i64 steps_left, steps0, max_size, alloc_total, alloc_cap;
static int rt_err = 0, rt_fallback = 0, rt_any = 0;   // помилка мови (код 1) / «не вмію» (код 120, нічого не виведено)
static Buf out_buf, err_text, recs;       // вивід програми, текст помилки, записи сліду (рядок \0 тіло \0 ...)
static int nrec = 0;
#define MAX_BUF (64u << 20)               // більше — уже не «буфер до кінця»: віддаємо ядру

static int rt_fatal = 0, rt_wh = 0;       // помилка-межа (її ☂ не ловить і ∫ Σ не позначають) / уже позначено елементом
static int err_l, err_c;
static void fail_x(int l, int c, const char *msg, const char *tail, int fatal) {
    if (rt_err || rt_fallback) return;
    rt_err = 1; rt_any = 1; rt_fatal = fatal; err_l = l; err_c = c;
    buf_s(&err_text, msg);
    if (tail) buf_s(&err_text, tail);
}
#define fail_at(l, c, m, t) fail_x(l, c, m, t, 1)
static void fail_ngr(int l, int c, const char *msg) { fail_x(l, c, msg, 0, 0); }
// помилка в тілі ∫ Σ (each еталона): «g, елемент №N (§ i): …» — раз, найближчим циклом; межі (Fatal) — без позначки
static void wrap_err(const char *g, i64 i) {
    if (!rt_err || rt_fatal || rt_wh) return;
    Buf t = {0}; buf_s(&t, g); buf_s(&t, ", елемент №"); buf_i(&t, i + 1); buf_s(&t, " (§ "); buf_i(&t, i); buf_s(&t, "): ");
    buf_put(&t, err_text.p, err_text.n);
    err_text = t; rt_wh = 1;
}
static void fallback(void) { if (!rt_err) { rt_fallback = 1; rt_any = 1; } }

#define STEP(l, c) do { if (--steps_left < 0) { fail_at(l, c, "перевищено ліміт кроків (--кроки)", 0); } } while (0)
static void work(i64 units, int l, int c) {
    steps_left -= units / 64;
    if (steps_left < 0) fail_at(l, c, "перевищено ліміт кроків (--кроки)", 0);
}
static void msg_num2(Buf *b, const char *a, i64 x, const char *m, i64 y, const char *z) { buf_s(b, a); buf_i(b, x); buf_s(b, m); buf_i(b, y); buf_s(b, z); }
// sized (облік 1.2): спершу межа одного значення, далі «робота» й «сумарно створено» за spent
static void sized(i64 n, i64 spent, const char *g, int l, int c) {
    if (rt_err) return;
    if (n > max_size) {
        Buf t = {0}; msg_num2(&t, ": значення завелике (логічний розмір ", n, " > --розмір ", max_size, ")"); buf_put(&t, "", 1);
        fail_at(l, c, g, (const char *)t.p);
        return;
    }
    if (spent > 1) {
        work(spent, l, c);
        alloc_total += spent;
        if (alloc_total > alloc_cap && !rt_err) {
            Buf t = {0}; msg_num2(&t, "сумарно створено забагато (", alloc_total, " > 20 × --розмір", 0, ")");
            // «> 20 × --розмір)»: другого числа немає
            t.n -= 2; buf_s(&t, ")"); buf_put(&t, "", 1);
            fail_at(l, c, (const char *)t.p, 0);
        }
    }
}

// ---- цілі: 64 біти; понад — «не вмію» (Python тут має довге ціле)
static inline __attribute__((always_inline)) i64 int_n(i64 x) {
    u64 u = x < 0 ? (u64)0 - (u64)x : (u64)x;
    int bl = u ? 64 - __builtin_clzll(u) : 0;
    return 1 + bl / 3;
}
static inline i64 add_i(i64 a, i64 b) { i64 r; if (__builtin_add_overflow(a, b, &r)) { fallback(); return 0; } return r; }
static inline i64 sub_i(i64 a, i64 b) { i64 r; if (__builtin_sub_overflow(a, b, &r)) { fallback(); return 0; } return r; }
static i64 mul_i(i64 a, i64 b) {   // без __multi3 (компілятор-rt тут немає): швидко для малих, інакше — діленням
    const i64 MX = 0x7FFFFFFFFFFFFFFFLL, MN = -MX - 1;
    if (a > -3037000499LL && a < 3037000499LL && b > -3037000499LL && b < 3037000499LL) return a * b;
    if (a > 0) { if (b > 0) { if (a > MX / b) goto o; } else { if (b < MN / a) goto o; } }
    else { if (b > 0) { if (a < MN / b) goto o; } else { if (a != 0 && b < MX / a) goto o; } }
    return (i64)((u64)a * (u64)b);
o:  fallback(); return 0;
}
static inline i64 mod_i(i64 a, i64 b, int l, int c) {   // як % у Python: знак остачі — як у дільника
    if (b == 0) { fail_ngr(l, c, "‰: ділення на нуль"); return 0; }
    if (b == -1) return 0;
    i64 r = a % b;
    if (r != 0 && ((r < 0) != (b < 0))) r += b;
    return r;
}
// результат цілого гліфа (швидкий шлях еталона): n > 1 — «сумарно створено»; «робота» n/64 для 64-бітного цілого завжди 0 (n ≤ 22)
static void alloc_over(int l, int c) {
    Buf t = {0}; msg_num2(&t, "сумарно створено забагато (", alloc_total, " > 20 × --розмір", 0, ")"); t.n -= 2; buf_s(&t, ")"); buf_put(&t, "", 1);
    fail_at(l, c, (const char *)t.p, 0);
}
static void too_big(i64 n, const char *g, int l, int c) {
    Buf t = {0}; msg_num2(&t, ": значення завелике (логічний розмір ", n, " > --розмір ", max_size, ")"); buf_put(&t, "", 1);
    fail_at(l, c, g, (const char *)t.p);
}
static inline __attribute__((always_inline)) i64 int_res(i64 r, const char *g, int l, int c) {
    i64 n = int_n(r);
    if (__builtin_expect(n > max_size, 0)) { too_big(n, g, l, c); return 0; }
    if (n > 1) { alloc_total += n; if (__builtin_expect(alloc_total > alloc_cap, 0)) alloc_over(l, c); }
    return r;
}

// ---- рядки: UTF-8, лише ASCII-друковані й прості абетки (кирилиця, латиниця-1): інакше «не вмію» (visible/safe — у ядра)
typedef struct { const u8 *p; i32 b, nch; } Str;
static i64 str_n(Str s) { return (i64)s.nch + 1; }
static Str str_lit(const char *p, i32 b, i32 nch) { Str s = { (const u8 *)p, b, nch }; return s; }
static Str str_cat(Str a, Str x, int l, int c) {
    Str r = { 0, 0, 0 };
    if (rt_err || rt_fallback) return r;
    if (str_n(a) + str_n(x) > max_size) {
        Buf t = {0}; msg_num2(&t, ": значення завелике (", str_n(a) + str_n(x), " > --розмір ", max_size, ")"); buf_put(&t, "", 1);
        fail_at(l, c, "＋", (const char *)t.p);
        return r;
    }
    u8 *q = ngr_alloc((size_t)a.b + (size_t)x.b + 1);
    if (!q) { fallback(); return r; }
    memcpy(q, a.p, (size_t)a.b); memcpy(q + a.b, x.p, (size_t)x.b);
    r.p = q; r.b = a.b + x.b; r.nch = a.nch + x.nch;
    sized(str_n(r), str_n(r), "＋", l, c);
    return r;
}
static Str str_of_int(i64 x, int l, int c) {   // σ: показ цілого
    Str r = { 0, 0, 0 };
    if (rt_err || rt_fallback) return r;
    work(int_n(x), l, c);                      // σ — важкий гліф: робота за розмір аргументу
    if (int_n(x) > max_size) {
        Buf t = {0}; msg_num2(&t, ": значення завелике (> --розмір ", max_size, "", 0, ")"); t.n -= 2; buf_s(&t, ")"); buf_put(&t, "", 1);
        fail_at(l, c, "σ", (const char *)t.p);
        return r;
    }
    char d[24]; int k = 24; u64 u = x < 0 ? (u64)0 - (u64)x : (u64)x;
    do { d[--k] = (char)('0' + u % 10); u /= 10; } while (u);
    if (x < 0) d[--k] = '-';
    u8 *q = ngr_alloc((size_t)(24 - k));
    if (!q) { fallback(); return r; }
    memcpy(q, d + k, (size_t)(24 - k));
    r.p = q; r.b = 24 - k; r.nch = 24 - k;
    sized(str_n(r), str_n(r), "σ", l, c);
    return r;
}
static int str_eq(Str a, Str b) { if (a.b != b.b) return 0; for (i32 i = 0; i < a.b; i++) if (a.p[i] != b.p[i]) return 0; return 1; }

// ---- списки цілих
typedef struct { i64 len, n; i64 a[]; } List;
static List *list_new(i64 len) {
    List *l = ngr_alloc(sizeof(List) + (size_t)len * 8);
    if (!l) { fallback(); return 0; }
    l->len = len; l->n = 1;
    return l;
}
static i64 bits_sum(i64 a, i64 b) {           // Σ int_n(i) для i від a до b — без самого ряду
    i64 s = 0;
    for (i64 i = a; i <= b;) {
        i64 n = int_n(i), j;
        if (i >= 0) { int bl = i ? 64 - __builtin_clzll((u64)i) : 0; j = bl >= 63 ? b : ((i64)1 << bl) - 1; }
        else { u64 u = (u64)0 - (u64)i; int bl = 64 - __builtin_clzll(u); j = -(i64)(((u64)1 << (bl - 1))); if (j < i) j = i; }
        // [i, j] — цілі з тією самою довжиною в бітах (а отже й n)
        if (j > b) j = b;
        if (i < 0 && j >= 0) j = -1;
        s += n * (j - i + 1);
        if (j == b) break;
        i = j + 1;
    }
    return s;
}
// … a b: межа довжини, логічний розмір, «робота» — як у еталона; самого ряду не будуємо, якщо його лише обходять
static int range_ok(i64 a, i64 b, int l, int c) {
    if (rt_err || rt_fallback) return 0;
    if (b >= a && (u64)(b - a) + 1 > (u64)max_size) {
        Buf t = {0}; msg_num2(&t, ": ряд завеликий (", b - a + 1, " > --розмір ", max_size, ")"); buf_put(&t, "", 1);
        fail_at(l, c, "…", (const char *)t.p);
        return 0;
    }
    i64 n = 1 + (b >= a ? bits_sum(a, b) : 0);
    sized(n, n, "…", l, c);
    return !rt_err;
}
static List *range_list(i64 a, i64 b, int l, int c) {
    if (!range_ok(a, b, l, c)) return 0;
    List *r = list_new(b >= a ? b - a + 1 : 0);
    if (!r) return 0;
    for (i64 i = 0; i < r->len; i++) r->a[i] = a + i;
    r->n = 1 + (b >= a ? bits_sum(a, b) : 0);
    return r;
}
static inline __attribute__((always_inline)) i64 list_get(List *x, i64 i, int l, int c) {
    if (__builtin_expect(!(-x->len <= i && i < x->len), 0)) {
        Buf t = {0}; msg_num2(&t, "§: індекс ", i, " поза межами (довжина ", x->len, ")"); buf_put(&t, "", 1);
        fail_ngr(l, c, (const char *)t.p);
        return 0;
    }
    return x->a[i < 0 ? x->len + i : i];
}

// ---- слід: рядок (порядок полів) і тіло (ключі за абеткою) — заглушки «попередній» і «хеш» заповнює господар
static void json_str(Buf *b, const u8 *p, size_t n) {
    buf_s(b, "\"");
    for (size_t i = 0; i < n; i++) {
        u8 ch = p[i];
        if (ch == '"') buf_s(b, "\\\"");
        else if (ch == '\\') buf_s(b, "\\\\");
        else if (ch == '\n') buf_s(b, "\\n");
        else if (ch == '\t') buf_s(b, "\\t");
        else buf_put(b, &ch, 1);
    }
    buf_s(b, "\"");
}
static void json_cs(Buf *b, const char *s) { json_str(b, (const u8 *)s, cstrlen(s)); }
typedef struct { const char *k; Buf v, vb; } Field;     // vb — значення для тіла, якщо інше (вкладений словник)
static void rec_emit(const char *event, Field *f, int nf) {
    // рядок: №, подія, глибина, поля по черзі, попередній, хеш; тіло: усе те саме без «хеш», ключі — за кодами (UTF-8)
    nrec++;
    Field all[24]; int na = 0;
    Buf num = {0}; buf_i(&num, nrec);
    Buf ev = {0}; json_cs(&ev, event);
    Buf zero = {0}; buf_s(&zero, "0");
    Buf prev = {0}; buf_s(&prev, "\"0000000000000000\"");
    Buf none = {0};
    all[na].k = "№"; all[na].v = num; all[na++].vb = none;
    all[na].k = "подія"; all[na].v = ev; all[na++].vb = none;
    all[na].k = "глибина"; all[na].v = zero; all[na++].vb = none;
    for (int i = 0; i < nf; i++) all[na++] = f[i];
    all[na].k = "попередній"; all[na].v = prev; all[na++].vb = none;
    Buf line = {0}, body = {0};
    buf_s(&line, "{");
    for (int i = 0; i < na; i++) { if (i) buf_s(&line, ", "); json_cs(&line, all[i].k); buf_s(&line, ": "); buf_put(&line, all[i].v.p, all[i].v.n); }
    buf_s(&line, ", \"хеш\": \"0000000000000000\"}\n");
    int idx[24]; for (int i = 0; i < na; i++) idx[i] = i;
    for (int i = 1; i < na; i++) for (int j = i; j > 0; j--) {     // за байтами UTF-8 = за кодами символів
        const u8 *x = (const u8 *)all[idx[j - 1]].k, *y = (const u8 *)all[idx[j]].k;
        while (*x && *x == *y) { x++; y++; }
        if (*x > *y) { int t = idx[j]; idx[j] = idx[j - 1]; idx[j - 1] = t; } else break;
    }
    buf_s(&body, "{");
    for (int i = 0; i < na; i++) {
        Field *x = &all[idx[i]];
        if (i) buf_s(&body, ", ");
        json_cs(&body, x->k); buf_s(&body, ": ");
        if (x->vb.n) buf_put(&body, x->vb.p, x->vb.n); else buf_put(&body, x->v.p, x->v.n);
    }
    buf_s(&body, "}");
    buf_put(&recs, line.p, line.n); buf_put(&recs, "", 1);
    buf_put(&recs, body.p, body.n); buf_put(&recs, "", 1);
}
static Field fs_str(const char *k, const u8 *p, size_t n) { Field f = { k, {0}, {0} }; json_str(&f.v, p, n); return f; }
static Field fs_raw(const char *k, const char *raw) { Field f = { k, {0}, {0} }; buf_s(&f.v, raw); return f; }
static Field fs_two(const char *k, const char *line, const char *body) { Field f = { k, {0}, {0} }; buf_s(&f.v, line); buf_s(&f.vb, body); return f; }

// друк і запис «вивід»: текст — показ значення, у сліді — рядок мови 「…」
static void print_text(const u8 *p, size_t n, int l, int c, i64 vn) {
    if (rt_err || rt_fallback) return;
    if (vn > max_size) {
        Buf t = {0}; msg_num2(&t, "»: значення завелике для друку (> --розмір ", max_size, "", 0, ")"); t.n -= 2; buf_s(&t, ")"); buf_put(&t, "", 1);
        fail_at(l, c, (const char *)t.p, 0);
        return;
    }
    work(vn, l, c);                            // показ — обхід усього значення (облік 1.2)
    if (rt_err) return;
    Buf lit = {0};
    buf_s(&lit, "「");
    for (size_t i = 0; i < n; i++) {
        u8 ch = p[i];
        if (ch == '\\') buf_s(&lit, "\\\\");
        else if (ch == '\n') buf_s(&lit, "\\n");
        else if (i + 2 < n && ch == 0xE3 && p[i + 1] == 0x80 && p[i + 2] == 0x8D) { buf_s(&lit, "\\」"); i += 2; }
        else buf_put(&lit, &ch, 1);
    }
    buf_s(&lit, "」");
    Field f[2] = { fs_raw("агент", "\"головний\""), fs_str("текст", lit.p, lit.n) };
    rec_emit("вивід", f, 2);
    buf_put(&out_buf, p, n); buf_put(&out_buf, "\n", 1);
    if (out_buf.n > MAX_BUF || recs.n > MAX_BUF) fallback();
}
static void print_int(i64 x, int l, int c) { Buf t = {0}; buf_i(&t, x); print_text(t.p, t.n, l, c, int_n(x)); }
static void print_str(Str s, int l, int c) { print_text(s.p, (size_t)s.b, l, c, str_n(s)); }
static void print_bool(int b, int l, int c) { print_text((const u8 *)(b ? "●" : "○"), 3, l, c, 1); }
static void print_list(List *x, int l, int c) {
    Buf t = {0}; buf_s(&t, "【");
    for (i64 i = 0; i < x->len; i++) { if (i) buf_s(&t, " "); buf_i(&t, x->a[i]); }
    buf_s(&t, "】");
    print_text(t.p, t.n, l, c, x->n);
}

// ---- конфіг від господаря (як у albedo/src/lib.rs) і «початок»
static const u8 *cf[64]; static size_t cfl[64]; static int ncf = 0;
static i64 cf_num(int i) { i64 r = 0; int neg = 0; size_t k = 0; if (cfl[i] && cf[i][0] == '-') { neg = 1; k = 1; } for (; k < cfl[i]; k++) { if (cf[i][k] < '0' || cf[i][k] > '9') return 0; r = r * 10 + (cf[i][k] - '0'); } return neg ? -r : r; }
static int plain(const u8 *p, size_t n) {   // ASCII-друковані, латиниця-1 (літери), кирилиця — інакше «не вмію» (safe — у ядра)
    for (size_t i = 0; i < n;) {
        u8 ch = p[i];
        if (ch >= 0x20 && ch < 0x7F) { i++; continue; }
        if (ch >= 0xC0 && ch < 0xE0 && i + 1 < n) {
            unsigned cp = ((unsigned)(ch & 0x1F) << 6) | (p[i + 1] & 0x3F);
            if ((p[i + 1] & 0xC0) != 0x80) return 0;
            if ((cp >= 0xC0 && cp <= 0xFF && cp != 0xD7 && cp != 0xF7) || (cp >= 0x400 && cp <= 0x4FF)) { i += 2; continue; }
        }
        return 0;
    }
    return 1;
}
static void start_records(const u8 *c, size_t cn) {
    ncf = 0; cf[0] = c;
    for (size_t i = 0; i < cn && ncf < 63; i++) if (c[i] == 0) { cfl[ncf] = (size_t)(c + i - cf[ncf]); cf[++ncf] = c + i + 1; }
    cfl[ncf] = (size_t)(c + cn - cf[ncf]); ncf++;
    i64 nargs = cf_num(14);
    if (15 + nargs > ncf || (cfl[12] && cfl[13])) { fallback(); return; }   // шаблони хостів у печатці й увімкнено: «початок» інший — це ядру
    for (int i = 0; i < ncf; i++) if (!plain(cf[i], cfl[i])) { fallback(); return; }
    steps0 = steps_left = cf_num(8); max_size = cf_num(9); alloc_cap = 20 * max_size;
    Buf args = {0}; buf_s(&args, "[");
    for (i64 i = 0; i < nargs; i++) { if (i) buf_s(&args, ", "); json_str(&args, cf[15 + i], cfl[15 + i]); }
    buf_s(&args, "]");
    Buf allowed = {0}; buf_s(&allowed, "[");
    for (int i = 15 + (int)nargs; i < ncf; i++) { if (i > 15 + nargs) buf_s(&allowed, ", "); json_str(&allowed, cf[i], cfl[i]); }
    buf_s(&allowed, "]");
    Buf lim = {0}, limb = {0};
    // ліміти: рядок — у порядку полів, тіло — ключі за абеткою («виклики», «зерно», «кроки», «облік», «розмір», «слід»)
    buf_s(&lim, "{\"кроки\": "); buf_put(&lim, cf[8], cfl[8]); buf_s(&lim, ", \"розмір\": "); buf_put(&lim, cf[9], cfl[9]);
    buf_s(&lim, ", \"слід\": "); buf_put(&lim, cf[10], cfl[10]); buf_s(&lim, ", \"зерно\": "); buf_put(&lim, cf[7], cfl[7]);
    buf_s(&lim, ", \"облік\": \"робота\", \"виклики\": 20000}");
    buf_s(&limb, "{\"виклики\": 20000, \"зерно\": "); buf_put(&limb, cf[7], cfl[7]); buf_s(&limb, ", \"кроки\": "); buf_put(&limb, cf[8], cfl[8]);
    buf_s(&limb, ", \"облік\": \"робота\", \"розмір\": "); buf_put(&limb, cf[9], cfl[9]); buf_s(&limb, ", \"слід\": "); buf_put(&limb, cf[10], cfl[10]); buf_s(&limb, "}");
    Field f[11] = {
        fs_raw("версія", "\"1.7\""), fs_str("інтерпретатор", cf[5], cfl[5]), fs_str("програма", cf[0], cfl[0]), fs_str("sha256", cf[2], cfl[2]),
        { "аргументи", args, {0} }, fs_str("час", cf[3], cfl[3]), fs_str("запуск", cf[4], cfl[4]), fs_str("тека", cf[1], cfl[1]),
        fs_str("дозволи_власника", cf[6], cfl[6]), { "дозволено", allowed, {0} }, { "ліміти", lim, limb } };
    rec_emit("початок", f, 11);
}
int strcmp(const char *a, const char *b) { while (*a && *a == *b) { a++; b++; } return (u8)*a - (u8)*b; }

// «печатка»: намір і дозволи — від компілятора (дозволи — тим самим JSON, що в еталона: рядок і тіло окремо)
static void seal_record(const char *intent_line, const char *intent_body, const char *caps_line, const char *caps_body) {
    Field f[3] = { fs_raw("агент", "\"головний\""), fs_two("намір", intent_line, intent_body), fs_two("дозволи", caps_line, caps_body) };
    rec_emit("печатка", f, 3);
}

static i32 finish(void) {
    if (rt_fallback || oom) {
        const char *m = "альбедо: цього в модулі ще немає, програму не запущено (скомпільована програма: ціле понад 64 біти, символ поза простими абетками чи завеликий вивід)";
        ngr_err((const u8 *)m, cstrlen(m));
        return 120;
    }
    if (rt_err) {
        Buf t = {0}; buf_s(&t, "✗ "); buf_i(&t, err_l); buf_s(&t, ":"); buf_i(&t, err_c); buf_s(&t, " "); buf_put(&t, err_text.p, err_text.n);
        err_text = t;
        Field f[1] = { fs_str("повідомлення", err_text.p, err_text.n) };
        rec_emit("помилка", f, 1);
    } else {
        Buf k = {0}; buf_i(&k, steps0 - steps_left);
        Field f[1] = { { "кроків", k, {0} } };
        rec_emit("кінець", f, 1);
    }
    for (size_t i = 0; i < recs.n;) {          // записи: рядок \0 тіло \0
        size_t a = i; while (recs.p[i]) i++; size_t la = i - a; i++;
        size_t b = i; while (recs.p[i]) i++; size_t lb = i - b; i++;
        ngr_body(recs.p + b, lb);
        ngr_trace(recs.p + a, la);
    }
    if (out_buf.n) ngr_out(out_buf.p, out_buf.n);
    if (rt_err) { ngr_err(err_text.p, err_text.n); return 1; }
    return 0;
}
