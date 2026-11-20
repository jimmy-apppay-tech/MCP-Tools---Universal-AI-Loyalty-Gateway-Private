with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/services/card_renderer.py', 'r', encoding='utf-8') as f:
    content = f.read()

target = '''    # 1. Stylized 1D Barcode on top
    b_w, b_h = 380, 84
    b_x = card_x + (card_w - b_w) // 2
    b_y = card_y + 55

    import random
    code_seed = str(reward_id or voucher_code or "VOUCHER")
    random.seed(hash(code_seed))
    cur_bx = b_x
    while cur_bx < b_x + b_w - 6:
        bar_w = random.choice([2, 3, 5, 7])
        gap_w = random.choice([2, 3, 4, 6])
        draw.rectangle([cur_bx, b_y, cur_bx + bar_w, b_y + b_h], fill=(15, 23, 42))
        cur_bx += bar_w + gap_w'''

replacement = '''    # 1. Authentic Code 128 1D Barcode on top (Hardware laser scanner gun accurate)
    r_id_str = str(reward_id) if reward_id else str(member_id)
    raw_barcode_val = str(r_id_str or voucher_code or "VOUCHER").strip()
    modules = _generate_code128b_modules(raw_barcode_val)
    max_barcode_w = 420
    mod_w = min(4.0, max_barcode_w / len(modules))
    total_bar_w = int(len(modules) * mod_w)
    b_x = card_x + (card_w - total_bar_w) // 2
    b_y = card_y + 45
    b_h = 80

    curr_bx = float(b_x)
    for m in modules:
        next_bx = curr_bx + mod_w
        if m == 1:
            draw.rectangle([int(curr_bx), b_y, int(next_bx), b_y + b_h], fill=(15, 23, 42))
        curr_bx = next_bx'''

if target in content:
    content = content.replace(target, replacement, 1)
    with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/services/card_renderer.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print("Successfully replaced random barcode with authentic Code 128 barcode!")
else:
    print("Target barcode section not found!")
