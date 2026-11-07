from __future__ import annotations

import numpy as np

from pylactate.analysis.context import AnalysisContext
from pylactate.analysis.results import FitResult
from pylactate.analysis.selector import MeasurementSelector
from pylactate.fitting.base import FitStrategy
from pylactate.fitting.models.exponential import exponential
from pylactate.model.enums import PointClass


class ExponentialFit(FitStrategy):

    def __init__(
        self,
        use_offset: bool = True,
        offset_from_preload: bool = False,
        offset_from_first_fit_value: bool = False,
        extrapolation_factor: float = 0.2,
    ) -> None:
        super().__init__(
            extrapolation_factor=extrapolation_factor
        )

        selected_offsets = sum([
            offset_from_preload,
            offset_from_first_fit_value,
        ])

        if selected_offsets > 1:
            raise ValueError(
                "Nur eine feste Offset-Quelle darf gewählt werden."
            )

        self.use_offset = use_offset
        self.offset_from_preload = (
            offset_from_preload
        )
        self.offset_from_first_fit_value = (
            offset_from_first_fit_value
        )

        if offset_from_preload:
            self.name = (
                "Exponential (Preload Offset)"
            )
        elif offset_from_first_fit_value:
            self.name = (
                "Exponential (First Fit Offset)"
            )
        elif use_offset:
            self.name = (
                "Exponential (Fitted Offset)"
            )
        else:
            self.name = "Exponential"

    def fit(
        self,
        context: AnalysisContext,
    ) -> FitResult:

        selector = MeasurementSelector()

        measurements = selector.get_fit_measurements(
            context.session
        )

        if len(measurements) < 3:
            raise ValueError(
                "Mindestens 3 Messpunkte für "
                "einen Exponentialfit erforderlich."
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

        fixed_offset = None

        if self.offset_from_preload:

            preloads = [
                m
                for m in context.session.measurements
                if m.point_class == PointClass.PRELOAD
            ]

            if not preloads:
                raise ValueError(
                    "Kein Preload-Messpunkt vorhanden."
                )

            fixed_offset = float(
                preloads[0].record.lactate_value
            )

        elif self.offset_from_first_fit_value:

            fixed_offset = float(
                y[0]
            )

        model = exponential(
            x=x,
            y=y,
            use_offset=self.use_offset,
            fixed_offset=fixed_offset,
        )

        y_pred = model(x)

        residuals = y - y_pred

        ss_res = np.sum(
            residuals ** 2
        )

        ss_tot = np.sum(
            (y - np.mean(y)) ** 2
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

        x_range = x.max() - x.min()

        x_dense = np.linspace(
            x.min()
            - self.extrapolation_factor * x_range,
            x.max()
            + self.extrapolation_factor * x_range,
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
