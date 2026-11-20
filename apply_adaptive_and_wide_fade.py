with open('app/services/card_renderer.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Helper for adaptive background extraction
adaptive_bg_helper = '''def _extract_adaptive_bg(img_data: Optional[bytes], default_bg=(24, 24, 27, 255)) -> Tuple[Tuple[int, int, int, int], Tuple[int, int, int, int]]:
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
'''

# Check if _extract_adaptive_bg already in text
if '_extract_adaptive_bg' not in text:
    target_idx = text.find('def render_stamp_card')
    text = text[:target_idx] + adaptive_bg_helper + '\n\n' + text[target_idx:]

# In render_stamp_card:
old_stamp_init = '''    bg_noir = (24, 24, 27, 255)
    card_surface = Image.new("RGBA", (W, H), bg_noir)

    # 1. Right side photo with smooth gradient fade (4:3 dedicated aspect window)
    if stamp_img_data:
        try:
            p_img = Image.open(io.BytesIO(stamp_img_data)).convert("RGBA")
            # Dedicated 4:3 window: width = H * (4/3) = 800px at 2x
            photo_w = int(H * (4.0 / 3.0))
            orig_w, orig_h = p_img.size
            scale = max(photo_w / orig_w, H / orig_h)
            nw, nh = int(orig_w * scale), int(orig_h * scale)
            p_resized = p_img.resize((nw, nh), Image.Resampling.LANCZOS)
            cx = (nw - photo_w) // 2
            cy = (nh - H) // 2
            p_cropped = p_resized.crop((cx, cy, cx + photo_w, cy + H))

            # Fade only the outer left 22% of the 4:3 window into the charcoal
            fade_len = int(photo_w * 0.22)
            fade_mask = make_horizontal_gradient_mask(photo_w, H, 0, fade_len)
            card_surface.paste(p_cropped, (W - photo_w, 0), fade_mask)
        except Exception:
            pass'''

new_stamp_init = '''    # Adaptive dynamic background tone extracted from the reward photo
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
            pass'''

assert old_stamp_init in text, "old_stamp_init not found"
text = text.replace(old_stamp_init, new_stamp_init, 1)

# In render_stamp_card track drawing:
old_track = '''    # Unachieved progress track circle: Sleek dark slate gray (clearly distinct from background)
    track_color = (75, 85, 99, 255)  # Tailwind Slate/Gray-600
    draw.ellipse(track_bbox, outline=track_color, width=ring_thickness)'''

new_track = '''    # Unachieved progress track circle: Harmonious adaptive slate track
    track_color = adaptive_track
    draw.ellipse(track_bbox, outline=track_color, width=ring_thickness)'''

assert old_track in text, "old_track not found"
text = text.replace(old_track, new_track, 1)

# In render_voucher_ticket_card:
old_voucher_init = '''    bg_noir = (24, 24, 27, 255)
    card_surface = Image.new("RGBA", (W, H), bg_noir)

    # 1. Right side photo with smooth gradient fade (4:3 dedicated aspect window)
    if voucher_img_data:
        try:
            v_img = Image.open(io.BytesIO(voucher_img_data)).convert("RGBA")
            # Dedicated 4:3 window: width = H * (4/3) = 800px at 2x
            photo_w = int(H * (4.0 / 3.0))
            orig_w, orig_h = v_img.size
            scale = max(photo_w / orig_w, H / orig_h)
            nw, nh = int(orig_w * scale), int(orig_h * scale)
            v_resized = v_img.resize((nw, nh), Image.Resampling.LANCZOS)
            cx = (nw - photo_w) // 2
            cy = (nh - H) // 2
            v_cropped = v_resized.crop((cx, cy, cx + photo_w, cy + H))

            # Fade only the outer left 22% of the 4:3 window into the charcoal
            fade_len = int(photo_w * 0.22)
            fade_mask = make_horizontal_gradient_mask(photo_w, H, 0, fade_len)
            card_surface.paste(v_cropped, (W - photo_w, 0), fade_mask)
        except Exception:
            pass'''

new_voucher_init = '''    # Adaptive dynamic background tone extracted from the voucher photo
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
            pass'''

assert old_voucher_init in text, "old_voucher_init not found"
text = text.replace(old_voucher_init, new_voucher_init, 1)

with open('app/services/card_renderer.py', 'w', encoding='utf-8') as f:
    f.write(text)

print("Updated card_renderer.py with adaptive photo background & wide 48% dissolve!")
