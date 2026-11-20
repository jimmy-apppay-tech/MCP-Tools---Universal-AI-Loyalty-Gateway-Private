import yaml

path = 'c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/config/crm/app360.yaml'
with open(path, 'r', encoding='utf-8') as f:
    d = yaml.safe_load(f)

# Update settings
d['settings']['outlets'] = []
d['settings']['outlets_page_url'] = "https://oasis.member.app360.my/tabs/outlet?label=Outlets"
d['settings']['campaigns_page_url'] = "https://oasis.member.app360.my/tabs/campaign?label=Campaigns"
d['settings']['promotions_page_url'] = "https://oasis.member.app360.my/tabs/promotion?label=Monthly%20Promotion&categoryId=12"

# Add promotions endpoint
d['endpoints']['promotions'] = {
    'method': 'GET',
    'path': '/post/promo',
    'response_mapping': {
        'promotions': 'posts.data|data|[]'
    }
}

with open(path, 'w', encoding='utf-8') as f:
    yaml.dump(d, f, default_flow_style=False, sort_keys=False)

print("Saved YAML using yaml.dump!")
