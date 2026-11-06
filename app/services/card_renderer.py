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
    Synchronized Horizontal Loyalty Stamp Card (Matches Member QR Aesthetic):
    - Left Panel: Dedicated CRM Stamp Photo Showcase (No photo inside stamp slots).
    - Right Panel: Adaptive Tracker (Punch slots for <= 10, Luxury Progress Ring for > 10).
    """
    W, H = 1040, 580
    img = Image.new("RGBA", (W, H), (241, 244, 248))
    draw = ImageDraw.Draw(img)

    # Main White Card Pedestal with soft ambient drop shadow
    card_m = 24
    card_x1, card_y1 = card_m, card_m
    card_x2, card_y2 = W - card_m, H - card_m
    card_r = 38

    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle([card_x1, card_y1 + 8, card_x2, card_y2 + 8], radius=card_r, fill=(100, 116, 139, 35))
    img = Image.alpha_composite(img, shadow)
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([card_x1, card_y1, card_x2, card_y2], radius=card_r, fill=(255, 255, 255), outline=(255, 255, 255), width=1)

    # Fonts
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    f_bold = os.path.join(base_dir, "templates", "fonts", "GoogleSans-Bold.ttf")
    f_reg = os.path.join(base_dir, "templates", "fonts", "GoogleSans-Regular.ttf")

    if os.path.exists(f_bold) and os.path.exists(f_reg):
        font_brand = ImageFont.truetype(f_bold, 13)
        font_name = ImageFont.truetype(f_bold, 30)
        font_tier = ImageFont.truetype(f_bold, 13)
        font_id = ImageFont.truetype(f_reg, 13)
        font_reward_lbl = ImageFont.truetype(f_bold, 11)
        font_reward_title = ImageFont.truetype(f_bold, 18)
        font_reward_sub = ImageFont.truetype(f_reg, 13)
        font_slot_num = ImageFont.truetype(f_bold, 17)
        font_status_pill = ImageFont.truetype(f_bold, 14)
        font_rem = ImageFont.truetype(f_bold, 14)
        font_footer = ImageFont.truetype(f_reg, 12)
    else:
        font_brand = get_font(13, bold=True)
        font_name = get_font(30, bold=True)
        font_tier = get_font(13, bold=True)
        font_id = get_font(13, bold=False)
        font_reward_lbl = get_font(11, bold=True)
        font_reward_title = get_font(18, bold=True)
        font_reward_sub = get_font(13, bold=False)
        font_slot_num = get_font(17, bold=True)
        font_status_pill = get_font(14, bold=True)
        font_rem = get_font(14, bold=True)
        font_footer = get_font(12, bold=False)

    # -------------------------------------------------------------
    # LEFT PANEL: Dedicated CRM Stamp Photo Showcase (Width ~ 300px)
    # -------------------------------------------------------------
    panel_left_x = card_x1 + 36
    panel_left_y = card_y1 + 36
    photo_box_size = 230

    draw.rounded_rectangle(
        [panel_left_x, panel_left_y, panel_left_x + photo_box_size, panel_left_y + photo_box_size],
        radius=24, fill=(248, 250, 252), outline=(226, 232, 240), width=1
    )

    if stamp_img_data:
        try:
            p_img = Image.open(io.BytesIO(stamp_img_data)).convert("RGBA")
            p_img = p_img.resize((photo_box_size - 16, photo_box_size - 16), Image.Resampling.LANCZOS)
            mask = Image.new("L", (photo_box_size - 16, photo_box_size - 16), 0)
            m_draw = ImageDraw.Draw(mask)
            m_draw.rounded_rectangle([0, 0, photo_box_size - 16, photo_box_size - 16], radius=18, fill=255)
            img.paste(p_img, (panel_left_x + 8, panel_left_y + 8), mask)
        except Exception:
            pass
    else:
        # Fallback Gift Icon
        draw.text((panel_left_x + 85, panel_left_y + 95), "🎁", font=get_font(40))

    tag_y = panel_left_y + photo_box_size + 20
    draw.rounded_rectangle([panel_left_x, tag_y, panel_left_x + 130, tag_y + 24], radius=12, fill=(241, 245, 249))
    draw.text((panel_left_x + 12, tag_y + 5), "CAMPAIGN REWARD", fill=(71, 85, 105), font=font_reward_lbl)

    clean_reward = (reward_text or "FREE REWARD").upper()
    draw.text((panel_left_x, tag_y + 36), clean_reward, fill=(15, 23, 42), font=font_reward_title)
    draw.text((panel_left_x, tag_y + 64), f"Unlock at {target_stamps} Stamps", fill=(100, 116, 139), font=font_reward_sub)

    # -------------------------------------------------------------
    # VERTICAL DIVIDER
    # -------------------------------------------------------------
    divider_x = panel_left_x + photo_box_size + 42
    draw.line([divider_x, card_y1 + 40, divider_x, card_y2 - 40], fill=(241, 245, 249), width=2)

    # -------------------------------------------------------------
    # RIGHT PANEL: Member Header & Adaptive Stamp Tracker
    # -------------------------------------------------------------
    right_x = divider_x + 42

    # Header
    draw.text((right_x, card_y1 + 38), (brand_name or "OASIS LOYALTY").upper(), fill=(100, 116, 139), font=font_brand)
    draw.text((right_x, card_y1 + 58), member_name or "Valued Member", fill=(15, 23, 42), font=font_name)

    # Tier Pill & Member ID
    tier_str = f"★ {tier_name}"
    id_str = f"#{str(member_id).zfill(8) if str(member_id).isdigit() else member_id}"
    try:
        t_box = font_tier.getbbox(tier_str)
        t_w = t_box[2] - t_box[0]
    except Exception:
        t_w = len(tier_str) * 8
    draw.rounded_rectangle([right_x, card_y1 + 104, right_x + t_w + 20, card_y1 + 128], radius=12, fill=(254, 243, 199), outline=(245, 158, 11), width=1)
    draw.text((right_x + 10, card_y1 + 109), tier_str, fill=(180, 83, 9), font=font_tier)
    draw.text((right_x + t_w + 32, card_y1 + 110), id_str, fill=(148, 163, 184), font=font_id)

    # Status Pill on the far right
    current = max(0, min(current_stamps, target_stamps))
    status_str = f"{current} OF {target_stamps} STAMPS"
    try:
        s_box = font_status_pill.getbbox(status_str)
        s_w = s_box[2] - s_box[0]
    except Exception:
        s_w = len(status_str) * 9
    status_x = card_x2 - 36 - s_w - 24
    draw.rounded_rectangle([status_x, card_y1 + 42, card_x2 - 36, card_y1 + 74], radius=16, fill=(209, 250, 229))
    draw.text((status_x + 12, card_y1 + 50), status_str, fill=(4, 120, 87), font=font_status_pill)

    tracker_y = card_y1 + 160

    # MODE 1: Target <= 10 (Dynamic Punch Slots - No photo inside slots)
    if target_stamps <= 10:
        slot_r = 36
        if target_stamps <= 5:
            rows = [list(range(target_stamps))]
            row_y_list = [tracker_y + 80]
        else:
            r1_count = math.ceil(target_stamps / 2)
            rows = [
                list(range(0, r1_count)),
                list(range(r1_count, target_stamps))
            ]
            row_y_list = [tracker_y + 45, tracker_y + 140]

        for r_idx, items in enumerate(rows):
            cy = row_y_list[r_idx]
            spacing_x = 100
            start_cx = right_x + 45

            for c_idx, slot_num in enumerate(items):
                cx = start_cx + (c_idx * spacing_x)
                if slot_num < current:
                    draw_happy_stamp(draw, cx, cy, slot_r, hex_to_rgb(accent_color_hex), (255, 255, 255))
                else:
                    draw.ellipse([cx - slot_r, cy - slot_r, cx + slot_r, cy + slot_r], fill=(248, 250, 252), outline=(203, 213, 225), width=1)
                    draw_dotted_circle(draw, cx, cy, slot_r - 2, (148, 163, 184), dots=18, dot_radius=1.4)
                    num_str = str(slot_num + 1)
                    try:
                        nb = font_slot_num.getbbox(num_str)
                        nw, nh = nb[2] - nb[0], nb[3] - nb[1]
                    except Exception:
                        nw, nh = 10, 14
                    draw.text((cx - nw // 2, cy - nh // 2), num_str, fill=(148, 163, 184), font=font_slot_num)

        # Bottom Live Remaining Banner
        rem = target_stamps - current
        rem_text = "🎉 Congratulations! You have unlocked your reward!" if rem <= 0 else f"✨ {rem} more stamp{'s' if rem > 1 else ''} to claim your {clean_reward}!"
        rem_y = card_y2 - 68
        draw.line([right_x, rem_y - 14, card_x2 - 36, rem_y - 14], fill=(241, 245, 249), width=1)
        draw.text((right_x, rem_y), rem_text, fill=(16, 185, 129), font=font_rem)
        draw.text((right_x, rem_y + 24), "Scan your member QR at the counter with every purchase to earn stamps.", fill=(148, 163, 184), font=font_footer)

    # MODE 2: Target > 10 (Luxury Milestone Progress Ring)
    else:
        ring_scale = 4
        rw_high = 200 * ring_scale
        rh_high = 200 * ring_scale
        ring_img = Image.new("RGBA", (rw_high, rh_high), (0, 0, 0, 0))
        r_draw = ImageDraw.Draw(ring_img)

        rcx_h = rw_high // 2
        rcy_h = rh_high // 2
        out_r_h = 90 * ring_scale
        th_h = 20 * ring_scale
        in_r_h = out_r_h - th_h

        # Track background
        r_draw.ellipse([rcx_h - out_r_h, rcy_h - out_r_h, rcx_h + out_r_h, rcy_h + out_r_h], fill=(241, 245, 249))
        r_draw.ellipse([rcx_h - in_r_h, rcy_h - in_r_h, rcx_h + in_r_h, rcy_h + in_r_h], fill=(0, 0, 0, 0))

        pct = (current / target_stamps) if target_stamps > 0 else 0
        start_angle = -90
        end_angle = start_angle + (pct * 360)

        r_draw.pieslice([rcx_h - out_r_h, rcy_h - out_r_h, rcx_h + out_r_h, rcy_h + out_r_h], start=start_angle, end=end_angle, fill=(16, 185, 129))
        r_draw.ellipse([rcx_h - in_r_h, rcy_h - in_r_h, rcx_h + in_r_h, rcy_h + in_r_h], fill=(0, 0, 0, 0))

        ring_img = ring_img.resize((200, 200), Image.Resampling.LANCZOS)
        ring_x = right_x + 10
        ring_y = tracker_y + 15
        img.paste(ring_img, (ring_x, ring_y), ring_img)

        # Center Text inside Ring
        rcx = ring_x + 100
        rcy = ring_y + 100
        font_ring_big = get_font(38, bold=True)
        font_ring_lbl = get_font(13, bold=True)
        v_str = str(current)
        try:
            vb = font_ring_big.getbbox(v_str)
            vw = vb[2] - vb[0]
        except Exception:
            vw = len(v_str) * 20
        draw.text((rcx - vw // 2, rcy - 30), v_str, fill=(15, 23, 42), font=font_ring_big)
        sub_str = f"OF {target_stamps}"
        try:
            sb = font_ring_lbl.getbbox(sub_str)
            sw = sb[2] - sb[0]
        except Exception:
            sw = len(sub_str) * 8
        draw.text((rcx - sw // 2, rcy + 15), sub_str, fill=(100, 116, 139), font=font_ring_lbl)

        # Stats Card next to ring
        stat_card_x = ring_x + 230
        stat_card_w = card_x2 - stat_card_x - 36
        draw.rounded_rectangle([stat_card_x, ring_y + 15, stat_card_x + stat_card_w, ring_y + 185], radius=20, fill=(248, 250, 252), outline=(226, 232, 240), width=1)

        pct_pill = f"{pct * 100:.1f}% COMPLETE"
        font_pill = get_font(14, bold=True)
        draw.rounded_rectangle([stat_card_x + 20, ring_y + 35, stat_card_x + 160, ring_y + 65], radius=10, fill=(209, 250, 229))
        draw.text((stat_card_x + 32, ring_y + 42), pct_pill, fill=(4, 120, 87), font=font_pill)

        font_stat_title = get_font(20, bold=True)
        font_stat_rem = get_font(14, bold=False)
        draw.text((stat_card_x + 20, ring_y + 80), f"GOAL: {target_stamps} STAMPS", fill=(15, 23, 42), font=font_stat_title)
        rem = target_stamps - current
        rem_msg = f"🎉 Goal Complete!" if rem <= 0 else f"Collect {rem} more stamps to claim reward!"
        draw.text((stat_card_x + 20, ring_y + 110), rem_msg, fill=(100, 116, 139), font=font_stat_rem)

        # Linear bar
        bar_x = stat_card_x + 20
        bar_y = ring_y + 145
        bar_w = stat_card_w - 40
        draw.rounded_rectangle([bar_x, bar_y, bar_x + bar_w, bar_y + 10], radius=5, fill=(226, 232, 240))
        fill_w = max(10, int(bar_w * pct))
        draw.rounded_rectangle([bar_x, bar_y, bar_x + fill_w, bar_y + 10], radius=5, fill=(16, 185, 129))

        # Bottom instruction
        rem_y = card_y2 - 68
        draw.line([right_x, rem_y - 14, card_x2 - 36, rem_y - 14], fill=(241, 245, 249), width=1)
        draw.text((right_x, rem_y), "✨ Keep scanning your member QR at checkout!", fill=(16, 185, 129), font=font_rem)
        draw.text((right_x, rem_y + 24), "Scan your member QR at the counter with every purchase to earn stamps.", fill=(148, 163, 184), font=font_footer)

    output = io.BytesIO()
    img.convert("RGB").save(output, format="PNG", quality=95)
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
