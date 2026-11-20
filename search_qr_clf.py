with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/clf_code.js', 'r', encoding='utf-8') as f:
    code = f.read()

import re
matches = [m.start() for m in re.finditer(r'qr', code, re.IGNORECASE)]
for pos in matches[:10]:
    print("--- MATCH AT", pos, "---")
    print(code[max(0, pos-100):min(len(code), pos+200)])
