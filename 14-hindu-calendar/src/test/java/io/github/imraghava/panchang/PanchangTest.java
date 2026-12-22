package io.github.imraghava.panchang;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

class PanchangTest {

    private static double ms(int y, int m, int d, int hh, int mm, int ss, double offsetHours) {
        return Validate.daysFromEpoch(y, m, d) * 86400000.0 + ((hh - offsetHours) * 3600 + mm * 60 + ss) * 1000.0;
    }

    private static double angleDiff(double a, double b) {
        return Math.abs(Astro.norm(a - b + 180) - 180);
    }

    @Test
    void learnedMoonAndSunMatchHeldOutReferencePositions() throws IOException {
        double worstMoon = 0;
        double worstSun = 0;
        int rows = 0;
        try (BufferedReader r = new BufferedReader(new InputStreamReader(
                PanchangTest.class.getResourceAsStream("/reference.csv"), StandardCharsets.UTF_8))) {
            r.readLine();
            for (String line = r.readLine(); line != null; line = r.readLine()) {
                String[] f = line.split(",");
                double jd = Double.parseDouble(f[0]);
                worstMoon = Math.max(worstMoon, angleDiff(Astro.moonLongitude(jd), Double.parseDouble(f[1])));
                worstSun = Math.max(worstSun, angleDiff(Astro.sunLongitude(jd), Double.parseDouble(f[2])));
                rows++;
            }
        }
        assertTrue(rows >= 400, "reference rows: " + rows);
        assertTrue(worstMoon * 60 < 1.0, "Moon worst error (arcmin): " + worstMoon * 60);
        assertTrue(worstSun * 60 < 1.5, "Sun worst error (arcmin): " + worstSun * 60);
    }

    @Test
    void newMoonOfMarch2026IsFoundWithinTwoMinutes() {
        double nm = Astro.nextTime(Astro.ELONGATION, 0, Astro.jd(ms(2026, 3, 15, 0, 0, 0, 0)), Astro.ELONGATION_RATE);
        double expected = Astro.jd(ms(2026, 3, 19, 1, 23, 25, 0));
        assertTrue(Math.abs(nm - expected) * 1440 < 2, "off by minutes: " + (nm - expected) * 1440);
    }

    @Test
    void sunriseAndSunsetWithinTwoMinutesOfReference() {
        Object[][] cases = {
            {2026, 1, 1, 5.5, 28.6139, 77.2090, "07:12:31", "17:36:49"},
            {2026, 6, 21, 5.5, 28.6139, 77.2090, "05:22:32", "19:23:19"},
            {2025, 7, 4, -7.0, 34.6868, -118.1542, "05:43:20", "20:10:49"},
        };
        for (Object[] c : cases) {
            int y = (int) c[0];
            int m = (int) c[1];
            int d = (int) c[2];
            double off = (double) c[3];
            Panchang.Day day = Panchang.compute(y, m, d, ms(y, m, d, 0, 0, 0, off), (double) c[4], (double) c[5]);
            String[] rise = ((String) c[6]).split(":");
            String[] set = ((String) c[7]).split(":");
            double riseRef = Astro.jd(ms(y, m, d, Integer.parseInt(rise[0]), Integer.parseInt(rise[1]),
                    Integer.parseInt(rise[2]), off));
            double setRef = Astro.jd(ms(y, m, d, Integer.parseInt(set[0]), Integer.parseInt(set[1]),
                    Integer.parseInt(set[2]), off));
            assertTrue(Math.abs(day.sunrise - riseRef) * 1440 < 2, "sunrise off on " + y + "-" + m + "-" + d);
            assertTrue(Math.abs(day.sunset - setRef) * 1440 < 2, "sunset off on " + y + "-" + m + "-" + d);
        }
    }

    @Test
    void ugadi2026StartsVikramSamvat2083() {
        Panchang.Day before = Panchang.compute(2026, 3, 1, Validate.delhiMidnight(2026, 3, 1), 28.6, 77.2);
        Panchang.Day after = Panchang.compute(2026, 3, 20, Validate.delhiMidnight(2026, 3, 20), 28.6, 77.2);
        assertEquals("Phalguna", before.lunarMonth.name());
        assertEquals(2082, before.vikramSamvat);
        assertEquals(1947, before.shakaSamvat);
        assertEquals("Chaitra", after.lunarMonth.name());
        assertEquals(2083, after.vikramSamvat);
        assertEquals(1948, after.shakaSamvat);
    }

    @Test
    void year2026HasAnAdhikaJyeshtha() {
        Panchang.Month m = Panchang.monthAt(Astro.jd(Validate.delhiMidnight(2026, 6, 1)));
        assertTrue(m.adhika);
        assertEquals("Adhika Jyeshtha", m.name());
        Panchang.Day krishnaOfAdhika = Panchang.compute(2026, 6, 1, Validate.delhiMidnight(2026, 6, 1), 28.6, 77.2);
        assertEquals("Adhika Jyeshtha", krishnaOfAdhika.purnimantaMonth());
        Panchang.Month nija = Panchang.monthAt(Astro.jd(Validate.delhiMidnight(2026, 6, 25)));
        assertFalse(nija.adhika);
        assertEquals("Jyeshtha", nija.name());
    }

    @Test
    void adhikaMonthsFrom2023To2037MatchThePublishedList() {
        String[][] expected = {
            {"2023-08-01", "Adhika Shravana"}, {"2026-06-01", "Adhika Jyeshtha"}, {"2029-04-01", "Adhika Chaitra"},
            {"2031-09-01", "Adhika Bhadrapada"}, {"2034-07-01", "Adhika Ashadha"}, {"2037-06-01", "Adhika Jyeshtha"},
        };
        for (String[] e : expected) {
            int y = Integer.parseInt(e[0].substring(0, 4));
            int m = Integer.parseInt(e[0].substring(5, 7));
            Panchang.Month month = Panchang.monthAt(Astro.jd(Validate.delhiMidnight(y, m, 1)));
            assertEquals(e[1], month.name(), e[0]);
        }
    }

    @Test
    void rareKshayaMonthOf1983IsNamedForBothMonths() {
        Panchang.Month m = Panchang.monthAt(Astro.jd(Validate.delhiMidnight(1983, 1, 20)));
        assertTrue(m.kshaya);
        assertEquals("Pausha-Magha (Kshaya)", m.name());
        assertEquals(9, m.festivalMonth(5)); // waxing half: Pausha
        assertEquals(10, m.festivalMonth(20)); // waning half: Magha
        // none between 2000 and 2040
        double jd = Astro.jd(Validate.delhiMidnight(2000, 1, 1));
        double end = Astro.jd(Validate.delhiMidnight(2041, 1, 1));
        while (jd < end) {
            Panchang.Month month = Panchang.monthAt(jd);
            assertFalse(month.kshaya, "unexpected kshaya at JD " + jd);
            jd = month.endJd + 1.0;
        }
    }

    @Test
    void tithiNumbersAndNames() {
        assertEquals("Pratipada", Panchang.tithiName(1));
        assertEquals("Purnima", Panchang.tithiName(15));
        assertEquals("Pratipada", Panchang.tithiName(16));
        assertEquals("Amavasya", Panchang.tithiName(30));
        Panchang.Day diwali = Panchang.compute(2026, 11, 9, Validate.delhiMidnight(2026, 11, 9), 28.6, 77.2);
        assertEquals(30, diwali.tithi); // Amavasya is still running at sunrise the day after Lakshmi Puja
        assertEquals("Krishna", diwali.paksha());
        assertEquals("Kartika", diwali.purnimantaMonth());
        assertEquals("Ashvin", diwali.lunarMonth.name());
    }

    @Test
    void weekdays() {
        assertEquals(2, Panchang.weekday(2026, 12, 22)); // Tuesday
        assertEquals(4, Panchang.weekday(2026, 1, 1)); // Thursday
        assertEquals(6, Panchang.weekday(2000, 1, 1)); // Saturday
    }

    @Test
    void festivalsMatchThePublishedCalendar() {
        StringBuilder sb = new StringBuilder();
        assertEquals(25, Validate.compare(Validate.NEW_DELHI, 2026, Validate.PUBLISHED, sb), sb.toString());
        StringBuilder held = new StringBuilder();
        int heldOut = Validate.compare(Validate.LANCASTER, 2025, Validate.PUBLISHED_2025_LANCASTER, held);
        assertTrue(heldOut >= 23, held.toString());
    }

    @Test
    void eachFestivalHappensOncePerYear() {
        Map<String, List<String>> found = Validate.computeYear(2026);
        for (Map.Entry<String, List<String>> e : found.entrySet()) {
            assertEquals(1, e.getValue().size(), e.getKey() + " " + e.getValue());
        }
    }

    @Test
    void dayJsonHasTheFiveLimbs() {
        String json = Api.day(2026, 11, 8, Validate.delhiMidnight(2026, 11, 8), 28.6139, 77.2090);
        for (String key : new String[] {"\"tithi\"", "\"nakshatra\"", "\"yoga\"", "\"karana\"", "\"vara\"",
            "\"sunrise\"", "\"month\"", "\"festivals\""}) {
            assertTrue(json.contains(key), key + " missing in " + json);
        }
        assertTrue(json.contains("Diwali (Lakshmi Puja)"), json);
        assertTrue(json.startsWith("{") && json.endsWith("}"));
    }

    @Test
    void karanaCyclesThroughSevenMovingNames() {
        double start = Astro.jd(Validate.delhiMidnight(2026, 1, 1));
        java.util.Set<String> seen = new java.util.HashSet<>();
        for (int h = 0; h < 24 * 30; h += 3) {
            seen.add(Panchang.karanaName(start + h / 24.0));
        }
        assertEquals(11, seen.size(), seen.toString());
    }
}
