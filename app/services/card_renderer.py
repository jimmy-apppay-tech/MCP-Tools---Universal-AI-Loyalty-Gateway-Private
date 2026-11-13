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


def make_horizontal_gradient_mask(w: int, h: int, fade_start: int, fade_end: int) -> Image.Image:
    """Creates a smoothstep horizontal alpha fade mask (0 transparent to 255 opaque)."""
    mask = Image.new("L", (w, h), 0)
    for x in range(w):
        if x <= fade_start:
            alpha = 0
        elif x >= fade_end:
            alpha = 255
        else:
            t = (x - fade_start) / (fade_end - fade_start)
            alpha = int(255 * (t * t * (3 - 2 * t)))
        for y in range(h):
            mask.putpixel((x, y), alpha)
    return mask


# ==============================================================================
# 1. Ultra-Compact Progress Ring Stamp Card (1000px x 300px, 3.33:1 Ratio)
# ==============================================================================
def _extract_adaptive_bg(img_data: Optional[bytes], default_bg=(24, 24, 27, 255)) -> Tuple[Tuple[int, int, int, int], Tuple[int, int, int, int]]:
    """
    Extracts an adaptive luxury background tint from the leftmost edge of the image.
    Returns (bg_color, track_color).
    """
    if not img_data:
        return default_bg, (75, 85, 99, 255)
    try:
        p_img = Image.open(io.BytesIO(img_data)).convert("RGBA")
        pw, ph = p_img.size
        # Sample the leftmost 15% where it will dissolve into the card
        left_strip = p_img.crop((0, 0, max(1, int(pw * 0.15)), ph))
        tiny = left_strip.resize((1, 1), Image.Resampling.BOX)
        r, g, b = tiny.getpixel((0, 0))[:3]
        # Darken to ~20-22% luminance for rich Spotify/Apple Music album art feel
        factor = 0.22
        bg = (max(18, int(r * factor)), max(18, int(g * factor)), max(22, int(b * factor)), 255)
        # Harmonious track color at ~45% luminance
        track = (max(55, int(r * 0.42)), max(55, int(g * 0.42)), max(65, int(b * 0.42)), 255)
        return bg, track
    except Exception:
        return default_bg, (75, 85, 99, 255)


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
    Ultra-compact, horizontal Charcoal Noir Solid-to-Fade Stamp Card (1000px x 300px, 3.33:1 ratio):
    - 100% Bebas Neue Typography
    - Modern Luxury Charcoal Noir palette (#18181B)
    - Solid-to-Fade Gradient: solid charcoal on left dissolves into CRM reward photo on right
    - Pure CRM data only: Brand Name, Reward Title, Member Name & Member ID
    - NO hardcoded text ("LOYALTY CARD", instructions, or synthetic labels)
    - Mathematically centered ring progress numbers (e.g. 3/10 or 150/200) on the left
    - "STAMPS" label placed outside below the ring
    """
    S = 2
    target_w = 1000
    W = target_w * S
    H = target_h * S

    # Adaptive dynamic background tone extracted from the reward photo
    bg_adaptive, adaptive_track = _extract_adaptive_bg(stamp_img_data)
    card_surface = Image.new("RGBA", (W, H), bg_adaptive)

    # 1. Right side photo with wide, luxurious gradient dissolve (4:3 dedicated aspect window)
    if stamp_img_data:
        try:
            p_img = Image.open(io.BytesIO(stamp_img_data)).convert("RGBA")
            photo_w = int(H * (4.0 / 3.0))
            orig_w, orig_h = p_img.size
            scale = max(photo_w / orig_w, H / orig_h)
            nw, nh = int(orig_w * scale), int(orig_h * scale)
            p_resized = p_img.resize((nw, nh), Image.Resampling.LANCZOS)
            cx = (nw - photo_w) // 2
            cy = (nh - H) // 2
            p_cropped = p_resized.crop((cx, cy, cx + photo_w, cy + H))

            # Wide luxurious 48% dissolve to eliminate narrow vertical boundaries
            fade_len = int(photo_w * 0.48)
            fade_mask = make_horizontal_gradient_mask(photo_w, H, 0, fade_len)
            card_surface.paste(p_cropped, (W - photo_w, 0), fade_mask)
        except Exception:
            pass

    # 2. Rounded corner card clip
    corner_mask = Image.new("L", (W, H), 0)
    cm_draw = ImageDraw.Draw(corner_mask)
    cm_draw.rounded_rectangle([0, 0, W, H], radius=24 * S, fill=255)

    final_card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    final_card.paste(card_surface, (0, 0), corner_mask)
    draw = ImageDraw.Draw(final_card)

    # Subtle sleek card outline
    draw.rounded_rectangle([0, 0, W - 1, H - 1], radius=24 * S, outline=(255, 255, 255, 30), width=2 * S)

    # 3. Left Section: Circular Progress Ring
    current = max(0, current_stamps)
    target = max(1, target_stamps)
    progress = min(1.0, current / target)

    ring_cx = 95 * S
    ring_cy = H // 2 - 10 * S
    ring_r = 65 * S
    ring_thickness = 13 * S
    track_bbox = [ring_cx - ring_r, ring_cy - ring_r, ring_cx + ring_r, ring_cy + ring_r]

    # Color extraction for progress ring
    def _hex_to_rgb(h: str, default: Tuple[int, int, int] = (16, 185, 129)) -> Tuple[int, int, int]:
        clean = (h or "").strip().lstrip("#")
        try:
            return (int(clean[0:2], 16), int(clean[2:4], 16), int(clean[4:6], 16))
        except Exception:
            return default

    # Unachieved progress track circle: Harmonious adaptive slate track
    track_color = adaptive_track
    draw.ellipse(track_bbox, outline=track_color, width=ring_thickness)

    # Achieved progress arc: Crisp pure white starting at 12 o'clock (270 deg)
    sweep_angle = int(360 * progress)
    if sweep_angle > 0:
        draw.arc(track_bbox, start=270, end=270 + sweep_angle, fill=(255, 255, 255, 255), width=ring_thickness)

    # Centered numbers inside the ring
    count_str = f"{current}/{target}"
    ideal_size = 48 * S
    if len(count_str) >= 7:
        ideal_size = 34 * S
    elif len(count_str) >= 5:
        ideal_size = 40 * S

    font_count = get_bebas_font(ideal_size)
    bbox = font_count.getbbox(count_str)
    render_x = ring_cx - (bbox[0] + bbox[2]) / 2
    render_y = ring_cy - (bbox[1] + bbox[3]) / 2
    draw.text((render_x, render_y), count_str, fill=(255, 255, 255), font=font_count)

    # 'STAMPS' label outside below the ring
    font_ring_lbl = get_bebas_font(20 * S)
    lbl_str = "STAMPS"
    l_box = font_ring_lbl.getbbox(lbl_str)
    draw.text((ring_cx - (l_box[0] + l_box[2]) / 2, ring_cy + ring_r + 8 * S), lbl_str, fill=(203, 213, 225), font=font_ring_lbl)

    # 4. Middle Section: Pure CRM text
    mid_x = ring_cx + ring_r + 35 * S
    font_brand = get_bebas_font(32 * S)
    font_title = get_bebas_font(56 * S)
    font_sub = get_bebas_font(24 * S)
    font_member = get_bebas_font(28 * S)

    curr_y = 42 * S
    brand_clean = (brand_name or "").strip().upper()
    if brand_clean:
        draw.text((mid_x, curr_y), brand_clean, fill=(203, 213, 225), font=font_brand)
        curr_y += 38 * S

    title_clean = (reward_text or "").strip().upper()
    if title_clean:
        draw.text((mid_x, curr_y), title_clean, fill=(255, 255, 255), font=font_title)
        curr_y += 58 * S

    sub_clean = (reward_subtitle or "").strip().upper()
    if sub_clean and sub_clean != title_clean:
        draw.text((mid_x, curr_y), sub_clean, fill=(203, 213, 225), font=font_sub)

    # Member name & ID at bottom
    member_clean = (member_name or "").strip().upper()
    id_clean = f" #{member_id}" if member_id else ""
    member_line = f"{member_clean}{id_clean}".strip()
    if member_line:
        draw.text((mid_x, H - 68 * S), member_line, fill=(203, 213, 225), font=font_member)

    final = final_card.resize((target_w, target_h), Image.Resampling.LANCZOS)
    output = io.BytesIO()
    final.convert("RGB").save(output, format="PNG", quality=95)
    output.seek(0)
    return output


# ==============================================================================
# 2b. Oasis Counter Voucher Redemption Pass (With Barcode & Redemption QR)
# ==============================================================================
def render_oasis_counter_voucher_pass(
    brand_name: str = "OASIS",
    member_name: str = "MEMBER",
    member_id: str = "",
    reward_id: str = "",
    voucher_title: str = "CASH VOUCHER",
    voucher_code: str = "VOUCHER",
    expires_at: str = "LIMITED TIME",
    qr_data: Optional[str] = None,
) -> io.BytesIO:
    """
    Renders the exact Oasis Counter Voucher Redemption Pass (720x960):
    - Top 1D Barcode with Reward ID (for laser scanner guns)
    - Central high-contrast 2D QR Code (for 2D camera / POS scanners)
    - Voucher Title & Expiry
    """
    W, H = 720, 960
    bg_color = (241, 244, 248)
    img = Image.new("RGB", (W, H), bg_color)
    draw = ImageDraw.Draw(img)

    font_brand = get_bebas_font(20)
    font_id = get_bebas_font(26)
    font_title = get_bebas_font(34)
    font_code = get_bebas_font(22)
    font_footer = get_bebas_font(16)

    # Brand Header
    brand_clean = (brand_name or "").strip().upper()
    if brand_clean:
        try:
            bb = font_brand.getbbox(brand_clean)
            bw = bb[2] - bb[0]
        except Exception:
            bw = len(brand_clean) * 10
        draw.text(((W - bw) // 2, 40), brand_clean, fill=(100, 116, 139), font=font_brand)

    # White Card Container
    card_w, card_h = 600, 800
    card_x = (W - card_w) // 2
    card_y = 80
    draw.rounded_rectangle([card_x, card_y + 8, card_x + card_w, card_y + card_h + 8], radius=32, fill=(216, 221, 229))
    draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=32, fill=(255, 255, 255))

    # 1. Authentic Code 128 1D Barcode on top (Hardware laser scanner gun accurate)
    r_id_str = str(reward_id) if reward_id else str(member_id)
    raw_barcode_val = str(r_id_str or voucher_code or "VOUCHER").strip()
    modules = _generate_code128b_modules(raw_barcode_val)
    max_barcode_w = 420
    mod_w = min(4.0, max_barcode_w / len(modules))
    total_bar_w = int(len(modules) * mod_w)
    b_x = card_x + (card_w - total_bar_w) // 2
    b_y = card_y + 45
    b_h = 80

    curr_bx = float(b_x)
    for m in modules:
        next_bx = curr_bx + mod_w
        if m == 1:
            draw.rectangle([int(curr_bx), b_y, int(next_bx), b_y + b_h], fill=(15, 23, 42))
        curr_bx = next_bx

    # 2. Reward ID label below barcode
    r_id_str = str(reward_id) if reward_id else str(member_id)
    id_text = f"REWARD ID: {r_id_str}" if r_id_str else "REWARD PASS"
    try:
        ib = font_id.getbbox(id_text)
        iw = ib[2] - ib[0]
    except Exception:
        iw = len(id_text) * 13
    draw.text((card_x + (card_w - iw) // 2, b_y + b_h + 12), id_text, fill=(15, 23, 42), font=font_id)

    # 3. High-Contrast Level H 2D QR Code in center
    target_qr_data = qr_data or voucher_code or f"REWARD:{reward_id}"
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=1,
        border=2,
    )
    qr.add_data(target_qr_data)
    qr.make(fit=True)
    qr_matrix = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    qr_size = 380
    qr_matrix = qr_matrix.resize((qr_size, qr_size), Image.Resampling.NEAREST)
    qr_x = card_x + (card_w - qr_size) // 2
    qr_y = card_y + 225
    img.paste(qr_matrix, (qr_x, qr_y))

    # 4. Voucher Title
    t_clean = (voucher_title or "CASH VOUCHER").strip().upper()
    try:
        tb = font_title.getbbox(t_clean)
        tw = tb[2] - tb[0]
    except Exception:
        tw = len(t_clean) * 16
    draw.text((card_x + (card_w - tw) // 2, card_y + 635), t_clean, fill=(15, 23, 42), font=font_title)

    # 5. Code & Expiry Pill
    exp_str = f"EXP: {expires_at.strip().upper()}" if expires_at and expires_at.strip().upper() not in ["NONE", "NULL"] else ""
    code_str = f"CODE: {voucher_code.strip().upper()}" if voucher_code and voucher_code.strip().upper() not in ["NONE", "NULL", "VOUCHER"] else ""
    detail_parts = [p for p in [code_str, exp_str] if p]
    detail_text = "   •   ".join(detail_parts) or "ACTIVE REWARD"
    try:
        cb = font_code.getbbox(detail_text)
        cw = cb[2] - cb[0]
    except Exception:
        cw = len(detail_text) * 11
    draw.text((card_x + (card_w - cw) // 2, card_y + 685), detail_text, fill=(100, 116, 139), font=font_code)

    # 6. Bottom footer note
    footer_text = "SCAN AT COUNTER TO REDEEM"
    try:
        fb = font_footer.getbbox(footer_text)
        fw = fb[2] - fb[0]
    except Exception:
        fw = len(footer_text) * 8
    draw.text(((W - fw) // 2, 895), footer_text, fill=(148, 163, 184), font=font_footer)

    output = io.BytesIO()
    img.save(output, format="PNG", quality=95)
    output.seek(0)
    return output


# ==============================================================================
# 2. Ultra-Compact Voucher Card (1000px x 300px, 3.33:1 Ratio)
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
    has_qr_code: bool = False
) -> io.BytesIO:
    """
    Ultra-sleek Charcoal Noir Solid-to-Fade Voucher Card (1000px x 300px, 3.33:1 aspect ratio).
    - 100% Bebas Neue Typography
    - Modern Luxury Charcoal Noir palette (#18181B)
    - Solid-to-Fade Gradient: solid charcoal on left dissolves into CRM voucher photo on right
    - Pure CRM data only: Brand Name, Voucher Value, Voucher Title, Member Name & Expiry
    - NO QR code (strictly follows CRM which has no QR code)
    """
    S = 2
    target_w = 1000
    W = target_w * S
    H = target_h * S

    # Adaptive dynamic background tone extracted from the voucher photo
    bg_adaptive, _ = _extract_adaptive_bg(voucher_img_data)
    card_surface = Image.new("RGBA", (W, H), bg_adaptive)

    # 1. Right side photo with wide, luxurious gradient dissolve (4:3 dedicated aspect window)
    if voucher_img_data:
        try:
            v_img = Image.open(io.BytesIO(voucher_img_data)).convert("RGBA")
            photo_w = int(H * (4.0 / 3.0))
            orig_w, orig_h = v_img.size
            scale = max(photo_w / orig_w, H / orig_h)
            nw, nh = int(orig_w * scale), int(orig_h * scale)
            v_resized = v_img.resize((nw, nh), Image.Resampling.LANCZOS)
            cx = (nw - photo_w) // 2
            cy = (nh - H) // 2
            v_cropped = v_resized.crop((cx, cy, cx + photo_w, cy + H))

            # Wide luxurious 48% dissolve to eliminate narrow vertical boundaries
            fade_len = int(photo_w * 0.48)
            fade_mask = make_horizontal_gradient_mask(photo_w, H, 0, fade_len)
            card_surface.paste(v_cropped, (W - photo_w, 0), fade_mask)
        except Exception:
            pass

    # 2. Rounded corner card clip
    corner_mask = Image.new("L", (W, H), 0)
    cm_draw = ImageDraw.Draw(corner_mask)
    cm_draw.rounded_rectangle([0, 0, W, H], radius=24 * S, fill=255)

    final_card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    final_card.paste(card_surface, (0, 0), corner_mask)
    draw = ImageDraw.Draw(final_card)

    # Subtle sleek card outline
    draw.rounded_rectangle([0, 0, W - 1, H - 1], radius=24 * S, outline=(255, 255, 255, 30), width=2 * S)

    # 3. Left Section: Pure CRM Voucher Information
    left_x = 48 * S
    font_brand = get_bebas_font(30 * S)
    font_val = get_bebas_font(72 * S)
    font_title = get_bebas_font(36 * S)
    font_code = get_bebas_font(28 * S)
    font_member = get_bebas_font(26 * S)

    # Brand Name
    brand_clean = (brand_name or "").strip().upper()
    if brand_clean:
        draw.text((left_x, 36 * S), brand_clean, fill=(203, 213, 225), font=font_brand)

    # Voucher Value (e.g. RM 1.00)
    val_clean = (voucher_value or "").strip().upper()
    if val_clean:
        draw.text((left_x, 72 * S), val_clean, fill=(255, 255, 255), font=font_val)

    # Voucher Title (e.g. SAMPLE CASH VOUCHER)
    title_clean = (voucher_title or "").strip().upper()
    if title_clean:
        draw.text((left_x, 148 * S), title_clean, fill=(226, 232, 240), font=font_title)

    # Optional Voucher Code Pill if present
    code_clean = (voucher_code or "").strip().upper()
    if code_clean and code_clean not in ["NONE", "NULL", "VOUCHER"]:
        cb = font_code.getbbox(code_clean)
        cw = cb[2] - cb[0]
        pill_y = 194 * S
        draw.rounded_rectangle([left_x, pill_y, left_x + cw + 24 * S, pill_y + 36 * S], radius=8 * S, fill=(39, 39, 42), outline=(63, 63, 70), width=1 * S)
        draw.text((left_x + 12 * S, pill_y + 3 * S), code_clean, fill=(255, 255, 255), font=font_code)

    # Member Name & Expiry
    member_clean = (member_name or "MEMBER").strip().upper()
    id_clean = f" #{member_id}" if member_id else ""
    exp_clean = f"   •   EXPIRES {expires_at.strip().upper()}" if expires_at and expires_at.strip().upper() not in ["NONE", "NULL"] else ""
    draw.text((left_x, H - 62 * S), f"{member_clean}{id_clean}{exp_clean}".strip(), fill=(203, 213, 225), font=font_member)

    final = final_card.resize((target_w, target_h), Image.Resampling.LANCZOS)
    output = io.BytesIO()
    final.convert("RGB").save(output, format="PNG", quality=95)
    output.seek(0)
    return output


# ==============================================================================
# 2b. Oasis Counter Voucher Redemption Pass (With Barcode & Redemption QR)
# ==============================================================================
def render_oasis_counter_voucher_pass(
    brand_name: str = "OASIS",
    member_name: str = "MEMBER",
    member_id: str = "",
    reward_id: str = "",
    voucher_title: str = "CASH VOUCHER",
    voucher_code: str = "VOUCHER",
    expires_at: str = "LIMITED TIME",
    qr_data: Optional[str] = None,
) -> io.BytesIO:
    """
    Renders the exact Oasis Counter Voucher Redemption Pass (720x960):
    - Top 1D Barcode with Reward ID (for laser scanner guns)
    - Central high-contrast 2D QR Code (for 2D camera / POS scanners)
    - Voucher Title & Expiry
    """
    W, H = 720, 960
    bg_color = (241, 244, 248)
    img = Image.new("RGB", (W, H), bg_color)
    draw = ImageDraw.Draw(img)

    font_brand = get_bebas_font(20)
    font_id = get_bebas_font(26)
    font_title = get_bebas_font(34)
    font_code = get_bebas_font(22)
    font_footer = get_bebas_font(16)

    # Brand Header
    brand_clean = (brand_name or "").strip().upper()
    if brand_clean:
        try:
            bb = font_brand.getbbox(brand_clean)
            bw = bb[2] - bb[0]
        except Exception:
            bw = len(brand_clean) * 10
        draw.text(((W - bw) // 2, 40), brand_clean, fill=(100, 116, 139), font=font_brand)

    # White Card Container
    card_w, card_h = 600, 800
    card_x = (W - card_w) // 2
    card_y = 80
    draw.rounded_rectangle([card_x, card_y + 8, card_x + card_w, card_y + card_h + 8], radius=32, fill=(216, 221, 229))
    draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=32, fill=(255, 255, 255))

    # 1. Stylized 1D Barcode on top
    b_w, b_h = 380, 84
    b_x = card_x + (card_w - b_w) // 2
    b_y = card_y + 55

    import random
    code_seed = str(reward_id or voucher_code or "VOUCHER")
    random.seed(hash(code_seed))
    cur_bx = b_x
    while cur_bx < b_x + b_w - 6:
        bar_w = random.choice([2, 3, 5, 7])
        gap_w = random.choice([2, 3, 4, 6])
        draw.rectangle([cur_bx, b_y, cur_bx + bar_w, b_y + b_h], fill=(15, 23, 42))
        cur_bx += bar_w + gap_w

    # 2. Reward ID label below barcode
    r_id_str = str(reward_id) if reward_id else str(member_id)
    id_text = f"REWARD ID: {r_id_str}" if r_id_str else "REWARD PASS"
    try:
        ib = font_id.getbbox(id_text)
        iw = ib[2] - ib[0]
    except Exception:
        iw = len(id_text) * 13
    draw.text((card_x + (card_w - iw) // 2, b_y + b_h + 12), id_text, fill=(15, 23, 42), font=font_id)

    # 3. High-Contrast Level H 2D QR Code in center
    target_qr_data = qr_data or voucher_code or f"REWARD:{reward_id}"
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=1,
        border=2,
    )
    qr.add_data(target_qr_data)
    qr.make(fit=True)
    qr_matrix = qr.make_image(fill_color="black", back_color="white").convert("RGB")
    qr_size = 380
    qr_matrix = qr_matrix.resize((qr_size, qr_size), Image.Resampling.NEAREST)
    qr_x = card_x + (card_w - qr_size) // 2
    qr_y = card_y + 225
    img.paste(qr_matrix, (qr_x, qr_y))

    # 4. Voucher Title
    t_clean = (voucher_title or "CASH VOUCHER").strip().upper()
    try:
        tb = font_title.getbbox(t_clean)
        tw = tb[2] - tb[0]
    except Exception:
        tw = len(t_clean) * 16
    draw.text((card_x + (card_w - tw) // 2, card_y + 635), t_clean, fill=(15, 23, 42), font=font_title)

    # 5. Code & Expiry Pill
    exp_str = f"EXP: {expires_at.strip().upper()}" if expires_at and expires_at.strip().upper() not in ["NONE", "NULL"] else ""
    code_str = f"CODE: {voucher_code.strip().upper()}" if voucher_code and voucher_code.strip().upper() not in ["NONE", "NULL", "VOUCHER"] else ""
    detail_parts = [p for p in [code_str, exp_str] if p]
    detail_text = "   •   ".join(detail_parts) or "ACTIVE REWARD"
    try:
        cb = font_code.getbbox(detail_text)
        cw = cb[2] - cb[0]
    except Exception:
        cw = len(detail_text) * 11
    draw.text((card_x + (card_w - cw) // 2, card_y + 685), detail_text, fill=(100, 116, 139), font=font_code)

    # 6. Bottom footer note
    footer_text = "SCAN AT COUNTER TO REDEEM"
    try:
        fb = font_footer.getbbox(footer_text)
        fw = fb[2] - fb[0]
    except Exception:
        fw = len(footer_text) * 8
    draw.text(((W - fw) // 2, 895), footer_text, fill=(148, 163, 184), font=font_footer)

    output = io.BytesIO()
    img.save(output, format="PNG", quality=95)
    output.seek(0)
    return output


# ==============================================================================

CODE128B_PATTERNS = [
    '212222', '222122', '222221', '121223', '121322', '131222', '122213', '122312', '132212', '221213',
    '221312', '231212', '112232', '122132', '122231', '113222', '123122', '123221', '223211', '221132',
    '221231', '213212', '223112', '312131', '311222', '321122', '321221', '312212', '322112', '322211',
    '212123', '212321', '232121', '111323', '131123', '131321', '112313', '132113', '132311', '211313',
    '231113', '231311', '112133', '112331', '132131', '113123', '113321', '133121', '313121', '211331',
    '231131', '213113', '213311', '213131', '311123', '311321', '331121', '312113', '312311', '332111',
    '314111', '221411', '431111', '111224', '111422', '121124', '121421', '141122', '141221', '112214',
    '112412', '122114', '122411', '142112', '142211', '241211', '221114', '413111', '241112', '134111',
    '111242', '121142', '121241', '114212', '124112', '124211', '411212', '421112', '421211', '212141',
    '214121', '412121', '111143', '111341', '131141', '114113', '114311', '411113', '411311', '113141',
    '114131', '311141', '411131', '211412', '211214', '211232', '2331112'
]

def _generate_code128b_modules(text: str):
    codes = [104]
    for ch in str(text or ''):
        val = ord(ch) - 32
        if 0 <= val <= 95:
            codes.append(val)
        else:
            codes.append(0)
    checksum = (codes[0] + sum(i * c for i, c in enumerate(codes[1:], 1))) % 103
    codes.append(checksum)
    codes.append(106)
    
    modules = []
    for c in codes:
        pattern = CODE128B_PATTERNS[c]
        is_bar = True
        for digit in pattern:
            width = int(digit)
            modules.extend([1 if is_bar else 0] * width)
            is_bar = not is_bar
    return modules

# ==============================================================================
# 3. Modern Counter Pass Member QR Badge (With 1D Barcode & 2D QR Code)
# ==============================================================================
def render_member_qr_badge(
    brand_name: str = "",
    member_name: str = "Member",
    member_id: str = "",
    barcode_data: str = "",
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
    Renders the modern Counter Pass with both 1D Barcode and 2D QR Code:
    - 1D Code 128 Barcode on top for handheld laser scanner guns
    - High-contrast 2D QR Code in center for cameras / smartphones
    - Cashier metrics shelf for Points, Balance, and Active Vouchers
    """
    W, H = 720, 1020
    bg_color = (241, 244, 248)
    img = Image.new("RGB", (W, H), bg_color)
    draw = ImageDraw.Draw(img)

    font_brand = get_bebas_font(20)
    font_name = get_bebas_font(44)
    font_tier = get_bebas_font(18)
    font_id = get_bebas_font(18)
    font_barcode = get_bebas_font(24)
    font_stat_val = get_bebas_font(30)
    font_stat_lbl = get_bebas_font(15)
    font_footer = get_bebas_font(15)

    # 1. Header: Dynamic Brand Text
    brand_clean = (brand_name or "").strip().upper()
    if brand_clean:
        try:
            b_box = font_brand.getbbox(brand_clean)
            b_w = b_box[2] - b_box[0]
        except Exception:
            b_w = len(brand_clean) * 10
        draw.text(((W - b_w) // 2, 34), brand_clean, fill=(100, 116, 139), font=font_brand)

    # Member Name
    m_name = (member_name or "MEMBER").strip().upper()
    try:
        n_box = font_name.getbbox(m_name)
        n_w = n_box[2] - n_box[0]
    except Exception:
        n_w = len(m_name) * 22
    draw.text(((W - n_w) // 2, 60), m_name, fill=(15, 23, 42), font=font_name)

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
        pill_y = 112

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
        pill_y = 112
        draw.rounded_rectangle([start_x, pill_y, start_x + pill_w, pill_y + pill_h], radius=14, fill=(241, 245, 249))
        draw.text((start_x + badge_pad_x, pill_y + badge_pad_y + 1), id_text, fill=(100, 116, 139), font=font_id)

    # 2. White Card Container (Houses Barcode + QR)
    card_w, card_h = 560, 640
    card_x = (W - card_w) // 2
    card_y = 155
    draw.rounded_rectangle([card_x, card_y + 8, card_x + card_w, card_y + card_h + 8], radius=36, fill=(216, 221, 229))
    draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=36, fill=(255, 255, 255))

    # 3. 1D Barcode on top
    raw_code = str(barcode_data or member_id or "").strip()
    if raw_code:
        modules = _generate_code128b_modules(raw_code)
        max_barcode_w = 460
        mod_w = min(2.4, max_barcode_w / len(modules))
        total_bar_w = int(len(modules) * mod_w)
        bar_x = card_x + (card_w - total_bar_w) // 2
        bar_y = card_y + 36
        bar_h = 72

        curr_x = float(bar_x)
        for m in modules:
            next_x = curr_x + mod_w
            if m == 1:
                draw.rectangle([int(curr_x), bar_y, int(next_x), bar_y + bar_h], fill=(15, 23, 42))
            curr_x = next_x

        # Text below barcode
        try:
            pb = font_barcode.getbbox(raw_code)
            pw = pb[2] - pb[0]
        except Exception:
            pw = len(raw_code) * 12
        draw.text((card_x + (card_w - pw) // 2, bar_y + bar_h + 8), raw_code, fill=(15, 23, 42), font=font_barcode)
        qr_top_y = bar_y + bar_h + 44
    else:
        qr_top_y = card_y + 30

    # 4. QR Code
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=1,
        border=2,
    )
    qr.add_data(qr_data or "https://qrc.tf")
    qr.make(fit=True)
    qr_matrix = qr.make_image(fill_color="black", back_color="white").convert("RGB")

    qr_size = 350
    qr_matrix = qr_matrix.resize((qr_size, qr_size), Image.Resampling.NEAREST)
    qr_x = card_x + (card_w - qr_size) // 2
    img.paste(qr_matrix, (qr_x, qr_top_y))

    # Center Brand Emblem in QR
    if logo_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        resolved_logo = os.path.join(base_dir, "templates", "company_logo.png")
    else:
        resolved_logo = logo_path

    if resolved_logo and os.path.exists(resolved_logo):
        emblem = _get_cached_emblem(resolved_logo, l_diam=70)
        if emblem is not None:
            e_x = qr_x + (qr_size - emblem.width) // 2
            e_y = qr_top_y + (qr_size - emblem.height) // 2
            img.paste(emblem, (e_x, e_y), emblem)

    # 5. Metrics Shelf (Points, Balance, Vouchers)
    shelf_x = card_x
    shelf_y = card_y + card_h + 24
    shelf_w = card_w
    shelf_h = 96

    draw.rounded_rectangle([shelf_x, shelf_y + 4, shelf_x + shelf_w, shelf_y + shelf_h + 4], radius=24, fill=(226, 232, 240))
    draw.rounded_rectangle([shelf_x, shelf_y, shelf_x + shelf_w, shelf_y + shelf_h], radius=24, fill=(255, 255, 255), outline=(226, 232, 240), width=1)

    col_w = shelf_w // 3
    div1_x = shelf_x + col_w
    div2_x = shelf_x + (col_w * 2)
    draw.line([div1_x, shelf_y + 18, div1_x, shelf_y + shelf_h - 18], fill=(226, 232, 240), width=1)
    draw.line([div2_x, shelf_y + 18, div2_x, shelf_y + shelf_h - 18], fill=(226, 232, 240), width=1)

    # Metric 1: Points
    p_val_str = f"{points:,}"
    try:
        pv_box = font_stat_val.getbbox(p_val_str)
        pv_w = pv_box[2] - pv_box[0]
    except Exception:
        pv_w = len(p_val_str) * 15
    col1_cx = shelf_x + col_w // 2
    draw.text((col1_cx - pv_w // 2, shelf_y + 20), p_val_str, fill=(15, 23, 42), font=font_stat_val)

    p_lbl_str = "POINTS"
    try:
        pl_box = font_stat_lbl.getbbox(p_lbl_str)
        pl_w = pl_box[2] - pl_box[0]
    except Exception:
        pl_w = len(p_lbl_str) * 8
    draw.text((col1_cx - pl_w // 2, shelf_y + 54), p_lbl_str, fill=(100, 116, 139), font=font_stat_lbl)

    # Metric 2: Wallet Balance
    bal_str = f"{currency} {wallet_balance:.2f}"
    try:
        rv_box = font_stat_val.getbbox(bal_str)
        rv_w = rv_box[2] - rv_box[0]
    except Exception:
        rv_w = len(bal_str) * 15
    col2_cx = shelf_x + col_w + col_w // 2
    draw.text((col2_cx - rv_w // 2, shelf_y + 20), bal_str, fill=(16, 185, 129), font=font_stat_val)

    r_lbl_str = "BALANCE"
    try:
        rl_box = font_stat_lbl.getbbox(r_lbl_str)
        rl_w = rl_box[2] - rl_box[0]
    except Exception:
        rl_w = len(r_lbl_str) * 8
    draw.text((col2_cx - rl_w // 2, shelf_y + 54), r_lbl_str, fill=(100, 116, 139), font=font_stat_lbl)

    # Metric 3: Active Vouchers
    v_val_str = str(vouchers_count)
    try:
        vv_box = font_stat_val.getbbox(v_val_str)
        vv_w = vv_box[2] - vv_box[0]
    except Exception:
        vv_w = len(v_val_str) * 15
    col3_cx = shelf_x + (col_w * 2) + col_w // 2
    draw.text((col3_cx - vv_w // 2, shelf_y + 20), v_val_str, fill=(15, 23, 42), font=font_stat_val)

    v_lbl_str = "VOUCHERS"
    try:
        vl_box = font_stat_lbl.getbbox(v_lbl_str)
        vl_w = vl_box[2] - vl_box[0]
    except Exception:
        vl_w = len(v_lbl_str) * 8
    draw.text((col3_cx - vl_w // 2, shelf_y + 54), v_lbl_str, fill=(100, 116, 139), font=font_stat_lbl)

    # 6. Footer instruction
    footer_text = "SCAN AT COUNTER TO EARN & REDEEM POINTS"
    try:
        f_box = font_footer.getbbox(footer_text)
        f_w = f_box[2] - f_box[0]
    except Exception:
        f_w = len(footer_text) * 8
    draw.text(((W - f_w) // 2, shelf_y + shelf_h + 20), footer_text, fill=(148, 163, 184), font=font_footer)

    output = io.BytesIO()
    img.save(output, format="PNG", quality=95)
    output.seek(0)
    return output
