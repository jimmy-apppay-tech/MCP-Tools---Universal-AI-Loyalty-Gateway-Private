import json
with open(r'C:\Users\user\.gemini\antigravity\brain\22ce9e4c-5d7a-4663-8d7c-3a4440f9c10d\.system_generated\logs\transcript_full.jsonl', 'r', encoding='utf-8') as f:
    for line in f:
        obj = json.loads(line)
        if obj.get('step_index') in [550, 551]:
            print(f"=== STEP {obj.get('step_index')} ===")
            print(obj.get('thinking', '')[:1000])
            print(obj.get('content', '')[:1000])


