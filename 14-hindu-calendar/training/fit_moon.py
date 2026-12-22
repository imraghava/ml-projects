"""Learns the Moon's position from data (the ML part of project 14).

The Moon's longitude is its steady average motion plus dozens of small periodic wobbles,
each a sine wave whose argument is a mix of four angles (the Moon-Sun elongation D, the Sun's
anomaly M, the Moon's anomaly M' and its latitude argument F). We know which mixes matter,
but not how big each wobble is, so we LEARN the amplitudes with least-squares linear regression:

    longitude - mean longitude  =  sum_k  s_k sin(arg_k) + c_k cos(arg_k)  +  a + b T

The a + b T part soaks up slow offsets, such as the gap between clock time (UT) and astronomers'
smooth time (TT). Two lessons from building it are kept as comments below.

Training data: 26 years (2000-2025) of Moon positions from PyEphem (accurate to a few arcseconds).
Test data: 25 years it never saw (2026-2050).

Writes src/main/java/.../MoonTerms.java (the learned model), reports/moon_fit.json and
src/test/resources/reference.csv (held-out positions the Java tests check against).

    pip install ephem numpy
    python training/fit_moon.py
"""

import json
import math
from pathlib import Path

import ephem
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
J2000 = 2451545.0
DUBLIN = 2415020.0  # ephem dates count days from 1899-12-31 12:00, which is JD 2415020.0

# Candidate wobbles: multiples of (D, M, M', F). The fit decides how much each matters.
ARGS = [
    (0, 0, 1, 0), (2, 0, -1, 0), (2, 0, 0, 0), (0, 0, 2, 0), (0, 1, 0, 0), (0, 0, 0, 2), (2, 0, -2, 0),
    (2, -1, -1, 0), (2, 0, 1, 0), (2, -1, 0, 0), (0, 1, -1, 0), (1, 0, 0, 0), (0, 1, 1, 0), (2, 0, 0, -2),
    (0, 0, 1, 2), (0, 0, 1, -2), (4, 0, -1, 0), (0, 0, 3, 0), (4, 0, -2, 0), (2, 1, -1, 0), (2, 1, 0, 0),
    (1, 0, -1, 0), (1, 1, 0, 0), (2, -1, 1, 0), (2, 0, 2, 0), (4, 0, 0, 0), (2, 0, -3, 0), (0, 1, -2, 0),
    (2, 0, -1, 2), (2, -1, -2, 0), (1, 0, 1, 0), (2, -2, 0, 0), (0, 1, 2, 0), (0, 2, 0, 0), (2, -2, -1, 0),
    (2, 0, 1, -2), (2, 0, 0, 2), (4, -1, -1, 0), (0, 0, 2, 2), (3, 0, -1, 0), (2, 1, 1, 0), (4, -1, -2, 0),
    (0, 2, -1, 0), (2, 2, -1, 0), (2, 1, -2, 0), (2, -1, 0, -2), (4, 0, 1, 0), (0, 0, 4, 0), (4, -1, 0, 0),
    (1, 0, -2, 0),
]
EXTRA = ["node", "jupiter"]  # nutation (the Moon's node) and a nudge from Jupiter
# Venus's nudge (Meeus A1, 0.003958 deg) has a 273-year period: over 26 years of data it looks like a straight
# line, gets tangled with the a + b T trend, and extrapolates wildly. So it is not learned: VENUS_DEG is fixed
# from the published value and subtracted before fitting.
VENUS_DEG = 0.003958
# Note: a "flattening" term sin(L' - F) was dropped: L' - F has exactly the node's frequency, so the two are
# perfectly collinear and least squares gave them huge, cancelling weights that failed on unseen years.


def mean_args(T):
    """Mean angles in degrees (Meeus, Astronomical Algorithms ch. 47), T in Julian centuries from J2000."""
    Lp = 218.3164477 + 481267.88123421 * T
    D = 297.8501921 + 445267.1114034 * T
    M = 357.5291092 + 35999.0502909 * T
    Mp = 134.9633964 + 477198.8675055 * T
    F = 93.2720950 + 483202.0175233 * T
    node = 125.04452 - 1934.136261 * T
    A1 = 119.75 + 131.849 * T
    A2 = 53.09 + 479264.290 * T
    return Lp, D, M, Mp, F, node, A1, A2


def features(T, names):
    Lp, D, M, Mp, F, node, A1, A2 = mean_args(T)
    cols = [np.ones_like(T), T]
    for n in names:
        if n == "node":
            a = node
        elif n == "jupiter":
            a = A2
        else:
            d, m, mp, f = n
            a = d * D + m * M + mp * Mp + f * F
        r = np.radians(a)
        cols += [np.sin(r), np.cos(r)]
    return np.stack(cols, axis=1), Lp


def truth(jds):
    out = np.empty(len(jds))
    for i, jd in enumerate(jds):
        d = ephem.Date(jd - DUBLIN)
        m = ephem.Moon()
        m.compute(d, epoch=d)
        out[i] = math.degrees(ephem.Ecliptic(m, epoch=d).lon)
    return out


def sun_truth(jds):
    out = np.empty(len(jds))
    for i, jd in enumerate(jds):
        d = ephem.Date(jd - DUBLIN)
        s = ephem.Sun()
        s.compute(d, epoch=d)
        out[i] = math.degrees(ephem.Ecliptic(s, epoch=d).lon)
    return out


def wrap(x):
    return (x + 180.0) % 360.0 - 180.0


def jd_of(year):
    return J2000 + (year - 2000) * 365.25 - 0.5


def venus(T):
    return VENUS_DEG * np.sin(np.radians(119.75 + 131.849 * T))


def fit(T, y, names):
    X, Lp = features(T, names)
    coef, *_ = np.linalg.lstsq(X, wrap(y - Lp - venus(T)), rcond=None)
    return coef


def predict(T, names, coef):
    X, Lp = features(T, names)
    return (Lp + venus(T) + X @ coef) % 360.0


def errors_arcmin(pred, y):
    e = np.abs(wrap(pred - y)) * 60
    return float(np.sqrt(np.mean(e ** 2))), float(np.max(e))


def sun_meeus(jd):
    """The Sun's apparent longitude (Meeus ch. 25, low accuracy) - the same formula the Java uses."""
    T = (jd - J2000) / 36525
    L0 = 280.46646 + 36000.76983 * T + 0.0003032 * T * T
    M = np.radians(357.52911 + 35999.05029 * T - 0.0001537 * T * T)
    C = ((1.914602 - 0.004817 * T - 0.000014 * T * T) * np.sin(M) + (0.019993 - 0.000101 * T) * np.sin(2 * M)
         + 0.000289 * np.sin(3 * M))
    node = np.radians(125.04 - 1934.136 * T)
    return (L0 + C - 0.00569 - 0.00478 * np.sin(node)) % 360.0


def main():
    rng = np.random.default_rng(14)
    train_jd = np.sort(rng.uniform(jd_of(2000), jd_of(2026), 12000))
    test_jd = np.sort(rng.uniform(jd_of(2026), jd_of(2051), 4000))
    print("computing reference positions ...")
    y_train, y_test = truth(train_jd), truth(test_jd)
    T_train, T_test = (train_jd - J2000) / 36525, (test_jd - J2000) / 36525

    names = list(ARGS) + EXTRA
    coef = fit(T_train, y_train, names)
    amps = [math.hypot(coef[2 + 2 * k], coef[3 + 2 * k]) for k in range(len(names))]
    order = sorted(range(len(names)), key=lambda k: -amps[k])

    curve = []
    for k in [0, 1, 2, 4, 8, 16, 32, len(names)]:
        chosen = [names[i] for i in order[:k]]
        c = fit(T_train, y_train, chosen)
        rms, mx = errors_arcmin(predict(T_test, chosen, c), y_test)
        tr_rms, _ = errors_arcmin(predict(T_train, chosen, c), y_train)
        curve.append({"terms": k, "train_rms_arcmin": round(tr_rms, 3), "test_rms_arcmin": round(rms, 3),
                      "test_max_arcmin": round(mx, 3)})
        print(f"{k:3d} terms: test RMS {rms:8.3f}'  max {mx:8.3f}'")

    s_test = sun_truth(test_jd)
    s_rms, s_max = errors_arcmin(sun_meeus(test_jd), s_test)
    # what a Moon error means for a tithi: the Moon gains 12 degrees on the Sun in about 23.6 hours
    minutes_per_arcmin = 23.62 * 60 / (12 * 60)
    final = curve[-1]
    report = {
        "train_years": "2000-2025", "test_years": "2026-2050",
        "train_samples": len(train_jd), "test_samples": len(test_jd),
        "candidate_terms": len(names), "learning_curve": curve,
        "sun_formula_test_rms_arcmin": round(s_rms, 3), "sun_formula_test_max_arcmin": round(s_max, 3),
        "tithi_timing_error_minutes_typical": round(final["test_rms_arcmin"] * minutes_per_arcmin, 2),
        "tithi_timing_error_minutes_worst": round((final["test_max_arcmin"] + s_max) * minutes_per_arcmin, 2),
        "top_terms": [{"arg": str(names[i]), "amplitude_deg": round(amps[i], 6)} for i in order[:12]],
    }
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "moon_fit.json").write_text(json.dumps(report, indent=2) + "\n")
    write_java(names, coef)
    write_reference(test_jd[::8], y_test[::8], s_test[::8])
    print(json.dumps({k: v for k, v in report.items() if k != "top_terms"}, indent=2))


def write_java(names, coef):
    rows, kinds = [], []
    for k, n in enumerate(names):
        s, c = coef[2 + 2 * k], coef[3 + 2 * k]
        if isinstance(n, tuple):
            rows.append(f"        {{{n[0]}, {n[1]}, {n[2]}, {n[3]}}}")
        else:
            rows.append(f"        {{0, 0, 0, 0}} /* {n} */")
        kinds.append(f"\"{n if isinstance(n, str) else 'dmmf'}\"")
    sin = ", ".join(f"{coef[2 + 2 * k]:.9f}" for k in range(len(names)))
    cos = ", ".join(f"{coef[3 + 2 * k]:.9f}" for k in range(len(names)))
    java = f"""package io.github.imraghava.panchang;

/**
 * The Moon model LEARNED by training/fit_moon.py (least-squares regression on 26 years of
 * PyEphem positions). Do not edit by hand: re-run the script.
 */
final class MoonTerms {{
    private MoonTerms() {{
    }}

    static final double CONSTANT = {coef[0]:.9f};
    static final double PER_CENTURY = {coef[1]:.9f};

    /** Multiples of (D, M, M', F); the other kinds use their own angle. */
    static final int[][] ARGS = {{
{",\n".join(rows)}
    }};

    static final String[] KIND = {{{", ".join(kinds)}}};

    static final double[] SIN = {{{sin}}};

    static final double[] COS = {{{cos}}};
}}
"""
    out = ROOT / "src/main/java/io/github/imraghava/panchang/MoonTerms.java"
    out.write_text(java)


def write_reference(jds, moon, sun):
    lines = ["jd_ut,moon_lon_deg,sun_lon_deg"]
    lines += [f"{j:.6f},{m:.6f},{s:.6f}" for j, m, s in zip(jds, moon, sun)]
    (ROOT / "src/test/resources/reference.csv").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
