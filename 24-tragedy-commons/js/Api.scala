import scala.scalajs.js.annotation.{JSExport, JSExportTopLevel}

/** The browser entry point: Scala.js exports this object to JavaScript as `Commons`. JSON text in and out, so the page
  * (web/app.js) only draws.
  */
@JSExportTopLevel("Commons")
object Api:
  private val app = commons.AppCore()

  @JSExport def start(kind: String, param: Double, seed: Int, episodes: Int): String = app.start(kind, param, seed, episodes)
  @JSExport def train(n: Int): String = app.train(n)
  @JSExport def policy(): String = app.policy()
  @JSExport def newLake(seed: Int): String = app.newLake(seed)
  @JSExport def season(you: Int): String = app.season(you)
  @JSExport def compare(seed: Int): String = app.compare(seed)
  @JSExport def version(): String = app.version
  @JSExport def fingerprint(): String = commons.Experiment.fingerprint()

object Main:
  def main(args: Array[String]): Unit = ()
