"""
Universal Loyalty Visual Card Renderer
100% Dynamic CRM Data Driven - ZERO Hardcoding
- Typography: Bebas Neue
- Modern Minimalist Charcoal Black & Off-White Grey aesthetic
- Mathematically Centered Ring Progress Bar (e.g. 4/8 or 150/200)
- "STAMPS" label placed outside below the ring
- CRM Image Extraction Thumbnail (both stamp rewards & voucher cards)
- Ultra-Compact Panoramic Height (1000px x 300px, 3.33:1 aspect ratio)
- Counter Pass Member QR Badge with Level H error correction
"""

import io
import math
import os
import qrcode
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


# ==============================================================================
# 1. Ultra-Compact Progress Ring Stamp Card (1000px x 300px, 3.33:1 Ratio)
# ==============================================================================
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
    tier_name: Optional[str] = None,
    target_h: int = 300,
) -> io.BytesIO:
    """
    Ultra-compact, horizontal Hero Progress Ring Stamp Card (1000px x 300px, 3.33:1 ratio):
    - 100% Bebas Neue Typography
    - Modern minimalist Charcoal Black (#18181B) & Off-White Grey (#F8FAFC) palette
    - Mathematically centered ring progress numbers (e.g. 4/8 or 150/200)
    - "STAMPS" label placed outside below the ring
    - 100% Dynamic CRM Data & optional CRM reward photo extraction thumbnail
    - Zero hardcoding, no fake chops, no fake QR code
    """
    S = 2
    target_w = 1000
    W = target_w * S
    H = target_h * S

    canvas_bg = (226, 232, 240)
    img = Image.new("RGBA", (W, H), canvas_bg)
    draw = ImageDraw.Draw(img)

    pad_x = 24 * S
    pad_y = 16 * S
    c_x1, c_y1 = pad_x, pad_y
    c_x2, c_y2 = W - pad_x, H - pad_y
    card_r = 18 * S

    # Drop shadow
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle([c_x1 + 4 * S, c_y1 + 5 * S, c_x2 + 4 * S, c_y2 + 5 * S], radius=card_r, fill=(15, 23, 42, 35))
    img = Image.alpha_composite(img, shadow)
    draw = ImageDraw.Draw(img)

    card_w = c_x2 - c_x1
    card_h = c_y2 - c_y1
    left_w = int(card_w * 0.28)
    split_x = c_x1 + left_w

    left_color = (24, 24, 27)
    right_color = (248, 250, 252)

    # Base card rounded surface
    draw.rounded_rectangle([c_x1, c_y1, c_x2, c_y2], radius=card_r, fill=right_color)

    # Left dark section
    left_mask = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    l_draw = ImageDraw.Draw(left_mask)
    l_draw.rounded_rectangle([c_x1, c_y1, split_x, c_y2], radius=card_r, fill=left_color)
    l_draw.rectangle([split_x - card_r, c_y1, split_x, c_y2], fill=left_color)
    img = Image.alpha_composite(img, left_mask)
    draw = ImageDraw.Draw(img)

    # Fonts
    font_loyalty = get_bebas_font(42 * S)
    font_brand = get_bebas_font(22 * S)
    font_member = get_bebas_font(17 * S)

    font_title = get_bebas_font(28 * S)
    font_sub = get_bebas_font(18 * S)
    font_ring_outside_lbl = get_bebas_font(18 * S)
    font_pill = get_bebas_font(17 * S)
    font_footer = get_bebas_font(15 * S)

    # ---------------- LEFT SECTION (Charcoal Black) ----------------
    left_pad = c_x1 + 28 * S
    draw.text((left_pad, c_y1 + 35 * S), "LOYALTY\nCARD", fill=(255, 255, 255), font=font_loyalty, spacing=4 * S)

    brand_clean = (brand_name or "").strip().upper()
    if brand_clean:
        draw.text((left_pad, c_y2 - 62 * S), brand_clean, fill=(148, 163, 184), font=font_brand)

    member_clean = (member_name or "MEMBER").strip().upper()
    id_clean = f" #{member_id}" if member_id else ""
    tier_clean = f" • {tier_name.strip().upper()}" if tier_name and tier_name.strip() and tier_name.strip().lower() not in ["none", "null"] else ""
    draw.text((left_pad, c_y2 - 36 * S), f"{member_clean}{tier_clean}{id_clean}", fill=(241, 245, 249), font=font_member)

    # ---------------- RIGHT SECTION (Off-White Grey) ----------------
    right_pad = split_x + 30 * S

    current = max(0, current_stamps)
    target = max(1, target_stamps)
    progress = min(1.0, current / target)

    # Hero Progress Ring
    ring_cx = right_pad + 80 * S
    ring_cy = c_y1 + (card_h // 2) - 10 * S
    ring_r = 75 * S
    ring_thickness = 13 * S

    track_bbox = [ring_cx - ring_r, ring_cy - ring_r, ring_cx + ring_r, ring_cy + ring_r]
    draw.arc(track_bbox, start=0, end=360, fill=(226, 232, 240), width=ring_thickness)
    start_angle = -90
    sweep_angle = int(360 * progress)
    if sweep_angle > 0:
        draw.arc(track_bbox, start=start_angle, end=start_angle + sweep_angle, fill=(24, 24, 27), width=ring_thickness)

    # Mathematically centered numbers inside the ring
    count_str = f"{current}/{target}"
    ideal_size = 56 * S
    if len(count_str) >= 7:
        ideal_size = 38 * S
    elif len(count_str) >= 5:
        ideal_size = 46 * S

    font_count = get_bebas_font(ideal_size)
    bbox = font_count.getbbox(count_str)
    render_x = ring_cx - (bbox[0] + bbox[2]) / 2
    render_y = ring_cy - (bbox[1] + bbox[3]) / 2
    draw.text((render_x, render_y), count_str, fill=(15, 23, 42), font=font_count)

    # Label outside below the ring
    lbl_str = "STAMPS"
    l_box = font_ring_outside_lbl.getbbox(lbl_str)
    l_render_x = ring_cx - (l_box[0] + l_box[2]) / 2
    draw.text((l_render_x, ring_cy + ring_r + 8 * S), lbl_str, fill=(100, 116, 139), font=font_ring_outside_lbl)

    # Middle Content: Reward Details
    text_x = ring_cx + ring_r + 30 * S

    # Optional CRM Image Thumbnail (Embedded cleanly on far right)
    if stamp_img_data:
        try:
            s_img = Image.open(io.BytesIO(stamp_img_data)).convert("RGBA")
            box_h = card_h - 48 * S
            box_w = int(box_h * 1.25)
            box_x = c_x2 - box_w - 20 * S
            box_y = c_y1 + 24 * S

            orig_w, orig_h = s_img.size
            scale = max(box_w / orig_w, box_h / orig_h)
            nw, nh = int(orig_w * scale), int(orig_h * scale)
            s_resized = s_img.resize((nw, nh), Image.Resampling.LANCZOS)

            cx_mid = (nw - box_w) // 2
            cy_mid = (nh - box_h) // 2
            s_cropped = s_resized.crop((cx_mid, cy_mid, cx_mid + box_w, cy_mid + box_h))

            mask = Image.new("L", (box_w, box_h), 0)
            m_draw = ImageDraw.Draw(mask)
            m_draw.rounded_rectangle([0, 0, box_w, box_h], radius=10 * S, fill=255)

            img.paste(s_cropped, (box_x, box_y), mask)
            draw.rounded_rectangle([box_x, box_y, box_x + box_w, box_y + box_h], radius=10 * S, outline=(226, 232, 240), width=1 * S)
        except Exception:
            pass

    title_text = (reward_text or "STAMP REWARD").strip().upper()
    sub_text = (reward_subtitle or f"COLLECT {target} STAMPS TO UNLOCK THIS REWARD").strip().upper()

    draw.text((text_x, c_y1 + 30 * S), title_text, fill=(15, 23, 42), font=font_title)
    draw.text((text_x, c_y1 + 65 * S), sub_text, fill=(100, 116, 139), font=font_sub)

    # Status badge pill
    rem = max(0, target - current)
    pill_text = f"★ {rem} MORE STAMP{'S' if rem > 1 else ''} TO UNLOCK" if rem > 0 else "🎉 REWARD UNLOCKED • CLAIM AT COUNTER"
    pb = font_pill.getbbox(pill_text)
    pw = pb[2] - pb[0]

    pill_y = c_y1 + 105 * S
    pill_bg = (241, 245, 249) if rem > 0 else (220, 252, 231)
    pill_border = (203, 213, 225) if rem > 0 else (134, 239, 172)
    pill_fg = (30, 41, 59) if rem > 0 else (22, 101, 52)

    draw.rounded_rectangle([text_x, pill_y, text_x + pw + 22 * S, pill_y + 36 * S], radius=8 * S, fill=pill_bg, outline=pill_border, width=1 * S)
    draw.text((text_x + 11 * S, pill_y + 4 * S), pill_text, fill=pill_fg, font=font_pill)

    # Footer note
    draw.text((text_x, c_y2 - 32 * S), "PRESENT AT COUNTER TO COLLECT STAMPS", fill=(148, 163, 184), font=font_footer)

    final = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    output = io.BytesIO()
    final.convert("RGB").save(output, format="PNG", quality=95)
    output.seek(0)
    return output


# ==============================================================================
# 2. Ultra-Compact Voucher Ticket Stub (1000px x 300px, 3.33:1 Ratio)
# ==============================================================================
def render_voucher_ticket_card(
    brand_name: str = "OASIS",
    member_name: str = "MEMBER",
    member_id: str = "",
    voucher_title: str = "CASH VOUCHER",
    voucher_value: str = "RM 1.00",
    voucher_code: str = "VOUCHER",
    expires_at: str = "LIMITED TIME",
    target_h: int = 300,
    voucher_img_data: Optional[bytes] = None,
    has_qr_code: bool = True
) -> io.BytesIO:
    """
    Ultra-sleek, short Voucher Ticket Stub (1000px x 300px, 3.33:1 aspect ratio).
    - Left 28%: Charcoal black with "OFFICIAL VOUCHER", Brand & Member ID
    - Middle: Dynamic Voucher Value, Title, Code Pill, and Expiry
    - If voucher_img_data is available from CRM, display the image in an elegant thumbnail card!
    - Right: Only shows QR code if voucher_code exists in CRM
    - 100% Bebas Neue Typography
    """
    S = 2
    target_w = 1000
    W = target_w * S
    H = target_h * S

    canvas_bg = (226, 232, 240)
    img = Image.new("RGBA", (W, H), canvas_bg)
    draw = ImageDraw.Draw(img)

    pad_x = 24 * S
    pad_y = 16 * S
    c_x1, c_y1 = pad_x, pad_y
    c_x2, c_y2 = W - pad_x, H - pad_y
    card_r = 18 * S

    # Drop shadow
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle([c_x1 + 4 * S, c_y1 + 5 * S, c_x2 + 4 * S, c_y2 + 5 * S], radius=card_r, fill=(15, 23, 42, 35))
    img = Image.alpha_composite(img, shadow)
    draw = ImageDraw.Draw(img)

    card_w = c_x2 - c_x1
    card_h = c_y2 - c_y1
    left_w = int(card_w * 0.28)
    split_x = c_x1 + left_w

    left_color = (24, 24, 27)
    right_color = (248, 250, 252)

    # Base card
    draw.rounded_rectangle([c_x1, c_y1, c_x2, c_y2], radius=card_r, fill=right_color)

    # Left dark section
    left_mask = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    l_draw = ImageDraw.Draw(left_mask)
    l_draw.rounded_rectangle([c_x1, c_y1, split_x, c_y2], radius=card_r, fill=left_color)
    l_draw.rectangle([split_x - card_r, c_y1, split_x, c_y2], fill=left_color)
    img = Image.alpha_composite(img, left_mask)
    draw = ImageDraw.Draw(img)

    # Ticket perforation notches at split line
    notch_r = 15 * S
    draw.ellipse([split_x - notch_r, c_y1 - notch_r, split_x + notch_r, c_y1 + notch_r], fill=canvas_bg)
    draw.ellipse([split_x - notch_r, c_y2 - notch_r, split_x + notch_r, c_y2 + notch_r], fill=canvas_bg)

    # Dashed tear line
    dash_len = 6 * S
    gap_len = 5 * S
    curr_y = c_y1 + notch_r + 4 * S
    y_end = c_y2 - notch_r - 4 * S
    while curr_y < y_end:
        draw.line([(split_x, curr_y), (split_x, min(curr_y + dash_len, y_end))], fill=(203, 213, 225), width=2 * S)
        curr_y += dash_len + gap_len

    # Fonts
    font_head = get_bebas_font(40 * S)
    font_brand = get_bebas_font(22 * S)
    font_member = get_bebas_font(17 * S)

    font_val = get_bebas_font(48 * S)
    font_title = get_bebas_font(24 * S)
    font_code = get_bebas_font(26 * S)
    font_meta = get_bebas_font(16 * S)

    # LEFT SECTION
    left_pad = c_x1 + 26 * S
    draw.text((left_pad, c_y1 + 45 * S), "OFFICIAL\nVOUCHER", fill=(255, 255, 255), font=font_head, spacing=4 * S)

    brand_clean = (brand_name or "").strip().upper()
    if brand_clean:
        draw.text((left_pad, c_y2 - 60 * S), brand_clean, fill=(148, 163, 184), font=font_brand)

    member_clean = (member_name or "MEMBER").strip().upper()
    id_clean = f" #{member_id}" if member_id else ""
    draw.text((left_pad, c_y2 - 34 * S), f"{member_clean}{id_clean}", fill=(100, 116, 139), font=font_member)

    # RIGHT SECTION
    right_pad = split_x + 30 * S

    # Optional QR code on the far right (strictly conditional if code exists)
    if has_qr_code and voucher_code and voucher_code.upper() not in ["NONE", "NULL", "VOUCHER"]:
        try:
            qr = qrcode.QRCode(version=1, box_size=8, border=0)
            qr.add_data(voucher_code)
            qr.make(fit=True)
            qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")
            qr_size = 78 * S
            qr_resized = qr_img.resize((qr_size, qr_size), Image.Resampling.NEAREST)
            qr_x = c_x2 - qr_size - 24 * S
            qr_y = c_y1 + (card_h - qr_size) // 2

            draw.rounded_rectangle([qr_x - 6 * S, qr_y - 6 * S, qr_x + qr_size + 6 * S, qr_y + qr_size + 6 * S], radius=8 * S, fill=(255, 255, 255), outline=(226, 232, 240), width=1 * S)
            img.paste(qr_resized, (qr_x, qr_y), qr_resized)
        except Exception:
            pass

    # Optional Voucher Image from CRM
    if voucher_img_data:
        try:
            v_img = Image.open(io.BytesIO(voucher_img_data)).convert("RGBA")
            box_h = card_h - 48 * S
            box_w = int(box_h * 1.2)  # 4:3 aspect
            box_x = right_pad
            box_y = c_y1 + 24 * S

            orig_w, orig_h = v_img.size
            scale = max(box_w / orig_w, box_h / orig_h)
            nw, nh = int(orig_w * scale), int(orig_h * scale)
            v_resized = v_img.resize((nw, nh), Image.Resampling.LANCZOS)

            cx_mid = (nw - box_w) // 2
            cy_mid = (nh - box_h) // 2
            v_cropped = v_resized.crop((cx_mid, cy_mid, cx_mid + box_w, cy_mid + box_h))

            mask = Image.new("L", (box_w, box_h), 0)
            m_draw = ImageDraw.Draw(mask)
            m_draw.rounded_rectangle([0, 0, box_w, box_h], radius=10 * S, fill=255)

            img.paste(v_cropped, (box_x, box_y), mask)
            draw.rounded_rectangle([box_x, box_y, box_x + box_w, box_y + box_h], radius=10 * S, outline=(226, 232, 240), width=1 * S)

            right_pad += box_w + 24 * S
        except Exception:
            pass

    # Details
    val_clean = (voucher_value or "REWARD").strip().upper()
    title_clean = (voucher_title or "SPECIAL OFFER").strip().upper()

    draw.text((right_pad, c_y1 + 30 * S), val_clean, fill=(15, 23, 42), font=font_val)
    draw.text((right_pad, c_y1 + 78 * S), title_clean, fill=(71, 85, 105), font=font_title)

    # Voucher Code Pill
    pill_top = c_y1 + 120 * S
    code_text = (voucher_code or "ACTIVE").upper()
    cb = font_code.getbbox(code_text)
    cw = cb[2] - cb[0]
    draw.rounded_rectangle([right_pad, pill_top, right_pad + cw + 28 * S, pill_top + 36 * S], radius=8 * S, fill=(241, 245, 249), outline=(203, 213, 225), width=1 * S)
    draw.text((right_pad + 14 * S, pill_top + 3 * S), code_text, fill=(24, 24, 27), font=font_code)

    # Expiry & Instructions
    draw.text((right_pad, c_y2 - 50 * S), f"⏰ EXPIRES: {expires_at.upper()}", fill=(100, 116, 139), font=font_meta)
    draw.text((right_pad, c_y2 - 28 * S), "PRESENT AT CASHIER TO REDEEM", fill=(148, 163, 184), font=font_meta)

    final = img.resize((target_w, target_h), Image.Resampling.LANCZOS)
    output = io.BytesIO()
    final.convert("RGB").save(output, format="PNG", quality=95)
    output.seek(0)
    return output


# ==============================================================================
# 3. Modern Counter Pass Member QR Badge
# ==============================================================================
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
        n_w = len(m_name) * 26
    draw.text(((W - n_w) // 2, 82), m_name, fill=(15, 23, 42), font=font_name)

    # Dynamic Tier / Member ID Badge Pill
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

    # 2. White QR Card Container
    card_w, card_h = 520, 520
    card_x = (W - card_w) // 2
    card_y = 195

    draw.rounded_rectangle([card_x, card_y + 8, card_x + card_w, card_y + card_h + 8], radius=48, fill=(216, 221, 229))
    draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=48, fill=(255, 255, 255), outline=(255, 255, 255), width=1)

    # 3. QR Code with Level H error correction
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

    # Center Brand Emblem
    if logo_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        resolved_logo = os.path.join(base_dir, "templates", "company_logo.png")
    else:
        resolved_logo = logo_path

    if resolved_logo and os.path.exists(resolved_logo):
        emblem = _get_cached_emblem(resolved_logo, l_diam=86)
        if emblem is not None:
            e_x = card_x + (card_w - emblem.width) // 2
            e_y = card_y + (card_h - emblem.height) // 2
            img.paste(emblem, (e_x, e_y), emblem)

    # 4. Metrics Shelf (Points, Rebate, Vouchers)
    shelf_x = card_x
    shelf_y = 740
    shelf_w = card_w
    shelf_h = 100

    draw.rounded_rectangle([shelf_x, shelf_y + 4, shelf_x + shelf_w, shelf_y + shelf_h + 4], radius=24, fill=(226, 232, 240))
    draw.rounded_rectangle([shelf_x, shelf_y, shelf_x + shelf_w, shelf_y + shelf_h], radius=24, fill=(255, 255, 255), outline=(226, 232, 240), width=1)

    col_w = shelf_w // 3
    div1_x = shelf_x + col_w
    div2_x = shelf_x + (col_w * 2)
    draw.line([div1_x, shelf_y + 20, div1_x, shelf_y + shelf_h - 20], fill=(226, 232, 240), width=1)
    draw.line([div2_x, shelf_y + 20, div2_x, shelf_y + shelf_h - 20], fill=(226, 232, 240), width=1)

    # Metric 1: Points
    p_val_str = f"{points:,}"
    try:
        pv_box = font_stat_val.getbbox(p_val_str)
        pv_w = pv_box[2] - pv_box[0]
    except Exception:
        pv_w = len(p_val_str) * 15
    col1_cx = shelf_x + col_w // 2
    draw.text((col1_cx - pv_w // 2, shelf_y + 22), p_val_str, fill=(15, 23, 42), font=font_stat_val)

    p_lbl_str = "POINTS"
    try:
        pl_box = font_stat_lbl.getbbox(p_lbl_str)
        pl_w = pl_box[2] - pl_box[0]
    except Exception:
        pl_w = len(p_lbl_str) * 8
    draw.text((col1_cx - pl_w // 2, shelf_y + 58), p_lbl_str, fill=(100, 116, 139), font=font_stat_lbl)

    # Metric 2: Cash Rebate
    reb_str = cash_rebate if cash_rebate else f"{currency} 0.00"
    try:
        rv_box = font_stat_val.getbbox(reb_str)
        rv_w = rv_box[2] - rv_box[0]
    except Exception:
        rv_w = len(reb_str) * 15
    col2_cx = shelf_x + col_w + col_w // 2
    draw.text((col2_cx - rv_w // 2, shelf_y + 22), reb_str, fill=(16, 185, 129), font=font_stat_val)

    r_lbl_str = "REBATE"
    try:
        rl_box = font_stat_lbl.getbbox(r_lbl_str)
        rl_w = rl_box[2] - rl_box[0]
    except Exception:
        rl_w = len(r_lbl_str) * 8
    draw.text((col2_cx - rl_w // 2, shelf_y + 58), r_lbl_str, fill=(100, 116, 139), font=font_stat_lbl)

    # Metric 3: Active Vouchers
    v_val_str = str(vouchers_count)
    try:
        vv_box = font_stat_val.getbbox(v_val_str)
        vv_w = vv_box[2] - vv_box[0]
    except Exception:
        vv_w = len(v_val_str) * 15
    col3_cx = shelf_x + (col_w * 2) + col_w // 2
    draw.text((col3_cx - vv_w // 2, shelf_y + 22), v_val_str, fill=(15, 23, 42), font=font_stat_val)

    v_lbl_str = "VOUCHERS"
    try:
        vl_box = font_stat_lbl.getbbox(v_lbl_str)
        vl_w = vl_box[2] - vl_box[0]
    except Exception:
        vl_w = len(v_lbl_str) * 8
    draw.text((col3_cx - vl_w // 2, shelf_y + 58), v_lbl_str, fill=(100, 116, 139), font=font_stat_lbl)

    # 5. Footer instruction
    footer_text = "SCAN AT COUNTER TO EARN & REDEEM POINTS"
    try:
        f_box = font_footer.getbbox(footer_text)
        f_w = f_box[2] - f_box[0]
    except Exception:
        f_w = len(footer_text) * 8
    draw.text(((W - f_w) // 2, 880), footer_text, fill=(148, 163, 184), font=font_footer)

    output = io.BytesIO()
    img.save(output, format="PNG", quality=95)
    output.seek(0)
    return output
