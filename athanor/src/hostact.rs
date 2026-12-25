//! Мережа й процеси в Альбедо (М2в, spec/пропозиції/альбедо.md): права й тексти — тут, як в еталона (_url_ok, _cmd_ok,
//! _http, t_proc); саму дію робить господар (albedo/дії.mjs) і перевіряє права вдруге — межа в ньому, а не тут.
//! Нативний Атанор цього файла не має: мережу й процеси він віддає еталону.
use crate::interp::{ngr, Interp, R};
use crate::json::J;
use crate::lexer::Pos;
use crate::uni;
use crate::value::*;

/// urllib.parse.urlsplit — лише те, що потрібне правам: схема, netloc, hostname (малими), port. Err — там, де urlsplit
/// дає ValueError; не-ASCII у netloc — теж Err (еталон розбирав би NFKC; тут суворіше: такий хост — «заборонено»).
pub struct Url {
    pub scheme: String,
    pub netloc: String,
    pub host: Option<String>,
    pub port: Option<u32>,
}

const C0_OR_SPACE: &[char] = &[
    '\u{0}', '\u{1}', '\u{2}', '\u{3}', '\u{4}', '\u{5}', '\u{6}', '\u{7}', '\u{8}', '\u{9}', '\u{a}', '\u{b}', '\u{c}', '\u{d}', '\u{e}', '\u{f}',
    '\u{10}', '\u{11}', '\u{12}', '\u{13}', '\u{14}', '\u{15}', '\u{16}', '\u{17}', '\u{18}', '\u{19}', '\u{1a}', '\u{1b}', '\u{1c}', '\u{1d}',
    '\u{1e}', '\u{1f}', ' ',
];

pub fn split(u: &str) -> Result<Url, ()> {
    let u: String = u.trim_start_matches(C0_OR_SPACE).chars().filter(|c| !matches!(c, '\t' | '\r' | '\n')).collect();
    let mut rest = u.as_str();
    let mut scheme = String::new();
    if let Some(i) = rest.find(':') {
        let s = &rest[..i];
        if i > 0
            && s.chars().next().map_or(false, |c| c.is_ascii_alphabetic())
            && s.chars().all(|c| c.is_ascii_alphanumeric() || matches!(c, '+' | '-' | '.'))
        {
            scheme = s.to_ascii_lowercase();
            rest = &rest[i + 1..];
        }
    }
    let mut netloc = String::new();
    if let Some(r) = rest.strip_prefix("//") {
        let end = r.find(['/', '?', '#']).unwrap_or(r.len());
        netloc = r[..end].to_string();
        if netloc.contains('[') != netloc.contains(']') {
            return Err(()); // Invalid IPv6 URL
        }
        if !netloc.is_ascii() {
            return Err(());
        }
    }
    let hostinfo = netloc.rsplit_once('@').map_or(netloc.as_str(), |(_, h)| h);
    let (hostname, port) = match hostinfo.split_once('[') {
        Some((_, br)) => {
            let (h, after) = br.split_once(']').unwrap_or((br, ""));
            if h.parse::<std::net::Ipv6Addr>().is_err() {
                return Err(()); // urlsplit перевіряє адресу в дужках
            }
            (h.to_string(), after.split_once(':').map_or("", |(_, p)| p).to_string())
        }
        None => match hostinfo.split_once(':') {
            Some((h, p)) => (h.to_string(), p.to_string()),
            None => (hostinfo.to_string(), String::new()),
        },
    };
    let port = if port.is_empty() {
        None
    } else if port.bytes().all(|b| b.is_ascii_digit()) && port.len() <= 9 {
        let n: u32 = port.parse().map_err(|_| ())?;
        if n > 65535 {
            return Err(());
        }
        Some(n)
    } else {
        return Err(());
    };
    let host = if hostname.is_empty() { None } else { Some(hostname.to_lowercase()) };
    Ok(Url { scheme, netloc, host, port })
}

/// f'{host}:{port}' як у Python (None — «None»).
fn host_port(host: &Option<String>, port: Option<u32>) -> String {
    format!("{}:{}", host.as_deref().unwrap_or("None"), port.map_or("None".to_string(), |p| p.to_string()))
}

/// str() значення Python для адреси, що не рядок (лише прості; решта — show).
fn py_str(v: &V) -> String {
    match &v.v {
        Val::Str(s) => s.s.to_string(),
        Val::None => "None".into(),
        Val::Bool(b) => if *b { "True" } else { "False" }.into(),
        Val::Int(i) => i.to_string(),
        _ => show(v, true).unwrap_or_default(),
    }
}

fn caps_of(it: &Interp, tool: &str) -> Vec<String> {
    it.caps.get(tool).cloned().unwrap_or_default()
}

// ---------------------------------------------------------------- шаблони хостів (1.5): як host_pattern, host_in_pattern,
// _canon_host, _host_allowed, owner_host_names еталона. Діють, лише коли власник увімкнув «шаблони_хостів».

thread_local! {
    /// (вимикач власника, хости, які власник назвав сам: «інструмент:обмеження»)
    static OWNER: std::cell::RefCell<(bool, Vec<String>)> = std::cell::RefCell::new((false, Vec::new()));
}

/// Від господаря: вимикач «шаблони_хостів» і дозволи власника (канонічні записи).
pub fn set_owner(patterns: bool, allowed: &[&str]) {
    let mut names = Vec::new();
    for a in allowed {
        if let Ok((base, _)) = crate::parser::split_quota(&crate::parser::canon_perm(a)) {
            let (t, _, sc) = crate::parser::partition(&base, ':');
            let (t, sc) = (t.trim_matches(crate::parser::py_ws), sc.trim_matches(crate::parser::py_ws));
            if matches!(t, "мережа.взяти" | "мережа.послати") && !sc.is_empty() && host_pattern(sc).is_none() {
                names.push(format!("{}:{}", t, sc));
            }
        }
    }
    OWNER.with(|o| *o.borrow_mut() = (patterns, names));
}

fn patterns_on() -> bool {
    OWNER.with(|o| o.borrow().0)
}

/// «*» чи «*.суфікс», за бажанням «:порт» (1…65535 без нулів попереду) → (суфікс малими з крапкою чи "", порт).
pub fn host_pattern(scope: &str) -> Option<(String, Option<u32>)> {
    let rest = scope.strip_prefix('*')?;
    let cs: Vec<char> = rest.chars().collect();
    let (mut i, mut suffix) = (0, String::new());
    while i < cs.len() && cs[i] == '.' {
        let mut j = i + 1;
        while j < cs.len() && !crate::parser::py_ws(cs[j]) && !".:*/@%[]".contains(cs[j]) {
            j += 1;
        }
        if j == i + 1 {
            return None;
        }
        suffix.extend(&cs[i..j]);
        i = j;
    }
    let mut port = None;
    if i < cs.len() && cs[i] == ':' {
        let d: String = cs[i + 1..].iter().collect();
        if d.is_empty() || d.len() > 5 || d.starts_with('0') || !d.bytes().all(|b| b.is_ascii_digit()) {
            return None;
        }
        let n: u32 = d.parse().ok()?;
        if n > 65535 {
            return None;
        }
        port = Some(n);
        i = cs.len();
    }
    if i != cs.len() {
        return None;
    }
    Some((suffix.to_lowercase(), port))
}

pub fn host_in_pattern(pat: &(String, Option<u32>), host: Option<&str>, port: Option<u32>) -> bool {
    let Some(h) = host else { return false };
    !h.is_empty()
        && (pat.0.is_empty() || (h.ends_with(&pat.0) && h.len() > pat.0.len()))
        && match pat.1 {
            None => matches!(port, None | Some(80) | Some(443)),
            Some(p) => port == Some(p),
        }
}

/// IPv6 так, як його пише str() Python 3.13: найдовший ряд нулів (від двох) — «::», IPv4 у ::ffff: — крапками.
fn v6_text(a: &std::net::Ipv6Addr) -> String {
    let p = a.segments();
    if p[..5].iter().all(|&x| x == 0) && p[5] == 0xffff {
        return format!("::ffff:{}.{}.{}.{}", p[6] >> 8, p[6] & 255, p[7] >> 8, p[7] & 255);
    }
    let (mut best, mut len, mut i) = (0usize, 0usize, 0usize);
    while i < 8 {
        if p[i] != 0 {
            i += 1;
            continue;
        }
        let mut j = i;
        while j < 8 && p[j] == 0 {
            j += 1;
        }
        if j - i > len {
            best = i;
            len = j - i;
        }
        i = j;
    }
    let hx: Vec<String> = p.iter().map(|x| format!("{:x}", x)).collect();
    if len > 1 {
        format!("{}::{}", hx[..best].join(":"), hx[best + len..].join(":"))
    } else {
        hx.join(":")
    }
}

/// inet_aton: 1–4 частини, десяткові, вісімкові (0…) чи шістнадцяткові (0x…), у межах.
fn inet_aton(s: &str) -> bool {
    let parts: Vec<&str> = s.split('.').collect();
    if parts.len() > 4 {
        return false;
    }
    let mut v = Vec::new();
    for x in &parts {
        let n = if let Some(h) = x.strip_prefix("0x").or_else(|| x.strip_prefix("0X")) {
            if h.is_empty() || !h.bytes().all(|b| b.is_ascii_hexdigit()) || h.len() > 16 {
                return false;
            }
            u64::from_str_radix(h, 16).ok()
        } else if x.starts_with('0') {
            if !x.bytes().all(|b| (b'0'..=b'7').contains(&b)) || x.len() > 22 {
                return false;
            }
            u64::from_str_radix(x, 8).ok()
        } else {
            if x.is_empty() || !x.bytes().all(|b| b.is_ascii_digit()) || x.len() > 20 {
                return false;
            }
            x.parse::<u64>().ok()
        };
        let Some(n) = n else { return false };
        v.push(n);
    }
    let last = v.pop().unwrap_or(0);
    v.iter().all(|&x| x <= 255) && last < 256u64.pow(4 - v.len() as u32)
}

fn name_like(h: &str) -> bool {
    h.split('.').all(|l| {
        let b = l.as_bytes();
        !b.is_empty() && b.len() <= 63
            && b.iter().all(|c| c.is_ascii_lowercase() || c.is_ascii_digit() || *c == b'-')
            && b[0] != b'-' && b[b.len() - 1] != b'-'
    })
}

/// Хост під шаблоном — лише одним записом, який однаково бачать перевірка, квота й зʼєднання (суд 18).
pub fn canon_host(host: Option<&str>) -> bool {
    let Some(h) = host else { return false };
    if h.is_empty() || h.contains('%') {
        return false;
    }
    if h.contains(':') {
        return h.parse::<std::net::Ipv6Addr>().map_or(false, |a| v6_text(&a) == h);
    }
    if h.bytes().all(|b| b.is_ascii_digit() || b == b'.') {
        return h.parse::<std::net::Ipv4Addr>().map_or(false, |a| a.to_string() == h);
    }
    !inet_aton(h) && name_like(h)
}

/// Хост назвав сам власник (а не шаблон) — для цього інструмента.
fn owner_named(tool: &str, host: &Option<String>, port: Option<u32>) -> bool {
    OWNER.with(|o| {
        let names = &o.borrow().1;
        let hp = format!("{}:{}", tool, host_port(host, port));
        names.contains(&hp) || (host.is_some() && matches!(port, None | Some(80) | Some(443)) && names.contains(&format!("{}:{}", tool, host.as_deref().unwrap_or(""))))
    })
}

/// _host_allowed: 1 — хост названо, 2 — лише шаблоном, 0 — нічим.
fn host_allowed(allowed: &[String], host: &Option<String>, port: Option<u32>) -> u8 {
    if (host.as_ref().map_or(false, |h| allowed.contains(h)) && matches!(port, None | Some(80) | Some(443))) || allowed.contains(&host_port(host, port)) {
        return 1;
    }
    if patterns_on() && allowed.iter().any(|s| host_pattern(s).map_or(false, |p| host_in_pattern(&p, host.as_deref(), port))) {
        return 2;
    }
    0
}

/// _url_ok: права на адресу (без дії) → рядок адреси.
pub fn url_ok(it: &mut Interp, tool: &'static str, url: &V, pos: Pos) -> R<String> {
    if let Val::Str(s) = &url.v {
        if let Some(bad) = s.s.chars().find(|&c| uni::invisible(c)) {
            return ngr(format!("{}: в адресі невидимий чи керівний символ U+{:04X} — приберіть його чи закодуйте (%0D, %0A, %09…)", tool, bad as u32), pos);
        }
    }
    let allowed = caps_of(it, tool);
    let pats = patterns_on();
    let ok = match &url.v {
        Val::Str(s) => match split(&s.s) {
            Ok(p) => {
                let by = host_allowed(&allowed, &p.host, p.port);
                (p.scheme == "http" || p.scheme == "https")
                    && !p.netloc.contains('@')
                    && by != 0
                    // суд 18: коли діють шаблони, хост під шаблоном (чи не названий власником) — лише одним записом
                    && !(pats && (by == 2 || !owner_named(tool, &p.host, p.port)) && !canon_host(p.host.as_deref()))
            }
            Err(()) => false,
        },
        _ => false,
    };
    let u = py_str(url);
    if !ok {
        let agent = it.agent.clone();
        it.deny(vec![
            ("агент".into(), J::Str(agent)),
            ("назва".into(), J::s(tool)),
            ("адреса".into(), J::Str(uni::safe(&u))),
            ("причина".into(), J::s("хост, порт чи адреса поза печаткою")),
        ])?;
        return ngr(
            format!(
                "{}: «{}» поза дозволеним ({}; інший порт, ніж 80/443, треба дозволити явно як хост:порт; без логіна в адресі{})",
                tool,
                u,
                allowed.join(", "),
                if pats {
                    "; хост під шаблоном — лише одним записом: малі латинські літери, цифри, дефіси (IDNA — xn--), без «%» і крапки наприкінці; IPv4 — чотири десяткові числа"
                } else {
                    ""
                }
            ),
            pos,
        );
    }
    Ok(u)
}

/// _cmd_ok: права на команду (без дії) → argv.
pub fn cmd_ok(it: &mut Interp, argv: &V, pos: Pos) -> R<Vec<String>> {
    let args: Option<Vec<String>> = match &argv.v {
        Val::List(l) if l.len() > 0 => l.iter().map(|x| if let Val::Str(s) = &x.v { Some(s.s.to_string()) } else { None }).collect(),
        _ => None,
    };
    let Some(args) = args else {
        return ngr("процес: команда — непорожній список рядків 【「git」 「status」】 (без оболонки)", pos);
    };
    if args.iter().any(|a| a.contains('\0')) {
        return ngr("процес: нульовий символ в аргументі", pos);
    }
    let allowed = caps_of(it, "процес");
    let fits = allowed.iter().any(|g| {
        let w: Vec<&str> = g.split(' ').collect();
        args.len() >= w.len() && args[..w.len()].iter().zip(&w).all(|(a, b)| a == b)
    });
    if !fits {
        let agent = it.agent.clone();
        it.deny(vec![
            ("агент".into(), J::Str(agent)),
            ("назва".into(), J::s("процес")),
            ("аргументи".into(), J::Arr(args.iter().map(|a| J::Str(uni::safe(a))).collect())),
            ("причина".into(), J::s("команди немає в печатці")),
        ])?;
        return ngr(format!("процес: «{}» поза дозволеним ({}; дозвіл — початок команди за словами)", uni::safe(&args.join(" ")), allowed.join(", ")), pos);
    }
    Ok(args)
}

/// Чи підпадає адреса під обмеження квоти (тип «хост»): хост чи хост:порт; квота на шаблон — усі його хости разом (1.5).
pub fn quota_host(scope: &str, url: &str) -> bool {
    match split(url) {
        Ok(p) => {
            p.host.as_deref() == Some(scope)
                || host_port(&p.host, p.port) == scope
                || (patterns_on() && host_pattern(scope).map_or(false, |pat| host_in_pattern(&pat, p.host.as_deref(), p.port)))
        }
        Err(()) => false,
    }
}

pub fn quota_cmd(scope: &str, argv: &V) -> bool {
    let Val::List(l) = &argv.v else { return false };
    let w: Vec<&str> = scope.split(' ').collect();
    let a: Vec<Option<&str>> = l.iter().take(w.len()).map(|x| if let Val::Str(s) = &x.v { Some(&*s.s) } else { None }).collect();
    a.len() == w.len() && a.iter().zip(&w).all(|(x, y)| *x == Some(*y))
}

/// Python str.strip() (пробіли за str.isspace) і останні n символів.
fn tail_stripped(s: &str, n: usize) -> String {
    let t = s.trim_matches(crate::parser::py_ws);
    let k = t.chars().count();
    t.chars().skip(k.saturating_sub(n)).collect()
}

// ---------------------------------------------------------------- дія: лише через господаря

#[link(wasm_import_module = "ngr")]
extern "C" {
    /// op: 1 — GET, 2 — POST тексту, 3 — POST JSON; s — обмеження цього агента (через \0): господар звужує ними свої.
    /// → довжина відповіді (її забирає fs_take): перший байт — вид, далі дані.
    fn net(op: i32, u: *const u8, un: usize, b: *const u8, bn: usize, s: *const u8, sn: usize) -> i64;
    /// a — argv через \0; → як net.
    fn proc(a: *const u8, an: usize, s: *const u8, sn: usize) -> i64;
    fn fs_take(dst: *mut u8);
}

fn take(n: i64) -> Vec<u8> {
    let mut v = vec![0u8; n.max(0) as usize];
    if n > 0 {
        unsafe { fs_take(v.as_mut_ptr()) };
    }
    v
}

const NET_CAP: &str = "1 000 000";

pub fn http(it: &mut Interp, tool: &'static str, url: &V, body: Option<&V>, pos: Pos) -> R<V> {
    let u = url_ok(it, tool, url, pos)?;
    let (op, data) = match body {
        None => (1, String::new()),
        Some(b) => match &b.v {
            Val::Str(s) => (2, s.s.to_string()),
            Val::List(_) | Val::Dict(_) => match to_json(b) {
                Ok(t) => (3, t),
                Err(_) => return ngr(format!("{}: функцію не записати в JSON", tool), pos),
            },
            _ => return ngr(format!("{}: тіло — рядок, список чи словник, а не {}", tool, kind(b)), pos),
        },
    };
    let scopes = caps_of(it, tool).join("\0");
    let n = unsafe { net(op, u.as_ptr(), u.len(), data.as_ptr(), data.len(), scopes.as_ptr(), scopes.len()) };
    let r = take(n);
    let (k, rest) = r.split_first().map_or((255, &[][..]), |(k, r)| (*k, r));
    let txt = || String::from_utf8_lossy(rest).into_owned();
    match k {
        0 => {
            let Ok(text) = String::from_utf8(rest.to_vec()) else {
                return ngr(format!("{}: відповідь не UTF-8: {}", tool, u), pos);
            };
            if text.chars().count() as u64 > it.max_size {
                return ngr(format!("{}: відповідь понад {} символів (--розмір) — частину не читаю мовчки: {}", tool, it.max_size, u), pos);
            }
            Ok(V::str(text))
        }
        2 => ngr(format!("{}: {}", tool, txt()), pos),
        3 => ngr(
            format!("{}: запит довший за 30 с — зупинено{}: {}", tool, if body.is_some() { " (тіло могло вже дійти до сервера)" } else { "" }, u),
            pos,
        ),
        4 => ngr(format!("{}: відповідь понад {} байтів — частину не читаю мовчки: {}", tool, NET_CAP, u), pos),
        5 => ngr(format!("{}: відповідь обірвано — бракує {} байтів до Content-Length, неповну не віддаю мовчки: {}", tool, txt(), u), pos),
        6 => ngr(format!("{}: переадресацію на «{}» заборонено — дозвольте й візьміть ту адресу явно", tool, txt()), pos),
        // 7 — хост під шаблоном (1.5): господар не знайшов загальнодоступної адреси, запиту не було. Відмова за правами: «заборонено», квота не списана
        7 => {
            let ip = txt();
            let agent = it.agent.clone();
            let why = if ip.is_empty() {
                "хост дозволено лише шаблоном, а його імені тут не розвʼязати — адреси не перевірити".to_string()
            } else {
                format!("хост дозволено лише шаблоном, а він веде на адресу {} — цього компʼютера чи внутрішньої мережі", uni::safe(&ip))
            };
            it.deny(vec![
                ("агент".into(), J::Str(agent)),
                ("назва".into(), J::s(tool)),
                ("адреса".into(), J::Str(uni::safe(&u))),
                ("причина".into(), J::Str(why)),
            ])?;
            if ip.is_empty() {
                ngr(format!("{}: «{}» — хост дозволено лише шаблоном (у печатці чи в дозволах власника), а його імені тут не розвʼязати: шаблон відкриває лише перевірені загальнодоступні адреси — такий хост мають назвати і печатка, і власник", tool, u), pos)
            } else {
                ngr(format!("{}: «{}» — хост дозволено лише шаблоном (у печатці чи в дозволах власника), а він веде на адресу цього компʼютера чи внутрішньої мережі; шаблон таких адрес не відкриває — такий хост мають назвати і печатка, і власник", tool, u), pos)
            }
        }
        // 1 — відмовив господар (чесне ядро сюди не доходить: воно перевірило те саме вище)
        _ => ngr(format!("{}: господар відмовив: {}", tool, txt()), pos),
    }
}

pub fn process(it: &mut Interp, argv: &V, pos: Pos) -> R<V> {
    let args = cmd_ok(it, argv, pos)?;
    let a = args.join("\0");
    let scopes = caps_of(it, "процес").join("\0");
    let n = unsafe { proc(a.as_ptr(), a.len(), scopes.as_ptr(), scopes.len()) };
    let r = take(n);
    let (k, rest) = r.split_first().map_or((255, &[][..]), |(k, r)| (*k, r));
    let txt = || String::from_utf8_lossy(rest).into_owned();
    let a0 = uni::safe(&args[0]);
    match k {
        0 => Ok(V::str(String::from_utf8_lossy(rest).into_owned())),
        2 => ngr(format!("процес: команди «{}» немає (шукаю лише в абсолютних теках PATH)", a0), pos),
        3 => ngr(format!("процес: «{}» чи його ціль лежить у теці, куди програмі дозволено писати", uni::safe(&txt())), pos),
        4 => ngr(format!("процес: {}", txt()), pos),
        5 => ngr(format!("процес: «{}» довший за 60 с — зупинено", a0), pos),
        6 => ngr("процес: вивід понад 1 МБ — зупинено", pos),
        7 => {
            let t = txt();
            let (code, err) = t.split_once('\0').unwrap_or((&t, ""));
            let tail = tail_stripped(err, 500);
            ngr(
                format!("процес: «{}» завершився з кодом {}{}", a0, code, if tail.is_empty() { String::new() } else { format!(": {}", uni::safe(&tail)) }),
                pos,
            )
        }
        _ => ngr(format!("процес: господар відмовив: {}", txt()), pos),
    }
}
