package io.github.imraghava.resolution

import kotlin.system.exitProcess
import kotlin.test.assertEquals
import kotlin.test.assertTrue

/**
 * Unit tests, run with kotlin.test assertions and a tiny runner (no JUnit download needed):
 *   java -cp build/resolution.jar:$KOTLIN_HOME/lib/kotlin-stdlib.jar:$KOTLIN_HOME/lib/kotlin-test.jar io.github.imraghava.resolution.TestsKt
 */
val TESTS: List<Pair<String, () -> Unit>> = listOf(
    "random numbers repeat for a seed and stay in [0, 1)" to {
        val a = Rng(42); val b = Rng(42)
        val xs = List(1000) { a.next() }
        assertEquals(xs, List(1000) { b.next() })
        assertTrue(xs.all { it >= 0 && it < 1 })
        assertTrue(xs.average() in 0.45..0.55)
        // a known value, so the browser build can be checked against the JVM (see scripts/smoke.mjs)
        assertEquals(-1601705229, Rng(1).nextInt())  // same as the reference JavaScript mulberry32(1)
    },
    "features of a hand-made history" to {
        // Mon start: done Mon Tue, miss Wed Thu, done Fri, miss Sat, done Sun
        val did = "1100101".map { it == '1' }.toBooleanArray()
        val f = Features.of(did, 7, 0, committed = true)
        val n = Features.NAMES
        assertEquals(4.0 / 7, f[n.indexOf("rate")], 1e-12)
        assertEquals(1 / 7.0, f[n.indexOf("streak")], 1e-12)
        assertEquals(2 / 7.0, f[n.indexOf("longest")], 1e-12)
        assertEquals(1.0, f[n.indexOf("doubleMiss")], 1e-12)       // one double miss in 7 days = 1 per week
        assertEquals(3 / 5.0 - 1 / 2.0, f[n.indexOf("weekendGap")], 1e-12)
        assertEquals(1.0, f[n.indexOf("committed")])
        assertEquals(0.0, f[n.indexOf("trend")])
    },
    "trend compares the last week with the first" to {
        val did = ("1111111" + "0000000").map { it == '1' }.toBooleanArray()
        val f = Features.of(did, 14, 0, false)
        assertEquals(-1.0, f[Features.NAMES.indexOf("trend")], 1e-12)
        assertEquals(0.0, f[Features.NAMES.indexOf("streak")])
    },
    "logistic regression recovers known weights" to {
        val rng = Rng(7)
        val x = List(20000) { doubleArrayOf(rng.gauss(), rng.gauss()) }
        val y = x.map { rng.next() < sigmoid(-0.5 + 1.5 * it[0] - 1.0 * it[1]) }
        val m = Logistic.fit(x, y, l2 = 0.0)
        // standardized weights: divide back by the feature sd (about 1)
        assertEquals(1.5, m.weights[0] / m.sd[0], 0.1)
        assertEquals(-1.0, m.weights[1] / m.sd[1], 0.1)
        assertEquals(-0.5, m.bias - m.weights[0] * m.mean[0] / m.sd[0] - m.weights[1] * m.mean[1] / m.sd[1], 0.1)
    },
    "AUC on a small known case, with ties" to {
        assertEquals(1.0, Metrics.auc(listOf(0.1, 0.2, 0.8, 0.9), listOf(false, false, true, true)))
        assertEquals(0.0, Metrics.auc(listOf(0.9, 0.8, 0.2, 0.1), listOf(false, false, true, true)))
        assertEquals(0.875, Metrics.auc(listOf(0.1, 0.5, 0.5, 0.9), listOf(false, false, true, true)), 1e-12)
    },
    "the simulator: less present bias and a commitment device both help" to {
        fun share(beta: Double, stake: Double) = (0 until 1500).count { i ->
            val rng = Rng(900_000 + i)
            Sim.live(Sim.person(rng).copy(beta = beta, stake = stake), rng).stuck
        } / 1500.0
        assertTrue(share(0.9, 0.0) > share(0.4, 0.0) + 0.1)
        assertTrue(share(0.5, 0.3) > share(0.5, 0.0) + 0.1)
    },
    "habit strength rises with repetition and stays in [0, 1]" to {
        val rng = Rng(3)
        val p = Sim.person(rng).copy(beta = 1.0, benefit = 5.0)
        val life = Sim.live(p, rng)
        assertTrue(life.did.all { it })
        assertTrue(life.strength.toList().zipWithNext().all { (a, b) -> b > a })
        assertTrue(life.strength.last() in 0.8..1.0)
        assertTrue(life.stuck)
    },
    "the trained model beats the days-done baseline on held-out people" to {
        val test = Sim.population(2000, 12345)
        val y = test.map { it.stuck }
        for ((i, d) in TrainedModel.CHECKPOINTS.withIndex()) {
            val x = test.map { Features.of(it, d) }
            val p = x.map(TrainedModel.MODELS[i]::predict)
            assertTrue(p.all { it in 0.0..1.0 })
            val model = Metrics.auc(p, y)
            val baseline = Metrics.auc(x.map { it[0] }, y)
            assertTrue(model > baseline, "day $d: model $model vs baseline $baseline")
            assertTrue(model > 0.75, "day $d: AUC $model")
        }
    },
    "later checkpoints are at least as good as earlier ones" to {
        val test = Sim.population(2000, 999)
        val y = test.map { it.stuck }
        val aucs = TrainedModel.CHECKPOINTS.mapIndexed { i, d ->
            Metrics.auc(test.map { TrainedModel.MODELS[i].predict(Features.of(it, d)) }, y)
        }
        assertTrue(aucs.zipWithNext().all { (a, b) -> b >= a - 0.005 }, aucs.toString())
    },
    "predict: too few days asks for more, a strong start scores higher than a weak one" to {
        assertTrue(Api.predict("1101", 0, false).contains("\"needMore\":3"))
        val strong = Api.predict("11111111111111", 0, false)
        val weak = Api.predict("10010001000100", 0, false)
        fun chance(s: String) = Regex("\"chance\":([0-9.]+)").find(s)!!.groupValues[1].toDouble()
        assertTrue(chance(strong) > chance(weak) + 0.3, "$strong / $weak")
        assertTrue(strong.contains("\"checkpoint\":14"))
        assertTrue(strong.contains("\"reasons\":["))
        val done = Api.predict("1".repeat(70), 0, false)
        assertTrue(done.contains("\"finished\":true") && done.contains("\"stuck\":true"))
    },
    "JSON writer escapes strings" to {
        val o = Json.obj(); o["a"] = "say \"hi\"\n"; o["b"] = listOf(1, 2); o["c"] = 0.5
        assertEquals("{\"a\":\"say \\\"hi\\\"\\n\",\"b\":[1, 2],\"c\":0.5}", o.toString())
    },
)

fun main() {
    var failed = 0
    for ((name, test) in TESTS) {
        try {
            test(); println("  ok   $name")
        } catch (e: Throwable) {
            failed++; println("  FAIL $name: ${e.message}")
        }
    }
    println("${TESTS.size - failed} of ${TESTS.size} tests passed")
    if (failed > 0) exitProcess(1)
}
