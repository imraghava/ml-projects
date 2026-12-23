package io.github.imraghava.resolution

import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.ln
import kotlin.math.sqrt

/**
 * Mulberry32: a small, fast random number generator. It uses only 32-bit Int arithmetic, so the
 * same seed gives the same numbers on the JVM (training) and in the browser (Kotlin/JS).
 */
class Rng(seed: Int) {
    private var state = seed

    fun nextInt(): Int {
        state += 0x6D2B79F5
        var t = state
        t = (t xor (t ushr 15)) * (t or 1)
        t = (t + ((t xor (t ushr 7)) * (t or 61))) xor t
        return t xor (t ushr 14)
    }

    /** Uniform in [0, 1). */
    fun next(): Double = (nextInt() ushr 1).toDouble() / 2147483648.0

    fun uniform(lo: Double, hi: Double): Double = lo + (hi - lo) * next()

    fun below(n: Int): Int = (next() * n).toInt().coerceAtMost(n - 1)

    /** Standard normal (Box-Muller). */
    fun gauss(): Double {
        val u = 1.0 - next()
        return sqrt(-2.0 * ln(u)) * cos(2.0 * PI * next())
    }
}
