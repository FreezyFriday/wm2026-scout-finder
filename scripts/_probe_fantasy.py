"""Temporary probe for SofaScore fantasy endpoints — dev only."""
import json
import re
from curl_cffi import requests as cr

s = cr.Session(impersonate="chrome120")
r = s.get("https://www.sofascore.com/en-us/fantasy", timeout=30)
print("status", r.status_code, "len", len(r.text))
paths = set(re.findall(r'["\'](/[^"\']*fantasy[^"\']*)["\']', r.text))
print("paths:", sorted(paths)[:40])
api_urls = set(re.findall(r"https://[^\"']+fantasy[^\"']*", r.text))
print("urls:", list(api_urls)[:20])
# try graphql or embedded state
for pat in [r"window\.__INITIAL_STATE__\s*=\s*(\{.*?\});", r"self\.__next_f\.push\("]:
    if re.search(pat, r.text[:100000]):
        print("found pattern", pat[:40])
