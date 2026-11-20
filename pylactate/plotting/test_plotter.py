from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

from pylactate.analysis.context import AnalysisContext
from pylactate.analysis.results import FitAnalysis
from pylactate.analysis.selector import MeasurementSelector
from pylactate.model.enums import ThresholdType, PointClass


class TestPlotter:

    def plot(
        self,
        context: AnalysisContext,
        analysis: FitAnalysis,
    ) -> None:

        selector = MeasurementSelector()

        measurements = (
            selector.get_all_measurements(
                context.session
            )
        )

        fit_min = float(
            analysis.fit_result.x_dense[0]
        )

        fit_max = float(
            analysis.fit_result.x_dense[-1]
        )

        preload_offset = (
            fit_max - fit_min
        ) * 0.05

        hr_x = []
        hr_y = []

        fit_x = []
        fit_y = []

        excluded_x = []
        excluded_y = []

        for measurement in measurements:

            lactate = (
                measurement.record.lactate_value
            )

            load = measurement.load

            if (
                measurement.point_class
                == PointClass.PRELOAD
            ):
                load = (
                    fit_min
                    - preload_offset
                )

            is_excluded = (
                measurement.point_class in {
                    PointClass.PRELOAD,
                    PointClass.AFTERLOAD,
                    PointClass.FALSE,
                }
            )

            if isinstance(lactate, str):

                value = lactate.lower()

                if "low" in value:
                    lactate = 0.5
                    is_excluded = True

                elif "high" in value:
                    lactate = 10.0
                    is_excluded = True

                else:
                    continue

            if is_excluded:

                excluded_x.append(load)
                excluded_y.append(float(lactate))

            else:

                fit_x.append(load)
                fit_y.append(float(lactate))

                hr_x.append(load)
                hr_y.append(
                    measurement.record.heart_rate
                )

        load_unit = (
            measurements[0].load_unit
            if measurements
            else ""
        )

        fig, ax = plt.subplots(
            figsize=(12, 7)
        )

        def speed_to_pace(
            speed: float,
        ) -> str:

            if speed <= 0:
                return ""

            total_minutes = (
                60.0 / speed
            )

            minutes = int(
                total_minutes
            )

            seconds = int(
                round(
                    (
                        total_minutes
                        - minutes
                    )
                    * 60
                )
            )

            if seconds == 60:
                minutes += 1
                seconds = 0

            return (
                f"{minutes}:{seconds:02d}"
            )

        # Messpunkte
        ax.scatter(
            fit_x,
            fit_y,
            color="tab:blue",
            s=50,
            label="Messpunkte (Fit)",
            zorder=5,
        )

        # Nicht berücksichtigt
        ax.scatter(
            excluded_x,
            excluded_y,
            color="gray",
            s=50,
            label="Preload / Low / High",
            zorder=5,
        )

        fit_result = analysis.fit_result

        # Herzfrequenz auf Laktatskala transformieren

        l0 = fit_y[0]
        l1 = fit_y[-1]

        h0 = hr_y[0]
        h1 = hr_y[-1]

        scale = (
            (l1 - l0)
            / (h1 - h0)
        )

        hr_y_scaled = [
            l0 + (hr - h0) * scale
            for hr in hr_y
        ]

        hr_ax = ax.twinx()

        hr_ax.plot(
            hr_x,
            hr_y_scaled,
            color="tab:red",
            linewidth=1.5,
            alpha=0.7,
            zorder=3,
        )

        hr_ax.scatter(
            hr_x,
            hr_y_scaled,
            color="tab:red",
            marker="x",
            s=60,
            label="Herzfrequenz",
            zorder=4,
        )

        # Fitkurve
        ax.plot(
            fit_result.x_dense,
            fit_result.y_dense,
            color="black",
            linewidth=2.5,
            label=fit_result.strategy_name,
            zorder=3,
        )

        # Monte-Carlo-Unsicherheitsband
        if (
            fit_result.lower_band is not None
            and fit_result.upper_band is not None
        ):
            ax.fill_between(
                fit_result.x_dense,
                fit_result.lower_band,
                fit_result.upper_band,
                color="tab:orange",
                alpha=0.2,
                label="95% Konfidenzband",
                zorder=2,
            )

        colors = {
            ThresholdType.LT1: "tab:green",
            ThresholdType.LT2: "tab:red",
        }

        markers = [
            "o",
            "s",
            "^",
            "D",
            "v",
            "P",
            "X",
        ]

        threshold_results = [
            result
            for results in analysis.thresholds.values()
            for result in results
        ]

        max_name_length = (
            max(
                (
                    len(r.method_name)
                    for r in threshold_results
                ),
                default=0,
            )
            + 4
        )

        show_ci_bands = (
            len(
                analysis.thresholds[
                    ThresholdType.LT1
                ]
            ) == 1
            and
            len(
                analysis.thresholds[
                    ThresholdType.LT2
                ]
            ) == 1
        )

        for threshold_type, results in (
            analysis.thresholds.items()
        ):

            color = colors.get(
                threshold_type,
                "gray",
            )

            for idx, result in enumerate(results):

                marker = markers[
                    idx % len(markers)
                ]

                if load_unit.lower() == "km/h":

                    pace = speed_to_pace(
                        result.load
                    )

                    if (
                        result.load_ci_lower is not None
                        and result.load_ci_upper is not None
                    ):
                        label = (
                            f"{result.method_name:<{max_name_length}}"
                            f"{result.load:.1f}"
                            f" ({result.load_ci_lower:.1f}"
                            f"-{result.load_ci_upper:.1f}) "
                            f"km/h [{pace}]"
                        )
                    else:
                        label = (
                            f"{result.method_name:<{max_name_length}}"
                            f"{result.load:.1f} "
                            f"km/h [{pace}]"
                        )

                else:

                    if (
                        result.load_ci_lower is not None
                        and result.load_ci_upper is not None
                    ):
                        label = (
                            f"{result.method_name:<{max_name_length}}"
                            f"{result.load:.1f}"
                            f" ({result.load_ci_lower:.1f}"
                            f"-{result.load_ci_upper:.1f}) "
                            f"{load_unit}"
                        )
                    else:
                        label = (
                            f"{result.method_name:<{max_name_length}}"
                            f"{result.load:.1f} "
                            f"{load_unit}"
                        )

                ax.scatter(
                    result.load,
                    result.lactate,
                    s=120,
                    color=color,
                    marker=marker,
                    edgecolors="black",
                    linewidth=0.7,
                    zorder=10,
                    label=label,
                )

                if (
                    show_ci_bands
                    and result.load_ci_lower is not None
                    and result.load_ci_upper is not None
                ):
                    ax.axvspan(
                        result.load_ci_lower,
                        result.load_ci_upper,
                        color=color,
                        alpha=0.08,
                        zorder=1,
                    )

                ax.axvline(
                    result.load,
                    color=color,
                    linestyle="--",
                    linewidth=1.5,
                    alpha=0.4,
                )

        ax.set_xlabel(
            f"Last [{load_unit}]"
        )

        ax.set_ylabel(
            "Laktat [mmol/L]"
        )

        ax.set_title(
            fit_result.strategy_name
        )

        ax.grid(
            True,
            alpha=0.3,
        )

        # Pace-Achse nur für km/h
        if load_unit.lower() == "km/h":

            def kmh_to_pace(
                speed,
            ):

                speed = np.asarray(
                    speed,
                    dtype=float,
                )

                result = np.divide(
                    60.0,
                    speed,
                    out=np.zeros_like(speed),
                    where=speed > 0,
                )

                return result


            def pace_to_kmh(
                pace,
            ):

                pace = np.asarray(
                    pace,
                    dtype=float,
                )

                result = np.divide(
                    60.0,
                    pace,
                    out=np.zeros_like(pace),
                    where=pace > 0,
                )

                return result

            # Echte gekoppelte Sekundärachse
            pace_ax = ax.secondary_xaxis(
                "top",
                functions=(
                    kmh_to_pace,
                    pace_to_kmh,
                ),
            )

            ticks = ax.get_xticks()

            pace_ax.set_xticks(
                [
                    kmh_to_pace(
                        tick
                    )
                    for tick in ticks
                    if tick > 0
                ]
            )

            pace_ax.set_xticklabels(
                [
                    speed_to_pace(
                        tick
                    )
                    for tick in ticks
                    if tick > 0
                ]
            )

            pace_ax.set_xlabel(
                "Pace [min/km]"
            )

            for tick in ticks:

                ax.axvline(
                    tick,
                    color="gray",
                    linestyle=":",
                    linewidth=0.8,
                    alpha=0.15,
                    zorder=0,
                )

        hr_ax.set_ylim(
            ax.get_ylim()
        )

        # Erst jetzt sind die endgültigen
        # Achsenlimits bekannt.

        lactate_ticks = ax.get_yticks()

        hr_ticks = [
            h0 + (tick - l0) * (h1 - h0) / (l1 - l0)
            for tick in lactate_ticks
        ]

        hr_ax.set_ylim(
            ax.get_ylim()
        )

        hr_ax.set_yticks(
            lactate_ticks
        )

        hr_ax.set_yticklabels(
            [
                f"{tick:.0f}"
                for tick in hr_ticks
            ]
        )

        hr_ax.set_ylabel(
            "Herzfrequenz [bpm]"
        )

        handles, labels = (
            ax.get_legend_handles_labels()
        )

        unique = dict(
            zip(labels, handles)
        )

        # Achse auf tatsächlichen Messbereich begrenzen
        x_min = float(
            fit_result.x_dense[0]
        )

        x_max = float(
            fit_result.x_dense[-1]
        )

        padding = (
            x_max - x_min
        ) * 0.05

        ax.set_xlim(
            x_min - padding,
            x_max + padding,
        )

        ax.legend(
            unique.values(),
            unique.keys(),
            loc="upper left",
            prop={
                "family": "monospace",
            },
            framealpha=0.95,
        )

        plt.tight_layout()

        plt.show()
