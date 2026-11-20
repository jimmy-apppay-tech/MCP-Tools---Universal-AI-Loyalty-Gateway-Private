path = r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\app\mcp\domains\account_lifecycle.py'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# Replace image extraction in both places in account_lifecycle.py
old_block = '''                        promos_list = [{
                            "id": p.get("id"),
                            "title": p.get("title") or p.get("name"),
                            "subtitle": p.get("subtitle") or "",
                            "image_url": p.get("image_url")
                        } for p in raw_p if isinstance(p, dict)][:5]'''

new_block = '''                        promos_list = []
                        for p in raw_p:
                            if isinstance(p, dict):
                                img = p.get("image")
                                img_url = None
                                if isinstance(img, dict):
                                    img_url = img.get("src") or img.get("url")
                                elif isinstance(img, str) and img.startswith("http"):
                                    img_url = img
                                elif p.get("image_url"):
                                    img_url = p.get("image_url")
                                promos_list.append({
                                    "id": p.get("id"),
                                    "title": p.get("title") or p.get("name"),
                                    "subtitle": p.get("subtitle") or "",
                                    "image_url": img_url
                                })
                                if len(promos_list) >= 5:
                                    break'''

if old_block in text:
    text = text.replace(old_block, new_block)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    print("SUCCESSFULLY REPLACED PROMO IMAGE EXTRACTION IN ACCOUNT_LIFECYCLE!")
else:
    print("old_block not found!")
