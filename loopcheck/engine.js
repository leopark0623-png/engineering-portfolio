/* Paired up/down 4–20 mA residuals. The browser and CLI run identical code. */
'use strict';
const LoopCheck = (() => {
  const header = 'reference,up_mA,down_mA';
  const numberPattern = /^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i;
  const directions = ['up','down'];
  const pct = current => current * (100 / 16);
  function number(value, label) {
    if (!numberPattern.test(String(value).trim()) || !Number.isFinite(Number(value))
        || Math.abs(Number(value)) > 1e9) throw Error(label + ' needs a finite decimal number (magnitude ≤ 1e9).');
    return Number(value);
  }
  function parse(text) {
    if (typeof text !== 'string' || text.length > 65536) throw Error('Use a CSV of at most 64 KiB.');
    const lines = text.replace(/^\uFEFF/,'').trim().split(/\r\n?|\n/);
    if (lines.shift().split(',').map(s => s.trim()).join(',') !== header)
      throw Error('Expected columns in this order: ' + header);
    if (lines.length < 3 || lines.length > 101) throw Error('Use 3–101 paired points including both range endpoints.');
    return lines.map((line,i) => {
      const cells = line.split(',');
      if (cells.length !== 3) throw Error('Line ' + (i+2) + ' must have exactly three numbers.');
      return cells.map((s,j) => number(s,'Line ' + (i+2) + ', ' + header.split(',')[j]));
    });
  }
  function classify(error, limit, guard) {
    const magnitude = Math.abs(error);
    // Negligible cushion at a decimal boundary, in percentage points of span.
    if (magnitude + guard <= limit + 1e-10) return 'within';
    if (magnitude - guard > limit + 1e-10) return 'outside';
    return 'review';
  }
  function analyze(text, options = {}) {
    const data = parse(text);
    const opt = {low:0, high:250, limit:0.25, guard:0.015, ...options};
    const low = number(opt.low,'Lower range'), high = number(opt.high,'Upper range');
    const limit = number(opt.limit,'Tolerance'), guard = number(opt.guard,'Allowance');
    if (high-low < 1e-6) throw Error('Upper range must exceed lower range by at least 0.000001.');
    if (limit <= 0 || limit > 100 || guard < 0 || guard > 100)
      throw Error('Tolerance must be in (0, 100] and allowance in [0, 100], both in % of span.');
    if (data[0][0] !== low || data.at(-1)[0] !== high)
      throw Error('First and last references must equal the declared lower and upper range.');
    const counts = {within:0,review:0,outside:0};
    const points = data.map(([ref, up, down], i) => {
      if (i && ref <= data[i-1][0]) throw Error('References must increase strictly. Pair reverse readings by reference.');
      if ([up,down].some(v => Math.abs(v)>1000)) throw Error('Check mA units on line ' + (i+2) + '. Magnitudes above 1000 mA are unsupported.');
      const fraction = (ref-low) / (high-low);
      const ideal = 4 + 16*fraction;
      const readings = [up,down].map((mA, j) => {
        const error = pct(mA - ideal);
        const status = classify(error, limit, guard);
        counts[status]++;
        return {ref, direction:directions[j], mA, error, status};
      });
      return {ref, ideal, fraction, readings, mean:(up+down)/2, hysteresis:pct(Math.abs(up-down))};
    });
    const readings = points.flatMap(p=>p.readings);
    const worst = readings.reduce((a,b)=>Math.abs(a.error)>=Math.abs(b.error)?a:b);
    const zero = pct(points[0].mean-4);
    const span = pct(points.at(-1).mean-points[0].mean-16);
    const hysteresis = Math.max(...points.map(p=>p.hysteresis));
    const nonlinearity = Math.max(...points.map(p=>Math.abs(pct(p.mean-p.ideal) - zero - p.fraction*span)));
    const status = counts.outside ? 'outside' : counts.review ? 'review' : 'within';
    return {low,high,limit,guard,counts,status,worst,hysteresis,zero,span,nonlinearity,points};
  }
  function exportCsv(result) {
    const out = ['reference,direction,ideal_mA,observed_mA,error_pct_span,paired_gap_pct_span,tolerance_pct_span,allowance_pct_span,decision'];
    for (const p of result.points) for (const r of p.readings) {
      out.push([r.ref, r.direction, Number(p.ideal.toFixed(10)), r.mA, Number(r.error.toFixed(10)),
        Number(p.hysteresis.toFixed(10)), result.limit, result.guard, r.status].join(','));
    }
    return out.join('\r\n')+'\r\n';
  }
  return {analyze,exportCsv,parse};
})();
if (typeof module !== 'undefined') module.exports = LoopCheck;
