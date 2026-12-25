// Перевʼязка DNS проти господаря Альбедо (шаблон хостів, 1.5): dns.lookup підмінено — перша відповідь загальнодоступна,
// кожна наступна — 127.0.0.1. Запит із guard має розвʼязати імʼя рівно раз і зʼєднатися з перевіреною адресою.
//   node перевʼязка.mjs дії.mjs ПОРТ
import dns from 'node:dns';
const [, , lib, port] = process.argv;
let calls = 0, mode = 'перевʼязка';
const real = dns.lookup;
dns.lookup = (host, opts, cb) => {
  if (typeof opts === 'function') { cb = opts; opts = {}; }
  if (host !== 'rebind.test') return real(host, opts, cb);
  calls++;
  const ip = mode === 'порожньо' ? null : mode === 'внутрішня' ? '127.0.0.1' : calls === 1 ? '93.184.216.34' : '127.0.0.1';
  const list = ip ? [{ address: ip, family: 4 }] : [];
  return opts && opts.all ? cb(null, list) : ip ? cb(null, ip, 4) : cb(Object.assign(new Error('ENOTFOUND'), { code: 'ENOTFOUND' }));
};
const { request, splitUrl, NET_TIME } = await import(lib);
const u = splitUrl(`http://rebind.test:${port}/перевʼязка`);
// загальнодоступна 93.184.216.34 тут недосяжна: досить, що зʼєднання не пішло на 127.0.0.1 і DNS питали раз
const r = await Promise.race([request(u, 'GET', null, '', '1.7', true), new Promise((ok) => setTimeout(() => ok(['строк', Buffer.alloc(0)]), 8000))]);
console.log(`перевʼязка: розвʼязувань ${calls}`, `(${r[0]})`);
for (const m of ['внутрішня', 'порожньо']) {
  mode = m;
  const [k, d] = await request(u, 'GET', null, '', '1.7', true);
  console.log(`${m}: ${k} ${d.toString()}`);
}
process.exit(0);
