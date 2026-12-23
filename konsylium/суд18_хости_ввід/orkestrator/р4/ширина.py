# ширина.py ШИРИНА: з вихід.bin узяти рядок «ввід › …» до луни «Z» і порахувати колонки (wcwidth-подібно) — своя оцінка
import sys, unicodedata as u
W = int(sys.argv[1]); s = open('вихід.bin','rb').read().decode('utf-8','replace')
i = s.find('ввід › '); j = s.find('Z', i)
line = s[i:j]
def cw(c, vs16wide):
    if u.combining(c) or u.category(c) in ('Mn','Me','Cf'): return 0
    return 2 if u.east_asian_width(c) in ('W','F') else 1
w = sum(cw(c, 0) for c in line)
# термінал, що малює емодзі з VS16 на дві колонки
w2 = 0; prev = ''
for c in line:
    if c == '\ufe0f' and prev and u.east_asian_width(prev) != 'W': w2 += 1
    w2 += cw(c, 1); prev = c
print(f'W={W} колонок рядка: {w} (з VS16 широкими: {w2}) {"ВЛАЗИТЬ" if w < W else "ПЕРЕНОС"}{"" if w2 < W else " / з VS16 — ПЕРЕНОС"} | кінець: {line[-45:]!r}')
