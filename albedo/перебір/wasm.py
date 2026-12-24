"""Мінімальний кодувальник WebAssembly для злих модулів перебору: без компілятора, байти пишемо самі.
Модуль імпортує памʼять господаря й функції ngr.*, експортує ngr_alloc і ngr_run; ngr_run — пряма послідовність викликів."""
import struct

I32, I64 = 0x7F, 0x7E


def uleb(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        out.append(b | (0x80 if n else 0))
        if not n:
            return bytes(out)


def sleb(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        done = (n == 0 and not b & 0x40) or (n == -1 and b & 0x40)
        out.append(b | (0 if done else 0x80))
        if done:
            return bytes(out)


def vec(items):
    return uleb(len(items)) + b''.join(items)


def name(s):
    b = s.encode('utf-8')
    return uleb(len(b)) + b


def section(i, body):
    return bytes([i]) + uleb(len(body)) + body


def functype(params, results):
    return b'\x60' + vec([bytes([p]) for p in params]) + vec([bytes([r]) for r in results])


# імпорти: (модуль, імʼя, параметри, результати)
IMPORTS = [
    ('ngr', 'out', [I32, I32], []),
    ('ngr', 'err', [I32, I32], []),
    ('ngr', 'body', [I32, I32], []),
    ('ngr', 'trace', [I32, I32], []),
    ('ngr', 'store', [I32, I32], []),
    ('ngr', 'fs', [I32, I32, I32, I32, I32], [I64]),
    ('ngr', 'fs_take', [I32], []),
    ('ngr', 'now', [], [I64]),
    ('ngr', 'mono', [], [I64]),
    ('ngr', 'random', [I32, I32], []),
    ('ngr', 'db', [I32, I64, I64, I32, I32], [I64]),
    ('ngr', 'net', [I32] * 7, [I64]),
    ('ngr', 'proc', [I32] * 4, [I64]),
]
F = {n: i for i, (_, n, _, _) in enumerate(IMPORTS)}
NIMP = len(IMPORTS)


class Code:
    def __init__(self):
        self.b = bytearray()

    def i32(self, v):
        self.b += b'\x41' + sleb(v if v < 2 ** 31 else v - 2 ** 32)
        return self

    def i64(self, v):
        self.b += b'\x42' + sleb(v if v < 2 ** 63 else v - 2 ** 64)
        return self

    def call(self, f):
        self.b += b'\x10' + uleb(f)
        return self

    def op(self, *bs):
        self.b += bytes(bs)
        return self

    def lget(self, i):
        return self.op(0x20, *uleb(i))

    def lset(self, i):
        return self.op(0x21, *uleb(i))

    def i64store(self, off=0):   # [адреса, значення] → памʼять
        return self.op(0x37, 3, *uleb(off))

    def i32store(self, off=0):
        return self.op(0x36, 2, *uleb(off))


def module(run_code, data, mem_min=64, nlocals_i64=1, nlocals_i32=2):
    """run_code — тіло ngr_run (Code), data — [(адреса, байти)]."""
    types = [functype(p, r) for (_, _, p, r) in IMPORTS] + [functype([I32], [I32]), functype([I32, I32, I32, I32], [I32])]
    t_alloc, t_run = NIMP, NIMP + 1
    imps = [name(m) + name(n) + b'\x00' + uleb(i) for i, (m, n, _, _) in enumerate(IMPORTS)]
    imps.append(name('env') + name('memory') + b'\x02\x00' + uleb(mem_min))
    funcs = vec([uleb(t_alloc), uleb(t_run)])
    glob = vec([bytes([I32, 1]) + b'\x41' + sleb(3 << 20) + b'\x0b'])   # купа ngr_alloc — від 3 МБ (памʼять — від 4 МБ)
    exps = vec([name('ngr_alloc') + b'\x00' + uleb(NIMP), name('ngr_run') + b'\x00' + uleb(NIMP + 1)])
    # ngr_alloc(n): r = g; g = g + n + 16; r
    alloc = bytes([0x23, 0, 0x23, 0, 0x20, 0, 0x6A, 0x41, 16, 0x6A, 0x24, 0, 0x0B])
    alloc_body = vec([]) + alloc
    run_body = vec([uleb(nlocals_i64) + bytes([I64]), uleb(nlocals_i32) + bytes([I32])]) + bytes(run_code.b) + b'\x41\x00\x0b'
    code = vec([uleb(len(alloc_body)) + alloc_body, uleb(len(run_body)) + run_body])
    datas = vec([b'\x00\x41' + sleb(a) + b'\x0b' + uleb(len(bs)) + bs for a, bs in data])
    return (b'\x00asm\x01\x00\x00\x00' + section(1, vec(types)) + section(2, vec(imps)) + section(3, funcs)
            + section(6, glob) + section(7, exps) + section(10, code) + section(11, datas))
