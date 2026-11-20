import os
import re

card_renderer_path = 'app/services/card_renderer.py'
with open(card_renderer_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Locate duplicate definition of render_oasis_counter_voucher_pass
dup_header = '# ==============================================================================\n# 2b. Oasis Counter Voucher Redemption Pass (With Barcode & Redemption QR)'
pos1 = content.find(dup_header)
pos2 = content.find(dup_header, pos1 + len(dup_header))

if pos2 != -1:
    code128_header = '# ==============================================================================\n\nCODE128B_PATTERNS = ['
    pos_code128 = content.find(code128_header)
    print(f'pos2: {pos2}, pos_code128: {pos_code128}')
    content = content[:pos2] + content[pos_code128:]
    print('Removed duplicate definition 2!')

# 2. Extract old CODE128 block and cut it out
p_start = content.find('CODE128B_PATTERNS = [')
p_end = content.find('# ==============================================================================\n# 3. Modern Counter Pass Member QR Badge')

code128_new_block = '''CODE128B_PATTERNS = [
    '212222', '222122', '222221', '121223', '121322', '131222', '122213', '122312', '132212', '221213',
    '221312', '231212', '112232', '122132', '122231', '113222', '123122', '123221', '223211', '221132',
    '221231', '213212', '223112', '312131', '311222', '321122', '321221', '312212', '322112', '322211',
    '212123', '212321', '232121', '111323', '131123', '131321', '112313', '132113', '132311', '211313',
    '231113', '231311', '112133', '112331', '132131', '113123', '113321', '133121', '313121', '211331',
    '231131', '213113', '213311', '213131', '311123', '311321', '331121', '312113', '312311', '332111',
    '314111', '221411', '431111', '111224', '111422', '121124', '121421', '141122', '141221', '112214',
    '112412', '122114', '122411', '142112', '142211', '241211', '221114', '413111', '241112', '134111',
    '111242', '121142', '121241', '114212', '124112', '124211', '411212', '421112', '421211', '212141',
    '214121', '412121', '111143', '111341', '131141', '114113', '114311', '411113', '411311', '113141',
    '114131', '311141', '411131', '211412', '211214', '211232', '2331112'
]


def _generate_code128_auto(text: str):
    """
    High-density Code 128 barcode generator:
    - Mode C for digits (pairs)
    - Mode B fallback for alphanumeric
    """
    text = str(text or "").strip()
    if not text:
        return []

    if text.isdigit() and len(text) >= 2:
        if len(text) % 2 == 0:
            codes = [105]  # Start C
            for i in range(0, len(text), 2):
                codes.append(int(text[i:i+2]))
        else:
            codes = [105]  # Start C
            for i in range(0, len(text) - 1, 2):
                codes.append(int(text[i:i+2]))
            codes.append(100)  # Switch to Mode B for remaining single digit
            val = ord(text[-1]) - 32
            codes.append(val if 0 <= val <= 95 else 0)
    else:
        codes = [104]  # Start B
        for ch in text:
            val = ord(ch) - 32
            codes.append(val if 0 <= val <= 95 else 0)

    checksum = (codes[0] + sum(i * c for i, c in enumerate(codes[1:], 1))) % 103
    codes.append(checksum)
    codes.append(106)  # Stop

    modules = []
    for c in codes:
        pattern = CODE128B_PATTERNS[c]
        is_bar = True
        for digit in pattern:
            width = int(digit)
            modules.extend([1 if is_bar else 0] * width)
            is_bar = not is_bar
    return modules


# Backward compatibility alias
_generate_code128b_modules = _generate_code128_auto
'''

content = content[:p_start] + content[p_end:]

# Insert code128_new_block before render_oasis_counter_voucher_pass (first def)
insert_target = '# ==============================================================================\n# 2b. Oasis Counter Voucher Redemption Pass'
ins_pos = content.find(insert_target)
content = content[:ins_pos] + code128_new_block + '\n\n' + content[ins_pos:]

# Replace barcode generator call in render_oasis_counter_voucher_pass
content = content.replace('modules = _generate_code128b_modules(raw_barcode_val)', 'modules = _generate_code128_auto(raw_barcode_val)')

# Replace barcode generator call in render_member_qr_badge
content = content.replace('modules = _generate_code128b_modules(raw_code)', 'modules = _generate_code128_auto(raw_code)')

# Update center emblem logic in render_member_qr_badge
old_emblem_logic = '''    # Center Brand Emblem in QR
    if logo_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        resolved_logo = os.path.join(base_dir, "templates", "company_logo.png")
    else:
        resolved_logo = logo_path'''

new_emblem_logic = '''    # Center Brand Emblem in QR (Disabled when logo_path is None, empty, or False for clean scanning)
    if logo_path and str(logo_path).strip().lower() not in ["none", "null", "false", ""]:
        resolved_logo = str(logo_path).strip()
    else:
        resolved_logo = None'''

if old_emblem_logic in content:
    content = content.replace(old_emblem_logic, new_emblem_logic)
    print('Updated emblem logic to allow clean QR code!')
else:
    print('Warning: old_emblem_logic not matched exactly')

with open(card_renderer_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Successfully updated app/services/card_renderer.py!')
