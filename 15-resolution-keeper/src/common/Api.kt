package io.github.imraghava.resolution

import kotlin.math.round

/** What the web page calls. Every function takes plain values and returns a JSON string. */
object Api {
    private fun r3(x: Double) = round(x * 1000) / 1000

    private fun parse(history: String) = BooleanArray(history.length) { history[it] == '1' }

    /**
     * The chance a habit is still going in week 10, from its check-ins so far.
     * [history] is one character per day since the habit started: '1' done, '0' missed.
     */
    fun predict(history: String, startDow: Int, committed: Boolean): String {
        val did = parse(history)
        val days = did.size
        val out = Json.obj()
        out["days"] = days
        var streak = 0
        for (i in days - 1 downTo 0) if (did[i]) streak++ else break
        out["streak"] = streak
        out["done"] = did.count { it }
        if (days >= Sim.DAYS) {
            out["finished"] = true
            out["stuck"] = Sim.stuck(did)
        }
        val cp = TrainedModel.CHECKPOINTS.lastOrNull { it <= days }
        if (cp == null) {
            out["needMore"] = TrainedModel.CHECKPOINTS[0] - days
            return out.toString()
        }
        val model = TrainedModel.MODELS[TrainedModel.CHECKPOINTS.indexOf(cp)]
        val x = Features.of(did, cp, startDow, committed)
        out["checkpoint"] = cp
        out["chance"] = r3(model.predict(x))
        val push = model.contributions(x)
        out["reasons"] = Json.arr().apply {
            for (i in push.indices.sortedByDescending { kotlin.math.abs(push[it]) }.take(3)) {
                this += Json.obj().apply {
                    this["feature"] = Features.NAMES[i]
                    this["label"] = Features.LABELS[Features.NAMES[i]]
                    this["value"] = r3(x[i])
                    this["push"] = r3(push[i])
                }
            }
        }
        return out.toString()
    }

    private fun lifeJson(life: Life) = Json.obj().apply {
        this["did"] = life.did.joinToString("") { if (it) "1" else "0" }
        this["strength"] = life.strength.map { r3(it) }
        this["cost"] = life.cost.map { r3(it) }
        this["stuck"] = life.stuck
        this["daysDone"] = life.did.count { it }
    }

    /** One simulated person with the given present bias and commitment stake; everything else comes from [seed]. */
    fun simulate(beta: Double, stake: Double, seed: Int): String {
        val rng = Rng(seed)
        val p = Sim.person(rng).copy(beta = beta, stake = stake)
        return lifeJson(Sim.live(p, rng)).toString()
    }

    /** Share of [n] simulated people who stick, for each present bias 0.3..1.0, with and without a stake. */
    fun cohort(stake: Double, n: Int, seed: Int): String {
        val betas = (3..10).map { it / 10.0 }
        fun share(beta: Double, s: Double) = (0 until n).count { i ->
            val rng = Rng(seed * 7919 + i)
            Sim.live(Sim.person(rng).copy(beta = beta, stake = s), rng).stuck
        }.toDouble() / n
        return Json.obj().apply {
            this["beta"] = betas
            this["without"] = betas.map { r3(share(it, 0.0)) }
            this["with"] = betas.map { r3(share(it, stake)) }
            this["n"] = n
        }.toString()
    }

    /** Re-trains the day-21 model from scratch on [n] fresh simulated people and tests it on n/2 others. */
    fun trainAgain(n: Int, seed: Int): String {
        val train = Sim.population(n, seed)
        val test = Sim.population(n / 2, seed + 1)
        val d = 21
        val model = Logistic.fit(train.map { Features.of(it, d) }, train.map { it.stuck })
        val x = test.map { Features.of(it, d) }
        val y = test.map { it.stuck }
        val p = x.map(model::predict)
        return Json.obj().apply {
            this["train"] = n; this["test"] = n / 2
            this["auc"] = r3(Metrics.auc(p, y))
            this["baselineAuc"] = r3(Metrics.auc(x.map { it[0] }, y))
            this["accuracy"] = r3(Metrics.accuracy(p.map { it >= 0.5 }, y))
            this["stuckShare"] = r3(y.count { it }.toDouble() / y.size)
            this["weights"] = Json.obj().apply { Features.NAMES.forEachIndexed { i, f -> this[f] = r3(model.weights[i]) } }
        }.toString()
    }

    fun modelInfo(): String = Json.obj().apply {
        this["checkpoints"] = TrainedModel.CHECKPOINTS.toList()
        this["features"] = Features.NAMES.map { Features.LABELS[it] }
        this["weights21"] = TrainedModel.MODELS[2].weights.map { r3(it) }
    }.toString()
}
