"""Журнал зʼєднань інтерпретатора без справжнього зʼєднання: socket.create_connection друкує адресу й відмовляє.
python3 -B зєдн.py ТЕКА_ІНТЕРПРЕТАТОРА ПРОГРАМА [прапорці]"""
import sys, socket
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
def fake(addr, *a, **k):
    print(f'[зʼєднання] {addr}', file=sys.stderr)
    raise OSError('заглушка: зʼєднання не роблю')
socket.create_connection = fake
import nigredo
sys.argv = ['ngr'] + sys.argv[2:]
sys.exit(nigredo.entry())
