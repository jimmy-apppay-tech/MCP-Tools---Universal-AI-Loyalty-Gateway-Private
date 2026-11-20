import json

with open(r'C:\Users\user\.gemini\antigravity\brain\22ce9e4c-5d7a-4663-8d7c-3a4440f9c10d\.system_generated\logs\transcript_full.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        obj = json.loads(line)
        content = obj.get('content', '')
        if 'Fast-Path Consistency' in content or 'identical concierge voice' in content or 'matching greeting structure' in content:
            print(f"Step {obj.get('step_index')}: {content[:500]}")
