# PyLactate

PyLactate is a Python framework for lactate step-test analysis, curve fitting, lactate threshold estimation (LT1 and LT2), uncertainty analysis, and comparison of two tests.

The project emphasizes scientific transparency, reproducibility, and extensibility. Imported raw measurements are represented by immutable records; analysis-specific classifications, exclusions, and load corrections are held separately in an analysis session.

## Author

Stefan Meisenbacher

## Current features

### Import, validation, and review

- Semicolon-separated CSV import with a defined 11-column schema (`CsvImporter`).
- Immutable `MeasurementRecord` and `LactateTest` data containers.
- Validation for duplicate measurement IDs, negative loads/lactate values, unusually low/high heart rates, repeated or decreasing loads, and insufficient load variation.
- Session-level review via `AnalysisSession` and `MeasurementReview` without modifying imported records.
- Manual load assignment by list or start/step, load-unit overrides, measurement classification (`preload`, `load`, `afterload`, `false`), comments, and fit inclusion/exclusion.
- Fit selection restricted to measurements classified as `LOAD` and marked `included_in_fit`.

### Curve fitting

The following strategies are implemented in `pylactate.fitting`:

| Strategy | Class |
| --- | --- |
| Polynomial (configurable degree) | `PolynomialFit` |
| Weighted polynomial | `WeightedPolynomialFit` |
| Cubic spline | `CubicSplineFit` |
| Weighted spline | `WeightedSplineFit` |
| PCHIP interpolation | `PchipFit` |
| Exponential, with configurable offset | `ExponentialFit` |
| Four-parameter logistic | `LogisticFit` |
| Gompertz | `GompertzFit` |
| Weighted Gompertz | `WeightedGompertzFit` |
| Multi-model mean curve | `EnsembleFit` |
| Monte Carlo wrapper around another fit | `MonteCarloFit` |

Fit results include a dense fitted curve, R², RMSE, and a fit confidence score. Ensemble and Monte Carlo wrappers can provide lower/upper curve bands. The default ensemble combines logistic, degree-2 and degree-3 polynomial, and PCHIP fits. The default analyzer fit is `MonteCarloFit(fit_method=EnsembleFit())`.

Available measurement-error models include constant, relative, mixed, and Lactate Scout Sport-based sigma functions. `MonteCarloFit` defaults to 1,000 simulations and perturbs lactate measurements before refitting; simulations are stochastic without a configurable seed in the current wrapper.

### Threshold estimation

**LT1 methods** (`pylactate.thresholds.lt1`):

- `Baseline05Method`: baseline + 0.5 mmol/L
- `Baseline10Method`: baseline + 1.0 mmol/L
- `Fixed2Method`: fixed 2.0 mmol/L crossing
- `LogLogMethod`: segmented log-log regression (Beaver approach)
- `MinimumLactateEquivalentMethod`: minimum lactate/load ratio
- `FirstStepRise05Method`: first discrete step rising by at least 0.5 mmol/L; exploratory, **not** treated as a validated individual LT1
- `ConsensusLT1Method`: median of constituent LT1 loads; defaults to `Baseline05Method` and `LogLogMethod`

**LT2 methods** (`pylactate.thresholds.lt2`):

- `Fixed4Method`: fixed 4.0 mmol/L crossing
- `DmaxMethod`: maximum distance from the endpoint chord
- `ModifiedDmaxMethod`: Dmax variant using an LT1-based starting point
- `DickhuthMethod`: LT1-derived lactate value + 1.5 mmol/L
- `ConsensusLT2Method`: median of constituent LT2 loads; defaults to Fixed4, Dmax, Dickhuth, and Modified Dmax

Consensus methods use the **median load** of their configured methods and interpolate the corresponding lactate on the fitted curve. They do not currently select methods automatically or optimize confidence-interval width. The analyzer's default LT1/LT2 method lists are the individual methods, **not** the consensus methods; explicitly pass consensus instances to use them.

For Monte Carlo fits, threshold results can include simulated loads/lactate/heart rates, standard deviations, and empirical 2.5th/97.5th percentile intervals. Threshold definitions can disagree substantially; confidence intervals quantify modelled measurement uncertainty, not clinical validity.

### Visualization and comparison

- `Analyzer.run()` calculates fits and thresholds; `Analyzer.plot()` visualizes each fit analysis.
- `TestPlotter` shows included/excluded measurements, fitted curve, uncertainty band, heart-rate series, and LT1/LT2 markers.
- For speed tests (`km/h`), plots can show pace (`min/km`); when exactly one LT1 and one LT2 are present and prerequisites are met, derived heart-rate and load/pace training zones are displayed.
- `TestComparison` compares **exactly two** analyses with matching load units, using configurable threshold-method classes (consensus by default).
- Comparison output includes threshold differences in load, lactate, and heart rate; where simulation data exists, it estimates delta distributions, percentile intervals, and an overlap coefficient (OVL).
- `TestComparison.print()` produces a console summary; `TestComparison.plot()` displays threshold and delta distributions.

## Test Comparison

PyLactate supports the comparison of two lactate step tests
to evaluate changes in physiological thresholds and performance.

The comparison includes:
- Lactate curves with Monte Carlo confidence intervals
- LT1 and LT2 threshold estimates
- Heart rate and training zones
- Threshold probability distributions
- Distribution of threshold changes between tests

### Reference Test

![Reference Test](docs/images/comparison_reference.png)

### Comparison Test

![Comparison Test](docs/images/comparison_test.png)

### Statistical Comparison

![Threshold Comparison](docs/images/comparison_distributions.png)

Monte Carlo analysis allows threshold uncertainty to be
considered when evaluating changes between two tests.

The comparison visualizes both the estimated threshold
differences and their probability distributions.

## Architecture

```text
CSV -> CsvImporter -> LactateTest (immutable MeasurementRecord values)
                           |
                      TestValidator
                           |
                     AnalysisSession
                    (MeasurementReview)
                           |
                     AnalysisContext
                           |
                         Analyzer
                           |
              +------------+-------------+
              |                          |
         FitStrategy                LT1 / LT2 methods
         (optionally                   |
      Ensemble/Monte Carlo)        ThresholdResult
              |                          |
           FitResult --------------------+
              |
           FitAnalysis -> TestAnalysis -> TestPlotter
                                  |
                         TestComparison (two tests)
```

## Project structure

```text
pylactate/
├── analysis/       # Context, analyzer, selector, results, comparison
├── fitting/
│   ├── methods/    # Individual fit strategies
│   ├── models/     # Mathematical model functions
│   ├── sigma/      # Measurement uncertainty models
│   └── wrapper/    # Ensemble and Monte Carlo fits
├── importers/      # CSV import
├── model/          # Immutable raw records and editable sessions
├── plotting/       # Single-test plotting
├── thresholds/
│   ├── lt1/        # LT1 and consensus methods
│   └── lt2/        # LT2 and consensus methods
└── validation/     # Data validation and issues
tests/               # Basic import smoke test in supplied export
```

## Installation

Clone the repository and create a virtual environment (Python 3.10+ syntax is used):

```bash
git clone https://github.com/SMEISEN/PyLactate.git
cd PyLactate
python -m venv .venv
```

Activate it in **Windows PowerShell**:

```powershell
.\.venv\Scripts\Activate.ps1
```

Or on **Linux/macOS**:

```bash
source .venv/bin/activate
```

Install the repository's declared dependencies:

```bash
python -m pip install -r requirements.txt
```

The supplied source export does not include `requirements.txt` or `pyproject.toml`, so dependency versions and package-install commands have not been independently verified. Source imports include NumPy, SciPy, pandas, and Matplotlib.

## Python workflow

The following illustrates the current public class interfaces. Replace the CSV path with a file in the expected format.

```python
from pylactate.importers import CsvImporter
from pylactate.validation import TestValidator
from pylactate.model import AnalysisSession
from pylactate.analysis import AnalysisContext
from pylactate.analysis.analyzer import Analyzer
from pylactate.fitting import EnsembleFit, MonteCarloFit
from pylactate.thresholds.lt1 import ConsensusLT1Method
from pylactate.thresholds.lt2 import ConsensusLT2Method

test = CsvImporter().load("data/test.csv")
issues = TestValidator().validate(test)
for issue in issues:
    print(issue.severity, issue.message)

session = AnalysisSession.from_test(test)
# Optional: session.exclude_from_fit("measurement-id")
# Optional: session.set_load_unit("km/h")
context = AnalysisContext(session=session)

analyzer = Analyzer(
    context=context,
    fit_methods=[MonteCarloFit(fit_method=EnsembleFit())],
    lt1_methods=[ConsensusLT1Method()],
    lt2_methods=[ConsensusLT2Method()],
)
analysis = analyzer.run()
analyzer.plot()
```

**Note:** Some algorithms require enough distinct, positive, finite load/lactate observations and may raise `ValueError` when thresholds cannot be determined. The ensemble expects compatible fit grids and does not silently skip a failing constituent fit. Review validation issues and the data before running an analysis.

To compare two completed analyses:

```python
from pylactate.analysis.test_comparison import TestComparison

comparison = TestComparison(analyses=[analysis_1, analysis_2])
result = comparison.compare()
comparison.print()
comparison.plot()
```

Both analyses must contain the selected threshold methods and use the same load unit. The comparison's Monte Carlo delta resampling uses 10,000 draws with a fixed seed of 42.

## Development

```bash
pytest
ruff check .
mypy .
```

These are development commands, not a statement that all checks pass. The supplied Python export contains a basic import smoke test; comprehensive automated test coverage has not been established.

## Limitations and roadmap

- No automatic scientific validation of selected LT1/LT2 methods or consensus constituents.
- No automatic optimization of consensus membership against confidence-interval width or LT1/LT2 ordering.
- No dedicated PNG/PDF export API was identified in the supplied Python source; Matplotlib plots can be saved separately by the caller.
- No notebook was included in the supplied Python-only export, so a specific example notebook path cannot be confirmed.
- Reproducibility of Monte Carlo fits requires further control of the random generator.

## License

MIT License. See [`LICENSE`](LICENSE).

---

*Documentation basis: the supplied `repository_export.txt` containing the package and test Python files. Non-Python repository files and runtime behavior were not fully audited.*
