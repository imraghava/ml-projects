package io.github.imraghava.resolution

/** A tiny JSON writer (no dependencies, so the same code compiles for the JVM and the browser). */
object Json {
    class Obj : LinkedHashMap<String, Any?>() {
        override fun toString(): String = write(this, 0, 0)
        fun toString(indent: Int): String = write(this, indent, 0)
    }

    class Arr : ArrayList<Any?>() {
        override fun toString(): String = write(this, 0, 0)
    }

    fun obj() = Obj()
    fun arr() = Arr()

    fun str(s: String): String = buildString {
        append('"')
        for (ch in s) when (ch) {
            '"' -> append("\\\"")
            '\\' -> append("\\\\")
            '\n' -> append("\\n")
            else -> if (ch < ' ') append("\\u" + ch.code.toString(16).padStart(4, '0')) else append(ch)
        }
        append('"')
    }

    private fun num(d: Double): String {
        if (d.isNaN() || d.isInfinite()) return "null"
        if (d == kotlin.math.floor(d) && kotlin.math.abs(d) < 1e15) return d.toLong().toString() + ".0"
        return d.toString()
    }

    fun write(v: Any?, indent: Int, level: Int): String {
        val nl = if (indent > 0) "\n" + " ".repeat(indent * (level + 1)) else ""
        val end = if (indent > 0) "\n" + " ".repeat(indent * level) else ""
        val sep = if (indent > 0) ": " else ":"
        return when (v) {
            null -> "null"
            is String -> str(v)
            is Boolean -> v.toString()
            is Int -> v.toString()
            is Double -> num(v)
            is Map<*, *> -> if (v.isEmpty()) "{}" else
                v.entries.joinToString(",", "{", "$end}") { (k, x) -> nl + str(k.toString()) + sep + write(x, indent, level + 1) }
            is List<*> -> if (v.isEmpty()) "[]" else if (v.all { it !is Map<*, *> && it !is List<*> })
                v.joinToString(", ", "[", "]") { write(it, 0, 0) }
            else v.joinToString(",", "[", "$end]") { nl + write(it, indent, level + 1) }
            is DoubleArray -> v.joinToString(", ", "[", "]") { num(it) }
            else -> str(v.toString())
        }
    }
}
