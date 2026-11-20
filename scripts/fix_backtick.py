with open(r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\scripts\schema_driven_classifier.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, line in enumerate(lines):
    if 'Here is our store location!' in line:
        print(f"Line {i+1}: {repr(line)}")
        # Fix the line by wrapping it in backticks
        lines[i] = '    fastOutput = `Here is our store location! 🏪\\n\\n📍 *Flagship Outlet (Wisma City Explorer)*\\n🏠 Wisma City Explorer, No. D13-3A, Jalan Persiaran Utama S2-1, Seremban 2, 70300 Seremban, Negeri Sembilan\\n⏰ 10:00 AM - 10:00 PM Daily\\n📞 +606-601-6110\\n🗺️ Google Maps: https://maps.google.com/?q=Wisma+City+Explorer+Seremban+2\\n\\nReply *Sign up* anytime to get your digital pass and earn points on your visit! ✨`;\n'

with open(r'c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\scripts\schema_driven_classifier.js', 'w', encoding='utf-8') as f:
    f.writelines(lines)

print("Saved fixed lines!")
