# Reg Map Lint

Reg Map Lint checks a memory-mapped peripheral specification before firmware and RTL teams depend on it. It validates addresses, bit fields and reset values, models RW/RO/W1C writes, replays a deterministic transaction sequence and generates a C11 header.

**[Open the full engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio)** · **[Download the portfolio ZIP](https://github.com/leopark0623-png/engineering-portfolio/archive/refs/heads/main.zip)**

![Synthetic register-map verification report](generated/report.svg)

## Problem

A register table can look reasonable while containing integration defects such as two registers at the same offset, overlapping fields, a reset value that disagrees with field resets or incorrect write-one-to-clear behavior. These defects often surface only after firmware and RTL are developed against different interpretations.

The included `MOTOR_CTRL` peripheral and transaction log are **synthetic**. They demonstrate the verification method without copying a vendor data sheet, private register map or physical-device capture.

## Design choices

- **Strict input schema.** Unknown JSON keys are rejected instead of being silently ignored. Addresses and values accept integers or explicit base-prefixed strings.
- **Structural lint.** The linter checks C identifiers, word and register alignment, duplicate names and offsets, field bounds and overlap, access types, reserved reset bits and agreement between register and field reset values.
- **Bit-accurate access model.** RW fields take the written value, RO fields preserve state and W1C fields clear only the bits written as one. Unspecified bits remain unchanged.
- **Explicit failure specimen.** A separate broken specification contains alignment, address, overlap, access and reset defects. It is expected to fail and gives the checks a visible negative control.
- **Firmware artifact.** A dependency-free generator emits register addresses, resets, shifts and masks in a C11 header. A smoke program uses static assertions to verify selected addresses and masks.
- **Reproducible evidence.** The same command regenerates the header, JSON summary, CSV transaction trace and SVG report byte for byte.

## Run

Python 3.10 or newer and a C11 compiler are sufficient. No third-party packages are required.

```sh
python3 -B reg_map_lint.py examples/device.json examples/transactions.json \
  --bad-spec examples/broken_device.json --output generated
python3 -B verify.py
```

The first command regenerates the [C header](generated/registers.h), [transaction trace](generated/trace.csv), [summary](generated/summary.json) and [verification chart](generated/report.svg). The second command regenerates those artifacts, compiles the header smoke test and runs the automated test suite.

## Results

| Verification result | Outcome |
| --- | ---: |
| Valid specification | 4 registers, 8 fields, 0 lint errors |
| Broken specification | 10 errors across 8 failure codes |
| Transaction replay | 8/8 expected states matched |
| Generated header | Compiled as C11 with warnings treated as errors |
| Reproducibility | Header, JSON, CSV and SVG reproduced byte for byte |

The negative control detects duplicate offsets, misalignment, field overlap, an out-of-range field, an unsupported access type, an out-of-range field reset, a non-zero reserved reset bit and register/field reset disagreement.

## Verification

The 18 automated tests cover:

- a zero-error valid specification and a multi-defect negative control;
- the full-width 32-bit mask boundary;
- RW assignment, RO preservation and W1C clearing semantics;
- preservation of reserved bits and rejection of oversized writes;
- duplicate register names, unknown schema keys and unknown transaction registers;
- a matching transaction trace and a deliberately mismatched expectation;
- generated addresses, masks and reset macros;
- C11 compilation with `-Wall -Wextra -Werror`;
- exact summary agreement, artifact reproducibility and CLI output completeness.

The standalone ZIP is also executed after extraction so relative paths, C compilation and all tests are checked outside the working directory.

## Limits

- The model supports 8-, 16-, 32- and 64-bit register words, but the generated example header uses 32-bit `UINT32_C` constants.
- Access semantics are limited to RW, RO and W1C. Read-clear, write-only, alias registers, atomic set/clear addresses and side effects are outside scope.
- The transaction model does not simulate clocks, bus wait states, byte enables, reset sequencing, CDC behavior or an HDL implementation.
- `inject` represents a synthetic hardware-side state change; it is not a bus operation.
- The generated header is a verification artifact, not a replacement for vendor-qualified CMSIS/SVD tooling or silicon validation.
- All specifications and results are synthetic. No physical peripheral, proprietary register map or production firmware was tested.
