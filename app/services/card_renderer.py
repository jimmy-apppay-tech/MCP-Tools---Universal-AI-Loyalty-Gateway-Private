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
def get_font(size: int, bold: bool = False, extra_bold: bool = False):
    m_fname = "Montserrat-Bold.ttf" if (bold or extra_bold) else "Montserrat-Regular.ttf"
    j_fname = "PlusJakartaSans-ExtraBold.ttf" if extra_bold else ("PlusJakartaSans-Bold.ttf" if bold else "PlusJakartaSans-Regular.ttf")
    fname = "arialbd.ttf" if (bold or extra_bold) else "arial.ttf"
    candidates = [
        os.path.join("app", "assets", "fonts", m_fname),
        os.path.join("app", "assets", "fonts", j_fname),
        os.path.join("app", "assets", "fonts", "PlusJakartaSans-Bold.ttf" if (bold or extra_bold) else "PlusJakartaSans-Regular.ttf"),
        os.path.join("app", "assets", "fonts", fname),
        os.path.join(r"C:\Windows\Fonts", fname),
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if (bold or extra_bold) else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for font_path in candidates:
        if os.path.exists(font_path):
            try:
                return ImageFont.truetype(font_path, size)
            except Exception:
                pass
    return ImageFont.load_default()


@lru_cache(maxsize=32)
def get_space_grotesk_font(size: int, weight: int = 500):
    sg_path = os.path.join("app", "assets", "fonts", "SpaceGrotesk-Variable.ttf")
    if os.path.exists(sg_path):
        try:
            f = ImageFont.truetype(sg_path, size)
            try:
                f.set_variation_by_axes([max(300, min(700, int(weight)))])
            except Exception:
                pass
            return f
        except Exception:
            pass
    return get_font(size, bold=(weight >= 600))


@lru_cache(maxsize=16)
def _get_cached_emblem(resolved_logo: str, l_diam: int = 86) -> Optional[Image.Image]:
    if not resolved_logo:
        return None
    try:
        if resolved_logo.startswith(("http://", "https://")):
            import httpx
            resp = httpx.get(resolved_logo, timeout=5.0)
            if resp.status_code != 200:
                return None
            logo = Image.open(io.BytesIO(resp.content)).convert("RGBA")
        elif os.path.exists(resolved_logo):
            logo = Image.open(resolved_logo).convert("RGBA")
        else:
            return None
        # 4x supersampled circular crop for razor-sharp anti-aliased edges
        ss = l_diam * 4
        logo_ss = logo.resize((ss, ss), Image.Resampling.LANCZOS)
        mask_ss = Image.new("L", (ss, ss), 0)
        ImageDraw.Draw(mask_ss).ellipse([0, 0, ss - 1, ss - 1], fill=255)
        emblem_ss = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
        emblem_ss.paste(logo_ss, (0, 0), mask_ss)
        return emblem_ss.resize((l_diam, l_diam), Image.Resampling.LANCZOS)
    except Exception:
        return None


@lru_cache(maxsize=16)
def _get_cached_tier_icon(tier_image_src: str, size: int = 26) -> Optional[Image.Image]:
    if not tier_image_src:
        return None
    try:
        if tier_image_src.startswith(("http://", "https://")):
            import httpx
            resp = httpx.get(tier_image_src, timeout=5.0)
            if resp.status_code != 200:
                return None
            im = Image.open(io.BytesIO(resp.content)).convert("RGBA")
        elif os.path.exists(tier_image_src):
            im = Image.open(tier_image_src).convert("RGBA")
        else:
            return None
        im.thumbnail((size, size), Image.Resampling.LANCZOS)
        return im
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


def _render_compact_4_3_stamp_card(
    campaign_name: str,
    member_name: str,
    current_stamps: int,
    target_stamps: int,
    stamp_img_data: Optional[bytes] = None,
) -> io.BytesIO:
    """Render a 4:3 (1200x900) black-background Montserrat stamp card for targets <= 10."""
    W, H = 1200, 620
    img = Image.new("RGBA", (W, H), (13, 13, 15, 255))
    draw = ImageDraw.Draw(img)

    title_font = get_font(64, bold=True)
    footer_font = get_font(36, bold=True)
    name_font = get_font(36, bold=False)

    # Top: Campaign name only if explicitly provided
    if campaign_name and campaign_name.strip():
        import textwrap
        title = campaign_name.strip().upper()
        title_lines = textwrap.wrap(title, width=22)[:2]
        for idx, line in enumerate(title_lines):
            draw.text((72, 42 + idx * 72), line, font=title_font, fill=(255, 255, 255, 255))

    # Center: 2 rows of up to 5 stamp circles
    cols = min(5, max(1, target_stamps))
    rows = 2 if target_stamps > 5 else 1
    r = 74
    gap_x = 34
    gap_y = 38
    grid_w = cols * (2 * r) + (cols - 1) * gap_x
    grid_h = rows * (2 * r) + (rows - 1) * gap_y
    start_x = (W - grid_w) // 2 + r
    start_y = (H - 80 - grid_h) // 2 + r

    # Pre-build circular stamp icon from stamp_img_data if provided
    stamp_icon = None
    ir = r - 8
    if stamp_img_data:
        try:
            s_img = Image.open(io.BytesIO(stamp_img_data)).convert("RGBA")
            d_size = ir * 2
            ow, oh = s_img.size
            scale = max(d_size / ow, d_size / oh)
            s_resized = s_img.resize((int(ow * scale), int(oh * scale)), Image.Resampling.LANCZOS)
            cx0 = (s_resized.width - d_size) // 2
            cy0 = (s_resized.height - d_size) // 2
            s_cropped = s_resized.crop((cx0, cy0, cx0 + d_size, cy0 + d_size))
            mask = Image.new("L", (d_size, d_size), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, d_size, d_size), fill=255)
            stamp_icon = Image.new("RGBA", (d_size, d_size), (0, 0, 0, 0))
            stamp_icon.paste(s_cropped, (0, 0), mask)
        except Exception:
            stamp_icon = None

    for i in range(target_stamps):
        row = i // 5
        col = i % 5
        cx = start_x + col * (2 * r + gap_x)
        cy = start_y + row * (2 * r + gap_y)
        if i < current_stamps:
            # Earned: white outer ring + CRM stamp image (or smiley fallback)
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 255))
            if stamp_icon is not None:
                img.paste(stamp_icon, (cx - ir, cy - ir), stamp_icon)
            else:
                draw.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=(250, 204, 21, 255), outline=(24, 24, 27, 255), width=3)
                draw.ellipse([cx - 20, cy - 16, cx - 10, cy - 6], fill=(24, 24, 27, 255))
                draw.ellipse([cx + 10, cy - 16, cx + 20, cy - 6], fill=(24, 24, 27, 255))
                draw.arc([cx - 24, cy - 8, cx + 24, cy + 26], start=15, end=165, fill=(24, 24, 27, 255), width=4)
        else:
            # Empty slot
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(32, 34, 38, 255), outline=(90, 96, 106, 255), width=3)

    # Bottom: progress on left, member name on right
    draw.text((72, H - 102), f"{current_stamps} / {target_stamps} STAMPS", font=footer_font, fill=(255, 255, 255, 255))
    if member_name:
        m_txt = member_name.strip().upper()[:24]
        bbox = draw.textbbox((0, 0), m_txt, font=name_font)
        mw = bbox[2] - bbox[0]
        draw.text((W - 72 - mw, H - 102), m_txt, font=name_font, fill=(209, 213, 219, 255))

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out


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
    if 0 < int(target_stamps or 0) <= 10:
        return _render_compact_4_3_stamp_card(
            campaign_name="",
            member_name=member_name,
            current_stamps=int(current_stamps or 0),
            target_stamps=int(target_stamps),
            stamp_img_data=stamp_img_data,
        )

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


def _generate_code128_auto(text: str):
    """
    High-density Code 128 barcode generator:
    - Mode C for digits (pairs)
    - Mode B fallback for alphanumeric
    """
    text = str(text or "").strip()
    if not text:
        return []

    if text.isdigit() and len(text) >= 2:
        if len(text) % 2 == 0:
            codes = [105]  # Start C
            for i in range(0, len(text), 2):
                codes.append(int(text[i:i+2]))
        else:
            codes = [105]  # Start C
            for i in range(0, len(text) - 1, 2):
                codes.append(int(text[i:i+2]))
            codes.append(100)  # Switch to Mode B for remaining single digit
            val = ord(text[-1]) - 32
            codes.append(val if 0 <= val <= 95 else 0)
    else:
        codes = [104]  # Start B
        for ch in text:
            val = ord(ch) - 32
            codes.append(val if 0 <= val <= 95 else 0)

    checksum = (codes[0] + sum(i * c for i, c in enumerate(codes[1:], 1))) % 103
    codes.append(checksum)
    codes.append(106)  # Stop

    modules = []
    for c in codes:
        pattern = CODE128B_PATTERNS[c]
        is_bar = True
        for digit in pattern:
            width = int(digit)
            modules.extend([1 if is_bar else 0] * width)
            is_bar = not is_bar
    return modules


# Backward compatibility alias
_generate_code128b_modules = _generate_code128_auto


# ==============================================================================
# 2b. Oasis Counter Voucher Redemption Pass (With Barcode & Redemption QR)
# ==============================================================================
def render_oasis_counter_voucher_pass(
    brand_name: str = "OASIS",
    member_name: str = "MEMBER",
    member_id: str = "",
    reward_id: str = "",
    voucher_title: str = "CASH VOUCHER",
    voucher_value: str = "RM 1.00",
    voucher_code: str = "VOUCHER",
    expires_at: str = "LIMITED TIME",
    qr_data: Optional[str] = None,
    voucher_img_data: Optional[bytes] = None,
) -> io.BytesIO:
    """
    Renders the exact Oasis Counter Voucher Redemption Pass following Canva layout:
    - Top Banner (0 to 450px): Direct CRM promotional voucher image (or fallback voucher banner)
    - Mid Container (450 to 1112px): Clean pure white pass body with:
      1. Code 128 Barcode with REWARD ID (Counter scanner ready)
      2. High-contrast 2D QR Code with Level H error correction (POS ready)
      3. 'SCAN AT COUNTER TO REDEEM' instructional footer
    """
    # Proportions aligned with Canva layout (528x816 scaled to 720x1112)
    W, H = 720, 1112
    scale = 720.0 / 528.0

    img = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    font_id = get_bebas_font(int(22 * scale))
    font_footer = get_bebas_font(int(18 * scale))

    # 1. Top Voucher Image Banner (exact image from CRM)
    banner_w = W
    banner_h = int(330 * scale) # 450px

    if voucher_img_data:
        try:
            v_raw = Image.open(io.BytesIO(voucher_img_data)).convert("RGB")
            v_banner = v_raw.resize((banner_w, banner_h), Image.Resampling.LANCZOS)
            img.paste(v_banner, (0, 0))
        except Exception as e:
            logger.warning(f"Failed to decode voucher_img_data: {e}")
            voucher_img_data = None

    if not voucher_img_data:
        # Fallback to generated ticket card if no raw CRM picture is provided
        v_bio = render_voucher_ticket_card(
            brand_name=brand_name,
            member_name=member_name,
            member_id=member_id,
            voucher_title=voucher_title,
            voucher_value=voucher_value,
            voucher_code=voucher_code,
            expires_at=expires_at,
            target_h=300,
            has_qr_code=False,
            corner_radius=0,
        )
        v_card = Image.open(v_bio).convert("RGBA")
        v_resized = v_card.resize((banner_w, banner_h), Image.Resampling.LANCZOS)
        img.paste(v_resized, (0, 0))

    # 2. 1D Barcode (Code 128)
    r_id_str = str(reward_id) if reward_id else str(member_id)
    raw_barcode_val = str(r_id_str or voucher_code or "VOUCHER").strip()
    modules = _generate_code128_auto(raw_barcode_val)
    max_barcode_w = int(310 * scale)
    mod_w = min(4.5, max_barcode_w / len(modules))
    total_bar_w = int(len(modules) * mod_w)
    b_x = (W - total_bar_w) // 2
    b_y = int(360 * scale)
    b_h = int(65 * scale)

    curr_bx = float(b_x)
    for m in modules:
        next_bx = curr_bx + mod_w
        if m == 1:
            draw.rectangle([int(curr_bx), b_y, int(next_bx), b_y + b_h], fill=(15, 23, 42))
        curr_bx = next_bx

    # 3. REWARD ID label
    id_text = f"REWARD ID: {r_id_str}" if r_id_str else "REWARD PASS"
    try:
        ib = font_id.getbbox(id_text)
        iw = ib[2] - ib[0]
    except Exception:
        iw = len(id_text) * 15
    draw.text(((W - iw) // 2, b_y + b_h + int(8 * scale)), id_text, fill=(15, 23, 42), font=font_id)

    # 4. 2D QR Code (Version 5, 37x37 matrix, Error Correction Q, matching official app format)
    target_qr_data = qr_data or voucher_code or f"REWARD:{reward_id}"
    qr = qrcode.QRCode(
        version=5,
        error_correction=qrcode.constants.ERROR_CORRECT_Q,
        box_size=1,
        border=2,
    )
    qr.add_data(target_qr_data)
    try:
        qr.make(fit=False)
    except Exception:
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_Q,
            box_size=1,
            border=2,
        )
        qr.add_data(target_qr_data)
        qr.make(fit=True)
    qr_matrix = qr.make_image(fill_color=(15, 23, 42), back_color="white").convert("RGB")

    # Enlarged physical display size (from 300px to 380px for superior scanner gun read speed)
    qr_size = int(280 * scale) # ~381px
    qr_matrix = qr_matrix.resize((qr_size, qr_size), Image.Resampling.NEAREST)
    qr_x = (W - qr_size) // 2
    qr_y = int(485 * scale)
    img.paste(qr_matrix, (qr_x, qr_y))

    # 5. Voucher Title label (matches official app modal popup)
    footer_text = str(voucher_title or "SAMPLE CASH VOUCHER").upper()
    try:
        fb = font_footer.getbbox(footer_text)
        fw = fb[2] - fb[0]
    except Exception:
        fw = len(footer_text) * 12
    footer_y = qr_y + qr_size + int(14 * scale)
    draw.text(((W - fw) // 2, footer_y), footer_text, fill=(15, 23, 42), font=font_footer)

    output = io.BytesIO()
    img.save(output, format="PNG", compress_level=1)
    output.seek(0)
    return output


# ==============================================================================
# 4. Digital Member Info Pass (No QR — Name, HP, Birthday, Tier, Balance, Points, Vouchers)
# ==============================================================================
def render_member_info_pass(
    brand_name: str = "",
    member_name: str = "Member",
    phone: str = "",
    birthday: str = "",
    header_bg: str = "#161618",
    header_text: str = "#FFFFFF",
    tier_name: Optional[str] = None,
    tier_image: Optional[str] = None,
    wallet_balance: float = 0.0,
    points: int = 0,
    vouchers_count: int = 0,
    logo_path: Optional[str] = None,
    currency: str = "RM",
) -> io.BytesIO:
    """Renders a 1:1 (1000x1000) Member Info Profile card with large Montserrat typography."""
    from datetime import datetime

    def _hex_to_rgb(hx: str, default=(22, 22, 24)):
        try:
            s = str(hx or "").strip().lstrip("#")
            if len(s) == 6:
                return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        except Exception:
            pass
        return default

    def _fmt_bday(raw: str) -> str:
        s = str(raw or "").strip()
        if not s or s.lower() in ("none", "null", "0000-00-00"):
            return "Not Set"
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(s[:10], fmt).strftime("%d-%b-%Y")
            except Exception:
                pass
        return s

    W, H = 1000, 1000
    img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)

    hdr_rgb = _hex_to_rgb(header_bg, (22, 22, 24))
    txt_rgb = _hex_to_rgb(header_text, (255, 255, 255))

    # Top header band (compact, merchant name only)
    draw.rectangle([0, 0, W, 140], fill=(*hdr_rgb, 255))
    f_brand = get_font(52, bold=True)
    f_tier = get_font(24, bold=True)
    f_name = get_font(64, bold=True)
    f_meta = get_font(46, bold=True)
    f_lbl = get_font(28, bold=True)
    f_val = get_font(52, bold=True)

    b_txt = (brand_name or "MEMBERSHIP").strip().upper()[:22]
    draw.text((64, 42), b_txt, font=f_brand, fill=(*txt_rgb, 255))

    # Member details (left) - wrap name up to 2 lines if wider than 560px (avoids tier badge)
    raw_name = (member_name or "Member").strip()
    name_lines = []
    cur_line = ""
    for word in raw_name.split():
        cand = f"{cur_line} {word}".strip() if cur_line else word
        if draw.textbbox((0, 0), cand, font=f_name)[2] <= 560:
            cur_line = cand
        else:
            if cur_line:
                name_lines.append(cur_line)
                cur_line = word
            else:
                name_lines.append(cand[:16])
                cur_line = cand[16:]
        if len(name_lines) == 2:
            break
    if cur_line and len(name_lines) < 2:
        name_lines.append(cur_line)
    if not name_lines:
        name_lines = ["Member"]

    y_cursor = 195 if len(name_lines) > 1 else 210
    for ln in name_lines[:2]:
        draw.text((64, y_cursor), ln, font=f_name, fill=(17, 24, 39, 255))
        y_cursor += 72

    meta_y1 = 365 if len(name_lines) > 1 else 315
    meta_y2 = meta_y1 + 65
    phone_disp = str(phone or "Not Set").strip()
    bday_disp = _fmt_bday(birthday)
    draw.text((64, meta_y1), f"Phone:  {phone_disp}", font=f_meta, fill=(55, 65, 81, 255))
    draw.text((64, meta_y2), f"Birthday:  {bday_disp}", font=f_meta, fill=(55, 65, 81, 255))

    # Tier logo + tier name (right side of member name, tier name below logo, no background)
    tier_logo_img = None
    if tier_image and str(tier_image).startswith("http"):
        try:
            import httpx
            tr = httpx.get(str(tier_image), timeout=3.0)
            if tr.status_code == 200:
                tier_logo_img = Image.open(io.BytesIO(tr.content)).convert("RGBA").resize((150, 150), Image.Resampling.LANCZOS)
        except Exception:
            pass

    right_anchor_x = W - 64
    if tier_name:
        t_txt = str(tier_name).strip().upper()[:22]
        tb = draw.textbbox((0, 0), t_txt, font=f_tier)
        tw = tb[2] - tb[0]
        block_w = max(150, tw)
        block_center_x = right_anchor_x - block_w // 2
        if tier_logo_img:
            img.paste(tier_logo_img, (block_center_x - 75, 200), tier_logo_img)
            tier_y = 365
        else:
            tier_y = 225
        draw.text((block_center_x - tw // 2, tier_y), t_txt, font=f_tier, fill=(55, 65, 81, 255))
    elif tier_logo_img:
        img.paste(tier_logo_img, (right_anchor_x - 150, 200), tier_logo_img)

    # Divider
    draw.line([(64, 560), (W - 64, 560)], fill=(226, 232, 240, 255), width=3)

    # Bottom 3 stat cards (centered text)
    stats = [
        ("POINTS", f"{int(points or 0):,}"),
        ("WALLET", f"{currency} {float(wallet_balance or 0.0):.2f}"),
        ("VOUCHERS", f"{int(vouchers_count or 0)}"),
    ]
    card_w = 270
    gap = 31
    start_x = 64
    y1, y2 = 620, 910
    for idx, (lbl, val) in enumerate(stats):
        x1 = start_x + idx * (card_w + gap)
        x2 = x1 + card_w
        cx = x1 + card_w // 2
        draw.rounded_rectangle([x1, y1, x2, y2], radius=24, fill=(248, 250, 252, 255), outline=(226, 232, 240, 255), width=3)
        lb = draw.textbbox((0, 0), lbl, font=f_lbl)
        vb = draw.textbbox((0, 0), val, font=f_val)
        draw.text((cx - (lb[2] - lb[0]) // 2, y1 + 48), lbl, font=f_lbl, fill=(100, 116, 139, 255))
        draw.text((cx - (vb[2] - vb[0]) // 2, y1 + 128), val, font=f_val, fill=(17, 24, 39, 255))

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out
    from datetime import datetime

    def _hex_to_rgb(hx: str, default=(22, 22, 24)):
        try:
            s = str(hx or "").strip().lstrip("#")
            if len(s) == 6:
                return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        except Exception:
            pass
        return default

    def _fmt_bday(raw: str) -> str:
        s = str(raw or "").strip()
        if not s or s.lower() in ("none", "null", "0000-00-00"):
            return "Not Set"
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(s[:10], fmt).strftime("%d-%b-%Y")
            except Exception:
                pass
        return s

    def _draw_phone_icon(size=24, color=(215, 126, 126)):
        s = size * 4
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        # Clean phone handset curve (top-left to bottom-right)
        pts = [
            (s * 0.22, s * 0.16),
            (s * 0.36, s * 0.16),
            (s * 0.42, s * 0.34),
            (s * 0.32, s * 0.44),
            (s * 0.56, s * 0.68),
            (s * 0.66, s * 0.58),
            (s * 0.84, s * 0.64),
            (s * 0.84, s * 0.78),
            (s * 0.74, s * 0.86),
            (s * 0.48, s * 0.80),
            (s * 0.20, s * 0.52),
            (s * 0.14, s * 0.26),
        ]
        d.polygon(pts, outline=color, width=7)
        return im.resize((size, size), Image.Resampling.LANCZOS)

    def _draw_calendar_icon(size=24, color=(215, 126, 126)):
        s = size * 4
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        w = 7
        d.rounded_rectangle([(s * 0.14, s * 0.22), (s * 0.86, s * 0.86)], radius=12, outline=color, width=w)
        d.line([(s * 0.14, s * 0.40), (s * 0.86, s * 0.40)], fill=color, width=w)
        d.line([(s * 0.34, s * 0.12), (s * 0.34, s * 0.28)], fill=color, width=w)
        d.line([(s * 0.66, s * 0.12), (s * 0.66, s * 0.28)], fill=color, width=w)
        for gx in (0.34, 0.50, 0.66):
            for gy in (0.54, 0.70):
                d.ellipse([(s * gx - 4, s * gy - 4), (s * gx + 4, s * gy + 4)], fill=color)
        return im.resize((size, size), Image.Resampling.LANCZOS)

    card_bg_rgb = _hex_to_rgb(header_bg, default=(22, 22, 24))
    text_rgb = _hex_to_rgb(header_text, default=(255, 255, 255))
    is_light_bg = (0.299 * card_bg_rgb[0] + 0.587 * card_bg_rgb[1] + 0.114 * card_bg_rgb[2]) > 150
    stat_border_rgb = tuple(max(0, min(255, c + (-24 if is_light_bg else 24))) for c in card_bg_rgb)

    W, H = 1080, 760
    img = Image.new("RGB", (W, H), card_bg_rgb)
    draw = ImageDraw.Draw(img)

    font_brand = get_space_grotesk_font(40, weight=700)
    font_hdr_tag = get_space_grotesk_font(28, weight=700)
    font_tier = get_space_grotesk_font(26, weight=600)
    font_name = get_space_grotesk_font(64, weight=700)
    font_hp = get_space_grotesk_font(34, weight=500)
    font_bday = get_space_grotesk_font(34, weight=500)
    font_stat_lbl = get_space_grotesk_font(28, weight=600)
    font_stat_val = get_space_grotesk_font(54, weight=700)

    # 1. Compact Header: App Logo + Merchant Name (left), "My Profile" label (right)
    resolved_logo = logo_path or "https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/merchant/fb6fdd6925d98eb26fbe01a0a7957f70aab8c1a6.png"
    emblem = _get_cached_emblem(resolved_logo, l_diam=76)
    if emblem:
        img.paste(emblem, (44, 24), emblem)
    else:
        draw.ellipse([(44, 24), (120, 100)], fill=(255, 255, 255))
        draw.text((70, 42), (brand_name or "O")[0].upper(), fill=(22, 22, 24), font=font_brand)

    brand_clean = (brand_name or "Oasis").strip().upper()
    draw.text((138, 42), brand_clean, fill=text_rgb, font=font_brand)

    tag_text = "My Profile"
    tag_b = font_hdr_tag.getbbox(tag_text)
    draw.text((W - 44 - (tag_b[2] - tag_b[0]), 48), tag_text, fill=text_rgb, font=font_hdr_tag)

    # 2. Tight White Profile Card
    sc_x1, sc_y1, sc_x2, sc_y2 = 40, 118, W - 40, H - 36
    draw.rounded_rectangle([(sc_x1, sc_y1), (sc_x2, sc_y2)], radius=28, fill=(255, 255, 255))

    # Identity Row: Name, Phone Icon + HP, Calendar Icon + Birthday (left) + Tier Image & Tier Name (right)
    m_name = (member_name or "Member").strip().title()
    raw_hp = str(phone or "-").strip()
    hp_text = f"+{raw_hp}" if raw_hp.isdigit() and not raw_hp.startswith("+") else raw_hp
    bday_text = _fmt_bday(birthday)

    draw.text((80, 152), m_name, fill=(15, 23, 42), font=font_name)

    icon_color = text_rgb if is_light_bg else card_bg_rgb
    phone_ic = _draw_phone_icon(size=32, color=icon_color)
    cal_ic = _draw_calendar_icon(size=32, color=icon_color)
    img.paste(phone_ic, (80, 244), phone_ic)
    draw.text((126, 240), hp_text, fill=(51, 65, 85), font=font_hp)
    img.paste(cal_ic, (80, 304), cal_ic)
    draw.text((126, 300), bday_text, fill=(51, 65, 85), font=font_bday)

    tier_diam = 140
    t_clean = (tier_name or "Member").strip().title()
    t_b = font_tier.getbbox(t_clean)
    tw = t_b[2] - t_b[0]
    right_cx = max(840, W - 80 - max(tier_diam, tw) // 2)
    tier_badge = _get_cached_tier_icon(str(tier_image).strip(), size=tier_diam) if tier_image else None
    if tier_badge is not None:
        ty = 150 + (tier_diam - tier_badge.height) // 2
        tx = right_cx - tier_badge.width // 2
        img.paste(tier_badge, (tx, ty), tier_badge)
    draw.text((right_cx - tw // 2, 306), t_clean, fill=(30, 41, 59), font=font_tier)

    # Divider
    draw.line([(80, 380), (1000, 380)], fill=(226, 232, 240), width=2)

    # 3-Column Tall App-Themed Stat Cards
    cur = (currency or "RM").strip()
    stats = [
        ("Balance", f"{cur} {float(wallet_balance or 0.0):.2f}"),
        ("Point Balance", f"{int(points or 0):,}"),
        ("Available Voucher", f"{int(vouchers_count or 0)}"),
    ]
    def _draw_wallet_icon(size: int, color: tuple) -> Image.Image:
        s = size * 4
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([(s * 0.12, s * 0.28), (s * 0.88, s * 0.82)], radius=int(s * 0.12), fill=color)
        d.rounded_rectangle([(s * 0.62, s * 0.45), (s * 0.90, s * 0.65)], radius=int(s * 0.08), fill=(255, 255, 255, 230))
        d.ellipse([(s * 0.68, s * 0.50), (s * 0.78, s * 0.60)], fill=color)
        return im.resize((size, size), Image.LANCZOS)

    def _draw_star_icon(size: int, color: tuple) -> Image.Image:
        import math
        s = size * 4
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cx, cy = s / 2, s / 2
        r_out, r_in = s * 0.42, s * 0.19
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            r = r_out if i % 2 == 0 else r_in
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        d.polygon(pts, fill=color)
        return im.resize((size, size), Image.LANCZOS)

    def _draw_voucher_icon(size: int, color: tuple) -> Image.Image:
        s = size * 4
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([(s * 0.10, s * 0.25), (s * 0.90, s * 0.75)], radius=int(s * 0.10), outline=color, width=int(s * 0.08))
        d.line([(s * 0.38, s * 0.28), (s * 0.38, s * 0.72)], fill=color, width=int(s * 0.06))
        return im.resize((size, size), Image.LANCZOS)

    stat_icons = [
        _draw_wallet_icon(72, text_rgb),
        _draw_star_icon(72, text_rgb),
        _draw_voucher_icon(72, text_rgb),
    ]
    box_w, gap, y_top, y_bot = 294, 19, 416, H - 64
    for idx, (lbl, val) in enumerate(stats):
        bx1 = 80 + idx * (box_w + gap)
        bx2 = bx1 + box_w
        draw.rounded_rectangle(
            [(bx1, y_top), (bx2, y_bot)],
            radius=28,
            fill=card_bg_rgb,
            outline=stat_border_rgb,
            width=2,
        )
        lb = font_stat_lbl.getbbox(lbl)
        vb = font_stat_val.getbbox(val)
        lw, vw = lb[2] - lb[0], vb[2] - vb[0]
        cx = bx1 + box_w // 2
        ic = stat_icons[idx]
        img.paste(ic, (cx - ic.width // 2, y_top + 28), ic)
        draw.text((cx - vw // 2, y_top + 120), val, fill=text_rgb, font=font_stat_val, stroke_width=1, stroke_fill=text_rgb)
        draw.text((cx - lw // 2, y_bot - 54), lbl, fill=text_rgb, font=font_stat_lbl)

    output = io.BytesIO()
    img.save(output, format="PNG", compress_level=1)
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
    has_qr_code: bool = False,
    corner_radius: Optional[int] = None,
) -> io.BytesIO:
    """
    Ultra-sleek Charcoal Noir Solid-to-Fade Voucher Card (1000px x 300px, 3.33:1 aspect ratio).
    - 100% Bebas Neue Typography
    - Modern Luxury Charcoal Noir palette (#18181B)
    - Solid-to-Fade Gradient: solid charcoal on left dissolves into CRM voucher photo on right
    - Pure CRM data only: Brand Name, Voucher Value, Voucher Title, Member Name & Expiry
    - NO QR code (strictly follows CRM which has no QR code)
    """
    if 0 < int(target_stamps or 0) <= 10:
        return _render_compact_4_3_stamp_card(
            campaign_name="",
            member_name=member_name,
            current_stamps=int(current_stamps or 0),
            target_stamps=int(target_stamps),
            stamp_img_data=stamp_img_data,
        )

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

    # 2. Rounded corner card clip (defaults to 24*S unless explicitly set, e.g. 0 for flat edges)
    effective_radius = (24 * S) if corner_radius is None else (corner_radius * S)
    if effective_radius > 0:
        corner_mask = Image.new("L", (W, H), 0)
        cm_draw = ImageDraw.Draw(corner_mask)
        cm_draw.rounded_rectangle([0, 0, W, H], radius=effective_radius, fill=255)

        final_card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        final_card.paste(card_surface, (0, 0), corner_mask)
        draw = ImageDraw.Draw(final_card)

        # Subtle sleek card outline
        draw.rounded_rectangle([0, 0, W - 1, H - 1], radius=effective_radius, outline=(255, 255, 255, 30), width=2 * S)
    else:
        final_card = card_surface.copy()
        draw = ImageDraw.Draw(final_card)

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

# ==============================================================================
# 3. Modern Counter Pass Member QR Badge (With 1D Barcode & 2D QR Code)
# ==============================================================================
def render_member_qr_badge(
    brand_name: str = "",
    member_name: str = "Member",
    member_id: str = "",
    barcode_data: str = "",
    qr_data: str = "",
    header_bg: str = "#161618",
    header_text: str = "#FFFFFF",
    badge_bg: str = "#F3F4F6",
    tier_name: Optional[str] = None,
    tier_image: Optional[str] = None,
    wallet_balance: float = 0.0,
    points: int = 0,
    cash_rebate: str = "RM 0.00",
    vouchers_count: int = 0,
    logo_path: Optional[str] = None,
    currency: str = "RM",
) -> io.BytesIO:
    """
    Renders a 1080x1080 (1:1) digital membership pass with max-width scan card:
    - Compact 1-row header: App Logo + Merchant Name (left), Member Name + Tier Icon & Tier (right)
    - Wide 960px white scan box with 600x600 pure QR code + 820px 1D Code 128 barcode & phone number
    """
    import math

    def _hex_to_rgb(hx: str, default=(22, 22, 24)):
        try:
            s = str(hx or "").strip().lstrip("#")
            if len(s) == 6:
                return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        except Exception:
            pass
        return default

    def _shift_rgb(rgb, delta: int):
        return tuple(max(0, min(255, c + delta)) for c in rgb)

    def _draw_tier_icon(size=22, color=(255, 255, 255)):
        s = size * 4
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cx, cy = s / 2, s / 2
        r_out, r_in = s * 0.42, s * 0.20
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            r = r_out if i % 2 == 0 else r_in
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        d.polygon(pts, outline=color, width=6)
        return im.resize((size, size), Image.LANCZOS)

    card_bg_rgb = _hex_to_rgb(header_bg, default=(22, 22, 24))
    text_rgb = _hex_to_rgb(header_text, default=(255, 255, 255))
    is_light_bg = (0.299 * card_bg_rgb[0] + 0.587 * card_bg_rgb[1] + 0.114 * card_bg_rgb[2]) > 150
    border_rgb = _shift_rgb(card_bg_rgb, -28 if is_light_bg else 28)
    muted_rgb = text_rgb

    W, H = 1080, 1080
    img = Image.new("RGB", (W, H), card_bg_rgb)
    draw = ImageDraw.Draw(img)

    font_brand = get_font(44, bold=True)
    font_name = get_font(64, bold=True)
    font_tier = get_font(28, bold=True)
    font_num = get_font(48, bold=True)

    # 1. Full-Frame White Scan Card with uniform outer CRM border
    sc_x1, sc_y1, sc_x2, sc_y2 = 40, 40, W - 40, H - 40
    draw.rounded_rectangle([(sc_x1, sc_y1), (sc_x2, sc_y2)], radius=36, fill=(255, 255, 255))

    # Member Name inside top of white card (equal 32px top/bottom spacing)
    m_name = (member_name or "Member").strip().title()
    nb_name = font_name.getbbox(m_name)
    mw = nb_name[2] - nb_name[0]
    mh = nb_name[3] - nb_name[1]
    draw.text(((W - mw) // 2, sc_y1 + 32), m_name, fill=(15, 23, 42), font=font_name)

    qr_y = sc_y1 + 32 + mh + 32
    qr_size = 550
    qr_payload = str(qr_data or barcode_data or member_id or "").strip()
    if qr_payload:
        qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=12, border=0)
        qr.add_data(qr_payload)
        qr.make(fit=True)
        qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGB").resize((qr_size, qr_size), Image.NEAREST)
        img.paste(qr_img, ((W - qr_size) // 2, qr_y))

    div_y = qr_y + qr_size + 28
    draw.line([(sc_x1 + 56, div_y), (sc_x2 - 56, div_y)], fill=(226, 232, 240), width=2)

    num_text = str(barcode_data or member_id or "").strip()
    if num_text:
        nb = font_num.getbbox(num_text)
        nw = nb[2] - nb[0]
        nh = nb[3] - nb[1]
        num_y = sc_y2 - 32 - nh
        bc_top = div_y + 24
        bc_bot = num_y - 24
        bc_bars = _generate_code128_auto(num_text)
        if bc_bars and bc_bot > bc_top:
            bc_w = qr_size
            bar_w = bc_w / len(bc_bars)
            bx_start = (W - bc_w) // 2
            for bi, bit in enumerate(bc_bars):
                if bit == 1:
                    x0 = bx_start + bi * bar_w
                    draw.rectangle([(x0, bc_top), (x0 + bar_w, bc_bot)], fill=(0, 0, 0))
        draw.text(((W - nw) // 2, num_y), num_text, fill=(15, 23, 42), font=font_num)

    output = io.BytesIO()
    img.save(output, format="PNG", compress_level=1)
    output.seek(0)
    return output


# ==============================================================================
# 4. Digital Member Info Pass (No QR — Name, HP, Birthday, Tier, Balance, Points, Vouchers)
# ==============================================================================
def render_member_info_pass(
    brand_name: str = "",
    member_name: str = "Member",
    phone: str = "",
    birthday: str = "",
    header_bg: str = "#161618",
    header_text: str = "#FFFFFF",
    tier_name: Optional[str] = None,
    tier_image: Optional[str] = None,
    wallet_balance: float = 0.0,
    points: int = 0,
    vouchers_count: int = 0,
    logo_path: Optional[str] = None,
    currency: str = "RM",
) -> io.BytesIO:
    """Renders a 1:1 (1000x1000) Member Info Profile card with large Montserrat typography."""
    from datetime import datetime

    def _hex_to_rgb(hx: str, default=(22, 22, 24)):
        try:
            s = str(hx or "").strip().lstrip("#")
            if len(s) == 6:
                return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        except Exception:
            pass
        return default

    def _fmt_bday(raw: str) -> str:
        s = str(raw or "").strip()
        if not s or s.lower() in ("none", "null", "0000-00-00"):
            return "Not Set"
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(s[:10], fmt).strftime("%d-%b-%Y")
            except Exception:
                pass
        return s

    W, H = 1000, 1000
    img = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)

    hdr_rgb = _hex_to_rgb(header_bg, (22, 22, 24))
    txt_rgb = _hex_to_rgb(header_text, (255, 255, 255))

    # Top header band (compact, merchant name only)
    draw.rectangle([0, 0, W, 140], fill=(*hdr_rgb, 255))
    f_brand = get_font(52, bold=True)
    f_tier = get_font(24, bold=True)
    f_name = get_font(64, bold=True)
    f_meta = get_font(46, bold=True)
    f_lbl = get_font(28, bold=True)
    f_val = get_font(52, bold=True)

    b_txt = (brand_name or "MEMBERSHIP").strip().upper()[:22]
    draw.text((64, 42), b_txt, font=f_brand, fill=(*txt_rgb, 255))

    # Member details (left) - wrap name up to 2 lines if wider than 560px (avoids tier badge)
    raw_name = (member_name or "Member").strip()
    name_lines = []
    cur_line = ""
    for word in raw_name.split():
        cand = f"{cur_line} {word}".strip() if cur_line else word
        if draw.textbbox((0, 0), cand, font=f_name)[2] <= 560:
            cur_line = cand
        else:
            if cur_line:
                name_lines.append(cur_line)
                cur_line = word
            else:
                name_lines.append(cand[:16])
                cur_line = cand[16:]
        if len(name_lines) == 2:
            break
    if cur_line and len(name_lines) < 2:
        name_lines.append(cur_line)
    if not name_lines:
        name_lines = ["Member"]

    y_cursor = 195 if len(name_lines) > 1 else 210
    for ln in name_lines[:2]:
        draw.text((64, y_cursor), ln, font=f_name, fill=(17, 24, 39, 255))
        y_cursor += 72

    meta_y1 = 365 if len(name_lines) > 1 else 315
    meta_y2 = meta_y1 + 65
    phone_disp = str(phone or "Not Set").strip()
    bday_disp = _fmt_bday(birthday)
    draw.text((64, meta_y1), f"Phone:  {phone_disp}", font=f_meta, fill=(55, 65, 81, 255))
    draw.text((64, meta_y2), f"Birthday:  {bday_disp}", font=f_meta, fill=(55, 65, 81, 255))

    # Tier logo + tier name (right side of member name, tier name below logo, no background)
    tier_logo_img = None
    if tier_image and str(tier_image).startswith("http"):
        try:
            import httpx
            tr = httpx.get(str(tier_image), timeout=3.0)
            if tr.status_code == 200:
                tier_logo_img = Image.open(io.BytesIO(tr.content)).convert("RGBA").resize((150, 150), Image.Resampling.LANCZOS)
        except Exception:
            pass

    right_anchor_x = W - 64
    if tier_name:
        t_txt = str(tier_name).strip().upper()[:22]
        tb = draw.textbbox((0, 0), t_txt, font=f_tier)
        tw = tb[2] - tb[0]
        block_w = max(150, tw)
        block_center_x = right_anchor_x - block_w // 2
        if tier_logo_img:
            img.paste(tier_logo_img, (block_center_x - 75, 200), tier_logo_img)
            tier_y = 365
        else:
            tier_y = 225
        draw.text((block_center_x - tw // 2, tier_y), t_txt, font=f_tier, fill=(55, 65, 81, 255))
    elif tier_logo_img:
        img.paste(tier_logo_img, (right_anchor_x - 150, 200), tier_logo_img)

    # Divider
    draw.line([(64, 560), (W - 64, 560)], fill=(226, 232, 240, 255), width=3)

    # Bottom 3 stat cards (centered text)
    stats = [
        ("POINTS", f"{int(points or 0):,}"),
        ("WALLET", f"{currency} {float(wallet_balance or 0.0):.2f}"),
        ("VOUCHERS", f"{int(vouchers_count or 0)}"),
    ]
    card_w = 270
    gap = 31
    start_x = 64
    y1, y2 = 620, 910
    for idx, (lbl, val) in enumerate(stats):
        x1 = start_x + idx * (card_w + gap)
        x2 = x1 + card_w
        cx = x1 + card_w // 2
        draw.rounded_rectangle([x1, y1, x2, y2], radius=24, fill=(248, 250, 252, 255), outline=(226, 232, 240, 255), width=3)
        lb = draw.textbbox((0, 0), lbl, font=f_lbl)
        vb = draw.textbbox((0, 0), val, font=f_val)
        draw.text((cx - (lb[2] - lb[0]) // 2, y1 + 48), lbl, font=f_lbl, fill=(100, 116, 139, 255))
        draw.text((cx - (vb[2] - vb[0]) // 2, y1 + 128), val, font=f_val, fill=(17, 24, 39, 255))

    out = io.BytesIO()
    img.convert("RGB").save(out, format="PNG")
    out.seek(0)
    return out
    from datetime import datetime

    def _hex_to_rgb(hx: str, default=(22, 22, 24)):
        try:
            s = str(hx or "").strip().lstrip("#")
            if len(s) == 6:
                return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        except Exception:
            pass
        return default

    def _fmt_bday(raw: str) -> str:
        s = str(raw or "").strip()
        if not s or s.lower() in ("none", "null", "0000-00-00"):
            return "Not Set"
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d", "%d/%m/%Y"):
            try:
                return datetime.strptime(s[:10], fmt).strftime("%d-%b-%Y")
            except Exception:
                pass
        return s

    def _draw_phone_icon(size=24, color=(215, 126, 126)):
        s = size * 4
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        # Clean phone handset curve (top-left to bottom-right)
        pts = [
            (s * 0.22, s * 0.16),
            (s * 0.36, s * 0.16),
            (s * 0.42, s * 0.34),
            (s * 0.32, s * 0.44),
            (s * 0.56, s * 0.68),
            (s * 0.66, s * 0.58),
            (s * 0.84, s * 0.64),
            (s * 0.84, s * 0.78),
            (s * 0.74, s * 0.86),
            (s * 0.48, s * 0.80),
            (s * 0.20, s * 0.52),
            (s * 0.14, s * 0.26),
        ]
        d.polygon(pts, outline=color, width=7)
        return im.resize((size, size), Image.Resampling.LANCZOS)

    def _draw_calendar_icon(size=24, color=(215, 126, 126)):
        s = size * 4
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        w = 7
        d.rounded_rectangle([(s * 0.14, s * 0.22), (s * 0.86, s * 0.86)], radius=12, outline=color, width=w)
        d.line([(s * 0.14, s * 0.40), (s * 0.86, s * 0.40)], fill=color, width=w)
        d.line([(s * 0.34, s * 0.12), (s * 0.34, s * 0.28)], fill=color, width=w)
        d.line([(s * 0.66, s * 0.12), (s * 0.66, s * 0.28)], fill=color, width=w)
        for gx in (0.34, 0.50, 0.66):
            for gy in (0.54, 0.70):
                d.ellipse([(s * gx - 4, s * gy - 4), (s * gx + 4, s * gy + 4)], fill=color)
        return im.resize((size, size), Image.Resampling.LANCZOS)

    card_bg_rgb = _hex_to_rgb(header_bg, default=(22, 22, 24))
    text_rgb = _hex_to_rgb(header_text, default=(255, 255, 255))
    is_light_bg = (0.299 * card_bg_rgb[0] + 0.587 * card_bg_rgb[1] + 0.114 * card_bg_rgb[2]) > 150
    stat_border_rgb = tuple(max(0, min(255, c + (-24 if is_light_bg else 24))) for c in card_bg_rgb)

    W, H = 1080, 760
    img = Image.new("RGB", (W, H), card_bg_rgb)
    draw = ImageDraw.Draw(img)

    font_brand = get_space_grotesk_font(40, weight=700)
    font_hdr_tag = get_space_grotesk_font(28, weight=700)
    font_tier = get_space_grotesk_font(26, weight=600)
    font_name = get_space_grotesk_font(64, weight=700)
    font_hp = get_space_grotesk_font(34, weight=500)
    font_bday = get_space_grotesk_font(34, weight=500)
    font_stat_lbl = get_space_grotesk_font(28, weight=600)
    font_stat_val = get_space_grotesk_font(54, weight=700)

    # 1. Compact Header: App Logo + Merchant Name (left), "My Profile" label (right)
    resolved_logo = logo_path or "https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/merchant/fb6fdd6925d98eb26fbe01a0a7957f70aab8c1a6.png"
    emblem = _get_cached_emblem(resolved_logo, l_diam=76)
    if emblem:
        img.paste(emblem, (44, 24), emblem)
    else:
        draw.ellipse([(44, 24), (120, 100)], fill=(255, 255, 255))
        draw.text((70, 42), (brand_name or "O")[0].upper(), fill=(22, 22, 24), font=font_brand)

    brand_clean = (brand_name or "Oasis").strip().upper()
    draw.text((138, 42), brand_clean, fill=text_rgb, font=font_brand)

    tag_text = "My Profile"
    tag_b = font_hdr_tag.getbbox(tag_text)
    draw.text((W - 44 - (tag_b[2] - tag_b[0]), 48), tag_text, fill=text_rgb, font=font_hdr_tag)

    # 2. Tight White Profile Card
    sc_x1, sc_y1, sc_x2, sc_y2 = 40, 118, W - 40, H - 36
    draw.rounded_rectangle([(sc_x1, sc_y1), (sc_x2, sc_y2)], radius=28, fill=(255, 255, 255))

    # Identity Row: Name, Phone Icon + HP, Calendar Icon + Birthday (left) + Tier Image & Tier Name (right)
    m_name = (member_name or "Member").strip().title()
    raw_hp = str(phone or "-").strip()
    hp_text = f"+{raw_hp}" if raw_hp.isdigit() and not raw_hp.startswith("+") else raw_hp
    bday_text = _fmt_bday(birthday)

    draw.text((80, 152), m_name, fill=(15, 23, 42), font=font_name)

    icon_color = text_rgb if is_light_bg else card_bg_rgb
    phone_ic = _draw_phone_icon(size=32, color=icon_color)
    cal_ic = _draw_calendar_icon(size=32, color=icon_color)
    img.paste(phone_ic, (80, 244), phone_ic)
    draw.text((126, 240), hp_text, fill=(51, 65, 85), font=font_hp)
    img.paste(cal_ic, (80, 304), cal_ic)
    draw.text((126, 300), bday_text, fill=(51, 65, 85), font=font_bday)

    tier_diam = 140
    t_clean = (tier_name or "Member").strip().title()
    t_b = font_tier.getbbox(t_clean)
    tw = t_b[2] - t_b[0]
    right_cx = max(840, W - 80 - max(tier_diam, tw) // 2)
    tier_badge = _get_cached_tier_icon(str(tier_image).strip(), size=tier_diam) if tier_image else None
    if tier_badge is not None:
        ty = 150 + (tier_diam - tier_badge.height) // 2
        tx = right_cx - tier_badge.width // 2
        img.paste(tier_badge, (tx, ty), tier_badge)
    draw.text((right_cx - tw // 2, 306), t_clean, fill=(30, 41, 59), font=font_tier)

    # Divider
    draw.line([(80, 380), (1000, 380)], fill=(226, 232, 240), width=2)

    # 3-Column Tall App-Themed Stat Cards
    cur = (currency or "RM").strip()
    stats = [
        ("Balance", f"{cur} {float(wallet_balance or 0.0):.2f}"),
        ("Point Balance", f"{int(points or 0):,}"),
        ("Available Voucher", f"{int(vouchers_count or 0)}"),
    ]
    def _draw_wallet_icon(size: int, color: tuple) -> Image.Image:
        s = size * 4
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([(s * 0.12, s * 0.28), (s * 0.88, s * 0.82)], radius=int(s * 0.12), fill=color)
        d.rounded_rectangle([(s * 0.62, s * 0.45), (s * 0.90, s * 0.65)], radius=int(s * 0.08), fill=(255, 255, 255, 230))
        d.ellipse([(s * 0.68, s * 0.50), (s * 0.78, s * 0.60)], fill=color)
        return im.resize((size, size), Image.LANCZOS)

    def _draw_star_icon(size: int, color: tuple) -> Image.Image:
        import math
        s = size * 4
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        cx, cy = s / 2, s / 2
        r_out, r_in = s * 0.42, s * 0.19
        pts = []
        for i in range(10):
            ang = math.radians(-90 + i * 36)
            r = r_out if i % 2 == 0 else r_in
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        d.polygon(pts, fill=color)
        return im.resize((size, size), Image.LANCZOS)

    def _draw_voucher_icon(size: int, color: tuple) -> Image.Image:
        s = size * 4
        im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([(s * 0.10, s * 0.25), (s * 0.90, s * 0.75)], radius=int(s * 0.10), outline=color, width=int(s * 0.08))
        d.line([(s * 0.38, s * 0.28), (s * 0.38, s * 0.72)], fill=color, width=int(s * 0.06))
        return im.resize((size, size), Image.LANCZOS)

    stat_icons = [
        _draw_wallet_icon(72, text_rgb),
        _draw_star_icon(72, text_rgb),
        _draw_voucher_icon(72, text_rgb),
    ]
    box_w, gap, y_top, y_bot = 294, 19, 416, H - 64
    for idx, (lbl, val) in enumerate(stats):
        bx1 = 80 + idx * (box_w + gap)
        bx2 = bx1 + box_w
        draw.rounded_rectangle(
            [(bx1, y_top), (bx2, y_bot)],
            radius=28,
            fill=card_bg_rgb,
            outline=stat_border_rgb,
            width=2,
        )
        lb = font_stat_lbl.getbbox(lbl)
        vb = font_stat_val.getbbox(val)
        lw, vw = lb[2] - lb[0], vb[2] - vb[0]
        cx = bx1 + box_w // 2
        ic = stat_icons[idx]
        img.paste(ic, (cx - ic.width // 2, y_top + 28), ic)
        draw.text((cx - vw // 2, y_top + 120), val, fill=text_rgb, font=font_stat_val, stroke_width=1, stroke_fill=text_rgb)
        draw.text((cx - lw // 2, y_bot - 54), lbl, fill=text_rgb, font=font_stat_lbl)

    output = io.BytesIO()
    img.save(output, format="PNG", compress_level=1)
    output.seek(0)
    return output


def render_reward_placeholder(title: str = "Reward", points: int = 0) -> io.BytesIO:
    """Renders a sleek 1200x628 black-background placeholder card for rewards without a CRM image."""
    W, H = 1200, 628
    img = Image.new("RGB", (W, H), (12, 12, 16))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle([(24, 24), (W - 24, H - 24)], radius=28, fill=(18, 18, 24), outline=(45, 45, 58), width=2)

    font_tag = get_space_grotesk_font(24, weight=600)
    font_title = get_space_grotesk_font(58, weight=700)
    font_sub = get_space_grotesk_font(28, weight=500)

    tag = "REDEEMED BY POINT"
    tb = font_tag.getbbox(tag)
    draw.text(((W - (tb[2] - tb[0])) // 2, 170), tag, fill=(148, 163, 184), font=font_tag)

    t_clean = str(title or "Reward").strip()[:32]
    ttb = font_title.getbbox(t_clean)
    draw.text(((W - (ttb[2] - ttb[0])) // 2, 260), t_clean, fill=(255, 255, 255), font=font_title)

    sub = f"{int(points)} Points" if int(points or 0) > 0 else "Tap GRAB below to redeem"
    sb = font_sub.getbbox(sub)
    draw.text(((W - (sb[2] - sb[0])) // 2, 370), sub, fill=(203, 213, 225), font=font_sub)

    output = io.BytesIO()
    img.save(output, format="PNG", compress_level=1)
    output.seek(0)
    return output
