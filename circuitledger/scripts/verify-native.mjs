import { spawnSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { resolve, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import assert from 'node:assert/strict';
import { PRESETS, cloneProject } from '../dist/core/defaults.js';
import { analyzeCircuit, analyzeEconomics } from '../dist/core/engine.js';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
export const DESIGN_KEYS = ['vinNominal','vinMax','adcVref','adcBits','rTop','rBottom','resistorTolerancePct','capNf','capTolerancePct','sourceResistance','loadResistance','signalHz','maxSourceImpedance','headroomPct'];
export const ECONOMIC_KEYS = ['batchSize','sellingPrice','yieldPct','channelFeePct','shippingPerUnit','assemblyMinutes','testMinutes','laborRate','nre','tooling','contingencyPct'];
export const BOM_KEYS = ['quantity','unitCost','moq','leadDays'];

export function createNativeRunner() {
  const scratch = mkdtempSync(resolve(tmpdir(), 'circuitledger-reference-'));
  const executable = resolve(scratch, 'reference');
  const compilation = spawnSync('g++', ['-std=c++17', '-O2', '-Wall', '-Wextra', '-pedantic', resolve(root, 'native/reference.cpp'), '-o', executable], { encoding: 'utf8', timeout: 30000 });
  if (compilation.error || compilation.status !== 0) {
    rmSync(scratch, { recursive: true, force: true });
    throw new Error(`C++17 compilation failed: ${compilation.error?.message || compilation.stderr}`);
  }
  const raw = args => spawnSync(executable, args.map(String), { encoding: 'utf8', timeout: 10000 });
  const calculate = args => {
    const result = raw(args);
    if (result.error || result.status !== 0) throw new Error(result.error?.message || result.stderr);
    return JSON.parse(result.stdout);
  };
  return {
    circuit: design => calculate(['circuit', ...DESIGN_KEYS.map(key => design[key])]),
    economics: (economics, bom) => calculate(['economics', ...ECONOMIC_KEYS.map(key => economics[key]), ...bom.flatMap(line => BOM_KEYS.map(key => line[key]))]),
    raw,
    cleanup: () => rmSync(scratch, { recursive: true, force: true })
  };
}

export function assertParity(js, native, label) {
  for (const [key, expected] of Object.entries(native)) {
    const actual = js[key];
    if (expected === null) assert.equal(actual, null, `${label}.${key}`);
    else {
      assert.equal(typeof actual, 'number', `${label}.${key} must exist`);
      assert.ok(Number.isFinite(actual) && Number.isFinite(expected), `${label}.${key} must be finite`);
      assert.ok(Math.abs(actual-expected) <= 2e-10*Math.max(1,Math.abs(expected)), `${label}.${key}: JS ${actual} vs C++ ${expected}`);
    }
  }
}

export function economicParityView(result) {
  const view = { ...result };
  view.totalRequired = result.purchasePlan.reduce((sum, line) => sum+line.required,0);
  view.totalPurchased = result.purchasePlan.reduce((sum, line) => sum+line.purchased,0);
  for (const row of result.salesStress) {
    view[`sold${row.sellThroughPct}`] = row.soldUnits;
    view[`salesStress${row.sellThroughPct}`] = row.batchResult;
  }
  return view;
}

export function parityScenarios() {
  const projects = PRESETS.map(preset => cloneProject(preset.project));
  for (let i=0; i<24; i++) {
    const project = cloneProject();
    project.design = { ...project.design, vinNominal: 1+i, vinMax: 2+i*1.3, rTop: 1000+i*5100, rBottom: 2000+i*470, sourceResistance: i*39, loadResistance: 5000+i*83000, capNf: 10+i*39, resistorTolerancePct: i%6, capTolerancePct: i%4*10, signalHz: 1+i*25 };
    project.economics = { ...project.economics, batchSize: 1+i*37, sellingPrice: i%5 === 0 ? 0 : 10+i*4, yieldPct: i%7 === 0 ? 0 : 50+i*2, channelFeePct: i%4*10, nre: i*350, tooling: 100+i*55 };
    project.bom = [{ id: 'test', name: 'Verification component', quantity: i%3 === 0 ? 0.07 : 1+i%4/2, unitCost: 0.1+i*0.4, moq: i%5*100, leadDays: 7 }];
    projects.push(project);
  }
  const quantityBoundary = cloneProject();
  quantityBoundary.economics.batchSize = 300;
  quantityBoundary.bom = [{ id:'fractional', name:'Fractional quantity boundary', quantity:0.07, unitCost:1, moq:0, leadDays:1 }];
  projects.push(quantityBoundary);
  const goodBoundary = cloneProject();
  goodBoundary.economics.batchSize = 375;
  goodBoundary.economics.yieldPct = 18.4;
  projects.push(goodBoundary);
  const oneGood = cloneProject();
  oneGood.economics.batchSize = 3;
  oneGood.economics.yieldPct = 50;
  projects.push(oneGood);
  return projects;
}

export function verifyAll(runner) {
  const scenarios = parityScenarios();
  for (const [index, project] of scenarios.entries()) {
    assertParity(analyzeCircuit(project.design), runner.circuit(project.design), `circuit[${index}]`);
    assertParity(economicParityView(analyzeEconomics(project.economics,project.bom)), runner.economics(project.economics,project.bom), `economics[${index}]`);
  }
  return { circuitCases: scenarios.length, economicCases: scenarios.length };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const runner = createNativeRunner();
  try {
    const counts = verifyAll(runner);
    console.log(`C++17 reference verification passed: ${counts.circuitCases} circuit scenarios and ${counts.economicCases} economics scenarios.`);
    console.log('Independent numeric reference only; this does not establish physical hardware accuracy or financial outcomes.');
  } finally { runner.cleanup(); }
}
