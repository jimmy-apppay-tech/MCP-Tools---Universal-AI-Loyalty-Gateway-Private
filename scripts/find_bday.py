with open('current_live_classifier.js', 'r', encoding='utf-8') as f:
    content = f.read()

target = "if (key === 'birthday' || field.type === 'date') {"
pos = 0
found = 0
while True:
    idx = content.find(target, pos)
    if idx == -1:
        break
    found += 1
    print(f"=== Match {found} at char {idx} ===")
    print(content[idx:idx+400])
    pos = idx + len(target)
