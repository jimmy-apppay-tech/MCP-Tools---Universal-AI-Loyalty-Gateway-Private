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
    brand_name: str = "OASIS LOYALTY",
    member_name: str = "Valued Member",
    member_id: str = "",
    current_stamps: int = 0,
    target_stamps: int = 10,
    reward_text: str = "FREE STAMPS",
    primary_color_hex: str = "#064e3b",
    accent_color_hex: str = "#f59e0b",
    card_bg_hex: str = "#FFFFFF",
    stamp_img_data: Optional[bytes] = None,
    tier_name: str = "VIP Member"
) -> io.BytesIO:
    """
    7:8 Vertical Size Stamp Card with 50:50 Split:
    - Upper 50%: Bebas Neue Title & Full uncropped CRM Photo (100% visible, no cutoff)
    - Lower 50%: Description, status pill & dynamic stamp chop grid (thick tick ✔)
    """
    S = 2
    W = 700 * S
    H = 800 * S
    half_h = H // 2

    # Base canvas
    img = Image.new("RGBA", (W, H), (241, 244, 248))
    draw = ImageDraw.Draw(img)

    # Card margins & pedestal
    m_x, m_y = 20 * S, 20 * S
    card_x1, card_y1 = m_x, m_y
    card_x2, card_y2 = W - m_x, H - m_y
    card_r = 32 * S

    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle([card_x1, card_y1 + 8*S, card_x2, card_y2 + 8*S], radius=card_r, fill=(100, 116, 139, 45))
    img = Image.alpha_composite(img, shadow)
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([card_x1, card_y1, card_x2, card_y2], radius=card_r, fill=(255, 255, 255), outline=(255, 255, 255), width=1)

    # Upper half tinted background
    upper_bg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    u_draw = ImageDraw.Draw(upper_bg)
    u_draw.rounded_rectangle([card_x1, card_y1, card_x2, half_h], radius=card_r, fill=(248, 250, 252))
    u_draw.rectangle([card_x1, half_h - card_r, card_x2, half_h], fill=(248, 250, 252))
    img = Image.alpha_composite(img, upper_bg)
    draw = ImageDraw.Draw(img)

    # 50:50 Divider line
    draw.line([card_x1, half_h, card_x2, half_h], fill=(226, 232, 240), width=2 * S)

    # Fonts
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    f_bebas = os.path.join(base_dir, "templates", "fonts", "BebasNeue-Regular.ttf")
    f_bold = os.path.join(base_dir, "templates", "fonts", "GoogleSans-Bold.ttf")
    f_reg = os.path.join(base_dir, "templates", "fonts", "GoogleSans-Regular.ttf")

    if os.path.exists(f_bebas):
        font_bebas_title = ImageFont.truetype(f_bebas, 38 * S)
        font_bebas_sub = ImageFont.truetype(f_bebas, 20 * S)
    else:
        font_bebas_title = get_font(38 * S, bold=True)
        font_bebas_sub = get_font(20 * S, bold=True)

    if os.path.exists(f_bold) and os.path.exists(f_reg):
        font_brand_sans = ImageFont.truetype(f_bold, 12 * S)
        font_desc_title = ImageFont.truetype(f_bold, 16 * S)
        font_desc_body = ImageFont.truetype(f_reg, 13 * S)
        font_slot_num = ImageFont.truetype(f_bold, 16 * S)
        font_status_pill = ImageFont.truetype(f_bold, 12 * S)
        font_footer = ImageFont.truetype(f_reg, 11 * S)
    else:
        font_brand_sans = get_font(12 * S, bold=True)
        font_desc_title = get_font(16 * S, bold=True)
        font_desc_body = get_font(13 * S, bold=False)
        font_slot_num = get_font(16 * S, bold=True)
        font_status_pill = get_font(12 * S, bold=True)
        font_footer = get_font(11 * S, bold=False)

    # -------------------------------------------------------------
    # UPPER HALF (Y: card_y1 to half_h) -> Photo + Bebas Neue Title
    # -------------------------------------------------------------
    u_pad_x = card_x1 + 24 * S
    u_w = card_x2 - card_x1 - 48 * S

    top_y = card_y1 + 18 * S
    draw.text((u_pad_x, top_y), (brand_name or "OASIS LOYALTY").upper(), fill=(100, 116, 139), font=font_brand_sans)

    m_tag = f"★ {member_name or 'Member'} (#{str(member_id).zfill(8) if str(member_id).isdigit() else member_id})"
    try:
        mb = font_brand_sans.getbbox(m_tag)
        mw = mb[2] - mb[0]
    except Exception:
        mw = len(m_tag) * 7 * S
    draw.rounded_rectangle([card_x2 - 24 * S - mw - 16 * S, top_y - 2 * S, card_x2 - 24 * S, top_y + 18 * S], radius=10 * S, fill=(241, 245, 249))
    draw.text((card_x2 - 24 * S - mw - 8 * S, top_y), m_tag, fill=(71, 85, 105), font=font_brand_sans)

    title_text = f"{(reward_text or 'FREE STAMPS').upper()} LOYALTY CARD"
    title_y = top_y + 26 * S
    draw.text((u_pad_x, title_y), title_text, fill=(15, 23, 42), font=font_bebas_title)

    photo_box_top = title_y + 46 * S
    photo_box_h = half_h - photo_box_top - 16 * S
    photo_box_w = u_w

    draw.rounded_rectangle(
        [u_pad_x, photo_box_top, u_pad_x + photo_box_w, photo_box_top + photo_box_h],
        radius=18 * S, fill=(255, 255, 255), outline=(226, 232, 240), width=1 * S
    )

    if stamp_img_data:
        try:
            p_img = Image.open(io.BytesIO(stamp_img_data)).convert("RGBA")
            orig_w, orig_h = p_img.size
            avail_w = photo_box_w - 16 * S
            avail_h = photo_box_h - 16 * S
            scale = min(avail_w / orig_w, avail_h / orig_h)
            fit_w = int(orig_w * scale)
            fit_h = int(orig_h * scale)
            p_resized = p_img.resize((fit_w, fit_h), Image.Resampling.LANCZOS)

            paste_x = int(u_pad_x + (photo_box_w - fit_w) // 2)
            paste_y = int(photo_box_top + (photo_box_h - fit_h) // 2)

            mask = Image.new("L", (fit_w, fit_h), 0)
            m_draw = ImageDraw.Draw(mask)
            m_draw.rounded_rectangle([0, 0, fit_w, fit_h], radius=14 * S, fill=255)
            img.paste(p_resized, (paste_x, paste_y), mask)
        except Exception:
            pass
    else:
        # Fallback Gift Icon
        draw.text((u_pad_x + photo_box_w // 2 - 20 * S, photo_box_top + photo_box_h // 2 - 20 * S), "🎁", font=get_font(40 * S))

    # -------------------------------------------------------------
    # LOWER HALF (Y: half_h to card_y2) -> Description & Stamp Chops
    # -------------------------------------------------------------
    l_pad_x = card_x1 + 24 * S
    l_w = card_x2 - card_x1 - 48 * S

    desc_y = half_h + 20 * S
    draw.text((l_pad_x, desc_y), "EVERY PURCHASE BRINGS YOU CLOSER", fill=(100, 116, 139), font=font_bebas_sub)
    reward_subtitle = f"Collect {target_stamps} stamps and unlock your free gift."
    draw.text((l_pad_x, desc_y + 24 * S), reward_subtitle, fill=(15, 23, 42), font=font_desc_title)

    current = max(0, min(current_stamps, target_stamps))
    status_str = f"{current} OF {target_stamps} COLLECTED"
    try:
        sb = font_status_pill.getbbox(status_str)
        sw = sb[2] - sb[0]
    except Exception:
        sw = len(status_str) * 7 * S
    pill_x = card_x2 - 24 * S - sw - 20 * S
    draw.rounded_rectangle([pill_x, desc_y, card_x2 - 24 * S, desc_y + 24 * S], radius=12 * S, fill=(209, 250, 229))
    draw.text((pill_x + 10 * S, desc_y + 5 * S), status_str, fill=(4, 120, 87), font=font_status_pill)

    grid_top_y = desc_y + 60 * S
    grid_bottom_y = card_y2 - 50 * S
    avail_grid_h = grid_bottom_y - grid_top_y

    target = max(1, min(target_stamps, 15))
    if target <= 5:
        n_cols = target
        n_rows = 1
        rows = [list(range(target))]
    elif target <= 8:
        n_cols = 4
        n_rows = 2
        r1 = math.ceil(target / 2)
        rows = [list(range(0, r1)), list(range(r1, target))]
    elif target <= 10:
        n_cols = 5
        n_rows = 2
        r1 = math.ceil(target / 2)
        rows = [list(range(0, r1)), list(range(r1, target))]
    else:
        n_cols = 5
        n_rows = math.ceil(target / 5)
        rows = []
        for r_i in range(n_rows):
            start_i = r_i * 5
            end_i = min(start_i + 5, target)
            rows.append(list(range(start_i, end_i)))

    if n_rows == 1:
        slot_r = 38 * S
        row_y_list = [grid_top_y + avail_grid_h // 2]
    elif n_rows == 2:
        slot_r = 32 * S
        row_gap = avail_grid_h / 2
        row_y_list = [grid_top_y + (row_gap * 0.45), grid_top_y + (row_gap * 1.45)]
    else:
        slot_r = 25 * S
        row_gap = avail_grid_h / 3
        row_y_list = [grid_top_y + (row_gap * 0.5), grid_top_y + (row_gap * 1.5), grid_top_y + (row_gap * 2.5)]

    def draw_stamp_tick(draw_ctx, cx, cy, r, color=(255, 255, 255), width_factor=0.22):
        w = max(3, int(r * width_factor))
        p1 = (cx - r * 0.38, cy - r * 0.02)
        p2 = (cx - r * 0.08, cy + r * 0.32)
        p3 = (cx + r * 0.40, cy - r * 0.32)
        draw_ctx.line([p1, p2, p3], fill=color, width=w, joint="curve")
        cap_r = w / 2
        for p in [p1, p2, p3]:
            draw_ctx.ellipse([p[0] - cap_r, p[1] - cap_r, p[0] + cap_r, p[1] + cap_r], fill=color)

    for r_idx, items in enumerate(rows):
        cy = row_y_list[r_idx]
        n_items = len(items)
        spacing_x = l_w / n_cols
        start_cx = l_pad_x + (spacing_x / 2) + ((l_w - (n_cols * spacing_x)) / 2)

        for c_idx, slot_num in enumerate(items):
            cx = start_cx + (c_idx * spacing_x)
            if slot_num < current:
                # Solid Emerald Circle with Thick White Tick (✔)
                draw.ellipse([cx - slot_r, cy - slot_r, cx + slot_r, cy + slot_r], fill=(16, 185, 129))
                draw.ellipse([cx - slot_r + 2*S, cy - slot_r + 2*S, cx + slot_r - 2*S, cy + slot_r - 2*S], outline=(209, 250, 229), width=2 * S)
                draw_stamp_tick(draw, cx, cy, slot_r, color=(255, 255, 255), width_factor=0.22)
            else:
                draw.ellipse([cx - slot_r, cy - slot_r, cx + slot_r, cy + slot_r], fill=(248, 250, 252), outline=(203, 213, 225), width=2 * S)
                dots = 16
                for i in range(dots):
                    angle = (2 * math.pi / dots) * i
                    dx = cx + (slot_r - 4 * S) * math.cos(angle)
                    dy = cy + (slot_r - 4 * S) * math.sin(angle)
                    draw.ellipse([dx - 1.2*S, dy - 1.2*S, dx + 1.2*S, dy + 1.2*S], fill=(148, 163, 184))
                
                num_str = str(slot_num + 1)
                try:
                    nb = font_slot_num.getbbox(num_str)
                    nw, nh = nb[2] - nb[0], nb[3] - nb[1]
                except Exception:
                    nw, nh = 10 * S, 14 * S
                draw.text((cx - nw // 2, cy - nh // 2 - 1*S), num_str, fill=(148, 163, 184), font=font_slot_num)

    rem = target - current
    rem_text = "🎉 Goal Complete! Ready to claim reward!" if rem <= 0 else f"✨ {rem} more stamp{'s' if rem > 1 else ''} to unlock reward • Scan member QR at checkout"
    footer_y = card_y2 - 28 * S
    draw.text((l_pad_x, footer_y), rem_text, fill=(100, 116, 139), font=font_footer)

    final_img = img.resize((700, 800), Image.Resampling.LANCZOS)
    output = io.BytesIO()
    final_img.convert("RGB").save(output, format="PNG", quality=95)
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
