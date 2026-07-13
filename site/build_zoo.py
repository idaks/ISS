#!/usr/bin/env python3
"""Assemble the ISS specimen zoo HTML: inject inline SVGs into the template."""
import re, sys, os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def svg(name):
    s = open(os.path.join(REPO, "gv", name + ".svg")).read()
    s = s[s.index("<svg"):]
    # strip fixed pt size -> responsive; drop white background polygon
    s = re.sub(r'width="\d+pt" height="\d+pt"', '', s, count=1)
    s = re.sub(r'<polygon fill="white"[^/]*/>', '', s, count=1)
    return s

tpl = open(sys.argv[1]).read()
out = re.sub(r'@@SVG:([a-z0-9-]+)@@', lambda m: svg(m.group(1)), tpl)
open(sys.argv[2], "w").write(out)
print(sys.argv[2], len(out), "bytes")
