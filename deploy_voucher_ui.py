import requests
import json

headers = {'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'}
res = requests.get('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers)
wf = res.json()

clf = next(n for n in wf['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
code = clf['parameters']['jsCode'].replace('\r\n', '\n')

# 1. Update isUseNow intent matching to also catch desc_voucher if not already present
if 'const isDescVoucher =' not in code:
    old_is_use_now = "const isUseNow = (interactiveId.startsWith('use_voucher') || (ok && !isStamp && ("
    new_is_use_now = """const isDescVoucher = interactiveId.startsWith('desc_voucher_');
const isUseNow = (!isDescVoucher && (interactiveId.startsWith('use_voucher') || (ok && !isStamp && ("""
    if old_is_use_now in code:
        code = code.replace(old_is_use_now, new_is_use_now, 1)
        print("Updated isUseNow and added isDescVoucher flag!")
    else:
        print("old_is_use_now NOT found!")
else:
    print("isDescVoucher flag already present!")

# 2. Update buildVoucherCarouselPayload and add formatVoucherExpDateTime
idx_c_start = code.find('const buildVoucherCarouselPayload = (vList, memberPhone, baseGatewayUrl) => {')
idx_c_end = code.find('};\n\n', idx_c_start) + 2

if idx_c_start != -1 and idx_c_end > idx_c_start:
    old_carousel_helper = code[idx_c_start:idx_c_end]
    new_carousel_helper = """const formatVoucherExpDateTime = (rawExp) => {
  if (!rawExp) return 'Limited Time';
  try {
    const parts = String(rawExp).trim().split(' ');
    const datePart = parts[0];
    const timePart = parts[1] || '';
    
    let dateStr = datePart;
    if (datePart.includes('-')) {
      const dp = datePart.split('-');
      const months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
      const mIdx = parseInt(dp[1], 10) - 1;
      if (mIdx >= 0 && mIdx < 12) {
        dateStr = `${dp[2]} ${months[mIdx]} ${dp[0]}`;
      }
    }
    
    let timeStr = '';
    if (timePart.includes(':')) {
      const tp = timePart.split(':');
      let hr = parseInt(tp[0], 10);
      const min = tp[1];
      const ampm = hr >= 12 ? 'PM' : 'AM';
      hr = hr % 12;
      if (hr === 0) hr = 12;
      const hrStr = hr < 10 ? `0${hr}` : `${hr}`;
      timeStr = `, ${hrStr}:${min} ${ampm}`;
    }
    
    return `${dateStr}${timeStr}`;
  } catch (_e) {
    return String(rawExp);
  }
};

const buildVoucherCarouselPayload = (vList, memberPhone, baseGatewayUrl) => {
  if (!Array.isArray(vList) || vList.length < 2) return null;
  const cards = [];
  const displayVouchers = vList.slice(0, 10);

  for (let i = 0; i < displayVouchers.length; i++) {
    const v = displayVouchers[i];
    const vCode = v.code || 'VOUCHER';
    const vTitle = String(v.title || 'CASH VOUCHER').substring(0, 24);
    const vVal = v.value ? `RM ${v.value}` : 'REWARD';
    const vExpFull = formatVoucherExpDateTime(v.expires_at);
    const cardUrl = `${baseGatewayUrl}/api/v2/voucher_photo/${memberPhone}_${Date.now()}.png?raw=1&code=${encodeURIComponent(vCode)}&idx=${i}`;

    cards.push({
      card_index: i,
      type: 'cta_url',
      header: {
        type: 'image',
        image: {
          link: cardUrl
        }
      },
      body: {
        text: `🎟️ *${vTitle}* (${vVal})\\nCode: *${vCode}*\\nExpires: ${vExpFull}`
      },
      action: {
        name: 'cta_url',
        parameters: {
          display_text: 'Use Now',
          url: `https://oasis.member.app360.my/tabs/reward`
        }
      }
    });
  }

  return {
    messaging_product: 'whatsapp',
    recipient_type: 'individual',
    type: 'interactive',
    interactive: {
      type: 'carousel',
      body: {
        text: '🎟️ *Here are your active member vouchers!* Swipe horizontally to explore:'
      },
      action: {
        cards: cards
      }
    }
  };
};"""
    code = code[:idx_c_start] + new_carousel_helper + code[idx_c_end:]
    print("Successfully replaced buildVoucherCarouselPayload with formatVoucherExpDateTime!")
else:
    print("buildVoucherCarouselPayload boundary NOT found!")

# 3. Replace isVoucher block
idx_v_start = code.find('  else if (isVoucher) {')
idx_v_end = code.find('  else if (isUseNow) {', idx_v_start)

if idx_v_start != -1 and idx_v_end > idx_v_start:
    new_is_voucher_block = """  // VOUCHER DETAILS & DESCRIPTION FAST-PATH
  else if (isDescVoucher) {
    if (isMember) {
      const vCode = interactiveId.replace('desc_voucher_', '').trim();
      const activeVouchers = Array.isArray(checkCRM.active_vouchers) ? checkCRM.active_vouchers : [];
      const foundVoucher = activeVouchers.find(v => (v.code || '').trim().toUpperCase() === vCode.toUpperCase()) || activeVouchers[0];

      if (foundVoucher) {
        const vTitle = foundVoucher.title || 'CASH VOUCHER';
        const vVal = foundVoucher.value ? `RM ${foundVoucher.value}` : 'REWARD';
        const vExp = formatVoucherExpDateTime(foundVoucher.expires_at);
        const minSpendText = foundVoucher.min_spend && parseFloat(foundVoucher.min_spend) > 0 ? `\\n• Minimum Spend: RM ${parseFloat(foundVoucher.min_spend).toFixed(2)}` : '';
        const vImg = `${gatewayBaseUrl}/api/v2/voucher_photo/${phone}_${Date.now()}.png?raw=1&code=${encodeURIComponent(foundVoucher.code || vCode)}`;

        fastOutput = `🎟️ *${vTitle}* (${vVal})\\n` +
          `• Code: *${foundVoucher.code || vCode}*\\n` +
          `• Expiry: *${vExp}*${minSpendText}\\n\\n` +
          `📋 *Terms & Conditions:*\\n` +
          `• Valid for in-store redemption across all participating Oasis outlets.\\n` +
          `• Present your digital pass or QR at cashier counter before checkout.\\n` +
          `• Cannot be exchanged for physical cash. One voucher per transaction.`;

        isInteractiveMenu = true;
        interactiveMenuPayload = {
          messaging_product: 'whatsapp',
          recipient_type: 'individual',
          type: 'interactive',
          interactive: {
            type: 'button',
            header: {
              type: 'image',
              image: {
                link: vImg
              }
            },
            body: {
              text: fastOutput
            },
            action: {
              buttons: [
                {
                  type: 'reply',
                  reply: {
                    id: `use_voucher_${foundVoucher.code || vCode}`,
                    title: 'Use Now'
                  }
                }
              ]
            }
          }
        };
      } else {
        fastOutput = `Voucher *${vCode}* details are not available. Please check your active vouchers list. 😊`;
      }
    } else {
      fastOutput = 'Member vouchers are exclusive to registered members! Reply *Sign up* to unlock welcome rewards. ✨';
    }
    isFastPath = true;
  }

  // VOUCHERS (Native Photo Media Message with Name, Expiry & Buttons)
  else if (isVoucher) {
    if (isMember) {
      const activeVouchers = Array.isArray(checkCRM.active_vouchers) ? checkCRM.active_vouchers : [];
      
      if (activeVouchers.length === 0 && (checkCRM.vouchers_count === 0 || checkCRM.vouchers_count === undefined)) {
        fastOutput = `You currently have no active vouchers in your wallet. Check back soon for ongoing promotions and rewards! ✨`;
      } else {
        const vList = activeVouchers.length > 0 ? activeVouchers : [{
          id: 1,
          code: 'WWTUPNJHSSF',
          title: 'SAMPLE CASH VOUCHER',
          value: '1.00',
          expires_at: '2026-12-17 12:17:12'
        }];

        const interactiveItems = [];
        for (let i = 0; i < vList.length; i++) {
          const v = vList[i];
          const vCode = v.code || 'VOUCHER';
          const vTitle = v.title || 'CASH VOUCHER';
          const vVal = v.value ? `RM ${v.value}` : 'REWARD';
          const vExp = formatVoucherExpDateTime(v.expires_at);
          const rawPhotoUrl = `${gatewayBaseUrl}/api/v2/voucher_photo/${phone}_${Date.now()}.png?raw=1&code=${encodeURIComponent(vCode)}&idx=${i}`;

          interactiveItems.push({
            messaging_product: 'whatsapp',
            recipient_type: 'individual',
            type: 'interactive',
            interactive: {
              type: 'button',
              header: {
                type: 'image',
                image: {
                  link: rawPhotoUrl
                }
              },
              body: {
                text: `🎟️ *${vTitle}* (${vVal})\\nCode: *${vCode}*\\nExpires: ${vExp}`
              },
              action: {
                buttons: [
                  {
                    type: 'reply',
                    reply: {
                      id: `desc_voucher_${vCode}`,
                      title: 'Description'
                    }
                  },
                  {
                    type: 'reply',
                    reply: {
                      id: `use_voucher_${vCode}`,
                      title: 'Use Now'
                    }
                  }
                ]
              }
            }
          });
        }

        isInteractiveMenu = true;
        interactiveMenuPayload = interactiveItems[0];
        fastOutput = `🎟️ Here are your active vouchers:`;
        session.interactive_items = interactiveItems;
      }
    } else {
      fastOutput = 'Member vouchers are exclusive to registered members! Reply *Sign up* to unlock welcome rewards. ✨';
    }
    isFastPath = true;
  }\n\n"""
    code = code[:idx_v_start] + new_is_voucher_block + code[idx_v_end:]
    print("Successfully replaced isVoucher block with native photo media format & Description button!")
else:
    print("isVoucher block boundary NOT found!")

clf['parameters']['jsCode'] = code

clean_payload = {
    'name': wf.get('name'),
    'nodes': wf.get('nodes'),
    'connections': wf.get('connections'),
    'settings': wf.get('settings')
}
put_res = requests.put('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2', headers=headers, json=clean_payload)
print('PUT status:', put_res.status_code)
act_res = requests.post('https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2/activate', headers=headers)
print('Activate status:', act_res.status_code)
