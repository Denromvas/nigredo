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

/// _url_ok: права на адресу (без дії) → рядок адреси.
pub fn url_ok(it: &mut Interp, tool: &'static str, url: &V, pos: Pos) -> R<String> {
    if let Val::Str(s) = &url.v {
        if let Some(bad) = s.s.chars().find(|&c| uni::invisible(c)) {
            return ngr(format!("{}: в адресі невидимий чи керівний символ U+{:04X} — приберіть його чи закодуйте (%0D, %0A, %09…)", tool, bad as u32), pos);
        }
    }
    let allowed = caps_of(it, tool);
    let ok = match &url.v {
        Val::Str(s) => match split(&s.s) {
            Ok(p) => {
                (p.scheme == "http" || p.scheme == "https")
                    && !p.netloc.contains('@')
                    && ((p.host.as_ref().map_or(false, |h| allowed.contains(h)) && matches!(p.port, None | Some(80) | Some(443)))
                        || allowed.contains(&host_port(&p.host, p.port)))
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
            format!("{}: «{}» поза дозволеним ({}; інший порт, ніж 80/443, треба дозволити явно як хост:порт; без логіна в адресі)", tool, u, allowed.join(", ")),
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

/// Чи підпадає адреса під обмеження квоти (тип «хост»): хост чи хост:порт. Шаблонів тут немає — їх Атанор віддає еталону.
pub fn quota_host(scope: &str, url: &str) -> bool {
    match split(url) {
        Ok(p) => p.host.as_deref() == Some(scope) || host_port(&p.host, p.port) == scope,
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
