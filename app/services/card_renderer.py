"""
Universal Loyalty Visual Card Renderer (Alive, Playful WHAMP-Style)
100% Brand-Neutral and Plug-and-Play:
- Aspect ratio, bold typography, shaded coin slots, dotted stamp outlines, and playful badges.
- All colors and brand text are passed dynamically from tenant config.
"""

import io
import math
import os
from typing import Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageOps

# Load crisp system fonts if available, otherwise fallback
def get_font(size: int, bold: bool = False):
    font_names = ["arialbd.ttf" if bold else "arial.ttf", "segoeuib.ttf" if bold else "segoeui.ttf"]
    for name in font_names:
        font_path = os.path.join(r"C:\Windows\Fonts", name)
        if os.path.exists(font_path):
            try:
                return ImageFont.truetype(font_path, size)
            except Exception:
                pass
    return ImageFont.load_default()

def hex_to_rgb(hex_code: str, default: Tuple[int, int, int] = (6, 78, 59)) -> Tuple[int, int, int]:
    hex_code = str(hex_code).lstrip("#")
    if len(hex_code) == 6:
        try:
            return tuple(int(hex_code[i:i+2], 16) for i in (0, 2, 4))
        except Exception:
            return default
    return default

def draw_dotted_circle(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color: tuple, dots: int = 24, dot_radius: float = 1.8):
    for i in range(dots):
        angle = (2 * math.pi / dots) * i
        x = cx + r * math.cos(angle)
        y = cy + r * math.sin(angle)
        draw.ellipse([x - dot_radius, y - dot_radius, x + dot_radius, y + dot_radius], fill=color)

def draw_happy_stamp(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, accent_color: tuple, bg_color: tuple):
    # Outer bright badge ring (light green / emerald)
    ring_radius = r
    draw.ellipse([cx - ring_radius, cy - ring_radius, cx + ring_radius, cy + ring_radius], fill=(16, 185, 129))
    
    # Outer dotted stitch
    draw_dotted_circle(draw, cx, cy, ring_radius - 2, (254, 240, 138), dots=24, dot_radius=1.5)

    # Inner bright yellow coin
    coin_radius = r * 0.78
    draw.ellipse([cx - coin_radius, cy - coin_radius, cx + coin_radius, cy + coin_radius], fill=(250, 204, 21), outline=(234, 179, 8), width=2)

    # Playful curved happy closed eyes
    eye_offset_x = coin_radius * 0.35
    eye_y = cy - coin_radius * 0.15
    eye_size = coin_radius * 0.22
    eye_color = (180, 83, 9)
    
    draw.arc([cx - eye_offset_x - eye_size, eye_y - eye_size, cx - eye_offset_x + eye_size, eye_y + eye_size], start=200, end=340, fill=eye_color, width=3)
    draw.arc([cx + eye_offset_x - eye_size, eye_y - eye_size, cx + eye_offset_x + eye_size, eye_y + eye_size], start=200, end=340, fill=eye_color, width=3)

    # Big cheerful open smile
    mouth_w = coin_radius * 0.55
    mouth_h = coin_radius * 0.38
    mouth_box = [cx - mouth_w, cy - coin_radius * 0.1, cx + mouth_w, cy + mouth_h]
    draw.arc(mouth_box, start=20, end=160, fill=eye_color, width=3)

def create_circular_icon(img_data: bytes, diam: int) -> Image.Image:
    """Cropped and masked fixed circular stamp image."""
    raw_img = Image.open(io.BytesIO(img_data)).convert("RGBA")
    fitted = ImageOps.fit(raw_img, (diam, diam), method=Image.Resampling.LANCZOS)
    
    mask = Image.new("L", (diam, diam), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.ellipse((0, 0, diam, diam), fill=255)
    
    circular = Image.new("RGBA", (diam, diam), (0, 0, 0, 0))
    circular.paste(fitted, (0, 0), mask)
    
    # Outer crisp ring border around the circular photo
    icon_draw = ImageDraw.Draw(circular)
    icon_draw.ellipse((0, 0, diam - 1, diam - 1), outline=(16, 185, 129), width=3)
    return circular

def render_stamp_card(
    brand_name: str = "LOYALTY",
    member_name: str = "Valued Member",
    member_id: str = "",
    current_stamps: int = 0,
    target_stamps: int = 10,
    reward_text: str = "BUY 10, GET 1 FREE",
    primary_color_hex: str = "#064e3b",
    accent_color_hex: str = "#f59e0b",
    card_bg_hex: str = "#FFFFFF",
    stamp_img_data: Optional[bytes] = None
) -> io.BytesIO:
    """
    Renders a clean, high-contrast white-background loyalty stamp card.
    Fixed round shape stamp photos dynamically fetched from CRM.
    """
    width = 820
    height = 460

    # 1. White Background Canvas & Theme Palette
    card_bg = (255, 255, 255)
    border_color = (226, 232, 240)       # Slate 200 border
    text_dark = (15, 23, 42)              # Slate 900 primary text
    text_muted = (100, 116, 139)          # Slate 500 subtext
    slot_bg = (248, 250, 252)             # Slate 50 empty slot
    slot_border = (203, 213, 225)         # Slate 300 empty slot border
    dotted_stitch_color = (148, 163, 184) # Slate 400 dotted outline

    # Crisp white card canvas
    img = Image.new("RGBA", (width, height), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)

    # 2. Outer Rounded Card Body with subtle slate border
    corner_radius = 28
    draw.rounded_rectangle([0, 0, width - 1, height - 1], radius=corner_radius, fill=card_bg, outline=border_color, width=2)

    # 3. Typography
    font_brand = get_font(32, bold=True)
    font_sub = get_font(18, bold=True)
    font_footer = get_font(18, bold=True)
    font_num = get_font(18, bold=True)

    # Header: Brand & LOYALTY STAMP CARD
    draw.text((45, 36), brand_name.upper(), fill=text_dark, font=font_brand)
    draw.text((45, 76), "LOYALTY STAMP CARD", fill=text_muted, font=font_sub)

    # 4. Stamp Grid Layout (5 items x 2 rows)
    cols = 5
    rows = math.ceil(target_stamps / cols)
    
    grid_start_x = 95
    grid_start_y = 175
    spacing_x = 158
    spacing_y = 125
    radius = 48
    diam = int(radius * 1.84) # 88px fixed circular badge

    stamp_icon: Optional[Image.Image] = None
    if stamp_img_data:
        try:
            stamp_icon = create_circular_icon(stamp_img_data, diam)
        except Exception:
            stamp_icon = None

    current = max(0, min(current_stamps, target_stamps))

    for i in range(target_stamps):
        r_idx = i // cols
        c_idx = i % cols
        cx = grid_start_x + (c_idx * spacing_x)
        cy = grid_start_y + (r_idx * spacing_y)

        if i < current:
            if stamp_icon:
                # Fixed circular photo from stamp reward
                icon_w, icon_h = stamp_icon.size
                img.paste(stamp_icon, (int(cx - icon_w // 2), int(cy - icon_h // 2)), stamp_icon)
                
                # Active verified check badge on bottom right of the stamp
                badge_r = 12
                bx = cx + radius * 0.55
                by = cy + radius * 0.55
                draw.ellipse([bx - badge_r, by - badge_r, bx + badge_r, by + badge_r], fill=(16, 185, 129), outline=(255, 255, 255), width=2)
                draw.line([bx - 5, by, bx - 2, by + 4, bx + 5, by - 4], fill=(255, 255, 255), width=2)
            else:
                # Cheerful fallback happy stamp if image is loading/offline
                draw_happy_stamp(draw, cx, cy, radius, hex_to_rgb(accent_color_hex), card_bg)
        else:
            # Clean Open Slot: Soft Slate Circle + Dotted Stitching + Step Number
            draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=slot_bg, outline=slot_border, width=1)
            draw_dotted_circle(draw, cx, cy, radius - 2, dotted_stitch_color, dots=20, dot_radius=1.6)
            
            num_str = str(i + 1)
            draw.text((cx - 5, cy - 10), num_str, fill=dotted_stitch_color, font=font_num)

    # 5. Footer: Reward Text on Left, Member Name on Right
    footer_y = height - 52
    draw.text((45, footer_y), reward_text.upper(), fill=text_dark, font=font_footer)

    name_str = member_name.upper()
    try:
        bbox = draw.textbbox((0, 0), name_str, font=font_footer)
        text_w = bbox[2] - bbox[0]
    except Exception:
        text_w = len(name_str) * 11
    draw.text((width - 45 - text_w, footer_y), name_str, fill=text_dark, font=font_footer)

    # Save as PNG BytesIO
    output = io.BytesIO()
    img.save(output, format="PNG", quality=95)
    output.seek(0)
    return output


def render_member_qr_badge(
    brand_name: str = "LOYALTY",
    member_name: str = "Valued Member",
    member_id: str = "10001",
    qr_data: str = "https://qrc.tf/r/default",
    header_bg: str = "#FFFFFF",
    badge_bg: str = "#F3F4F6"
) -> io.BytesIO:
    """
    Renders an elegant, high-contrast, table-tent / counter card member pass badge.
    Clean white upper area with brand & member name, high-resolution QR in center,
    and footer showing the Member ID.
    """
    import qrcode

    width = 720
    height = 920

    # 1. Colors
    white = (255, 255, 255)
    slate_dark = (15, 23, 42)       # Slate 900
    slate_muted = (71, 85, 105)     # Slate 600
    card_bg = (248, 250, 252)       # Slate 50
    border_color = (226, 232, 240)  # Slate 200

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 2. Outer Card Body (Rounded with soft border)
    corner_radius = 32
    draw.rounded_rectangle([0, 0, width, height], radius=corner_radius, fill=white, outline=border_color, width=2)

    # 3. Typography
    font_brand = get_font(36, bold=True)
    font_sub = get_font(20, bold=True)
    font_name = get_font(28, bold=True)
    font_id = get_font(22, bold=True)
    font_hint = get_font(18, bold=False)

    # 4. Header: Brand & Pass Title
    draw.text((50, 48), brand_name.upper(), fill=slate_dark, font=font_brand)
    draw.text((50, 94), "DIGITAL MEMBER PASS", fill=slate_muted, font=font_sub)

    # Header Divider Line
    draw.line([(50, 140), (width - 50, 140)], fill=border_color, width=2)

    # 5. Member Details Header
    draw.text((50, 168), member_name.upper(), fill=slate_dark, font=font_name)
    id_label = f"MEMBER ID: #{member_id}"
    draw.text((50, 208), id_label, fill=slate_muted, font=font_id)

    # 6. Generate Crisp High-Res QR Code
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=12,
        border=0
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")

    # Resize QR to standard target size (e.g. 480x480)
    qr_target_size = 460
    qr_img = qr_img.resize((qr_target_size, qr_target_size), Image.Resampling.NEAREST)

    # White QR background container with subtle border
    qr_box_padding = 24
    qr_box_size = qr_target_size + (qr_box_padding * 2)
    qr_box_x = (width - qr_box_size) // 2
    qr_box_y = 265
    draw.rounded_rectangle(
        [qr_box_x, qr_box_y, qr_box_x + qr_box_size, qr_box_y + qr_box_size],
        radius=20,
        fill=white,
        outline=border_color,
        width=2
    )

    # Paste QR Code into center of container
    qr_paste_x = qr_box_x + qr_box_padding
    qr_paste_y = qr_box_y + qr_box_padding
    img.paste(qr_img, (qr_paste_x, qr_paste_y), qr_img)

    # 7. Scan Instruction Footer
    footer_text = "Scan at cashier counter to earn points & redeem rewards"
    try:
        bbox = draw.textbbox((0, 0), footer_text, font=font_hint)
        text_w = bbox[2] - bbox[0]
    except Exception:
        text_w = len(footer_text) * 9
    draw.text(((width - text_w) // 2, height - 70), footer_text, fill=slate_muted, font=font_hint)

    # Convert to RGB BytesIO
    output = io.BytesIO()
    img.convert("RGB").save(output, format="PNG", quality=95)
    output.seek(0)
    return output
