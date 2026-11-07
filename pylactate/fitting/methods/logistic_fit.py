from __future__ import annotations

import numpy as np

from pylactate.analysis.context import AnalysisContext
from pylactate.analysis.results import FitResult
from pylactate.analysis.selector import MeasurementSelector
from pylactate.fitting.base import FitStrategy
from pylactate.fitting.models.logistic import logistic


class LogisticFit(FitStrategy):

    def __init__(
        self,
        extrapolation_factor: float = 0.2,
    ) -> None:
        super().__init__(
            extrapolation_factor=extrapolation_factor
        )

        self.name = "Logistic"

    def fit(
        self,
        context: AnalysisContext,
    ) -> FitResult:

        selector = MeasurementSelector()

        measurements = selector.get_fit_measurements(
            context.session
        )

        if len(measurements) < 4:
            raise ValueError(
                "Mindestens 4 Messpunkte für "
                "einen Logistic-Fit erforderlich."
            )

        x = np.array(
            [
                m.load
                for m in measurements
            ],
            dtype=float,
        )

        y = np.array(
            [
                m.record.lactate_value
                for m in measurements
            ],
            dtype=float,
        )

        if np.isnan(x).any():
            raise ValueError(
                "Laststufen enthalten NaN-Werte."
            )

        if np.isnan(y).any():
            raise ValueError(
                "Laktatwerte enthalten NaN-Werte."
            )

        if np.isinf(x).any():
            raise ValueError(
                "Laststufen enthalten unendliche Werte."
            )

        if np.isinf(y).any():
            raise ValueError(
                "Laktatwerte enthalten unendliche Werte."
            )

        model = logistic(
            x=x,
            y=y,
        )

        y_pred = model(
            x
        )

        residuals = (
            y - y_pred
        )

        ss_res = np.sum(
            residuals ** 2
        )

        ss_tot = np.sum(
            (
                y
                - np.mean(y)
            ) ** 2
        )

        r_squared = (
            1.0 - ss_res / ss_tot
            if ss_tot > 0
            else 1.0
        )

        rmse = float(
            np.sqrt(
                np.mean(
                    residuals ** 2
                )
            )
        )

        x_range = (
            x.max() - x.min()
        )

        x_dense = np.linspace(
            (
                x.min()
                - self.extrapolation_factor
                * x_range
            ),
            (
                x.max()
                + self.extrapolation_factor
                * x_range
            ),
            500,
        )

        y_dense = model(
            x_dense
        )

        confidence_score = max(
            0.0,
            min(
                100.0,
                r_squared * 100.0,
            ),
        )

        return FitResult(
            strategy_name=self.name,
            x_dense=x_dense,
            y_dense=y_dense,
            fitted_model=model,
            r_squared=float(
                r_squared
            ),
            rmse=rmse,
            confidence_score=confidence_score,
        )
