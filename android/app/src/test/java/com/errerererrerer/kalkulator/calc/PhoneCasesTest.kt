package com.errerererrerer.kalkulator.calc

import java.io.File
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.boolean
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import org.junit.Assert.assertEquals
import org.junit.Test

/** tests/test_phone_cases.py checks that taxcalc answers the same requests as expected. */
class PhoneCasesTest {
    // Gradle runs the tests in android/app
    private val cases = Json.parseToJsonElement(File("../../tests/phone_cases.json").readText())
        .jsonArray.map { it.jsonObject }

    private fun assertRequests(tab: String, count: Int, form: (JsonObject) -> CalculationForm<*>) {
        val ofTab = cases.filter { it.text("tab") == tab }
        assertEquals(count, ofTab.size)
        for (case in ofTab) {
            assertEquals(
                case.text("name"),
                case.getValue("request"),
                form(case.getValue("screen").jsonObject).toRequest()
            )
        }
    }

    @Test
    fun contractScreenCreatesTheSharedRequests() = assertRequests("contract", 17, ::salaryForm)

    @Test
    fun businessScreenCreatesTheSharedRequests() = assertRequests("business", 5) { screen ->
        BusinessForm(
            amount = screen.text("amount"),
            fromNet = screen.flag("from_net", false),
            costs = screen.text("costs"),
            year = screen.getValue("year").jsonPrimitive.int,
            social = SocialKind.entries.single {
                it.code == (screen["social"]?.jsonPrimitive?.content ?: "full")
            },
            labourFund = screen.flag("labour_fund", true)
        )
    }

    @Test
    fun vatScreenCreatesTheSharedRequests() = assertRequests("vat", 5) { screen ->
        VatForm(
            amount = screen.text("amount"),
            rate = screen["rate"]?.jsonPrimitive?.int ?: VatForm.DEFAULT_RATE,
            fromGross = screen.flag("from_gross", false)
        )
    }

    private fun salaryForm(screen: JsonObject): SalaryForm {
        val defaults = ContractOptions()
        val savings = screen["savings"]?.jsonObject
        val reliefMonths = screen["relief_months"]?.jsonPrimitive?.int
        return SalaryForm(
            amount = screen.text("amount"),
            monthlyAmounts = screen["months"]?.jsonArray?.map { it.jsonPrimitive.content },
            kind = ContractKind.entries.single { it.code == screen.text("kind") },
            fromNet = screen.flag("from_net", false),
            year = screen.getValue("year").jsonPrimitive.int,
            options = ContractOptions(
                reduction = screen["reduction"]?.jsonPrimitive?.int ?: defaults.reduction,
                authorPercent = screen["author_percent"]?.jsonPrimitive?.content
                    ?: defaults.authorPercent,
                commuting = screen.flag("commuting", false),
                lowRateOnly = screen.flag("low_rate_only", false),
                youthRelief = reliefMonths != null,
                reliefMonths = reliefMonths ?: defaults.reliefMonths,
                savings = savings?.let { plan ->
                    SavingsKind.entries.single { it.code == plan.text("plan") }
                },
                employeePercent = savings?.text("employee_percent") ?: defaults.employeePercent,
                employerPercent = savings?.text("employer_percent") ?: defaults.employerPercent,
                insurance = InsuranceKind.entries.single {
                    it.code == (screen["insurance"]?.jsonPrimitive?.content ?: "full")
                },
                sickness = screen.flag("sickness", true),
                labourFund = screen.flag("labour_fund", true)
            )
        )
    }

    private fun JsonObject.text(field: String): String = getValue(field).jsonPrimitive.content

    private fun JsonObject.flag(field: String, default: Boolean): Boolean =
        this[field]?.jsonPrimitive?.boolean ?: default
}
