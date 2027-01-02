package com.errerererrerer.kalkulator

import com.errerererrerer.kalkulator.calc.TaxCalculator
import com.errerererrerer.kalkulator.calc.TaxEngine
import com.errerererrerer.kalkulator.calc.TaxEngineException
import com.errerererrerer.kalkulator.form.Outcome
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Before
import org.junit.Test

@OptIn(ExperimentalCoroutinesApi::class)
class CalculatorViewModelTest {
    private val dispatcher = StandardTestDispatcher()
    private val calls = mutableListOf<String>()

    private val engine = TaxEngine { kind, _ ->
        calls += kind
        if (kind == "years") {
            """{"years": [2025, 2026, 2027], "default": 2027}"""
        } else {
            """{"error": {"code": "invalid_value", "message": "Zła kwota"}}"""
        }
    }

    @Before
    fun setUp() = Dispatchers.setMain(dispatcher)

    @After
    fun tearDown() = Dispatchers.resetMain()

    private fun viewModel(engine: TaxEngine) =
        CalculatorViewModel(TaxCalculator(engine, dispatcher))

    @Test
    fun startCalculatesTheContractThenReadsTheYears() = runTest(dispatcher) {
        val viewModel = viewModel(engine)
        assertEquals("8000", viewModel.salary.state.value.form.amount)
        assertEquals(emptyList<Int>(), viewModel.years.value)

        advanceUntilIdle()

        assertEquals("contract", calls.first())
        assertEquals("years", calls.last())
        assertEquals(listOf(2025, 2026, 2027), viewModel.years.value)
        assertEquals(Outcome.Incomplete, viewModel.business.state.value.outcome)
        assertEquals(Outcome.Incomplete, viewModel.vat.state.value.outcome)
    }

    @Test
    fun brokenPythonLeavesTheYearsEmpty() = runTest(dispatcher) {
        val viewModel = viewModel { _, _ -> throw TaxEngineException("no Python") }
        advanceUntilIdle()

        assertEquals(emptyList<Int>(), viewModel.years.value)
        assertEquals(Outcome.Failed, viewModel.salary.state.value.outcome)
    }
}
