import os, re

card_renderer_path = 'app/services/card_renderer.py'
with open(card_renderer_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Check if duplicate definition 2 exists
dup_header = '# ==============================================================================\n# 2b. Oasis Counter Voucher Redemption Pass (With Barcode & Redemption QR)'
pos1 = content.find(dup_header)
pos2 = content.find(dup_header, pos1 + len(dup_header))

print('pos1:', pos1, 'pos2:', pos2)
