#!/usr/bin/env python3
"""Keep SukiSU's built-in module out of sysfs.

`block_modules` is the only parameter registered with a non-zero sysfs perm
(0440). For a *built-in* module the kernel happily creates
/sys/module/<name> + parameters/<param> as soon as one parameter asks for a
sysfs node. That path is a root fingerprint no amount of SUSFS path hiding
covers, because it is created by the kernel itself at boot.

Drop the perm back to 0: the getter/setter stay compiled (no behaviour change
for ksud), but the kernel stops materialising the directory. Cost: the manager
cannot read the "which modules did SukiSU blacklist" tag from sysfs.

Usage: python3 ksu_hide_block_modules_param.py --src <SukiSU checkout>
"""

from __future__ import annotations

import argparse
import pathlib
import sys

OLD = "module_param_cb(block_modules, &block_modules_param_ops, NULL, 0440);"
NEW = ("/* perm 0: a non-zero perm makes the kernel create /sys/module/kernelsu\n"
       " * for this built-in module, which is a trivially detectable root path. */\n"
       "module_param_cb(block_modules, &block_modules_param_ops, NULL, 0);")
MARK = "perm 0: a non-zero perm makes the kernel create"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    a = ap.parse_args()
    p = pathlib.Path(a.src) / "kernel" / "feature" / "module_blacklist.c"
    if not p.is_file():
        print(f"ERROR: missing {p}")
        return 1
    t = p.read_text(encoding="utf-8", newline="")
    if MARK in t:
        print(f"{p.name}: already patched")
        return 0
    if OLD not in t:
        print("ERROR: block_modules registration not found — upstream layout changed")
        return 1
    t = t.replace(OLD, NEW, 1)
    p.write_text(t, encoding="utf-8", newline="")
    print(f"{p.name}: block_modules sysfs node disabled")
    return 0


if __name__ == "__main__":
    sys.exit(main())
