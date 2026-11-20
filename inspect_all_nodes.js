const fs = require('fs');
const execData = JSON.parse(fs.readFileSync('c:/Users/user/Desktop/Work/Work 3 - MCP Tools - Universal AI Loyalty Gateway/exec_156074_full.json', 'utf8'));
const runData = execData.data.resultData.runData;

// Let's print EVERY node's full data
for (const [name, nodeArr] of Object.entries(runData)) {
  const item = nodeArr[0].data?.main?.[0]?.[0]?.json;
  console.log(`=== Node: ${name} ===`);
  if (item) {
    console.log("  keys:", Object.keys(item));
    if (item.has_media !== undefined || item.media_url !== undefined || item.output !== undefined) {
      console.log("  has_media:", item.has_media, "| media_url:", item.media_url);
    }
  }
}
