package commons

/** The lake, the fishers and their costs. Every number here is made up for the simulation (see the README). */
object World:
  val Fishers = 5
  val MaxBoats = 3 // each fisher sends 0, 1, 2 or 3 boats a season
  val Seasons = 50
  val Capacity = 100.0 // the most fish (tonnes) the lake can hold
  val Growth = 0.5 // logistic growth rate: the lake regrows fastest at half full
  val CatchPerBoat = 0.04 // one boat catches 4% of the fish in the lake in a season
  val Price = 1.0 // per tonne
  val BoatCost = 0.3 // per boat per season: a boat pays for itself while the lake holds more than 7.5 tonnes
  val CollapseBelow = 10.0 // fewer fish than this after a season and the stock can't recover
  val ShockLow = 0.6 // regrowth each season is multiplied by a random number between these two
  val ShockHigh = 1.4
  val BoatLimit = 1 // the monitored rule: each fisher may send one boat
  val InspectChance = 0.5 // chance a fisher's boats are inspected in a season
  val StartLow = 40.0 // a lake starts with between 40 and 100 tonnes
  val StartHigh = 100.0

/** A rule for the lake. `param` means: quota = share of the fish that may be caught this season; tax = tax per tonne
  * landed; fines = fine per boat over the one-boat limit (if inspected); closure = no fishing while the lake holds
  * fewer tonnes than this. Taxes and fines are shared out equally among the fishers, so they move money, not fish.
  */
final case class Rule(kind: String, param: Double):
  def label: String = kind match
    case "open"    => "Open access (no rules)"
    case "quota"   => s"Catch quota: ${Num.fmt(param * 100, 0)}% of the fish a season"
    case "tax"     => s"Landing tax: ${Num.fmt(param, 2)} per tonne"
    case "fines"   => s"One boat each, inspected, fine ${Num.fmt(param, 1)} per extra boat"
    case "closure" => s"Closed season below ${Num.fmt(param, 0)} tonnes"
    case other     => other

object Rule:
  val Open = Rule("open", 0)
  val Kinds = List("open", "quota", "tax", "fines", "closure")

  /** The candidate settings the rule finder tries for each kind of rule. */
  val Candidates: Map[String, List[Double]] = Map(
    "open" -> List(0.0),
    "quota" -> List(0.10, 0.15, 0.20, 0.25, 0.30, 0.40),
    "tax" -> List(0.1, 0.2, 0.3, 0.4, 0.5, 0.6),
    "fines" -> List(0.5, 1.0, 2.0, 4.0, 8.0),
    "closure" -> List(20.0, 30.0, 40.0, 50.0, 60.0),
  )

/** What happened in one season. */
final case class Season(
    stockBefore: Double,
    boats: Array[Int],
    catches: Array[Double],
    profits: Array[Double],
    fined: Array[Boolean],
    closed: Boolean,
    totalCatch: Double,
    stockAfter: Double,
    collapsed: Boolean,
)

object Lake:
  import World.*

  def startStock(rng: Rng): Double = StartLow + (StartHigh - StartLow) * rng.next()

  /** One season: the fishers send `wanted` boats, the rule is applied, the fish regrow. Always draws the same random
    * numbers in the same order (one inspection draw per fisher, then one growth shock), whatever the rule, so
    * different rules and fishers can be compared on exactly the same luck.
    */
  def season(stock: Double, wanted: Array[Int], rule: Rule, rng: Rng): Season =
    val n = wanted.length
    val inspected = Array.tabulate(n)(_ => rng.next() < InspectChance)
    val shock = ShockLow + (ShockHigh - ShockLow) * rng.next()
    val closed = rule.kind == "closure" && stock < rule.param
    val boats = Array.tabulate(n)(i => if closed then 0 else math.max(0, math.min(MaxBoats, wanted(i))))
    val share = if rule.kind == "quota" then rule.param * stock / n else Double.MaxValue
    val catches = Array.tabulate(n)(i => math.min(CatchPerBoat * stock * boats(i), share))
    val total = catches.sum
    val tax = if rule.kind == "tax" then rule.param else 0.0
    val fined = Array.tabulate(n)(i => rule.kind == "fines" && inspected(i) && boats(i) > BoatLimit)
    val fines = Array.tabulate(n)(i => if fined(i) then rule.param * (boats(i) - BoatLimit) else 0.0)
    val rebate = (tax * total + fines.sum) / n
    val profits = Array.tabulate(n)(i => (Price - tax) * catches(i) - BoatCost * boats(i) - fines(i) + rebate)
    val escaped = stock - total
    val after = escaped + Growth * escaped * (1 - escaped / Capacity) * shock
    Season(stock, boats, catches, profits, fined, closed, total, after, after < CollapseBelow)
