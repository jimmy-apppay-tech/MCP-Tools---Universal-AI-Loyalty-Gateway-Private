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
    brand_name: str = "OASIS LOYALTY",
    member_name: str = "Valued Member",
    member_id: str = "10001",
    qr_data: str = "https://qrc.tf/r/default",
    header_bg: str = "#FFFFFF",
    badge_bg: str = "#F3F4F6",
    tier_name: str = "VIP Member",
    wallet_balance: float = 0.0,
    points: int = 0,
    cash_rebate: str = "RM 0.00",
    vouchers_count: int = 0,
    logo_path: Optional[str] = None
) -> io.BytesIO:
    """
    Renders the modern, minimalist Option B Counter Pass (Google Sans typography,
    prominent white QR pedestal with centered company emblem, unclipped square
    finder patterns for 100% hardware scanner accuracy, and cashier metrics shelf).
    """
    import qrcode

    W, H = 720, 960
    bg_color = (241, 244, 248)  # #f1f4f8 soft porcelain grey
    img = Image.new("RGBA", (W, H), bg_color)
    draw = ImageDraw.Draw(img)

    # 1. Fonts (Check local template fonts first, then system fallback)
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    font_dir = os.path.join(base_dir, "templates", "fonts")
    f_reg = os.path.join(font_dir, "GoogleSans-Regular.ttf")
    f_med = os.path.join(font_dir, "GoogleSans-Medium.ttf")
    f_bold = os.path.join(font_dir, "GoogleSans-Bold.ttf")

    if os.path.exists(f_bold):
        font_brand = ImageFont.truetype(f_bold, 14)
        font_name = ImageFont.truetype(f_bold, 38)
        font_tier = ImageFont.truetype(f_bold, 15)
        font_id = ImageFont.truetype(f_med, 14)
        font_stat_val = ImageFont.truetype(f_bold, 21)
        font_stat_lbl = ImageFont.truetype(f_med, 13)
        font_footer = ImageFont.truetype(f_med, 14)
    else:
        font_brand = get_font(14, bold=True)
        font_name = get_font(36, bold=True)
        font_tier = get_font(15, bold=True)
        font_id = get_font(14, bold=False)
        font_stat_val = get_font(21, bold=True)
        font_stat_lbl = get_font(13, bold=False)
        font_footer = get_font(14, bold=False)

    # 2. Header: Brand Text
    brand_text = (brand_name or "OASIS LOYALTY").upper()
    try:
        b_box = font_brand.getbbox(brand_text)
        b_w = b_box[2] - b_box[0]
    except Exception:
        b_w = len(brand_text) * 9
    draw.text(((W - b_w) // 2, 60), brand_text, fill=(100, 116, 139), font=font_brand)

    # Member Name
    m_name = member_name or "Valued Member"
    try:
        n_box = font_name.getbbox(m_name)
        n_w = n_box[2] - n_box[0]
    except Exception:
        n_w = len(m_name) * 20
    draw.text(((W - n_w) // 2, 85), m_name, fill=(15, 23, 42), font=font_name)

    # Tier badge + ID
    t_text = f"★ {tier_name or 'VIP Member'}"
    id_str = str(member_id)
    id_text = f"#{id_str.zfill(8) if id_str.isdigit() else id_str}"
    try:
        t_box = font_tier.getbbox(t_text)
        t_w = t_box[2] - t_box[0]
        id_box = font_id.getbbox(id_text)
        id_w = id_box[2] - id_box[0]
    except Exception:
        t_w = len(t_text) * 9
        id_w = len(id_text) * 8

    badge_pad_x = 14
    badge_pad_y = 5
    pill_w = t_w + (badge_pad_x * 2)
    pill_h = 28
    gap = 12
    total_w = pill_w + gap + id_w
    start_x = (W - total_w) // 2
    pill_y = 140

    draw.rounded_rectangle([start_x, pill_y, start_x + pill_w, pill_y + pill_h], radius=14, fill=(254, 243, 199), outline=(245, 158, 11), width=1)
    draw.text((start_x + badge_pad_x, pill_y + badge_pad_y - 1), t_text, fill=(180, 83, 9), font=font_tier)
    draw.text((start_x + pill_w + gap, pill_y + badge_pad_y), id_text, fill=(148, 163, 184), font=font_id)

    # 3. White QR Card Container (Shadow + Rounded Surface)
    card_w, card_h = 520, 520
    card_x = (W - card_w) // 2
    card_y = 195

    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle([card_x, card_y + 8, card_x + card_w, card_y + card_h + 8], radius=48, fill=(100, 116, 139, 45))
    img = Image.alpha_composite(img, shadow)
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=48, fill=(255, 255, 255), outline=(255, 255, 255), width=1)

    # 4. QR Code with Level H error correction (30% redundancy)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(qr_data)
    qr.make(fit=True)
    qr_matrix = qr.make_image(fill_color="black", back_color="white").convert("RGBA")

    qr_size = 456
    qr_matrix = qr_matrix.resize((qr_size, qr_size), Image.Resampling.NEAREST)
    qr_x = card_x + (card_w - qr_size) // 2
    qr_y = card_y + (card_h - qr_size) // 2
    img.paste(qr_matrix, (qr_x, qr_y))

    # Center Brand Emblem
    resolved_logo = logo_path or os.path.join(base_dir, "templates", "company_logo.png")
    if os.path.exists(resolved_logo):
        try:
            logo = Image.open(resolved_logo).convert("RGBA")
            l_diam = 86
            logo = logo.resize((l_diam, l_diam), Image.Resampling.LANCZOS)

            emblem_diam = l_diam + 8
            emblem = Image.new("RGBA", (emblem_diam, emblem_diam), (0, 0, 0, 0))
            e_draw = ImageDraw.Draw(emblem)
            e_draw.ellipse([0, 0, emblem_diam - 1, emblem_diam - 1], fill=(255, 255, 255))

            mask = Image.new("L", (l_diam, l_diam), 0)
            ImageDraw.Draw(mask).ellipse([0, 0, l_diam, l_diam], fill=255)
            emblem.paste(logo, (4, 4), mask)

            emb_x = card_x + (card_w - emblem_diam) // 2
            emb_y = card_y + (card_h - emblem_diam) // 2
            img.paste(emblem, (emb_x, emb_y), emblem)
        except Exception:
            pass

    # 5. Bottom Cashier Metrics Shelf (Wallet, Points, Vouchers)
    shelf_w, shelf_h = 520, 105
    shelf_x = (W - shelf_w) // 2
    shelf_y = 750

    draw.rounded_rectangle([shelf_x, shelf_y, shelf_x + shelf_w, shelf_y + shelf_h], radius=26, fill=(255, 255, 255, 225), outline=(255, 255, 255), width=1)
    col_w = shelf_w // 3

    # Col 1: Wallet Balance
    col1_cx = shelf_x + col_w // 2
    w_val = f"RM {wallet_balance:.2f}"
    try:
        w_box = font_stat_val.getbbox(w_val)
        w_w = w_box[2] - w_box[0]
    except Exception:
        w_w = len(w_val) * 12
    draw.text((col1_cx - w_w // 2, shelf_y + 24), w_val, fill=(15, 23, 42), font=font_stat_val)

    lbl1 = "Wallet Balance"
    try:
        lbl1_box = font_stat_lbl.getbbox(lbl1)
        lbl1_w = lbl1_box[2] - lbl1_box[0]
    except Exception:
        lbl1_w = len(lbl1) * 7
    draw.text((col1_cx - lbl1_w // 2, shelf_y + 58), lbl1, fill=(100, 116, 139), font=font_stat_lbl)

    # Divider 1
    d1_x = shelf_x + col_w
    draw.line([d1_x, shelf_y + 30, d1_x, shelf_y + 75], fill=(203, 213, 225), width=2)

    # Col 2: Points & Rebate
    col2_cx = shelf_x + col_w + col_w // 2
    p_val = f"{points} PTS"
    try:
        p_box = font_stat_val.getbbox(p_val)
        p_w = p_box[2] - p_box[0]
    except Exception:
        p_w = len(p_val) * 12
    draw.text((col2_cx - p_w // 2, shelf_y + 24), p_val, fill=(15, 23, 42), font=font_stat_val)

    lbl2 = f"Rebate {cash_rebate}"
    try:
        lbl2_box = font_stat_lbl.getbbox(lbl2)
        lbl2_w = lbl2_box[2] - lbl2_box[0]
    except Exception:
        lbl2_w = len(lbl2) * 7
    draw.text((col2_cx - lbl2_w // 2, shelf_y + 58), lbl2, fill=(100, 116, 139), font=font_stat_lbl)

    # Divider 2
    d2_x = shelf_x + col_w * 2
    draw.line([d2_x, shelf_y + 30, d2_x, shelf_y + 75], fill=(203, 213, 225), width=2)

    # Col 3: Active Vouchers
    col3_cx = shelf_x + col_w * 2 + col_w // 2
    v_val = f"{vouchers_count} Active"
    try:
        v_box = font_stat_val.getbbox(v_val)
        v_w = v_box[2] - v_box[0]
    except Exception:
        v_w = len(v_val) * 12
    draw.text((col3_cx - v_w // 2, shelf_y + 24), v_val, fill=(15, 23, 42), font=font_stat_val)

    lbl3 = "Voucher Ready"
    try:
        lbl3_box = font_stat_lbl.getbbox(lbl3)
        lbl3_w = lbl3_box[2] - lbl3_box[0]
    except Exception:
        lbl3_w = len(lbl3) * 7
    draw.text((col3_cx - lbl3_w // 2, shelf_y + 58), lbl3, fill=(100, 116, 139), font=font_stat_lbl)

    # 6. Footer Instruction
    footer_text = "Scan at counter to earn points & pay with wallet"
    try:
        foot_box = font_footer.getbbox(footer_text)
        foot_w = foot_box[2] - foot_box[0]
    except Exception:
        foot_w = len(footer_text) * 8
    dot_r = 4
    dot_gap = 10
    total_foot = (dot_r * 2) + dot_gap + foot_w
    foot_start = (W - total_foot) // 2
    foot_y = 890

    draw.ellipse([foot_start, foot_y + 5, foot_start + dot_r * 2, foot_y + 5 + dot_r * 2], fill=(16, 185, 129))
    draw.text((foot_start + dot_r * 2 + dot_gap, foot_y), footer_text, fill=(100, 116, 139), font=font_footer)

    output = io.BytesIO()
    img.convert("RGB").save(output, format="PNG", quality=95)
    output.seek(0)
    return output
