import commons.*
import commons.Json.*
import java.nio.file.{Files, Path, Paths}

/** Runs the whole experiment and writes reports/results.json and reports/RESULTS.md.
  *
  *   scripts/scala.sh compile && scripts/scala.sh run Train [reports-dir]
  */
object Train:
  def main(args: Array[String]): Unit =
    val out = Paths.get(if args.nonEmpty then args(0) else "reports")
    Files.createDirectories(out)
    val t0 = System.nanoTime
    val settings = Settings()

    println(s"Training 3 groups of 5 Q-learning fishers for each of ${Rule.Kinds.map(Rule.Candidates(_).size).sum} candidate rules...")
    val all = Experiment.candidates(settings)
    val greedyVal = all.map(c => c.rule -> Score.evaluate(c.rule, List(Greedy), Experiment.ValLakes)).toMap
    val chosen = Experiment.chosen(all)
    val best = chosen.reduceLeft((a, b) => if b.validation.meanProfit > a.validation.meanProfit + 1e-9 then b else a)
    println(s"Chosen on validation lakes: ${chosen.map(_.rule.label).mkString("; ")}")
    println(s"Best rule on validation: ${best.rule.label}")

    // the held-out test lakes, used once, for the chosen settings only
    val test = chosen.map { c =>
      (c.rule, Score.evaluate(c.rule, c.populations, Experiment.TestLakes), Score.evaluate(c.rule, List(Greedy), Experiment.TestLakes))
    }
    val oneBoat = Score.evaluate(Rule.Open, List(OneBoat), Experiment.TestLakes)
    val curveOpen = Experiment.curve(Rule.Open, 1, settings)
    val curveBest = Experiment.curve(best.rule, 1, settings)
    val seconds = (System.nanoTime - t0) / 1e9

    def ruleJson(r: Rule) = O(Seq("kind" -> S(r.kind), "param" -> N(r.param), "label" -> S(r.label)))
    def curveJson(c: List[(Int, Double, Double)]) =
      A(c.map((e, d, p) => O(Seq("episode" -> I(e), "collapse_pct" -> N(d * 100, 1), "profit" -> N(p, 1)))))

    val json = O(Seq(
      "config" -> O(Seq(
        "fishers" -> I(World.Fishers), "max_boats" -> I(World.MaxBoats), "seasons" -> I(World.Seasons),
        "capacity" -> N(World.Capacity), "growth" -> N(World.Growth), "catch_per_boat" -> N(World.CatchPerBoat),
        "price" -> N(World.Price), "boat_cost" -> N(World.BoatCost), "collapse_below" -> N(World.CollapseBelow),
        "shock" -> A(Seq(N(World.ShockLow), N(World.ShockHigh))), "start" -> A(Seq(N(World.StartLow), N(World.StartHigh))),
        "boat_limit" -> I(World.BoatLimit), "inspect_chance" -> N(World.InspectChance),
        "episodes" -> I(settings.episodes), "alpha" -> N(settings.alpha), "gamma" -> N(settings.gamma),
        "epsilon" -> A(Seq(N(settings.epsStart), N(settings.epsEnd))), "populations" -> I(Experiment.Populations.size),
        "validation_lakes" -> I(Experiment.ValLakes.size), "test_lakes" -> I(Experiment.TestLakes.size),
        "validation_seeds" -> S(s"${Experiment.ValLakes.head}-${Experiment.ValLakes.last}"),
        "test_seeds" -> S(s"${Experiment.TestLakes.head}-${Experiment.TestLakes.last}"),
      )),
      "validation" -> A(all.map(c => O(Seq("rule" -> ruleJson(c.rule), "learned" -> c.validation.json,
                                            "greedy" -> greedyVal(c.rule).json)))),
      "chosen" -> A(chosen.map(c => ruleJson(c.rule))),
      "best" -> ruleJson(best.rule),
      "test" -> A(test.map((r, l, g) => O(Seq("rule" -> ruleJson(r), "learned" -> l.json, "greedy" -> g.json)))),
      "test_one_boat_promise" -> oneBoat.json,
      "curves" -> O(Seq("open" -> curveJson(curveOpen), "best" -> curveJson(curveBest))),
      "fingerprint" -> S(Experiment.fingerprint()),
      "seconds" -> N(seconds, 1),
    ))
    Files.writeString(out.resolve("results.json"), write(json, 2) + "\n")
    Files.writeString(out.resolve("RESULTS.md"), markdown(all, greedyVal, chosen, best, test, oneBoat, curveOpen, seconds))
    println(f"Wrote $out/results.json and RESULTS.md in $seconds%.1f s")
    for (r, l, g) <- test do
      println(f"  ${r.label}%-52s learned: ${l.collapseRate * 100}%5.1f%% collapse, profit ${l.meanProfit}%6.1f | greedy: ${g.collapseRate * 100}%5.1f%%, ${g.meanProfit}%6.1f")

  private def pct(x: Double) = Num.fmt(x * 100, 1) + "%"
  private def f1(x: Double) = Num.fmt(x, 1)

  def markdown(all: List[Experiment.Candidate], greedyVal: Map[Rule, Score], chosen: List[Experiment.Candidate],
               best: Experiment.Candidate, test: List[(Rule, Score, Score)], oneBoat: Score,
               curveOpen: List[(Int, Double, Double)], seconds: Double): String =
    val b = new StringBuilder
    b ++= "# Results: Tragedy of the Commons (written by train/Train.scala)\n\n"
    b ++= s"Five fishers share one simulated lake for ${World.Seasons} seasons. Each group of five Q-learning fishers trained for " +
      s"${Settings().episodes} lakes; three groups (seeds 1-3) per rule. Settings were chosen on ${Experiment.ValLakes.size} validation lakes " +
      s"(seeds ${Experiment.ValLakes.head}-${Experiment.ValLakes.last}); the chosen settings were measured once on ${Experiment.TestLakes.size} " +
      s"held-out test lakes (seeds ${Experiment.TestLakes.head}-${Experiment.TestLakes.last}). Profit is the total of all five fishers over the " +
      "50 seasons (taxes and fines are shared back out, so they don't change it).\n\n"
    b ++= "## Held-out test lakes\n\n"
    b ++= "| Rule (setting chosen on validation) | Learned fishers: lakes collapsed | Learned: profit | Learned: fish left | Myopic fishers: lakes collapsed | Myopic: profit |\n"
    b ++= "|---|---|---|---|---|---|\n"
    for (r, l, g) <- test do
      val mark = if r == best.rule then "**" else ""
      b ++= s"| $mark${r.label}$mark | ${pct(l.collapseRate)} | $mark${f1(l.meanProfit)}$mark | ${f1(l.meanFinalStock)} | ${pct(g.collapseRate)} | ${f1(g.meanProfit)} |\n"
    b ++= s"| Reference: everyone keeps a promise of one boat, no rules | ${pct(oneBoat.collapseRate)} | ${f1(oneBoat.meanProfit)} | ${f1(oneBoat.meanFinalStock)} | | |\n\n"
    b ++= s"Best rule on the validation lakes: **${best.rule.label}**.\n\n"
    b ++= "## Validation lakes: every candidate\n\n"
    b ++= "| Rule | Learned: collapsed | Learned: profit | Learned: fish left | Learned: boats per fisher | Boats over the limit | Myopic: collapsed | Myopic: profit |\n"
    b ++= "|---|---|---|---|---|---|---|---|\n"
    for c <- all do
      val v = c.validation
      val g = greedyVal(c.rule)
      val over = if c.rule.kind == "fines" then pct(v.overLimit) else ""
      val mark = if chosen.exists(_.rule == c.rule) then " (chosen)" else ""
      b ++= s"| ${c.rule.label}$mark | ${pct(v.collapseRate)} | ${f1(v.meanProfit)} | ${f1(v.meanFinalStock)} | ${Num.fmt(v.meanBoats, 2)} | $over | ${pct(g.collapseRate)} | ${f1(g.meanProfit)} |\n"
    b ++= "\n## Learning curve, open access (group 1, exploring while it learns)\n\n| Training lakes | Collapsed | Mean profit |\n|---|---|---|\n"
    for (e, d, p) <- curveOpen if e % 800 == 0 do b ++= s"| $e | ${pct(d)} | ${f1(p)} |\n"
    b ++= s"\nFingerprint (JVM and Scala.js must agree): `${Experiment.fingerprint()}`\n"
    b.toString
