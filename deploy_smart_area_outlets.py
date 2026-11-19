import json
import httpx
import asyncio

async def deploy_smart_area_outlets():
    workflow_id = "qbs6EG2nSNfcB4w2"
    api_url = f"https://n8n.app360.my/api/v1/workflows/{workflow_id}"
    headers = {
        "X-N8N-API-KEY": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ",
        "Content-Type": "application/json"
    }

    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.get(api_url, headers=headers)
        if resp.status_code != 200:
            print(f"Failed to fetch workflow: {resp.status_code} {resp.text}")
            return
        wf = resp.json()

        clf_node = None
        for node in wf.get("nodes", []):
            if node.get("name") == "Unified Intent & Registration Classifier":
                clf_node = node
                break

        if not clf_node:
            print("Classifier node not found!")
            return

        clf_code = clf_node["parameters"]["jsCode"]

        # 1. Update formatOutletCard to include Google Maps Link cleanly
        old_format_card = """const formatOutletCard = (o) => {
  let line = "• *" + (o.outlet_name || 'Store') + "*";
  const addr = (o.address || [o.city, o.state].filter(Boolean).join(', ') || '').trim();
  if (addr) {
    line += " — " + addr;
  }
  if (o.operating_hours) {
    line += " (" + o.operating_hours + ")";
  }
  return line;
};"""

        new_format_card = """const formatOutletCard = (o) => {
  let line = "• *" + (o.outlet_name || 'Store') + "*";
  if (o.isNeighbor && o.distanceFormatted) {
    line += " (~" + o.distanceFormatted + " away)";
  }
  const addr = (o.address || [o.city, o.state].filter(Boolean).join(', ') || '').trim();
  if (addr) {
    line += "\\n  " + addr;
  }
  if (o.operating_hours) {
    line += "\\n  🕒 " + o.operating_hours;
  }
  
  // Clean Google Maps URL
  let mapUrl = o.google_maps_url || o.map_url || null;
  const lat = parseFloat(o.latitude);
  const lon = parseFloat(o.longitude);
  if (!mapUrl && !isNaN(lat) && !isNaN(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && lat !== 999.9999999) {
    mapUrl = `https://maps.google.com/?q=${lat},${lon}`;
  }
  if (mapUrl) {
    line += `\\n  📍 Direction: ${mapUrl}`;
  }
  return line;
};"""

        if old_format_card not in clf_code:
            print("ERROR: old_format_card not found in classifier code!")
            return
        clf_code = clf_code.replace(old_format_card, new_format_card, 1)

        # 2. Update findOutletsWithRadius logic
        old_radius_func_start = "// Cascading Radius Text/Keyword Outlet Finder (1km > 3km > 5km > 10km, showing 3 to 5 outlets)\nconst findOutletsWithRadius = (queryText, minLimit = 3, maxLimit = 5) => {"
        idx_r_start = clf_code.find(old_radius_func_start)
        idx_r_end = clf_code.find("// ============================================================================", idx_r_start)

        new_radius_func = """// Smart Area & Cascading Neighbor Outlet Finder:
// - If queried area has multiple branches (e.g. Puchong with 7): show all direct matches, no neighboring needed.
// - If queried area has only 1 or 2 branches (e.g. Bukit Jalil with 1): top up with nearby branches (1km > 3km > 5km > 10km) capped at 5 total.
const findOutletsWithRadius = (queryText, minLimit = 3, maxLimit = 5) => {
  const direct = findMatchingOutlets(queryText);
  if (direct.length === 0) return { directMatches: [], neighborMatches: [], allMatches: [] };

  // Rule 1: If area already has 3 or more direct branches (e.g. Puchong with 7), show ALL direct branches without neighbors
  if (direct.length >= minLimit) {
    return {
      directMatches: direct,
      neighborMatches: [],
      allMatches: direct
    };
  }

  // Rule 2: Area has 1 or 2 outlets (e.g. Bukit Jalil has 1) -> expand to neighboring radius (1km > 3km > 5km > 10km) capped at 5 total
  const anchorWithCoord = direct.find(o => {
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    return !isNaN(lat) && !isNaN(lon) && lat >= 0.5 && lat <= 8.0 && lon >= 99.0 && lon <= 120.5;
  });

  if (!anchorWithCoord) {
    return { directMatches: direct, neighborMatches: [], allMatches: direct };
  }

  const anchorLat = parseFloat(anchorWithCoord.latitude);
  const anchorLon = parseFloat(anchorWithCoord.longitude);
  const matchedIds = new Set(direct.map(o => o.outlet_id));

  const candidates = [];
  for (const o of crmOutlets) {
    if (matchedIds.has(o.outlet_id)) continue;
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    if (!isNaN(lat) && !isNaN(lon) && lat >= 0.5 && lat <= 8.0 && lon >= 99.0 && lon <= 120.5) {
      const dist = calculateDistanceKm(anchorLat, anchorLon, lat, lon);
      candidates.push({
        ...o,
        distanceKm: dist,
        distanceFormatted: dist < 1 ? `${Math.round(dist * 1000)} m` : `${dist.toFixed(1)} km`,
        isNeighbor: true
      });
    }
  }
  candidates.sort((a, b) => a.distanceKm - b.distanceKm);

  const radii = [1, 3, 5, 10];
  let neighbors = [];
  for (const r of radii) {
    const inRadius = candidates.filter(o => o.distanceKm <= r);
    if (inRadius.length > 0) {
      neighbors = inRadius;
      if (direct.length + neighbors.length >= minLimit) {
        break;
      }
    }
  }

  const remainingSlots = Math.max(0, maxLimit - direct.length);
  const cappedNeighbors = neighbors.slice(0, remainingSlots);

  return {
    directMatches: direct,
    neighborMatches: cappedNeighbors,
    allMatches: [...direct, ...cappedNeighbors]
  };
};

"""

        clf_code = clf_code[:idx_r_start] + new_radius_func + clf_code[idx_r_end:]

        # 3. Update the outlet presentation block for queryText
        idx_disp = clf_code.find("const directMatches = findOutletsWithRadius(userText, 3, 5);")
        idx_disp_end = clf_code.find("isFastPath = true;", idx_disp) + len("isFastPath = true;")

        new_display_block = """const outletResult = findOutletsWithRadius(userText, 3, 5);
      const allOutlets = outletResult.allMatches || [];
      if (allOutlets.length > 0) {
        // Extract clean matched city or state name for header
        const cleanTokensForHeader = userText.toLowerCase().replace(/[^\\p{L}\\p{N}\\s]/gu, ' ').split(/\\s+/);
        let matchedLocationName = '';
        for (const o of outletResult.directMatches) {
          const c = String(o.city || '').toLowerCase();
          const s = String(o.state || '').toLowerCase();
          if (c && cleanTokensForHeader.includes(c)) { matchedLocationName = o.city; break; }
          if (s && cleanTokensForHeader.includes(s)) { matchedLocationName = o.state; break; }
        }
        const headerLocation = matchedLocationName ? `in *${matchedLocationName}*` : 'for you';
        
        let message = `Here are our branches ${headerLocation}! 📍\\n\\n`;
        message += outletResult.directMatches.map(o => formatOutletCard(o)).join('\\n\\n');

        if (outletResult.neighborMatches && outletResult.neighborMatches.length > 0) {
          message += `\\n\\n📍 *Other Nearby Branches (within 10km):*\\n\\n`;
          message += outletResult.neighborMatches.map(o => formatOutletCard(o)).join('\\n\\n');
        }

        fastOutput = message;
        isFastPath = true;"""

        clf_code = clf_code[:idx_disp] + new_display_block + clf_code[idx_disp_end:]

        clf_node["parameters"]["jsCode"] = clf_code

        # Update n8n workflow
        update_payload = {
            "name": wf.get("name"),
            "nodes": wf.get("nodes"),
            "connections": wf.get("connections"),
            "settings": wf.get("settings", {})
        }
        put_resp = await client.put(api_url, headers=headers, json=update_payload)
        if put_resp.status_code == 200:
            print("Successfully deployed Smart Area & Neighboring fallback with Google Maps links to n8n!")
        else:
            print(f"Failed to update workflow: {put_resp.status_code} {put_resp.text}")

if __name__ == "__main__":
    asyncio.run(deploy_smart_area_outlets())
