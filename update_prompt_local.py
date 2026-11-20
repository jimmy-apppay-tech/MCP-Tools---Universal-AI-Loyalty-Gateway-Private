with open('prompt_Loyalty_Agent.txt', 'r', encoding='utf-8') as f:
    text = f.read()

old_inst = "- Locked fields (e.g. Birthday, Phone Number): If non-editable (`editable: 0`), inform customer that the field is locked in our system and cannot be changed online."
new_inst = "- Locked / Non-editable fields (e.g. Birthday, Phone Number): For account security, locked fields cannot be edited directly in chat. If a customer asks to change or update a locked field, kindly explain this and direct/refer them to our Customer Support / Feedback Form (Form #113) with the link:\n  \"For account security, your [Field Name] is protected and cannot be changed directly in chat. Please submit an official change request via our Customer Support / Feedback Form: https://oasis.member.app360.my/tabs/form/113 📝\""

if old_inst in text:
    with open('prompt_Loyalty_Agent.txt', 'w', encoding='utf-8') as f:
        f.write(text.replace(old_inst, new_inst))
    print('Updated local prompt_Loyalty_Agent.txt')
else:
    print('Already updated or not found')
