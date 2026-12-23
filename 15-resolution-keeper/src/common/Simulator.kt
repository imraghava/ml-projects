package io.github.imraghava.resolution

import kotlin.math.exp

/**
 * A simulated person keeping a daily New Year resolution: the game between "today you" and "future you".
 *
 * Every day, today-you compares the cost of doing the habit with what it's worth. Future-you gets the
 * benefit, but today-you only counts a fraction [beta] of it (present bias, the beta-delta model of
 * Laibson 1997). The early buzz of a fresh start adds [novelty], which fades over [noveltyDays].
 * Each repetition builds habit strength, which makes the habit cheaper (more automatic); each skip lets
 * it decay. A commitment device (a pledge to a friend, money on the line) adds [stake] to doing it today.
 *
 * Everything here is synthetic: the rules and ranges are mine, loosely based on published findings
 * (habit strength rises on a curve that levels off after roughly two months, Lally et al. 2010).
 * The model trained on these people learns this simulator, not real humans.
 */
data class Person(
    val beta: Double,          // how much today-you values future-you's benefit (0..1)
    val benefit: Double,       // future benefit of one day's habit
    val cost: Double,          // effort cost of the habit before it is automatic
    val novelty: Double,       // extra motivation on day 1 from the fresh start
    val noveltyDays: Double,   // how fast the fresh-start buzz fades (e-folding time, days)
    val learn: Double,         // habit strength gained per repetition
    val decay: Double,         // habit strength lost per skipped day
    val weekend: Double,       // cost multiplier on Saturday and Sunday
    val noise: Double,         // day-to-day mood and schedule noise
    val disruptP: Double,      // chance per day that a bad patch starts (travel, illness)
    val stake: Double,         // commitment device: extra reason to do it today (0 = none)
    val startDow: Int,         // weekday of day 1 (0 = Monday)
)

class Life(val person: Person, val did: BooleanArray, val strength: DoubleArray, val cost: DoubleArray) {
    /** The label: the habit is still going in week 10 (done on at least 5 of days 64-70). */
    val stuck: Boolean get() = Sim.stuck(did)
}

/** A family of simulated people. HARDER is used only as a shifted test: the buzz fades faster and life gets in the way more. */
class World(val name: String, val noveltyDays: ClosedFloatingPointRange<Double>,
            val disrupt: ClosedFloatingPointRange<Double>, val pledgeShare: Double) {
    companion object {
        val STANDARD = World("standard", 8.0..35.0, 0.005..0.03, 0.25)
        val HARDER = World("harder", 4.0..15.0, 0.02..0.06, 0.25)
    }
}

object Sim {
    const val DAYS = 70
    const val LABEL_FROM = 63   // days 64..70 (0-based 63..69)
    const val LABEL_MIN = 5

    fun stuck(did: BooleanArray): Boolean = (LABEL_FROM until DAYS).count { did[it] } >= LABEL_MIN

    fun person(rng: Rng, world: World = World.STANDARD): Person {
        val pledged = rng.next() < world.pledgeShare
        return Person(
            beta = rng.uniform(0.3, 1.0),
            benefit = 0.6 * exp(0.3 * rng.gauss()),
            cost = exp(0.3 * rng.gauss()),
            novelty = rng.uniform(0.4, 1.4),
            noveltyDays = rng.uniform(world.noveltyDays.start, world.noveltyDays.endInclusive),
            learn = rng.uniform(0.03, 0.10),
            decay = rng.uniform(0.02, 0.10),
            weekend = rng.uniform(0.7, 1.8),
            noise = rng.uniform(0.2, 0.6),
            disruptP = rng.uniform(world.disrupt.start, world.disrupt.endInclusive),
            stake = if (pledged) rng.uniform(0.1, 0.4) else 0.0,
            startDow = rng.below(7),
        )
    }

    /** Lives [DAYS] days of one person. Pass the same [rng] seed to replay the same days with a different person. */
    fun live(p: Person, rng: Rng): Life {
        val did = BooleanArray(DAYS)
        val strength = DoubleArray(DAYS)
        val costs = DoubleArray(DAYS)
        var h = 0.0
        var disrupted = 0
        var benefit = p.benefit
        for (t in 0 until DAYS) {
            val dow = (p.startDow + t) % 7
            // draw every random number every day, so replays with a different stake see the same luck
            val startsBadPatch = rng.next() < p.disruptP
            val patchLength = 2 + rng.below(5)
            val shock = exp(p.noise * rng.gauss())
            benefit *= exp(0.06 * rng.gauss())  // how much the goal matters drifts: new job, new priorities
            if (disrupted > 0) disrupted-- else if (startsBadPatch) disrupted = patchLength
            var cost = p.cost * (1 - 0.75 * h) * shock
            if (dow >= 5) cost *= p.weekend
            if (disrupted > 0) cost *= 2.2
            val worth = p.beta * benefit + p.novelty * exp(-t / p.noveltyDays) + p.stake
            did[t] = worth > cost
            h = if (did[t]) h + p.learn * (1 - h) else h * (1 - p.decay)
            strength[t] = h
            costs[t] = cost
        }
        return Life(p, did, strength, costs)
    }

    /** A population: person i uses its own seed, so a population is reproducible person by person. */
    fun population(n: Int, seed: Int, world: World = World.STANDARD): List<Life> =
        (0 until n).map { i ->
            val rng = Rng(seed * 1_000_003 + i)
            live(person(rng, world), rng)
        }
}
