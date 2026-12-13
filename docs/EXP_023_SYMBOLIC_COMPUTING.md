# EXP 023 — Symbolic Mathematical Computing

Scientific AI Engine
Development version: 0.3.0

[Version française](EXP_023_SYMBOLIC_COMPUTING_FR.md)

## Objective

Integrate exact symbolic and algebraic computations
within the existing mathematical computing module.

Preserve numerical and quantum computing capabilities
while introducing independent exact validation.

## Scientific instruments

New pinned dependencies:

- SymPy 1.14.0.
- mpmath 1.3.0.

The mathematical module now combines NumPy, SciPy
and SymPy.

Symbolic computations execute on the CPU.

## EXP 023-A — Exact Polynomial Computing

Two symbolic operations were introduced:

- symbolic_differentiate
- symbolic_integrate

Input coefficients are supplied in ascending degree order.

Supported inputs:

- Integer coefficients.
- Maximum input polynomial degree: 16.
- Maximum absolute input coefficient: 1000000.

Polynomial computations use the rational domain QQ.

Results encode exact rational coefficients as:

    [numerator, denominator]

Independent validation uses Python Fraction arithmetic.

Example:

    python main.py symbolic_differentiate --inputs \
      '{"coefficients":[1,5,2,3]}'

Expected result:

    9*x**2 + 4*x + 5

Example:

    python main.py symbolic_integrate --inputs \
      '{"coefficients":[0,0,1]}'

Expected result:

    x**3/3

The integration constant is fixed to zero.

New permanent tests: 10.
Total permanent tests: 225.

## EXP 023-B — Exact Algebraic Computing

Two additional operations were introduced:

- symbolic_simplify
- symbolic_solve

### Polynomial simplification

The simplification instrument collects terms with
identical powers.

Each input term is represented by:

    [coefficient, power]

Maximum input terms: 64.
Maximum polynomial degree: 16.

Example:

    python main.py symbolic_simplify --inputs \
      '{"terms":[[3,2],[2,1],[-1,2],[4,1]]}'

Expected result:

    2*x**2 + 6*x

Independent validation uses exact term collection.

### Exact equation solving

The solver supports real polynomial equations
of degree zero, one or two.

Supported solution representations:

- Rational roots.
- Quadratic irrational roots.
- Repeated roots with multiplicity.
- Empty real solution sets.
- All-real solution sets.

Quadratic irrational roots are encoded as:

    r + s*sqrt(d)

where r and s are exact rational values and d
is a non-negative integer.

Example:

    python main.py symbolic_solve --inputs \
      '{"coefficients":[-2,0,1]}'

Expected roots:

    -sqrt(2)
    sqrt(2)

Independent validation uses the exact quadratic formula,
including discriminant and solution multiplicity checks.

New permanent tests: 14.
Total permanent tests: 239.

## EXP 023-C — Cross-Scientific Validation

The operational protocol validates symbolic computation
and compares exact polynomial integrals with SciPy
numerical integration.

Exact definite integrals are obtained by evaluating
symbolic primitives at the integration boundaries.

The operational protocol independently verifies
algebraic roots through exact substitution using
rational and radical residual components.

## Operational results

| Category | Result |
|---|---:|
| Exact symbolic computations | 10/10 |
| Symbolic/numerical comparisons | 2/2 |
| Expected input rejections | 3/3 |
| GHZ 26-qubit regression | PASS |
| Temporary history records | 16 |
| System fingerprint verification | PASS |
| Previous evidence integrity | PASS |

The quantum regression used the GPU with 4096 shots.

Mathematical computations did not instantiate a
quantum simulator.

Scientific history retained its read-only behavior.

## Software validation

| Phase | Added tests | Total |
|---|---:|---:|
| EXP 022 baseline | - | 215 |
| EXP 023-A | 10 | 225 |
| EXP 023-B | 14 | 239 |
| EXP 023-C | 0 | 239 |

New permanent tests: 24.

Total permanent tests: 239/239.

## Permanent capabilities

| Module | Registered tasks |
|---|---:|
| Quantum | 4 |
| Mathematics | 7 |
| Infrastructure | 1 |
| Memory | 1 |

Total modules: 4.
Total tasks: 13.

## Experimental evidence

    results/exp_023_operational_validation.json

SHA-256:

    97201c0c1affeeecd018b5f5e52ee47e9d69670a1a2409231aec8ec2b7d25f85

## Reproduction

    python main.py --list-modules

    python -m unittest discover -s tests -v

    python -m benchmarks.exp_023_operational_validation

The operational script refuses to overwrite its report.

Use a separate working copy without the existing report
to reproduce the experiment.

## Limitations

Symbolic input uses bounded structured JSON parameters.

Arbitrary symbolic expression strings are not evaluated.

The current scope is limited to univariate polynomials
with bounded integer input coefficients.

Polynomial simplification is limited to term collection.

Equation solving is limited to real linear and quadratic
equations, including constant equations.

Complex roots, general transcendental expressions,
multivariate systems and symbolic planning are not
implemented.

Exact validation checks structured mathematical results,
not arbitrary display strings.

Symbolic/numerical comparisons are orchestrated by
the experimental protocol, not autonomous intelligence.

Numerical validation retains finite tolerances.

No industrial or cross-platform qualification is claimed.

## Conclusion

EXP 023 establishes exact symbolic computing
within the multidisciplinary scientific architecture.

The engine now supports validated numerical,
symbolic and quantum computational operations.
