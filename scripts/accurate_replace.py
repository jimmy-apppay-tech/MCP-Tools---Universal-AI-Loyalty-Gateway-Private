with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/config/crm/app360.yaml', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace settings.outlets
old_settings_outlets = """  outlets:
    - outlet_id: 1
      outlet_name: "Flagship Outlet (Wisma City Explorer)"
      address: "Wisma City Explorer, No. D13-3A, Jalan Persiaran Utama S2-1, Seremban 2, 70300 Seremban, Negeri Sembilan"
      city: "Seremban"
      state: "Negeri Sembilan"
      contact_number: "+606-601-6110"
      operating_hours: "10:00 AM - 10:00 PM Daily"
      is_open_now: true
      google_maps_url: "https://maps.google.com/?q=Wisma+City+Explorer+Seremban+2" """

new_settings_outlets = """  outlets_page_url: "https://oasis.member.app360.my/tabs/outlet?label=Outlets"
  campaigns_page_url: "https://oasis.member.app360.my/tabs/campaign?label=Campaigns"
  promotions_page_url: "https://oasis.member.app360.my/tabs/promotion?label=Monthly%20Promotion&categoryId=12"
  outlets: []"""

text = text.replace(old_settings_outlets.strip(), new_settings_outlets)

# Add promotions endpoint under categories
old_categories = """  categories:
    method: "GET"
    path: "/post/category/promo"
    response_mapping:
      categories: "categories.data|data|[]" """

new_categories = """  categories:
    method: "GET"
    path: "/post/category/promo"
    response_mapping:
      categories: "categories.data|data|[]"

  promotions:
    method: "GET"
    path: "/post/promo"
    response_mapping:
      promotions: "posts.data|data|[]" """

text = text.replace(old_categories.strip(), new_categories.strip())

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/config/crm/app360.yaml', 'w', encoding='utf-8') as f:
    f.write(text)

print("Accurate replacement complete!")
