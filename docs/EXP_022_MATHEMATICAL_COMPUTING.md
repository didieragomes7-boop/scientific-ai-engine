# EXP 022 — Mathematical Computing Module

Scientific AI Engine
Development version: 0.3.0

[Version française](EXP_022_MATHEMATICAL_COMPUTING_FR.md)

## Objective

Integrate a permanent mathematical computing module
using the modular architecture established in EXP 021.

Introduce structured scientific inputs and independently
checked numerical computations.

## EXP 022-A — Mathematical Foundation

The scientific module registry now declares required
generic input names through TaskSpec.input_names.

The catalog schema was updated to version 2.

ScientificEngine accepts structured task_inputs.
The CLI exposes these inputs through --inputs.

The generic input contract rejects:

- Missing required parameters.
- Unexpected parameters.
- Non-JSON-compatible inputs.
- Non-finite JSON values.
- Serialized inputs exceeding 64 KiB.
- Generic inputs supplied to unsupported tasks.
- Incompatible quantum execution options.

The mathematical module uses NumPy for real matrix
multiplication in double precision.

The maximum matrix dimension is 32.

Input magnitudes are limited to 1000000.

Results are checked against an independent Python
summation implementation using math.fsum.

The validation tolerance includes the scale of the
individual products and an absolute floor.

Example:

    python main.py matrix_multiply --inputs \
      '{"a":[[1,2],[3,4]],"b":[[5,6],[7,8]]}'

Expected result:

    [[19.0,22.0],[43.0,50.0]]

New software tests: 12.
Total permanent tests: 201.

## EXP 022-B — Numerical Computing

Two additional numerical operations were integrated.

### Linear systems

Backend: scipy.linalg.solve.

Supported equation:

    A x = b

Constraints:

- Real square matrices.
- Maximum dimension: 32.
- Double precision.
- Maximum condition number: 1e8.
- Singular and excessively ill-conditioned systems rejected.

The numerical solution is checked through independently
computed equation residuals.

Example:

    python main.py linear_solve --inputs \
      '{"a":[[3,2],[1,2]],"b":[7,5]}'

Expected solution:

    [1.0,2.0]

### Polynomial integration

Backend: scipy.integrate.quad.

Polynomial coefficients are supplied in ascending
degree order, starting with the constant coefficient.

Constraints:

- Maximum polynomial degree: 8.
- Integration bounds within [-10,10].
- Lower bound strictly smaller than upper bound.
- Finite real coefficients.

Numerical quadrature uses Horner polynomial evaluation.

Results are checked against the analytical polynomial
antiderivative evaluated in floating-point arithmetic.

Example:

    python main.py polynomial_integrate --inputs \
      '{"coefficients":[0,0,1],"lower":0,"upper":3}'

Analytical result: 9.

Observed numerical result: 9.000000000000002.

Observed absolute error: 1.7763568394002505e-15.

New software tests: 10.
Total permanent tests: 211.

## EXP 022-C — Numerical Reliability

Linear residual validation was improved to remove
the unit absolute floor from its normalization scale.

This prevents incorrectly accepting zero solutions
for systems with very small nonzero coefficients.

The revised scale is the maximum of:

- Absolute target value.
- Sum of absolute individual equation products.

Zero-scale and non-finite residual cases are handled
explicitly.

Four additional reliability tests were introduced.

Total permanent tests: 215.

## Operational validation

| Category | Validated cases |
|---|---:|
| Matrix multiplication | 3/3 |
| Linear systems | 3/3 |
| Polynomial integration | 3/3 |
| Expected input rejections | 4/4 |
| GHZ 26-qubit quantum regression | 1/1 |

Additional checks:

- Mathematical execution without quantum simulator use.
- Unsupported mathematical planning rejected.
- Scientific history remains read-only.
- Temporary SQLite history records: 14.
- Previous experimental evidence unchanged.
- System fingerprint verified.
- Operational errors: 0.

The operational validation uses rational reference
calculations with Python Fraction for selected matrix
products and polynomial integrals.

These references are converted to floating-point values
for comparison with numerical outputs.

## Permanent capabilities

Four modules and nine registered tasks:

| Module | Tasks |
|---|---|
| Quantum | bell_state, superposition, ghz, rotation |
| Mathematics | matrix_multiply, linear_solve, polynomial_integrate |
| Infrastructure | resource_scan |
| Memory | history |

## Software validation

| Phase | Added tests | Total |
|---|---:|---:|
| EXP 021 baseline | - | 189 |
| EXP 022-A | 12 | 201 |
| EXP 022-B | 10 | 211 |
| EXP 022-C | 4 | 215 |

New permanent software tests: 26.
Total permanent software tests: 215.

## Experimental evidence

    results/exp_022_operational_validation.json

SHA-256:

    47a28c73731df7a0171054aad0cef496e69cd379ee7456a7c09026d28bd89b7e

## Reproduction

    python main.py --list-modules

    python -m unittest discover -s tests -v

    python -m benchmarks.exp_022_operational_validation

The validation script refuses to overwrite an existing
report. Use a separate working copy without that report.

## Limitations

The mathematical module currently supports CPU execution,
bounded real inputs and double precision only.

Numerical validation uses finite tolerances and does
not constitute a formal proof of exactness.

Small residuals do not independently guarantee small
forward solution errors.

The condition number threshold is a provisional
engineering constraint.

The current validation tolerances may accept errors
that are small relative to the input scale but significant
for a particular scientific application.

The generic input contract is not yet a universal
scientific parameter schema.

Mathematical planning is not implemented.

Complex matrices, symbolic computation, arbitrary
precision and GPU mathematical execution remain outside
the current scope.

No additional external packages were installed.

## Conclusion

EXP 022 integrates a second computational discipline
within Scientific AI Engine while preserving its
validated quantum capabilities.

The next proposed objective is symbolic mathematical
computing.
