package io.github.imraghava.panchang;

/**
 * The five limbs (panch-anga) of a Hindu calendar day, reckoned at local sunrise:
 * tithi (lunar day), vara (weekday), nakshatra (lunar mansion), yoga and karana,
 * plus the lunar month, paksha (fortnight), Samvat years and sunrise/sunset.
 *
 * <p>Months are amanta (a month runs from new moon to new moon), as in South and West India
 * and as the festival rules are written; {@link Day#purnimantaMonth} gives the North Indian name.
 */
public final class Panchang {
    private Panchang() {
    }

    public static final String[] TITHI = {
        "Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi", "Saptami", "Ashtami",
        "Navami", "Dashami", "Ekadashi", "Dwadashi", "Trayodashi", "Chaturdashi", "Purnima",
    };
    public static final String[] NAKSHATRA = {
        "Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra", "Punarvasu", "Pushya", "Ashlesha",
        "Magha", "Purva Phalguni", "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha",
        "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana", "Dhanishta", "Shatabhisha",
        "Purva Bhadrapada", "Uttara Bhadrapada", "Revati",
    };
    public static final String[] YOGA = {
        "Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda", "Sukarma", "Dhriti", "Shula",
        "Ganda", "Vriddhi", "Dhruva", "Vyaghata", "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyana",
        "Parigha", "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra", "Vaidhriti",
    };
    public static final String[] KARANA_MOVING = {"Bava", "Balava", "Kaulava", "Taitila", "Gara", "Vanija", "Vishti"};
    public static final String[] MONTH = {
        "Chaitra", "Vaishakha", "Jyeshtha", "Ashadha", "Shravana", "Bhadrapada", "Ashvin", "Kartika",
        "Margashirsha", "Pausha", "Magha", "Phalguna",
    };
    public static final String[] RASHI = {
        "Mesha", "Vrishabha", "Mithuna", "Karka", "Simha", "Kanya", "Tula", "Vrishchika", "Dhanu", "Makara",
        "Kumbha", "Meena",
    };
    public static final String[] VARA = {"Ravivara", "Somavara", "Mangalavara", "Budhavara", "Guruvara",
        "Shukravara", "Shanivara"};
    public static final String[] WEEKDAY = {"Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
        "Saturday"};

    /** Tithi number 1-30 at a moment: 1-15 Shukla (waxing, 15 = Purnima), 16-30 Krishna (30 = Amavasya). */
    public static int tithiAt(double jd) {
        return (int) Math.floor(Astro.elongation(jd) / 12.0) + 1;
    }

    public static String tithiName(int tithi) {
        if (tithi == 30) {
            return "Amavasya";
        }
        return TITHI[(tithi - 1) % 15];
    }

    public static String karanaName(double jd) {
        int half = (int) Math.floor(Astro.elongation(jd) / 6.0); // 0-59
        if (half == 0) {
            return "Kimstughna";
        }
        if (half >= 57) {
            return new String[] {"Shakuni", "Chatushpada", "Naga"}[half - 57];
        }
        return KARANA_MOVING[(half - 1) % 7];
    }

    /**
     * The lunar month at a moment: index 0-11 (Chaitra = 0), and whether it is an extra (adhika) month
     * or a rare dropped (kshaya) month that stands for two months at once.
     */
    public static final class Month {
        public final int index;
        public final boolean adhika;
        public final boolean kshaya;
        public final double startJd;
        public final double endJd;

        Month(int index, boolean adhika, boolean kshaya, double startJd, double endJd) {
            this.index = index;
            this.adhika = adhika;
            this.kshaya = kshaya;
            this.startJd = startJd;
            this.endJd = endJd;
        }

        public String name() {
            if (kshaya) {
                return MONTH[index] + "-" + MONTH[(index + 1) % 12] + " (Kshaya)";
            }
            return (adhika ? "Adhika " : "") + MONTH[index];
        }

        /** The month whose festivals fall on this tithi: in a kshaya month, the waning half counts as the second month. */
        public int festivalMonth(int tithi) {
            return kshaya && tithi > 15 ? (index + 1) % 12 : index;
        }
    }

    /**
     * Amanta month: named after the sign the Sun is in at the new moon that begins it
     * (Sun in Meena at that new moon = Chaitra). If the Sun does not change sign before the
     * next new moon, no solar month ends inside it, so it is an extra (adhika) month. If the Sun
     * changes sign twice, two months are squeezed into one: a kshaya month (1963, 1983, next 2124).
     */
    public static Month monthAt(double jd) {
        double start = Astro.previousTime(Astro.ELONGATION, 0.0, jd, Astro.ELONGATION_RATE);
        double end = Astro.nextTime(Astro.ELONGATION, 0.0, start + 1.0, Astro.ELONGATION_RATE);
        int rashiStart = (int) Math.floor(Astro.siderealSun(start) / 30.0);
        int rashiEnd = (int) Math.floor(Astro.siderealSun(end) / 30.0);
        int signChanges = (rashiEnd - rashiStart + 12) % 12;
        return new Month((rashiStart + 1) % 12, signChanges == 0, signChanges >= 2, start, end);
    }

    /** Day of the week, 0 = Sunday, for a Gregorian date. */
    public static int weekday(int y, int m, int d) {
        int[] t = {0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4};
        int yy = m < 3 ? y - 1 : y;
        return (yy + yy / 4 - yy / 100 + yy / 400 + t[m - 1] + d) % 7;
    }

    /** Everything about one local day. Times are Julian days (UT). */
    public static final class Day {
        public int year;
        public int month;
        public int day;
        public double sunrise;
        public double sunset;
        public double nextSunrise;
        public int tithi;
        public double tithiEnds;
        public int nakshatra;
        public double nakshatraEnds;
        public int yoga;
        public double yogaEnds;
        public String karana;
        public int weekday;
        public Month lunarMonth;
        public int moonRashi;
        public int sunRashi;
        public int vikramSamvat;
        public int shakaSamvat;

        public String paksha() {
            return tithi <= 15 ? "Shukla" : "Krishna";
        }

        /**
         * North Indian (purnimanta) month: the Krishna fortnight belongs to the next month.
         * An Adhika month is the same new-moon-to-new-moon span in both systems, so it keeps its name.
         */
        public String purnimantaMonth() {
            if (lunarMonth.adhika || lunarMonth.kshaya) {
                return lunarMonth.name();
            }
            int idx = tithi > 15 ? (lunarMonth.index + 1) % 12 : lunarMonth.index;
            return MONTH[idx];
        }
    }

    /**
     * Computes a local day.
     *
     * @param y,m,d the local date
     * @param midnightMs Unix time (ms) of that date's local midnight
     * @param lat,lon the place (degrees, east positive)
     */
    public static Day compute(int y, int m, int d, double midnightMs, double lat, double lon) {
        Day day = new Day();
        day.year = y;
        day.month = m;
        day.day = d;
        double start = Astro.jd(midnightMs);
        day.sunrise = Astro.sunEvent(start, lat, lon, true);
        if (Double.isNaN(day.sunrise)) {
            day.sunrise = start + 0.25; // polar day or night: fall back to 6 AM
        }
        day.sunset = Astro.sunEvent(day.sunrise, lat, lon, false);
        if (Double.isNaN(day.sunset)) {
            day.sunset = day.sunrise + 0.5;
        }
        day.nextSunrise = Astro.sunEvent(day.sunrise + 0.5, lat, lon, true);
        if (Double.isNaN(day.nextSunrise)) {
            day.nextSunrise = day.sunrise + 1.0;
        }
        double t = day.sunrise;
        day.tithi = tithiAt(t);
        day.tithiEnds = Astro.nextTime(Astro.ELONGATION, Astro.norm(day.tithi * 12.0), t, Astro.ELONGATION_RATE);
        double moon = Astro.siderealMoon(t);
        day.nakshatra = (int) Math.floor(moon / (360.0 / 27));
        day.nakshatraEnds = Astro.nextTime(Astro.SIDEREAL_MOON, Astro.norm((day.nakshatra + 1) * 360.0 / 27), t,
                Astro.MOON_RATE);
        day.yoga = (int) Math.floor(Astro.YOGA.at(t) / (360.0 / 27));
        day.yogaEnds = Astro.nextTime(Astro.YOGA, Astro.norm((day.yoga + 1) * 360.0 / 27), t, Astro.YOGA_RATE);
        day.karana = karanaName(t);
        day.weekday = weekday(y, m, d);
        day.lunarMonth = monthAt(t);
        day.moonRashi = (int) Math.floor(moon / 30.0);
        day.sunRashi = (int) Math.floor(Astro.siderealSun(t) / 30.0);
        // The Samvat year starts on Chaitra Shukla Pratipada. Months Pausha-Phalguna that fall in
        // January-April belong to the year that started the previous spring.
        int startYear = (m <= 4 && day.lunarMonth.index >= 9) ? y - 1 : y;
        day.vikramSamvat = startYear + 57;
        day.shakaSamvat = startYear - 78;
        return day;
    }
}
