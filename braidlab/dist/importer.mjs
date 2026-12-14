/**
 * BraidLab generic instrument-text importer v1.1.0.
 * Handles tested delimited-text patterns, not proprietary instrument formats.
 * Suggestions require manual review; specimen geometry is never inferred.
 */
import { parseCSV } from './engine.mjs';

const MAX_HEADER_RECORDS = 100;
const MAX_LABEL_LENGTH = 512;
const normalized = (s) => s.normalize('NFKC').toLowerCase().replace(/[μµ]/g, 'u').replace(/[εϵ]/g, 'e');
const keyOf = (s) => normalized(s).replace(/[^a-z0-9]/g, '');
const NUMBER = /^[+-]?(?:\d+\.?\d*|\.\d+)(?:e[+-]?\d+)?$/i;
const ALIASES = {
  strain: ['strain', 'engineeringstrain', 'axialstrain', 'tensilestrain', 'longitudinalstrain', 'extensometerstrain', 'axialengineeringstrain'],
  extension: ['extension', 'displacement', 'elongation', 'crossheaddisplacement', 'crossheadextension', 'axialextension', 'actuatordisplacement'],
  force: ['force', 'load', 'tensileforce', 'axialforce', 'tensileload', 'axialload', 'loadcellforce'],
  stress: ['stress', 'engineeringstress', 'axialstress', 'tensilestress'],
  temperature: ['temperature', 'temp', 'specimentemperature', 'sampletemperature', 'chambertemperature'],
  time: ['time', 'elapsedtime', 'testtime', 'duration', 'elapsed'],
};
const ALIAS_MAP = new Map(Object.entries(ALIASES).flatMap(([kind, names]) => names.map((name) => [name, kind])));

/** Logical records retain physical line positions and quoted embedded newlines. */
function logicalRecords(text) {
  const records = [];
  let start = 0, startLine = 1, line = 1, quoted = false, fieldStarted = false, closedQuote = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === '"') {
      if (quoted) {
        if (text[i + 1] === '"') i++;
        else { quoted = false; closedQuote = true; }
      } else {
        if (fieldStarted || closedQuote) throw new Error(`Invalid delimited text: quote inside an unquoted field at physical line ${line}.`);
        quoted = true; fieldStarted = true;
      }
    } else if (c === '\r' || c === '\n') {
      const width = c === '\r' && text[i + 1] === '\n' ? 2 : 1;
      if (!quoted) {
        records.push({ text: text.slice(start, i), line: startLine });
        start = i + width;
        startLine = line + 1;
        fieldStarted = false; closedQuote = false;
      }
      line++;
      if (width === 2) i++;
    } else if (!quoted) {
      if (c === ',' || c === '\t' || c === ';') { fieldStarted = false; closedQuote = false; }
      else {
        if (closedQuote) throw new Error(`Invalid delimited text: unexpected character after a closing quote at physical line ${line}.`);
        fieldStarted = true;
      }
    }
  }
  if (quoted) throw new Error('Invalid delimited text: unclosed quoted field.');
  if (start < text.length) records.push({ text: text.slice(start), line: startLine });
  return records;
}

function unitInfo(value) {
  let raw = String(value).trim();
  if (!raw || raw.length > 64) return { unit: null, kind: null, unknown: true, raw };
  if ((raw[0] === '(' && raw.at(-1) === ')') || (raw[0] === '[' && raw.at(-1) === ']')) raw = raw.slice(1, -1).trim();
  if (/[()[\]]/.test(raw)) return { unit: null, kind: null, unknown: true, raw };
  const u = normalized(raw).replace(/\s+/g, '');
  const values = new Map([
    ['n', ['N', 'force']], ['kn', ['kN', 'force']],
    ['mpa', ['MPa', 'stress']], ['gpa', ['GPa', 'stress']],
    ['mm', ['mm', 'extension']],
    ['%', ['percent', 'strain']], ['percent', ['percent', 'strain']], ['pct', ['percent', 'strain']],
    ['1', ['strain', 'strain']], ['-', ['strain', 'strain']], ['strain', ['strain', 'strain']],
    ['dimensionless', ['strain', 'strain']], ['mm/mm', ['strain', 'strain']], ['m/m', ['strain', 'strain']],
    ['microstrain', ['microstrain', 'strain']], ['ustrain', ['microstrain', 'strain']],
    ['ue', ['microstrain', 'strain']], ['microepsilon', ['microstrain', 'strain']],
    ['c', ['C', 'temperature']], ['°c', ['C', 'temperature']], ['degc', ['C', 'temperature']], ['celsius', ['C', 'temperature']],
    ['s', ['s', 'time']], ['sec', ['s', 'time']], ['second', ['s', 'time']], ['seconds', ['s', 'time']],
    ['min', ['min', 'time']], ['minute', ['min', 'time']], ['minutes', ['min', 'time']],
    ['h', ['h', 'time']], ['hr', ['h', 'time']], ['hour', ['h', 'time']], ['hours', ['h', 'time']],
    ['v', ['V', 'voltage']], ['mv', ['mV', 'voltage']], ['volt', ['V', 'voltage']], ['volts', ['V', 'voltage']],
  ]);
  const match = values.get(u);
  return match ? { unit: match[0], kind: match[1], unknown: false, raw } : { unit: null, kind: null, unknown: true, raw };
}

function inspectHeader(label) {
  if (label.length > MAX_LABEL_LENGTH) return { label, quantity: null, units: [], issue: 'Header exceeds the inference length limit.' };
  const units = [];
  // Bracketed suffixes are explicit annotations. Unknown or conflicting annotations remain unresolved.
  let base = label.replace(/\([^)]*\)|\[[^\]]*\]/g, (annotation) => { units.push(unitInfo(annotation)); return ' '; }).trim();
  if (/[()[\]]/.test(base)) return { label, quantity: null, units, issue: 'Malformed unit annotation.' };
  let quantity = ALIAS_MAP.get(keyOf(base)) || null;
  if (!quantity) {
    // Unit suffixes after underscore or whitespace are recognized only when the remaining semantic name is exact.
    const match = /^(.*?)(?:_|\s+)([^_\s]+)$/.exec(base);
    if (match && ALIAS_MAP.has(keyOf(match[1]))) {
      quantity = ALIAS_MAP.get(keyOf(match[1]));
      units.push(unitInfo(match[2])); base = match[1];
    }
  }
  return { label, quantity, units, issue: null };
}
function quote(value, delimiter) {
  return /["\r\n]/.test(value) || value.includes(delimiter) ? `"${value.replace(/"/g, '""')}"` : value;
}
function cellsOf(record, delimiter, width) {
  const synthetic = Array.from({ length: width }, (_, i) => `column_${i}`).join(delimiter);
  const parsed = parseCSV(`${synthetic}\n${record}`);
  if (!parsed.rows.length) return null;
  return parsed.headers.map((h) => parsed.rows[0][h]);
}
function isUnitsRow(cells) {
  if (!cells) return false;
  const nonempty = cells.map((s) => s.trim()).filter(Boolean);
  if (!nonempty.length || nonempty.every((s) => NUMBER.test(s))) return false;
  // Bare '-', or a numeric measurement row containing one literal '1', is not evidence of units.
  if (!nonempty.some((s) => /[a-zA-Zμµεϵ%°()[\]]/.test(s))) return false;
  if (!nonempty.some((s) => !unitInfo(s).unknown || /^[([][^\r\n]*[)\]]$/.test(s))) return false;
  const allUnitLike = nonempty.every((s) => s.length <= 64 && !NUMBER.test(s) &&
    (!unitInfo(s).unknown || /^[([][^\r\n]*[)\]]$/.test(s) || /^[a-zA-Zμµεϵ°%/]+$/.test(s)));
  return allUnitLike;
}
function candidateScore(headers, mode) {
  const infos = headers.map(inspectHeader);
  const quantities = new Set(infos.map((h) => h.quantity));
  const hasX = mode === 'tensile' ? quantities.has('strain') || quantities.has('extension') : quantities.has(mode === 'thermal' ? 'temperature' : 'time');
  const hasY = mode === 'tensile' ? quantities.has('stress') || quantities.has('force') : quantities.has('strain') || quantities.has('extension');
  const known = infos.filter((h) => h.quantity).length;
  return (hasX ? 50 : 0) + (hasY ? 50 : 0) + known + Math.min(headers.length, 10) / 100;
}
function chooseAxis(infos, priorities, axis, warnings) {
  for (const quantity of priorities) {
    const choices = infos.filter((h) => h.quantity === quantity && !h.units.some((u) => u.kind === 'voltage'));
    if (choices.length === 1) return choices[0];
    if (choices.length > 1) {
      warnings.push(`Ambiguous ${axis} channel: multiple ${quantity} columns (${choices.map((h) => h.label).join(', ')}). Select manually.`);
      return null;
    }
  }
  warnings.push(`No unambiguous ${axis} channel was identified from semantic headers. Select manually; raw voltage channels are never assigned physical quantities.`);
  return null;
}
function resolvedUnit(info, expected, warnings) {
  if (!info) return null;
  if (info.issue) { warnings.push(`${info.label}: ${info.issue}`); return null; }
  if (!info.units.length) { warnings.push(`${info.label}: units are unresolved. Confirm the physical units manually.`); return null; }
  if (info.units.some((u) => u.unknown)) {
    warnings.push(`${info.label}: unrecognized or malformed unit annotation. No unit was inferred.`); return null;
  }
  const distinct = [...new Set(info.units.map((u) => u.unit))];
  if (distinct.length !== 1 || info.units.some((u) => u.kind !== expected)) {
    warnings.push(`${info.label}: conflicting or incompatible units. No unit was inferred.`); return null;
  }
  return distinct[0];
}
function normalizeDecimalCommas(rows, headers, delimiter, warnings) {
  let changed = 0, ambiguous = 0;
  const converted = rows.map((row) => Object.fromEntries(headers.map((header) => {
    const raw = row[header], s = raw.trim();
    const m = /^([+-]?\d+),(\d+)([eE][+-]?\d+)?$/.exec(s);
    if (!m) return [header, raw];
    const integer = m[1].replace(/^[+-]/, '');
    // 1,234 could be 1.234 or a thousands grouping. Retain it instead of guessing.
    const unambiguous = m[2].length !== 3 || /^0+$/.test(integer) || Boolean(m[3]);
    if (delimiter !== ',' && unambiguous) { changed++; return [header, s.replace(',', '.')]; }
    ambiguous++;
    return [header, raw];
  })));
  if (changed) warnings.push(`Normalized ${changed} unambiguous decimal-comma numeric cell(s) to decimal points in ${delimiter === '\t' ? 'tab' : 'semicolon'}-delimited data.`);
  if (ambiguous) warnings.push(`${ambiguous} comma-form numeric cell(s) remain unchanged because the delimiter or decimal/thousands interpretation is ambiguous. Review before analysis.`);
  return converted;
}

/**
 * Inspect one specimen file. headerLine and unitsRow are 1-based physical lines.
 * configPatch contains only semantic mappings and explicitly recognized units;
 * area, gauge, calibration, fit windows and specimen identity remain user inputs.
 */
export function inspectInstrumentCSV(text, mode = 'tensile') {
  if (typeof text !== 'string') throw new TypeError('Instrument input must be text.');
  if (!['tensile', 'thermal', 'creep'].includes(mode)) throw new Error('Choose tensile, thermal, or creep inspection.');
  text = text.replace(/^\uFEFF/, '');
  const records = logicalRecords(text);
  if (!records.some((r) => r.text.trim())) throw new Error('Instrument file is empty.');
  let selected = null;
  const limit = Math.min(MAX_HEADER_RECORDS, records.length);
  for (let i = 0; i < limit; i++) {
    const record = records[i];
    if (!record.text.trim()) continue;
    let parsed;
    try { parsed = parseCSV(record.text); } catch { continue; }
    if (parsed.headers.length < 2 || parsed.headers.length > 256) continue;
    if (parsed.headers.every((h) => NUMBER.test(h))) continue;
    const score = candidateScore(parsed.headers, mode);
    // Earliest record wins equal scores. Never scan beyond the first 100 logical records.
    if (!selected || score > selected.score) selected = { i, score, parsed };
  }
  if (!selected) throw new Error('No usable delimited header was found in the first 100 logical records. Check delimiters, quotes and unique column names.');
  const { i: headerIndex, parsed: header } = selected;
  const warnings = ['Import suggestions require review. Confirm column mappings, units, calibration and specimen geometry before analysis.'];
  let next = headerIndex + 1;
  while (next < records.length && !records[next].text.trim()) next++;
  let unitIndex = null, unitCells = null;
  if (next < records.length) {
    // A malformed-width next record is an error, not a footer or unit row to discard.
    const cells = cellsOf(records[next].text, header.delimiter, header.headers.length);
    if (isUnitsRow(cells)) { unitIndex = next; unitCells = cells; }
  }
  const infos = header.headers.map(inspectHeader);
  const headers = header.headers.map((name, index) => {
    if (unitCells?.[index]?.trim()) {
      const raw = unitCells[index].trim();
      infos[index].units.push(unitInfo(raw));
      // Retain the original header, adding the separate unit annotation when needed.
      const suffix = raw.replace(/^\((.*)\)$/, '$1').replace(/^\[(.*)\]$/, '$1');
      if (!inspectHeader(name).units.length) return `${name} (${suffix})`;
    }
    return name;
  });
  if (new Set(headers).size !== headers.length) throw new Error('Unit annotations create duplicate column names; rename the source columns explicitly.');
  infos.forEach((info, index) => { info.label = headers[index]; });
  const body = records.slice(headerIndex + 1).filter((_, offset) => headerIndex + 1 + offset !== unitIndex).map((r) => r.text);
  const parsed = parseCSV([headers.map((h) => quote(h, header.delimiter)).join(header.delimiter), ...body].join('\n'));
  if (!parsed.rows.length) throw new Error('No measurement records remain after the header and optional units row.');
  const rows = normalizeDecimalCommas(parsed.rows, headers, header.delimiter, warnings);
  if (headerIndex > 0) warnings.push(`Skipped ${headerIndex} preamble logical record(s); data header starts at physical line ${records[headerIndex].line}.`);
  if (unitIndex !== null) warnings.push(`Read a separate units row at physical line ${records[unitIndex].line}.`);
  for (const info of infos) if (info.issue) warnings.push(`${info.label}: ${info.issue}`);
  const configPatch = { columns: {} };
  const x = chooseAxis(infos, mode === 'tensile' ? ['strain', 'extension'] : [mode === 'thermal' ? 'temperature' : 'time'], 'x', warnings);
  const y = chooseAxis(infos, mode === 'tensile' ? ['stress', 'force'] : ['strain', 'extension'], 'y', warnings);
  let xu = null, yu = null;
  if (x) {
    configPatch.columns.x = x.label;
    xu = resolvedUnit(x, x.quantity, warnings);
    if (xu) {
      if (mode === 'tensile') configPatch.xUnit = xu;
      else if (mode === 'thermal') configPatch.temperatureUnit = xu;
      else configPatch.timeUnit = xu;
    }
  }
  if (y) {
    configPatch.columns.y = y.label;
    yu = resolvedUnit(y, y.quantity, warnings);
    if (yu) configPatch[mode === 'tensile' ? 'yUnit' : 'strainUnit'] = yu;
  }
  if (x?.quantity === 'extension' || y?.quantity === 'extension') warnings.push('Displacement-to-strain conversion requires an explicitly supplied gauge length and compliance assessment.');
  if (mode === 'tensile' && y?.quantity === 'force') warnings.push('Force-to-stress conversion requires an explicitly supplied original cross-sectional area.');
  if (!Object.keys(configPatch.columns).length) delete configPatch.columns;
  const confidence = x && y && xu && yu ? 'high' : x && y ? 'medium' : 'low';
  return { headers, rows, delimiter: header.delimiter, configPatch, warnings: [...new Set(warnings)],
    detected: { headerLine: records[headerIndex].line, unitsRow: unitIndex === null ? null : records[unitIndex].line,
      profile: unitIndex !== null ? 'generic-unit-row' : headerIndex > 0 ? 'generic-preamble' : 'generic-delimited',
      confidence, needsReview: true } };
}
