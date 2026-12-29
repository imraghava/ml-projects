package commons

import Json.*

/** What the page calls (through js/Api.scala): plain values in, JSON text out. One session at a time: train five
  * fishers under a rule, then fish lakes with them, or take the place of fisher 1 yourself.
  */
final class AppCore:
  private var trainer = Trainer(Rule.Open, 1)
  private var blockDead, blockProfit = 0.0
  private var blockN = 0
  private var lakeRng = Rng(1)
  private var stock = 0.0
  private var seasonNo = 0
  private var dead = false
  private var earned = Array.fill(World.Fishers)(0.0)
  private var history = List.empty[Double]

  def rule: Rule = trainer.rule

  def start(kind: String, param: Double, seed: Int, episodes: Int): String =
    trainer = Trainer(Rule(kind, param), seed, Settings(episodes = episodes))
    blockDead = 0; blockProfit = 0; blockN = 0
    write(O(Seq("rule" -> S(rule.label), "kind" -> S(kind), "param" -> N(param), "seed" -> I(seed),
                "episodes" -> I(episodes))))

  /** Runs up to `n` more training episodes; reports the block's collapse share and mean profit. */
  def train(n: Int): String =
    var k = 0
    while k < n && !trainer.done do
      val (p, d) = trainer.runEpisode()
      blockProfit += p
      if d then blockDead += 1
      blockN += 1
      k += 1
    val out = O(Seq("episode" -> I(trainer.episode), "done" -> B(trainer.done),
                    "collapse_pct" -> N(if blockN == 0 then 0 else blockDead * 100 / blockN, 1),
                    "profit" -> N(if blockN == 0 then 0 else blockProfit / blockN, 1)))
    blockDead = 0; blockProfit = 0; blockN = 0
    write(out)

  /** The learned policy: for each fisher, the boats it sends at each 10-tonne band of stock (-1: a band it never
    * visited in practice, where it has learned nothing and would send 0).
    */
  def policy(): String =
    def seen(f: QFisher, s: Int) = (0 to World.MaxBoats).exists(a => f.q(s * (World.MaxBoats + 1) + a) != 0.0)
    write(A(trainer.fishers.toSeq.map(f => A((0 until QFisher.Bins).map(s => I(if seen(f, s) then f.best(s) else -1))))))

  def newLake(lakeSeed: Int): String =
    lakeRng = Rng(lakeSeed)
    stock = Lake.startStock(lakeRng)
    seasonNo = 0
    dead = false
    earned = Array.fill(World.Fishers)(0.0)
    history = List(stock)
    write(O(Seq("stock" -> N(stock, 2), "season" -> I(0))))

  /** Plays one season. `you` is the number of boats you send as fisher 1, or -1 to let the AI fish for you. */
  def season(you: Int): String =
    if dead || seasonNo >= World.Seasons then return write(O(Seq("over" -> B(true))))
    val learned = Learned(trainer.fishers)
    val wanted = Array.tabulate(World.Fishers)(i => if i == 0 && you >= 0 then you else learned.boats(i, stock, rule))
    val r = Lake.season(stock, wanted, rule, lakeRng)
    for i <- 0 until World.Fishers do earned(i) += r.profits(i)
    seasonNo += 1
    dead = r.collapsed
    stock = if dead then 0.0 else r.stockAfter
    history = history :+ stock
    write(O(Seq(
      "season" -> I(seasonNo),
      "before" -> N(r.stockBefore, 2),
      "stock" -> N(stock, 2),
      "boats" -> A(r.boats.toSeq.map(b => I(b))),
      "catches" -> A(r.catches.toSeq.map(c => N(c, 2))),
      "profits" -> A(r.profits.toSeq.map(p => N(p, 2))),
      "earned" -> A(earned.toSeq.map(p => N(p, 1))),
      "fined" -> A(r.fined.toSeq.map(B(_))),
      "closed" -> B(r.closed),
      "catch" -> N(r.totalCatch, 2),
      "collapsed" -> B(dead),
      "over" -> B(dead || seasonNo >= World.Seasons),
    )))

  /** The same lake (same start, same luck) fished by the trained AI, by myopic fishers and by one-boat promise keepers. */
  def compare(lakeSeed: Int): String =
    def line(p: Policy): Json.V =
      val run = Sim.run(rule, p, lakeSeed, keep = true)
      O(Seq("stock" -> A((run.seasons.head.stockBefore +: run.seasons.map(s => if s.collapsed then 0.0 else s.stockAfter)).map(N(_, 2))),
            "profit" -> N(run.totalProfit, 1), "collapsed" -> B(run.collapsed), "season" -> I(run.collapseSeason)))
    write(O(Seq("learned" -> line(Learned(trainer.fishers)), "greedy" -> line(Greedy), "oneboat" -> line(OneBoat))))

  def version: String = s"Scala 3 on ${System.getProperty("java.vm.name")} ${System.getProperty("java.vm.version")}"
