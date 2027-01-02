package com.errerererrerer.kalkulator.calc

import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.add
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonArray
import kotlinx.serialization.json.putJsonObject

enum class ContractKind(val code: String) {
    EMPLOYMENT("employment"),
    MANDATE("mandate"),
    SPECIFIC_WORK("specific_work")
}

enum class InsuranceKind(val code: String) {
    FULL("full"),
    HEALTH_ONLY("health_only"),
    STUDENT("student")
}

enum class SavingsKind(val code: String) {
    PPK("ppk"),
    PPE("ppe")
}

enum class ContractOption {
    REDUCTION,
    AUTHOR_COSTS,
    COMMUTING,
    LOW_RATE_ONLY,
    YOUTH_RELIEF,
    SAVINGS,
    INSURANCE,
    SICKNESS,
    LABOUR_FUND
}

/** Options as the screen holds them. The contract may not allow all of them. */
data class ContractOptions(
    val reduction: Int = DEFAULT_REDUCTION,
    val authorPercent: String = "0",
    val commuting: Boolean = false,
    val lowRateOnly: Boolean = false,
    val youthRelief: Boolean = false,
    val reliefMonths: Int = MONTHS_IN_YEAR,
    val savings: SavingsKind? = null,
    val employeePercent: String = "2",
    val employerPercent: String = "1,5",
    val insurance: InsuranceKind = InsuranceKind.FULL,
    val sickness: Boolean = true,
    val labourFund: Boolean = true
) {
    companion object {
        const val DEFAULT_REDUCTION = 300
        const val MONTHS_IN_YEAR = 12
        val REDUCTIONS = listOf(300, 150, 100, 0)
    }
}

/**
 * A contract with its amounts. [monthlyAmounts] has 12 texts when the pay changes during the year
 * and then replaces [amount]. A null [year] means the newest one.
 */
data class SalaryForm(
    val amount: String,
    val monthlyAmounts: List<String>? = null,
    val kind: ContractKind = ContractKind.EMPLOYMENT,
    val fromNet: Boolean = false,
    val year: Int? = null,
    val options: ContractOptions = ContractOptions()
) : CalculationForm<SalaryForm> {
    private val amounts: List<String>
        get() = monthlyAmounts ?: listOf(amount)

    override val isIncomplete: Boolean
        get() = amounts.any(String::isBlank)

    private val hasSocialContributions: Boolean
        get() = when (kind) {
            ContractKind.EMPLOYMENT -> true
            ContractKind.MANDATE -> options.insurance == InsuranceKind.FULL
            ContractKind.SPECIFIC_WORK -> false
        }

    /** False when the option is forbidden or changes nothing, so it is neither shown nor sent. */
    fun allows(option: ContractOption): Boolean = when (option) {
        ContractOption.REDUCTION, ContractOption.AUTHOR_COSTS -> true
        ContractOption.COMMUTING, ContractOption.LOW_RATE_ONLY -> kind == ContractKind.EMPLOYMENT
        ContractOption.YOUTH_RELIEF -> kind != ContractKind.SPECIFIC_WORK
        ContractOption.INSURANCE -> kind == ContractKind.MANDATE
        ContractOption.SICKNESS -> kind == ContractKind.MANDATE && hasSocialContributions
        ContractOption.SAVINGS, ContractOption.LABOUR_FUND -> hasSocialContributions
    }

    /** Starts the twelve fields with the amount entered so far. */
    fun withMonthlyAmounts(on: Boolean): SalaryForm =
        copy(monthlyAmounts = if (on) List(ContractOptions.MONTHS_IN_YEAR) { amount } else null)

    override fun withoutTypedText(): SalaryForm = copy(
        amount = "",
        monthlyAmounts = monthlyAmounts?.map { "" },
        options = options.copy(authorPercent = "", employeePercent = "", employerPercent = "")
    )

    override fun toRequest(): JsonObject = buildJsonObject {
        put("kind", kind.code)
        putJsonArray("amounts") {
            amounts.forEach { add(it.withoutSpaces()) }
        }
        if (year != null) put("year", year)
        if (fromNet) put("from_net", true)
        if (options.reduction != ContractOptions.DEFAULT_REDUCTION) {
            put("reduction", options.reduction.toString())
        }
        val authorPercent = options.authorPercent.withoutSpaces()
        if (authorPercent.isNotEmpty() && authorPercent != "0") {
            put("author_percent", authorPercent)
        }
        if (allows(ContractOption.COMMUTING) && options.commuting) put("commuting", true)
        if (allows(ContractOption.LOW_RATE_ONLY) && options.lowRateOnly) put("low_rate_only", true)
        if (allows(ContractOption.YOUTH_RELIEF) && options.youthRelief) {
            put("relief_months", options.reliefMonths)
        }
        if (allows(ContractOption.SAVINGS) && options.savings != null) {
            putJsonObject("savings") {
                put("plan", options.savings.code)
                put("employee_percent", options.employeePercent.withoutSpaces())
                put("employer_percent", options.employerPercent.withoutSpaces())
            }
        }
        if (allows(ContractOption.INSURANCE) && options.insurance != InsuranceKind.FULL) {
            put("insurance", options.insurance.code)
        }
        if (allows(ContractOption.SICKNESS) && !options.sickness) put("sickness", false)
        if (allows(ContractOption.LABOUR_FUND) && !options.labourFund) put("labour_fund", false)
    }
}
