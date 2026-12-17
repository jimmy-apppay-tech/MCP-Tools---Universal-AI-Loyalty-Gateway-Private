# Digital Member Pass & Stamp Card Delivery Skill Guide

### Core Policy
1. Member QR Pass:
   - Triggered when member asks for QR, barcode, pass, or counter check-in.
   - Call `get_member_profile` to ensure account is verified.
   - Output format MUST start with:
     `[MEDIA_IMAGE: <qr_url or qr_scanner_token returned by the backend>]`
   - Caption: "Here is your member QR pass, <name>! Show this at the counter to scan."

2. Stamp Card (Chop Card):
   - Triggered when member asks for stamps, chop card, or progress.
   - Output format MUST start with:
     `[MEDIA_IMAGE: <stamp_card_image_url or stamp_card_url returned by the backend>]`
   - Caption: "Here is your digital stamp card! Keep collecting stamps to unlock rewards!"

3. Strict Rule:
   - NEVER reply with plain text only when cards are requested. Always include the `[MEDIA_IMAGE: ...]` tag so WhatsApp delivers the visual asset.
