"""
Universal Loyalty Visual Card Renderer
100% Dynamic CRM Data Driven - ZERO Hardcoding
- Typography: Bebas Neue
- Full uncropped CRM Photo Containment
- Dynamically Scaled Stamp Chops (Generous and large when count is low)
"""

import io
import math
import os
from functools import lru_cache
from typing import Optional, Tuple
from PIL import Image, ImageDraw, ImageFont, ImageOps

@lru_cache(maxsize=32)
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


@lru_cache(maxsize=16)
def _get_cached_emblem(resolved_logo: str, l_diam: int = 86) -> Optional[Image.Image]:
    if not resolved_logo or not os.path.exists(resolved_logo):
        return None
    try:
        logo = Image.open(resolved_logo).convert("RGBA")
        logo = logo.resize((l_diam, l_diam), Image.Resampling.LANCZOS)

        emblem_diam = l_diam + 8
        emblem = Image.new("RGBA", (emblem_diam, emblem_diam), (0, 0, 0, 0))
        e_draw = ImageDraw.Draw(emblem)
        e_draw.ellipse([0, 0, emblem_diam - 1, emblem_diam - 1], fill=(255, 255, 255))

        mask = Image.new("L", (l_diam, l_diam), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, l_diam, l_diam], fill=255)
        emblem.paste(logo, (4, 4), mask)
        return emblem
    except Exception:
        return None

@lru_cache(maxsize=32)
def get_bebas_font(size: int):
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    f_bebas = os.path.join(base_dir, "templates", "fonts", "BebasNeue-Regular.ttf")
    if os.path.exists(f_bebas):
        try:
            return ImageFont.truetype(f_bebas, size)
        except Exception:
            pass
    # Secondary check in Downloads or system
    alt_bebas = r"C:\Users\user\Downloads\Bebas_Neue,Geomini,Google_Sans,Space_Grotesk\Bebas_Neue\BebasNeue-Regular.ttf"
    if os.path.exists(alt_bebas):
        try:
            return ImageFont.truetype(alt_bebas, size)
        except Exception:
            pass
    return get_font(size, bold=True)

def draw_thick_tick(draw_ctx: ImageDraw.ImageDraw, cx: float, cy: float, r: float, color=(255, 255, 255), width_factor=0.22):
    w = max(4, int(r * width_factor))
    p1 = (cx - r * 0.38, cy - r * 0.02)
    p2 = (cx - r * 0.08, cy + r * 0.32)
    p3 = (cx + r * 0.40, cy - r * 0.32)
    draw_ctx.line([p1, p2, p3], fill=color, width=w, joint="curve")
    cap_r = w / 2
    for p in [p1, p2, p3]:
        draw_ctx.ellipse([p[0] - cap_r, p[1] - cap_r, p[0] + cap_r, p[1] + cap_r], fill=color)


def render_stamp_card(
    brand_name: str = "",
    member_name: str = "",
    member_id: str = "",
    current_stamps: int = 0,
    target_stamps: int = 10,
    reward_text: str = "",
    reward_subtitle: str = "",
    primary_color_hex: str = "#064e3b",
    accent_color_hex: str = "#f59e0b",
    card_bg_hex: str = "#FFFFFF",
    stamp_img_data: Optional[bytes] = None,
    tier_name: Optional[str] = None
) -> io.BytesIO:
    """
    7:8 Vertical Size Stamp Card with 50:50 Split:
    - 100% Pure Dynamic CRM Content (No fake OASIS LOYALTY or VIP MEMBER)
    - Larger Bebas Neue typography
    - Dynamically scaled Stamp Chop Icons (Significantly larger for <= 8 stamps, never cramped)
    - Full uncropped CRM photo containment
    """
    S = 2
    W = 700 * S
    H = 800 * S
    half_h = H // 2

    # Canvas
    img = Image.new("RGBA", (W, H), (241, 244, 248))
    draw = ImageDraw.Draw(img)

    # Card margins
    m_x, m_y = 20 * S, 20 * S
    card_x1, card_y1 = m_x, m_y
    card_x2, card_y2 = W - m_x, H - m_y
    card_r = 32 * S

    # Drop shadow
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle([card_x1, card_y1 + 8*S, card_x2, card_y2 + 8*S], radius=card_r, fill=(100, 116, 139, 45))
    img = Image.alpha_composite(img, shadow)
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([card_x1, card_y1, card_x2, card_y2], radius=card_r, fill=(255, 255, 255), outline=(255, 255, 255), width=1)

    # Upper half background
    upper_bg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    u_draw = ImageDraw.Draw(upper_bg)
    u_draw.rounded_rectangle([card_x1, card_y1, card_x2, half_h], radius=card_r, fill=(248, 250, 252))
    u_draw.rectangle([card_x1, half_h - card_r, card_x2, half_h], fill=(248, 250, 252))
    img = Image.alpha_composite(img, upper_bg)
    draw = ImageDraw.Draw(img)

    # 50:50 Divider line
    draw.line([card_x1, half_h, card_x2, half_h], fill=(226, 232, 240), width=2 * S)

    # Fonts: BIGGER Bebas Neue
    font_brand = get_bebas_font(20 * S)
    font_title = get_bebas_font(48 * S)
    font_desc_head = get_bebas_font(24 * S)
    font_desc_body = get_bebas_font(18 * S)
    font_status_pill = get_bebas_font(17 * S)
    font_id_pill = get_bebas_font(15 * S)
    font_footer = get_bebas_font(15 * S)

    # -------------------------------------------------------------
    # UPPER HALF (50%): Dynamic Brand, Title & Full Photo
    # -------------------------------------------------------------
    u_pad_x = card_x1 + 24 * S
    u_w = card_x2 - card_x1 - 48 * S
    top_y = card_y1 + 18 * S

    # Dynamic Brand (Only what CRM provides)
    brand_clean = (brand_name or "").strip().upper()
    if brand_clean:
        draw.text((u_pad_x, top_y), brand_clean, fill=(100, 116, 139), font=font_brand)

    # Dynamic Member Tag (Only show tier if CRM has real tier)
    m_name_clean = (member_name or "MEMBER").strip().upper()
    id_clean = f"#{str(member_id).zfill(8) if str(member_id).isdigit() else member_id}" if member_id else ""
    tier_clean = f" • {tier_name.strip().upper()}" if tier_name and tier_name.strip() and tier_name.strip().lower() not in ["none", "null"] else ""
    m_tag = f"★ {m_name_clean}{tier_clean} {id_clean}".strip()

    try:
        mb = font_id_pill.getbbox(m_tag)
        mw = mb[2] - mb[0]
    except Exception:
        mw = len(m_tag) * 9 * S
    draw.rounded_rectangle([card_x2 - 24 * S - mw - 18 * S, top_y - 2 * S, card_x2 - 24 * S, top_y + 22 * S], radius=11 * S, fill=(241, 245, 249))
    draw.text((card_x2 - 24 * S - mw - 9 * S, top_y + 1 * S), m_tag, fill=(71, 85, 105), font=font_id_pill)

    # Dynamic Title (Exact CRM Title, NO hardcoded words appended)
    title_clean = (reward_text or "STAMPS").strip().upper()
    title_y = top_y + 30 * S
    draw.text((u_pad_x, title_y), title_clean, fill=(15, 23, 42), font=font_title)

    # Photo Box in Upper Half (Full state, NO CUTOFF!)
    photo_box_top = title_y + 56 * S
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
        draw.text((u_pad_x + photo_box_w // 2 - 20 * S, photo_box_top + photo_box_h // 2 - 20 * S), "🎁", font=get_font(40 * S))

    # -------------------------------------------------------------
    # LOWER HALF (50%): Dynamic Description & Scaled Stamp Chops
    # -------------------------------------------------------------
    l_pad_x = card_x1 + 24 * S
    l_w = card_x2 - card_x1 - 48 * S

    desc_y = half_h + 20 * S
    draw.text((l_pad_x, desc_y), "COLLECT STAMPS & UNLOCK REWARDS", fill=(100, 116, 139), font=font_desc_head)

    # Dynamic Subtitle from CRM or dynamic count
    sub_clean = reward_subtitle.strip().upper() if reward_subtitle and reward_subtitle.strip() else f"COLLECT {target_stamps} STAMPS TO CLAIM {title_clean}"
    draw.text((l_pad_x, desc_y + 28 * S), sub_clean, fill=(15, 23, 42), font=font_desc_body)

    # Status Pill
    current = max(0, min(current_stamps, target_stamps))
    status_str = f"{current} OF {target_stamps} COLLECTED"
    try:
        sb = font_status_pill.getbbox(status_str)
        sw = sb[2] - sb[0]
    except Exception:
        sw = len(status_str) * 9 * S
    pill_x = card_x2 - 24 * S - sw - 22 * S
    draw.rounded_rectangle([pill_x, desc_y + 2 * S, card_x2 - 24 * S, desc_y + 30 * S], radius=14 * S, fill=(209, 250, 229))
    draw.text((pill_x + 11 * S, desc_y + 6 * S), status_str, fill=(4, 120, 87), font=font_status_pill)

    # Dynamic Chops Scaling (Bigger if less!)
    grid_top_y = desc_y + 70 * S
    grid_bottom_y = card_y2 - 50 * S
    avail_grid_h = grid_bottom_y - grid_top_y

    target = max(1, min(target_stamps, 15))
    if target <= 4:
        n_cols = target
        n_rows = 1
        rows = [list(range(target))]
        slot_r = 52 * S     # HUGE! 104px diameter
        row_y_list = [grid_top_y + avail_grid_h // 2]
    elif target <= 6:
        n_cols = 3
        n_rows = 2
        r1 = math.ceil(target / 2)
        rows = [list(range(0, r1)), list(range(r1, target))]
        slot_r = 48 * S     # BIG! 96px diameter
        row_y_list = [grid_top_y + (avail_grid_h * 0.28), grid_top_y + (avail_grid_h * 0.72)]
    elif target <= 8:
        n_cols = 4
        n_rows = 2
        r1 = math.ceil(target / 2)
        rows = [list(range(0, r1)), list(range(r1, target))]
        slot_r = 44 * S     # BIG! 88px diameter (never cramped)
        row_y_list = [grid_top_y + (avail_grid_h * 0.28), grid_top_y + (avail_grid_h * 0.72)]
    elif target <= 10:
        n_cols = 5
        n_rows = 2
        r1 = math.ceil(target / 2)
        rows = [list(range(0, r1)), list(range(r1, target))]
        slot_r = 38 * S     # 76px diameter
        row_y_list = [grid_top_y + (avail_grid_h * 0.28), grid_top_y + (avail_grid_h * 0.72)]
    else: # 11 to 15
        n_cols = 5
        n_rows = math.ceil(target / 5)
        rows = []
        for r_i in range(n_rows):
            start_i = r_i * 5
            end_i = min(start_i + 5, target)
            rows.append(list(range(start_i, end_i)))
        slot_r = 28 * S
        row_gap = avail_grid_h / 3
        row_y_list = [grid_top_y + (row_gap * 0.5), grid_top_y + (row_gap * 1.5), grid_top_y + (row_gap * 2.5)]

    font_slot_num = get_bebas_font(int(slot_r * 0.95))

    for r_idx, items in enumerate(rows):
        cy = row_y_list[r_idx]
        n_items = len(items)
        spacing_x = l_w / n_cols
        start_cx = l_pad_x + (spacing_x / 2) + ((l_w - (n_cols * spacing_x)) / 2)

        for c_idx, slot_num in enumerate(items):
            cx = start_cx + (c_idx * spacing_x)
            if slot_num < current:
                # Solid Emerald Circle + Thick White Tick (✔)
                draw.ellipse([cx - slot_r, cy - slot_r, cx + slot_r, cy + slot_r], fill=(16, 185, 129))
                draw.ellipse([cx - slot_r + 2*S, cy - slot_r + 2*S, cx + slot_r - 2*S, cy + slot_r - 2*S], outline=(209, 250, 229), width=2 * S)
                draw_thick_tick(draw, cx, cy, slot_r, color=(255, 255, 255), width_factor=0.22)
            else:
                # Big clean dotted unchopped slot
                draw.ellipse([cx - slot_r, cy - slot_r, cx + slot_r, cy + slot_r], fill=(248, 250, 252), outline=(203, 213, 225), width=2 * S)
                dots = 20
                for i in range(dots):
                    angle = (2 * math.pi / dots) * i
                    dx = cx + (slot_r - 5 * S) * math.cos(angle)
                    dy = cy + (slot_r - 5 * S) * math.sin(angle)
                    draw.ellipse([dx - 1.4*S, dy - 1.4*S, dx + 1.4*S, dy + 1.4*S], fill=(148, 163, 184))
                
                num_str = str(slot_num + 1)
                try:
                    nb = font_slot_num.getbbox(num_str)
                    nw, nh = nb[2] - nb[0], nb[3] - nb[1]
                except Exception:
                    nw, nh = 14 * S, 18 * S
                draw.text((cx - nw // 2, cy - nh // 2 - 2*S), num_str, fill=(148, 163, 184), font=font_slot_num)

    # Footer
    rem = target - current
    rem_text = f"✨ {rem} MORE STAMP{'S' if rem > 1 else ''} TO UNLOCK • SCAN AT COUNTER" if rem > 0 else "🎉 GOAL COMPLETED! PRESENT AT COUNTER TO CLAIM"
    footer_y = card_y2 - 28 * S
    draw.text((l_pad_x, footer_y), rem_text, fill=(100, 116, 139), font=font_footer)

    final_img = img.resize((700, 800), Image.Resampling.LANCZOS)
    output = io.BytesIO()
    final_img.convert("RGB").save(output, format="PNG", quality=95)
    output.seek(0)
    return output


def render_member_qr_badge(
    brand_name: str = "",
    member_name: str = "Member",
    member_id: str = "",
    qr_data: str = "",
    header_bg: str = "#FFFFFF",
    badge_bg: str = "#F3F4F6",
    tier_name: Optional[str] = None,
    wallet_balance: float = 0.0,
    points: int = 0,
    cash_rebate: str = "RM 0.00",
    vouchers_count: int = 0,
    logo_path: Optional[str] = None,
    currency: str = "RM",
) -> io.BytesIO:
    """
    Renders the modern, minimalist Counter Pass powered 100% by Bebas Neue typography:
    - 100% Dynamic CRM Content (No hardcoded VIP MEMBER or fake brand)
    - Prominent white QR pedestal with centered company emblem
    - Unclipped square finder patterns for 100% hardware scanner accuracy
    - Bold Bebas Neue cashier metrics shelf
    """
    import qrcode

    W, H = 720, 960
    bg_color = (241, 244, 248)
    img = Image.new("RGB", (W, H), bg_color)
    draw = ImageDraw.Draw(img)

    font_brand = get_bebas_font(20)
    font_name = get_bebas_font(52)
    font_tier = get_bebas_font(18)
    font_id = get_bebas_font(18)
    font_stat_val = get_bebas_font(30)
    font_stat_lbl = get_bebas_font(15)
    font_footer = get_bebas_font(16)

    # 1. Header: Dynamic Brand Text (Only if provided by CRM)
    brand_clean = (brand_name or "").strip().upper()
    if brand_clean:
        try:
            b_box = font_brand.getbbox(brand_clean)
            b_w = b_box[2] - b_box[0]
        except Exception:
            b_w = len(brand_clean) * 10
        draw.text(((W - b_w) // 2, 50), brand_clean, fill=(100, 116, 139), font=font_brand)

    # Member Name
    m_name = (member_name or "MEMBER").strip().upper()
    try:
        n_box = font_name.getbbox(m_name)
        n_w = n_box[2] - n_box[0]
    except Exception:
        n_w = len(m_name) * 24
    draw.text(((W - n_w) // 2, 75), m_name, fill=(15, 23, 42), font=font_name)

    # Tier badge + ID: Only display tier if CRM actually has a valid tier!
    has_tier = bool(tier_name and tier_name.strip() and tier_name.strip().lower() not in ["none", "null"])
    t_text = f"★ {tier_name.strip().upper()}" if has_tier else ""
    id_str = str(member_id)
    id_text = f"#{id_str.zfill(8) if id_str.isdigit() else id_str}" if member_id else ""

    badge_pad_x = 16
    badge_pad_y = 4
    pill_h = 28
    gap = 12

    if has_tier:
        try:
            t_box = font_tier.getbbox(t_text)
            t_w = t_box[2] - t_box[0]
            id_box = font_id.getbbox(id_text)
            id_w = id_box[2] - id_box[0]
        except Exception:
            t_w = len(t_text) * 9
            id_w = len(id_text) * 9

        pill_w = t_w + (badge_pad_x * 2)
        total_w = pill_w + gap + id_w
        start_x = (W - total_w) // 2
        pill_y = 142

        draw.rounded_rectangle([start_x, pill_y, start_x + pill_w, pill_y + pill_h], radius=14, fill=(254, 243, 199), outline=(245, 158, 11), width=1)
        draw.text((start_x + badge_pad_x, pill_y + badge_pad_y), t_text, fill=(180, 83, 9), font=font_tier)
        draw.text((start_x + pill_w + gap, pill_y + badge_pad_y + 1), id_text, fill=(148, 163, 184), font=font_id)
    else:
        # Just display Member ID pill if no tier
        try:
            id_box = font_id.getbbox(id_text)
            id_w = id_box[2] - id_box[0]
        except Exception:
            id_w = len(id_text) * 9
        pill_w = id_w + (badge_pad_x * 2)
        start_x = (W - pill_w) // 2
        pill_y = 142
        draw.rounded_rectangle([start_x, pill_y, start_x + pill_w, pill_y + pill_h], radius=14, fill=(241, 245, 249))
        draw.text((start_x + badge_pad_x, pill_y + badge_pad_y + 1), id_text, fill=(100, 116, 139), font=font_id)

    # 2. White QR Card Container (Pre-blended Shadow + Rounded Surface avoids full-canvas alpha_composite)
    card_w, card_h = 520, 520
    card_x = (W - card_w) // 2
    card_y = 195

    draw.rounded_rectangle([card_x, card_y + 8, card_x + card_w, card_y + card_h + 8], radius=48, fill=(216, 221, 229))
    draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=48, fill=(255, 255, 255), outline=(255, 255, 255), width=1)

    # 3. QR Code with Level H error correction (30% redundancy)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=1,
        border=2,
    )
    qr.add_data(qr_data or "https://qrc.tf")
    qr.make(fit=True)
    qr_matrix = qr.make_image(fill_color="black", back_color="white").convert("RGB")

    qr_size = 456
    qr_matrix = qr_matrix.resize((qr_size, qr_size), Image.Resampling.NEAREST)
    qr_x = card_x + (card_w - qr_size) // 2
    qr_y = card_y + (card_h - qr_size) // 2
    img.paste(qr_matrix, (qr_x, qr_y))

    # Center Brand Emblem (Cached Company Logo; explicit "" disables default logo for non-default brands)
    if logo_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        resolved_logo = os.path.join(base_dir, "templates", "company_logo.png")
    else:
        resolved_logo = logo_path

    emblem = _get_cached_emblem(resolved_logo, l_diam=86) if resolved_logo else None
    if emblem is not None:
        emblem_diam = emblem.width
        emb_x = card_x + (card_w - emblem_diam) // 2
        emb_y = card_y + (card_h - emblem_diam) // 2
        img.paste(emblem, (emb_x, emb_y), emblem)

    # 4. Bottom Cashier Metrics Shelf (Wallet, Points, Vouchers)
    shelf_w, shelf_h = 520, 105
    shelf_x = (W - shelf_w) // 2
    shelf_y = 750

    draw.rounded_rectangle([shelf_x, shelf_y, shelf_x + shelf_w, shelf_y + shelf_h], radius=26, fill=(253, 254, 254), outline=(255, 255, 255), width=1)
    col_w = shelf_w // 3

    # Col 1: Wallet Balance
    col1_cx = shelf_x + col_w // 2
    curr_clean = (currency or "RM").strip()
    w_val = f"{curr_clean} {wallet_balance:.2f}"
    try:
        w_box = font_stat_val.getbbox(w_val)
        w_w = w_box[2] - w_box[0]
    except Exception:
        w_w = len(w_val) * 14
    draw.text((col1_cx - w_w // 2, shelf_y + 20), w_val, fill=(15, 23, 42), font=font_stat_val)

    lbl1 = "WALLET BALANCE"
    try:
        lbl1_box = font_stat_lbl.getbbox(lbl1)
        lbl1_w = lbl1_box[2] - lbl1_box[0]
    except Exception:
        lbl1_w = len(lbl1) * 8
    draw.text((col1_cx - lbl1_w // 2, shelf_y + 58), lbl1, fill=(100, 116, 139), font=font_stat_lbl)

    # Divider 1
    d1_x = shelf_x + col_w
    draw.line([d1_x, shelf_y + 25, d1_x, shelf_y + 80], fill=(203, 213, 225), width=2)

    # Col 2: Points & Rebate
    col2_cx = shelf_x + col_w + col_w // 2
    p_val = f"{points} PTS"
    try:
        p_box = font_stat_val.getbbox(p_val)
        p_w = p_box[2] - p_box[0]
    except Exception:
        p_w = len(p_val) * 14
    draw.text((col2_cx - p_w // 2, shelf_y + 20), p_val, fill=(15, 23, 42), font=font_stat_val)

    lbl2 = f"REBATE {cash_rebate.upper()}"
    try:
        lbl2_box = font_stat_lbl.getbbox(lbl2)
        lbl2_w = lbl2_box[2] - lbl2_box[0]
    except Exception:
        lbl2_w = len(lbl2) * 8
    draw.text((col2_cx - lbl2_w // 2, shelf_y + 58), lbl2, fill=(100, 116, 139), font=font_stat_lbl)

    # Divider 2
    d2_x = shelf_x + col_w * 2
    draw.line([d2_x, shelf_y + 25, d2_x, shelf_y + 80], fill=(203, 213, 225), width=2)

    # Col 3: Active Vouchers
    col3_cx = shelf_x + col_w * 2 + col_w // 2
    v_val = f"{vouchers_count} ACTIVE"
    try:
        v_box = font_stat_val.getbbox(v_val)
        v_w = v_box[2] - v_box[0]
    except Exception:
        v_w = len(v_val) * 14
    draw.text((col3_cx - v_w // 2, shelf_y + 20), v_val, fill=(15, 23, 42), font=font_stat_val)

    lbl3 = "VOUCHERS READY"
    try:
        lbl3_box = font_stat_lbl.getbbox(lbl3)
        lbl3_w = lbl3_box[2] - lbl3_box[0]
    except Exception:
        lbl3_w = len(lbl3) * 8
    draw.text((col3_cx - lbl3_w // 2, shelf_y + 58), lbl3, fill=(100, 116, 139), font=font_stat_lbl)

    # 5. Footer Instruction
    footer_text = "SCAN AT COUNTER TO EARN POINTS & PAY WITH WALLET"
    try:
        foot_box = font_footer.getbbox(footer_text)
        foot_w = foot_box[2] - foot_box[0]
    except Exception:
        foot_w = len(footer_text) * 9
    dot_r = 4
    dot_gap = 10
    total_foot = (dot_r * 2) + dot_gap + foot_w
    foot_start = (W - total_foot) // 2
    foot_y = 890

    draw.ellipse([foot_start, foot_y + 4, foot_start + dot_r * 2, foot_y + 4 + dot_r * 2], fill=(16, 185, 129))
    draw.text((foot_start + dot_r * 2 + dot_gap, foot_y), footer_text, fill=(100, 116, 139), font=font_footer)

    output = io.BytesIO()
    img.save(output, format="PNG")
    output.seek(0)
    return output


def render_voucher_ticket_card(
    brand_name: str = "Oasis",
    member_name: str = "Member",
    member_id: str = "",
    voucher_title: str = "CASH VOUCHER",
    voucher_value: str = "RM 1.00",
    voucher_code: str = "VOUCHER",
    expires_at: str = "LIMITED TIME",
    target_h: int = 320
) -> io.BytesIO:
    """
    Renders an authentic, scannable Voucher Ticket Stub (Option 2: 880x320 px, 2.75:1 aspect ratio).
    Features:
    - 100% Bebas Neue Typography
    - Perforated circular notches and vertical dashed tear line
    - 100% Dynamic CRM Data (Zero hardcoding)
    - High-contrast, counter-scannable QR code on the tear stub
    """
    import qrcode

    S = 2
    target_w = 880
    W, H = target_w * S, target_h * S
    bg_color = (241, 244, 248)

    img = Image.new("RGBA", (W, H), bg_color)
    draw = ImageDraw.Draw(img)

    pad_x, pad_y = 24 * S, 18 * S
    card_x1, card_y1 = pad_x, pad_y
    card_x2, card_y2 = W - pad_x, H - pad_y
    card_r = 24 * S

    # Soft ambient drop shadow
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle([card_x1, card_y1 + 6 * S, card_x2, card_y2 + 6 * S], radius=card_r, fill=(100, 116, 139, 35))
    img = Image.alpha_composite(img, shadow)
    draw = ImageDraw.Draw(img)

    # Clean White Ticket Surface
    draw.rounded_rectangle([card_x1, card_y1, card_x2, card_y2], radius=card_r, fill=(255, 255, 255), outline=(230, 235, 242), width=1 * S)

    # Stub divider position (approx 67% from left)
    stub_x = card_x1 + int((card_x2 - card_x1) * 0.67)

    # Perforated circular notches at top and bottom of divider
    notch_r = 20 * S
    draw.ellipse([stub_x - notch_r, card_y1 - notch_r, stub_x + notch_r, card_y1 + notch_r], fill=bg_color)
    draw.ellipse([stub_x - notch_r, card_y2 - notch_r, stub_x + notch_r, card_y2 + notch_r], fill=bg_color)

    # Vertical dashed line connecting the notches
    dash_len = 7 * S
    gap_len = 5 * S
    dist = (card_y2 - notch_r - 4 * S) - (card_y1 + notch_r + 4 * S)
    if dist > 0:
        dashes = int(dist / (dash_len + gap_len))
        for i in range(dashes):
            sy = (card_y1 + notch_r + 4 * S) + i * (dash_len + gap_len)
            ey = sy + dash_len
            draw.line([(stub_x, sy), (stub_x, ey)], fill=(203, 213, 225), width=2 * S)

    # Typography (Bebas Neue)
    font_brand = get_bebas_font(20 * S)
    font_val = get_bebas_font(62 * S)
    font_title = get_bebas_font(26 * S)
    font_tag = get_bebas_font(15 * S)
    font_meta = get_bebas_font(16 * S)
    font_code = get_bebas_font(24 * S)
    font_stub_lbl = get_bebas_font(13 * S)

    # ---------------- LEFT MAIN SECTION ----------------
    left_pad = card_x1 + 32 * S

    # Top Row: Brand Name + Dynamic Member Badge
    brand_text = (brand_name or "").strip().upper()
    if brand_text:
        draw.text((left_pad, card_y1 + 22 * S), brand_text, fill=(100, 116, 139), font=font_brand)

    # Dynamic Member Tag Pill
    mid_str = f" #{str(member_id).zfill(8)}" if str(member_id).isdigit() else (f" #{member_id}" if member_id else "")
    m_tag = f"★ {member_name.upper()}{mid_str}"
    try:
        mb = font_tag.getbbox(m_tag)
        mw = mb[2] - mb[0]
    except Exception:
        mw = len(m_tag) * 8 * S
    pill_x2 = stub_x - 26 * S
    pill_x1 = pill_x2 - mw - 18 * S
    draw.rounded_rectangle([pill_x1, card_y1 + 20 * S, pill_x2, card_y1 + 44 * S], radius=10 * S, fill=(241, 245, 249))
    draw.text((pill_x1 + 9 * S, card_y1 + 23 * S), m_tag, fill=(71, 85, 105), font=font_tag)

    # Voucher Value (Hero)
    val_y = card_y1 + 54 * S
    draw.text((left_pad, val_y), (voucher_value or "REWARD").upper(), fill=(16, 185, 129), font=font_val)

    # Voucher Title
    title_y = val_y + 60 * S
    draw.text((left_pad, title_y), (voucher_title or "VOUCHER").upper(), fill=(15, 23, 42), font=font_title)

    # Bottom Row: Active Pill + Valid Until
    bot_y = card_y2 - 38 * S
    draw.rounded_rectangle([left_pad, bot_y - 2 * S, left_pad + 104 * S, bot_y + 22 * S], radius=10 * S, fill=(209, 250, 229))
    draw.text((left_pad + 12 * S, bot_y + 1 * S), "ACTIVE VOUCHER", fill=(4, 120, 87), font=font_tag)

    draw.text((left_pad + 118 * S, bot_y + 2 * S), f"•  VALID UNTIL: {(expires_at or 'LIMITED TIME').upper()}", fill=(100, 116, 139), font=font_meta)

    # ---------------- RIGHT STUB SECTION ----------------
    stub_w = card_x2 - stub_x
    stub_cx = stub_x + stub_w // 2

    # Scannable QR Code
    qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=6, border=1)
    qr.add_data(voucher_code or "VOUCHER")
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")
    qr_sz = 120 * S
    qr_img = qr_img.resize((qr_sz, qr_sz), Image.Resampling.NEAREST)
    qr_y = card_y1 + 26 * S
    img.paste(qr_img, (stub_cx - qr_sz // 2, qr_y))

    # Voucher Code Text
    code_y = qr_y + qr_sz + 8 * S
    code_text = (voucher_code or "VOUCHER").upper()
    try:
        cb = font_code.getbbox(code_text)
        cw = cb[2] - cb[0]
    except Exception:
        cw = len(code_text) * 11 * S
    draw.text((stub_cx - cw // 2, code_y), code_text, fill=(15, 23, 42), font=font_code)

    # Scan Hint Label
    hint_y = code_y + 28 * S
    hint_text = "SCAN AT COUNTER"
    try:
        hb = font_stub_lbl.getbbox(hint_text)
        hw = hb[2] - hb[0]
    except Exception:
        hw = len(hint_text) * 7 * S
    draw.text((stub_cx - hw // 2, hint_y), hint_text, fill=(148, 163, 184), font=font_stub_lbl)

    # Downsample with Lanczos for crisp, smooth edges
    final = img.resize((target_w, target_h), Image.Resampling.LANCZOS)

    output = io.BytesIO()
    final.convert("RGB").save(output, format="PNG", quality=95)
    output.seek(0)
    return output
