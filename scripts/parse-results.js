// Parses test-results/results.json (Playwright JSON reporter) into key=value
// lines the Jenkinsfile reads: TOTAL, PASSED, FAILED, SKIPPED, DURATION,
// PASSRATE, and one "FAIL:<file>\t<title>" line per failed test.
const fs = require('fs');

const path = 'test-results/results.json';
if (!fs.existsSync(path)) {
  console.log('TOTAL=0\nPASSED=0\nFAILED=0\nSKIPPED=0\nDURATION=0s\nPASSRATE=0%');
  process.exit(0);
}

const data = JSON.parse(fs.readFileSync(path, 'utf-8'));
const s = data.stats || {};
const passed = s.expected || 0, failed = s.unexpected || 0, skipped = s.skipped || 0;
const total = passed + failed + skipped;
const ms = s.duration || 0;
const mins = Math.floor(ms / 60000), secs = Math.floor((ms % 60000) / 1000);

console.log(`TOTAL=${total}`);
console.log(`PASSED=${passed}`);
console.log(`FAILED=${failed}`);
console.log(`SKIPPED=${skipped}`);
console.log(`DURATION=${mins ? `${mins}m ${secs}s` : `${secs}s`}`);
console.log(`PASSRATE=${total ? Math.floor(passed * 100 / total) : 0}%`);

const clean = (t) => String(t).replace(/\n/g, ' ');
(function collect(suites = []) {
  for (const suite of suites) {
    for (const spec of suite.specs || []) {
      if (spec.ok === false) console.log(`FAIL:${clean(suite.title || '')}\t${clean(spec.title || 'Unknown')}`);
    }
    collect(suite.suites);
  }
})(data.suites);
