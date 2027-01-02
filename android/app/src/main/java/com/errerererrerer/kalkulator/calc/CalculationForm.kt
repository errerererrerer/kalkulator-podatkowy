package com.errerererrerer.kalkulator.calc

import kotlinx.serialization.json.JsonObject

/** What one tab lets the user enter; [F] is the form itself. */
interface CalculationForm<F> {
    /** True while an amount is still missing, which is not an error. */
    val isIncomplete: Boolean

    /** The form without the typed texts, to tell typing from a choice. */
    fun withoutTypedText(): F

    /** The request for Python. Values equal to the defaults of taxcalc are left out. */
    fun toRequest(): JsonObject
}

enum class RejectedField { AMOUNT, AUTHOR_COSTS, SAVINGS, BUSINESS_COSTS }

sealed interface Answer<out R> {
    data class Accepted<R>(val result: R) : Answer<R>

    /** Python refused a value; [message] is its Polish explanation. */
    data class Rejected(val message: String, val field: RejectedField) : Answer<Nothing>
}

internal fun String.withoutSpaces(): String = filterNot(Char::isWhitespace)
