package commons

/** Mulberry32 random numbers on 32-bit integers, so the JVM and Scala.js (the browser) give exactly the same stream. */
final class Rng(seed: Int):
  private var s: Int = seed

  def nextInt(): Int =
    s += 0x6d2b79f5
    var t = s
    t = (t ^ (t >>> 15)) * (t | 1)
    t ^= t + (t ^ (t >>> 7)) * (t | 61)
    t ^ (t >>> 14)

  /** Uniform in [0, 1). */
  def next(): Double = (nextInt().toLong & 0xffffffffL).toDouble / 4294967296.0

  /** Uniform integer in [0, n). */
  def below(n: Int): Int = math.min(n - 1, (next() * n).toInt)

/** Number formatting that is identical on the JVM and in Scala.js (Double.toString is not). */
object Num:
  def fmt(x: Double, decimals: Int): String =
    if x.isNaN then "null"
    else
      val scale = math.pow(10, decimals)
      val r = math.round(math.abs(x) * scale)
      val neg = x < 0 && r != 0
      val whole = r / scale.toLong
      val frac = r % scale.toLong
      val f = if decimals == 0 then "" else "." + frac.toString.reverse.padTo(decimals, '0').reverse
      (if neg then "-" else "") + whole.toString + f

  def round(x: Double, decimals: Int): Double =
    val scale = math.pow(10, decimals)
    math.round(x * scale) / scale

/** A tiny JSON writer (no libraries), used for the reports and for talking to the page. */
object Json:
  sealed trait V
  final case class N(x: Double, decimals: Int = 4) extends V
  final case class I(x: Long) extends V
  final case class S(x: String) extends V
  final case class B(x: Boolean) extends V
  final case class A(xs: Seq[V]) extends V
  final case class O(kv: Seq[(String, V)]) extends V

  def str(s: String): String =
    val b = new StringBuilder("\"")
    s.foreach {
      case '"'  => b ++= "\\\""
      case '\\' => b ++= "\\\\"
      case '\n' => b ++= "\\n"
      case c    => b += c
    }
    b += '"'
    b.toString

  def write(v: V, indent: Int = -1, level: Int = 0): String =
    val nl = if indent < 0 then "" else "\n" + " " * (indent * (level + 1))
    val end = if indent < 0 then "" else "\n" + " " * (indent * level)
    val sep = if indent < 0 then "," else ","
    v match
      case N(x, d) => Num.fmt(x, d).replaceAll("^(-?\\d+)\\.(\\d*?)0+$", "$1.$2").stripSuffix(".")
      case I(x)    => x.toString
      case S(x)    => str(x)
      case B(x)    => x.toString
      case A(xs) =>
        if xs.isEmpty then "[]"
        else if xs.forall(x => x.isInstanceOf[N] || x.isInstanceOf[I]) then xs.map(write(_)).mkString("[", ", ", "]")
        else xs.map(x => nl + write(x, indent, level + 1)).mkString("[", sep, end + "]")
      case O(kv) =>
        if kv.isEmpty then "{}"
        else
          val colon = if indent < 0 then ":" else ": "
          kv.map((k, x) => nl + str(k) + colon + write(x, indent, level + 1)).mkString("{", sep, end + "}")
