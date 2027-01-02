package com.errerererrerer.kalkulator.calc

import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive

/** Amounts of a payslip in the order of the screen; [field] is the name in the Python answer. */
enum class PayslipItem(val field: String) {
    GROSS("gross"),
    PENSION("pension"),
    DISABILITY("disability"),
    SICKNESS("sickness"),
    HEALTH("health"),
    TAX("tax"),
    EMPLOYEE_SAVINGS("employee_savings"),
    EMPLOYER_SAVINGS("employer_savings"),
    EMPLOYER_COST("employer_cost")
}

data class PayslipLine(val item: PayslipItem, val amount: String)

/** One month or a whole year; [lines] leave out the zero amounts. */
data class Payslip(val net: String, val lines: List<PayslipLine>)

data class MonthRow(val gross: String, val tax: String, val net: String)

enum class SettlementKind { EVEN, TO_PAY, REFUND }

/** The yearly settlement; [amount] never has a sign. */
data class Settlement(val kind: SettlementKind, val amount: String)

data class SalaryResult(
    val year: Int,
    val months: List<MonthRow>,
    val firstMonth: Payslip,
    val total: Payslip,
    val settlement: Settlement
)

internal fun readSalary(answer: JsonObject): SalaryResult {
    val months = answer.getValue("months").jsonArray.map { it.jsonObject }
    return SalaryResult(
        year = answer.getValue("year").jsonPrimitive.int,
        months = months.map { MonthRow(it.amount("gross"), it.amount("tax"), it.amount("net")) },
        firstMonth = readPayslip(months.first()),
        total = readPayslip(answer.getValue("total").jsonObject),
        settlement = readSettlement(answer.getValue("settlement").jsonObject)
    )
}

private fun readPayslip(slip: JsonObject) = Payslip(
    net = slip.amount("net"),
    lines = PayslipItem.entries
        .map { PayslipLine(it, slip.amount(it.field)) }
        .filter { it.amount != ZERO_AMOUNT }
)

private fun readSettlement(settlement: JsonObject): Settlement {
    val difference = settlement.amount("difference")
    val kind = when {
        difference == ZERO_AMOUNT -> SettlementKind.EVEN
        difference.startsWith("-") -> SettlementKind.REFUND
        else -> SettlementKind.TO_PAY
    }
    return Settlement(kind, difference.removePrefix("-"))
}
