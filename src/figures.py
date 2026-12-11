"""Draw the four report figures, each as PNG and SVG, from the tables in reports/tables.

fig1_raw_vs_shrunken     published score vs model estimate with 90% intervals, top 15 per benchmark
fig2_pairwise_heatmap    P(row model beats column model) among the top 15 on GPQA Diamond
fig3_min_detectable_gap  observed score gap at which P(higher-scoring model is truly better)
                         reaches 90%, by benchmark size, with the question-correlation sensitivity
fig4_ranked_dots         plain-language ranked dot plot for GPQA Diamond

Titles and annotations are built from the tables, so a figure cannot state a number the
analysis did not produce. The numbers behind every mark are in the CSV named in each function.
"""
from __future__ import annotations

import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.transforms import blended_transform_factory

import epochdata as ed
from variance import RHOS, TOP_N, Z_CI90, Z_P90

TABLES = ed.ROOT / "reports" / "tables"
FIGS = ed.ROOT / "reports" / "figures"

INK, INK2 = "#191919", "#666666"
GRID, AXIS = "#e7e7e7", "#c2c2c2"
BLUE, GRAY = "#257de0", "#9c9c9c"
# one-hue ramp, light to dark; the ordinal picks below pass the palette validator
RAMP = ["#cce3fd", "#b6d5f8", "#9dc8f7", "#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0", "#2370cd", "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]
ORDINAL3 = ["#84b9f3", "#257de0", "#0e3d7e"]
ORDINAL4 = ["#0e3d7e", "#1b64be", "#338ced", "#84b9f3"]

FOCUS = "gpqa_diamond"          # benchmark for figures 2 and 4
CEILING = "otis_mock_aime"      # benchmark whose top rows sit at 100%; figure 1 carries a caveat
FOCUS_PLAIN = "science"         # plain-language description of its subject
RANKED_ROWS = 25
CALLED = 0.90
NBSP = "\u00a0"                 # keeps a benchmark name on one line when a title wraps


def style() -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans", "font.size": 9,
            "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
            "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
            "xtick.major.width": 0.8, "ytick.major.width": 0.8, "xtick.major.size": 3, "ytick.major.size": 3,
            "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
            "figure.facecolor": "white", "savefig.facecolor": "white",
            "legend.frameon": False, "legend.fontsize": 8.5,
            "svg.hashsalt": "benchmark-uncertainty",
        }
    )


def balanced(text: str, width: int) -> list[str]:
    """Wrap to the fewest lines that fit, then even out the line lengths."""
    n = len(textwrap.wrap(text, width))
    for w in range(len(text) // n, width + 1):
        lines = textwrap.wrap(text, w)
        if len(lines) == n:
            return lines
    return textwrap.wrap(text, width)


def header(fig, title: str, subtitle: str, width: int, left: float = 0.02) -> float:
    """Left-aligned title and subtitle. Returns the figure fraction left for the plot."""
    h = fig.get_figheight() * 72
    title_lines = balanced(title, width)
    sub_lines = balanced(subtitle, int(width * 1.42))
    y = 1 - 10 / h
    fig.text(left, y, "\n".join(title_lines), ha="left", va="top", fontsize=12.5, fontweight="bold", linespacing=1.25)
    y -= (len(title_lines) * 12.5 * 1.25 + 5) / h
    fig.text(left, y, "\n".join(sub_lines), ha="left", va="top", fontsize=9, color=INK2, linespacing=1.4)
    y -= (len(sub_lines) * 9 * 1.4 + 8) / h
    return y


def save(fig, stem: str) -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGS / f"{stem}.png", dpi=200, metadata={"Software": None})
    fig.savefig(FIGS / f"{stem}.svg", metadata={"Date": None})
    plt.close(fig)


def rows_axis(ax, labels) -> np.ndarray:
    """Horizontal ranked rows, first label on top."""
    y = np.arange(len(labels))[::-1]
    ax.set_yticks(y, labels, fontsize=8.5, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_ylim(-0.7, len(labels) - 0.3)
    ax.grid(axis="x")
    return y


def interval_marks(ax, y, mean, lo, hi, color) -> None:
    ax.hlines(y, lo, hi, color=color, lw=2, capstyle="round", zorder=2)
    ax.plot(mean, y, "o", ms=7.5, mfc=color, mec="white", mew=1.5, zorder=3)


# ------------------------------------------------------------------ figure 1


def fig1(post: pd.DataFrame, ranking: pd.DataFrame, simsum: pd.DataFrame) -> None:
    """posterior_summary.csv, ranking_comparison.csv, simulation_summary.csv"""
    fig, axes = plt.subplots(len(ed.CHOSEN), 1, figsize=(7.6, 12.3), sharex=True)
    typical = ranking.median_abs_shift.max() * 100
    top = header(
        fig,
        f"Partial pooling moves the typical estimate by {typical:.1f} points or less",
        f"Top {TOP_N} model versions per benchmark, ranked by model estimate. Tick: published score. Dot and bar: posterior mean "
        "and 90% interval from the hierarchical model, which pools toward a release-date trend plus a model-family effect.",
        width=74,
    )
    handles = [
        Line2D([0], [0], color=BLUE, lw=2, marker="o", ms=7.5, mec="white", mew=1.5, label="Model estimate, 90% interval"),
        Line2D([0], [0], color=INK, lw=0, marker="|", ms=11, mew=1.6, label="Published score"),
    ]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.012, top + 0.004), ncols=2, handletextpad=0.5, columnspacing=1.6)

    shown = [post[post.benchmark == b.key].nsmallest(TOP_N, "post_rank") for b in ed.CHOSEN]
    lo = np.floor(min(min(g.lo90.min(), g.raw.min()) for g in shown) * 100)
    for ax, b, g in zip(axes, ed.CHOSEN, shown):
        r = ranking[ranking.benchmark == b.key].iloc[0]
        y = rows_axis(ax, g.model_version)
        interval_marks(ax, y, g.post_mean * 100, g.lo90 * 100, g.hi90 * 100, BLUE)
        ax.plot(g.raw * 100, y, "|", ms=11, mew=1.6, color=INK, zorder=4)
        ax.set_xlim(lo, 100.4)
        # panel heading starts at the figure margin so it lines up with the main title
        at_margin = blended_transform_factory(fig.transFigure, ax.transAxes)
        ax.text(0.02, 1.085, f"{b.name}, {b.n_questions:,} questions", transform=at_margin, fontsize=10.5, fontweight="bold", va="bottom")
        ax.text(
            0.02, 1.025,
            f"All {int(r['rows'])} versions: median move {r.median_abs_shift * 100:.2f} points, largest {r.max_abs_shift * 100:.1f}. "
            f"These {TOP_N}: median {r.top15_median_abs_shift * 100:.2f}.",
            transform=at_margin, fontsize=8.5, color=INK2, va="bottom",
        )
        ax.text(1.06, 1.025, "Runs", transform=ax.transAxes, fontsize=8.5, color=INK2, va="bottom", ha="center")
        for yi, k in zip(y, g.runs):
            ax.text(1.06, yi, "unknown" if pd.isna(k) else f"{int(k)}", transform=ax.get_yaxis_transform(), fontsize=8.5, color=INK2, va="center", ha="center")
        ax.tick_params(axis="x", labelbottom=True)
    axes[-1].set_xlabel("Accuracy (%)")
    # caveat under the ceiling panel; the panels below it move down into the room kept at the bottom
    h = fig.get_figheight() * 72
    room = 50 / h
    fig.subplots_adjust(left=0.30, right=0.885, top=top - 0.071, bottom=0.042 + room, hspace=0.34)
    keys = [b.key for b in ed.CHOSEN]
    i = keys.index(CEILING)
    for ax in axes[i + 1:]:
        box = ax.get_position()
        ax.set_position([box.x0, box.y0 - room, box.width, box.height])
    r = ranking[ranking.benchmark == CEILING].iloc[0]
    cover = simsum[(simsum.benchmark == CEILING) & (simsum.scenario == "independent")].coverage_estimated_top15.iloc[0]
    short = ed.CHOSEN[i].name.split(" ")[0]
    y0 = axes[i].get_position().y0 - 27 / h
    fig.text(0.02, y0, f"Read this panel with care: the top of {short} is at the ceiling.", fontsize=8.5, fontweight="bold", color=INK, va="top")
    fig.text(
        0.02, y0 - 12.5 / h,
        f"{int(r.raw_ties_at_top_score)} versions score 100%, so the order shown here is not informative. In a simulation check,\n"
        f"the 90% intervals for the top {TOP_N} on this benchmark covered the true value {cover * 100:.0f}% of the time.",
        fontsize=8.5, color=INK, va="top", linespacing=1.4,
    )
    save(fig, "fig1_raw_vs_shrunken")


# ------------------------------------------------------------------ figure 2


def fig2(pairs: pd.DataFrame) -> None:
    """pairwise_top.csv"""
    g = pairs[pairs.benchmark == FOCUS]
    mat = g.pivot(index="row_rank", columns="col_rank", values="p_row_beats_col").to_numpy()
    names = g.drop_duplicates("row_rank").sort_values("row_rank").row.tolist()
    n = len(names)
    upper = np.triu(np.ones((n, n), bool), k=1)
    values = mat[upper]
    called = int((values >= CALLED).sum())
    name = next(b.name for b in ed.CHOSEN if b.key == FOCUS)

    fig, ax = plt.subplots(figsize=(8.6, 7.4))
    lead = "No pair" if called == 0 else f"{called} of {len(values)} pairs"
    top = header(
        fig,
        f"{lead} among the top {n} models on {name.replace(' ', NBSP)} can be ranked with 90% confidence",
        f"Each cell is the probability (%) that the row model's true accuracy is higher than the column model's. The highest is {values.max() * 100:.0f}%. "
        "Models are numbered by rank. Question errors are treated as independent across models, the conservative case.",
        width=80,
    )
    cmap = LinearSegmentedColormap.from_list("blue", RAMP)
    cmap.set_bad("white")
    im = ax.imshow(np.where(upper, mat, np.nan), cmap=cmap, vmin=0.5, vmax=1.0, aspect="equal")
    for i in range(n):
        for j in range(i + 1, n):
            ax.text(j, i, f"{mat[i, j] * 100:.0f}", ha="center", va="center", fontsize=8, color="white" if mat[i, j] >= 0.78 else INK)
    ax.set_xticks(np.arange(n), [str(i + 1) for i in range(n)])
    ax.set_yticks(np.arange(n), [f"{i + 1:>2}  {nm}" for i, nm in enumerate(names)], fontsize=8.5, color=INK)
    ax.xaxis.tick_top()
    ax.tick_params(length=0)
    ax.set_xticks(np.arange(-0.5, n), minor=True)
    ax.set_yticks(np.arange(-0.5, n), minor=True)
    ax.grid(which="minor", color="white", linewidth=2)
    ax.tick_params(which="minor", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    fig.subplots_adjust(left=0.30, right=0.985, top=top - 0.045, bottom=0.03)

    # scale, placed in the empty lower-left triangle
    box = ax.get_position()
    cax = fig.add_axes([box.x0 + 0.03 * box.width, box.y0 + 0.12 * box.height, 0.34 * box.width, 0.022 * box.height])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal", ticks=[0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    cb.ax.set_xticklabels(["50", "60", "70", "80", "90", "100"], fontsize=8)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0)
    cb.ax.axvline(CALLED, color=INK, lw=1.2)
    cax.text(0.5, 2.3, "coin flip", transform=cax.get_xaxis_transform(), fontsize=8, color=INK2, ha="left", va="bottom")
    cax.text(CALLED, 2.3, "90%: called a difference", transform=cax.get_xaxis_transform(), fontsize=8, color=INK2, ha="center", va="bottom")
    cax.text(0.5, -3.4, "Probability the higher-ranked model is truly better (%)", transform=cax.get_xaxis_transform(), fontsize=8, color=INK2, ha="left", va="top")
    save(fig, "fig2_pairwise_heatmap")


# ------------------------------------------------------------------ figure 3


def fig3(gaps: pd.DataFrame) -> None:
    """min_detectable_gap.csv"""
    one = gaps[gaps.runs == 1]
    ns = {b.n_questions: b.name for b in ed.CHOSEN}
    at = lambda n, a, rho=0.0: float(one[(one.n_questions == n) & (one.accuracy == a) & (one.rho == rho)].gap_p90.iloc[0]) * 100  # noqa: E731
    mid = 0.8
    share = float(one[one.accuracy == mid].run_share.iloc[0])
    n_list = sorted(ns)

    fig, (ax_a, ax_b) = plt.subplots(1, 2, figsize=(10.6, 6.0), sharey=True)
    top = header(
        fig,
        f"At 80% accuracy, two scores must be {at(n_list[1], mid):.1f} points apart on {n_list[1]} questions, "
        f"or {at(n_list[2], mid):.1f} on {n_list[2]:,}, to rank the two models with 90% confidence",
        "The observed score gap at which the probability that the higher-scoring model is truly better reaches 90%. One run per model. "
        f"The stricter rule, a 90% interval for the true gap that excludes zero, needs score gaps {Z_CI90 / Z_P90:.2f} times larger.",
        width=98,
    )
    fig.subplots_adjust(left=0.065, right=0.975, top=top - 0.125, bottom=0.085, wspace=0.10)
    y_top = 24
    for ax in (ax_a, ax_b):
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.grid(True, which="major")
        ax.set_xlim(20, 5000)
        ax.set_ylim(0.5, y_top)
        ax.set_xticks([20, 50, 100, 200, 500, 1000, 2000, 5000], ["20", "50", "100", "200", "500", "1,000", "2,000", "5,000"])
        ax.set_yticks([0.5, 1, 2, 5, 10, 20], ["0.5", "1", "2", "5", "10", "20"])
        ax.minorticks_off()
        ax.set_xlabel("Questions in the benchmark")
    ax_a.set_ylabel("Observed score gap needed (percentage points)")

    # left: accuracy levels, questions independent across models
    for n, nm in ns.items():
        ax_a.axvline(n, color=INK2, lw=1.5, dashes=(4, 2.7), zorder=1)
        ax_a.annotate(nm.split(" 20")[0], (n, y_top), xytext=(0, 17), textcoords="offset points", fontsize=8, color=INK2, ha="center")
        ax_a.annotate(f"{n:,}", (n, y_top), xytext=(0, 5), textcoords="offset points", fontsize=8, color=INK2, ha="center")
    for a, color in zip(sorted(one.accuracy.unique()), ORDINAL3):
        g = one[(one.accuracy == a) & (one.rho == 0)].sort_values("n_questions")
        ax_a.plot(g.n_questions, g.gap_p90 * 100, color=color, lw=2, solid_capstyle="round", zorder=3)
        # label along the line, rotated to its on-screen slope
        x0, x1 = 2300, 2500
        y0, y1 = (float(np.interp(x, g.n_questions, g.gap_p90 * 100)) for x in (x0, x1))
        (px0, py0), (px1, py1) = ax_a.transData.transform([(x0, y0), (x1, y1)])
        angle = np.degrees(np.arctan2(py1 - py0, px1 - px0))
        above = a == min(one.accuracy)          # the top line has free space above it, the others below
        ax_a.annotate(f"{a * 100:.0f}% accuracy", (x0, y0), xytext=(0, 4 if above else -4), textcoords="offset points", fontsize=8.5, color=INK, ha="center", va="bottom" if above else "top", rotation=angle, rotation_mode="anchor")
    ax_a.set_title("Questions independent across models", loc="left", fontsize=10, fontweight="bold", pad=34)

    # right: correlation between two models' per-question difficulty
    for rho, color in zip(RHOS, ORDINAL4):
        g = one[(one.accuracy == mid) & (one.rho == rho)].sort_values("n_questions")
        label = f"{rho:g}" + (" (independent, the conservative case)" if rho == 0 else "")
        ax_b.plot(g.n_questions, g.gap_p90 * 100, color=color, lw=2, solid_capstyle="round", zorder=3, label=label)
    ax_b.legend(title="Correlation between two models' per-question difficulty", title_fontsize=8.5, loc="upper right", alignment="left", handlelength=1.6)
    ax_b.set_title(f"{mid * 100:.0f}% accuracy, both models answer the same questions", loc="left", fontsize=10, fontweight="bold", pad=34)
    n_ref = n_list[1]
    ax_b.text(
        0.03, 0.04,
        f"At {n_ref} questions: " + ", ".join(f"{at(n_ref, mid, r):.1f}" for r in RHOS) + " points.\n"
        f"Run-to-run noise ({share * 100:.0f}% of one run's variance\nnear this accuracy) does not cancel.",
        transform=ax_b.transAxes, fontsize=8.5, color=INK2, va="bottom", linespacing=1.4,
    )
    save(fig, "fig3_min_detectable_gap")


# ------------------------------------------------------------------ figure 4


def fig4(post: pd.DataFrame) -> None:
    """posterior_summary.csv"""
    b = next(b for b in ed.CHOSEN if b.key == FOCUS)
    g = post[post.benchmark == FOCUS].nsmallest(RANKED_ROWS, "post_rank")
    tied = g.p_leader_beats.isna() | (g.p_leader_beats < CALLED)
    k = int(tied.sum())

    fig, ax = plt.subplots(figsize=(7.6, 8.4))
    top = header(
        fig,
        f"The top {k} AI models on this {FOCUS_PLAIN} test are too close to call",
        f"Each dot is the best estimate of how many questions a model gets right on {b.name}, a {b.n_questions}-question test. Each bar shows "
        f"where its true score probably lies (9{NBSP}chances in{NBSP}10). A different set of questions, or a rerun, could reorder the blue models.",
        width=72,
    )
    handles = [
        Line2D([0], [0], color=BLUE, lw=2, marker="o", ms=7.5, mec="white", mew=1.5, label="Cannot be separated from the top model"),
        Line2D([0], [0], color=GRAY, lw=2, marker="o", ms=7.5, mec="white", mew=1.5, label="Probably below the top model"),
    ]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.012, top + 0.006), ncols=2, handletextpad=0.5, columnspacing=1.6)
    fig.text(
        0.02, top - 0.034,
        f"Colour rule: grey when the chance that the top model is truly the better of the two is at least {CALLED * 100:.0f}%, blue when it is lower.",
        fontsize=8.5, color=INK, va="top",
    )
    y = rows_axis(ax, g.model_version)
    for mask, color in ((tied, BLUE), (~tied, GRAY)):
        s = g[mask.to_numpy()]
        interval_marks(ax, y[mask.to_numpy()], s.post_mean * 100, s.lo90 * 100, s.hi90 * 100, color)
    ax.set_xlabel("Questions answered correctly (%)")
    ax.set_xlim(np.floor(g.lo90.min() * 100) - 0.5, np.ceil(g.hi90.max() * 100) + 0.5)
    fig.subplots_adjust(left=0.31, right=0.97, top=top - 0.078, bottom=0.07)
    save(fig, "fig4_ranked_dots")


def main() -> None:
    style()
    post = pd.read_csv(TABLES / "posterior_summary.csv")
    fig1(post, pd.read_csv(TABLES / "ranking_comparison.csv"), pd.read_csv(TABLES / "simulation_summary.csv"))
    fig2(pd.read_csv(TABLES / "pairwise_top.csv"))
    fig3(pd.read_csv(TABLES / "min_detectable_gap.csv"))
    fig4(post)
    made = sorted(p.name for p in FIGS.iterdir())
    print(f"wrote {len(made)} files to reports/figures/: {', '.join(made)}")


if __name__ == "__main__":
    main()
