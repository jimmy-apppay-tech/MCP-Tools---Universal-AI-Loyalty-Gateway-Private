import json, re

path = r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\swagger.json"
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

matches = re.findall(r"https?://[^\s\"\'\\]*qr[^\s\"\'\\]*", text)
print("QR URLs in swagger:", set(matches))
