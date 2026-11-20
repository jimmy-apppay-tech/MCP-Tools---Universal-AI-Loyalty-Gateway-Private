const fs = require('fs');
const vm = require('vm');
const https = require('https');

const options = {
  hostname: 'n8n.app360.my',
  path: '/api/v1/workflows/qbs6EG2nSNfcB4w2',
  headers: {
    'X-N8N-API-KEY': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI1MzAyMWMwZi0wOGQ2LTRmZTItYTQ3NS0yY2YxNjJhMDI2YjYiLCJpc3MiOiJuOG4iLCJhdWQiOiJwdWJsaWMtYXBpIiwianRpIjoiYTVhZDdlN2QtOTY4OC00NzZiLThiOGYtNzFkNzFlMjdjZDMwIiwiaWF0IjoxNzk0Mjg0ODMxLCJleHAiOjE3OTY4MzIwMDB9.2L2OJ6y1YIcZA82smgKYvD19ckZxd8FOeoOq4nfrlcQ'
  }
};

https.get(options, (res) => {
  let data = '';
  res.on('data', chunk => data += chunk);
  res.on('end', () => {
    const wf = JSON.parse(data);
    const clf = wf.nodes.find(n => n.name === 'Unified Intent & Registration Classifier');
    const code = clf.parameters.jsCode;
    console.log('Testing n8n code compilation...');
    try {
      new vm.Script('(function() {\n' + code + '\n})');
      console.log('SUCCESS: Unified Intent & Registration Classifier code compiled with ZERO syntax errors!');
    } catch (err) {
      console.error('STILL HAS ERROR:', err.message);
      console.error(err.stack);
    }
  });
});
