with open('clf_code_current.js', 'r', encoding='utf-8') as f:
    code = f.read()

old_block = """  if (key === 'birthday' || field.type === 'date') {
    const validDob = parseAndValidateBirthday(trimmed);
    if (validDob) return { ok: true, val: validDob };
    return { ok: false, err: `Please provide a valid calendar birthday in *DD/MM/YYYY* format (e.g. 20/02/2000). 🎂` };
  }"""

new_block = """  if (key === 'birthday' || field.type === 'date') {
    // Smart FAQ & Objection Intercept (e.g. "Why need my birthday?", "Kenapa nak birthday?", "Why?")
    const isBirthdayQuestionOrObjection = /[?]/i.test(trimmed) ||
      /^(?:why|how|what|kenapa|mengapa|apa|sebab|pasal|for\\s*what)\\b/i.test(trimmed) ||
      /(?:need|collect|ask|simpan|minta|nak|guna|use)\\s+(?:my|the|for)?\\s*(?:birthday|birthdate|dob|tarikh\\s*lahir|bday)/i.test(trimmed);

    if (isBirthdayQuestionOrObjection) {
      return {
        ok: false,
        err: `We ask for your birthday so Oasis can automatically credit your *free birthday treats & vouchers* during your birthday month! 🎂🎁✨\\n\\n_(We only use this to send you rewards and never share your details)._\\n\\nTo receive your birthday rewards, just reply with your birth date (e.g. *20/02/1998*):`
      };
    }

    const validDob = parseAndValidateBirthday(trimmed);
    if (validDob) return { ok: true, val: validDob };
    return { ok: false, err: `Please provide a valid calendar birthday in *DD/MM/YYYY* format (e.g. 20/02/2000). 🎂` };
  }"""

if old_block in code:
    code = code.replace(old_block, new_block, 1)
    with open('clf_code_current.js', 'w', encoding='utf-8') as f:
        f.write(code)
    print("Updated clf_code_current.js successfully!")
else:
    print("Could not find old_block in clf_code_current.js")
