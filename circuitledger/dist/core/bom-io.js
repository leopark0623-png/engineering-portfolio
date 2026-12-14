/** CSV interoperability for costed BOMs. No network calls or spreadsheet evaluation. */
import {csvEncode, validateProject} from './engine.js';

/** Round-trippable costed BOM; procurement calculations belong in the report export. */
export function exportEditableBomCsv(project) {
  const validation = validateProject(project);
  if (!validation.valid) throw new Error(validation.errors.join(' '));
  return csvEncode([
    ['name', 'category', 'quantity', 'unitCost', 'moq', 'leadDays', 'note'],
    ...project.bom.map(row => [row.name, row.category || '', row.quantity, row.unitCost, row.moq, row.leadDays, row.note || '']),
  ]);
}
export const BOM_CSV_TEMPLATE = 'name,category,quantity,unitCost,moq,leadDays,note\r\nMicrocontroller module,Electronics,1,6.50,10,14,Illustrative CAD estimate\r\nSensor input passives,Electronics,1,0.45,100,7,Replace with an actual quotation\r\nPCB,Fabrication,1,3.20,10,14,Illustrative estimate\r\n';

const aliases = new Map([
  ['name', 'name'], ['part', 'name'], ['item', 'name'], ['description', 'name'], ['partname', 'name'],
  ['category', 'category'], ['type', 'category'],
  ['quantity', 'quantity'], ['qty', 'quantity'], ['quantityperunit', 'quantity'], ['qtyperunit', 'quantity'],
  ['unitcost', 'unitCost'], ['cost', 'unitCost'], ['unitprice', 'unitCost'], ['unitcostcad', 'unitCost'], ['price', 'unitCost'],
  ['moq', 'moq'], ['minimumorderquantity', 'moq'], ['minimumorder', 'moq'],
  ['leaddays', 'leadDays'], ['leadtime', 'leadDays'], ['leadtimedays', 'leadDays'],
  ['note', 'note'], ['notes', 'note'], ['source', 'note'], ['provenance', 'note'],
]);

/** Parse RFC-4180-style quoted CSV, including BOM, CRLF and embedded newlines. */
export function parseCsv(text) {
  if (typeof text !== 'string') throw new Error('CSV content must be text.');
  if (text.length > 1_000_000) throw new Error('CSV must be smaller than 1 MB.');
  text = text.replace(/^\uFEFF/, '');
  const rows = [];
  let row = [], field = '', quoted = false, closedQuote = false;
  const finishField = () => { row.push(field); field = ''; closedQuote = false; };
  const finishRow = () => {
    finishField();
    if (row.some(cell => cell.trim() !== '')) rows.push(row);
    row = [];
    if (rows.length > 201) throw new Error('A BOM can contain at most 200 component rows.');
  };
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"') {
        if (text[i + 1] === '"') { field += '"'; i++; }
        else { quoted = false; closedQuote = true; }
      } else field += ch;
      continue;
    }
    if (ch === ',') { finishField(); continue; }
    if (ch === '\n' || ch === '\r') {
      if (ch === '\r' && text[i + 1] === '\n') i++;
      finishRow();
      continue;
    }
    if (closedQuote) {
      if (ch === ' ' || ch === '\t') continue;
      throw new Error('Unexpected text after a closing CSV quote.');
    }
    if (ch === '"') {
      if (field.length !== 0) throw new Error('A quote must begin a CSV field; quote the whole field.');
      quoted = true;
    } else field += ch;
  }
  if (quoted) throw new Error('CSV has an unclosed quoted field.');
  if (field.length || row.length || closedQuote) finishRow();
  return rows;
}

function numericCell(raw, label, rowNumber, { min = 0, max = 1e9, integer = false, fallback } = {}) {
  if (raw === undefined || raw.trim() === '') {
    if (fallback !== undefined) return fallback;
    throw new Error(`Row ${rowNumber}: ${label} is required. A blank cost is not a zero cost.`);
  }
  const clean = raw.trim();
  if (!/^(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(clean)) {
    throw new Error(`Row ${rowNumber}: ${label} must be a number without currency symbols or thousands separators.`);
  }
  const n = Number(clean);
  if (!Number.isFinite(n) || n < min || n > max || (integer && !Number.isInteger(n))) {
    throw new Error(`Row ${rowNumber}: ${label} must be ${integer ? 'a whole number ' : ''}between ${min} and ${max}.`);
  }
  return n;
}

/** Returns normalized BOM rows; the caller also validates the complete project. */
export function parseBomCsv(text) {
  const rows = parseCsv(text);
  if (rows.length < 2) throw new Error('Include a header and at least one component row.');
  const headers = rows[0].map(h => aliases.get(h.toLowerCase().replace(/[^a-z0-9]/g, '')) || null);
  for (const required of ['name', 'quantity', 'unitCost']) {
    if (!headers.includes(required)) throw new Error(`Missing required column: ${required}. Download the CSV template for an example.`);
  }
  const recognized = headers.filter(Boolean);
  if (new Set(recognized).size !== recognized.length) throw new Error('CSV contains duplicate columns with the same meaning.');
  return rows.slice(1).map((cells, i) => {
    const rowNumber = i + 2;
    if (cells.length !== headers.length) throw new Error(`Row ${rowNumber}: expected ${headers.length} columns, received ${cells.length}. Quote names containing commas.`);
    const raw = Object.create(null);
    headers.forEach((h, index) => { if (h) raw[h] = cells[index]; });
    const name = (raw.name || '').trim();
    const category = (raw.category || 'Imported').trim() || 'Imported';
    const note = (raw.note || 'User-imported cost; verify currency and quotation.').trim();
    if (!name || name.length > 200) throw new Error(`Row ${rowNumber}: component name must contain 1–200 characters.`);
    if (category.length > 100 || note.length > 2000) throw new Error(`Row ${rowNumber}: category or note exceeds the project schema limit.`);
    return {
      id: `import-${i + 1}`, name, category,
      quantity: numericCell(raw.quantity, 'quantity per assembly', rowNumber, { min: 0.000001, max: 1000000 }),
      unitCost: numericCell(raw.unitCost, 'unit cost', rowNumber, { max: 1000000000 }),
      moq: numericCell(raw.moq, 'minimum order quantity', rowNumber, { integer: true, max: 1000000000, fallback: 1 }),
      leadDays: numericCell(raw.leadDays, 'lead days', rowNumber, { integer: true, max: 3650, fallback: 0 }),
      note,
    };
  });
}
