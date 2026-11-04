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
from PIL import Image, ImageDraw, ImageFont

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
    # Outer bright badge ring (light green / teal)
    ring_radius = r
    draw.ellipse([cx - ring_radius, cy - ring_radius, cx + ring_radius, cy + ring_radius], fill=(34, 197, 94))
    
    # Outer dotted stitch
    draw_dotted_circle(draw, cx, cy, ring_radius - 2, (254, 240, 138), dots=28, dot_radius=1.5)

    # Inner bright yellow smiley coin
    coin_radius = r * 0.76
    draw.ellipse([cx - coin_radius, cy - coin_radius, cx + coin_radius, cy + coin_radius], fill=(250, 204, 21), outline=(234, 179, 8), width=2)

    # Playful curved happy closed eyes (arcs like ^ ^)
    eye_offset_x = coin_radius * 0.35
    eye_y = cy - coin_radius * 0.15
    eye_size = coin_radius * 0.22
    eye_color = (220, 38, 38) # reddish playful line
    
    # Left eye arch
    draw.arc([cx - eye_offset_x - eye_size, eye_y - eye_size, cx - eye_offset_x + eye_size, eye_y + eye_size], start=200, end=340, fill=eye_color, width=3)
    # Right eye arch
    draw.arc([cx + eye_offset_x - eye_size, eye_y - eye_size, cx + eye_offset_x + eye_size, eye_y + eye_size], start=200, end=340, fill=eye_color, width=3)

    # Big cheerful open smile
    mouth_w = coin_radius * 0.55
    mouth_h = coin_radius * 0.38
    mouth_box = [cx - mouth_w, cy - coin_radius * 0.1, cx + mouth_w, cy + mouth_h]
    draw.arc(mouth_box, start=20, end=160, fill=eye_color, width=3)

def render_stamp_card(
    brand_name: str = "LOYALTY",
    member_name: str = "Valued Member",
    member_id: str = "",
    current_stamps: int = 0,
    target_stamps: int = 10,
    reward_text: str = "BUY 10, GET 1 FREE",
    primary_color_hex: str = "#064e3b",
    accent_color_hex: str = "#f59e0b",
    card_bg_hex: str = "#064e3b"
) -> io.BytesIO:
    """
    Renders an authentic, vibrant WHAMP-style loyalty stamp card.
    100% Brand-Neutral & Dynamically Themed.
    """
    # 1. Dimensions matching compact WhatsApp bubble (16:9 rounded card)
    width = 820
    height = 460

    card_bg = hex_to_rgb(card_bg_hex, (6, 78, 59))
    white = (255, 255, 255)

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 2. Outer Soft White Border & Card Body
    corner_radius = 28
    draw.rounded_rectangle([0, 0, width, height], radius=corner_radius, fill=card_bg)

    # 3. Typography
    font_brand = get_font(34, bold=True)
    font_sub = get_font(20, bold=True)
    font_footer = get_font(19, bold=True)

    # Header: Brand & LOYALTY CARD
    draw.text((45, 36), brand_name.upper(), fill=white, font=font_brand)
    draw.text((45, 78), "LOYALTY CARD", fill=white, font=font_sub)

    # 4. Stamp Grid Layout (5 items x 2 rows)
    cols = 5
    rows = math.ceil(target_stamps / cols)
    
    grid_start_x = 95
    grid_start_y = 175
    spacing_x = 158
    spacing_y = 125
    radius = 48

    # Empty slot colors (shaded teal/moss circle + dotted golden stitch)
    slot_fill = (
        min(255, card_bg[0] + 35),
        min(255, card_bg[1] + 45),
        min(255, card_bg[2] + 35)
    )
    dotted_stitch_color = (234, 179, 8) # warm yellow-gold dots

    current = max(0, min(current_stamps, target_stamps))

    for i in range(target_stamps):
        r_idx = i // cols
        c_idx = i % cols
        cx = grid_start_x + (c_idx * spacing_x)
        cy = grid_start_y + (r_idx * spacing_y)

        if i < current:
            # Active Completed Stamp: Alive, bright smiley badge
            draw_happy_stamp(draw, cx, cy, radius, hex_to_rgb(accent_color_hex), card_bg)
        else:
            # Open Slot: Shaded circle + dotted yellow/gold outline (Exactly like Pic 2)
            draw.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=slot_fill)
            draw_dotted_circle(draw, cx, cy, radius - 1, dotted_stitch_color, dots=22, dot_radius=1.8)

    # 5. Footer: Reward Text on Left, Member Name on Right
    footer_y = height - 52
    draw.text((45, footer_y), reward_text.upper(), fill=white, font=font_footer)

    name_str = member_name.upper()
    # Measure right alignment
    try:
        bbox = draw.textbbox((0, 0), name_str, font=font_footer)
        text_w = bbox[2] - bbox[0]
    except Exception:
        text_w = len(name_str) * 11
    draw.text((width - 45 - text_w, footer_y), name_str, fill=white, font=font_footer)

    # Convert to RGB BytesIO
    output = io.BytesIO()
    img.convert("RGB").save(output, format="PNG", quality=95)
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
    Renders an elegant, minimalist Member QR Pass Card:
    - Zero mock/cutlery logos.
    - True CRM Brand Title & Member Identity.
    - Centered, high-contrast scannable QR code.
    """
    import qrcode

    width = 540
    height = 680

    white = (255, 255, 255)
    black = (17, 24, 39)
    gray_text = (107, 114, 128)
    lower_bg = hex_to_rgb(badge_bg, (243, 244, 246))

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Rounded card canvas
    corner_radius = 28
    draw.rounded_rectangle([0, 0, width, height], radius=corner_radius, fill=white)

    # 1. Header (Clean text only: Real Brand Name & Member Fullname)
    header_h = 170

    font_brand = get_font(30, bold=True)
    font_member = get_font(20, bold=True)
    font_sub = get_font(15, bold=False)

    brand_str = str(brand_name).upper().strip()
    try:
        bbox = draw.textbbox((0, 0), brand_str, font=font_brand)
        bw = bbox[2] - bbox[0]
    except Exception:
        bw = len(brand_str) * 16
    draw.text(((width - bw) / 2, 42), brand_str, fill=black, font=font_brand)

    # Member Name (Centered under brand)
    name_str = f"MEMBER: {str(member_name).upper().strip()}"
    try:
        bbox_n = draw.textbbox((0, 0), name_str, font=font_member)
        nw = bbox_n[2] - bbox_n[0]
    except Exception:
        nw = len(name_str) * 11
    draw.text(((width - nw) / 2, 88), name_str, fill=(31, 41, 55), font=font_member)

    # Subtitle / Hint
    hint_str = "SHOW AT COUNTER TO SCAN"
    try:
        bbox_h = draw.textbbox((0, 0), hint_str, font=font_sub)
        hw = bbox_h[2] - bbox_h[0]
    except Exception:
        hw = len(hint_str) * 8
    draw.text(((width - hw) / 2, 122), hint_str, fill=gray_text, font=font_sub)

    # 2. Bottom QR Section (Clean framed panel)
    draw.rectangle([0, header_h, width, height], fill=lower_bg)

    # Round the card overall (crop with rounded mask)
    mask = Image.new("L", (width, height), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle([0, 0, width, height], radius=corner_radius, fill=255)

    # 3. Generate QR Code using python-qrcode
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")

    # Center QR code nicely in lower panel
    qr_size = 400
    qr_resized = qr_img.resize((qr_size, qr_size), Image.Resampling.LANCZOS)
    qr_x = int((width - qr_size) / 2)
    qr_y = int(header_h + ((height - header_h) - qr_size) / 2) - 10

    # Paste QR Code
    img.paste(qr_resized, (qr_x, qr_y))

    # Optional ID at bottom
    if member_id:
        id_str = f"ID: {member_id}"
        font_id = get_font(14, bold=False)
        try:
            bbox_id = draw.textbbox((0, 0), id_str, font=font_id)
            iw = bbox_id[2] - bbox_id[0]
        except Exception:
            iw = len(id_str) * 8
        draw.text(((width - iw) / 2, height - 26), id_str, fill=gray_text, font=font_id)

    # Apply rounded mask
    final_img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    final_img.paste(img, (0, 0), mask=mask)

    # Convert to RGB BytesIO
    output = io.BytesIO()
    final_img.convert("RGB").save(output, format="PNG", quality=95)
    output.seek(0)
    return output

