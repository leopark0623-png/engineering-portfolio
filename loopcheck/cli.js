'use strict';
const fs = require('node:fs');
const { analyze, exportCsv } = require('./engine');
const [path, low, high, limit, guard] = process.argv.slice(2);
if (process.argv.length !== 7) {
  console.error('Usage: node cli.js data.csv low high tolerance_pct allowance_pct');
  process.exitCode = 2;
} else {
  try {
    if (fs.statSync(path).size > 65536) throw Error('CSV exceeds 64 KiB.');
    const report = analyze(fs.readFileSync(path,'utf8'), {low,high,limit,guard});
    process.stdout.write(exportCsv(report));
    console.error(JSON.stringify({status:report.status, counts:report.counts, peak:report.worst}));
    process.exitCode = {within:0,review:3,outside:1}[report.status];
  } catch(err) {
    console.error(err.message);
    process.exitCode = 2;
  }
}
