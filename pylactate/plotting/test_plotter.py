from __future__ import annotations

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import (
    ListedColormap,
    BoundaryNorm,
)
from matplotlib.cm import ScalarMappable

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

        fit_result = analysis.fit_result

        fit_min = float(
            fit_result.x_dense[0]
        )

        fit_max = float(
            fit_result.x_dense[-1]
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

                heart_rate = (
                    measurement.record.heart_rate
                )

                if heart_rate is not None:
                    try:
                        heart_rate = float(heart_rate)
                    except (TypeError, ValueError):
                        heart_rate = None

                if (
                    heart_rate is not None
                    and np.isfinite(heart_rate)
                ):
                    hr_x.append(load)
                    hr_y.append(heart_rate)

        load_unit = (
            measurements[0].load_unit
            if measurements
            else ""
        )

        load_unit_normalized = load_unit.lower()

        fig, ax = plt.subplots(
            figsize=(12, 7)
        )

        lt1_results = analysis.thresholds.get(
            ThresholdType.LT1, []
        )
        lt2_results = analysis.thresholds.get(
            ThresholdType.LT2, []
        )

        has_single_thresholds = (
            len(lt1_results) == 1
            and len(lt2_results) == 1
        )

        zone_names = (
            "REC",
            "GA1",
            "GA2",
            "SST",
            "THR+",
        )

        zone_colors = (
            "#9e9e9e",
            "#2196f3",
            "#4caf50",
            "#ffeb3b",
            "#f44336",
        )

        zone_cmap = ListedColormap(zone_colors)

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

        # Herzfrequenz direkt in bpm auf einer unabhängigen rechten Y-Achse darstellen.
        hr_ax = ax.twinx()

        if hr_x:
            hr_ax.plot(
                hr_x,
                hr_y,
                color="tab:red",
                linewidth=1.5,
                alpha=0.7,
                zorder=3,
            )

            hr_ax.scatter(
                hr_x,
                hr_y,
                color="tab:red",
                marker="x",
                s=60,
                label="Herzfrequenz",
                zorder=4,
            )

            hr_ax.set_ylabel(
                "Herzfrequenz [bpm]",
                color="tab:red",
            )

            hr_ax.tick_params(
                axis="y",
                colors="tab:red",
            )
        else:
            hr_ax.set_visible(False)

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

                label = (
                    f"{result.method_name:<{max_name_length}}"
                    f"{result.load:.1f}"
                )

                if (
                    result.load_ci_lower is not None
                    and result.load_ci_upper is not None
                ):
                    label += (
                        f" ({result.load_ci_lower:.1f}"
                        f"-{result.load_ci_upper:.1f})"
                    )

                label += f" {load_unit}"

                if load_unit_normalized  == "km/h":
                    label += (
                        f" [{speed_to_pace(result.load)}]"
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
                    has_single_thresholds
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

        # Achse auf den tatsächlichen Messbereich begrenzen.

        ax.set_xlim(
            fit_min - preload_offset,
            fit_max + preload_offset,
        )

        # Pace-Achse nur für km/h
        if load_unit_normalized == "km/h":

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

        # Die HF-Achse so ausrichten, dass die Herzfrequenzlinie
        # im sichtbaren Plot stets oberhalb der Laktat-Fitkurve liegt.
        if len(hr_x) >= 2:
            hr_points = sorted(
                zip(hr_x, hr_y),
                key=lambda point: point[0],
            )

            sorted_hr_x = np.asarray(
                [
                    point[0]
                    for point in hr_points
                ],
                dtype=float,
            )
            sorted_hr_y = np.asarray(
                [
                    point[1]
                    for point in hr_points
                ],
                dtype=float,
            )

            fit_dense_x = np.asarray(
                fit_result.x_dense,
                dtype=float,
            )
            fit_dense_y = np.asarray(
                fit_result.y_dense,
                dtype=float,
            )

            # Nur den Bereich verwenden, in dem eine tatsächliche
            # HF-Interpolation möglich ist.
            overlap_mask = (
                (fit_dense_x >= sorted_hr_x[0])
                & (fit_dense_x <= sorted_hr_x[-1])
            )

            comparison_x = fit_dense_x[
                overlap_mask
            ]
            comparison_lactate = fit_dense_y[
                overlap_mask
            ]

            if comparison_x.size:
                comparison_hr = np.interp(
                    comparison_x,
                    sorted_hr_x,
                    sorted_hr_y,
                )

                lactate_axis_min, lactate_axis_max = (
                    ax.get_ylim()
                )

                lactate_axis_range = (
                    lactate_axis_max
                    - lactate_axis_min
                )

                if lactate_axis_range > 0:
                    # Gewünschter vertikaler Abstand in Relation
                    # zur Höhe der Zeichenfläche.
                    visual_gap = 0.04

                    lactate_positions = (
                        (
                            comparison_lactate
                            - lactate_axis_min
                        )
                        / lactate_axis_range
                        + visual_gap
                    )

                    # Werte unmittelbar am oberen Rand können nicht
                    # allein durch Absenken von HF-ymin übertroffen werden.
                    valid_mask = (
                        lactate_positions < 0.98
                    )

                    if np.any(valid_mask):
                        comparison_hr = comparison_hr[
                            valid_mask
                        ]
                        lactate_positions = (
                            lactate_positions[
                                valid_mask
                            ]
                        )

                        _, current_hr_max = (
                            hr_ax.get_ylim()
                        )

                        # Für jeden Vergleichspunkt das höchste zulässige
                        # ymin bestimmen. Der kleinste Wert erfüllt alle
                        # Bedingungen gleichzeitig.
                        required_hr_mins = (
                            (
                                comparison_hr
                                - lactate_positions
                                * current_hr_max
                            )
                            / (
                                1.0
                                - lactate_positions
                            )
                        )

                        required_hr_min = float(
                            np.min(required_hr_mins)
                        )

                        current_hr_min, _ = (
                            hr_ax.get_ylim()
                        )

                        hr_ax.set_ylim(
                            min(
                                current_hr_min,
                                required_hr_min,
                            ),
                            current_hr_max,
                        )

        # Diskrete HF-Zonen neben der Herzfrequenzachse
        valid_zones = False

        if (
            has_single_thresholds
            and len(hr_x) >= 2
        ):
            lt1 = lt1_results[0]
            lt2 = lt2_results[0]

            hr_lt1 = float(
                np.interp(
                    lt1.load,
                    sorted_hr_x,
                    sorted_hr_y,
                )
            )
            hr_lt2 = float(
                np.interp(
                    lt2.load,
                    sorted_hr_x,
                    sorted_hr_y,
                )
            )

            # LT1 und LT2 bilden die physiologisch begründeten
            # Hauptgrenzen. REC/GA1 und GA2/SST sind transparente
            # Coaching-Unterteilungen innerhalb dieser Domänen.
            lt1_lt2_range = hr_lt2 - hr_lt1

            ga1_start = 0.9 * hr_lt1
            # ga1_start = 0.9 * hr_lt1 - 15.0
            sst_start = hr_lt1 + 0.50 * lt1_lt2_range

            hr_axis_min, hr_axis_max = hr_ax.get_ylim()

            bounds = [
                hr_axis_min,
                ga1_start,
                hr_lt1,
                sst_start,
                hr_lt2,
                hr_axis_max,
            ]

            # Nur zeichnen, wenn alle Grenzen streng aufsteigend sind.
            if all(
                lower < upper
                for lower, upper in zip(
                    bounds,
                    bounds[1:],
                )
            ):
                valid_zones = True

                norm = BoundaryNorm(
                    bounds,
                    zone_cmap.N,
                    clip=True,
                )

                scalar_mappable = ScalarMappable(
                    norm=norm,
                    cmap=zone_cmap,
                )
                scalar_mappable.set_array([])

                cbar = fig.colorbar(
                    scalar_mappable,
                    ax=hr_ax,
                    boundaries=bounds,
                    spacing="proportional",
                    pad=0.12,
                    fraction=0.04,
                )

                zone_centers = [
                    (lower + upper) / 2.0
                    for lower, upper in zip(
                        bounds,
                        bounds[1:],
                    )
                ]

                cbar.set_ticks(
                    zone_centers
                )
                cbar.set_ticklabels(
                    zone_names
                )

                # Bereichsnamen rechts anzeigen.
                cbar.ax.yaxis.set_ticks_position(
                    "right"
                )
                cbar.ax.yaxis.set_label_position(
                    "right"
                )

                # Herzfrequenzwerte an den Zonengrenzen links anzeigen.
                boundary_ax = cbar.ax.secondary_yaxis(
                    "left",
                    functions=(
                        lambda value: value,
                        lambda value: value,
                    ),
                )

                boundary_ax.set_yticks(
                    bounds
                )

                boundary_ax.set_yticklabels(
                    [
                        f"{value:.0f}"
                        for value in bounds
                    ]
                )

                boundary_ax.tick_params(
                    axis="y",
                    colors="tab:red",
                    labelsize=9,
                )

                cbar.set_label(
                    "HF-Zonen"
                )

        # Horizontale Leistungs- und Pace-Zonen
        if (
            load_unit_normalized in {"w", "km/h"}
            and valid_zones
            and len(sorted_hr_y) >= 2
            and np.all(np.diff(sorted_hr_y) > 0)
            and sst_start <= sorted_hr_y[-1]
        ):
            # REC/GA1-Grenze unterhalb des Messbereichs extrapolieren.
            if ga1_start < sorted_hr_y[0]:
                ga1_load = (
                    sorted_hr_x[0]
                    + (
                        ga1_start - sorted_hr_y[0]
                    )
                    * (
                        sorted_hr_x[1] - sorted_hr_x[0]
                    )
                    / (
                        sorted_hr_y[1] - sorted_hr_y[0]
                    )
                )
            else:
                ga1_load = np.interp(
                    ga1_start,
                    sorted_hr_y,
                    sorted_hr_x,
                )

            sst_load = np.interp(
                sst_start,
                sorted_hr_y,
                sorted_hr_x,
            )

            load_bounds = [
                ax.get_xlim()[0],
                ga1_load,
                lt1.load,
                sst_load,
                lt2.load,
                ax.get_xlim()[1],
            ]

            if all(
                lower < upper
                for lower, upper in zip(
                    load_bounds,
                    load_bounds[1:],
                )
            ):
                load_norm = BoundaryNorm(
                    load_bounds,
                    zone_cmap.N,
                    clip=True,
                )

                load_mappable = ScalarMappable(
                    norm=load_norm,
                    cmap=zone_cmap,
                )
                load_mappable.set_array([])

                # Colorbar an Hauptachse ausrichten.
                fig.canvas.draw()

                position = ax.get_position()

                load_cax = fig.add_axes(
                    [
                        position.x0,
                        position.y0 - 0.14,
                        position.width,
                        0.025,
                    ]
                )

                load_cbar = fig.colorbar(
                    load_mappable,
                    cax=load_cax,
                    orientation="horizontal",
                    boundaries=load_bounds,
                    spacing="proportional",
                )

                # Zonengrenzen formatieren.
                boundary_values = load_bounds[1:-1]

                if load_unit_normalized == "km/h":
                    boundary_labels = [
                        speed_to_pace(value)
                        for value in boundary_values
                    ]

                    colorbar_label = (
                        "Pace-Zonen [min/km]"
                    )

                else:
                    boundary_labels = [
                        f"{value:.0f}"
                        for value in boundary_values
                    ]

                    colorbar_label = (
                        "Leistungszonen [W]"
                    )

                load_cbar.set_ticks(
                    boundary_values
                )

                load_cbar.set_ticklabels(
                    boundary_labels
                )

                load_cbar.ax.tick_params(
                    axis="x",
                    labelsize=9,
                    length=3,
                    pad=3,
                )

                # Zonennamen innerhalb der Colorbar.
                for lower, upper, name in zip(
                    load_bounds,
                    load_bounds[1:],
                    zone_names,
                ):
                    load_cbar.ax.text(
                        (lower + upper) / 2.0,
                        0.5,
                        name,
                        ha="center",
                        va="center",
                        fontsize=8,
                        transform=load_cbar.ax.transData,
                    )

                load_cbar.set_label(
                    colorbar_label,
                    labelpad=8,
                )

        ax_handles, ax_labels = (
            ax.get_legend_handles_labels()
        )
        hr_handles, hr_labels = (
            hr_ax.get_legend_handles_labels()
        )

        handles = ax_handles + hr_handles
        labels = ax_labels + hr_labels

        unique = dict(
            zip(labels, handles)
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

        # plt.tight_layout()

        plt.show()
