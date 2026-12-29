package commons

/** The rule finder: train Q-learning fishers under every candidate rule, choose each rule's setting on validation
  * lakes, then measure the chosen rules once on held-out test lakes, against the two baselines.
  */
object Experiment:
  val Populations = List(1, 2, 3) // training seeds: three independent groups of five fishers per candidate
  val ValLakes: Seq[Int] = 10001 to 10100
  val TestLakes: Seq[Int] = 20001 to 20200
  val CurveEvery = 200

  final case class Candidate(rule: Rule, populations: List[Learned], validation: Score)

  def trainPopulations(rule: Rule, settings: Settings = Settings()): List[Learned] =
    Populations.map(p => Trainer(rule, p, settings).trainAll())

  def candidates(settings: Settings = Settings()): List[Candidate] =
    for
      kind <- Rule.Kinds
      param <- Rule.Candidates(kind)
    yield
      val rule = Rule(kind, param)
      val pops = trainPopulations(rule, settings)
      Candidate(rule, pops, Score.evaluate(rule, pops, ValLakes))

  /** Best setting per kind of rule, by mean total profit on the validation lakes (ties: the first, the milder). */
  def chosen(all: List[Candidate]): List[Candidate] =
    Rule.Kinds.map { k =>
      all.filter(_.rule.kind == k).reduceLeft((a, b) => if b.validation.meanProfit > a.validation.meanProfit + 1e-9 then b else a)
    }

  /** Learning curve: share of training lakes that collapsed and mean profit, per block of episodes. */
  def curve(rule: Rule, seed: Int, settings: Settings = Settings()): List[(Int, Double, Double)] =
    val tr = Trainer(rule, seed, settings)
    val out = List.newBuilder[(Int, Double, Double)]
    while !tr.done do
      var dead, profit = 0.0
      for _ <- 0 until CurveEvery do
        val (p, d) = tr.runEpisode()
        profit += p
        if d then dead += 1
      out += ((tr.episode, dead / CurveEvery, profit / CurveEvery))
    out.result()

  /** A fingerprint of a short training run, compared between the JVM and Scala.js by the tests. */
  def fingerprint(): String =
    val tr = Trainer(Rule("quota", 0.2), 7, Settings(episodes = 300))
    val l = tr.trainAll()
    val r = Sim.run(Rule("quota", 0.2), l, 42)
    val qs = tr.fishers.map(f => f.q.sum).sum
    s"${Num.fmt(qs, 6)}|${Num.fmt(r.totalProfit, 6)}|${r.collapsed}|${Num.fmt(r.finalStock, 6)}"
