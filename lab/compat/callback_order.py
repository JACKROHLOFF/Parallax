#!/usr/bin/env python3
"""Compares which callbacks come during a call and which later: macOS's answers beside ours (compat/asked/callback-timing.m).

callback_order.py MACOS OURS [KIND]    KIND: plain, layer or update (default: all, only the numbers for each)
"""
import re
import sys


def read(path):
    answers, key = {}, None
    for line in open(path, errors="replace"):
        line = line.strip().lstrip("|").strip()
        if match := re.match(r"(during|later): (.*)", line):
            if key:
                answers[key, match[1]] = match[2]
        elif re.match(r"(plain|update|layer)[^:]*: ", line):
            key = line
    return answers


macos, ours = read(sys.argv[1]), read(sys.argv[2])
for kind in ("plain", "layer", "update"):
    keys = [key for key in macos if key[0].startswith(kind)]
    print(kind, sum(macos[key] == ours.get(key) for key in keys), "of", len(keys), "the same")
for key in macos:
    if len(sys.argv) > 3 and key[0].startswith(sys.argv[3]) and macos[key] != ours.get(key):
        print(f"{key[0]} | {key[1]}\n    macOS {macos[key]}\n    ours  {ours.get(key, 'no answer')}")
