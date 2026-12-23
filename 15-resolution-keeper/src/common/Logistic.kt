package io.github.imraghava.resolution

import kotlin.math.abs
import kotlin.math.exp
import kotlin.math.ln
import kotlin.math.sqrt

/** A fitted logistic regression on standardized features: P(stick) = sigmoid(bias + sum w_i * (x_i - mean_i) / sd_i). */
class LogisticModel(val mean: DoubleArray, val sd: DoubleArray, val weights: DoubleArray, val bias: Double) {
    fun logit(x: DoubleArray): Double {
        var z = bias
        for (i in x.indices) z += weights[i] * (x[i] - mean[i]) / sd[i]
        return z
    }

    fun predict(x: DoubleArray): Double = sigmoid(logit(x))

    /** Each feature's push on the log-odds, compared with an average person. */
    fun contributions(x: DoubleArray): DoubleArray = DoubleArray(x.size) { weights[it] * (x[it] - mean[it]) / sd[it] }
}

fun sigmoid(z: Double): Double = if (z >= 0) 1 / (1 + exp(-z)) else exp(z).let { it / (1 + it) }

object Logistic {
    /**
     * Fits by Newton's method (iteratively reweighted least squares) with an L2 penalty [l2] on the weights
     * (not the bias). Converges in a handful of steps for a few features, and is fully deterministic.
     */
    fun fit(x: List<DoubleArray>, y: List<Boolean>, l2: Double = 1.0, iterations: Int = 25): LogisticModel {
        val n = x.size
        val k = x[0].size
        val mean = DoubleArray(k) { j -> x.sumOf { it[j] } / n }
        val sd = DoubleArray(k) { j ->
            val s = sqrt(x.sumOf { (it[j] - mean[j]) * (it[j] - mean[j]) } / n)
            if (s < 1e-9) 1.0 else s
        }
        val z = x.map { row -> DoubleArray(k + 1) { j -> if (j == 0) 1.0 else (row[j - 1] - mean[j - 1]) / sd[j - 1] } }
        val beta = DoubleArray(k + 1)
        repeat(iterations) {
            val grad = DoubleArray(k + 1)
            val hess = Array(k + 1) { DoubleArray(k + 1) }
            for (i in 0 until n) {
                val zi = z[i]
                var eta = 0.0
                for (j in 0..k) eta += beta[j] * zi[j]
                val p = sigmoid(eta)
                val r = (if (y[i]) 1.0 else 0.0) - p
                val w = p * (1 - p)
                for (a in 0..k) {
                    grad[a] += r * zi[a]
                    val wa = w * zi[a]
                    for (b in a..k) hess[a][b] += wa * zi[b]
                }
            }
            for (a in 0..k) for (b in 0 until a) hess[a][b] = hess[b][a]
            for (a in 1..k) { grad[a] -= l2 * beta[a]; hess[a][a] += l2 }
            val step = solve(hess, grad)
            var biggest = 0.0
            for (j in 0..k) { beta[j] += step[j]; biggest = maxOf(biggest, abs(step[j])) }
            if (biggest < 1e-10) return LogisticModel(mean, sd, beta.copyOfRange(1, k + 1), beta[0])
        }
        return LogisticModel(mean, sd, beta.copyOfRange(1, k + 1), beta[0])
    }

    /** Gaussian elimination with partial pivoting. */
    fun solve(a0: Array<DoubleArray>, b0: DoubleArray): DoubleArray {
        val n = b0.size
        val a = Array(n) { a0[it].copyOf() }
        val b = b0.copyOf()
        for (c in 0 until n) {
            var p = c
            for (r in c + 1 until n) if (abs(a[r][c]) > abs(a[p][c])) p = r
            val tmp = a[c]; a[c] = a[p]; a[p] = tmp
            val tb = b[c]; b[c] = b[p]; b[p] = tb
            for (r in c + 1 until n) {
                val f = a[r][c] / a[c][c]
                for (j in c until n) a[r][j] -= f * a[c][j]
                b[r] -= f * b[c]
            }
        }
        val x = DoubleArray(n)
        for (r in n - 1 downTo 0) {
            var s = b[r]
            for (j in r + 1 until n) s -= a[r][j] * x[j]
            x[r] = s / a[r][r]
        }
        return x
    }
}

object Metrics {
    /** Area under the ROC curve: the chance a random habit that stuck scores above one that didn't (ties count half). */
    fun auc(score: List<Double>, y: List<Boolean>): Double {
        val idx = score.indices.sortedBy { score[it] }
        val ranks = DoubleArray(score.size)
        var i = 0
        while (i < idx.size) {
            var j = i
            while (j + 1 < idx.size && score[idx[j + 1]] == score[idx[i]]) j++
            val r = (i + j) / 2.0 + 1
            for (m in i..j) ranks[idx[m]] = r
            i = j + 1
        }
        val pos = y.count { it }
        val neg = y.size - pos
        if (pos == 0 || neg == 0) return 0.5
        var sum = 0.0
        for (m in y.indices) if (y[m]) sum += ranks[m]
        return (sum - pos * (pos + 1) / 2.0) / (pos.toDouble() * neg)
    }

    fun accuracy(pred: List<Boolean>, y: List<Boolean>): Double = pred.indices.count { pred[it] == y[it] }.toDouble() / y.size

    fun brier(p: List<Double>, y: List<Boolean>): Double =
        p.indices.sumOf { val t = if (y[it]) 1.0 else 0.0; (p[it] - t) * (p[it] - t) } / y.size

    fun logLoss(p: List<Double>, y: List<Boolean>): Double =
        -p.indices.sumOf { val q = p[it].coerceIn(1e-12, 1 - 1e-12); if (y[it]) ln(q) else ln(1 - q) } / y.size
}
