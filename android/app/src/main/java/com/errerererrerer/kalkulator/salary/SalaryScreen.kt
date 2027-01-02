package com.errerererrerer.kalkulator.salary

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringArrayResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.errerererrerer.kalkulator.R
import com.errerererrerer.kalkulator.calc.ContractKind
import com.errerererrerer.kalkulator.calc.RejectedField
import com.errerererrerer.kalkulator.calc.SalaryForm
import com.errerererrerer.kalkulator.calc.SalaryResult
import com.errerererrerer.kalkulator.form.ChoiceRow
import com.errerererrerer.kalkulator.form.ErrorText
import com.errerererrerer.kalkulator.form.FormState
import com.errerererrerer.kalkulator.form.NumberField
import com.errerererrerer.kalkulator.form.OutcomeView
import com.errerererrerer.kalkulator.form.SwitchRow
import com.errerererrerer.kalkulator.form.TabPage
import com.errerererrerer.kalkulator.form.YearChoice
import com.errerererrerer.kalkulator.form.messageFor

@Composable
fun SalaryScreen(
    state: FormState<SalaryForm, SalaryResult>,
    years: List<Int>,
    onChange: ((SalaryForm) -> SalaryForm) -> Unit,
    modifier: Modifier = Modifier
) {
    val form = state.form
    val amountError = state.outcome.messageFor(RejectedField.AMOUNT)
    val changing = form.monthlyAmounts
    TabPage(stringResource(R.string.contract_title), modifier) {
        ContractChoices(form, years, onChange)
        if (changing == null) {
            NumberField(
                label = stringResource(R.string.monthly_amount),
                value = form.amount,
                unit = stringResource(R.string.currency),
                onChange = { text -> onChange { it.copy(amount = text) } },
                modifier = Modifier.fillMaxWidth(),
                error = amountError
            )
        }
        SwitchRow(stringResource(R.string.changing_pay), changing != null) { on ->
            onChange { it.withMonthlyAmounts(on) }
        }
        if (changing != null) {
            MonthlyAmounts(changing, amountError, onChange)
        }
        OptionsPanel(form, state.outcome, onChange)
        OutcomeView(
            state = state,
            incompleteText = stringResource(
                if (changing == null) R.string.enter_amount else R.string.enter_monthly_amounts
            )
        ) { SalaryResultView(it, samePay = changing == null) }
    }
}

@Composable
private fun ContractChoices(
    form: SalaryForm,
    years: List<Int>,
    onChange: ((SalaryForm) -> SalaryForm) -> Unit
) {
    ChoiceRow(
        label = stringResource(R.string.contract),
        choices = ContractKind.entries,
        selected = form.kind,
        name = { stringResource(it.label()) },
        onSelect = { kind -> onChange { it.copy(kind = kind) } }
    )
    ChoiceRow(
        label = stringResource(R.string.amount_kind),
        choices = listOf(false, true),
        selected = form.fromNet,
        name = { stringResource(if (it) R.string.amount_net else R.string.amount_gross) },
        onSelect = { fromNet -> onChange { it.copy(fromNet = fromNet) } }
    )
    YearChoice(years, form.year) { year -> onChange { it.copy(year = year) } }
}

@Composable
private fun MonthlyAmounts(
    amounts: List<String>,
    error: String?,
    onChange: ((SalaryForm) -> SalaryForm) -> Unit
) {
    val names = stringArrayResource(R.array.months)
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        Text(
            text = stringResource(R.string.month_without_work),
            style = MaterialTheme.typography.bodySmall
        )
        for (pair in amounts.indices.chunked(2)) {
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                for (month in pair) {
                    NumberField(
                        label = names[month],
                        value = amounts[month],
                        unit = stringResource(R.string.currency),
                        onChange = { text -> onChange { it.withMonth(month, text) } },
                        modifier = Modifier.weight(1f)
                    )
                }
            }
        }
        if (error != null) {
            ErrorText(error)
        }
    }
}

private fun SalaryForm.withMonth(month: Int, text: String): SalaryForm =
    copy(monthlyAmounts = monthlyAmounts?.mapIndexed { i, old -> if (i == month) text else old })

private fun ContractKind.label(): Int = when (this) {
    ContractKind.EMPLOYMENT -> R.string.contract_employment
    ContractKind.MANDATE -> R.string.contract_mandate
    ContractKind.SPECIFIC_WORK -> R.string.contract_specific_work
}
