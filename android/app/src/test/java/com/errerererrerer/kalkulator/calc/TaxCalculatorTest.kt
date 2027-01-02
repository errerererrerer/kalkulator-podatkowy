package com.errerererrerer.kalkulator.calc

import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.runTest
import org.junit.Assert.assertEquals
import org.junit.Assert.fail
import org.junit.Test

class TaxCalculatorTest {
    private val form = SalaryForm("8000")
    private val fullForm = SalaryForm(
        amount = "8000",
        options = ContractOptions(authorPercent = "50", savings = SavingsKind.PPK)
    )

    private fun TestScope.calculator(engine: TaxEngine) =
        TaxCalculator(engine, StandardTestDispatcher(testScheduler))

    private fun TestScope.calculator(answer: String) = calculator { _, _ -> answer }

    private suspend fun assertEngineFailure(block: suspend () -> Unit) {
        try {
            block()
        } catch (_: TaxEngineException) {
            return
        }
        fail("Expected TaxEngineException")
    }

    @Test
    fun requestOfTheFormIsSentOnce() = runTest {
        val requests = mutableListOf<Pair<String, String>>()
        calculator { kind, body ->
            requests += kind to body
            PAID
        }.salary(form)

        assertEquals(listOf("contract" to form.toRequest().toString()), requests)
    }

    @Test
    fun salaryKeepsTheExactAmountsAndLosesZeroLines() = runTest {
        val payslip = Payslip(
            net = "5783,90",
            lines = listOf(
                PayslipLine(PayslipItem.GROSS, "8000,00"),
                PayslipLine(PayslipItem.PENSION, "780,80"),
                PayslipLine(PayslipItem.TAX, "498,00"),
                PayslipLine(PayslipItem.EMPLOYER_COST, "9638,40")
            )
        )

        assertEquals(
            Answer.Accepted(
                SalaryResult(
                    year = 2027,
                    months = listOf(MonthRow("8000,00", "498,00", "5783,90")),
                    firstMonth = payslip,
                    total = payslip,
                    settlement = Settlement(SettlementKind.TO_PAY, "5,00")
                )
            ),
            calculator(PAID).salary(form)
        )
    }

    @Test
    fun settlementIsARefundWhenTheDifferenceIsNegative() = runTest {
        suspend fun settlement(difference: String): Settlement {
            val answer = calculator(salaryAnswer(difference)).salary(form)
            return (answer as Answer.Accepted).result.settlement
        }

        assertEquals(Settlement(SettlementKind.REFUND, "296,00"), settlement("-296.00"))
        assertEquals(Settlement(SettlementKind.EVEN, "0,00"), settlement("0.00"))
    }

    @Test
    fun businessPutsBothFormsSideBySide() = runTest {
        fun amounts(net: String) = """{"revenue": "15000.00", "costs": "0.00", "social": "0.00",
            "health": "1.00", "tax": "2.00", "net": "$net"}"""
        val answer = """{"year": 2027,
            "scale": {"month": ${amounts("9349.21")}, "year": ${amounts("112190.48")}},
            "flat": {"month": ${amounts("9203.58")}, "year": ${amounts("110442.92")}}}"""
        fun rows(scale: String, flat: String) = listOf(
            BusinessRow(BusinessItem.REVENUE, "15000,00", "15000,00"),
            BusinessRow(BusinessItem.HEALTH, "1,00", "1,00"),
            BusinessRow(BusinessItem.TAX, "2,00", "2,00"),
            BusinessRow(BusinessItem.NET, scale, flat)
        )

        assertEquals(
            Answer.Accepted(
                BusinessResult(2027, rows("9349,21", "9203,58"), rows("112190,48", "110442,92"))
            ),
            calculator(answer).business(BusinessForm("15000"))
        )
    }

    @Test
    fun refusedBusinessCostsAreFound() = runTest {
        val calculator = calculator { _, body ->
            if ("costs" in body) refused("Złe koszty") else BUSINESS
        }

        assertEquals(
            Answer.Rejected("Złe koszty", RejectedField.BUSINESS_COSTS),
            calculator.business(BusinessForm("15000", costs = "abc"))
        )
    }

    @Test
    fun vatKeepsTheExactAmounts() = runTest {
        val answer = """{"net": "100.00", "vat": "23.00", "gross": "123.00", "rate": 23}"""

        assertEquals(
            Answer.Accepted(VatResult("100,00", "23,00", "123,00")),
            calculator(answer).vat(VatForm("100"))
        )
    }

    @Test
    fun refusedAmountKeepsThePythonMessage() = runTest {
        assertEquals(
            Answer.Rejected("Zła kwota", RejectedField.AMOUNT),
            calculator(refused("Zła kwota")).salary(fullForm)
        )
    }

    @Test
    fun refusedAuthorCostsAreFoundNextToSavings() = runTest {
        val calculator = calculator { _, body ->
            if ("author_percent" in body) refused("Zły procent") else PAID
        }

        assertEquals(
            Answer.Rejected("Zły procent", RejectedField.AUTHOR_COSTS),
            calculator.salary(fullForm)
        )
    }

    @Test
    fun refusedSavingsAreFound() = runTest {
        val calculator = calculator { _, body ->
            if ("savings" in body) refused("Zła wpłata") else PAID
        }

        assertEquals(
            Answer.Rejected("Zła wpłata", RejectedField.SAVINGS),
            calculator.salary(fullForm)
        )
    }

    @Test
    fun badRequestIsAnEngineFailure() = runTest {
        val answer = """{"error": {"code": "bad_request", "message": "kind: unknown name"}}"""

        assertEngineFailure { calculator(answer).salary(form) }
    }

    @Test
    fun unexpectedAnswersAreEngineFailures() = runTest {
        for (answer in listOf("not json", "[]", "{}", """{"year": 2027, "months": []}""")) {
            assertEngineFailure { calculator(answer).salary(form) }
        }
    }

    @Test
    fun yearsComeFromPython() = runTest {
        val calculator = calculator { kind, _ ->
            assertEquals("years", kind)
            """{"years": [2025, 2026, 2027], "default": 2027}"""
        }

        assertEquals(listOf(2025, 2026, 2027), calculator.years())
    }

    private companion object {
        fun salaryAnswer(difference: String): String {
            val slip = """{"gross": "8000.00", "pension": "780.80", "disability": "0.00",
                "sickness": "0.00", "health": "0.00", "tax": "498.00", "net": "5783.90",
                "employer_cost": "9638.40", "employee_savings": "0.00",
                "employer_savings": "0.00"}"""
            return """{"year": 2027, "months": [$slip], "total": $slip,
                "settlement": {"difference": "$difference"}}"""
        }

        val PAID = salaryAnswer("5.00")

        val BUSINESS = run {
            val amounts = """{"revenue": "1.00", "costs": "0.00", "social": "0.00",
                "health": "0.00", "tax": "0.00", "net": "1.00"}"""
            val form = """{"month": $amounts, "year": $amounts}"""
            """{"year": 2027, "scale": $form, "flat": $form}"""
        }

        fun refused(message: String) =
            """{"error": {"code": "invalid_value", "message": "$message"}}"""
    }
}
