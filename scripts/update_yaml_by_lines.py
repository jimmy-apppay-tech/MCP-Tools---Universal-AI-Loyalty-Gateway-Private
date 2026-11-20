with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/config/crm/app360.yaml', 'r', encoding='utf-8') as f:
    lines = f.readlines()

new_lines = []
skip = False
for line in lines:
    if line.startswith('  outlets:'):
        skip = True
        new_lines.append('  outlets_page_url: "https://oasis.member.app360.my/tabs/outlet?label=Outlets"\n')
        new_lines.append('  campaigns_page_url: "https://oasis.member.app360.my/tabs/campaign?label=Campaigns"\n')
        new_lines.append('  promotions_page_url: "https://oasis.member.app360.my/tabs/promotion?label=Monthly%20Promotion&categoryId=12"\n')
        new_lines.append('  outlets: []\n')
        continue
    if skip:
        if line.startswith('endpoints:'):
            skip = False
            new_lines.append('\n' + line)
        continue
    
    new_lines.append(line)
    if 'categories.data|data|[]"' in line:
        new_lines.append('\n  promotions:\n')
        new_lines.append('    method: "GET"\n')
        new_lines.append('    path: "/post/promo"\n')
        new_lines.append('    response_mapping:\n')
        new_lines.append('      promotions: "posts.data|data|[]"\n')

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/config/crm/app360.yaml', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("Applied lines rewrite!")
