import json

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/exec_156074_full.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

run_data = data.get('data', {}).get('resultData', {}).get('runData', {})
agent_output = run_data.get('Loyalty Concierge Agent', [])[0]['data']['main'][0][0]['json']['output']
print("AGENT RAW OUTPUT:")
print(repr(agent_output))
print(agent_output)
