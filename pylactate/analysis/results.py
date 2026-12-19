from dataclasses import dataclass
from typing import Any

import numpy as np

from pylactate.analysis.context import AnalysisContext
from pylactate.model.enums import ThresholdType


@dataclass(slots=True)
class ThresholdResult:

    method_name: str

    threshold_type: ThresholdType

    load: float

    load_unit: str

    lactate: float

    heart_rate: float | None

    load_std: float | None = None
    load_ci_lower: float | None = None
    load_ci_upper: float | None = None

    lactate_std: float | None = None
    lactate_ci_lower: float | None = None
    lactate_ci_upper: float | None = None

    heart_rate_std: float | None = None
    heart_rate_ci_lower: float | None = None
    heart_rate_ci_upper: float | None = None

    simulated_loads: list[float] | None = None
    simulated_lactates: list[float] | None = None
    simulated_heart_rates: list[float] | None = None

    @property
    def pace(self) -> float | None:

        if self.load_unit != "km/h":
            return None

        return 60 / self.load

    @property
    def pace_string(self) -> str | None:

        if self.load_unit != "km/h":
            return None

        pace = 60 / self.load

        minutes = int(pace)

        seconds = round(
            (pace - minutes) * 60
        )

        if seconds == 60:
            minutes += 1
            seconds = 0

        return (
            f"{minutes}:{seconds:02d}"
        )

    @property
    def load_string(self) -> str:

        if self.load_unit == "km/h":
            return (
                f"{self.load:.2f} km/h "
                f"({self.pace_string} min/km)"
            )

        return f"{self.load:.1f} W"

    @property
    def load_label(self) -> str:

        if self.load_unit == "km/h":
            return (
                "Geschwindigkeit [km/h]"
            )

        return "Leistung [W]"


@dataclass(slots=True)
class FitResult:
    """
    Ergebnis einer Fitstrategie.
    """

    strategy_name: str

    x_dense: np.ndarray

    y_dense: np.ndarray

    fitted_model: Any

    r_squared: float

    rmse: float

    confidence_score: float

    lower_band: np.ndarray | None = None

    upper_band: np.ndarray | None = None

    simulation_results: list["FitResult"] | None = None

    simulation_samples: list["MonteCarloSample"] | None = None


@dataclass(slots=True)
class FitAnalysis:
    """
    Ein Fit und dessen
    Schwellenergebnisse.
    """

    fit_result: FitResult

    thresholds: dict[
        ThresholdType,
        list[ThresholdResult],
    ]


@dataclass(slots=True)
class TestAnalysis:
    """
    Analyse eines Tests
    über mehrere Fitstrategien.
    """

    fit_analyses: list[FitAnalysis]

    selected_fit: FitAnalysis

    load_unit: str

    @property
    def load_label(self) -> str:

        if self.load_unit == "km/h":
            return "Geschwindigkeit [km/h]"

        return "Leistung [W]"


@dataclass(slots=True)
class ThresholdComparisonResult:
    reference: ThresholdResult
    comparison: ThresholdResult

    delta_load: float
    delta_lactate: float

    delta_heart_rate: float | None = None

    delta_load_std: float | None = None

    delta_load_ci_lower: float | None = None
    delta_load_ci_upper: float | None = None

    overlap_coefficient: float | None = None

    simulated_delta_loads: list[float] | None = None


@dataclass(slots=True)
class ComparisonResult:

    lt1: ThresholdComparisonResult
    lt2: ThresholdComparisonResult


@dataclass(slots=True)
class MonteCarloSample:

    context: AnalysisContext
    fit_result: FitResult
