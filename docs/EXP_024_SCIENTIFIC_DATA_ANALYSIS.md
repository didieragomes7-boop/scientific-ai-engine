# EXP 024 — Scientific Data Analysis

Scientific AI Engine
Development version: 0.3.0

[Version française](EXP_024_SCIENTIFIC_DATA_ANALYSIS_FR.md)

## Objective

Introduce a permanent scientific data analysis module
within the existing multidisciplinary architecture.

Provide independently validated descriptive statistics
and ordinary least-squares regression.

Preserve existing mathematical and quantum capabilities.

## EXP 024-A — Descriptive Statistics

New registered module:

    data_analysis

New scientific task:

    descriptive_statistics

Backend: NumPy.

The instrument computes ten statistical characteristics:

- Sample count.
- Minimum.
- Maximum.
- Arithmetic mean.
- Median.
- Population variance.
- Sample variance.
- Population standard deviation.
- Sample standard deviation.
- Estimated standard error of the mean.

Population statistics use ddof=0.
Sample statistics use ddof=1.

The variance calculation uses translated coordinates
to reduce numerical precision loss for large offsets.

Independent validation uses rational arithmetic
with Python Fraction, followed by numerical comparisons.

Input constraints:

- Between 2 and 1024 observations.
- Finite real numbers.
- Maximum absolute value: 1e9.
- Minimum nonzero absolute value: 1e-12.
- CPU execution.
- Double precision.

Example:

    python main.py descriptive_statistics --inputs \
      '{"values":[98,99,100,101,102]}'

Observed results:

| Statistic | Value |
|---|---:|
| Mean | 100 |
| Median | 100 |
| Population variance | 2 |
| Sample variance | 2.5 |
| Sample standard deviation | 1.5811388300841898 |
| Standard error of mean | 0.7071067811865476 |

The standard error estimate assumes independent,
identically distributed observations.

It is not a complete measurement uncertainty estimate.

New permanent software tests: 12.
Total permanent software tests: 251.

## EXP 024-B — Linear Regression

New scientific task:

    linear_regression

Backend:

    scipy.stats.linregress

The instrument implements ordinary least-squares
linear regression with an intercept.

The calculation uses translated predictor and response
coordinates to improve numerical stability.

Reported metrics:

- Observation count.
- Slope.
- Intercept.
- Coefficient of determination R squared.
- Residual vector.
- Residual sum of squares.
- Root mean squared error.
- Residual standard error.

Independent validation reconstructs the least-squares
solution using Python Fraction arithmetic.

Input constraints:

- Between 3 and 1024 paired observations.
- Equal predictor and response lengths.
- Nonconstant predictor values.
- Nonconstant response values.
- Finite bounded real numbers.
- CPU execution and double precision.

Example:

    python main.py linear_regression --inputs \
      '{"x":[0,1,2,3,4],"y":[1,3,4,7,10]}'

Observed model:

    y = 2.2*x + 0.6

Observed metrics:

| Metric | Value |
|---|---:|
| R squared | 0.968 |
| Residual sum of squares | 1.6 |
| RMSE | 0.565685424949238 |
| Residual standard error | 0.7302967433402214 |

R squared describes the fitted sample.

It does not establish predictive generalization
or physical validity.

New permanent software tests: 12.
Total permanent software tests: 263.

## EXP 024-C — Scientific Data Validation

Operational validation uses synthetic datasets.

Six descriptive statistical cases:

- Synthetic optical measurements.
- Calibration response.
- Constant series.
- Small-scale observations.
- Large-offset observations.
- Maximum sample count of 1024.

Six regression cases:

- Synthetic calibration.
- Negative slope.
- Zero slope.
- Small-scale observations.
- Large-offset observations.
- Maximum sample count of 1024.

The cross-instrument consistency check reconstructs
R squared from the descriptive sample variance and
the regression residual sum of squares.

Observed results:

    Total sum of squares = 50.0
    Residual sum of squares = 1.6
    R squared = 1 - 1.6 / 50 = 0.968

The least-squares normal equations are also verified
within the specified numerical tolerance.

## Operational results

| Category | Result |
|---|---:|
| Descriptive statistics | 6/6 |
| Linear regression | 6/6 |
| Cross-instrument consistency | PASS |
| Expected input rejections | 4/4 |
| GHZ 26-qubit regression | PASS |
| Temporary SQLite records | 17 |
| System fingerprint verification | PASS |
| Previous experimental evidence | PASS |

The quantum regression used the GPU with 4096 shots.

Data analysis did not instantiate a quantum simulator.

Actual persisted result payloads were checked.

Scientific history retained its read-only behavior.

Unsupported data analysis planning was rejected.

## Software validation

| Phase | Added tests | Total |
|---|---:|---:|
| EXP 023 baseline | - | 239 |
| EXP 024-A | 12 | 251 |
| EXP 024-B | 12 | 263 |
| EXP 024-C | 0 | 263 |

New permanent tests: 24.
Total permanent tests: 263/263.

## Registered capabilities

| Module | Tasks |
|---|---:|
| Quantum | 4 |
| Mathematics | 7 |
| Data analysis | 2 |
| Infrastructure | 1 |
| Memory | 1 |

Total modules: 5.
Total registered tasks: 15.

No additional external dependencies were introduced.

## Experimental evidence

    results/exp_024_operational_validation.json

SHA-256:

    0d713a734bde5ea72595604439101fd3caf25b02e768069c265b40f6657f3be3

## Reproduction

    python main.py --list-modules

    python -m unittest discover -s tests -v

    python -m benchmarks.exp_024_operational_validation

The operational script refuses to overwrite an existing
report. Use a separate working copy without that report.

## Limitations

The operational datasets are synthetic.

No industrial measurement dataset has been qualified.

Regression is limited to ordinary least squares
with one predictor and an intercept.

Weighted regression, confidence intervals,
outlier detection and full uncertainty propagation
are not implemented.

The standard error estimate does not account for
systematic instrumental uncertainty.

The module does not provide automatic model selection,
held-out predictive evaluation or autonomous learning.

Validation uses finite numerical tolerances.

Input magnitudes and sample counts are bounded
by provisional engineering constraints.

Data analysis planning is not implemented.

## Conclusion

EXP 024 introduces independently validated
scientific data analysis into Scientific AI Engine.

The engine now combines quantum simulation,
numerical mathematics, exact symbolic mathematics
and statistical data modelling.
