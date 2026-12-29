package commons

import World.*

/** How a fisher decides how many boats to send. */
trait Policy:
  def boats(fisher: Int, stock: Double, rule: Rule): Int

/** Baseline 1: the myopic fisher. Sends the number of boats that makes the most money this season for itself,
  * counting the rule's quota, tax and expected fine, and ignoring what that does to next year's fish.
  */
object Greedy extends Policy:
  def boats(fisher: Int, stock: Double, rule: Rule): Int =
    var best, bestB = -1.0
    for b <- 0 to MaxBoats do
      val share = if rule.kind == "quota" then rule.param * stock / Fishers else Double.MaxValue
      val caught = math.min(CatchPerBoat * stock * b, share)
      val tax = if rule.kind == "tax" then rule.param else 0.0
      val fine = if rule.kind == "fines" then InspectChance * rule.param * math.max(0, b - BoatLimit) else 0.0
      val v = (Price - tax) * caught - BoatCost * b - fine
      if v > best + 1e-12 then
        best = v
        bestB = b
    bestB.toInt

/** Baseline 2: everyone keeps an unwritten promise to send one boat (5 boats in all, close to the effort that gives
  * the most fish year after year). Nobody checks; it is the "if only everyone behaved" reference.
  */
object OneBoat extends Policy:
  def boats(fisher: Int, stock: Double, rule: Rule): Int = 1

/** A Q-learning fisher. Its state is the lake's stock in 10-tonne bands (0-9, 10-19, ..., 100); its actions are
  * 0-3 boats; its reward is its own profit for the season, after the rule. It never sees the other fishers' choices
  * or rewards.
  */
final class QFisher(val q: Array[Double]):
  def this() = this(Array.fill(QFisher.Bins * (MaxBoats + 1))(0.0))

  def best(state: Int): Int =
    var a = 0
    for b <- 1 to MaxBoats do if q(state * (MaxBoats + 1) + b) > q(state * (MaxBoats + 1) + a) then a = b
    a

  def value(state: Int): Double = q(state * (MaxBoats + 1) + best(state))

  def act(state: Int, epsilon: Double, rng: Rng): Int =
    if rng.next() < epsilon then rng.below(MaxBoats + 1) else best(state)

  def learn(state: Int, action: Int, target: Double, alpha: Double): Unit =
    val k = state * (MaxBoats + 1) + action
    q(k) += alpha * (target - q(k))

object QFisher:
  val Bins = 11
  def state(stock: Double): Int = math.max(0, math.min(Bins - 1, (stock / 10).toInt))

/** Learned fishers as a policy (no exploration). */
final class Learned(val fishers: Array[QFisher]) extends Policy:
  def boats(fisher: Int, stock: Double, rule: Rule): Int = fishers(fisher).best(QFisher.state(stock))

/** Training settings for the Q-learning fishers. */
final case class Settings(episodes: Int = 4000, alpha: Double = 0.1, gamma: Double = 0.95, epsStart: Double = 0.3,
                          epsEnd: Double = 0.02)

/** Trains five independent Q-learning fishers on one rule, one episode (one 50-season lake) at a time, so the page can
  * show the learning curve as it goes.
  */
final class Trainer(val rule: Rule, seed: Int, val settings: Settings = Settings()):
  val rng = Rng(seed)
  val fishers: Array[QFisher] = Array.fill(Fishers)(QFisher())
  var episode = 0

  /** Runs one training episode; returns (total profit of all fishers, collapsed?). */
  def runEpisode(): (Double, Boolean) =
    val s = settings
    val frac = math.min(1.0, episode.toDouble / (0.8 * s.episodes))
    val eps = s.epsStart + (s.epsEnd - s.epsStart) * frac
    var stock = Lake.startStock(rng)
    var total = 0.0
    var t = 0
    var dead = false
    val wanted = new Array[Int](Fishers)
    while t < Seasons && !dead do
      val st = QFisher.state(stock)
      for i <- 0 until Fishers do wanted(i) = fishers(i).act(st, eps, rng)
      val r = Lake.season(stock, wanted, rule, rng)
      val next = QFisher.state(r.stockAfter)
      for i <- 0 until Fishers do
        // the season limit is a time limit, not an ending: keep valuing the future; a collapse is an ending
        val future = if r.collapsed then 0.0 else s.gamma * fishers(i).value(next)
        fishers(i).learn(st, wanted(i), r.profits(i) + future, s.alpha)
      total += r.profits.sum
      stock = r.stockAfter
      dead = r.collapsed
      t += 1
    episode += 1
    (total, dead)

  def done: Boolean = episode >= settings.episodes

  def trainAll(): Learned =
    while !done do runEpisode()
    Learned(fishers)

/** One 50-season run of a lake. */
final case class Run(totalProfit: Double, collapsed: Boolean, collapseSeason: Int, finalStock: Double,
                     meanBoats: Double, overLimit: Double, seasons: List[Season])

object Sim:
  /** Plays one lake (its start and its luck come from `lakeSeed`) with the given policy. */
  def run(rule: Rule, policy: Policy, lakeSeed: Int, keep: Boolean = false): Run =
    val rng = Rng(lakeSeed)
    var stock = Lake.startStock(rng)
    var total, boats, over = 0.0
    var t = 0
    var dead = false
    var kept = List.empty[Season]
    while t < World.Seasons && !dead do
      val wanted = Array.tabulate(World.Fishers)(i => policy.boats(i, stock, rule))
      val r = Lake.season(stock, wanted, rule, rng)
      if keep then kept = r :: kept
      total += r.profits.sum
      boats += r.boats.sum
      over += r.boats.count(_ > World.BoatLimit)
      stock = r.stockAfter
      dead = r.collapsed
      t += 1
    Run(total, dead, if dead then t else 0, if dead then 0.0 else stock, boats / (t * World.Fishers),
        over / (t * World.Fishers), kept.reverse)

/** Averages over many held-out lakes. */
final case class Score(lakes: Int, collapseRate: Double, meanProfit: Double, meanFinalStock: Double,
                       meanBoats: Double, overLimit: Double, meanCollapseSeason: Double):
  def json: Json.O = Json.O(Seq(
    "lakes" -> Json.I(lakes),
    "collapse_pct" -> Json.N(collapseRate * 100, 1),
    "mean_profit" -> Json.N(meanProfit, 1),
    "mean_final_stock" -> Json.N(meanFinalStock, 1),
    "mean_boats" -> Json.N(meanBoats, 2),
    "over_limit_pct" -> Json.N(overLimit * 100, 1),
    "mean_collapse_season" -> Json.N(meanCollapseSeason, 1),
  ))

object Score:
  def of(runs: Seq[Run]): Score =
    val n = runs.size.toDouble
    val dead = runs.filter(_.collapsed)
    Score(runs.size, dead.size / n, runs.map(_.totalProfit).sum / n, runs.map(_.finalStock).sum / n,
          runs.map(_.meanBoats).sum / n, runs.map(_.overLimit).sum / n,
          if dead.isEmpty then Double.NaN else dead.map(_.collapseSeason).sum.toDouble / dead.size)

  def evaluate(rule: Rule, policies: Seq[Policy], lakeSeeds: Seq[Int]): Score =
    of(for p <- policies; s <- lakeSeeds yield Sim.run(rule, p, s))
