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


def draw_laurel_sprig(draw: ImageDraw.ImageDraw, cx: float, cy: float, color: tuple, scale: float = 1.0):
    """Draws elegant botanical olive sprigs flanking the card header."""
    for side in (-1, 1):
        stem_pts = []
        for t in range(24):
            frac = t / 23.0
            x = cx + side * (frac * 110 * scale)
            y = cy - math.sin(frac * math.pi * 0.75) * (30 * scale)
            stem_pts.append((x, y))
        for j in range(len(stem_pts) - 1):
            draw.line([stem_pts[j], stem_pts[j+1]], fill=color, width=max(2, int(2.5 * scale)))
        
        for idx in [4, 8, 12, 16, 20]:
            lx, ly = stem_pts[idx]
            lw = 6 * scale
            lh = 14 * scale
            draw.ellipse([lx - lw, ly - lh, lx + lw, ly + lh], fill=color)


def draw_dashed_voucher_box(draw: ImageDraw.ImageDraw, x0: float, y0: float, x1: float, y1: float, radius: float, color: tuple, dash_len: int = 8, gap_len: int = 6, width: int = 2):
    """Draws a dashed rectangular stitch frame inside the coupon."""
    x = x0 + radius
    while x <= x1 - radius:
        draw.line([(x, y0), (min(x + dash_len, x1 - radius), y0)], fill=color, width=width)
        x += dash_len + gap_len
    x = x0 + radius
    while x <= x1 - radius:
        draw.line([(x, y1), (min(x + dash_len, x1 - radius), y1)], fill=color, width=width)
        x += dash_len + gap_len
    y = y0 + radius
    while y <= y1 - radius:
        draw.line([(x0, y), (x0, min(y + dash_len, y1 - radius))], fill=color, width=width)
        y += dash_len + gap_len
    y = y0 + radius
    while y <= y1 - radius:
        draw.line([(x1, y), (x1, min(y + dash_len, y1 - radius))], fill=color, width=width)
        y += dash_len + gap_len


def render_voucher_card(
    brand_name: str = "OASIS",
    voucher_title: str = "SAMPLE CASH VOUCHER",
    voucher_value: str = "RM 1.00",
    voucher_code: str = "WWTRWNJHSDS",
    subtitle: str = "ON YOUR NEXT ORDER",
    expires_at: str = "4 Dec 2026",
    member_name: str = "Valued Member",
    primary_color_hex: str = "#1B4D3E",
    accent_color_hex: str = "#D97706",
    voucher_img_data: Optional[bytes] = None
) -> io.BytesIO:
    """
    Renders an upscale, high-converting digital voucher card (WHAMP-style ticket / coupon).
    Includes ticket cutout punch notches, dashed stitching, dynamic brand typography,
    prominent voucher code button, and optional CRM-fetched dynamic photo.
    """
    width = 760
    height = 760

    primary_color = hex_to_rgb(primary_color_hex, (27, 77, 62))
    accent_color = hex_to_rgb(accent_color_hex, (217, 119, 6))
    cream_bg = (250, 249, 244)
    canvas_bg = (244, 245, 240)
    white = (255, 255, 255)
    border_dark = primary_color
    text_dark = primary_color
    text_muted = (100, 116, 139)
    pill_bg = (241, 246, 242)

    img = Image.new("RGB", (width, height), canvas_bg)
    draw = ImageDraw.Draw(img)

    # 1. Main Cream Coupon Body
    margin = 24
    c_x0, c_y0 = margin, margin
    c_x1, c_y1 = width - margin, height - margin
    corner_r = 28
    draw.rounded_rectangle([c_x0, c_y0, c_x1, c_y1], radius=corner_r, fill=cream_bg, outline=border_dark, width=6)

    # 2. Inward Ticket Punch Notches (ticket style)
    notch_y = height // 2
    notch_r = 26
    draw.ellipse([c_x0 - notch_r, notch_y - notch_r, c_x0 + notch_r, notch_y + notch_r], fill=canvas_bg, outline=border_dark, width=6)
    draw.ellipse([c_x1 - notch_r, notch_y - notch_r, c_x1 + notch_r, notch_y + notch_r], fill=canvas_bg, outline=border_dark, width=6)

    # 3. Dashed Stitched Inner Border
    inner_m = 48
    draw_dashed_voucher_box(draw, inner_m, inner_m, width - inner_m, height - inner_m, radius=18, color=(167, 196, 178), dash_len=8, gap_len=6, width=2)

    # 4. Typography
    font_brand = get_font(22, bold=True)
    font_stars = get_font(18, bold=True)
    font_btn = get_font(24, bold=True)
    font_pill_lbl = get_font(14, bold=False)
    font_pill_val = get_font(17, bold=True)

    # Top Brand Header
    draw.text((width // 2, 76), brand_name.upper(), fill=text_dark, font=font_brand, anchor="mm")
    draw.text((width // 2, 102), "\u2726   \u2726   \u2726", fill=accent_color, font=font_stars, anchor="mm")

    if voucher_img_data:
        # Layout WITH CRM Photo
        try:
            raw_photo = Image.open(io.BytesIO(voucher_img_data)).convert("RGB")
            photo_w, photo_h = 440, 215
            fitted = ImageOps.fit(raw_photo, (photo_w, photo_h), method=Image.Resampling.LANCZOS)
            
            p_mask = Image.new("L", (photo_w, photo_h), 0)
            p_mask_draw = ImageDraw.Draw(p_mask)
            p_mask_draw.rounded_rectangle([0, 0, photo_w, photo_h], radius=16, fill=255)
            
            photo_x = (width - photo_w) // 2
            photo_y = 126
            img.paste(fitted, (photo_x, photo_y), p_mask)
            draw.rounded_rectangle([photo_x, photo_y, photo_x + photo_w, photo_y + photo_h], radius=16, outline=border_dark, width=2)
        except Exception:
            pass

        val_header = f"{voucher_value} OFF" if ("RM" in voucher_value or "%" in voucher_value) else voucher_title
        draw.text((width // 2, 385), val_header.upper(), fill=text_dark, font=get_font(38, bold=True), anchor="mm")
        
        ribbon_w = 340
        ribbon_h = 36
        rx = (width - ribbon_w) // 2
        ry = 414
        draw.rounded_rectangle([rx, ry, rx + ribbon_w, ry + ribbon_h], radius=18, fill=primary_color)
        draw.text((width // 2, ry + ribbon_h // 2), subtitle.upper(), fill=white, font=get_font(16, bold=True), anchor="mm")
    else:
        # Layout WITHOUT Photo: Botanical Laurels & Bold Discount
        draw_laurel_sprig(draw, width // 2, 185, color=(140, 175, 150), scale=1.3)
        
        draw.text((width // 2, 230), voucher_value, fill=text_dark, font=get_font(68, bold=True), anchor="mm")
        draw.text((width // 2, 292), "OFF", fill=text_dark, font=get_font(34, bold=True), anchor="mm")

        ribbon_w = 380
        ribbon_h = 40
        rx = (width - ribbon_w) // 2
        ry = 340
        draw.rounded_rectangle([rx, ry, rx + ribbon_w, ry + ribbon_h], radius=20, fill=primary_color)
        sub_text = subtitle.upper() if subtitle else "ON YOUR NEXT ORDER"
        draw.text((width // 2, ry + ribbon_h // 2), sub_text, fill=white, font=get_font(18, bold=True), anchor="mm")

    # 5. Prominent Action Button: [ CODE: WWTRWNJHSDS ]
    btn_w = 420
    btn_h = 58
    btn_x = (width - btn_w) // 2
    btn_y = 485
    draw.rounded_rectangle([btn_x, btn_y, btn_x + btn_w, btn_y + btn_h], radius=29, fill=primary_color)
    btn_text = f"CODE: {voucher_code}" if voucher_code else "REDEEM AT CASHIER"
    draw.text((width // 2, btn_y + btn_h // 2), btn_text, fill=white, font=font_btn, anchor="mm")

    # 6. Bottom Information Shelf (2 Clean Rounded Pills like Pic 2)
    shelf_y = 575
    shelf_pill_w = 265
    shelf_pill_h = 76
    gap = 25
    
    pill1_x = (width - (shelf_pill_w * 2 + gap)) // 2
    pill2_x = pill1_x + shelf_pill_w + gap

    # Left Pill: Member Exclusive
    draw.rounded_rectangle([pill1_x, shelf_y, pill1_x + shelf_pill_w, shelf_y + shelf_pill_h], radius=16, fill=pill_bg, outline=(215, 230, 218), width=1)
    draw.text((pill1_x + shelf_pill_w // 2, shelf_y + 24), "MEMBER EXCLUSIVE", fill=text_muted, font=font_pill_lbl, anchor="mm")
    draw.text((pill1_x + shelf_pill_w // 2, shelf_y + 49), member_name[:16].upper(), fill=text_dark, font=font_pill_val, anchor="mm")

    # Right Pill: Expiry Date
    draw.rounded_rectangle([pill2_x, shelf_y, pill2_x + shelf_pill_w, shelf_y + shelf_pill_h], radius=16, fill=pill_bg, outline=(215, 230, 218), width=1)
    draw.text((pill2_x + shelf_pill_w // 2, shelf_y + 24), "VALID UNTIL", fill=text_muted, font=font_pill_lbl, anchor="mm")
    draw.text((pill2_x + shelf_pill_w // 2, shelf_y + 49), expires_at.upper(), fill=text_dark, font=font_pill_val, anchor="mm")

    # Disclaimer Footer
    draw.text((width // 2, height - 42), "Present this digital voucher to cashier upon checkout", fill=text_muted, font=get_font(13, bold=False), anchor="mm")

    # Save to PNG BytesIO
    output = io.BytesIO()
    img.save(output, format="PNG", quality=95)
    output.seek(0)
    return output
