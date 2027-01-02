package com.errerererrerer.kalkulator.salary

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.pluralStringResource
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.unit.dp
import com.errerererrerer.kalkulator.R
import com.errerererrerer.kalkulator.calc.ContractOption
import com.errerererrerer.kalkulator.calc.ContractOptions
import com.errerererrerer.kalkulator.calc.InsuranceKind
import com.errerererrerer.kalkulator.calc.RejectedField
import com.errerererrerer.kalkulator.calc.SalaryForm
import com.errerererrerer.kalkulator.calc.SavingsKind
import com.errerererrerer.kalkulator.form.ChoiceRow
import com.errerererrerer.kalkulator.form.ErrorText
import com.errerererrerer.kalkulator.form.NumberField
import com.errerererrerer.kalkulator.form.Outcome
import com.errerererrerer.kalkulator.form.SwitchRow
import com.errerererrerer.kalkulator.form.messageFor
import kotlin.math.roundToInt

private typealias OptionsEdit = (ContractOptions) -> ContractOptions

/** The options that the chosen contract allows, folded until the user opens them. */
@Composable
fun OptionsPanel(
    form: SalaryForm,
    outcome: Outcome<*>,
    onChange: ((SalaryForm) -> SalaryForm) -> Unit
) {
    var open by rememberSaveable { mutableStateOf(false) }
    // a refused option must be visible, or its message would be hidden
    val visible = open || (outcome is Outcome.Rejected && outcome.field != RejectedField.AMOUNT)
    val edit: (OptionsEdit) -> Unit = { change ->
        onChange { it.copy(options = change(it.options)) }
    }
    Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
        TextButton(onClick = { open = !visible }) {
            Text(stringResource(if (visible) R.string.options_hide else R.string.options_show))
        }
        if (visible) {
            InsuranceOptions(form, edit)
            TaxOptions(form, outcome.messageFor(RejectedField.AUTHOR_COSTS), edit)
            if (form.allows(ContractOption.YOUTH_RELIEF)) {
                YouthRelief(form.options, edit)
            }
            if (form.allows(ContractOption.SAVINGS)) {
                SavingsOptions(form.options, outcome.messageFor(RejectedField.SAVINGS), edit)
            }
            if (form.allows(ContractOption.LABOUR_FUND)) {
                SwitchRow(stringResource(R.string.labour_fund), form.options.labourFund) { on ->
                    edit { it.copy(labourFund = on) }
                }
            }
        }
    }
}

@Composable
private fun InsuranceOptions(form: SalaryForm, edit: (OptionsEdit) -> Unit) {
    if (form.allows(ContractOption.INSURANCE)) {
        ChoiceRow(
            label = stringResource(R.string.insurance),
            choices = InsuranceKind.entries,
            selected = form.options.insurance,
            name = { stringResource(it.label()) },
            onSelect = { kind -> edit { it.copy(insurance = kind) } }
        )
    }
    if (form.allows(ContractOption.SICKNESS)) {
        SwitchRow(stringResource(R.string.sickness_insurance), form.options.sickness) { on ->
            edit { it.copy(sickness = on) }
        }
    }
}

@Composable
private fun TaxOptions(form: SalaryForm, authorError: String?, edit: (OptionsEdit) -> Unit) {
    ChoiceRow(
        label = stringResource(R.string.reduction),
        choices = ContractOptions.REDUCTIONS,
        selected = form.options.reduction,
        name = { stringResource(R.string.whole_amount, it) },
        onSelect = { reduction -> edit { it.copy(reduction = reduction) } }
    )
    NumberField(
        label = stringResource(R.string.author_costs),
        value = form.options.authorPercent,
        unit = stringResource(R.string.percent),
        onChange = { text -> edit { it.copy(authorPercent = text) } },
        modifier = Modifier.fillMaxWidth(),
        hint = stringResource(R.string.author_costs_hint),
        error = authorError
    )
    if (form.allows(ContractOption.COMMUTING)) {
        SwitchRow(stringResource(R.string.commuting), form.options.commuting) { on ->
            edit { it.copy(commuting = on) }
        }
    }
    if (form.allows(ContractOption.LOW_RATE_ONLY)) {
        SwitchRow(stringResource(R.string.low_rate_only), form.options.lowRateOnly) { on ->
            edit { it.copy(lowRateOnly = on) }
        }
    }
}

@Composable
private fun YouthRelief(options: ContractOptions, edit: (OptionsEdit) -> Unit) {
    SwitchRow(stringResource(R.string.youth_relief), options.youthRelief) { on ->
        edit { it.copy(youthRelief = on) }
    }
    if (options.youthRelief) {
        Column {
            Text(
                pluralStringResource(
                    R.plurals.relief_months,
                    options.reliefMonths,
                    options.reliefMonths
                )
            )
            Slider(
                value = options.reliefMonths.toFloat(),
                onValueChange = { months ->
                    edit { it.copy(reliefMonths = months.roundToInt()) }
                },
                valueRange = 1f..ContractOptions.MONTHS_IN_YEAR.toFloat(),
                steps = ContractOptions.MONTHS_IN_YEAR - 2
            )
        }
    }
}

@Composable
private fun SavingsOptions(options: ContractOptions, error: String?, edit: (OptionsEdit) -> Unit) {
    ChoiceRow(
        label = stringResource(R.string.savings),
        choices = listOf(null) + SavingsKind.entries,
        selected = options.savings,
        name = { stringResource(it.label()) },
        onSelect = { plan -> edit { it.copy(savings = plan) } }
    )
    if (options.savings != null) {
        Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            NumberField(
                label = stringResource(R.string.employee_percent),
                value = options.employeePercent,
                unit = stringResource(R.string.percent),
                onChange = { text -> edit { it.copy(employeePercent = text) } },
                modifier = Modifier.weight(1f)
            )
            NumberField(
                label = stringResource(R.string.employer_percent),
                value = options.employerPercent,
                unit = stringResource(R.string.percent),
                onChange = { text -> edit { it.copy(employerPercent = text) } },
                modifier = Modifier.weight(1f)
            )
        }
        if (error != null) {
            ErrorText(error)
        }
    }
}

private fun InsuranceKind.label(): Int = when (this) {
    InsuranceKind.FULL -> R.string.insurance_full
    InsuranceKind.HEALTH_ONLY -> R.string.insurance_health
    InsuranceKind.STUDENT -> R.string.insurance_student
}

private fun SavingsKind?.label(): Int = when (this) {
    null -> R.string.savings_none
    SavingsKind.PPK -> R.string.savings_ppk
    SavingsKind.PPE -> R.string.savings_ppe
}
