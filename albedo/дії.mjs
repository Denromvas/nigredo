// Альбедо, М2в: мережа й процеси для господаря. Права тут — другий раз і незалежно від ядра: що б не попросив модуль,
// запит іде лише на хост із печатки (порти 80/443 чи явний хост:порт), а команда — лише та, чий початок за словами дозволено.
// Самі дії асинхронні й ідуть у головному потоці господаря; модуль у своєму потоці чекає відповіді (хост.мjs, міст).
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
import https from 'node:https';
import { spawn } from 'node:child_process';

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

// Чи дозволено адресу переліком обмежень (лише названі хости: шаблонів хостів Альбедо не виконує — їх ядро віддає з кодом 120).
export function urlAllowed(u, scopes) {
  if (!u || (u.scheme !== 'http' && u.scheme !== 'https') || u.netloc.includes('@')) return null;
  for (const s of scopes) {
    if ((u.host !== null && s === u.host && (u.port === null || u.port === 80 || u.port === 443)) || s === hostPort(u)) return s;
  }
  return null;
}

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
// 5 — обірвано (скільки бракує), 6 — переадресація (куди). Строк — на весь запит, а не на кожну операцію сокета.
export function request(u, method, body, ctype, version) {
  return new Promise((resolve) => {
    let done = false, timer = null, req = null;
    const finish = (k, d) => { if (done) return; done = true; clearTimeout(timer); try { req?.destroy(); } catch { /* уже */ } resolve([k, d]); };
    const lib = u.scheme === 'https' ? https : http;
    const pathq = (quote(u.path, '/%') || '/') + (u.query ? '?' + quote(u.query, '=&%+') : '');
    const headers = { 'User-Agent': `nigredo/${version}`, 'Accept-Encoding': 'identity', Connection: 'close' };
    if (body !== null) { headers['Content-Type'] = ctype; headers['Content-Length'] = body.length; }
    timer = setTimeout(() => finish(3, Buffer.alloc(0)), NET_TIME);
    try {
      req = lib.request({ host: u.host, port: u.port ?? (u.scheme === 'https' ? 443 : 80), method, path: pathq, headers, agent: false }, (res) => {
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
