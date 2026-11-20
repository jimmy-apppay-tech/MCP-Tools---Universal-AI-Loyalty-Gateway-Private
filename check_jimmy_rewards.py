import requests, json

headers = {'apikey': '5012c3d895e6d7d9a9d4bdd387322c7ff2c24274'}
base = 'https://oasis.api.app360.my/client'

res = requests.get(f'{base}/user/reward/11431', headers=headers)
print('status:', res.status_code)
if res.status_code == 200:
    data = res.json()
    recs = data.get('rewards', {}).get('data', [])
    print(f'Total rewards: {len(recs)}')
    for r in recs:
        print(f"- ID: {r.get('id')}, title: {r.get('title')}, code: {r.get('voucher_code')}, status: {r.get('status')}")
