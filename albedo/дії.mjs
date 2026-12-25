// Альбедо, М2в: мережа й процеси для господаря. Права тут — другий раз і незалежно від ядра: що б не попросив модуль,
// запит іде лише на хост із печатки (порти 80/443 чи явний хост:порт), а команда — лише та, чий початок за словами дозволено.
// Самі дії асинхронні й ідуть у головному потоці господаря; модуль у своєму потоці чекає відповіді (хост.мjs, міст).
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import https from 'node:https';
import { spawn } from 'node:child_process';
import dns from 'node:dns';

export const NET_CAP = 1_000_000, NET_TIME = 30_000, PROC_CAP = 1_000_000, PROC_TIME = 60_000;

// urllib.parse.urlsplit — лише схема, netloc, хост (малими) і порт; null — там, де urlsplit дає ValueError. Не-ASCII у netloc — теж
// null: еталон розбирав би NFKC, а господар такого хоста не відкриває зовсім (суворіше за еталон, а не ширше).
export function splitUrl(raw) {
  if (typeof raw !== 'string') return null;
  // eslint-disable-next-line no-control-regex
  const u = raw.replace(/^[\u0000-\u0020]+/, '').replace(/[\t\r\n]/g, '');
  let rest = u, scheme = '';
  const i = rest.indexOf(':');
  if (i > 0 && /^[A-Za-z][A-Za-z0-9+.-]*$/.test(rest.slice(0, i))) { scheme = rest.slice(0, i).toLowerCase(); rest = rest.slice(i + 1); }
  let netloc = '', tail = rest;
  if (rest.startsWith('//')) {
    const r = rest.slice(2), m = r.search(/[/?#]/), end = m < 0 ? r.length : m;
    netloc = r.slice(0, end); tail = r.slice(end);
    if (netloc.includes('[') !== netloc.includes(']')) return null;
    if (!/^[\x00-\x7F]*$/.test(netloc)) return null;
  }
  const hostinfo = netloc.includes('@') ? netloc.slice(netloc.lastIndexOf('@') + 1) : netloc;
  let host, port;
  const ob = hostinfo.indexOf('[');
  if (ob >= 0) {
    const br = hostinfo.slice(ob + 1), cb = br.indexOf(']');
    host = cb < 0 ? br : br.slice(0, cb);
    if (!isIPv6(host)) return null;
    const after = cb < 0 ? '' : br.slice(cb + 1), c = after.indexOf(':');
    port = c < 0 ? '' : after.slice(c + 1);
  } else {
    const c = hostinfo.indexOf(':');
    host = c < 0 ? hostinfo : hostinfo.slice(0, c);
    port = c < 0 ? '' : hostinfo.slice(c + 1);
  }
  let p = null;
  if (port !== '') {
    if (!/^[0-9]{1,9}$/.test(port)) return null;
    p = Number(port);
    if (p > 65535) return null;
  }
  // шлях, запит і фрагмент — як у urlsplit (фрагмент Request відкидає)
  const h = tail.indexOf('#'), noFrag = h < 0 ? tail : tail.slice(0, h);
  const q = noFrag.indexOf('?');
  return { scheme, netloc, host: host === '' ? null : host.toLowerCase(), port: p, path: q < 0 ? noFrag : noFrag.slice(0, q), query: q < 0 ? '' : noFrag.slice(q + 1) };
}

function isIPv6(s) {
  if (!/^[0-9A-Fa-f:.]+$/.test(s)) return false;
  try { return new URL(`http://[${s}]/`).hostname.length > 0; } catch { return false; }
}

// f'{host}:{port}' Python (None — «None»)
const hostPort = (u) => `${u.host ?? 'None'}:${u.port ?? 'None'}`;

// ---- шаблони хостів (1.5, spec/пропозиції/шаблони_хостів.md): ті самі правила, що host_pattern, host_in_pattern,
// host_scope_within, _canon_host і _ip_public еталона. Шаблон діє, лише коли власник увімкнув «шаблони_хостів»: без цього
// «*» — назва хоста, якого не буває.
// \s Python (str.isspace) — для «.суфікса» шаблону
const PY_WS = /[\t\n\v\f\r\x1c-\x1f \x85\xa0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]/u;
export function hostPattern(scope) {
  if (typeof scope !== 'string' || !scope.startsWith('*')) return null;
  let i = 1, suffix = '';
  while (scope[i] === '.') {
    let j = i + 1;
    for (const ch of scope.slice(j)) { if (PY_WS.test(ch) || '.:*/@%[]'.includes(ch)) break; j += ch.length; }
    if (j === i + 1) return null;
    suffix += scope.slice(i, j); i = j;
  }
  let port = null;
  if (scope[i] === ':') {
    const m = /^[1-9][0-9]{0,4}$/.exec(scope.slice(i + 1));
    if (!m || Number(m[0]) > 65535) return null;
    port = Number(m[0]); i = scope.length;
  }
  return i === scope.length ? [suffix.toLowerCase(), port] : null;
}
export const hostInPattern = ([suffix, pport], host, port) => typeof host === 'string' && host !== ''
  && (!suffix || (host.endsWith(suffix) && host.length > suffix.length))
  && (pport === null ? port === null || port === 80 || port === 443 : port === pport);
// обмеження s (хост, хост:порт чи шаблон) — у межах шаблону g власника
export function hostScopeWithin(s, g) {
  const pg = hostPattern(g);
  if (pg === null) return false;
  const ps = hostPattern(s);
  if (ps !== null) return (ps[1] === pg[1] || (pg[1] === null && (ps[1] === 80 || ps[1] === 443))) && (!pg[0] || ps[0] === pg[0] || ps[0].endsWith(pg[0]));
  let host = s, port = null;
  const c = s.lastIndexOf(':');
  if (c >= 0 && /^[0-9]{1,5}$/.test(s.slice(c + 1)) && !s.slice(0, c).includes(':')) { host = s.slice(0, c); port = Number(s.slice(c + 1)); }
  if (host.includes(':') || !host) return false;
  return hostInPattern(pg, host.toLowerCase(), port);
}
// IPv6 → 8 чисел (null — не адреса); запис, як його дає str() Python 3.13: стиснення найдовшого ряду нулів, IPv4 у ::ffff: — крапками
function v6parts(s) {
  if (!/^[0-9A-Fa-f:.]+$/.test(s)) return null;
  let h;
  try { h = new URL(`http://[${s}]/`).hostname.slice(1, -1); } catch { return null; }
  const [a, b] = h.includes('::') ? h.split('::') : [h, null];
  const head = a ? a.split(':') : [], tail = b === null ? [] : (b ? b.split(':') : []);
  const all = b === null ? head : [...head, ...Array(8 - head.length - tail.length).fill('0'), ...tail];
  return all.length === 8 ? all.map((x) => parseInt(x, 16)) : null;
}
function v6text(p) {
  if (p.slice(0, 5).every((x) => x === 0) && p[5] === 0xffff) return `::ffff:${p[6] >> 8}.${p[6] & 255}.${p[7] >> 8}.${p[7] & 255}`;
  let best = -1, len = 0;
  for (let i = 0; i < 8;) { if (p[i] !== 0) { i++; continue; } let j = i; while (j < 8 && p[j] === 0) j++; if (j - i > len) { best = i; len = j - i; } i = j; }
  const hx = p.map((x) => x.toString(16));
  return len > 1 ? `${hx.slice(0, best).join(':')}::${hx.slice(best + len).join(':')}` : hx.join(':');
}
const V4_DEC = /^(25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])(\.(25[0-5]|2[0-4][0-9]|1[0-9][0-9]|[1-9]?[0-9])){3}$/;
// inet_aton: 1–4 частини, кожна десяткова, вісімкова (0…) чи шістнадцяткова (0x…)
function inetAton(s) {
  const parts = s.split('.');
  if (parts.length > 4 || parts.some((x) => !/^(0[xX][0-9A-Fa-f]+|0[0-7]*|[1-9][0-9]*)$/.test(x))) return false;
  const v = parts.map((x) => (/^0[xX]/.test(x) ? parseInt(x.slice(2), 16) : x.startsWith('0') ? parseInt(x || '0', 8) || 0 : Number(x)));
  const last = v.pop();
  return v.every((x) => x <= 255) && last < 256 ** (4 - v.length);
}
// хост під шаблоном — лише одним записом, який однаково бачать перевірка, квота й зʼєднання
export function canonHost(host) {
  if (typeof host !== 'string' || !host || host.includes('%')) return false;
  if (host.includes(':')) { const p = v6parts(host); return p !== null && v6text(p) === host; }
  if (/^[0-9.]+$/.test(host)) return V4_DEC.test(host);
  if (inetAton(host)) return false;
  return /^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(host);
}
// загальнодоступна адреса: як ipaddress.is_global Python 3.13 і заморожені в еталоні діапазони (§4 шаблони_хостів)
const v4num = (s) => (V4_DEC.test(s) ? s.split('.').reduce((a, x) => a * 256 + Number(x), 0) : null);
const inV4 = (n, net) => { const [a, b] = net.split('/'); const m = 2 ** (32 - Number(b)); return Math.floor(n / m) === Math.floor(v4num(a) / m); };
const V4_PRIVATE = ['0.0.0.0/8', '10.0.0.0/8', '127.0.0.0/8', '169.254.0.0/16', '172.16.0.0/12', '192.0.0.0/24', '192.0.0.170/31', '192.0.2.0/24',
  '192.168.0.0/16', '198.18.0.0/15', '198.51.100.0/24', '203.0.113.0/24', '240.0.0.0/4', '255.255.255.255/32'];
const V4_EXCEPT = ['192.0.0.9/32', '192.0.0.10/32'];
function v4public(n) {
  if (inV4(n, '100.64.0.0/10') || inV4(n, '224.0.0.0/4')) return false;
  return !(V4_PRIVATE.some((x) => inV4(n, x)) && !V4_EXCEPT.some((x) => inV4(n, x)));
}
const big6 = (p) => p.reduce((a, x) => (a << 16n) | BigInt(x), 0n);
const inV6 = (v, net) => { const [a, b] = net.split('/'); const sh = BigInt(128 - Number(b)); return (v >> sh) === (big6(v6parts(a)) >> sh); };
const V6_PRIVATE = ['::1/128', '::/128', '::ffff:0:0/96', '64:ff9b:1::/48', '100::/64', '2001::/23', '2001:db8::/32', '2002::/16', '3fff::/20', 'fc00::/7', 'fe80::/10'];
const V6_EXCEPT = ['2001:1::1/128', '2001:1::2/128', '2001:3::/32', '2001:4:112::/48', '2001:20::/28', '2001:30::/28'];
const V6_INNER_V4 = ['::/96', '::ffff:0:0:0/96', '64:ff9b::/96', '64:ff9b:1::/48'];
const V6_NOT_PUBLIC = ['fec0::/10', '3fff::/20', '5f00::/16'];
export function ipPublic(text) {
  const t = String(text).split('%')[0];
  const n4 = v4num(t);
  if (n4 !== null) return v4public(n4);
  const p = t.includes(':') ? v6parts(t) : null;
  if (p === null) return false;
  const v = big6(p), low = Number(v & 0xffffffffn);
  if (V6_NOT_PUBLIC.some((x) => inV6(v, x))) return false;
  const mapped = inV6(v, '::ffff:0:0/96') ? low : null;
  const inner = [mapped, inV6(v, '2002::/16') ? Number((v >> 80n) & 0xffffffffn) : null];
  if (inV6(v, '2001::/32')) inner.push(Number((v >> 64n) & 0xffffffffn), Number(~v & 0xffffffffn));
  if (V6_INNER_V4.some((x) => inV6(v, x))) inner.push(low);
  if (inner.some((x) => x !== null && !v4public(x))) return false;
  if (mapped !== null) return true;
  if (inV6(v, 'ff00::/8')) return false;
  return !(V6_PRIVATE.some((x) => inV6(v, x)) && !V6_EXCEPT.some((x) => inV6(v, x)));
}

// Чим дозволено адресу: 'імʼя' — хост названо (порти 80/443 чи хост:порт), 'шаблон' — лише шаблоном (коли власник їх увімкнув), null — нічим.
export function urlAllowed(u, scopes, patterns = false) {
  if (!u || (u.scheme !== 'http' && u.scheme !== 'https') || u.netloc.includes('@')) return null;
  if (scopes.some((s) => (u.host !== null && s === u.host && (u.port === null || u.port === 80 || u.port === 443)) || s === hostPort(u))) return 'імʼя';
  if (patterns && scopes.some((s) => { const p = hostPattern(s); return p !== null && hostInPattern(p, u.host, u.port); })) return 'шаблон';
  return null;
}
export const namedIn = (u, names) => (u.host !== null && names.includes(u.host) && (u.port === null || u.port === 80 || u.port === 443)) || names.includes(hostPort(u));

// urllib.parse.quote: завжди безпечні — латиниця, цифри й «_.-~», плюс safe; решта — %XX байтів UTF-8, великими
export function quote(s, safe) {
  let out = '';
  for (const b of Buffer.from(s, 'utf8')) {
    const c = String.fromCharCode(b);
    out += (b < 128 && (/[A-Za-z0-9_.\-~]/.test(c) || safe.includes(c))) ? c : '%' + b.toString(16).toUpperCase().padStart(2, '0');
  }
  return out;
}

const ERRNO = { ECONNREFUSED: [111, 'Connection refused'], ECONNRESET: [104, 'Connection reset by peer'], ENOTFOUND: [-2, 'Name or service not known'],
  EAI_AGAIN: [-3, 'Temporary failure in name resolution'], ENETUNREACH: [101, 'Network is unreachable'], EHOSTUNREACH: [113, 'No route to host'],
  ETIMEDOUT: [110, 'Connection timed out'] };
const urlopenError = (e) => {
  const k = ERRNO[e.code];
  return `<urlopen error ${k ? `[Errno ${k[0]}] ${k[1]}` : (e.message || String(e))}>`;
};

// HTTP без переадресацій. → [вид, дані]: 0 — тіло (байти), 2 — помилка (текст), 3 — строк минув, 4 — понад NET_CAP,
// 5 — обірвано (скільки бракує), 6 — переадресація (куди), 7 — хост під шаблоном веде не на загальнодоступну адресу (яку;
// порожньо — імені не розвʼязати). Строк — на весь запит (і DNS), а не на кожну операцію сокета.
// guard (шаблон хостів, 1.5): імʼя розвʼязується тут один раз, усі адреси мають бути загальнодоступні, і зʼєднання — саме
// з перевіреною адресою: друга відповідь DNS (перевʼязка) її не підмінить. Проксі господар не бере зовсім.
export function request(u, method, body, ctype, version, guard = false) {
  return new Promise((resolve) => {
    let done = false, timer = null, req = null;
    const finish = (k, d) => { if (done) return; done = true; clearTimeout(timer); try { req?.destroy(); } catch { /* уже */ } resolve([k, d]); };
    timer = setTimeout(() => finish(3, Buffer.alloc(0)), NET_TIME);
    if (!guard) return send(null);
    dns.lookup(u.host, { all: true, verbatim: true }, (e, addrs) => {
      if (done) return;
      const ips = e || !Array.isArray(addrs) ? [] : [...new Map(addrs.map((a) => [a.address, a])).values()];
      if (!ips.length) return finish(7, Buffer.alloc(0));
      const bad = ips.find((a) => !ipPublic(a.address));
      if (bad) return finish(7, Buffer.from(bad.address));
      send(ips);
    });
    function send(ips) {
    const lib = u.scheme === 'https' ? https : http;
    const pathq = (quote(u.path, '/%') || '/') + (u.query ? '?' + quote(u.query, '=&%+') : '');
    const headers = { 'User-Agent': `nigredo/${version}`, 'Accept-Encoding': 'identity', Connection: 'close' };
    if (body !== null) { headers['Content-Type'] = ctype; headers['Content-Length'] = body.length; }
    // зʼєднання — лише з перевіреними адресами (без другого DNS); імʼя лишається для Host і TLS
    const lookup = ips && ((_h, o, cb) => (o && o.all ? cb(null, ips.map((a) => ({ address: a.address, family: a.family }))) : cb(null, ips[0].address, ips[0].family)));
    try {
      req = lib.request({ host: u.host, port: u.port ?? (u.scheme === 'https' ? 443 : 80), method, path: pathq, headers, agent: false, ...(lookup ? { lookup, family: 0 } : {}) }, (res) => {
        const code = res.statusCode, loc = res.headers.location;
        if ([301, 302, 303, 307, 308].includes(code) && loc !== undefined) {
          let to;
          try { to = new URL(loc, `${u.scheme}://${u.netloc}${pathq}`).href; } catch { to = loc; }
          return finish(6, Buffer.from(to));
        }
        if (code < 200 || code >= 300) return finish(2, Buffer.from(`HTTP Error ${code}: ${res.statusMessage ?? ''}`));
        const chunks = []; let got = 0;
        const want = res.headers['transfer-encoding'] === undefined && res.headers['content-length'] !== undefined ? Number(res.headers['content-length']) : null;
        res.on('data', (c) => { got += c.length; if (got > NET_CAP) return finish(4, Buffer.alloc(0)); chunks.push(c); });
        const end = () => (want !== null && got < want ? finish(5, Buffer.from(String(want - got))) : finish(0, Buffer.concat(chunks)));
        res.on('end', end);
        res.on('aborted', end);
        res.on('error', () => (want !== null ? end() : finish(2, Buffer.from(urlopenError({ code: 'ECONNRESET' })))));
      });
      req.on('error', (e) => finish(2, Buffer.from(urlopenError(e))));
      if (body !== null) req.write(body);
      req.end();
    } catch (e) { finish(2, Buffer.from(String(e.message ?? e))); }
    }
  });
}

// ---- процеси
const execOk = (f) => { try { const st = fs.statSync(f); if (st.isDirectory()) return false; fs.accessSync(f, fs.constants.X_OK); return true; } catch { return false; } };
// resolve_cmd: абсолютний шлях або лише абсолютні теки PATH (жодної поточної теки); → [via, справжній] чи null
export function resolveCmd(name) {
  let found = null;
  if (name.startsWith('/')) found = fs.statSync(name, { throwIfNoEntry: false })?.isFile() && execOk(name) ? name : null;
  else if (!name.includes('/')) {
    for (const d of (process.env.PATH ?? '').split(':').filter((x) => x.startsWith('/'))) {
      const f = path.join(d, name);
      if (execOk(f)) { found = f; break; }
    }
  }
  if (!found) return null;
  const via = path.join(fs.realpathSync(path.dirname(path.resolve(found))), path.basename(found));
  return [via, fs.realpathSync(found)];
}

export const cmdAllowed = (argv, scopes) => scopes.find((g) => { const w = g.split(' '); return argv.length >= w.length && w.every((x, i) => argv[i] === x); }) ?? null;

const SIG = { SIGHUP: 1, SIGINT: 2, SIGQUIT: 3, SIGILL: 4, SIGTRAP: 5, SIGABRT: 6, SIGBUS: 7, SIGFPE: 8, SIGKILL: 9, SIGUSR1: 10, SIGSEGV: 11, SIGUSR2: 12, SIGPIPE: 13, SIGALRM: 14, SIGTERM: 15 };
const OSERR = { ENOENT: [2, 'No such file or directory'], EACCES: [13, 'Permission denied'], ENOEXEC: [8, 'Exec format error'], E2BIG: [7, 'Argument list too long'] };

// → [вид, дані]: 0 — stdout, 4 — помилка запуску (текст як OSError), 5 — строк, 6 — понад PROC_CAP, 7 — «код\0stderr»
export function runProcess(via, argv, cwd, live) {
  return new Promise((resolve) => {
    let child;
    try {
      child = spawn(via, argv.slice(1), { argv0: argv[0], cwd, stdio: ['ignore', 'pipe', 'pipe'], detached: true, env: process.env });
    } catch (e) { return resolve([4, Buffer.from(String(e.message ?? e))]); }
    const bufs = [[], []], sizes = [0, 0];
    let over = false, timedOut = false, settled = false;
    const kill = () => { try { process.kill(-child.pid, 'SIGKILL'); } catch { /* уже немає */ } };
    const timer = setTimeout(() => { timedOut = true; kill(); }, PROC_TIME);
    const pump = (s, i) => s.on('data', (c) => { if (over) return; if (sizes[i] + c.length > PROC_CAP) { over = true; kill(); return; } sizes[i] += c.length; bufs[i].push(c); });
    pump(child.stdout, 0); pump(child.stderr, 1);
    if (child.pid) live.add(child.pid);
    child.on('error', (e) => {
      if (settled) return; settled = true; clearTimeout(timer);
      const k = OSERR[e.code];
      resolve([4, Buffer.from(k ? `[Errno ${k[0]}] ${k[1]}: '${via}'` : String(e.message ?? e))]);
    });
    // як еталон: вихід команди — кінець; нащадкам, що тримають вивід, — до 5 с, далі група гине (а не чекає строку)
    child.on('exit', () => { clearTimeout(timer); setTimeout(kill, 5000).unref(); });
    child.on('close', (code, signal) => {
      if (settled) return; settled = true; clearTimeout(timer);
      kill(); live.delete(child.pid);           // нащадки, що лишилися після виходу, — теж
      if (timedOut) return resolve([5, Buffer.alloc(0)]);
      if (over) return resolve([6, Buffer.alloc(0)]);
      const c = code ?? -(SIG[signal] ?? 9);
      if (c !== 0) return resolve([7, Buffer.concat([Buffer.from(`${c}\0`), ...bufs[1]])]);
      resolve([0, Buffer.concat(bufs[0])]);
    });
  });
}
