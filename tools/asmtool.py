"""Assemble tools/asm/*.s for a fixed address. assemble(path, base, **defs) -> (bytes, {symbol: address})"""
import os, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))

def assemble(name, base, **defs):
    td = tempfile.mkdtemp(); o, e, b = [os.path.join(td, x) for x in ('a.o', 'a.elf', 'a.bin')]
    sym = [x for k, v in defs.items() for x in ('--defsym', f'{k}={v:#x}')]
    subprocess.check_call(['as', '--32', *sym, '-o', o, os.path.join(HERE, 'asm', name)])
    subprocess.check_call(['ld', '-m', 'elf_i386', '-Ttext', hex(base), '-e', '0', '--no-warn-rwx-segments', '-o', e, o])
    subprocess.check_call(['objcopy', '-O', 'binary', '-j', '.text', e, b])
    out = subprocess.check_output(['nm', e]).decode().split('\n')
    syms = {l.split()[2]: int(l.split()[0], 16) for l in out if len(l.split()) == 3}
    return open(b, 'rb').read(), syms
