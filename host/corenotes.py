#!/usr/bin/env python3
"""Reads the notes of an ARM32 ELF core: process name, each thread's signal and pc/lr/sp, and the mapped file that
holds pc and lr (NT_FILE; the offset printed is a file offset). Notes come first in a core, so the first 256 KB are
enough: `head -c 262144 core > /tmp/c.head` on the TV, then host/tvfetch.py.
usage: corenotes.py <core or core head> [tid]     with a tid: that thread's registers and siginfo too
"""
import struct
import sys

NT_PRSTATUS, NT_PRPSINFO, NT_SIGINFO, NT_FILE = 1, 3, 0x53494749, 0x46494C45

d = open(sys.argv[1], "rb").read()
e_phoff, = struct.unpack_from("<I", d, 28)
e_phentsize, e_phnum = struct.unpack_from("<HH", d, 42)
notes = []
for i in range(e_phnum):
    p_type, p_off, _, _, p_filesz = struct.unpack_from("<IIIII", d, e_phoff + i * e_phentsize)
    o, end = p_off, p_off + p_filesz
    while p_type == 4 and o < end:   # PT_NOTE
        nsz, dsz, typ = struct.unpack_from("<III", d, o)
        o += 12 + ((nsz + 3) & ~3)
        notes.append((typ, d[o:o + dsz]))
        o += (dsz + 3) & ~3

files, threads = [], []
for typ, desc in notes:
    if typ == NT_PRSTATUS:   # the NT_SIGINFO, FPU and other notes that follow belong to this thread
        threads.append({"tid": struct.unpack_from("<i", desc, 24)[0], "sig": struct.unpack_from("<h", desc, 12)[0],
                        "regs": struct.unpack_from("<18I", desc, 72)})
    elif typ == NT_SIGINFO and threads:
        threads[-1]["siginfo"] = struct.unpack_from("<iiiI", desc, 0)   # signo, errno, code, addr (or pid)
    elif typ == NT_PRPSINFO:
        print("process:", desc[28:44].rstrip(b"\0").decode(errors="replace"),
              "|", desc[44:124].rstrip(b"\0").decode(errors="replace"))
    elif typ == NT_FILE:
        count, page = struct.unpack_from("<II", desc, 0)
        ents = [struct.unpack_from("<III", desc, 8 + 12 * k) for k in range(count)]
        paths = desc[8 + 12 * count:].split(b"\0")
        files = [(s, e, off * page, paths[k].decode(errors="replace")) for k, (s, e, off) in enumerate(ents)]


def where(addr):
    for s, e, off, path in files:
        if s <= addr < e:
            return f"{path} +{addr - s + off:#x}"
    return "anon"


for t in threads:
    r = t["regs"]
    print(f"tid {t['tid']} sig {t['sig']} pc {r[15]:#x} ({where(r[15])}) lr {r[14]:#x} ({where(r[14])}) sp {r[13]:#x}")
    if len(sys.argv) > 2 and t["tid"] == int(sys.argv[2]):
        print("  " + " ".join(f"r{k}={v:#x}" for k, v in enumerate(r[:13])) + f" cpsr={r[16]:#x}")
        if "siginfo" in t:
            signo, _, code, addr = t["siginfo"]
            print(f"  siginfo: signo {signo} code {code} addr {addr:#x}")
