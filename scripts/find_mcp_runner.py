import sys, os
os.chdir(r'C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway')
sys.path.insert(0, os.getcwd())
with open('app/api/routes.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if '/api/mcp_runner' in line:
        print(f"Line {i+1}: {line.strip()}")
        for j in range(i+1, min(i+50, len(lines))):
            print(f"  {lines[j].strip()}")
