import os

routes_path = 'app/api/routes.py'
with open(routes_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add helper function _generate_oasis_qr_token if not present
token_helper = '''
def _generate_oasis_qr_token() -> str:
    """Generates authentic dynamic Oasis POS scanner token (10-digit unix timestamp + 6 hex chars)."""
    return f"{int(time.time())}{secrets.token_hex(3)}"
'''

if '_generate_oasis_qr_token' not in content:
    target_pos = content.find('router = APIRouter()')
    content = content[:target_pos] + token_helper + '\n' + content[target_pos:]
    print('Added _generate_oasis_qr_token helper!')

# 2. Update lines where crm_qr is generated for oasis/app360
# In get_member_qr_badge:
old_crm_qr_1 = 'crm_qr = profile_data.get("qr_code") or f"https://qrc.tf/r/oasis/{ref_code}/{actual_uid}/10000000000{actual_uid}"'
new_crm_qr_1 = 'crm_qr = profile_data.get("qr_code") or f"https://qrc.tf/r/oasis/{ref_code}/{actual_uid}/{_generate_oasis_qr_token()}"'

if old_crm_qr_1 in content:
    content = content.replace(old_crm_qr_1, new_crm_qr_1)
    print('Updated crm_qr in routes.py (both occurrences replaced)!')
else:
    print('Warning: old_crm_qr_1 not matched exactly')

# 3. Update target_voucher_qr for Oasis voucher pass:
old_voucher_qr = 'target_voucher_qr = f"https://qrc.tf/r/oasis/{ref_code}/{actual_uid}-{reward_id_val}/179455264728df02"'
new_voucher_qr = 'target_voucher_qr = f"https://qrc.tf/r/oasis/{ref_code}/{actual_uid}-{reward_id_val}/{_generate_oasis_qr_token()}"'

if old_voucher_qr in content:
    content = content.replace(old_voucher_qr, new_voucher_qr)
    print('Updated target_voucher_qr in routes.py!')
else:
    print('Warning: old_voucher_qr not matched exactly')

with open(routes_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Successfully updated app/api/routes.py!')
