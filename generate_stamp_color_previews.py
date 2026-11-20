import asyncio, io, os, shutil
from app.services.tenant_manager import tenant_manager
from app.services.card_renderer import render_stamp_card
import httpx

async def generate_previews():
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

        color_options = [
            ('Option 1: Emerald Mint', '#10B981', 'stamp_preview_emerald.png'),
            ('Option 2: Electric Cyan', '#0EA5E9', 'stamp_preview_cyan.png'),
            ('Option 3: Vibrant Coral Rose', '#F43F5E', 'stamp_preview_coral.png'),
            ('Option 4: Royal Violet', '#8B5CF6', 'stamp_preview_violet.png'),
            ('Option 5: High-Contrast Pure White with Dark Track', '#FFFFFF', 'stamp_preview_white.png'),
        ]

        artifact_dir = 'C:/Users/user/.gemini/antigravity/brain/22ce9e4c-5d7a-4663-8d7c-3a4440f9c10d'
        for label, hex_col, filename in color_options:
            buf = render_stamp_card(
                brand_name='OASIS',
                member_name='JIMMY FERNANDES',
                member_id='11431',
                current_stamps=9,
                target_stamps=10,
                reward_text='FREE STAMPS',
                accent_color_hex=hex_col,
                stamp_img_data=stamp_img_data
            )
            with open(filename, 'wb') as f:
                f.write(buf.getvalue())
            dest = os.path.join(artifact_dir, filename)
            shutil.copy(filename, dest)
            print(f'Generated {filename} -> {dest}')

asyncio.run(generate_previews())
