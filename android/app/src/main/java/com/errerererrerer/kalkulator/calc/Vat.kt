package com.errerererrerer.kalkulator.calc

import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put

data class VatForm(
    val amount: String = "",
    val rate: Int = DEFAULT_RATE,
    val fromGross: Boolean = false
) : CalculationForm<VatForm> {
    override val isIncomplete: Boolean
        get() = amount.isBlank()

    override fun withoutTypedText(): VatForm = copy(amount = "")

    override fun toRequest(): JsonObject = buildJsonObject {
        put("amount", amount.withoutSpaces())
        if (rate != DEFAULT_RATE) put("rate", rate)
        if (fromGross) put("from_gross", true)
    }

    companion object {
        const val DEFAULT_RATE = 23
        val RATES = listOf(23, 8, 5, 0)
    }
}

data class VatResult(val net: String, val vat: String, val gross: String)

internal fun readVat(answer: JsonObject) =
    VatResult(answer.amount("net"), answer.amount("vat"), answer.amount("gross"))
