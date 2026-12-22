package io.github.imraghava.panchang;

import java.util.List;

/** The calls the web page makes, returning JSON text. Times are Unix milliseconds. */
public final class Api {
    private Api() {
    }

    /**
     * One local day.
     *
     * @param midnightMs Unix time (ms) of the local midnight that starts the day
     */
    public static String day(int y, int m, int d, double midnightMs, double lat, double lon) {
        Panchang.Day today = Panchang.compute(y, m, d, midnightMs, lat, lon);
        List<String> fest = Festivals.on(today);
        StringBuilder sb = new StringBuilder("{");
        field(sb, "date", isoDate(y, m, d)).append(',');
        field(sb, "weekday", Panchang.WEEKDAY[today.weekday]).append(',');
        field(sb, "vara", Panchang.VARA[today.weekday]).append(',');
        num(sb, "sunrise", Astro.epochMs(today.sunrise)).append(',');
        num(sb, "sunset", Astro.epochMs(today.sunset)).append(',');
        num(sb, "tithiNumber", today.tithi).append(',');
        field(sb, "tithi", Panchang.tithiName(today.tithi)).append(',');
        field(sb, "paksha", today.paksha()).append(',');
        num(sb, "tithiEnds", Astro.epochMs(today.tithiEnds)).append(',');
        field(sb, "nakshatra", Panchang.NAKSHATRA[today.nakshatra]).append(',');
        num(sb, "nakshatraEnds", Astro.epochMs(today.nakshatraEnds)).append(',');
        field(sb, "yoga", Panchang.YOGA[today.yoga]).append(',');
        num(sb, "yogaEnds", Astro.epochMs(today.yogaEnds)).append(',');
        field(sb, "karana", today.karana).append(',');
        field(sb, "month", today.lunarMonth.name()).append(',');
        field(sb, "monthPurnimanta", today.purnimantaMonth()).append(',');
        sb.append("\"adhika\":").append(today.lunarMonth.adhika).append(',');
        sb.append("\"kshaya\":").append(today.lunarMonth.kshaya).append(',');
        field(sb, "moonRashi", Panchang.RASHI[today.moonRashi]).append(',');
        field(sb, "sunRashi", Panchang.RASHI[today.sunRashi]).append(',');
        num(sb, "vikramSamvat", today.vikramSamvat).append(',');
        num(sb, "shakaSamvat", today.shakaSamvat).append(',');
        String obs = Festivals.observance(today);
        if (obs != null) {
            field(sb, "observance", obs).append(',');
        }
        sb.append("\"festivals\":[");
        for (int i = 0; i < fest.size(); i++) {
            sb.append(i > 0 ? "," : "").append('"').append(escape(fest.get(i))).append('"');
        }
        return sb.append("]}").toString();
    }

    /** yyyy-mm-dd (written out by hand: TeaVM's String.format support is limited). */
    public static String isoDate(int y, int m, int d) {
        return y + "-" + (m < 10 ? "0" : "") + m + "-" + (d < 10 ? "0" : "") + d;
    }

    static int[] previousDate(int y, int m, int d) {
        if (d > 1) {
            return new int[] {y, m, d - 1};
        }
        if (m > 1) {
            return new int[] {y, m - 1, daysInMonth(y, m - 1)};
        }
        return new int[] {y - 1, 12, 31};
    }

    public static int daysInMonth(int y, int m) {
        int[] n = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
        boolean leap = (y % 4 == 0 && y % 100 != 0) || y % 400 == 0;
        return m == 2 && leap ? 29 : n[m - 1];
    }

    private static StringBuilder field(StringBuilder sb, String k, String v) {
        return sb.append('"').append(k).append("\":\"").append(escape(v)).append('"');
    }

    private static StringBuilder num(StringBuilder sb, String k, double v) {
        sb.append('"').append(k).append("\":");
        if (v == Math.rint(v) && Math.abs(v) < 1e15) {
            sb.append((long) v);
        } else {
            sb.append(v);
        }
        return sb;
    }

    private static String escape(String s) {
        return s.replace("\\", "\\\\").replace("\"", "\\\"");
    }
}
