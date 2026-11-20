import re
import os

card_renderer_path = 'c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/services/card_renderer.py'

with open(card_renderer_path, 'r', encoding='utf-8') as f:
    content = f.read()

new_code = '''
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
'''

split_marker = '# 3. Modern Counter Pass Member QR Badge'
parts = content.split(split_marker)
if len(parts) == 2:
    new_content = parts[0].rstrip() + '\n\n' + new_code.strip() + '\n'
    with open(card_renderer_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    print('Successfully updated card_renderer.py with 1D Barcode + 2D QR Code!')
else:
    print('Marker not found, parts len:', len(parts))
