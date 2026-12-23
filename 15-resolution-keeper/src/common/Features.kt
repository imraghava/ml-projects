package io.github.imraghava.resolution

/**
 * What the model sees: only the check-in history of the first [days] days, the weekday it started,
 * and whether a commitment device is in place. Nothing hidden about the person (beta, cost...) is used.
 */
object Features {
    val NAMES = listOf(
        "rate",          // share of days done
        "lastWeek",      // share of the last 7 days done
        "trend",         // last week minus first week
        "streak",        // current streak, in weeks
        "longest",       // longest streak, in weeks
        "doubleMiss",    // times two days in a row were missed, per week
        "weekendGap",    // weekday rate minus weekend rate
        "committed",     // 1 if a commitment device is in place
    )
    val LABELS = mapOf(
        "rate" to "days done so far",
        "lastWeek" to "days done in the last week",
        "trend" to "trend: last week vs first week",
        "streak" to "current streak",
        "longest" to "longest streak",
        "doubleMiss" to "missed two days in a row",
        "weekendGap" to "weekends slipping",
        "committed" to "commitment device",
    )

    fun of(did: BooleanArray, days: Int, startDow: Int, committed: Boolean): DoubleArray {
        require(days in 1..did.size) { "need $days days, have ${did.size}" }
        val d = (0 until days).map { did[it] }
        val done = d.count { it }
        val wk = minOf(7, days)
        val first = d.take(wk).count { it }.toDouble() / wk
        val last = d.takeLast(wk).count { it }.toDouble() / wk
        var streak = 0
        for (i in days - 1 downTo 0) if (d[i]) streak++ else break
        var longest = 0
        var run = 0
        for (x in d) { run = if (x) run + 1 else 0; if (run > longest) longest = run }
        var doubles = 0
        for (i in 1 until days) if (!d[i] && !d[i - 1]) doubles++
        var wkDone = 0; var wkN = 0; var weDone = 0; var weN = 0
        for (i in 0 until days) {
            val weekend = (startDow + i) % 7 >= 5
            if (weekend) { weN++; if (d[i]) weDone++ } else { wkN++; if (d[i]) wkDone++ }
        }
        val gap = if (wkN > 0 && weN > 0) wkDone.toDouble() / wkN - weDone.toDouble() / weN else 0.0
        return doubleArrayOf(
            done.toDouble() / days,
            last,
            last - first,
            streak / 7.0,
            longest / 7.0,
            doubles * 7.0 / days,
            gap,
            if (committed) 1.0 else 0.0,
        )
    }

    fun of(life: Life, days: Int): DoubleArray =
        of(life.did, days, life.person.startDow, life.person.stake > 0)
}
