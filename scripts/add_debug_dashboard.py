with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/api/routes.py', 'r', encoding='utf-8') as f:
    text = f.read()

debug_routes = '''

# -----------------------------------------------------------------------------
# Developer / Demo Debug Console (/debug)
# -----------------------------------------------------------------------------
from fastapi.responses import HTMLResponse

@router.get("/debug", response_class=HTMLResponse)
async def get_debug_dashboard():
    """Lightweight single-page debug dashboard for testing and live inspection."""
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Oasis AI Gateway — Debug Console</title>
  <link href="https://cdn.jsdelivr.net/npm/tailwindcss@2.2.19/dist/tailwind.min.css" rel="stylesheet">
  <style>
    body { background-color: #0b0f19; color: #e2e8f0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    .card { background-color: #151d30; border: 1px solid #1e293b; border-radius: 0.75rem; }
    .badge-ok { background-color: rgba(16, 185, 129, 0.2); color: #10b981; border: 1px solid rgba(16, 185, 129, 0.4); }
    .badge-err { background-color: rgba(239, 68, 68, 0.2); color: #ef4444; border: 1px solid rgba(239, 68, 68, 0.4); }
  </style>
</head>
<body class="p-4 md:p-8">
  <div class="max-w-6xl mx-auto space-y-6">
    <!-- Header -->
    <div class="flex items-center justify-between pb-4 border-b border-gray-800">
      <div>
        <h1 class="text-2xl font-bold text-white flex items-center gap-2">
          ⚡ Oasis AI Gateway <span class="text-xs px-2 py-0.5 rounded badge-ok font-mono">DEBUG CONSOLE</span>
        </h1>
        <p class="text-xs text-gray-400 mt-1">Universal Loyalty MCP Gateway — Live Latency & Log Inspector</p>
      </div>
      <button onclick="refreshData()" class="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white rounded text-xs font-semibold shadow transition">
        🔄 Refresh Live
      </button>
    </div>

    <!-- Metric Summary Tiles -->
    <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
      <div class="card p-4">
        <p class="text-xs text-gray-400 uppercase font-semibold">Gateway Status</p>
        <p class="text-xl font-bold text-green-400 mt-1 flex items-center">
          <span class="inline-block w-2.5 h-2.5 bg-green-500 rounded-full mr-2 animate-pulse"></span> ONLINE
        </p>
        <p class="text-xs text-gray-500 mt-1">Render Container Active</p>
      </div>
      <div class="card p-4">
        <p class="text-xs text-gray-400 uppercase font-semibold">Live Latency</p>
        <p class="text-xl font-bold text-white mt-1" id="ping-latency">-- ms</p>
        <p class="text-xs text-green-400 mt-1" id="ping-status">Measuring...</p>
      </div>
      <div class="card p-4">
        <p class="text-xs text-gray-400 uppercase font-semibold">Security Vault</p>
        <p class="text-xl font-bold text-blue-400 mt-1">PBKDF2 SHA-256</p>
        <p class="text-xs text-gray-500 mt-1">4-Digit PIN & Lockout Guard</p>
      </div>
      <div class="card p-4">
        <p class="text-xs text-gray-400 uppercase font-semibold">Fast-Path Status</p>
        <p class="text-xl font-bold text-yellow-400 mt-1">Zero-Token Engine</p>
        <p class="text-xs text-gray-500 mt-1">Regex Pre-Classifier Active</p>
      </div>
    </div>

    <!-- Quick Test Tools -->
    <div class="card p-5">
      <h2 class="text-sm font-semibold uppercase text-gray-300 mb-3">🛠️ Live Member & Alias Lookup</h2>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
        <input id="test-phone" type="text" placeholder="Phone (e.g. 60175704922)" value="60175704922" 
               class="bg-gray-900 border border-gray-700 px-3 py-2 rounded text-sm text-white focus:outline-none focus:border-blue-500">
        <button onclick="testCheckAvailability()" class="bg-indigo-600 hover:bg-indigo-500 text-white px-4 py-2 rounded text-sm font-semibold">
          Check CRM & PIN Status
        </button>
        <button onclick="unlinkAlias()" class="bg-red-700 hover:bg-red-600 text-white px-4 py-2 rounded text-sm font-semibold">
          Unlink Phone Alias
        </button>
      </div>
      <div id="test-result" class="mt-3 p-3 bg-gray-900 border border-gray-800 rounded text-xs font-mono text-gray-300 hidden whitespace-pre-wrap overflow-x-auto max-h-48"></div>
    </div>

    <!-- Recent Execution Audit Log Table -->
    <div class="card p-5">
      <div class="flex items-center justify-between mb-4">
        <h2 class="text-sm font-semibold uppercase text-gray-300">📋 Recent MCP Execution Ledger</h2>
        <span class="text-xs text-gray-500">Real-time gateway queries</span>
      </div>
      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead>
            <tr class="text-gray-400 border-b border-gray-800 pb-2">
              <th class="p-2">Time</th>
              <th class="p-2">Tool</th>
              <th class="p-2">Action</th>
              <th class="p-2">User ID / Phone</th>
              <th class="p-2">Latency</th>
              <th class="p-2">Status</th>
            </tr>
          </thead>
          <tbody id="logs-table" class="divide-y divide-gray-800">
            <tr>
              <td colspan="6" class="p-4 text-center text-gray-500">Loading ledger logs...</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>

  <script>
    async function measurePing() {
      const start = performance.now();
      try {
        const res = await fetch('/health');
        const end = performance.now();
        const diff = Math.round(end - start);
        document.getElementById('ping-latency').innerText = diff + ' ms';
        document.getElementById('ping-status').innerText = 'Healthy (200 OK)';
      } catch (e) {
        document.getElementById('ping-latency').innerText = 'ERR';
        document.getElementById('ping-status').innerText = 'Unreachable';
      }
    }

    async function loadLogs() {
      try {
        const res = await fetch('/api/v2/debug/logs');
        const data = await res.json();
        const tbody = document.getElementById('logs-table');
        tbody.innerHTML = '';
        
        if (!data.logs || data.logs.length === 0) {
          tbody.innerHTML = '<tr><td colspan="6" class="p-4 text-center text-gray-500">No tool calls logged yet.</td></tr>';
          return;
        }

        data.logs.forEach(row => {
          const tr = document.createElement('tr');
          tr.className = 'hover:bg-gray-800 transition';
          const isOk = row.status === 'success' || row.status === 'ok';
          const statusBadge = isOk 
            ? '<span class="px-2 py-0.5 rounded text-xs badge-ok">SUCCESS</span>' 
            : '<span class="px-2 py-0.5 rounded text-xs badge-err">ERROR</span>';
          
          const timeStr = row.timestamp ? row.timestamp.replace('T', ' ').substring(11, 19) : '--:--:--';
          
          tr.innerHTML = `
            <td class="p-2 font-mono text-gray-400">${timeStr}</td>
            <td class="p-2 font-semibold text-blue-300">${row.tool_name || 'mcp'}</td>
            <td class="p-2 font-mono text-gray-300">${row.action || '-'}</td>
            <td class="p-2 font-mono text-gray-400">${row.user_id ? row.user_id.replace(/^(\\d{4})\\d+(\\d{4})$/, '$1****$2') : '-'}</td>
            <td class="p-2 font-mono text-gray-300">${row.execution_time_ms ? Math.round(row.execution_time_ms) + ' ms' : '-'}</td>
            <td class="p-2">${statusBadge}</td>
          `;
          tbody.appendChild(tr);
        });
      } catch (e) {
        console.error('Failed to load logs', e);
      }
    }

    async function testCheckAvailability() {
      const phone = document.getElementById('test-phone').value.trim();
      const resBox = document.getElementById('test-result');
      resBox.classList.remove('hidden');
      resBox.innerText = 'Querying CRM availability and PIN status...';
      try {
        const res = await fetch('/api/mcp_runner', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            tool: 'manage_member_account',
            args: { action: 'check_availability', user_id: phone }
          })
        });
        const json = await res.json();
        resBox.innerText = JSON.stringify(json, null, 2);
      } catch (e) {
        resBox.innerText = 'Error querying endpoint: ' + e.message;
      }
    }

    async function unlinkAlias() {
      const phone = document.getElementById('test-phone').value.trim();
      const resBox = document.getElementById('test-result');
      resBox.classList.remove('hidden');
      resBox.innerText = 'Unlinking phone alias...';
      try {
        const res = await fetch('/api/v2/identity/link_alias', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ sender_phone: phone, action: 'unlink' })
        });
        const json = await res.json();
        resBox.innerText = JSON.stringify(json, null, 2);
      } catch (e) {
        resBox.innerText = 'Error unlinking: ' + e.message;
      }
    }

    function refreshData() {
      measurePing();
      loadLogs();
    }

    refreshData();
    setInterval(measurePing, 15000);
  </script>
</body>
</html>
"""
    return HTMLResponse(content=html_content)


@router.get("/api/v2/debug/logs")
async def get_debug_logs():
    """Returns recent MCP tool execution logs for the debug console."""
    from app.core.audit_ledger import audit_ledger
    try:
        logs = await audit_ledger.query_logs(limit=25)
        return {"status": "success", "logs": logs}
    except Exception as e:
        return {"status": "error", "logs": [], "message": str(e)}
'''

if "/debug" not in text:
    with open('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/app/api/routes.py', 'a', encoding='utf-8') as f:
        f.write(debug_routes)
    print("Added /debug dashboard and /api/v2/debug/logs to routes.py!")
else:
    print("/debug route already exists")
