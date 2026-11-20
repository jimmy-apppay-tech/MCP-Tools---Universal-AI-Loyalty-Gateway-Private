with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/core/cache.py', 'r', encoding='utf-8') as f:
    text = f.read()

helper_code = '''    def set_phone_alias(self, sender_phone: str, registered_phone: str, ttl_seconds: int = 86400 * 365) -> None:
        """Map incoming sender phone (e.g. WhatsApp) to the registered member phone."""
        clean_sender = str(sender_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        clean_target = str(registered_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        if clean_sender and clean_target:
            self.set(f"phone_alias:{clean_sender}", clean_target, ttl_seconds=ttl_seconds)
            logger.info(f"Identity Link: Mapped sender {clean_sender} -> member {clean_target} (TTL {ttl_seconds}s)")

    def get_phone_alias(self, sender_phone: str) -> Optional[str]:
        """Resolve any linked member phone for the incoming sender phone."""
        clean_sender = str(sender_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        if not clean_sender:
            return None
        alias = self.get(f"phone_alias:{clean_sender}")
        return str(alias).strip() if alias else None

    def remove_phone_alias(self, sender_phone: str) -> None:
        """Remove linked alias mapping for a sender phone."""
        clean_sender = str(sender_phone).replace('+', '').replace('-', '').replace(' ', '').strip()
        if clean_sender:
            self.delete(f"phone_alias:{clean_sender}")
            logger.info(f"Identity Link: Removed alias for sender {clean_sender}")

'''

if 'def set_phone_alias' not in text:
    idx = text.rfind('# Global Singleton')
    if idx != -1:
        new_text = text[:idx] + helper_code + text[idx:]
        with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/core/cache.py', 'w', encoding='utf-8') as f:
            f.write(new_text)
        print('Successfully added phone alias methods to cache.py')
    else:
        print('Marker # Global Singleton not found!')
else:
    print('Methods already present!')
