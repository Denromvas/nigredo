#!/usr/bin/env python3
"""Компілятор .ngr → WebAssembly (план «Альбедо», М5), перша робоча версія.

Програма, у якої типи відомі до запуску (§5а) і яка вся — з цілих, рядків і циклів над ними, стає модулем WASM для того
самого господаря (albedo/хост.mjs), що й ядро: дії — лише імпорти «ngr», межу тримає господар. Облік — як у мові: крок на
вузол, «робота», --розмір, «сумарно створено»; вивід, слід і помилки — ті самі, що в еталона й Атанора (звіряє звірити.py).

Чого компілятор не вміє, він не вдає: код виходу 120 і причина в stderr — програму виконає ядро. Під час запуску так само:
ціле понад 64 біти чи рядок із символом поза простими абетками — модуль нічого не виводить і каже 120 (вивід і слід
до кінця тримає в буфері).

Шлях: дерево еталона (його ж розбір і типи) → C з рантаймом (рантайм.c) → clang --target=wasm32 → .wasm.

Запуск: python3 albedo/компілятор/компілятор.py програма.ngr [-o модуль.wasm] [--c файл.c]
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'interpreter'))
import nigredo as N  # noqa: E402

INT, STR, BOOL, LIST, NONE = 'int', 'str', 'bool', 'list', 'none'
CT = {INT: 'i64', STR: 'Str', BOOL: 'i32', LIST: 'List *'}
ZERO = {INT: '0', STR: '(Str){0, 0, 0}', BOOL: '0', LIST: '0', NONE: '0'}
SIZE = {INT: 'int_n({})', STR: 'str_n({})', BOOL: '1', LIST: '({})->n'}
PLAIN_EXTRA = '\n\t'
I64 = (-(1 << 63), (1 << 63) - 1)


class Refuse(Exception):
    """Цього компілятор ще не вміє — програму виконає ядро."""


def plain_char(ch):
    o = ord(ch)
    return 0x20 <= o < 0x7F or (0xC0 <= o <= 0xFF and o not in (0xD7, 0xF7)) or 0x400 <= o <= 0x4FF or ch in PLAIN_EXTRA


def c_str(b):
    return '"' + ''.join(chr(x) if 0x20 <= x < 0x7F and chr(x) not in '"\\?' else f'\\{x:03o}' for x in b) + '"'


class Fn:
    def __init__(self, name, lam):
        self.name, self.params, self.body, self.inst = name, lam[2], lam[3], {}


class Comp:
    def __init__(self):
        self.globals = {}          # імʼя → (тип, імʼя в C) або Fn
        self.defs = []             # глобальні змінні й функції C
        self.code = None           # рядки поточної функції C
        self.tmp = 0
        self.ret = NONE
        self.fail = 'fail'          # куди йти з помилкою: у тілі ∫ Σ — до позначки елемента
        self.meas = []              # заміри кроків тіла циклу: найбільше кроків за оберт і чи є робота, що залежить від даних
        self.unchecked = False      # тіло, перед яким уже перевірено, що кроків вистачить: крок — без перевірки
        self.inlining = []          # функції, чиє тіло зараз вставлено в цикл (рекурсія — до ядра)
        self.nfun = 0

    def t(self):
        self.tmp += 1
        return f't{self.tmp}'

    def emit(self, line):
        self.code.append(line)

    def ck(self):
        self.emit(f'if (__builtin_expect(rt_any, 0)) goto {self.fail};')

    def step(self, node):
        for m in self.meas:
            m['cost'] += 1
        self.emit('steps_left--;' if self.unchecked else f'STEP({node[1][0]}, {node[1][1]});')

    def bad(self):
        """Робота, що залежить від даних (рядки, ряди, вкладені цикли): кроки тіла наперед не відомі."""
        for m in self.meas:
            m['bad'] = True

    def dual(self, build):
        """Тіло циклу двічі: якщо кроків вистачає на найдовший шлях тіла (лише цілі — «робота» там завжди 0), то без
        перевірки кожного кроку; інакше — з перевіркою на кожному вузлі, щоб помилка була там само, де в еталона."""
        saved = self.code
        self.code = []
        m = {'cost': 0, 'bad': False}
        self.meas.append(m)
        build()
        self.meas.pop()
        checked = self.code
        for o in self.meas:          # зовнішні заміри бачать це тіло як невідоме: воно в циклі
            o['bad'] = True
        if m['bad'] or self.unchecked:
            self.code = saved + checked
            return
        self.code, self.unchecked = [], True
        build()
        fast = self.code
        self.code, self.unchecked = saved, False
        self.emit(f'if (__builtin_expect(steps_left >= {m["cost"]}, 1)) {{')
        self.code += fast
        self.emit('} else {')
        self.code += checked
        self.emit('}')

    def look(self, scopes, name):
        for s in reversed(scopes):
            if name in s:
                return s[name]
        if name in self.globals:
            return self.globals[name]
        raise Refuse(f'імʼя «{name}» тут невідоме до запуску')

    def size(self, ty, e):
        return SIZE[ty].format(e)

    # ---------------------------------------------------------------- вирази
    def gen(self, n, sc):
        k = n[0]
        pos = f'{n[1][0]}, {n[1][1]}'
        if k == 'lit':
            v = n[2]
            self.step(n)
            if isinstance(v, bool):
                return ('1' if v else '0'), BOOL
            if isinstance(v, int):
                if not I64[0] <= v <= I64[1]:
                    raise Refuse('ціле понад 64 біти в тексті програми')
                return (f'((i64){v}LL)' if v != I64[0] else '((i64)(-9223372036854775807LL - 1))'), INT
            if isinstance(v, str):
                if N.visible(v) != v:           # невидиме друк показав би як ⟨U+…⟩ — цього рантайм не робить
                    raise Refuse('рядок із невидимим символом')
                b = v.encode('utf-8')
                t = self.t()
                self.emit(f'Str {t} = str_lit({c_str(b)}, {len(b)}, {len(v)});')
                return t, STR
            raise Refuse(f'літерал {type(v).__name__}')
        if k == 'var':
            x = self.look(sc, n[2])
            if isinstance(x, Fn):
                raise Refuse('функція як значення поза Σ ∫ ↻')
            self.step(n)
            return x[1], x[0]
        if k == 'list':
            self.step(n)
            els = []
            for e in n[2]:
                v, ty = self.gen(e, sc)
                if ty != INT:
                    raise Refuse('список не з цілих')
                els.append(v)
            if len(els) + 1 >= 64:
                self.bad()
            t = self.t()
            self.emit(f'List *{t} = list_new({len(els)});')
            self.ck()
            for i, v in enumerate(els):
                self.emit(f'{t}->a[{i}] = {v};')
            self.emit(f'{t}->n = 1' + ''.join(f' + int_n({v})' for v in els) + ';')
            self.emit(f'sized({t}->n, {len(els) + 1}, "【】", {pos});')
            self.ck()
            return t, LIST
        if k == 'call':
            f = self.look(sc, n[2])
            if not isinstance(f, Fn):
                raise Refuse('виклик не функції')
            self.step(n)
            args = [self.gen(a, sc) for a in n[3]]
            return self.call(f, args, n)
        if k == 'op':
            return self.op(n, sc, pos)
        raise Refuse(f'вузол «{k}»')

    def call(self, f, args, n):
        if len(args) != len(f.params) or any(not isinstance(p, str) for p in f.params):
            raise Refuse('виклик з іншою кількістю аргументів чи розбором')
        cname, rty = self.instance(f, tuple(ty for _, ty in args))
        t = self.t()
        self.emit(f'{CT[rty]} {t} = {cname}({", ".join(v for v, _ in args)});')
        self.ck()
        return t, rty

    def instance(self, f, tys):
        key = (tys, self.unchecked)
        if key in f.inst:
            r = f.inst[key]
            if r is None:
                raise Refuse('рекурсія')
            cname, rty, cost = r
            for m in self.meas:
                if cost is None:
                    m['bad'] = True
                else:
                    m['cost'] += cost
            return cname, rty
        f.inst[key] = None
        saved = (self.code, self.ret, self.fail, self.meas)
        self.code, self.fail = [], 'fail'
        fm = {'cost': 0, 'bad': False}
        self.meas = [fm]
        self.nfun += 1
        cname = f'f{self.nfun}'
        params = []
        scope = {}
        for i, (p, ty) in enumerate(zip(f.params, tys)):
            if ty == NONE:
                raise Refuse('аргумент ∅')
            params.append(f'{CT[ty]} p{i}')
            scope[p] = (ty, f'p{i}')
        v, rty = self.gen(f.body, [scope])
        if rty == NONE:
            raise Refuse('функція без значення')
        body = self.code
        self.code, self.ret, self.fail, self.meas = saved
        cost = None if fm['bad'] else fm['cost']
        for m in self.meas:
            if cost is None:
                m['bad'] = True
            else:
                m['cost'] += cost
        self.defs.append(f'static {CT[rty]} {cname}({", ".join(params)}) {{\n  ' + '\n  '.join(body) +
                         f'\n  return {v};\nfail:\n  return {ZERO[rty]};\n}}')
        f.inst[key] = (cname, rty, cost)
        return cname, rty

    def fn_arg(self, n, sc, arity):
        """Функція для Σ ∫ ↻: λ на місці (тіло — тут же, у циклі) чи ∘імʼя (виклик функції C). Крок за сам вузол — тут."""
        if n[0] == 'lam':
            if len(n[2]) != arity or any(not isinstance(p, str) for p in n[2]):
                raise Refuse('λ з іншою кількістю параметрів чи розбором')
            self.step(n)
            return ('lam', n)
        if n[0] == 'var':
            f = self.look(sc, n[2])
            if isinstance(f, Fn):
                if len(f.params) != arity:
                    raise Refuse('функція з іншою кількістю параметрів')
                self.step(n)
                return ('fn', f)
        raise Refuse('функція в Σ ∫ ↻ — не λ і не ∘імʼя')

    def apply(self, fa, args, sc, node):
        """Тіло функції для одного елемента: λ — тут же (параметри — змінні C), ∘імʼя — виклик."""
        if fa[0] == 'fn':                # ∘імʼя в циклі — тіло тут же, як λ (функція бачить лише свої параметри й глобальні)
            f = fa[1]
            if f in self.inlining or any(not isinstance(p, str) for p in f.params):
                raise Refuse('рекурсія чи розбір у параметрах')
            self.inlining.append(f)
            try:
                return self.apply(('lam', ('lam', node[1], f.params, f.body)), args, [], node)
            finally:
                self.inlining.pop()
        lam = fa[1]
        scope = {}
        for p, (v, ty) in zip(lam[2], args):
            c = self.t()
            self.emit(f'{CT[ty]} {c} = {v};')
            scope[p] = (ty, c)
        return self.gen(lam[3], sc + [scope])

    def op(self, n, sc, pos):
        g, a = n[2], n[3]
        if g in ('∫', 'Σ', '↻', '¿'):
            return self.lazy(n, sc, pos)
        if g == '…':                 # як значення (а не джерело циклу)
            self.step(n)
            x, tx = self.gen(a[0], sc)
            y, ty = self.gen(a[1], sc)
            if (tx, ty) != (INT, INT):
                raise Refuse('… не з цілих')
            self.bad()
            t = self.t()
            self.emit(f'List *{t} = range_list({x}, {y}, {pos});')
            self.ck()
            return t, LIST
        self.step(n)
        args = [self.gen(x, sc) for x in a]
        tys = tuple(ty for _, ty in args)
        v = [x for x, _ in args]
        t = self.t()
        if g in '＋－×‰' and tys == (INT, INT):
            # ‰ — «важкий» гліф: робота (n₁ + n₂) / 64; для 64-бітних цілих n ≤ 22, тож завжди 0 — її не пишемо
            f = {'＋': 'add_i({0}, {1})', '－': 'sub_i({0}, {1})', '×': 'mul_i({0}, {1})', '‰': f'mod_i({{0}}, {{1}}, {pos})'}[g]
            self.emit(f'i64 {t} = int_res({f.format(*v)}, "{g}", {pos});')
            self.ck()
            return t, INT
        if g == '＋' and tys == (STR, STR):
            self.bad()
            self.emit(f'Str {t} = str_cat({v[0]}, {v[1]}, {pos});')
            self.ck()
            return t, STR
        if g in '＝≠‹›≤≥' and tys == (INT, INT):   # робота (n₁ + n₂) / 64 = 0 для 64-бітних цілих
            cop = {'＝': '==', '≠': '!=', '‹': '<', '›': '>', '≤': '<=', '≥': '>='}[g]
            self.emit(f'i32 {t} = {v[0]} {cop} {v[1]};')
            return t, BOOL
        if g in '＝≠' and tys == (STR, STR):
            self.bad()
            self.emit(f'work(str_n({v[0]}) + str_n({v[1]}), {pos});')
            self.ck()
            self.emit(f'i32 {t} = {"" if g == "＝" else "!"}str_eq({v[0]}, {v[1]});')
            return t, BOOL
        if g == 'σ' and tys == (INT,):
            self.bad()
            self.emit(f'Str {t} = str_of_int({v[0]}, {pos});')
            self.ck()
            return t, STR
        if g == 'ρ' and tys in ((STR,), (LIST,)):
            ln = f'(i64){v[0]}.nch' if tys == (STR,) else f'{v[0]}->len'
            self.emit(f'i64 {t} = int_res({ln}, "ρ", {pos});')
            self.ck()
            return t, INT
        if g == '§' and tys == (LIST, INT):
            self.emit(f'i64 {t} = list_get({v[0]}, {v[1]}, {pos});')
            self.ck()
            self.emit(f'sized(int_n({t}), 1, "§", {pos});')
            self.ck()
            return t, INT
        if g == '»' and tys[0] in (INT, STR, BOOL, LIST):
            self.bad()
            self.emit(f'print_{tys[0]}({v[0]}, {pos});')
            self.ck()
            return '0', NONE
        raise Refuse(f'гліф {g} з типами {", ".join(tys) or "—"}')

    def source(self, n, sc):
        """Перший аргумент ∫ Σ: ряд … (обходимо без самого списку, облік — як у ряду) чи список. → (від, до) чи список."""
        if n[0] == 'op' and n[2] == '…':
            self.step(n)
            x, tx = self.gen(n[3][0], sc)
            y, ty = self.gen(n[3][1], sc)
            if (tx, ty) != (INT, INT):
                raise Refuse('… не з цілих')
            self.bad()
            self.emit(f'range_ok({x}, {y}, {n[1][0]}, {n[1][1]});')
            self.ck()
            return ('range', x, y)
        v, ty = self.gen(n, sc)
        if ty != LIST:
            raise Refuse('цикл не над списком цілих')
        return ('list', v)

    def loop_head(self, src):
        """Цикл над рядом чи списком; номер елемента — поза циклом (його бачить позначка помилки)."""
        i, ix = self.t(), self.t()
        self.emit(f'i64 {ix} = 0;')
        if src[0] == 'range':
            self.emit(f'for (i64 {i} = {src[1]}; {i} <= {src[2]}; {i}++) {{ {ix} = {i} - {src[1]};')
            return i, ix
        self.emit(f'for ({ix} = 0; {ix} < {src[1]}->len; {ix}++) {{ i64 {i} = {src[1]}->a[{ix}];')
        return i, ix

    def body_in(self, g):
        """Тіло циклу ∫ Σ: помилки — до позначки «g, елемент №N» (як each еталона), далі — куди йшли й до того."""
        lab = f'wrap{self.t()}'
        outer, self.fail = self.fail, lab
        return lab, outer

    def body_out(self, g, lab, outer, ix):
        self.fail = outer
        done = f'done{self.t()}'
        self.emit(f'goto {done};')
        self.emit(f'{lab}: wrap_err("{g}", {ix}); goto {outer};')
        self.emit(f'{done}:;')

    def lazy(self, n, sc, pos):
        g, a = n[2], n[3]
        self.step(n)
        if g == '¿':
            c, tc = self.gen(a[0], sc)
            if tc != BOOL:
                raise Refuse('¿ не з ●/○')
            t = self.t()
            mark = len(self.code)
            self.emit('if (' + c + ') {')
            before = [m['cost'] for m in self.meas]
            x, tx = self.gen(a[1], sc)
            ca = [m['cost'] - b for m, b in zip(self.meas, before)]
            for m, b in zip(self.meas, before):
                m['cost'] = b
            self.emit(f'R = {x};')
            self.emit('} else {')
            y, ty = self.gen(a[2], sc)
            for m, b, x1 in zip(self.meas, before, ca):
                m['cost'] = b + max(x1, m['cost'] - b)
            if tx != ty or tx == NONE:
                raise Refuse('гілки ¿ різних типів')
            self.emit(f'R = {y};')
            self.emit('}')
            self.code.insert(mark, f'{CT[tx]} {t};')
            for i in range(mark, len(self.code)):
                if self.code[i] in (f'R = {x};', f'R = {y};'):
                    self.code[i] = self.code[i].replace('R = ', f'{t} = ', 1)
            self.emit(f'sized({self.size(tx, t)}, 1, "¿", {pos});')
            self.ck()
            return t, tx
        if g == '∫':
            src = self.source(a[0], sc)
            fa = self.fn_arg(a[1], sc, 1)
            tot = self.t()
            self.emit(f'i64 {tot} = 0;')
            i, ix = self.loop_head(src)
            lab, outer = self.body_in(g)

            def build():
                r, tr = self.apply(fa, [(i, INT)], sc, n)
                if tr != INT:
                    raise Refuse('∫ не з чисел')
                self.emit(f'{tot} = add_i({tot}, {r});')   # переповнення суми — 120, а не помилка елемента
                self.ck()
            self.dual(build)
            self.emit('}')
            self.body_out(g, lab, outer, ix)
            t = self.t()
            self.emit(f'i64 {t} = int_res({tot}, "∫", {pos});')
            self.ck()
            return t, INT
        if g == 'Σ':
            src = self.source(a[0], sc)
            acc, ta = self.gen(a[1], sc)
            if ta == NONE:
                raise Refuse('Σ з ∅')
            fa = self.fn_arg(a[2], sc, 2)
            t = self.t()
            self.emit(f'{CT[ta]} {t} = {acc};')
            i, ix = self.loop_head(src)
            lab, outer = self.body_in(g)

            def build():
                r, tr = self.apply(fa, [(t, ta), (i, INT)], sc, n)
                if tr != ta:
                    raise Refuse('Σ: тип акумулятора змінюється')
                self.emit(f'{t} = {r};')
            self.dual(build)
            self.emit('}')
            self.body_out(g, lab, outer, ix)
            self.emit(f'sized({self.size(ta, t)}, 1, "Σ", {pos});')
            self.ck()
            return t, ta
        if g == '↻':
            s, ts = self.gen(a[0], sc)
            if ts == NONE:
                raise Refuse('↻ з ∅')
            fc = self.fn_arg(a[1], sc, 1)
            fs = self.fn_arg(a[2], sc, 1)
            t = self.t()
            self.emit(f'{CT[ts]} {t} = {s};')
            self.emit('for (;;) {')

            def build():
                c, tc = self.apply(fc, [(t, ts)], sc, n)
                if tc != BOOL:
                    raise Refuse('↻: умова не ●/○')
                self.emit(f'if (!{c}) break;')
                r, tr = self.apply(fs, [(t, ts)], sc, n)
                if tr != ts:
                    raise Refuse('↻: тип стану змінюється')
                self.emit(f'{t} = {r};')
            self.dual(build)
            self.emit('}')
            self.emit(f'sized({self.size(ts, t)}, 1, "↻", {pos});')
            self.ck()
            return t, ts
        raise Refuse(g)

    # ---------------------------------------------------------------- програма
    def program(self, prog):
        if prog[0] != 'block' or not prog[2] or prog[2][0][0] != 'seal':
            raise Refuse('програма без печатки на початку')
        self.code = []
        self.step(prog)
        seal = prog[2][0]
        self.step(seal)
        caps = dict(seal[3])
        if caps or getattr(seal[3], 'quotas', None):
            pass                    # печатку перевіряє господар; дозволи лише йдуть у слід
        intent = seal[2]
        # слід еталона: рядок — json.dumps з роздільниками рядків Unicode екранованими (trace_line), тіло — json.dumps як є
        lb = lambda t: ''.join(N.LINE_BREAKS.get(ch, ch) for ch in t)   # noqa: E731
        il, ib = lb(json.dumps(intent, ensure_ascii=False)), json.dumps(intent, ensure_ascii=False)
        cl, cb = lb(json.dumps(caps, ensure_ascii=False)), json.dumps(caps, ensure_ascii=False, sort_keys=True)
        self.emit(f'seal_record({c_str(il.encode())}, {c_str(ib.encode())}, {c_str(cl.encode())}, {c_str(cb.encode())});')
        for st in prog[2][1:]:
            if st[0] == 'bind':
                self.step(st)
                name, val = st[2], st[3]
                if name in self.globals:
                    raise Refuse('те саме імʼя вдруге')
                if val[0] == 'lam':
                    self.globals[name] = Fn(name, val)
                    continue
                v, ty = self.gen(val, [])
                if ty == NONE:
                    raise Refuse('← значення ∅')
                g = f'g_{len(self.globals)}'
                self.defs.append(f'static {CT[ty]} {g};')
                self.emit(f'{g} = {v};')
                self.globals[name] = (ty, g)
            else:
                self.gen(st, [])
        main = self.code
        return ('\n'.join(self.defs) + '\n\n__attribute__((export_name("ngr_run"))) i32 ngr_run(const u8 *c, i32 cn, const u8 *p, i32 pn) {\n'
                '  start_records(c, (size_t)cn);\n  if (rt_fallback) return finish();\n  ' + '\n  '.join(main) +
                '\nfail:\n  return finish();\n}\n')


def compile_file(path, out, c_out=None):
    src = pathlib.Path(path).read_text(encoding='utf-8')
    try:
        prog = N.parse(src, base=os.path.dirname(os.path.abspath(path)), path=str(path))
    except Exception as e:  # noqa: BLE001 — помилку розбору пише ядро
        raise Refuse(f'розбір: {e}')
    if N.type_errors(prog):
        raise Refuse('помилки типів до запуску — їх пише ядро')
    code = (HERE / 'рантайм.c').read_text(encoding='utf-8') + '\n// ---- програма\n' + Comp().program(prog)
    with tempfile.TemporaryDirectory() as d:
        cf = pathlib.Path(c_out) if c_out else pathlib.Path(d) / 'п.c'
        cf.write_text(code, encoding='utf-8')
        r = subprocess.run(['clang', '--target=wasm32-unknown-unknown', '-O2', '-nostdlib', '-ffreestanding', '-fno-builtin-memcpy',
                            '-Wno-incompatible-library-redeclaration', '-Wl,--no-entry', '-Wl,--import-memory', '-Wl,--export-dynamic',
                            '-Wl,-z,stack-size=1048576', '-o', str(out), str(cf)], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(f'✗ clang: {r.stderr[-2000:]}')


def main():
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    out = a[a.index('-o') + 1] if '-o' in a else os.path.splitext(a[0])[0] + '.wasm'
    c_out = a[a.index('--c') + 1] if '--c' in a else None
    try:
        compile_file(a[0], out, c_out)
    except Refuse as e:
        print(f'компілятор: цього ще не вміє — {e}; програму виконає ядро', file=sys.stderr)
        sys.exit(120)
    print(out)


if __name__ == '__main__':
    main()
