/** Illustrative, editable CAD assumptions. No supplier quotes or measured hardware data. */
export const DEFAULT_PROJECT = {
  schemaVersion: 1,
  name: 'FieldSense voltage monitor',
  currency: 'CAD',
  design: {
    vinNominal: 12, vinMax: 16.8, adcVref: 3.3, adcBits: 12,
    rTop: 47000, rBottom: 10000, resistorTolerancePct: 1,
    capNf: 100, capTolerancePct: 10, sourceResistance: 0,
    loadResistance: 1000000, signalHz: 10, maxSourceImpedance: 10000,
    headroomPct: 5
  },
  economics: {
    batchSize: 500, sellingPrice: 89, yieldPct: 95, channelFeePct: 10,
    shippingPerUnit: 4.5, assemblyMinutes: 8, testMinutes: 3,
    laborRate: 30, nre: 8000, tooling: 1200, contingencyPct: 5
  },
  bom: [
    { id: 'mcu', name: 'Microcontroller module', category: 'Electronics', quantity: 1, unitCost: 6.5, moq: 10, leadDays: 14, note: 'Illustrative estimate; not a supplier quote' },
    { id: 'pcb', name: 'Two-layer circuit board', category: 'PCB', quantity: 1, unitCost: 2.4, moq: 20, leadDays: 12, note: 'Illustrative estimate; not a supplier quote' },
    { id: 'resistors', name: 'Divider resistors', category: 'Electronics', quantity: 2, unitCost: 0.08, moq: 100, leadDays: 7, note: 'Illustrative estimate; tolerance specified in Circuit Lab' },
    { id: 'capacitor', name: 'Filter capacitor', category: 'Electronics', quantity: 1, unitCost: 0.12, moq: 100, leadDays: 7, note: 'Illustrative estimate; not a supplier quote' },
    { id: 'connector', name: 'Power and signal connectors', category: 'Electronics', quantity: 2, unitCost: 0.9, moq: 50, leadDays: 10, note: 'Illustrative estimate; not a supplier quote' },
    { id: 'enclosure', name: 'Enclosure', category: 'Mechanical', quantity: 1, unitCost: 4.2, moq: 25, leadDays: 21, note: 'Illustrative estimate; not a supplier quote' },
    { id: 'packaging', name: 'Packaging and label', category: 'Packaging', quantity: 1, unitCost: 1.1, moq: 100, leadDays: 7, note: 'Illustrative estimate; not a supplier quote' }
  ]
};

export function cloneProject(project = DEFAULT_PROJECT) {
  return JSON.parse(JSON.stringify(project));
}

function preset(id, name, description, design, economics = {}, bom = null) {
  const project = cloneProject();
  project.name = name;
  Object.assign(project.design, design);
  Object.assign(project.economics, economics);
  if (bom) project.bom = bom;
  return { id, name, description, project };
}

export const PRESETS = [
  { id: 'voltage-monitor', name: '12 V voltage monitor', description: 'A loaded resistor divider with a low-pass filter. Illustrative 500-unit CAD scenario.', project: cloneProject() },
  preset('sensor-input', '24 V sensor input', 'Higher input range; explore headroom, impedance, and filtering trade-offs.',
    { vinNominal: 24, vinMax: 30, rTop: 100000, rBottom: 10000, capNf: 47, signalHz: 20 },
    { batchSize: 250, sellingPrice: 109, assemblyMinutes: 10, testMinutes: 5, nre: 11000 }),
  preset('battery-accessory', 'Compact battery accessory', 'Lower-voltage input with an intentionally tighter margin and a small production batch.',
    { vinNominal: 7.4, vinMax: 8.4, rTop: 18000, rBottom: 10000, capNf: 220, signalHz: 5 },
    { batchSize: 100, sellingPrice: 59, yieldPct: 92, assemblyMinutes: 6, testMinutes: 2, nre: 4500, tooling: 600 })
];
