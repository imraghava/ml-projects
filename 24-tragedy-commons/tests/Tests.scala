import commons.*

/** The tests, as a plain program so they run the same on the JVM and in Scala.js (Node) with no test library.
  *
  *   scripts/scala.sh compile && scripts/scala.sh run Tests          # JVM
  *   scala-cli --power run --js core tests --main-class Tests        # Scala.js on Node (CI does this)
  */
object Tests:
  // a short training run (quota 20%, seed 7, 300 lakes) then one lake: identical on the JVM and in the browser
  val Fingerprint = "3896.722072|519.246620|false|61.590680"

  private var passed = 0
  private var failed = List.empty[String]

  def check(name: String)(body: => Unit): Unit =
    try
      body
      passed += 1
      println(s"  ok   $name")
    catch
      case e: Throwable =>
        failed = failed :+ name
        println(s"  FAIL $name: ${e.getMessage}")

  def same[T](got: T, want: T, what: String = ""): Unit =
    if got != want then throw AssertionError(s"$what got $got, want $want")

  def near(got: Double, want: Double, tol: Double, what: String = ""): Unit =
    if math.abs(got - want) > tol then throw AssertionError(s"$what got $got, want $want ± $tol")

  def yes(cond: Boolean, what: String): Unit = if !cond then throw AssertionError(what)

  def main(args: Array[String]): Unit =
    println(s"Tests on ${System.getProperty("java.vm.name")}")

    check("random numbers: fixed stream, in [0, 1), roughly uniform") {
      val r = Rng(1)
      val first = (1 to 3).map(_ => r.nextInt())
      same(first.toList, List(-1601705229, 11749833, -2029599509), "mulberry32(1), same as the JavaScript original")
      val xs = (1 to 20000).map(_ => Rng(5).next()) // same seed, same number
      yes(xs.distinct.size == 1, "same seed gives the same number")
      val g = Rng(9)
      val ys = (1 to 20000).map(_ => g.next())
      yes(ys.forall(y => y >= 0 && y < 1), "range")
      near(ys.sum / ys.size, 0.5, 0.01, "mean")
    }

    check("number formatting is platform independent") {
      same(Num.fmt(3.14159, 2), "3.14"); same(Num.fmt(-0.004, 2), "0.00"); same(Num.fmt(-2.5, 0), "-3")
      same(Num.fmt(1234.5, 1), "1234.5"); same(Num.fmt(0.05, 3), "0.050"); same(Num.fmt(100, 0), "100")
    }

    check("JSON writer") {
      import Json.*
      same(write(O(Seq("a" -> N(1.5), "b" -> A(Seq(I(1), I(2))), "c" -> S("q\"x"), "d" -> B(true), "e" -> N(2.0)))),
         """{"a":1.5,"b":[1, 2],"c":"q\"x","d":true,"e":2}""")
    }

    check("an unfished lake grows toward its capacity and never past it") {
      val rng = Rng(3)
      var s = 20.0
      for _ <- 1 to 200 do
        val r = Lake.season(s, Array.fill(World.Fishers)(0), Rule.Open, rng)
        yes(r.stockAfter >= s - 1e-9 && r.stockAfter <= World.Capacity + 1e-9, s"stock ${r.stockAfter}")
        s = r.stockAfter
      yes(s > 95, s"ends near capacity: $s")
    }

    check("open access: myopic fishers empty a full lake within 10 seasons") {
      val run = Sim.run(Rule.Open, Greedy, 123)
      yes(run.collapsed && run.collapseSeason <= 10, s"collapsed=${run.collapsed} in season ${run.collapseSeason}")
    }

    check("myopic fisher: 3 boats while a boat pays (stock above 7.5), none below") {
      same(Greedy.boats(0, 50, Rule.Open), 3); same(Greedy.boats(0, 7.0, Rule.Open), 0)
      same(Greedy.boats(0, 80, Rule("quota", 0.2)), 1, "quota share 3.2 t = 1 boat at 80 t")
      same(Greedy.boats(0, 80, Rule("fines", 8)), 1, "expected fine 4 > a boat's profit")
    }

    check("quota caps each fisher's catch at its share") {
      val r = Lake.season(80, Array.fill(World.Fishers)(3), Rule("quota", 0.2), Rng(1))
      near(r.totalCatch, 0.2 * 80, 1e-9, "total catch")
      r.catches.foreach(c => near(c, 0.2 * 80 / World.Fishers, 1e-9, "share"))
    }

    check("taxes and fines only move money: total profit = catch value - boat costs") {
      for rule <- List(Rule("tax", 0.4), Rule("fines", 2.0)) do
        val rng = Rng(11)
        for _ <- 1 to 50 do
          val r = Lake.season(70, Array(3, 2, 1, 0, 3), rule, rng)
          near(r.profits.sum, World.Price * r.totalCatch - World.BoatCost * r.boats.sum, 1e-9, rule.label)
    }

    check("fines hit only inspected fishers over the limit") {
      val rng = Rng(4)
      var finedSome = false
      for _ <- 1 to 50 do
        val r = Lake.season(70, Array(3, 1, 0, 2, 1), Rule("fines", 2.0), rng)
        yes(!r.fined(1) && !r.fined(2) && !r.fined(4), "within the limit is never fined")
        finedSome ||= r.fined(0)
      yes(finedSome, "some inspections catch fisher 1")
    }

    check("closed season: no boats go out below the threshold") {
      val r = Lake.season(25, Array.fill(World.Fishers)(3), Rule("closure", 30), Rng(2))
      yes(r.closed && r.boats.sum == 0 && r.totalCatch == 0.0, "closed")
      val o = Lake.season(35, Array.fill(World.Fishers)(3), Rule("closure", 30), Rng(2))
      yes(!o.closed && o.boats.sum == 15, "open above")
    }

    check("every rule sees the same luck (same random draws per season)") {
      val after = for rule <- List(Rule.Open, Rule("quota", 0.1), Rule("tax", 0.5), Rule("fines", 1), Rule("closure", 90)) yield
        val rng = Rng(77)
        Lake.season(60, Array(1, 2, 3, 0, 1), rule, rng)
        rng.nextInt()
      same(after.distinct.size, 1, "random stream after one season")
    }

    check("Q-learning update moves toward the target; best action is the arg max") {
      val f = QFisher()
      for _ <- 1 to 200 do f.learn(3, 2, 5.0, 0.1)
      near(f.q(3 * 4 + 2), 5.0, 1e-6)
      same(f.best(3), 2); same(f.best(4), 0)
      same(QFisher.state(0), 0); same(QFisher.state(57.3), 5); same(QFisher.state(100), 10)
    }

    check("learned fishers stop a collapse that myopic fishers cause (quota 20%)") {
      val rule = Rule("quota", 0.2)
      val l = Trainer(rule, 1, Settings(episodes = 1500)).trainAll()
      val s = Score.evaluate(rule, List(l), 30001 to 30040)
      val open = Score.evaluate(Rule.Open, List(Greedy), 30001 to 30040)
      yes(s.collapseRate == 0.0 && s.meanProfit > 3 * open.meanProfit, s"quota ${s.meanProfit} vs open ${open.meanProfit}")
    }

    check("training is deterministic and matches the committed fingerprint (JVM = Scala.js)") {
      val a = Experiment.fingerprint()
      same(Experiment.fingerprint(), a, "twice")
      if Fingerprint != "__" + "FINGERPRINT__" then same(a, Fingerprint, "fingerprint")
      println(s"       fingerprint $a")
    }

    check("app API: train, fish a lake, play as fisher 1, compare") {
      val app = AppCore()
      yes(app.start("closure", 50, 1, 400).contains("Closed season below 50 tonnes"), "start")
      var last = ""
      while !last.contains("\"done\":true") do last = app.train(100)
      yes(last.contains("\"episode\":400"), last)
      yes(app.policy().startsWith("[[") , "policy")
      app.newLake(30001)
      val s1 = app.season(2)
      yes(s1.contains("\"season\":1") && s1.contains("\"boats\":[2"), s1)
      var k = 1
      while !app.season(-1).contains("\"over\":true") do k += 1
      yes(k <= World.Seasons, "ends")
      val c = app.compare(30002)
      yes(c.contains("learned") && c.contains("greedy") && c.contains("oneboat"), c)
    }

    println(s"$passed passed, ${failed.size} failed")
    if failed.nonEmpty then
      // an uncaught exception ends the program with a non-zero exit code on the JVM and on Node
      throw RuntimeException(s"FAILED: ${failed.mkString(", ")}")
