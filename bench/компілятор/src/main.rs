// Вимір: що дав би компілятор Nigredo → машинний код (а далі WASM), якщо код зберігає семантику мови:
// кроки (як в Атанора: 1 на вузол + робота/64), впевненість кожного значення, логічний розмір і межу --розмір,
// «сумарно створено», переповнення цілих (перехід на довгі — тут перевірка й відмова), канал завершення.
// Два варіанти: «динамічний» (значення в коробці, тип відомий лише під час виконання — як скомпільоване
// дерево без висновку типів) і «типізований» (типи відомі до запуску, як у §5а; кроки циклу — одним відніманням).
use std::rc::Rc;
use std::time::Instant;

#[derive(Clone)]
enum Val { Int(i64), Str(Rc<str>), List(Rc<Vec<V>>) }
#[derive(Clone)]
struct V { v: Val, c: f64, n: u64 }

fn int_n(x: i64) -> u64 { 1 + (64 - (x.unsigned_abs()).leading_zeros() as u64) / 3 }
fn vi(x: i64, c: f64) -> V { V { v: Val::Int(x), c, n: int_n(x) } }
fn vs(s: Rc<str>, c: f64) -> V { let n = s.chars().count() as u64 + 1; V { v: Val::Str(s), c, n } }

struct Rt { steps_left: i64, max_size: u64, alloc: u64, halt_c: f64 }
impl Rt {
    #[inline(always)] fn step(&mut self, k: i64) { self.steps_left -= k; if self.steps_left < 0 { panic!("кроки") } }
    #[inline(always)] fn sized(&mut self, r: V) -> V {
        if r.n > self.max_size { panic!("значення завелике") }
        self.alloc += r.n; if r.n >= 64 { self.steps_left -= (r.n / 64) as i64; }
        if self.alloc > 64 * self.max_size { panic!("сумарно створено") }
        r
    }
}
#[inline(always)] fn int(x: &V) -> i64 { match x.v { Val::Int(i) => i, _ => panic!("тип") } }
#[inline(always)] fn add(rt: &mut Rt, a: &V, b: &V) -> V { rt.step(1); let r = int(a).checked_add(int(b)).expect("довге"); rt.sized(vi(r, a.c.min(b.c))) }
#[inline(always)] fn mul(rt: &mut Rt, a: &V, b: &V) -> V { rt.step(1); let r = int(a).checked_mul(int(b)).expect("довге"); rt.sized(vi(r, a.c.min(b.c))) }
#[inline(always)] fn rem(rt: &mut Rt, a: &V, b: &V) -> V { rt.step(1); let d = int(b); if d == 0 { panic!("нуль") } rt.sized(vi(int(a).rem_euclid(d), a.c.min(b.c))) }
#[inline(always)] fn eq(rt: &mut Rt, a: &V, b: &V) -> (bool, f64) { rt.step(1); (int(a) == int(b), a.c.min(b.c)) }
#[inline(always)] fn lit(rt: &mut Rt, x: i64) -> V { rt.step(1); vi(x, 1.0) }
fn range(rt: &mut Rt, a: i64, b: i64) -> V {
    rt.step(1); let l: Vec<V> = (a..=b).map(|i| vi(i, 1.0)).collect();
    let n = 1 + l.iter().map(|x| x.n).sum::<u64>(); rt.sized(V { v: Val::List(Rc::new(l)), c: 1.0, n })
}

// --- динамічний варіант: кожен вузол — виклик рантайму, кроки — по одному
fn d_arifm(rt: &mut Rt, n: i64) -> V {   // ∫ …1 N λi ‰ × i i 7
    let l = range(rt, 1, n); let Val::List(xs) = &l.v else { panic!() };
    let mut s = vi(0, 1.0); rt.step(1);
    for i in xs.iter() { rt.step(1); let ii = mul(rt, i, i); let k = lit(rt, 7); let r = rem(rt, &ii, &k); s = vi(int(&s) + int(&r), s.c.min(r.c)); }
    rt.sized(s)
}
fn krok_f(rt: &mut Rt, a: &V, i: &V) -> V { rt.step(1); let ii = mul(rt, i, i); let t = add(rt, &ii, i); let k = lit(rt, 7); let r = rem(rt, &t, &k); add(rt, a, &r) }
fn d_funk(rt: &mut Rt, n: i64) -> V {   // Σ …1 N 0 ∘крок, крок = ＋ a ‰ ＋ × i i i 7
    let l = range(rt, 1, n); let Val::List(xs) = &l.v else { panic!() };
    let mut a = lit(rt, 0); rt.step(1);
    for i in xs.iter() { a = krok_f(rt, &a, i); }
    a
}
fn krok_u(rt: &mut Rt, a: &V, i: &V) -> V {
    rt.step(1); let k3 = lit(rt, 3); let m = rem(rt, i, &k3); let z = lit(rt, 0); let (c, cc) = eq(rt, &m, &z);
    if cc < 1.0 { rt.halt_c = rt.halt_c.min(cc) }
    if c { let ii = mul(rt, i, i); let t = add(rt, &ii, i); let k = lit(rt, 7); let r = rem(rt, &t, &k); add(rt, a, &r) } else { rt.step(1); a.clone() }
}
fn d_umova(rt: &mut Rt, n: i64) -> V {
    let l = range(rt, 1, n); let Val::List(xs) = &l.v else { panic!() };
    let mut a = lit(rt, 0); rt.step(1);
    for i in xs.iter() { a = krok_u(rt, &a, i); }
    a
}
fn d_ryadky(rt: &mut Rt, n: i64) -> V {   // Σ …1 N 0 ∘крок, крок = ＋ a ρ ＋ 「док-」 σ i
    let l = range(rt, 1, n); let Val::List(xs) = &l.v else { panic!() };
    let mut a = lit(rt, 0); rt.step(1); let pre: Rc<str> = Rc::from("док-");
    for i in xs.iter() {
        rt.step(1); rt.step(1); let s = rt.sized(vs(Rc::from(int(i).to_string()), i.c));
        rt.step(1); let p = vs(pre.clone(), 1.0); rt.step(1);
        let Val::Str(ss) = &s.v else { panic!() }; let j: Rc<str> = Rc::from(format!("{}{}", pre, ss)); let jv = rt.sized(vs(j, p.c.min(s.c)));
        rt.step(1); let Val::Str(js) = &jv.v else { panic!() }; let len = rt.sized(vi(js.chars().count() as i64, jv.c));
        a = add(rt, &a, &len);
    }
    a
}
fn d_stan(rt: &mut Rt, n: i64) -> V {   // § ↻ 【1 0】 λs ≤ §s 0 N λs 【＋ §s 0 1 ＋ §s 1 ‰ ＋ × §s 0 §s 0 §s 0 7】 1
    let mk = |rt: &mut Rt, a: V, b: V| { let n = 1 + a.n + b.n; let c = a.c.min(b.c); rt.sized(V { v: Val::List(Rc::new(vec![a, b])), c, n }) };
    let one = lit(rt, 1); let zero = lit(rt, 0); let mut s = mk(rt, one, zero);
    loop {
        rt.step(3); let Val::List(l) = &s.v else { panic!() }; let s0 = l[0].clone(); let s1 = l[1].clone();
        rt.step(1); if int(&s0) > n { break }
        rt.step(4); let a = add(rt, &s0, &vi(1, 1.0)); let ii = mul(rt, &s0, &s0); let t = add(rt, &ii, &s0); let k = lit(rt, 7); let r = rem(rt, &t, &k); let b = add(rt, &s1, &r);
        s = mk(rt, a, b);
    }
    rt.step(2); let Val::List(l) = &s.v else { panic!() }; l[1].clone()
}

// --- типізований варіант: типи відомі (§5а), значення — i64 + впевненість, кроки циклу — одним відніманням на оберт,
// розмір/межі — ті самі перевірки, але без коробок; список … не будується (його логічний розмір рахується формулою)
fn range_n(rt: &mut Rt, a: i64, b: i64) { rt.step(1); let mut n = 1u64; for i in a..=b { n += int_n(i) } if n > rt.max_size { panic!("значення завелике") } rt.alloc += n; rt.steps_left -= (n / 64) as i64; }
#[inline(always)] fn sz(rt: &mut Rt, x: i64) -> i64 { let n = int_n(x); rt.alloc += n; if rt.alloc > 64 * rt.max_size { panic!("сумарно") } x }
fn t_arifm(rt: &mut Rt, n: i64) -> (i64, f64) { range_n(rt, 1, n); rt.step(1); let (mut s, c) = (0i64, 1.0f64);
    for i in 1..=n { rt.step(5); let ii = sz(rt, i.checked_mul(i).expect("довге")); let r = sz(rt, ii.rem_euclid(7)); s = s.checked_add(r).expect("довге"); } (sz(rt, s), c) }
fn t_funk(rt: &mut Rt, n: i64) -> (i64, f64) { range_n(rt, 1, n); rt.step(2); let mut a = 0i64; let c = 1.0f64;
    for i in 1..=n { rt.step(9); let ii = sz(rt, i.checked_mul(i).expect("д")); let t = sz(rt, ii.checked_add(i).expect("д")); let r = sz(rt, t.rem_euclid(7)); a = sz(rt, a.checked_add(r).expect("д")); } (a, c) }
fn t_umova(rt: &mut Rt, n: i64) -> (i64, f64) { range_n(rt, 1, n); rt.step(2); let mut a = 0i64; let c = 1.0f64;
    for i in 1..=n { rt.step(6); let m = sz(rt, i.rem_euclid(3)); if m == 0 { rt.step(9); let ii = sz(rt, i.checked_mul(i).expect("д")); let t = sz(rt, ii.checked_add(i).expect("д")); let r = sz(rt, t.rem_euclid(7)); a = sz(rt, a.checked_add(r).expect("д")); } else { rt.step(1) } } (a, c) }
fn t_ryadky(rt: &mut Rt, n: i64) -> (i64, f64) { range_n(rt, 1, n); rt.step(2); let mut a = 0i64; let mut buf = String::new();
    for i in 1..=n { rt.step(7); buf.clear(); use std::fmt::Write; write!(buf, "док-{}", i).unwrap(); let len = buf.chars().count() as i64; rt.alloc += (len as u64 + 1) * 2 - 4; a = sz(rt, a + len); } (a, 1.0) }
fn t_stan(rt: &mut Rt, n: i64) -> (i64, f64) { rt.step(3); let (mut s0, mut s1) = (1i64, 0i64);
    loop { rt.step(4); if s0 > n { break } rt.step(24); let a = sz(rt, s0 + 1); let ii = sz(rt, s0.checked_mul(s0).expect("д")); let t = sz(rt, ii + s0); let r = sz(rt, t.rem_euclid(7)); let b = sz(rt, s1 + r); rt.alloc += 1 + int_n(a) + int_n(b); s0 = a; s1 = b; }
    rt.step(2); (s1, 1.0) }

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let task = a[1].as_str(); let n: i64 = a[2].parse().unwrap(); let typed = a.get(3).map(|s| s == "т").unwrap_or(false);
    let start: i64 = 1_000_000_000_000;
    let mut rt = Rt { steps_left: start, max_size: 1_000_000_000, alloc: 0, halt_c: 1.0 };
    let t0 = Instant::now();
    let out = if typed {
        let (v, _c) = match task { "арифм" => t_arifm(&mut rt, n), "функція" => t_funk(&mut rt, n), "умова" => t_umova(&mut rt, n), "рядки" => t_ryadky(&mut rt, n), "стан" => t_stan(&mut rt, n), _ => panic!() };
        v.to_string()
    } else {
        let v = match task { "арифм" => d_arifm(&mut rt, n), "функція" => d_funk(&mut rt, n), "умова" => d_umova(&mut rt, n), "рядки" => d_ryadky(&mut rt, n), "стан" => d_stan(&mut rt, n), _ => panic!() };
        int(&v).to_string()
    };
    let dt = t0.elapsed().as_secs_f64();
    println!("{} {} {:.4} {}", out, start - rt.steps_left, dt, rt.halt_c);
}
