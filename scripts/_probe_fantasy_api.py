"""Probe SofaScore fantasy page for API URL hints."""
import re
from curl_cffi import requests as cr

s = cr.Session(impersonate="chrome120")
r = s.get("https://www.sofascore.com/en-us/fantasy", timeout=30)
print("status", r.status_code, "len", len(r.text))
for pat in [r"/api/v1/[a-zA-Z0-9/_-]+", r"fantasy[A-Za-z0-9/_-]{3,60}"]:
    hits = sorted(set(re.findall(pat, r.text)))[:30]
    print(f"\n{pat}: {hits[:15]}")
