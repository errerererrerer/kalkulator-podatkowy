package com.errerererrerer.kalkulator.form

import com.errerererrerer.kalkulator.calc.Answer
import com.errerererrerer.kalkulator.calc.CalculationForm
import com.errerererrerer.kalkulator.calc.RejectedField
import com.errerererrerer.kalkulator.calc.TaxEngineException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

sealed interface Outcome<out R> {
    data object Loading : Outcome<Nothing>

    /** An amount is missing, which is not an error. */
    data object Incomplete : Outcome<Nothing>

    data class Done<R>(val result: R) : Outcome<R>

    data class Rejected(val message: String, val field: RejectedField) : Outcome<Nothing>

    data object Failed : Outcome<Nothing>
}

/** While [updating], [outcome] still belongs to the previous form. */
data class FormState<F, R>(
    val form: F,
    val outcome: Outcome<R>,
    val updating: Boolean
)

/** Keeps the form of one tab and its newest result. */
class FormCalculation<F : CalculationForm<F>, R>(
    private val scope: CoroutineScope,
    firstForm: F,
    private val calculate: suspend (F) -> Answer<R>
) {
    private val mutableState = MutableStateFlow(
        FormState<F, R>(
            form = firstForm,
            outcome = if (firstForm.isIncomplete) Outcome.Incomplete else Outcome.Loading,
            updating = !firstForm.isIncomplete
        )
    )
    val state: StateFlow<FormState<F, R>> = mutableState.asStateFlow()

    private var calculation: Job? =
        if (firstForm.isIncomplete) null else launchCalculation(firstForm, pauseMillis = 0)

    /** Typing waits for a short pause; a choice is calculated at once. */
    fun change(edit: (F) -> F) {
        val old = mutableState.value.form
        val new = edit(old)
        if (new == old) return
        calculation?.cancel()
        if (new.isIncomplete) {
            mutableState.update {
                it.copy(form = new, outcome = Outcome.Incomplete, updating = false)
            }
            return
        }
        mutableState.update { it.copy(form = new, updating = true) }
        val typed = new.withoutTypedText() == old.withoutTypedText()
        calculation = launchCalculation(new, if (typed) TYPING_PAUSE_MILLIS else 0)
    }

    private fun launchCalculation(form: F, pauseMillis: Long): Job = scope.launch {
        delay(pauseMillis)
        val outcome = try {
            when (val answer = calculate(form)) {
                is Answer.Accepted -> Outcome.Done(answer.result)
                is Answer.Rejected -> Outcome.Rejected(answer.message, answer.field)
            }
        } catch (_: TaxEngineException) {
            Outcome.Failed
        }
        // a newer form may have replaced this one while it was being calculated
        ensureActive()
        mutableState.update { it.copy(outcome = outcome, updating = false) }
    }

    companion object {
        const val TYPING_PAUSE_MILLIS = 300L
    }
}
