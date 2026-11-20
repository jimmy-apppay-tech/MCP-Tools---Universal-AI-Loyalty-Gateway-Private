import re
import requests

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
wf = requests.get(url, headers=headers).json()

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}

clf_node = next(n for n in clean_payload['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
clf_code = clf_node['parameters']['jsCode']

# Clean up repetitive pin emojis in outlet messages:
# 1. Carousel header text
clf_code = clf_code.replace("text: '📍 *Here are the branches found for you!* Swipe horizontally to explore:'", "text: 'Here are the branches found for you. Swipe horizontally to explore:'")
clf_code = clf_code.replace("text: '📍 *Here are our branches found for you!* Swipe horizontally to explore:'", "text: 'Here are our branches found for you. Swipe horizontally to explore:'")
clf_code = clf_code.replace("fastOutput = `📍 Found ${nearest.length} branches", "fastOutput = `Found ${nearest.length} branches")
clf_code = clf_code.replace("fastOutput = `📍 Here are our branches", "fastOutput = `Here are our branches")

# 2. Location request prompt
clf_code = clf_code.replace("const locPrompt = \"📍 To find the nearest branch", "const locPrompt = \"To find the nearest branch")

# 3. Card body text (Distance line)
clf_code = clf_code.replace("bodyDesc += `📍 ${o.distanceFormatted} away\\n`;", "bodyDesc += `${o.distanceFormatted} away\\n`;")
clf_code = clf_code.replace("bodyDesc += `📍 ~*${o.distanceFormatted}* away\\n`;", "bodyDesc += `~*${o.distanceFormatted}* away\\n`;")

# 4. Nearest outlet found header
clf_code = clf_code.replace("const topBubble = `📍 *Nearest Outlet Found!*", "const topBubble = `*Nearest Outlet Found!*")
clf_code = clf_code.replace("fastOutput = `📍 *Nearest Outlet Found!*", "fastOutput = `*Nearest Outlet Found!*")
clf_code = clf_code.replace("headerPrefix = 'Nearest Outlet Found! 📍'", "headerPrefix = 'Nearest Outlet Found'")
clf_code = clf_code.replace("text: `📍 *${headerPrefix}*\\n\\n🏪", "text: `*${headerPrefix}*\\n\\n🏪")

# 5. List items Direction line
clf_code = clf_code.replace("line += `\\n  📍 Direction: ${mapUrl}`;", "line += `\\n  Direction: ${mapUrl}`;")
clf_code = clf_code.replace("`\\n\\n📍 *Other Nearby Branches", "`\\n\\n*Other Nearby Branches")

clf_node['parameters']['jsCode'] = clf_code

res = requests.put(url, headers=headers, json=clean_payload)
print('PUT status:', res.status_code)
if res.status_code == 200:
    act = requests.post(f'{url}/activate', headers=headers)
    print('Activate status:', act.status_code)
