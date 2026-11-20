import os, re

root = r"c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\app"
hardcoded_terms = ['seremban', 'wisma', 'city explorer', 'd13-3a', '70300', '601-6110']

print("=== Scanning Gateway Backend (app/) ===")
for base, dirs, files in os.walk(root):
    for f in files:
        if f.endswith('.py'):
            p = os.path.join(base, f)
            with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                txt = fp.read()
                matches = [term for term in hardcoded_terms if term in txt.lower()]
                if matches:
                    print(f"File {f} in {base} matched: {matches}")
