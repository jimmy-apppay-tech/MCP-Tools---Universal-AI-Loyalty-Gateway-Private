# update_all_scheduled.py
import re

# Update HTML
html_paths = [
    r"c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\Documentation\implementation_plan.html",
    r"c:\Users\user\Desktop\Work\Work 3 - MCP for Admin Dashboard\Documentation\implementation_plan.html"
]

target_badge = '<span class="text-[11px] font-mono font-medium px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">Completed</span>'
new_badge = '<span class="text-[11px] font-mono font-medium px-2.5 py-1 rounded-full bg-blue-50 text-blue-700 border border-blue-200">Scheduled</span>'

for p in html_paths:
    with open(p, "r", encoding="utf-8") as f:
        html = f.read()
    html = html.replace(target_badge, new_badge)
    with open(p, "w", encoding="utf-8") as f:
        f.write(html)
    print("Updated HTML:", p)

# Update build_pdf_compact.py
pdf_script = r"c:\Users\user\Desktop\Work\Work 3 - MCP Tools - Universal AI Loyalty Gateway\scripts\build_pdf_compact.py"
with open(pdf_script, "r", encoding="utf-8") as f:
    pdf_code = f.read()

pdf_code = pdf_code.replace(
    "<font color='#059669'><b>Completed</b></font>",
    "<font color='#2563eb'><b>Scheduled</b></font>"
)

with open(pdf_script, "w", encoding="utf-8") as f:
    f.write(pdf_code)
print("Updated PDF script!")
