import re
import requests

with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/add_quick_commands.py') as f:
    text = f.read()

match = re.search(r'headers\s*=\s*({[^}]+})', text)
headers = eval(match.group(1))

url = 'https://n8n.app360.my/api/v1/workflows/qbs6EG2nSNfcB4w2'
wf = requests.get(url, headers=headers).json()

clean_payload = {
    'name': wf['name'],
    'nodes': wf['nodes'],
    'connections': wf['connections'],
    'settings': wf.get('settings', {})
}

clf_node = next(n for n in clean_payload['nodes'] if n['name'] == 'Unified Intent & Registration Classifier')
clf_code = clf_node['parameters']['jsCode']

# 1. Add Campaign Carousel helper: buildCampaignCarouselPayload
campaign_carousel_helper = """
const buildCampaignCarouselPayload = (itemsList, isCampaignType = true) => {
  if (!Array.isArray(itemsList) || itemsList.length < 2) return null;
  const cards = [];
  const displayItems = itemsList.slice(0, 10);

  for (let i = 0; i < displayItems.length; i++) {
    const item = displayItems[i];
    const title = String(item.title || item.name || 'Special Offer').substring(0, 24);
    
    // Body text: title, min spend / description, and expiry
    let desc = '';
    if (item.trigger_value && parseFloat(item.trigger_value) > 0) {
      desc += `Min Spend: RM ${parseFloat(item.trigger_value).toFixed(2)}\\n`;
    }
    const expStr = item.expire || item.end_date || item.valid_to;
    if (expStr) {
      const expDate = String(expStr).split(' ')[0];
      desc += `Valid until: ${expDate}`;
    } else {
      desc += 'Limited-time offer';
    }
    desc = desc.trim();

    const imgUrl = (item.image_url || item.image?.src || DEFAULT_OUTLET_APP_ICON).trim();
    const portalUrl = isCampaignType
      ? 'https://oasis.member.app360.my/tabs/campaign?label=Campaigns'
      : 'https://oasis.member.app360.my/tabs/promotion?label=Monthly%20Promotion&categoryId=12';

    cards.push({
      card_index: i,
      type: 'cta_url',
      header: {
        type: 'image',
        image: {
          link: imgUrl
        }
      },
      body: {
        text: `*${title}*\\n${desc}`
      },
      action: {
        name: 'cta_url',
        parameters: {
          display_text: 'View Offer',
          url: portalUrl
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
        text: isCampaignType 
          ? '🎉 *Ongoing Campaigns & Activities!* Swipe horizontally to explore:' 
          : '✨ *Latest Promotions & Offers!* Swipe horizontally to explore:'
      },
      action: {
        cards: cards
      }
    }
  };
};

const buildSingleCampaignCardPayload = (item, isCampaignType = true) => {
  const title = String(item.title || item.name || 'Special Offer').substring(0, 24);
  let desc = '';
  if (item.trigger_value && parseFloat(item.trigger_value) > 0) {
    desc += `Min Spend: RM ${parseFloat(item.trigger_value).toFixed(2)}\\n`;
  }
  const expStr = item.expire || item.end_date || item.valid_to;
  if (expStr) {
    const expDate = String(expStr).split(' ')[0];
    desc += `Valid until: ${expDate}`;
  } else {
    desc += 'Limited-time offer';
  }
  desc = desc.trim();

  const imgUrl = (item.image_url || item.image?.src || DEFAULT_OUTLET_APP_ICON).trim();
  const portalUrl = isCampaignType
    ? 'https://oasis.member.app360.my/tabs/campaign?label=Campaigns'
    : 'https://oasis.member.app360.my/tabs/promotion?label=Monthly%20Promotion&categoryId=12';

  return {
    messaging_product: 'whatsapp',
    recipient_type: 'individual',
    type: 'interactive',
    interactive: {
      type: 'cta_url',
      header: {
        type: 'image',
        image: {
          link: imgUrl
        }
      },
      body: {
        text: isCampaignType 
          ? `🎉 *${title}*\\n${desc}`
          : `✨ *${title}*\\n${desc}`
      },
      action: {
        name: 'cta_url',
        parameters: {
          display_text: 'View Offer',
          url: portalUrl
        }
      }
    }
  };
};
"""

# 2. Add Voucher Carousel helper: buildVoucherCarouselPayload
voucher_carousel_helper = """
const buildVoucherCarouselPayload = (vList, memberPhone, baseGatewayUrl) => {
  if (!Array.isArray(vList) || vList.length < 2) return null;
  const cards = [];
  const displayVouchers = vList.slice(0, 10);

  for (let i = 0; i < displayVouchers.length; i++) {
    const v = displayVouchers[i];
    const vCode = v.code || 'VOUCHER';
    const vTitle = String(v.title || 'CASH VOUCHER').substring(0, 24);
    const vVal = v.value ? `RM ${v.value}` : 'REWARD';
    const vExp = v.expires_at ? v.expires_at.split(' ')[0] : 'Limited Time';
    const cardUrl = `${baseGatewayUrl}/api/v2/voucher_card/${memberPhone}_${Date.now()}.png?code=${encodeURIComponent(vCode)}&idx=${i}`;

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
        text: `*${vTitle}* (${vVal})\\nCode: *${vCode}*\\nExpires: ${vExp}`
      },
      action: {
        name: 'cta_url',
        parameters: {
          display_text: 'View Voucher',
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
};
"""

# Inject helpers into classifier
if "buildCampaignCarouselPayload" not in clf_code:
    idx_target = clf_code.find("const formatGroupedFullOutletList = () => {")
    clf_code = clf_code[:idx_target] + campaign_carousel_helper + "\n" + voucher_carousel_helper + "\n" + clf_code[idx_target:]
    print("Injected campaign and voucher carousel helpers into classifier.")

# 3. Update isPromo || isCampaign handler to output Carousel
old_promo_block = """    if (items.length > 0) {
      const topItems = items.slice(0, 3);
      
      // Pattern 2 Natural Malaysian Greeting Opener
      let opener;
      if (isMenuButton) {
        opener = isCampaign ? `🎉 *Ongoing Campaigns at ${brandName}:*` : `✨ *Latest Promotions at ${brandName}:*`;
      } else {
        const timeSalutation = (timeOfDay === 'morning') ? 'Morning' : (timeOfDay === 'night' ? 'Evening' : 'Hello');
        const userSalutation = isMember && memberName ? `${timeSalutation} ${memberName}!` : 'Hello there!';
        opener = isCampaign 
          ? `${userSalutation} ☀️ Got, got! We have exciting activities & campaigns running right now at *${brandName}*: 🎉`
          : `${userSalutation} ✨ Here are our latest promotions running right now at *${brandName}*:`;
      }
      
      const bubbles = [opener];

      topItems.forEach(item => {
        const imgTag = item.image_url ? `[MEDIA_IMAGE: ${item.image_url}]\\n` : '';
        const sub = item.subtitle && item.subtitle !== '-' && item.subtitle !== item.title ? `\\n${item.subtitle}` : '';
        const trig = (item.trigger_value && parseFloat(item.trigger_value) > 0) ? `\\nMin Spend: RM ${parseFloat(item.trigger_value).toFixed(2)}` : '';
        bubbles.push(`${imgTag}• *${item.title}*${sub}${trig}`);
      });

      fastOutput = bubbles.join('[MSG_SPLIT]');
      isFastPath = true;
    }"""

new_promo_block = """    if (items.length >= 2) {
      const carouselPayload = buildCampaignCarouselPayload(items, isCampaign);
      if (carouselPayload) {
        isInteractiveMenu = true;
        interactiveMenuPayload = carouselPayload;
        fastOutput = isCampaign ? `🎉 Ongoing Campaigns at *${brandName}*. Swipe to explore:` : `✨ Latest Promotions at *${brandName}*. Swipe to explore:`;
        isFastPath = true;
      } else {
        const bubbles = [isCampaign ? `🎉 *Ongoing Campaigns at ${brandName}:*` : `✨ *Latest Promotions at ${brandName}:*`];
        items.slice(0, 3).forEach(item => {
          const imgTag = item.image_url ? `[MEDIA_IMAGE: ${item.image_url}]\\n` : '';
          bubbles.push(`${imgTag}• *${item.title}*`);
        });
        fastOutput = bubbles.join('[MSG_SPLIT]');
        isFastPath = true;
      }
    } else if (items.length === 1) {
      const single = items[0];
      const cardPayload = buildSingleCampaignCardPayload(single, isCampaign);
      if (cardPayload) {
        isInteractiveMenu = true;
        interactiveMenuPayload = cardPayload;
        fastOutput = `*${single.title || single.name || 'Special Offer'}*`;
        isFastPath = true;
      } else {
        fastOutput = `• *${single.title || single.name || 'Special Offer'}*`;
        isFastPath = true;
      }
    }"""

if old_promo_block in clf_code:
    clf_code = clf_code.replace(old_promo_block, new_promo_block)
    print("Replaced isPromo || isCampaign with interactive carousel & single card!")

clf_node['parameters']['jsCode'] = clf_code

res = requests.put(url, headers=headers, json=clean_payload)
print('PUT status:', res.status_code)
if res.status_code == 200:
    act = requests.post(f'{url}/activate', headers=headers)
    print('Activate status:', act.status_code)
