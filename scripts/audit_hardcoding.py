import json, os, re

base_dir = r"C:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway"
wf_path = r"C:\Users\user\Downloads\Universal Loyalty AI Agent - Dual Mode (Guest vs Member).json"

print("=== 1. SCANNING N8N WORKFLOW ===")
with open(wf_path, "r", encoding="utf-8") as f:
    wf = json.load(f)

test_keywords = [
    "601130516004", "60175704922", "Jimmy", "Neutron", "Green",
    "11431", "11432", "11433", "diana-", "tribute-", "proc-obtained",
    "remind-puzzles", "highs-areas", "test user claim limit"
]

for n in wf["nodes"]:
    node_str = json.dumps(n, ensure_ascii=False)
    for kw in test_keywords:
        if kw.lower() in node_str.lower():
            print(f"Workflow Node '{n['name']}' contains '{kw}'")

print("\n=== 2. SCANNING PYTHON CODEBASE ===")
for root, dirs, files in os.walk(os.path.join(base_dir, "app")):
    for f in files:
        if f.endswith(".py"):
            p = os.path.join(root, f)
            with open(p, "r", encoding="utf-8") as fp:
                content = fp.read()
            for kw in test_keywords:
                if kw.lower() in content.lower():
                    print(f"File {os.path.relpath(p, base_dir)} contains '{kw}'")

print("\n=== 3. SCANNING YAML PROFILES ===")
crm_dir = os.path.join(base_dir, "config", "crm")
for f in os.listdir(crm_dir):
    if f.endswith(".yaml"):
        p = os.path.join(crm_dir, f)
        with open(p, "r", encoding="utf-8") as fp:
            content = fp.read()
        for kw in test_keywords:
            if kw.lower() in content.lower():
                print(f"YAML {f} contains '{kw}'")

print("\nScan complete!")
