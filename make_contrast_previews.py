import asyncio, os, shutil
from app.services.tenant_manager import tenant_manager
from app.services.card_renderer import render_stamp_card
import httpx

async def render_contrast_previews():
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

    # Read card_renderer.py
    with open('app/services/card_renderer.py', 'r', encoding='utf-8') as f:
        original_code = f.read()

    # Track shades to test:
    # 1. Balanced Slate Gray (rgba(255, 255, 255, 65) / ~rgb(78, 78, 85))
    # 2. Distinct Cool Platinum Gray (rgb(100, 116, 139) - Slate 500)
    # 3. Soft Muted Fade Gray (rgba(255, 255, 255, 45))
    variations = [
        ('Version 1: Balanced Slate Gray Track', '(255, 255, 255, 70)', 'stamp_white_slate_track.png'),
        ('Version 2: Clearly Defined Slate Gray Track', '(100, 116, 139, 255)', 'stamp_white_defined_track.png'),
    ]

    artifact_dir = 'C:/Users/user/.gemini/antigravity/brain/22ce9e4c-5d7a-4663-8d7c-3a4440f9c10d'

    import importlib
    import app.services.card_renderer as cr

    for label, track_val, fname in variations:
        mod_code = original_code.replace(
            'draw.ellipse(track_bbox, outline=(255, 255, 255, 38), width=ring_thickness)',
            f'draw.ellipse(track_bbox, outline={track_val}, width=ring_thickness)'
        )
        mod_code = mod_code.replace(
            'ring_color = _hex_to_rgb(accent_color_hex or primary_color_hex, default=(16, 185, 129))',
            'ring_color = (255, 255, 255, 255)'
        )
        with open('app/services/card_renderer.py', 'w', encoding='utf-8') as f:
            f.write(mod_code)
        importlib.reload(cr)

        buf = cr.render_stamp_card(
            brand_name='OASIS',
            member_name='JIMMY FERNANDES',
            member_id='11431',
            current_stamps=9,
            target_stamps=10,
            reward_text='FREE STAMPS',
            stamp_img_data=stamp_img_data
        )
        with open(fname, 'wb') as f:
            f.write(buf.getvalue())
        dest = os.path.join(artifact_dir, fname)
        shutil.copy(fname, dest)
        print(f'Rendered {fname} -> {dest}')

    # Restore original code
    with open('app/services/card_renderer.py', 'w', encoding='utf-8') as f:
        f.write(original_code)
    importlib.reload(cr)

asyncio.run(render_contrast_previews())
