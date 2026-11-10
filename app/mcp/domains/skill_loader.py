import os
from typing import Dict, Any

SKILLS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "skills")

SCHEMA = {
    "name": "agent_get_skill_guide",
    "description": (
        "Retrieve targeted behavioral guides, validation rules, and business playbooks for complex flows. "
        "Skills available: 'redemption' (2FA PIN voucher claims), 'registration' (guest member onboarding), "
        "and 'cards' (visual pass and stamp card delivery)."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "skill": {
                "type": "string",
                "enum": ["redemption", "registration", "cards"],
                "description": "Name of the skill guide to load ('redemption', 'registration', 'cards')"
            }
        },
        "required": ["skill"]
    }
}

async def execute(skill: str, **kwargs) -> Dict[str, Any]:
    skill_clean = str(skill or "").strip().lower()
    file_path = os.path.join(SKILLS_DIR, f"{skill_clean}.md")
    
    if os.path.exists(file_path):
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
        return {
            "status": "success",
            "skill": skill_clean,
            "guide": content
        }
    
    return {
        "status": "not_found",
        "skill": skill_clean,
        "available_skills": ["redemption", "registration", "cards"],
        "message": f"Skill guide '{skill}' not found."
    }
