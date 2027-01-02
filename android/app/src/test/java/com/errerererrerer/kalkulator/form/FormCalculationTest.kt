package com.errerererrerer.kalkulator.form

import com.errerererrerer.kalkulator.calc.Answer
import com.errerererrerer.kalkulator.calc.RejectedField
import com.errerererrerer.kalkulator.calc.TaxEngineException
import com.errerererrerer.kalkulator.calc.VatForm
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.NonCancellable
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.advanceTimeBy
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.withContext
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

/** Uses the VAT form, because it is the smallest one. */
@OptIn(ExperimentalCoroutinesApi::class)
class FormCalculationTest {
    private val calculated = mutableListOf<VatForm>()

    private suspend fun answer(form: VatForm): Answer<String> {
        calculated += form
        return when (form.amount) {
            "broken" -> throw TaxEngineException("no Python")
            "abc" -> Answer.Rejected("Zła kwota", RejectedField.AMOUNT)
            else -> Answer.Accepted("${form.amount} at ${form.rate}")
        }
    }

    private fun TestScope.calculation(
        amount: String,
        calculate: suspend (VatForm) -> Answer<String> = ::answer
    ) = FormCalculation(this, VatForm(amount), calculate)

    private fun <R> FormCalculation<VatForm, R>.type(text: String) =
        change { it.copy(amount = text) }

    @Test
    fun startShowsLoadingAndThenTheFirstResult() = runTest {
        val calculation = calculation("100")
        assertEquals(
            FormState(VatForm("100"), Outcome.Loading, updating = true),
            calculation.state.value
        )

        advanceUntilIdle()

        assertEquals(
            FormState(VatForm("100"), Outcome.Done("100 at 23"), updating = false),
            calculation.state.value
        )
    }

    @Test
    fun startWithoutAnAmountCalculatesNothing() = runTest {
        val calculation = calculation("")
        advanceUntilIdle()

        assertEquals(
            FormState(VatForm(""), Outcome.Incomplete, updating = false),
            calculation.state.value
        )
        assertEquals(emptyList<VatForm>(), calculated)
    }

    @Test
    fun typingIsCalculatedOnceAfterAPause() = runTest {
        val calculation = calculation("100")
        advanceUntilIdle()

        calculation.type("2")
        advanceTimeBy(FormCalculation.TYPING_PAUSE_MILLIS - 1)
        calculation.type("200")
        advanceTimeBy(FormCalculation.TYPING_PAUSE_MILLIS - 1)
        runCurrent()
        assertEquals(Outcome.Done("100 at 23"), calculation.state.value.outcome)
        assertTrue(calculation.state.value.updating)
        advanceUntilIdle()

        assertEquals(Outcome.Done("200 at 23"), calculation.state.value.outcome)
        assertFalse(calculation.state.value.updating)
        assertEquals(listOf(VatForm("100"), VatForm("200")), calculated)
    }

    @Test
    fun choiceIsCalculatedAtOnce() = runTest {
        val calculation = calculation("100")
        advanceUntilIdle()

        calculation.change { it.copy(rate = 8) }
        runCurrent()

        assertEquals(Outcome.Done("100 at 8"), calculation.state.value.outcome)
    }

    @Test
    fun emptyAmountStopsTheCalculation() = runTest {
        val calculation = calculation("100")
        advanceUntilIdle()

        calculation.type("200")
        calculation.type(" ")
        advanceUntilIdle()

        assertEquals(
            FormState(VatForm(" "), Outcome.Incomplete, updating = false),
            calculation.state.value
        )
        assertEquals(listOf(VatForm("100")), calculated)
    }

    @Test
    fun refusalAndFailureAreShownAndTheNextAmountWorks() = runTest {
        val calculation = calculation("abc")
        advanceUntilIdle()
        assertEquals(
            Outcome.Rejected("Zła kwota", RejectedField.AMOUNT),
            calculation.state.value.outcome
        )

        calculation.type("broken")
        advanceUntilIdle()
        assertEquals(Outcome.Failed, calculation.state.value.outcome)

        calculation.type("100")
        advanceUntilIdle()
        assertEquals(Outcome.Done("100 at 23"), calculation.state.value.outcome)
    }

    @Test
    fun olderResultArrivingLateDoesNotReplaceTheNewerOne() = runTest {
        val releaseOld = CompletableDeferred<Unit>()
        var oldFinished = false
        val calculation = calculation("100") { form ->
            if (form.amount == "100") {
                // like a Python call, it cannot be interrupted
                withContext(NonCancellable) {
                    releaseOld.await()
                    oldFinished = true
                }
            }
            answer(form)
        }
        runCurrent()

        calculation.type("200")
        advanceUntilIdle()
        releaseOld.complete(Unit)
        advanceUntilIdle()

        assertTrue(oldFinished)
        assertEquals(Outcome.Done("200 at 23"), calculation.state.value.outcome)
    }
}
