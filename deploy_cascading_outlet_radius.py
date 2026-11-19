import json
import httpx
import asyncio

async def deploy_radius_fallback():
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

        # 1. Replace findNearestOutlets with cascading radius: 1km -> 3km -> 5km -> 10km (fallback to nearest overall if > 10km)
        old_nearest = """const findNearestOutlets = (userLat, userLon, limit = 3) => {
  const valid = [];
  for (const o of crmOutlets) {
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    if (!isNaN(lat) && !isNaN(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && lat !== 999.9999999) {
      const dist = calculateDistanceKm(userLat, userLon, lat, lon);
      valid.push({
        ...o,
        distanceKm: dist,
        distanceFormatted: dist < 1 ? `${Math.round(dist * 1000)} m` : `${dist.toFixed(1)} km`
      });
    }
  }
  valid.sort((a, b) => a.distanceKm - b.distanceKm);
  return valid.slice(0, limit);
};"""

        new_nearest = """// Cascading Radius Nearest Outlet Finder (1km > 3km > 5km > 10km, showing 3 to 5 outlets)
const findNearestOutlets = (userLat, userLon, minLimit = 3, maxLimit = 5) => {
  const valid = [];
  for (const o of crmOutlets) {
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    if (!isNaN(lat) && !isNaN(lon) && Math.abs(lat) <= 90 && Math.abs(lon) <= 180 && lat !== 999.9999999) {
      const dist = calculateDistanceKm(userLat, userLon, lat, lon);
      valid.push({
        ...o,
        distanceKm: dist,
        distanceFormatted: dist < 1 ? `${Math.round(dist * 1000)} m` : `${dist.toFixed(1)} km`
      });
    }
  }
  valid.sort((a, b) => a.distanceKm - b.distanceKm);
  if (valid.length === 0) return { outlets: [], radiusTier: 0 };

  // Cascading radius checks: 1km -> 3km -> 5km -> 10km
  const radii = [1, 3, 5, 10];
  for (const r of radii) {
    const inRadius = valid.filter(o => o.distanceKm <= r);
    if (inRadius.length > 0) {
      return { outlets: inRadius.slice(0, maxLimit), radiusTier: r };
    }
  }

  // Fallback if none found within 10km: return nearest 3 outlets overall
  return { outlets: valid.slice(0, minLimit), radiusTier: 0, isFallback: true };
};"""

        if old_nearest not in clf_code:
            print("ERROR: old_nearest not found in classifier code!")
            return
        clf_code = clf_code.replace(old_nearest, new_nearest, 1)

        # 2. Replace findOutletsWithRadius with cascading radius: 1km -> 3km -> 5km -> 10km (showing 3 to 5 outlets)
        old_radius = """const findOutletsWithRadius = (queryText, radiusKm = 10) => {
  const direct = findMatchingOutlets(queryText);
  if (direct.length === 0) return [];

  // Find any direct match that has valid Malaysian geographic coordinates
  const anchorWithCoord = direct.find(o => {
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    return !isNaN(lat) && !isNaN(lon) && lat >= 0.5 && lat <= 8.0 && lon >= 99.0 && lon <= 120.5;
  });

  // If no direct matches have valid coordinates, return just the text/keyword direct matches
  if (!anchorWithCoord) {
    return direct;
  }

  const anchorLat = parseFloat(anchorWithCoord.latitude);
  const anchorLon = parseFloat(anchorWithCoord.longitude);

  const matchedIds = new Set(direct.map(o => o.outlet_id));
  const nearbyOutlets = [];

  for (const o of crmOutlets) {
    if (matchedIds.has(o.outlet_id)) continue;
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    if (!isNaN(lat) && !isNaN(lon) && lat >= 0.5 && lat <= 8.0 && lon >= 99.0 && lon <= 120.5) {
      const dist = calculateDistanceKm(anchorLat, anchorLon, lat, lon);
      if (dist <= radiusKm) {
        nearbyOutlets.push({
          ...o,
          distanceKm: dist
        });
      }
    }
  }

  nearbyOutlets.sort((a, b) => a.distanceKm - b.distanceKm);
  return [...direct, ...nearbyOutlets];
};"""

        new_radius = """// Cascading Radius Text/Keyword Outlet Finder (1km > 3km > 5km > 10km, showing 3 to 5 outlets)
const findOutletsWithRadius = (queryText, minLimit = 3, maxLimit = 5) => {
  const direct = findMatchingOutlets(queryText);
  if (direct.length === 0) return [];

  // If direct keyword matches already have 3 to 5 outlets, return them capped
  if (direct.length >= minLimit) {
    return direct.slice(0, maxLimit);
  }

  // Find any direct match with valid Malaysian geographic coordinates to anchor neighboring search
  const anchorWithCoord = direct.find(o => {
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    return !isNaN(lat) && !isNaN(lon) && lat >= 0.5 && lat <= 8.0 && lon >= 99.0 && lon <= 120.5;
  });

  // If no direct matches have valid coordinates, return direct matches as-is
  if (!anchorWithCoord) {
    return direct.slice(0, maxLimit);
  }

  const anchorLat = parseFloat(anchorWithCoord.latitude);
  const anchorLon = parseFloat(anchorWithCoord.longitude);
  const matchedIds = new Set(direct.map(o => o.outlet_id));

  // Collect candidate neighbor outlets with distances
  const candidates = [];
  for (const o of crmOutlets) {
    if (matchedIds.has(o.outlet_id)) continue;
    const lat = parseFloat(o.latitude);
    const lon = parseFloat(o.longitude);
    if (!isNaN(lat) && !isNaN(lon) && lat >= 0.5 && lat <= 8.0 && lon >= 99.0 && lon <= 120.5) {
      const dist = calculateDistanceKm(anchorLat, anchorLon, lat, lon);
      candidates.push({ ...o, distanceKm: dist });
    }
  }
  candidates.sort((a, b) => a.distanceKm - b.distanceKm);

  // Cascading radius search: 1km -> 3km -> 5km -> 10km to top up to 3-5 outlets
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

  // Combine direct matches with neighboring outlets within the cascading radius (3 to 5 total)
  return [...direct, ...neighbors].slice(0, maxLimit);
};"""

        if old_radius not in clf_code:
            print("ERROR: old_radius not found in classifier code!")
            return
        clf_code = clf_code.replace(old_radius, new_radius, 1)

        # 3. Update the execution logic in OUTLETS & LIVE GPS LOCATION
        old_exec_target = "if (isLiveLocation) {\n      delete sd.sessions[phone];\n      const nearest = findNearestOutlets(userLocation.latitude, userLocation.longitude, 3);"
        new_exec_target = """if (isLiveLocation) {
      delete sd.sessions[phone];
      const nearestResult = findNearestOutlets(userLocation.latitude, userLocation.longitude, 3, 5);
      const nearest = nearestResult.outlets || [];"""

        if old_exec_target not in clf_code:
            print("ERROR: old_exec_target not found in classifier code!")
            return
        clf_code = clf_code.replace(old_exec_target, new_exec_target, 1)

        # Also replace findOutletsWithRadius(userText, 10) -> findOutletsWithRadius(userText, 3, 5)
        clf_code = clf_code.replace("const directMatches = findOutletsWithRadius(userText, 10);", "const directMatches = findOutletsWithRadius(userText, 3, 5);")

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
            print("Successfully deployed cascading radius (1km > 3km > 5km > 10km fallback) with 3-5 outlet limits to live n8n workflow!")
        else:
            print(f"Failed to update workflow: {put_resp.status_code} {put_resp.text}")

if __name__ == "__main__":
    asyncio.run(deploy_radius_fallback())
