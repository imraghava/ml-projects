package io.github.imraghava.resolution

import java.io.File
import kotlin.math.round

/**
 * Trains the "will this habit stick?" models and measures them honestly.
 *
 *   java -cp build/resolution.jar io.github.imraghava.resolution.TrainKt [outDir]
 *
 * Data (all synthetic, from Simulator.kt):
 *   train  8,000 people (seed 1)  -> 80% fit, 20% validation to pick the L2 penalty and the baseline threshold
 *   test   4,000 people (seed 2)  -> used once, for the numbers in the README
 *   shift  4,000 people (seed 3)  -> a "harder" world the model never saw: the buzz fades faster, more bad patches
 * One model per checkpoint (day 7, 14, 21, 28): it sees only the first d days of check-ins.
 * Writes reports/results.json, reports/RESULTS.md and src/common/TrainedModel.kt.
 */
val CHECKPOINTS = listOf(7, 14, 21, 28)
const val TRAIN_N = 8000
const val TEST_N = 4000
const val SEED_TRAIN = 1
const val SEED_TEST = 2
const val SEED_SHIFT = 3
val L2_GRID = listOf(0.1, 1.0, 10.0, 100.0)

fun r4(x: Double) = round(x * 10000) / 10000
fun r3(x: Double) = round(x * 1000) / 1000

fun main(args: Array<String>) {
    val root = File(if (args.isNotEmpty()) args[0] else ".")
    val all = Sim.population(TRAIN_N, SEED_TRAIN)
    val fitSet = all.subList(0, TRAIN_N * 4 / 5)
    val valSet = all.subList(TRAIN_N * 4 / 5, TRAIN_N)
    val test = Sim.population(TEST_N, SEED_TEST)
    val shift = Sim.population(TEST_N, SEED_SHIFT, World.HARDER)
    fun rate(l: List<Life>) = l.count { it.stuck }.toDouble() / l.size

    val json = Json.obj()
    json["data"] = Json.obj().apply {
        this["synthetic"] = true
        this["train"] = TRAIN_N; this["test"] = TEST_N; this["shift"] = TEST_N
        this["label"] = "habit done on at least ${Sim.LABEL_MIN} of days ${Sim.LABEL_FROM + 1}-${Sim.DAYS}"
        this["base_rate_train"] = r4(rate(all)); this["base_rate_test"] = r4(rate(test)); this["base_rate_shift"] = r4(rate(shift))
    }
    val models = mutableListOf<LogisticModel>()
    val rows = Json.arr()
    for (d in CHECKPOINTS) {
        val xf = fitSet.map { Features.of(it, d) }; val yf = fitSet.map { it.stuck }
        val xv = valSet.map { Features.of(it, d) }; val yv = valSet.map { it.stuck }
        // pick the L2 penalty on validation log loss
        val l2 = L2_GRID.minBy { l -> val m = Logistic.fit(xf, yf, l); Metrics.logLoss(xv.map(m::predict), yv) }
        val model = Logistic.fit(all.map { Features.of(it, d) }, all.map { it.stuck }, l2)
        models += model
        // baseline: "done on at least t of the days so far", t chosen for accuracy on the training set
        val trainRate = all.map { Features.of(it, d)[0] }
        val ys = all.map { it.stuck }
        val threshold = (0..d).map { it.toDouble() / d }
            .maxBy { t -> Metrics.accuracy(trainRate.map { it >= t }, ys) }
        val majority = rate(all) >= 0.5

        fun evaluate(set: List<Life>): Json.Obj {
            val x = set.map { Features.of(it, d) }
            val y = set.map { it.stuck }
            val p = x.map(model::predict)
            val r = x.map { it[0] }
            val base = rate(all)
            return Json.obj().apply {
                this["model"] = Json.obj().apply {
                    this["auc"] = r4(Metrics.auc(p, y)); this["accuracy"] = r4(Metrics.accuracy(p.map { it >= 0.5 }, y))
                    this["brier"] = r4(Metrics.brier(p, y)); this["log_loss"] = r4(Metrics.logLoss(p, y))
                }
                this["rate_rule"] = Json.obj().apply {
                    this["threshold_days"] = round(threshold * d).toInt()
                    this["auc"] = r4(Metrics.auc(r, y)); this["accuracy"] = r4(Metrics.accuracy(r.map { it >= threshold }, y))
                }
                this["majority"] = Json.obj().apply { this["accuracy"] = r4(Metrics.accuracy(y.map { majority }, y)) }
                this["base_rate_brier"] = r4(Metrics.brier(y.map { base }, y))
            }
        }
        rows += Json.obj().apply {
            this["day"] = d; this["l2"] = l2
            this["test"] = evaluate(test); this["shift"] = evaluate(shift)
            this["coefficients"] = Json.obj().apply { Features.NAMES.forEachIndexed { i, n -> this[n] = r4(model.weights[i]) } }
        }
    }
    json["checkpoints"] = rows

    // calibration of the day-21 model on the test set
    val m21 = models[CHECKPOINTS.indexOf(21)]
    val p21 = test.map { m21.predict(Features.of(it, 21)) }
    json["calibration_day21"] = Json.arr().apply {
        for (b in 0 until 5) {
            val lo = b / 5.0; val hi = (b + 1) / 5.0
            val idx = p21.indices.filter { p21[it] >= lo && (p21[it] < hi || b == 4) }
            if (idx.isEmpty()) continue
            this += Json.obj().apply {
                this["from"] = lo; this["to"] = hi; this["n"] = idx.size
                this["predicted"] = r4(idx.sumOf { p21[it] } / idx.size)
                this["actual"] = r4(idx.count { test[it].stuck }.toDouble() / idx.size)
            }
        }
    }

    // what a commitment device does in the simulator: the same 4,000 test people, same luck, with and without a stake
    val stake = 0.25
    fun replay(withStake: Double?) = (0 until TEST_N).count { i ->
        val rng = Rng(SEED_TEST * 1_000_003 + i)
        val p = Sim.person(rng)
        Sim.live(if (withStake == null) p else p.copy(stake = withStake), rng).stuck
    }.toDouble() / TEST_N
    json["commitment_effect"] = Json.obj().apply {
        this["people"] = TEST_N; this["stake"] = stake
        this["stuck_as_simulated"] = r4(replay(null)); this["stuck_no_one_committed"] = r4(replay(0.0))
        this["stuck_everyone_committed"] = r4(replay(stake))
    }

    // fixed answers the browser build must reproduce exactly (checked by scripts/smoke.mjs)
    val smokeHistory = "11011101110110"
    json["smoke"] = Json.obj().apply {
        this["history"] = smokeHistory
        this["chance"] = r3(models[CHECKPOINTS.indexOf(14)].predict(Features.of(smokeHistory.map { it == '1' }.toBooleanArray(), 14, 0, false)))
        this["simulate_did"] = Regex("\"did\":\"([01]+)\"").find(Api.simulate(0.8, 0.2, 5))!!.groupValues[1]
    }

    File(root, "reports").mkdirs()
    File(root, "src/common").mkdirs()
    File(root, "reports/results.json").writeText(json.toString(2) + "\n")
    File(root, "reports/RESULTS.md").writeText(markdown(json))
    File(root, "src/common/TrainedModel.kt").writeText(kotlinSource(models))
    println(markdown(json))
}

fun pct(x: Any?) = "%.1f%%".format((x as Double) * 100)
fun f3(x: Any?) = "%.3f".format(x as Double)

@Suppress("UNCHECKED_CAST")
fun markdown(j: Json.Obj): String = buildString {
    val data = j["data"] as Json.Obj
    appendLine("# Results (generated by Train.kt: do not edit)")
    appendLine()
    appendLine("All people are **simulated** (see Simulator.kt). Label: ${data["label"]}.")
    appendLine("Habits that stuck: ${pct(data["base_rate_train"])} train, ${pct(data["base_rate_test"])} test, ${pct(data["base_rate_shift"])} shifted world.")
    appendLine()
    appendLine("## Held-out test (${data["test"]} people)")
    appendLine()
    appendLine("| Checkpoint | Model AUC | Baseline AUC (days done) | Model accuracy | Baseline rule accuracy | Always \"won't stick\" | Model Brier | Base-rate Brier |")
    appendLine("|---|---|---|---|---|---|---|---|")
    for (row in j["checkpoints"] as Json.Arr) {
        row as Json.Obj
        val t = row["test"] as Json.Obj
        val m = t["model"] as Json.Obj; val r = t["rate_rule"] as Json.Obj
        appendLine("| day ${row["day"]} | ${f3(m["auc"])} | ${f3(r["auc"])} | ${pct(m["accuracy"])} | ${pct(r["accuracy"])} (≥ ${r["threshold_days"]} days) | ${pct((t["majority"] as Json.Obj)["accuracy"])} | ${f3(m["brier"])} | ${f3(t["base_rate_brier"])} |")
    }
    appendLine()
    appendLine("## Shifted world (${data["shift"]} people the model never saw: the buzz fades faster, more bad patches)")
    appendLine()
    appendLine("| Checkpoint | Model AUC | Baseline AUC | Model accuracy | Baseline rule accuracy | Model Brier | Base-rate Brier |")
    appendLine("|---|---|---|---|---|---|---|")
    for (row in j["checkpoints"] as Json.Arr) {
        row as Json.Obj
        val t = row["shift"] as Json.Obj
        val m = t["model"] as Json.Obj; val r = t["rate_rule"] as Json.Obj
        appendLine("| day ${row["day"]} | ${f3(m["auc"])} | ${f3(r["auc"])} | ${pct(m["accuracy"])} | ${pct(r["accuracy"])} | ${f3(m["brier"])} | ${f3(t["base_rate_brier"])} |")
    }
    appendLine()
    appendLine("## Calibration, day-21 model, test set")
    appendLine()
    appendLine("| Predicted chance | Habits | Average prediction | Actually stuck |")
    appendLine("|---|---|---|---|")
    for (b in j["calibration_day21"] as Json.Arr) {
        b as Json.Obj
        appendLine("| ${"%.0f".format((b["from"] as Double) * 100)}-${"%.0f".format((b["to"] as Double) * 100)}% | ${b["n"]} | ${pct(b["predicted"])} | ${pct(b["actual"])} |")
    }
    appendLine()
    val c = j["commitment_effect"] as Json.Obj
    appendLine("## Commitment device, inside the simulator (not a finding about real people)")
    appendLine()
    appendLine("Same ${c["people"]} people, same days: ${pct(c["stuck_no_one_committed"])} stick with no commitment, ${pct(c["stuck_everyone_committed"])} if everyone adds a stake of ${c["stake"]}.")
}

fun kotlinSource(models: List<LogisticModel>): String = buildString {
    fun arr(a: DoubleArray) = a.joinToString(", ", "doubleArrayOf(", ")") { it.toString() }
    appendLine("package io.github.imraghava.resolution")
    appendLine()
    appendLine("// Generated by Train.kt from simulated data: do not edit. Features: ${Features.NAMES.joinToString()}")
    appendLine("object TrainedModel {")
    appendLine("    val CHECKPOINTS = intArrayOf(${CHECKPOINTS.joinToString()})")
    appendLine("    val MODELS = listOf(")
    for (m in models) appendLine("        LogisticModel(${arr(m.mean)}, ${arr(m.sd)}, ${arr(m.weights)}, ${m.bias}),")
    appendLine("    )")
    appendLine("}")
}
