@file:OptIn(kotlin.js.ExperimentalJsExport::class)



import io.github.imraghava.resolution.Api
import kotlin.js.JsExport

// The page calls these through the global `resolution` object (see web/app.js). Each returns a JSON string.

@JsExport
fun predict(history: String, startDow: Int, committed: Boolean): String = Api.predict(history, startDow, committed)

@JsExport
fun simulate(beta: Double, stake: Double, seed: Int): String = Api.simulate(beta, stake, seed)

@JsExport
fun cohort(stake: Double, n: Int, seed: Int): String = Api.cohort(stake, n, seed)

@JsExport
fun trainAgain(n: Int, seed: Int): String = Api.trainAgain(n, seed)

@JsExport
fun modelInfo(): String = Api.modelInfo()
