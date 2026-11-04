# Digital Member Pass & Stamp Card Delivery Skill Guide

### Core Policy
1. Member QR Pass:
   - Triggered when member asks for QR, barcode, pass, or counter check-in.
   - Call `get_member_profile` to ensure account is verified.
   - Output format MUST start with:
     `[MEDIA_IMAGE: <gatewayBaseUrl>/api/member_qr/<phone>.png]`
   - Caption: "Here is your member QR pass, <name>! Show this at the counter to scan."

2. Stamp Card (Chop Card):
   - Triggered when member asks for stamps, chop card, or progress.
   - Output format MUST start with:
     `[MEDIA_IMAGE: <gatewayBaseUrl>/api/stamp_card/<phone>.png]`
   - Caption: "Here is your digital stamp card! Keep collecting stamps to unlock rewards!"

3. Strict Rule:
   - NEVER reply with plain text only when cards are requested. Always include the `[MEDIA_IMAGE: ...]` tag so WhatsApp delivers the visual asset.
