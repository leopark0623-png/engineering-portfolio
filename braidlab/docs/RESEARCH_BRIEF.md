# BraidLab: a concrete software contribution for composite experiments

Version 1.1.0.

## What has been built

BraidLab is an auditable CSV-analysis prototype with a browser interface and batch command line. It calculates specimen tensile properties, effective thermal expansion and observed creep rates, then compares independent specimen estimates. Version 1.1 adds generic export-table inspection, affine calibration fitting, declared measurement uncertainty and matched-angle property retention. It includes synthetic fixtures, reproducible settings and numerical checks. Its shared analysis core makes a plotted browser result reproducible in a scriptable batch run.

Laboratory validation using actual raw data and an approved reference workflow remains outstanding.

## Research connection

The following primary publications establish concrete opportunities for data-processing support:

1. Gye, Fald, Carey and Ead, *Preliminary analysis of the effects of thermal cycling on the mechanical properties of Kevlar/Epoxy tubular braided composites for use in satellite components* (2026). [DOI: 10.1177/00219983261447588](https://doi.org/10.1177/00219983261447588). The paper compares braid-angle and thermal-cycle conditions using tensile properties. BraidLab's first contribution is a transparent specimen-level processing and comparison workflow. It does not reproduce the paper's measurements.
2. Gye, Fald, Sieben, Carey and Ead, *Preliminary visual characterization of the effects of thermal cycling on the surface structure of Kevlar/Epoxy tubular braided composites using scanning electron microscopy* (2026). [DOI: 10.1177/00219983261480359](https://doi.org/10.1177/00219983261480359). The publication links thermal exposure with visual damage. BraidLab supplies a numerical property workflow; it does not identify cracks or perform SEM image analysis.
3. Arce-Borkent, Fald, Carey and Ead, *Braided reinforcements in orbiting bodies* (2026). [DOI: 10.1177/00219983261484292](https://doi.org/10.1177/00219983261484292). This study examines tensile changes after space-relevant optical exposure. The same specimen-metadata and group comparison concepts can organize optical-exposure experiments, provided exposure labels and experimental settings are supplied correctly.
4. Ead, Sieben, Ayranci and Carey, *Influence of Displacement Rate on Modulus and Strength of 2D Kevlar Tubular Braided Composites*, CANCOM 2024. [Full paper](https://www.cacsma.ca/wp-content/uploads/2024/10/CANCOM_2024_paper_77.pdf). Explicit fit windows and per-specimen records help audit variation introduced by testing and processing choices. BraidLab cannot remove physical test-rate effects.
5. Ead, Ayranci and Carey, *An Experimental Study of the Creep Behavior of Braided Composites*, SAMPE 2019. [Full paper](https://digitallibrarynasampe.org/data/pdfs/s2019_pdfs/TP19--1408.pdf). BraidLab implements observed strain histories and finite-window rates only. It deliberately does not extrapolate a rupture life from short tests.

## Why this fits electrical engineering

The useful EE work is in measurement and reproducibility: strain-source conversion, load-cell engineering units, temperature-channel interpretation, sensor calibration metadata, sampling checks and data pipelines. A next hardware step could connect a calibrated load/temperature acquisition system to these CSV contracts. That would require the laboratory's instrument interfaces and safety procedures; no live hardware control is implemented here.

## Reviewable first laboratory pilot

Choose a small previously processed, nonconfidential dataset and a trusted reference result. Record actual tube material cross-section, gauge length, local strain source, machine calibration, conditioning and sampling procedure. Map instrument columns explicitly and enter the laboratory's fit interval. Compare the calculated stress/strain curve, modulus, UTS and fit point count against the reference worksheet, specimen by specimen. Inspect every rejected row and warning. Repeat with a second operator to identify ambiguous settings before any new experiment relies on the tool.

Passing analytical synthetic tests establishes that selected calculations work as specified. Matching reference laboratory data would establish an additional, distinct level of evidence. Neither step alone qualifies a material for an aerospace or medical application.

The export importer recognizes generic table patterns and unit labels; it has not been certified against a vendor's instrument, a firmware release or a laboratory's current export configuration. The calibration and uncertainty features are numerical tools with declared assumptions, not a substitute for traceable standards or a complete uncertainty budget. Actual raw laboratory data and an approved reference workflow remain necessary to evaluate this workflow in a laboratory.

## Deliberate current limits

There is no hardware control, SEM damage detection, DIC image solver, fatigue-life model, automated ASTM certification or creep rupture extrapolation. The prototype does not authenticate specimen identity, calibration or material geometry. It processes supplied channels and metadata; the research team must establish their experimental validity.

## Highest-value next integration

An actual instrument export and one laboratory-approved analysis worksheet would enable precise column presets, calibration fields, consistent batch naming and a reference regression suite. A reusable instrument adapter is more useful than adding an unvalidated material-prediction model. Once these inputs are available, the current prototype gives a concrete implementation that can be reviewed and extended.
