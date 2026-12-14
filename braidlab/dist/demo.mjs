/** Deterministic synthetic fixtures. These are NOT experimental or published data. */
function random(seed) {
  let s = seed >>> 0;
  return () => { s = (1664525 * s + 1013904223) >>> 0; return s / 4294967296; };
}

const provenance = {
  kind: 'synthetic',
  description: 'Deterministic software demonstration; not a measurement or a reconstruction of any publication.',
  generatorVersion: '1.0.0',
};
const fixed = n => Number(n).toFixed(8);

export function createDemo(mode = 'tensile') {
  if (!['tensile', 'thermal', 'creep'].includes(mode)) throw new Error(`Unknown demo mode: ${mode}`);
  const files = [];
  for (const [angleIndex, angle] of [35, 45, 55].entries()) {
    const conditions = mode === 'tensile' ? [0, 10] : [0];
    const replicates = mode === 'tensile' ? 3 : 2;
    for (const exposure of conditions) {
      for (let replicate = 1; replicate <= replicates; replicate++) {
        const seed = 20261209 + angle * 127 + exposure * 23 + replicate * 991 + mode.length;
        const rng = random(seed);
        const id = `${mode}-${angle}-${exposure}-r${replicate}`;
        const config = {
          id, mode, group: mode === 'tensile' ? `${angle} deg / ${exposure} cycles` : `${angle} deg`,
          angle, exposure: mode === 'tensile' ? exposure : null,
          provenance: {...provenance, seed},
        };
        let text;
        if (mode === 'tensile') {
          const E = [6100, 4300, 2900][angleIndex] * (1 + (rng() - .5) * .11) * (exposure ? .83 : 1);
          Object.assign(config, {columns: {x: 'strain_pct', y: 'load_N'}, xUnit: 'percent', yUnit: 'N', area_mm2: 12, gauge_mm: 50, fitMin: .05, fitMax: .25});
          const lines = ['strain_pct,load_N'];
          for (let i = 0; i <= 160; i++) {
            const pct = i * .025;
            const eps = pct / 100;
            const knee = .0045;
            let stress = eps <= knee ? E * eps : E * knee + E * .36 * (eps - knee);
            if (eps > .029) stress -= E * 2.0 * (eps - .029);
            stress = Math.max(0, stress + (rng() - .5) * .16);
            if (i === 0) stress = 0;
            lines.push(`${fixed(pct)},${fixed(stress * config.area_mm2)}`);
          }
          text = lines.join('\n') + '\n';
        } else if (mode === 'thermal') {
          const cte = [-1.6, 2.7, 7.2][angleIndex] + (rng() - .5) * .45;
          const offset = (rng() - .5) * 20;
          Object.assign(config, {columns: {x: 'temperature_C', y: 'strain_microstrain'}, strainUnit: 'microstrain', fitMin: 20, fitMax: 100});
          const lines = ['temperature_C,strain_microstrain'];
          for (let i = 0; i <= 100; i++) {
            const temperature = 20 + i;
            const strain = offset + cte * (temperature - 20) + (rng() - .5) * 1.6;
            lines.push(`${fixed(temperature)},${fixed(strain)}`);
          }
          text = lines.join('\n') + '\n';
        } else {
          const initial = [.36, .48, .63][angleIndex] * (1 + (rng() - .5) * .06);
          const primary = [.015, .025, .04][angleIndex];
          const ratePctPerHour = [.0007, .0014, .0026][angleIndex] * (1 + (rng() - .5) * .08);
          Object.assign(config, {columns: {x: 'time_s', y: 'strain_microstrain'}, timeUnit: 's', strainUnit: 'microstrain', stress_MPa: 30, fitMin: 4, fitMax: 24});
          const lines = ['time_s,strain_microstrain'];
          for (let i = 0; i <= 96; i++) {
            const hours = i * .25;
            const strainPct = initial + primary * Math.log1p(hours * 2) + ratePctPerHour * hours + (rng() - .5) * .0001;
            lines.push(`${fixed(hours * 3600)},${fixed(strainPct * 10000)}`);
          }
          text = lines.join('\n') + '\n';
        }
        files.push({filename: `${id}.csv`, text, config});
      }
    }
  }
  return files;
}
