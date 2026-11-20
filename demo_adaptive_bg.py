import asyncio, io, os, shutil, time
from app.services.tenant_manager import tenant_manager
from app.services.card_renderer import make_horizontal_gradient_mask, get_bebas_font
from PIL import Image, ImageDraw
import httpx

async def demo_adaptive():
    with tenant_manager.tenant_context('oasis'):
        driver = tenant_manager.get_driver('oasis')
        gen_res = await driver.call_endpoint('stamp_card', query_params={'status': 'available'})
        stamp_img_data = None
        gen_stamps = gen_res.get('rewards', {}).get('data', []) or []
        cdn_base = driver.get_setting('cdn_image_base', 'https://prod-app360.sfo3.digitaloceanspaces.com/dev/oasis/images/post/')
        for s in gen_stamps:
            if isinstance(s, dict) and s.get('filename'):
                fn = s['filename']
                img_url = f"{cdn_base.rstrip('/')}/{fn}"
                try:
                    async with httpx.AsyncClient(timeout=6.0) as client:
                        resp = await client.get(img_url)
                        if resp.status_code == 200:
                            stamp_img_data = resp.content
                            break
                except Exception:
                    pass

    t0 = time.perf_counter()

    S = 2
    target_w, target_h = 1000, 300
    W, H = target_w * S, target_h * S

    p_img = Image.open(io.BytesIO(stamp_img_data)).convert('RGBA')

    # Edge-adaptive color extraction:
    # Sample the leftmost 15% of the photo where it blends into the solid card
    pw, ph = p_img.size
    left_strip = p_img.crop((0, 0, max(1, int(pw * 0.15)), ph))
    tiny = left_strip.resize((1, 1), Image.Resampling.BOX)
    avg_r, avg_g, avg_b = tiny.getpixel((0, 0))[:3]

    # Convert to rich deep-toned dark background (Spotify/Apple Music album style)
    # Factor ~0.20-0.25 keeps it ultra-readable for white typography
    factor = 0.22
    bg_adaptive = (
        max(18, int(avg_r * factor)),
        max(18, int(avg_g * factor)),
        max(22, int(avg_b * factor)),
        255
    )
    t_color = time.perf_counter()

    card_surface = Image.new("RGBA", (W, H), bg_adaptive)

    # Place photo with seamless gradient fade
    photo_w = int(H * (4.0 / 3.0))
    scale = max(photo_w / pw, H / ph)
    nw, nh = int(pw * scale), int(ph * scale)
    p_resized = p_img.resize((nw, nh), Image.Resampling.LANCZOS)
    cx = (nw - photo_w) // 2
    cy = (nh - H) // 2
    p_cropped = p_resized.crop((cx, cy, cx + photo_w, cy + H))

    fade_len = int(photo_w * 0.28)
    fade_mask = make_horizontal_gradient_mask(photo_w, H, 0, fade_len)
    card_surface.paste(p_cropped, (W - photo_w, 0), fade_mask)

    # Card border and clip
    corner_mask = Image.new("L", (W, H), 0)
    cm_draw = ImageDraw.Draw(corner_mask)
    cm_draw.rounded_rectangle([0, 0, W, H], radius=24 * S, fill=255)

    final_card = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    final_card.paste(card_surface, (0, 0), corner_mask)
    draw = ImageDraw.Draw(final_card)
    draw.rounded_rectangle([0, 0, W - 1, H - 1], radius=24 * S, outline=(255, 255, 255, 30), width=2 * S)

    # Ring
    ring_cx = 95 * S
    ring_cy = H // 2 - 10 * S
    ring_r = 65 * S
    ring_thickness = 13 * S
    track_bbox = [ring_cx - ring_r, ring_cy - ring_r, ring_cx + ring_r, ring_cy + ring_r]

    track_color = (max(50, int(avg_r * 0.45)), max(50, int(avg_g * 0.45)), max(60, int(avg_b * 0.45)), 255)
    draw.ellipse(track_bbox, outline=track_color, width=ring_thickness)
    draw.arc(track_bbox, start=270, end=270 + int(360 * 0.9), fill=(255, 255, 255, 255), width=ring_thickness)

    # Text inside ring
    font_count = get_bebas_font(40 * S)
    count_str = "9/10"
    bbox = font_count.getbbox(count_str)
    draw.text((ring_cx - (bbox[0] + bbox[2]) / 2, ring_cy - (bbox[1] + bbox[3]) / 2), count_str, fill=(255, 255, 255), font=font_count)

    font_ring_lbl = get_bebas_font(20 * S)
    draw.text((ring_cx - 28 * S, ring_cy + ring_r + 8 * S), "STAMPS", fill=(203, 213, 225), font=font_ring_lbl)

    # Details
    mid_x = ring_cx + ring_r + 35 * S
    font_brand = get_bebas_font(32 * S)
    font_title = get_bebas_font(56 * S)
    font_member = get_bebas_font(28 * S)

    draw.text((mid_x, 42 * S), "OASIS", fill=(203, 213, 225), font=font_brand)
    draw.text((mid_x, 80 * S), "FREE STAMPS", fill=(255, 255, 255), font=font_title)
    draw.text((mid_x, H - 68 * S), "JIMMY FERNANDES #11431", fill=(203, 213, 225), font=font_member)

    final = final_card.resize((target_w, target_h), Image.Resampling.LANCZOS)
    
    artifact_dir = 'C:/Users/user/.gemini/antigravity/brain/22ce9e4c-5d7a-4663-8d7c-3a4440f9c10d'
    out_path = os.path.join(artifact_dir, 'adaptive_stamp_card_demo.png')
    final.convert("RGB").save(out_path, format="PNG", quality=95)

    t_end = time.perf_counter()
    print(f"Adaptive color calculation took: {(t_color - t0) * 1000:.2f} ms")
    print(f"Total card render took: {(t_end - t0) * 1000:.2f} ms")
    print(f"Saved adaptive preview to: {out_path}")

asyncio.run(demo_adaptive())
