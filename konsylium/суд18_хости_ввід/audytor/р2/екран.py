import sys, unicodedata
# простий екран 80 стовпців: \r — на початок, \n — новий рядок, решта — по символу з переносом
w = int(sys.argv[2]); scr = ['']; 
for ch in open(sys.argv[1], encoding='utf-8').read():
    if ch == '\r': continue
    if ch == '\n': scr.append(''); continue
    if len(scr[-1]) >= w: scr.append('')
    scr[-1] += ch
for l in scr: print('|' + l.rstrip())
