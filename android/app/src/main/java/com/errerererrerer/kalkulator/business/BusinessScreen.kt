package com.errerererrerer.kalkulator.business

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import com.errerererrerer.kalkulator.R
import com.errerererrerer.kalkulator.calc.BusinessForm
import com.errerererrerer.kalkulator.calc.BusinessItem
import com.errerererrerer.kalkulator.calc.BusinessResult
import com.errerererrerer.kalkulator.calc.BusinessRow
import com.errerererrerer.kalkulator.calc.RejectedField
import com.errerererrerer.kalkulator.calc.SocialKind
import com.errerererrerer.kalkulator.form.ChoiceRow
import com.errerererrerer.kalkulator.form.FormState
import com.errerererrerer.kalkulator.form.NumberField
import com.errerererrerer.kalkulator.form.OutcomeView
import com.errerererrerer.kalkulator.form.SectionTitle
import com.errerererrerer.kalkulator.form.SwitchRow
import com.errerererrerer.kalkulator.form.TabPage
import com.errerererrerer.kalkulator.form.TableRow
import com.errerererrerer.kalkulator.form.YearChoice
import com.errerererrerer.kalkulator.form.messageFor

@Composable
fun BusinessScreen(
    state: FormState<BusinessForm, BusinessResult>,
    years: List<Int>,
    onChange: ((BusinessForm) -> BusinessForm) -> Unit,
    modifier: Modifier = Modifier
) {
    val form = state.form
    TabPage(stringResource(R.string.business_title), modifier) {
        ChoiceRow(
            label = stringResource(R.string.amount_kind),
            choices = listOf(false, true),
            selected = form.fromNet,
            name = { stringResource(if (it) R.string.amount_net else R.string.revenue) },
            onSelect = { fromNet -> onChange { it.copy(fromNet = fromNet) } }
        )
        YearChoice(years, form.year) { year -> onChange { it.copy(year = year) } }
        NumberField(
            label = stringResource(
                if (form.fromNet) R.string.business_net_amount else R.string.business_revenue_amount
            ),
            value = form.amount,
            unit = stringResource(R.string.currency),
            onChange = { text -> onChange { it.copy(amount = text) } },
            modifier = Modifier.fillMaxWidth(),
            error = state.outcome.messageFor(RejectedField.AMOUNT)
        )
        NumberField(
            label = stringResource(R.string.business_costs_amount),
            value = form.costs,
            unit = stringResource(R.string.currency),
            onChange = { text -> onChange { it.copy(costs = text) } },
            modifier = Modifier.fillMaxWidth(),
            error = state.outcome.messageFor(RejectedField.BUSINESS_COSTS)
        )
        ChoiceRow(
            label = stringResource(R.string.social),
            choices = SocialKind.entries,
            selected = form.social,
            name = { stringResource(it.label()) },
            onSelect = { social -> onChange { it.copy(social = social) } }
        )
        if (form.allowsLabourFund) {
            SwitchRow(stringResource(R.string.labour_fund), form.labourFund) { on ->
                onChange { it.copy(labourFund = on) }
            }
        }
        OutcomeView(state, stringResource(R.string.enter_amount)) { result ->
            BusinessTable(stringResource(R.string.average_month, result.year), result.month)
            BusinessTable(stringResource(R.string.whole_year, result.year), result.wholeYear)
        }
    }
}

@Composable
private fun BusinessTable(title: String, rows: List<BusinessRow>) {
    SectionTitle(title)
    TableRow(
        name = stringResource(R.string.amounts_in_zloty),
        cells = listOf(stringResource(R.string.tax_scale), stringResource(R.string.flat_tax)),
        strong = true
    )
    for (row in rows) {
        TableRow(
            name = stringResource(row.item.label()),
            cells = listOf(row.scale, row.flat),
            strong = row.item == BusinessItem.NET
        )
    }
}

private fun SocialKind.label(): Int = when (this) {
    SocialKind.FULL -> R.string.social_full
    SocialKind.PREFERENTIAL -> R.string.social_preferential
    SocialKind.START_RELIEF -> R.string.social_start_relief
}

private fun BusinessItem.label(): Int = when (this) {
    BusinessItem.REVENUE -> R.string.revenue
    BusinessItem.COSTS -> R.string.costs
    BusinessItem.SOCIAL -> R.string.social_contributions
    BusinessItem.HEALTH -> R.string.item_health
    BusinessItem.TAX -> R.string.tax_short
    BusinessItem.NET -> R.string.amount_net
}
