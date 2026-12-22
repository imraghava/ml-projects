# 14 · Hindu Calendar / Panchang (Java + a learned Moon model, in the browser)

**A simple Hindu calendar for your city: tithi, nakshatra, yoga, karana, lunar month, sunrise and the main festivals. The engine is written in Java and compiled to JavaScript with TeaVM, so it runs in your browser and installs on your phone. The Moon's position comes from a model that learned its orbit from data.**

![Hindu Calendar demo](demo/demo.gif)

**🪔 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/hindu-calendar)** · [Watch the demo video](demo/demo.mp4) · [Android app (APK)](https://github.com/imraghava/ml-projects/releases/tag/hindu-calendar-v1)

## What it shows

A Hindu calendar day is described by five limbs (*panch anga*), read at **local sunrise**:

| Limb | What it is | How it's worked out |
|---|---|---|
| **Tithi** (lunar day) | Each 12° the Moon gains on the Sun; 30 in a month, in a waxing (Shukla) and a waning (Krishna) fortnight | Moon longitude − Sun longitude |
| **Nakshatra** | Which of 27 star segments the Moon is in | Moon's sidereal longitude ÷ 13°20′ |
| **Yoga** | Sun + Moon, in 27 steps | (Sun + Moon sidereal longitude) ÷ 13°20′ |
| **Karana** | Half a tithi | Elongation ÷ 6° |
| **Vara** | The weekday | |

It also shows the **lunar month** (amanta and the North Indian purnimanta name), **Adhika** (extra) months, and the very rare **Kshaya** (dropped) month, **Vikram and Shaka Samvat** years, sunrise and sunset, the Moon's sign, when each limb ends, a month grid with Moon phases, and the next six months of festivals. There are 17 cities, or you can use your own location.

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/hindu-calendar](https://huggingface.co/spaces/imraghava/hindu-calendar).

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). It works offline after the first visit. On Android you can also install the [APK from the release](https://github.com/imraghava/ml-projects/releases/tag/hindu-calendar-v1).

**On your computer** (Java 17+ and Maven):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/14-hindu-calendar
mvn package                       # 13 tests, then compiles Java to JavaScript (target/web/js/panchang.js)
java -cp target/classes io.github.imraghava.panchang.Validate   # festival dates vs a published calendar
python3 scripts/build_site.py && python3 -m http.server -d dist 8000   # open http://localhost:8000
```

## The ML part: learning the Moon's orbit from data

The hard part of a Hindu calendar is the Moon. It doesn't move at a steady speed: the Sun's pull and its oval orbit add dozens of wobbles, the largest over 6°. A tithi is only 12° of the Moon's lead over the Sun, so those wobbles decide which tithi a day gets.

Astronomers know *which* rhythms cause the wobbles: combinations of four angles (the Moon–Sun angle, the Sun's and the Moon's positions in their orbits, and the Moon's height above the Sun's path). [`training/fit_moon.py`](training/fit_moon.py) gives a **linear regression** those 52 rhythms as features and lets it **learn how big each one is**, from 12,000 Moon positions over **2000–2025** (computed with PyEphem, accurate to a few arcseconds). It's then tested on 4,000 positions from **2026–2050**, which it never saw.

| Rhythms learned | Error on unseen years (average) | Worst error |
|---|---|---|
| 0 (steady speed only) | 4.6° | 7.9° |
| 1 | 62′ (about 1°) | 2.5° |
| 4 | 10.6′ | 36′ |
| 8 | 4.2′ | 15′ |
| 16 | 1.0′ | 4.2′ |
| 32 | 0.25′ | 1.2′ |
| **52** | **0.14′** | **0.50′** |

*(′ = arcminute, 1/60 of a degree.)* With all 52, the Moon is placed to within half an arcminute over 25 future years, so a tithi's end time is off by **about 20 seconds typically and under 3 minutes at worst** (Sun error included).

The model rediscovered physics: its three largest learned wobbles are **6.2888°, 1.2740° and 0.6583°**, the "equation of the centre", "evection" and "variation" that astronomers from Hipparchus to Tycho Brahe took about 1,700 years to find (published values 6.2888°, 1.2740°, 0.6583°).

**Two lessons from training it** (both kept as comments in the script):
1. **Collinear features break extrapolation.** One candidate term had exactly the same frequency as another, and the regression gave them huge, cancelling weights. Training error was fine; error on future years was 11′. Removing the duplicate fixed it.
2. **A very slow rhythm looks like a trend.** Venus's nudge on the Moon has a 273-year period, so over 26 years of data it's almost a straight line. It got tangled with the trend term, and the error grew to 3′ by 2050. Fixing its size from the published value, instead of learning it, brought future error down to 0.14′. A T² term made it far worse (10′), which is a good reminder that adding flexibility is not the same as adding knowledge.

## Adhik Maas and Kshaya Maas

The app finds every extra (Adhika) month by itself: the Sun doesn't change sign between two new moons. From 2000 to 2040 it finds 15, and they match the published list (for example Adhika Shravana 2023, **Adhika Jyeshtha 17 May - 15 June 2026**, Adhika Chaitra 2029). Festivals skip the Adhika month and fall in the regular (nija) month after it.

It also handles the rare **Kshaya** month, when the Sun changes sign twice and two months squeeze into one. It finds exactly 1963, 1983 and the next one in 2123-24, and names it for both months (for example "Pausha-Magha (Kshaya)" in 1983), with the waning half's festivals counted in the second month.

## Festival dates: checked against a published calendar

Festivals fall on a tithi of a lunar month, observed on the day that tithi is current at a set time of day: sunrise for most, midday for Rama Navami and Ganesh Chaturthi, the evening (pradosh) for Diwali and Holika Dahan, midnight for Janmashtami and Maha Shivaratri. Holika Dahan also avoids Bhadra, and a tithi that falls between two sunrises (kshaya) goes to the day that holds most of it.

Results ([`reports/FESTIVALS.md`](reports/FESTIVALS.md), checked against Drik Panchang):

| Test | Matches |
|---|---|
| New Delhi, 2026: the year I looked at while writing the rules | **25 of 25** |
| Lancaster, California, 2025: **held out**, a different year and a US city with daylight saving | **23 of 25** |

**Being fair about it:** the 2026 score is flattering, because I adjusted rules while looking at 2026. The held-out 2025 test is the honest number, and its two misses are informative:
- **Makar Sankranti:** the Sun's ingress happened after sunset in California, and tradition then moves the festival to the next day. That rule isn't implemented.
- **Bhai Dooj:** I changed it to a sunrise rule to match 2026, and that's the one that broke on 2025. It's a small example of overfitting.

Traditions also differ by region, so treat dates as a guide and check your local temple or panchang for rituals.

## How it's built

```
training/fit_moon.py      learns the Moon model (Python, numpy, PyEphem) → MoonTerms.java + reports/moon_fit.json
src/main/java/.../
├── Astro.java            Sun (Meeus), Moon (learned model), Lahiri ayanamsa, sunrise/sunset, root finding
├── MoonTerms.java        the learned coefficients (generated)
├── Panchang.java         tithi, nakshatra, yoga, karana, vara, amanta/purnimanta month, Adhika, Samvat
├── Festivals.java        24 lunar festival rules + Makar Sankranti
├── Api.java              one day as JSON for the web page
├── Validate.java         compares festival dates with the published calendar
└── web/WebMain.java      TeaVM entry point: gives the page window.panchangDay(...)
web/                      the page (HTML, CSS, a little JavaScript for drawing and time zones), PWA manifest, offline cache
```

**Java in the browser.** TeaVM compiles the Java bytecode to plain JavaScript. The page asks it for one day at a time; the JavaScript only draws and converts time zones with the browser's built-in time zone data.

**CI.** GitHub Actions runs the 13 JUnit tests, compiles to JavaScript, checks the festival report hasn't changed, publishes the site to Hugging Face, and builds an Android APK with Capacitor.

## Tech

**Java 17 · TeaVM (Java → JavaScript) · linear regression / least squares (numpy) · PyEphem for ground truth · Meeus astronomical algorithms · JUnit 5 · Maven · vanilla JavaScript + SVG · PWA · Capacitor (Android) · GitHub Actions · Hugging Face Spaces · Playwright**

**In one sentence, for interviews:** I built a Hindu calendar in Java that runs in the browser through TeaVM, with a Moon model learned by least-squares regression that stays within half an arcminute on 25 unseen years, and festival rules that match a published calendar on 23 of 25 dates in a held-out year and city.

---

*Not a substitute for your family's or temple's panchang. Ayanamsa: Lahiri. Months shown amanta with the purnimanta name alongside.*
