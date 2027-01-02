package com.errerererrerer.kalkulator.salary

import androidx.compose.runtime.Composable
import androidx.compose.ui.res.stringArrayResource
import androidx.compose.ui.res.stringResource
import com.errerererrerer.kalkulator.R
import com.errerererrerer.kalkulator.calc.PayslipItem
import com.errerererrerer.kalkulator.calc.PayslipLine
import com.errerererrerer.kalkulator.calc.SalaryResult
import com.errerererrerer.kalkulator.calc.SettlementKind
import com.errerererrerer.kalkulator.form.AmountRow
import com.errerererrerer.kalkulator.form.BigAmount
import com.errerererrerer.kalkulator.form.SectionTitle
import com.errerererrerer.kalkulator.form.TableRow

/** January first when the pay is the same every month, otherwise only the year and its months. */
@Composable
fun SalaryResultView(result: SalaryResult, samePay: Boolean) {
    if (samePay) {
        BigAmount(stringResource(R.string.net_month, result.year), result.firstMonth.net)
        PayslipLines(result.firstMonth.lines)
    }
    SectionTitle(stringResource(R.string.whole_year, result.year))
    BigAmount(stringResource(R.string.net_year), result.total.net)
    PayslipLines(result.total.lines)
    SectionTitle(stringResource(R.string.settlement))
    AmountRow(
        label = stringResource(
            when (result.settlement.kind) {
                SettlementKind.TO_PAY -> R.string.settlement_to_pay
                SettlementKind.REFUND -> R.string.settlement_refund
                SettlementKind.EVEN -> R.string.settlement_even
            }
        ),
        amount = result.settlement.amount
    )
    MonthTable(result)
}

@Composable
private fun PayslipLines(lines: List<PayslipLine>) {
    lines.forEach { AmountRow(stringResource(it.item.label()), it.amount) }
}

@Composable
private fun MonthTable(result: SalaryResult) {
    val names = stringArrayResource(R.array.months)
    SectionTitle(stringResource(R.string.months_title))
    TableRow(
        name = stringResource(R.string.month),
        cells = listOf(
            stringResource(R.string.item_gross),
            stringResource(R.string.tax_short),
            stringResource(R.string.amount_net)
        ),
        strong = true
    )
    result.months.forEachIndexed { month, row ->
        TableRow(names[month], listOf(row.gross, row.tax, row.net))
    }
}

private fun PayslipItem.label(): Int = when (this) {
    PayslipItem.GROSS -> R.string.item_gross
    PayslipItem.PENSION -> R.string.item_pension
    PayslipItem.DISABILITY -> R.string.item_disability
    PayslipItem.SICKNESS -> R.string.item_sickness
    PayslipItem.HEALTH -> R.string.item_health
    PayslipItem.TAX -> R.string.item_tax
    PayslipItem.EMPLOYEE_SAVINGS -> R.string.item_employee_savings
    PayslipItem.EMPLOYER_SAVINGS -> R.string.item_employer_savings
    PayslipItem.EMPLOYER_COST -> R.string.item_employer_cost
}
