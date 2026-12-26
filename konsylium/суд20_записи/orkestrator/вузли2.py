#!/usr/bin/env python3
"""Раунд 2: поле з назвою кожного виду вузла (першим і єдиним, першим із кількома) — усі режими еталона + Атанор, Альбедо."""
import subprocess, os, pathlib, sys
D = pathlib.Path(__file__).resolve().parent
ENV = dict(os.environ, NIGREDO_HOME=os.environ.get('NIGREDO_HOME', str(D / 'дім2')))
E, A, AL = str(D.parent / 'нгр18_еталон.sh'), str(D.parent / 'ngr18.sh'), str(D.parent / 'альбедо18.sh')
KINDS = ('at bind block bool call close deleg dict dpat eof glyph hclose hole import items jmp lam list lit match name '
         'nl num op open pragma repl save seal shadow split str table tclose tmpl tool topen tpart var').split()
MODES = [[], ['--перевірити'], ['--печатка'], ['--печатка', '--json'], ['--схвалити'], ['--сухо'], ['--розбір']]
bad = 0
for k in KINDS:
    for v, src in (('1', f'ς рек 『{k}』\n» рек 1\n'), ('n', f'ς рек 『{k} a b c d e f g』\n» рек 1 2 3 4 5 6 7 8\n'),
                   ('ф', f'← f λy 《 ς рек 『{k} a』 ¦ рек y 2 》\n» f 1\n')):
        p = D / 'вузли2' / f'{k}_{v}.ngr'
        p.write_text('🜂\n' + src, encoding='utf-8')
        tr = D / 'вузли2' / f'{k}_{v}.jsonl'
        for m in MODES:
            r = subprocess.run([E, *m, str(p)], capture_output=True, text=True, env=ENV, timeout=120,
                               input='н\n')
            if 'Traceback' in r.stderr or r.returncode not in (0, 2, 3):
                bad += 1; print('ВАДА', k, v, m, r.returncode, r.stderr[-300:])
        outs = {}
        for w, t in (('е', E), ('а', A), ('алб', AL)):
            if tr.exists(): tr.unlink()
            import shutil; dd = pathlib.Path(str(tr)+'.дані')
            shutil.rmtree(dd) if dd.is_dir() else (dd.unlink() if dd.exists() else None)
            r = subprocess.run([t, '--слід', str(tr), str(p)], capture_output=True, text=True, env=ENV, timeout=120)
            outs[w] = (r.returncode, r.stdout)
            if w == 'а':
                rr = subprocess.run([E, '--повторити', str(tr)], capture_output=True, text=True, env=ENV, timeout=120)
                if rr.returncode != 0:
                    bad += 1; print('ВАДА повтор сліду Атанора еталоном', k, v, rr.returncode, rr.stderr[-300:])
        if len(set(outs.values())) != 1:
            bad += 1; print('РОЗБІЖНІСТЬ', k, v, outs)
print('вад:', bad)
