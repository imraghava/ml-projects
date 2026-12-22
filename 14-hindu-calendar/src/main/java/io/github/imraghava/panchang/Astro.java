package io.github.imraghava.panchang;

/**
 * The astronomy behind the calendar: where the Sun and Moon are, the ayanamsa, and sunrise.
 *
 * <p>Times are Julian days (UT). Angles are degrees. The Moon uses the model learned in
 * training/fit_moon.py ({@link MoonTerms}); the Sun uses Meeus's low-accuracy formula
 * (Astronomical Algorithms, ch. 25), good to about 1 arcminute.
 */
public final class Astro {
    private Astro() {
    }

    public static final double J2000 = 2451545.0;
    static final double VENUS_DEG = 0.003958; // fixed, not learned: see training/fit_moon.py
    static final double SUNRISE_ALTITUDE = -0.8333; // refraction + the Sun's radius

    /** Julian day of a Unix time in milliseconds. */
    public static double jd(double epochMs) {
        return epochMs / 86400000.0 + 2440587.5;
    }

    /** Unix time in milliseconds of a Julian day. */
    public static double epochMs(double jd) {
        return (jd - 2440587.5) * 86400000.0;
    }

    static double centuries(double jd) {
        return (jd - J2000) / 36525.0;
    }

    public static double norm(double deg) {
        double x = deg % 360.0;
        return x < 0 ? x + 360.0 : x;
    }

    private static double sin(double deg) {
        return Math.sin(Math.toRadians(deg));
    }

    private static double cos(double deg) {
        return Math.cos(Math.toRadians(deg));
    }

    /** The Moon's apparent ecliptic longitude (tropical, equinox of date). */
    public static double moonLongitude(double jd) {
        double t = centuries(jd);
        double lp = 218.3164477 + 481267.88123421 * t;
        double d = 297.8501921 + 445267.1114034 * t;
        double m = 357.5291092 + 35999.0502909 * t;
        double mp = 134.9633964 + 477198.8675055 * t;
        double f = 93.2720950 + 483202.0175233 * t;
        double node = 125.04452 - 1934.136261 * t;
        double jupiter = 53.09 + 479264.290 * t;
        double lon = lp + VENUS_DEG * sin(119.75 + 131.849 * t) + MoonTerms.CONSTANT + MoonTerms.PER_CENTURY * t;
        for (int k = 0; k < MoonTerms.ARGS.length; k++) {
            double arg;
            switch (MoonTerms.KIND[k]) {
                case "node":
                    arg = node;
                    break;
                case "jupiter":
                    arg = jupiter;
                    break;
                default:
                    int[] a = MoonTerms.ARGS[k];
                    arg = a[0] * d + a[1] * m + a[2] * mp + a[3] * f;
            }
            lon += MoonTerms.SIN[k] * sin(arg) + MoonTerms.COS[k] * cos(arg);
        }
        return norm(lon);
    }

    /** The Sun's apparent ecliptic longitude (tropical, equinox of date). */
    public static double sunLongitude(double jd) {
        double t = centuries(jd);
        double l0 = 280.46646 + 36000.76983 * t + 0.0003032 * t * t;
        double m = 357.52911 + 35999.05029 * t - 0.0001537 * t * t;
        double c = (1.914602 - 0.004817 * t - 0.000014 * t * t) * sin(m)
                + (0.019993 - 0.000101 * t) * sin(2 * m) + 0.000289 * sin(3 * m);
        double node = 125.04 - 1934.136 * t;
        return norm(l0 + c - 0.00569 - 0.00478 * sin(node));
    }

    /** Lahiri (Chitrapaksha) ayanamsa: the gap between the tropical and the sidereal zodiac. */
    public static double ayanamsa(double jd) {
        double t = centuries(jd);
        return 23.85306 + 1.39722 * t + 0.00018 * t * t;
    }

    public static double siderealSun(double jd) {
        return norm(sunLongitude(jd) - ayanamsa(jd));
    }

    public static double siderealMoon(double jd) {
        return norm(moonLongitude(jd) - ayanamsa(jd));
    }

    /** How far the Moon is ahead of the Sun, 0-360. A tithi is each 12 degrees of this. */
    public static double elongation(double jd) {
        return norm(moonLongitude(jd) - sunLongitude(jd));
    }

    /** The Sun's altitude above the horizon at a place (latitude, longitude east positive). */
    public static double sunAltitude(double jd, double lat, double lon) {
        double t = centuries(jd);
        double lambda = sunLongitude(jd);
        double eps = 23.439291 - 0.0130042 * t;
        double ra = Math.toDegrees(Math.atan2(cos(eps) * sin(lambda), cos(lambda)));
        double dec = Math.toDegrees(Math.asin(sin(eps) * sin(lambda)));
        double gmst = 280.46061837 + 360.98564736629 * (jd - J2000) + 0.000387933 * t * t;
        double h = gmst + lon - ra;
        return Math.toDegrees(Math.asin(sin(lat) * sin(dec) + cos(lat) * cos(dec) * cos(h)));
    }

    /** The first sunrise (rising = true) or sunset after jdStart, within 30 hours; NaN if none. */
    public static double sunEvent(double jdStart, double lat, double lon, boolean rising) {
        double step = 10.0 / 1440.0;
        double prev = sunAltitude(jdStart, lat, lon) - SUNRISE_ALTITUDE;
        for (double t = jdStart + step; t <= jdStart + 1.25; t += step) {
            double cur = sunAltitude(t, lat, lon) - SUNRISE_ALTITUDE;
            if (rising ? (prev < 0 && cur >= 0) : (prev > 0 && cur <= 0)) {
                double lo = t - step;
                double hi = t;
                for (int i = 0; i < 30; i++) {
                    double mid = (lo + hi) / 2;
                    double v = sunAltitude(mid, lat, lon) - SUNRISE_ALTITUDE;
                    if ((v < 0) == rising) {
                        lo = mid;
                    } else {
                        hi = mid;
                    }
                }
                return (lo + hi) / 2;
            }
            prev = cur;
        }
        return Double.NaN;
    }

    /** An angle that keeps increasing over time: elongation, the Moon, the Sun, or yoga. */
    public interface Angle {
        double at(double jd);
    }

    public static final Angle ELONGATION = Astro::elongation;
    public static final Angle SIDEREAL_MOON = Astro::siderealMoon;
    public static final Angle SIDEREAL_SUN = Astro::siderealSun;
    public static final Angle YOGA = jd -> norm(siderealSun(jd) + siderealMoon(jd));

    /**
     * When an increasing angle next reaches {@code target} (degrees, 0-360) after {@code jd}.
     * {@code ratePerDay} is a rough speed used for the first guess; Newton steps refine it.
     */
    public static double nextTime(Angle angle, double target, double jd, double ratePerDay) {
        double t = jd + norm(target - angle.at(jd)) / ratePerDay;
        for (int i = 0; i < 40; i++) {
            double diff = norm(target - angle.at(t) + 180.0) - 180.0;
            if (Math.abs(diff) < 1e-7) {
                break;
            }
            t += diff / ratePerDay;
        }
        return t;
    }

    /** The last time before {@code jd} that the angle was at {@code target}. */
    public static double previousTime(Angle angle, double target, double jd, double ratePerDay) {
        double t = jd - norm(angle.at(jd) - target) / ratePerDay;
        for (int i = 0; i < 40; i++) {
            double diff = norm(target - angle.at(t) + 180.0) - 180.0;
            if (Math.abs(diff) < 1e-7) {
                break;
            }
            t += diff / ratePerDay;
        }
        return t;
    }

    public static final double ELONGATION_RATE = 12.19;
    public static final double MOON_RATE = 13.18;
    public static final double SUN_RATE = 0.9856;
    public static final double YOGA_RATE = 14.17;
}
