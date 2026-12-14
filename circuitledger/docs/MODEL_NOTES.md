# CircuitLedger model notes

Version: 1.0 design notes  
Created: 9 December 2026  
Status: software model; not a measured hardware characterization

## Purpose and scope

CircuitLedger asks two connected questions about a small electronics product:

1. Does a proposed passive voltage-sensing input meet the numerical constraints entered by the designer?
2. Under a stated bill of materials and production plan, what do its estimated unit economics and procurement cash look like?

The circuit and financial models deliberately have narrow, inspectable definitions. Their outputs are calculations from the entered assumptions. They do not establish product safety, customer demand, manufacturing yield, supplier availability, certification, or business viability.

Built-in projects use illustrative component prices in CAD. They are examples for exploring the tool, not supplier quotations. A calculation is only as current and complete as its inputs.

## 1. Circuit topology

The supported topology is a positive voltage source with source resistance `Rs`, an upper resistor `Rt`, and an output node connected to a lower resistor `Rb`, static ADC load resistance `RL`, and shunt capacitor `C`. All three output components return to the same ground. The capacitor is ideal and the circuit is linear. A true ADC is usually more complex than the static resistance used here.

Define:

```text
Rseries = Rs + Rt
Rparallel = (1 / Rb + 1 / RL)^(-1)
K = Rparallel / (Rseries + Rparallel)
Vout = Vin × K
```

`K` is the loaded DC divider ratio. `VoutNominal` uses the nominal input voltage. `VoutMax` uses the maximum input voltage. Both use nominal component values.

The loading model matters: a finite ADC input resistance is in parallel with the lower divider resistor, changing the divider ratio. Analog Devices explains both the divider's Thevenin source impedance and the gain error caused by finite ADC input impedance. [1]

### Source impedance and filter pole are different quantities

The resistance of the external source seen looking backward from the ADC input is:

```text
Rsource = (1 / (Rs + Rt) + 1 / Rb)^(-1)
```

The resistance seen by the shunt capacitor when the independent voltage source is set to zero also includes the modeled static ADC load:

```text
Rth = (1 / (Rs + Rt) + 1 / Rb + 1 / RL)^(-1)
```

The source-impedance design check should use `Rsource`. The RC time constant uses `Rth`. A small `RL` must not be interpreted as improving the external driving source simply because it reduces the filter's loaded pole resistance.

The maximum allowed source impedance is an input supplied by the designer. The default is an illustrative starting value, not a universal ADC specification. For example, Microchip AN2538 discusses a 10 kΩ guideline for its described ADC; the same document directs readers to the relevant device data sheet. [2]

### Ideal one-pole response

With capacitance in farads:

```text
tau = Rth × C
fc = 1 / (2π × tau)
H(f) = K / (1 + j × f/fc)
|H(f)| = K / sqrt(1 + (f/fc)^2)
Normalized filter attenuation = -10 × log10(1 + (f/fc)^2) dB
```

The normalized attenuation describes the additional low-pass loss relative to DC. Absolute input-to-output gain also includes the divider gain. These two quantities should not be confused when reading a plot.

For a zero-initial-condition step from 0 to `VinNominal`:

```text
Vout(t) = VinNominal × K × (1 - exp(-t/tau))
```

This is the ideal continuous-time response of this network. It is not the ADC's complete acquisition response, a sampled waveform, an aliasing analysis, or a measured settling result.

### ADC resolution estimate

For an ideal unipolar `N`-bit ADC with reference voltage `Vref`:

```text
Ideal output LSB = Vref / 2^N
Input-referred LSB = Vref / (2^N × K)
```

This quantization increment is a resolution calculation. It does not imply that the complete measurement has that accuracy. Reference error, gain/offset error, nonlinearity, noise, drift and acquisition effects can dominate it.

### Resistor dissipation

At maximum input voltage and nominal component values:

```text
Iseries = VinMax / (Rs + Rt + Rparallel)
Ptop = Iseries^2 × Rt
Pbottom = VoutMax^2 / Rb
```

These are ideal DC dissipation estimates, not a verified component-rating check. A real design still needs an actual part's voltage rating, pulse rating, temperature derating and layout review. A display in milliwatts is not proof that an arbitrary package is suitable.

## 2. Tolerance methods

### Worst-case divider limits

The application explores the specified upper and lower resistor tolerances at their limit values. For this positive passive divider, increasing the upper resistor reduces output and increasing the lower resistor raises output, with the fixed source and static load included. Evaluating corner combinations therefore provides the modeled DC extrema.

The ADC headroom check uses the worst-high output relative to the entered ADC reference, with the requested headroom percentage. Reference tolerance, resistor temperature coefficient, ADC offset and source-voltage uncertainty beyond `VinMax` are not included unless represented by changed inputs.

Capacitance tolerance changes the ideal time constant and cutoff frequency. It does not change the DC voltage of an ideal capacitor at steady state. A DC-output tolerance histogram should therefore not acquire extra spread merely from changing capacitor tolerance.

### Seeded Monte Carlo

The tolerance simulation samples independent uniform resistor deviations within the entered bounds, using a reproducible pseudorandom sequence. The histogram summarizes the resulting modeled DC outputs at maximum input voltage. Identical inputs, sample count and seed should reproduce identical results.

Reported percentiles describe this assumed simulation population. They are not confidence bounds on field performance. `withinLimitPct` is the fraction at or below the **requested headroom threshold**, `Vref × (1 - requested headroom fraction)`. The separate `withinAdcReferencePct` compares samples with the raw ADC reference. These are simulated constraint-pass fractions, **not measured production yield**. Real component distributions and correlations may differ from uniform, independent sampling.

Worst-case and Monte Carlo methods answer different questions. Analog Devices demonstrates both approaches and shows how distribution choice changes the resulting spread; it also notes the practical importance of selecting the correct parameter extremes. [3] CircuitLedger uses a smaller purpose-built model, not the LTspice engine or an imported device model.

### E24 candidate search

The candidate search examines E24 values from 100 Ω through 91 MΩ and checks the modeled headroom and worst-case external source-impedance limits. It is a constrained enumeration, not an artificial-intelligence design service. Candidates are ranked primarily by utilization of the permitted ADC input range, with a smaller penalty for divider current. Its results are feasible candidates within the enumerated range and assumptions; they are not a global optimum over all components, circuit topologies or manufacturing conditions. Signal bandwidth and component power ratings are not optimization constraints.

A candidate still needs consideration of input current, useful signal attenuation, resistor ratings and the actual ADC's behavior. A design passing the modeled voltage and source-impedance constraints is not automatically ready for a PCB.

## 3. What the ADC model omits

SAR converters charge an internal sampling capacitor during a finite acquisition interval. Texas Instruments describes settling as a function of the amplifier bandwidth, external filter, internal sampling circuit and ADC timing. [4] CircuitLedger does not currently solve that switched network.

The current implementation does not simulate:

- Sample-and-hold kickback, sampling timing, mux channel history or charge injection.
- ADC input-clamp behavior, absolute-maximum ratings, power-off backfeeding or negative-input protection.
- Op-amp stability, input common-mode range or amplifier output settling.
- Thermal noise, quantization-noise spectra, effective number of bits, distortion or aliasing.
- Real capacitor leakage, dielectric absorption, bias dependence, ESR or ESL.
- Resistor temperature drift, tracking or voltage coefficients.
- EMC, ESD, creepage, clearance, isolation or layout parasitics.

A useful next validation step is to choose an actual ADC and compare selected cases with its manufacturer model, then measure a low-voltage prototype. Neither has been claimed as completed in this release.

## 4. Economics and procurement definitions

`batchSize` is the number of attempted assemblies. `yieldPct` is a user-entered production assumption. It is independent of the circuit Monte Carlo result. The planned saleable quantity is the integer part of `batchSize × yieldPct / 100`. Every saleable unit is assumed sold at the entered price; this is a scenario assumption, not a demand forecast.

The model separates three concepts:

| Concept | Meaning |
| --- | --- |
| Consumed production cost | Components, assembly/test labor and the stated production contingency allocated to the attempted batch. |
| Contribution | Revenue remaining after modeled variable production, channel and shipping costs. |
| Procurement cash | Cash needed to buy the component quantities required by the batch and any minimum order quantity. |

For each BOM row, required quantity is rounded upward to a whole component count. The minimum order quantity is a lower bound: `purchased = max(required, MOQ)`. It is **not** interpreted as an order multiple. Extra components remain modeled inventory rather than being silently treated as consumed manufacturing cost.

The implemented production convention is:

```text
BOM per attempt = sum(quantity per assembly × unit component cost)
Labor per attempt = (assembly minutes + test minutes) / 60 × hourly labor rate
Production contingency per attempt = (BOM per attempt + labor per attempt) × contingency fraction
Production cost = attempted assemblies × (BOM + labor + contingency per attempt)
Unit production cost = production cost / saleable units
Contribution per saleable unit = selling price × (1 - channel fee fraction)
                                - shipping per unit - unit production cost
Fixed cost = NRE + tooling
Batch result = saleable units × contribution per unit - fixed cost
```

Unit production cost allocates the batch's production cost across its saleable units. Thus the yield assumption increases cost per good unit when attempts are scrapped. Shipping and percentage channel fees reduce contribution separately. Any contingency is a user-entered cost allowance, not a statistically calibrated risk estimate.

Upfront cash includes purchased components, labor for the attempted batch, the production contingency and fixed cost. It excludes channel fees and shipping, which this convention treats as costs incurred on sale. It is not a full cash-flow schedule. Procurement cash minus consumed component cost is the modeled excess inventory value; where a BOM quantity is fractional, this also includes the rounding reserve from buying whole components. The displayed count of excess components is purchased quantity minus rounded required quantity.

The model rejects aggregate financial totals above CAD 1 trillion as a practical scale limit. This keeps supported scenarios within a range with useful cent-level floating-point resolution; it is not an accounting-grade decimal ledger. Near-integer quantity results receive an epsilon-scale normalization before required quantities are rounded upward or good/sold units downward, so binary representation of a decimal such as `100 × 0.07` does not spuriously require an eighth component. This normalization does not round genuinely fractional component requirements to whole units.

Break-even quantity uses fixed cost divided by positive contribution per saleable unit, rounded upward. This is the single-product fixed-cost/contribution formula also presented by the U.S. Small Business Administration. [5] CircuitLedger applies it to the entered project fixed costs, rather than adopting the SBA calculator's monthly planning convention. If contribution is zero or negative, there is no finite positive-contribution break-even result under this model. If the entered batch produces no whole saleable units, unit economics are undefined and break-even is unavailable. The result does not predict the time needed to make those sales.

The profit curve's horizontal axis is **saleable units**, not attempted assemblies. It holds the currently calculated contribution per saleable unit constant. Batch-specific rounding, capacity, quantity discounts and changes in yield can make other batch sizes differ from this simple estimate. Use a new production scenario to recompute those effects for another attempted batch size.

Sensitivity charts deliberately change one entered assumption at a time. Their low and high cases are deterministic alternatives, not a probability interval. They do not establish a likely outcome.

### Sell-through stress cases

The `salesStress` output holds the attempted production batch and its full production/fixed costs constant, then considers selling 25%, 50%, 75% or 100% of the planned good units. The number sold is rounded down to a whole unit. Revenue, shipping and channel fees depend on the number sold; the full attempted batch's production and fixed costs remain charged.

The resulting `batchResult` answers a cost-recovery question: how much of this modeled batch expenditure has selling that fraction covered? It is not accounting net profit. In particular, unsold finished goods are reported as a count but are not carried as an accounting asset or credited against the batch result. Procurement surplus from MOQ is a separate raw-material inventory concept. No probability is attached to any sell-through percentage.

### Economic exclusions

The base model has no separate tax treatment, financing costs, depreciation, recurring salary/rent overhead, product returns, warranty reserve, certification expense, inventory holding cost, distributor payment delays or foreign-exchange movement. Include an appropriate estimate in a supported cost input when suitable, or extend the model explicitly. Do not describe the displayed batch result as audited net profit.

## 5. Data and reproducibility

Project data stays in the current browser's local storage unless the user exports or shares it. Local storage is not an account-backed database: browser clearing, private mode or a different browser can remove or hide projects. Exported JSON is the portable project record. Exported CSV is intended for spreadsheet review. The site does not fetch live supplier stock, prices, exchange rates or market demand.

### Costed BOM CSV import

The implemented CSV importer accepts a header and up to 200 component rows. Required fields are `name`, `quantity` per attempted assembly, and `unitCost` in CAD. Optional fields are `category`, `moq`, `leadDays` and `note`; common header synonyms such as `part`, `qty` and `unit price` are recognized. The downloadable template gives the canonical layout.

Quoted fields can contain commas, quotation marks and line breaks. Blank required costs, malformed rows, duplicate recognized columns, invalid numeric values and exceeded input limits are rejected. Numeric cells must not include currency symbols or thousands separators. An omitted MOQ defaults to 1 and omitted lead days to 0; those are import defaults, not verified supplier terms. Unknown columns do not become calculation inputs. A source or provenance column can be mapped into the note field.

The importer reads text and never evaluates spreadsheet formulas. Text beginning with a spreadsheet formula prefix is neutralized when exported to CSV. Names and notes remain user-supplied descriptions, not verified vendor information. The complete imported project is also validated before it is accepted into application state.

Reference C++ calculations are a separate verification implementation. The browser uses its JavaScript calculation modules. Cross-language parity helps detect implementation disagreement; it is not independent physical validation, and shared assumptions can still be wrong. See the executed tests and current validation report for the checks actually completed.

## 6. Sources

The engineering sources below are primary manufacturer publications; the business reference is from the U.S. Small Business Administration. They support the stated background and limitations, not a claim that these organizations endorse or validate CircuitLedger.

1. Analog Devices, [Analysis of ADC System Distortion Caused by Source Resistance](https://www.analog.com/en/resources/technical-articles/analysis-of-adc-system-distortion-caused-by-source-resistance.html), 25 March 2003. Source impedance, static loading, acquisition and distortion considerations.
2. Microchip, [AN2538, section 1.8: Analog Input Circuitry](https://onlinedocs.microchip.com/oxy/GUID-F670183D-C025-46C7-B7F5-9BAD389BF43F-en-US-3/GUID-085B188C-E869-4105-8411-EB13F0E66D65.html). Example device-family input-impedance guidance; use the actual device data sheet.
3. Analog Devices, [How to Model Statistical Tolerance Analysis for Complex Circuits Using LTspice](https://www.analog.com/en/resources/technical-articles/how-to-model-statistical-tolerance-analysis.html), 1 August 2021. Worst-case and distribution-based tolerance analysis.
4. Texas Instruments, [SBAA531, section 2.1: Sample and Hold](https://www.ti.com/document-viewer/lit/html/SBAA531/GUID-C628EB31-82F2-49EE-9BCE-BC451204DC7F), November 2021. SAR acquisition and settling model.
5. U.S. Small Business Administration, [Break-even point calculator](https://www.sba.gov/counseling/plan-your-business/break-even-point-calculator/). Single-product break-even formula: fixed cost divided by selling price less variable unit cost. CircuitLedger uses its own explicitly defined project-cost period and exclusions.

Sources reviewed 9 December 2026. The equations above define this application's ideal model and should be read alongside the source code and tests.
