"""List framework references in a dex that need a newer API level than MIN.

Usage: python3 -I api_check.py <dexdump -d output> <api-versions.xml> [MIN=24]
Prints: caller-class.method -> referenced member (since API N), for N > MIN.
"""
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict

dump, apixml = sys.argv[1], sys.argv[2]
MIN = int(sys.argv[3]) if len(sys.argv) > 3 else 24

cls_since, mem_since = {}, {}
for c in ET.parse(apixml).getroot().iter("class"):
    name = c.get("name")                      # android/app/NotificationChannel
    cs = int(c.get("since", "1"))
    cls_since[name] = cs
    for m in c:
        if m.tag in ("method", "field"):
            mem_since[(name, m.get("name"))] = int(m.get("since", str(cs)))

ref_re = re.compile(r"L([\w/$]+);\.([\w$<>]+):(\(?[^ ]*)")   # Lpkg/Cls;.name:(sig)Ret  or  Lpkg/Cls;.FIELD:Type
type_re = re.compile(r"(?:new-instance|const-class|instance-of|check-cast|new-array)\b.*?L([\w/$]+);")
caller_re = re.compile(r"^\s+#\d+\s+: \(in L([\w/$]+);\)")
name_re = re.compile(r"^\s+name\s+: '([^']+)'")

hits = defaultdict(set)
caller, method = "?", "?"
for line in open(dump, encoding="utf-8", errors="replace"):
    m = caller_re.match(line)
    if m:
        caller = m.group(1)
        continue
    m = name_re.match(line)
    if m:
        method = m.group(1)
        continue
    if not caller.startswith("io/freemytv"):
        continue
    where = caller.split("/")[-1] + "." + method
    for cls, mem, sig in ref_re.findall(line):
        if not (cls.startswith("android/") or cls.startswith("java/")):
            continue
        key = mem + sig if sig.startswith("(") else mem
        s = mem_since.get((cls, key))
        if s is None:
            s = cls_since.get(cls, 0)
        if s > MIN:
            hits[where].add(f"{cls.replace('/', '.')}.{mem} (API {s})")
    for cls in type_re.findall(line):
        if cls.startswith("android/") or cls.startswith("java/"):
            s = cls_since.get(cls, 0)
            if s > MIN:
                hits[where].add(f"{cls.replace('/', '.')} (API {s})")

for where in sorted(hits):
    print(f"{where:45s} -> " + "; ".join(sorted(hits[where])))
print(f"\n{len(hits)} methods reference API > {MIN}")
