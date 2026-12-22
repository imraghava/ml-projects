package io.github.imraghava.panchang;

import java.util.ArrayList;
import java.util.List;

/**
 * Festival rules. Most festivals fall on a given tithi of a given (amanta) month, observed on the
 * day when that tithi is current at a set time of day: sunrise for most, midday for Rama Navami and
 * Ganesh Chaturthi, the evening (pradosh) for Diwali, midnight for Janmashtami and Maha Shivaratri.
 *
 * <p>Real calendars add further rules (and regional traditions differ), so dates can be a day off:
 * check your local temple or panchang. The README reports how many match a published calendar.
 */
public final class Festivals {
    private Festivals() {
    }

    /** The time of day a festival's tithi must be current. */
    public enum Kala {
        SUNRISE, FORENOON, MIDDAY, AFTERNOON, PRADOSH, MIDNIGHT
    }

    public static final class Rule {
        public final String name;
        public final int month; // amanta month index, Chaitra = 0
        public final int tithi; // 1-30
        public final Kala kala;
        public final boolean major;

        Rule(String name, int month, int tithi, Kala kala, boolean major) {
            this.name = name;
            this.month = month;
            this.tithi = tithi;
            this.kala = kala;
            this.major = major;
        }
    }

    public static final List<Rule> RULES = new ArrayList<>();

    private static void add(String name, int month, int tithi, Kala kala) {
        RULES.add(new Rule(name, month, tithi, kala, true));
    }

    static {
        add("Ugadi / Gudi Padwa (Hindu New Year)", 0, 1, Kala.SUNRISE);
        add("Rama Navami", 0, 9, Kala.MIDDAY);
        add("Hanuman Jayanti", 0, 15, Kala.SUNRISE);
        add("Akshaya Tritiya", 1, 3, Kala.FORENOON);
        add("Guru Purnima", 3, 15, Kala.SUNRISE);
        add("Nag Panchami", 4, 5, Kala.SUNRISE);
        add("Raksha Bandhan", 4, 15, Kala.SUNRISE);
        add("Krishna Janmashtami", 4, 23, Kala.MIDNIGHT);
        add("Ganesh Chaturthi", 5, 4, Kala.MIDDAY);
        add("Navaratri begins", 6, 1, Kala.SUNRISE);
        add("Dussehra (Vijayadashami)", 6, 10, Kala.AFTERNOON);
        add("Karva Chauth", 6, 19, Kala.PRADOSH);
        add("Dhanteras", 6, 28, Kala.PRADOSH);
        add("Diwali (Lakshmi Puja)", 6, 30, Kala.PRADOSH);
        add("Govardhan Puja", 7, 1, Kala.SUNRISE);
        add("Bhai Dooj", 7, 2, Kala.SUNRISE); // the day after Govardhan Puja in most calendars
        add("Chhath Puja", 7, 6, Kala.AFTERNOON);
        add("Prabodhini Ekadashi", 7, 11, Kala.SUNRISE);
        add("Kartika Purnima", 7, 15, Kala.SUNRISE);
        add("Geeta Jayanti", 8, 11, Kala.SUNRISE);
        add("Vasant Panchami", 10, 5, Kala.SUNRISE);
        add("Maha Shivaratri", 10, 29, Kala.MIDNIGHT);
        add("Holika Dahan", 11, 15, Kala.PRADOSH);
        add("Holi", 11, 16, Kala.SUNRISE);
    }

    public static final String MAKAR_SANKRANTI = "Makar Sankranti";

    static double instant(Panchang.Day d, Kala k) {
        double daylight = d.sunset - d.sunrise;
        switch (k) {
            case SUNRISE:
                return d.sunrise;
            case FORENOON:
                return d.sunrise + 0.4 * daylight; // the end of purvahna, the morning part of the day
            case MIDDAY:
                return d.sunrise + 0.5 * daylight;
            case AFTERNOON:
                return d.sunrise + 0.7 * daylight;
            case PRADOSH:
                return d.sunset + 48.0 / 1440.0; // two muhurtas (about 48 minutes) after sunset
            default:
                return (d.sunset + d.nextSunrise) / 2; // nishita: the middle of the night
        }
    }

    private static int prev(int tithi) {
        return tithi == 1 ? 30 : tithi - 1;
    }

    private static int next(int tithi) {
        return tithi == 30 ? 1 : tithi + 1;
    }

    /**
     * The festivals on a local day. The same moment on the day before and after is taken as
     * this day's moment minus or plus 24 hours (sunrise shifts by only a minute or two a day).
     */
    public static List<String> on(Panchang.Day today) {
        List<String> out = new ArrayList<>();
        // Solar: the Sun enters sidereal Makara (270 degrees) during this local day.
        double from = Astro.siderealSun(today.nextSunrise - 1.25);
        double to = Astro.siderealSun(today.nextSunrise - 0.25);
        if (from < 270 && to >= 270 && to < 280) {
            out.add(MAKAR_SANKRANTI);
        }
        for (Rule r : RULES) {
            double now = instant(today, r.kala);
            int t = Panchang.tithiAt(now);
            int tPrev = Panchang.tithiAt(now - 1.0);
            int tNext = Panchang.tithiAt(now + 1.0);
            boolean firstDay = t == r.tithi && tPrev != r.tithi;
            // A tithi shorter than a day can begin and end between two of these moments (kshaya).
            // It is kept on the sunrise-to-sunrise day that holds its midpoint.
            boolean shortTithi = false;
            if (t == prev(r.tithi) && tNext == next(r.tithi)) {
                shortTithi = midpoint(r.tithi, now) < today.nextSunrise;
            } else if (tPrev == prev(r.tithi) && t == next(r.tithi)) {
                shortTithi = midpoint(r.tithi, now - 1.0) >= today.sunrise;
            }
            if (r.name.equals("Holika Dahan")) {
                // Holika Dahan is never done during Bhadra (Vishti karana): it moves to the next evening.
                if (firstDay && Panchang.karanaName(now).equals("Vishti")) {
                    continue;
                }
                firstDay = firstDay || (tPrev == r.tithi && Panchang.karanaName(now - 1.0).equals("Vishti")
                        && Panchang.tithiAt(now - 2.0) != r.tithi);
            }
            if (!firstDay && !shortTithi) {
                continue;
            }
            Panchang.Month m = Panchang.monthAt(shortTithi ? midpoint(r.tithi, now - 1.0) : now);
            if (m.festivalMonth(r.tithi) == r.month && !m.adhika) {
                out.add(r.name);
            }
        }
        return out;
    }

    /** The middle of the next occurrence of a tithi after {@code jd}. */
    static double midpoint(int tithi, double jd) {
        double start = Astro.nextTime(Astro.ELONGATION, (tithi - 1) * 12.0, jd, Astro.ELONGATION_RATE);
        double end = Astro.nextTime(Astro.ELONGATION, Astro.norm(tithi * 12.0), start + 0.1, Astro.ELONGATION_RATE);
        return (start + end) / 2;
    }

    /** Ekadashi, Purnima and Amavasya by the tithi at sunrise (for the calendar grid). */
    public static String observance(Panchang.Day d) {
        int t = d.tithi;
        if (t == 15) {
            return "Purnima";
        }
        if (t == 30) {
            return "Amavasya";
        }
        if (t == 11 || t == 26) {
            return "Ekadashi";
        }
        return null;
    }
}
