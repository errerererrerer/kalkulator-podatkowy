package com.errerererrerer.kalkulator.calc

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class SalaryFormTest {
    private fun allowed(form: SalaryForm): Set<ContractOption> =
        ContractOption.entries.filter(form::allows).toSet()

    private fun mandate(insurance: InsuranceKind) = SalaryForm(
        amount = "5000",
        kind = ContractKind.MANDATE,
        options = ContractOptions(insurance = insurance)
    )

    @Test
    fun employmentHasNoInsuranceChoice() {
        assertEquals(
            ContractOption.entries.toSet() - ContractOption.INSURANCE - ContractOption.SICKNESS,
            allowed(SalaryForm("8000"))
        )
    }

    @Test
    fun mandateWithFullInsuranceHasNoEmploymentOptions() {
        assertEquals(
            ContractOption.entries.toSet() -
                setOf(ContractOption.COMMUTING, ContractOption.LOW_RATE_ONLY),
            allowed(mandate(InsuranceKind.FULL))
        )
    }

    @Test
    fun mandateWithoutSocialContributionsLosesWhatDependsOnThem() {
        val expected = setOf(
            ContractOption.REDUCTION,
            ContractOption.AUTHOR_COSTS,
            ContractOption.YOUTH_RELIEF,
            ContractOption.INSURANCE
        )
        assertEquals(expected, allowed(mandate(InsuranceKind.STUDENT)))
        assertEquals(expected, allowed(mandate(InsuranceKind.HEALTH_ONLY)))
    }

    @Test
    fun specificWorkHasOnlyTheReductionAndAuthorCosts() {
        assertEquals(
            setOf(ContractOption.REDUCTION, ContractOption.AUTHOR_COSTS),
            allowed(SalaryForm("5000", kind = ContractKind.SPECIFIC_WORK))
        )
    }

    @Test
    fun defaultsAndSpacesAreNotSent() {
        assertEquals(
            """{"kind":"employment","amounts":["8000,50"]}""",
            SalaryForm(" 8\u00A0000,50 ").toRequest().toString()
        )
    }

    @Test
    fun emptyAuthorPercentMeansNone() {
        assertEquals(
            """{"kind":"employment","amounts":["8000"]}""",
            SalaryForm("8000", options = ContractOptions(authorPercent = " "))
                .toRequest().toString()
        )
    }

    @Test
    fun monthlyAmountsStartWithTheEnteredAmountAndReplaceIt() {
        val form = SalaryForm("8000").withMonthlyAmounts(true)

        assertEquals(List(12) { "8000" }, form.monthlyAmounts)
        assertEquals(SalaryForm("8000"), form.withMonthlyAmounts(false))
    }

    @Test
    fun oneEmptyMonthMakesTheFormIncomplete() {
        val full = SalaryForm("", monthlyAmounts = List(12) { "0" })

        assertFalse(full.isIncomplete)
        assertTrue(full.copy(monthlyAmounts = List(11) { "0" } + " ").isIncomplete)
        assertTrue(SalaryForm(" ").isIncomplete)
    }
}
