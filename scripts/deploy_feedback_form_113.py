import requests
import json
import re

api_key = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
headers = {'X-N8N-API-KEY': api_key}
resp = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = resp.json()

clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
js = clf['parameters']['jsCode']

# 1. Add isFeedback intent detection
feedback_intent_code = r'''const isFeedback = ok && (
  norm === 'feedback' || norm === 'aduan' || norm === 'cadangan' || norm === 'complain' || norm === 'complaint' || norm === 'support' || norm === 'help desk' ||
  hasWord('feedback', 'aduan', 'cadangan', 'complaint', 'submit feedback', 'contact support', 'bantuan')
);'''

# Add isFeedback to anyIntent
js = js.replace(
    'const isSignup = hasWord(\'sign up\', \'signup\', \'register\', \'join\', \'daftar\', \'membership\');',
    'const isSignup = hasWord(\'sign up\', \'signup\', \'register\', \'join\', \'daftar\', \'membership\');\n' + feedback_intent_code
)
js = js.replace(
    'const anyIntent = (isLiveLocation || isGreeting || isBalance || isHistory || isVoucher || isUseNow || isMembershipCard || isQR || isPromo || isCampaign || isStamp || isProfileView || isEditProfile || isSignup || isOutlet);',
    'const anyIntent = (isLiveLocation || isGreeting || isBalance || isHistory || isVoucher || isUseNow || isMembershipCard || isQR || isPromo || isCampaign || isStamp || isProfileView || isEditProfile || isSignup || isOutlet || isFeedback);'
)

# 2. Add Feedback Handler & Form 113 Integration
feedback_handler_code = r'''
  // CUSTOMER FEEDBACK & SUPPORT FORM (FORM ID 113)
  else if (isFeedback) {
    const feedbackUrl = 'https://oasis.member.app360.my/tabs/form/113';
    const curId = checkCRM.user_id || memberId || phone;
    fastOutput = `💬 *${brandName} Customer Care & Feedback*

Your feedback helps us serve you better! Whether you have compliments, outlet suggestions, service feedback, or account change inquiries:

👉 *Submit Official Feedback / Support Form (Form #113):*
${feedbackUrl}

• Attached photos & receipts supported 📸
• Tracked by our Customer Care Team 🛡️

Our team reviews all submissions within 1-2 business days. Thank you for helping us improve! 😊`;
    isFastPath = true;
  }
'''

# Also update EDIT PROFILE when user wants to change Birthday or Phone number to reference Form 113 for safety!
edit_profile_enhancement = r'''    if (!fastOutput) {
      const curName = checkCRM.member_name || memberName || 'Member';
      const curPhone = phone;
      const curBday = checkCRM.birthday || 'None';
      const curState = checkCRM.state || 'None';
      const curId = checkCRM.user_id || memberId || phone;
      const optList = getEditableFieldsPromptList();
      const feedbackUrl = 'https://oasis.member.app360.my/tabs/form/113';

      fastOutput = `Here is your current profile info:\n\n• *Name:* ${curName}\n• *Phone:* +${curPhone}\n• *Birthday:* ${curBday}\n• *State:* ${curState}\n• *Member ID:* #${curId}\n\nWhich field would you like to edit?\n${optList}\n\n_(Note: To update your protected **Birthday** or **Phone**, please submit a quick request via our official support form [Form 113]: ${feedbackUrl})_`;
      isFastPath = true;
    }'''

js = js.replace(
    '    if (!fastOutput) {\n      const curName = checkCRM.member_name || memberName || \'Member\';\n      const curPhone = phone;\n      const curBday = checkCRM.birthday || \'None\';\n      const curState = checkCRM.state || \'None\';\n      const curId = checkCRM.user_id || memberId || phone;\n      const optList = getEditableFieldsPromptList();\n\n      fastOutput = `Here is your current profile info:\\n\\n• *Name:* ${curName}\\n• *Phone:* +${curPhone}\\n• *Birthday:* ${curBday}\\n• *State:* ${curState}\\n• *Member ID:* #${curId}\\n\\nWhich field would you like to edit?\\n${optList}\\n\\n(Reply with one of the fields above)`;\n      isFastPath = true;\n    }',
    edit_profile_enhancement
)

# Insert feedback_handler_code right after isProfileView
target_view_profile = r'  // VIEW PROFILE[\s\S]*?isFastPath = true;\s*\}'
m_vp = re.search(target_view_profile, js)
if m_vp:
    js = js[:m_vp.end()] + '\n' + feedback_handler_code + js[m_vp.end():]
    print("Added Feedback Handler to Classifier!")
else:
    print("Warning: VIEW PROFILE block not matched")

# Also add Feedback to Help / Menu command list
js = js.replace(
    '• *Promos* — Explore latest deals & campaigns\n• *RESET* — Start a fresh chat session',
    '• *Promos* — Explore latest deals & campaigns\n• *Feedback* — Submit store feedback or support request\n• *RESET* — Start a fresh chat session'
)

clf['parameters']['jsCode'] = js

# Save back to n8n
update_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}
res_put = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=update_payload)
print("Updated n8n status:", res_put.status_code)
