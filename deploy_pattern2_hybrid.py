import json
import httpx
import asyncio
import re

async def deploy_pattern_2():
    workflow_id = "qbs6EG2nSNfcB4w2"
    api_url = f"https://n8n.app360.my/api/v1/workflows/{workflow_id}"
    headers = {
        "X-N8N-API-KEY": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ",
        "Content-Type": "application/json"
    }

    async with httpx.AsyncClient(timeout=45.0) as client:
        # 1. Fetch current workflow
        resp = await client.get(api_url, headers=headers)
        if resp.status_code != 200:
            print(f"Failed to fetch workflow: {resp.status_code} {resp.text}")
            return
        wf = resp.json()

        # Find nodes
        clf_node = None
        media_node = None
        for node in wf.get("nodes", []):
            if node.get("name") == "Unified Intent & Registration Classifier":
                clf_node = node
            elif node.get("name") == "Parse Media & Message":
                media_node = node

        if not clf_node or not media_node:
            print("Required nodes not found in workflow!")
            return

        clf_code = clf_node["parameters"]["jsCode"]
        media_code = media_node["parameters"]["jsCode"]

        # -------------------------------------------------------------
        # A. UPDATE INTENT CLASSIFIER (Expand keywords & Pattern 2 Sandwich)
        # -------------------------------------------------------------
        old_kw = """const isMoreCampaign = ok && (hasWord('more campaign', 'more campaigns', 'view more campaigns', 'more kempen', 'see more campaigns') || norm === 'more campaigns' || norm === 'more campaign');
const isCampaign = ok && (hasWord('campaign', 'campaigns', 'kempen', '活动') || isMoreCampaign);
const isMorePromo = ok && !isCampaign && (hasWord('more promo', 'more promos', 'more promotions', 'view more promos', 'see more promos') || norm === 'more promos' || norm === 'more promo');
const isPromo = ok && !isCampaign && (hasWord('promo', 'promos', 'promotion', 'promotions', 'deal', 'deals', 'offer', 'offers', 'promosi', 'tawaran', '优惠', '促销') || isMorePromo);"""

        new_kw = """const isMoreCampaign = ok && (hasWord('more campaign', 'more campaigns', 'view more campaigns', 'more kempen', 'see more campaigns') || norm === 'more campaigns' || norm === 'more campaign');
const isCampaign = ok && (
  hasWord('campaign', 'campaigns', 'kempen', 'activity', 'activities', 'aktiviti', 'event', 'events', 'acara', 'program', '活动') ||
  /(?:^|\\s)(?:any\\s+activity|any\\s+activities|got\\s+activity|ada\\s+aktiviti|what\\s+(?:is|are)\\s+the\\s+campaign|what\\s+(?:is|are)\\s+the\\s+activity|any\\s+event|ongoing\\s+event)(?:\\s|$)/i.test(rawNorm) ||
  isMoreCampaign
);
const isMorePromo = ok && !isCampaign && (hasWord('more promo', 'more promos', 'more promotions', 'view more promos', 'see more promos') || norm === 'more promos' || norm === 'more promo');
const isPromo = ok && !isCampaign && (
  hasWord('promo', 'promos', 'promotion', 'promotions', 'deal', 'deals', 'offer', 'offers', 'promosi', 'tawaran', 'discount', 'diskaun', 'sales', 'sale', '优惠', '促销') ||
  isMorePromo
);"""

        if old_kw not in clf_code:
            print("ERROR: Could not find old_kw in classifier code!")
            return
        clf_code = clf_code.replace(old_kw, new_kw, 1)

        # Update the PROMOTIONS & CAMPAIGNS section to Pattern 2 (The Hybrid Sandwich)
        idx1 = clf_code.find("// PROMOTIONS & CAMPAIGNS (Unified Hybrid Routing)")
        idx2 = clf_code.find("// POINTS & WALLET BALANCE", idx1)

        new_campaign_block = """// PROMOTIONS & CAMPAIGNS (Pattern 2: Hybrid Sandwich Engine)
  else if (isPromo || isCampaign) {
    const isMenuButton = interactiveId === 'menu_promos' || interactiveId === 'menu_campaigns' || interactiveId === 'more_campaigns' || norm === 'promo' || norm === 'campaign';
    const items = isCampaign ? crmCampaigns : (crmPromos.length > 0 ? crmPromos : crmCampaigns);

    if (items.length > 0) {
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
        bubbles.push(`${imgTag}*${item.title}*${sub}${trig}`);
      });

      fastOutput = bubbles.join('[MSG_SPLIT]');
      isFastPath = true;
    } else {
      fastOutput = `There are no active ${isCampaign ? 'campaigns' : 'promotions'} at the moment. Stay tuned for exciting updates! 😊`;
      isFastPath = true;
    }
  }

  """

        clf_code = clf_code[:idx1] + new_campaign_block + clf_code[idx2:]
        clf_node["parameters"]["jsCode"] = clf_code
        print("Updated Unified Intent & Registration Classifier code!")

        # -------------------------------------------------------------
        # B. UPDATE PARSE MEDIA & MESSAGE (Clean inline MEDIA_IMAGE handling)
        # -------------------------------------------------------------
        old_rawparts = """// Split bubbles if [MSG_SPLIT] is present
const rawParts = textStr.includes('[MSG_SPLIT]') ? textStr.split('[MSG_SPLIT]').map(s => s.trim()).filter(Boolean) : [textStr];"""

        new_rawparts = """// Split bubbles if [MSG_SPLIT] is present, or if multiple inline [MEDIA_IMAGE:] tags exist without [MSG_SPLIT]
let rawParts;
if (textStr.includes('[MSG_SPLIT]')) {
  rawParts = textStr.split('[MSG_SPLIT]').map(s => s.trim()).filter(Boolean);
} else if (textStr.includes('[MEDIA_IMAGE:')) {
  // Automatically split before every [MEDIA_IMAGE: tag so photos always get their own media bubble
  rawParts = textStr.split(/(?=\\[MEDIA_IMAGE:)/).map(s => s.trim()).filter(Boolean);
} else {
  rawParts = [textStr];
}"""

        if old_rawparts not in media_code:
            print("ERROR: Could not find old_rawparts in Parse Media code!")
            return
        media_code = media_code.replace(old_rawparts, new_rawparts, 1)
        media_node["parameters"]["jsCode"] = media_code
        print("Updated Parse Media & Message code!")

        # -------------------------------------------------------------
        # C. SAVE UPDATED WORKFLOW TO N8N
        # -------------------------------------------------------------
        update_payload = {
            "name": wf.get("name"),
            "nodes": wf.get("nodes"),
            "connections": wf.get("connections"),
            "settings": wf.get("settings", {})
        }

        put_resp = await client.put(api_url, headers=headers, json=update_payload)
        if put_resp.status_code == 200:
            print("Successfully deployed Pattern 2 Hybrid Engine to live n8n workflow!")
        else:
            print(f"Failed to update workflow: {put_resp.status_code} {put_resp.text}")

if __name__ == "__main__":
    asyncio.run(deploy_pattern_2())
