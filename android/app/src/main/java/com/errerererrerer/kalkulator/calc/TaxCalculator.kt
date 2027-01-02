package com.errerererrerer.kalkulator.calc

import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.withContext
import kotlinx.serialization.SerializationException
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive

internal const val ZERO_AMOUNT = "0,00"
private const val INVALID_VALUE = "invalid_value"

/** An amount ready to show: the exact text from Python with a Polish comma. */
internal fun JsonObject.amount(field: String): String = text(field).replace('.', ',')

private fun JsonObject.text(field: String): String = getValue(field).jsonPrimitive.content

/** Turns the forms into bridge requests. Amounts stay text all the way. */
class TaxCalculator(
    private val engine: TaxEngine,
    private val dispatcher: CoroutineDispatcher
) {
    suspend fun salary(form: SalaryForm): Answer<SalaryResult> {
        val amountOnly = form.copy(
            options = form.options.copy(authorPercent = "0", savings = null)
        )
        val withoutSavings = form.copy(options = form.options.copy(savings = null))
        return calculate(
            "contract",
            form,
            listOf(
                RejectedField.AMOUNT to amountOnly,
                RejectedField.AUTHOR_COSTS to withoutSavings,
                RejectedField.SAVINGS to form
            ),
            ::readSalary
        )
    }

    suspend fun business(form: BusinessForm): Answer<BusinessResult> = calculate(
        "business",
        form,
        listOf(
            RejectedField.AMOUNT to form.copy(costs = "0"),
            RejectedField.BUSINESS_COSTS to form
        ),
        ::readBusiness
    )

    suspend fun vat(form: VatForm): Answer<VatResult> =
        calculate("vat", form, emptyList(), ::readVat)

    suspend fun years(): List<Int> = withContext(dispatcher) {
        read(engine.answer("years", "")) { answer ->
            answer.getValue("years").jsonArray.map { it.jsonPrimitive.int }
        }
    }

    /**
     * Python does not name the wrong field. After a refusal the [steps] are tried in order, each
     * with one more typed field than the one before; the first refused step names the field.
     */
    private suspend fun <F : CalculationForm<F>, R> calculate(
        kind: String,
        form: F,
        steps: List<Pair<RejectedField, F>>,
        convert: (JsonObject) -> R
    ): Answer<R> = withContext(dispatcher) {
        val answer = ask(kind, form, convert)
        if (answer is Answer.Rejected) {
            steps.firstNotNullOfOrNull { (field, step) ->
                (ask(kind, step, convert) as? Answer.Rejected)?.copy(field = field)
            } ?: answer
        } else {
            answer
        }
    }

    private fun <F : CalculationForm<F>, R> ask(
        kind: String,
        form: F,
        convert: (JsonObject) -> R
    ): Answer<R> = read(engine.answer(kind, form.toRequest().toString())) { answer ->
        val error = answer["error"]?.jsonObject
        when {
            error == null -> Answer.Accepted(convert(answer))
            error.text("code") == INVALID_VALUE ->
                Answer.Rejected(error.text("message"), RejectedField.AMOUNT)
            else -> throw TaxEngineException(error.text("message"))
        }
    }

    private fun <T> read(text: String, convert: (JsonObject) -> T): T =
        try {
            convert(Json.parseToJsonElement(text).jsonObject)
        } catch (e: SerializationException) {
            throw TaxEngineException("The answer is not JSON", e)
        } catch (e: IllegalArgumentException) {
            throw TaxEngineException("The answer has an unexpected field", e)
        } catch (e: NoSuchElementException) {
            throw TaxEngineException("The answer misses a field", e)
        }
}
