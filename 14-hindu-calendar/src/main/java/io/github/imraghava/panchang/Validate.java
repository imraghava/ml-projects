package io.github.imraghava.panchang;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Compares this calculator's festival dates with a published calendar (Drik Panchang, drikpanchang.com):
 *
 * <ul>
 *   <li>New Delhi, 2026: the year the observance rules were checked against while building them.</li>
 *   <li>Lancaster, California, 2025: a held-out test. A different year and a US place with daylight
 *       saving time; no rule was changed after looking at it.</li>
 * </ul>
 *
 * <p>Writes reports/FESTIVALS.md. Run: java -cp target/classes io.github.imraghava.panchang.Validate
 */
public final class Validate {
    private Validate() {
    }

    public static final double LAT = 28.6139;
    public static final double LON = 77.2090;
    public static final double IST_HOURS = 5.5;

    /** Published dates for New Delhi, 2026 (Drik Panchang). */
    public static final Map<String, String> PUBLISHED = new LinkedHashMap<>();

    static {
        PUBLISHED.put(Festivals.MAKAR_SANKRANTI, "2026-01-14");
        PUBLISHED.put("Vasant Panchami", "2026-01-23");
        PUBLISHED.put("Maha Shivaratri", "2026-02-15");
        PUBLISHED.put("Holika Dahan", "2026-03-03");
        PUBLISHED.put("Holi", "2026-03-04");
        PUBLISHED.put("Ugadi / Gudi Padwa (Hindu New Year)", "2026-03-19");
        PUBLISHED.put("Rama Navami", "2026-03-26");
        PUBLISHED.put("Hanuman Jayanti", "2026-04-02");
        PUBLISHED.put("Akshaya Tritiya", "2026-04-19");
        PUBLISHED.put("Guru Purnima", "2026-07-29");
        PUBLISHED.put("Nag Panchami", "2026-08-17");
        PUBLISHED.put("Raksha Bandhan", "2026-08-28");
        PUBLISHED.put("Krishna Janmashtami", "2026-09-04");
        PUBLISHED.put("Ganesh Chaturthi", "2026-09-14");
        PUBLISHED.put("Navaratri begins", "2026-10-11");
        PUBLISHED.put("Dussehra (Vijayadashami)", "2026-10-20");
        PUBLISHED.put("Karva Chauth", "2026-10-29");
        PUBLISHED.put("Dhanteras", "2026-11-06");
        PUBLISHED.put("Diwali (Lakshmi Puja)", "2026-11-08");
        PUBLISHED.put("Govardhan Puja", "2026-11-10");
        PUBLISHED.put("Bhai Dooj", "2026-11-11");
        PUBLISHED.put("Chhath Puja", "2026-11-15");
        PUBLISHED.put("Prabodhini Ekadashi", "2026-11-20");
        PUBLISHED.put("Kartika Purnima", "2026-11-24");
        PUBLISHED.put("Geeta Jayanti", "2026-12-20");
    }

    /** Published dates for Lancaster, California, 2025 (Drik Panchang). Smarta dates where two are given. */
    public static final Map<String, String> PUBLISHED_2025_LANCASTER = new LinkedHashMap<>();

    static {
        Map<String, String> p = PUBLISHED_2025_LANCASTER;
        p.put(Festivals.MAKAR_SANKRANTI, "2025-01-14");
        p.put("Vasant Panchami", "2025-02-02");
        p.put("Maha Shivaratri", "2025-02-25");
        p.put("Holika Dahan", "2025-03-13");
        p.put("Holi", "2025-03-14");
        p.put("Ugadi / Gudi Padwa (Hindu New Year)", "2025-03-29");
        p.put("Rama Navami", "2025-04-05");
        p.put("Hanuman Jayanti", "2025-04-12");
        p.put("Akshaya Tritiya", "2025-04-29");
        p.put("Guru Purnima", "2025-07-10");
        p.put("Nag Panchami", "2025-07-29");
        p.put("Raksha Bandhan", "2025-08-08");
        p.put("Krishna Janmashtami", "2025-08-15");
        p.put("Ganesh Chaturthi", "2025-08-26");
        p.put("Navaratri begins", "2025-09-22");
        p.put("Dussehra (Vijayadashami)", "2025-10-01");
        p.put("Karva Chauth", "2025-10-09");
        p.put("Dhanteras", "2025-10-18");
        p.put("Diwali (Lakshmi Puja)", "2025-10-20");
        p.put("Govardhan Puja", "2025-10-21");
        p.put("Bhai Dooj", "2025-10-22");
        p.put("Chhath Puja", "2025-10-27");
        p.put("Prabodhini Ekadashi", "2025-11-01");
        p.put("Kartika Purnima", "2025-11-04");
        p.put("Geeta Jayanti", "2025-11-30");
    }

    /** A place and how to find its local midnight. */
    public interface Place {
        String name();

        double lat();

        double lon();

        double utcOffsetHours(int y, int m, int d);
    }

    public static final Place NEW_DELHI = new Place() {
        public String name() {
            return "New Delhi";
        }

        public double lat() {
            return LAT;
        }

        public double lon() {
            return LON;
        }

        public double utcOffsetHours(int y, int m, int d) {
            return IST_HOURS;
        }
    };

    /** Lancaster, California: Pacific time, daylight saving 9 March - 2 November 2025 (by local midnight). */
    public static final Place LANCASTER = new Place() {
        public String name() {
            return "Lancaster, California";
        }

        public double lat() {
            return 34.6868;
        }

        public double lon() {
            return -118.1542;
        }

        public double utcOffsetHours(int y, int m, int d) {
            long day = daysFromEpoch(y, m, d);
            boolean dst = day > daysFromEpoch(2025, 3, 9) && day <= daysFromEpoch(2025, 11, 2);
            return dst ? -7 : -8;
        }
    };

    public static double midnight(Place place, int y, int m, int d) {
        return daysFromEpoch(y, m, d) * 86400000.0 - place.utcOffsetHours(y, m, d) * 3600000.0;
    }

    /** Unix ms of local midnight in New Delhi for a date. */
    public static double delhiMidnight(int y, int m, int d) {
        return midnight(NEW_DELHI, y, m, d);
    }

    static long daysFromEpoch(int y, int m, int d) {
        // days from 1970-01-01 (proleptic Gregorian)
        int yy = m <= 2 ? y - 1 : y;
        int era = Math.floorDiv(yy, 400);
        int yoe = yy - era * 400;
        int doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
        int doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
        return era * 146097L + doe - 719468;
    }

    /** Every festival this calculator finds in a year for New Delhi: name -> dates. */
    public static Map<String, List<String>> computeYear(int year) {
        return computeYear(NEW_DELHI, year);
    }

    /** Every festival this calculator finds in a year at a place: name -> dates. */
    public static Map<String, List<String>> computeYear(Place place, int year) {
        Map<String, List<String>> found = new LinkedHashMap<>();
        for (int m = 1; m <= 12; m++) {
            for (int d = 1; d <= Api.daysInMonth(year, m); d++) {
                Panchang.Day today = Panchang.compute(year, m, d, midnight(place, year, m, d), place.lat(),
                        place.lon());
                for (String f : Festivals.on(today)) {
                    found.computeIfAbsent(f, k -> new ArrayList<>()).add(Api.isoDate(year, m, d));
                }
            }
        }
        return found;
    }

    /** How many published dates this calculator matches, plus a Markdown table. */
    public static int compare(Place place, int year, Map<String, String> published, StringBuilder md) {
        Map<String, List<String>> found = computeYear(place, year);
        md.append("| Festival | Published | This app | Match |\n|---|---|---|---|\n");
        int match = 0;
        for (Map.Entry<String, String> e : published.entrySet()) {
            List<String> ours = found.getOrDefault(e.getKey(), List.of());
            boolean ok = ours.contains(e.getValue());
            match += ok ? 1 : 0;
            md.append("| ").append(e.getKey()).append(" | ").append(e.getValue()).append(" | ")
                    .append(ours.isEmpty() ? "not found" : String.join(", ", ours)).append(" | ")
                    .append(ok ? "yes" : "**no**").append(" |\n");
        }
        md.append("\n**").append(match).append(" of ").append(published.size())
                .append(" festivals match the published date.**\n");
        return match;
    }

    public static void main(String[] args) throws IOException {
        StringBuilder md = new StringBuilder("# Festival dates: this calculator vs a published calendar\n\n");
        md.append("Published dates: Drik Panchang (drikpanchang.com). Created by `Validate.java`; CI checks it is ")
                .append("unchanged.\n\n## New Delhi, 2026 (used while writing the observance rules)\n\n");
        compare(NEW_DELHI, 2026, PUBLISHED, md);
        md.append("\n## Lancaster, California, 2025 (held out: no rule was changed after seeing it)\n\n");
        compare(LANCASTER, 2025, PUBLISHED_2025_LANCASTER, md);
        Path out = Path.of(args.length > 0 ? args[0] : "reports/FESTIVALS.md");
        Files.writeString(out, md.toString());
        System.out.print(md);
    }
}
