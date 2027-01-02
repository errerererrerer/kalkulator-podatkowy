package com.errerererrerer.kalkulator.vat

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.stringResource
import com.errerererrerer.kalkulator.R
import com.errerererrerer.kalkulator.calc.RejectedField
import com.errerererrerer.kalkulator.calc.VatForm
import com.errerererrerer.kalkulator.calc.VatResult
import com.errerererrerer.kalkulator.form.AmountRow
import com.errerererrerer.kalkulator.form.BigAmount
import com.errerererrerer.kalkulator.form.ChoiceRow
import com.errerererrerer.kalkulator.form.FormState
import com.errerererrerer.kalkulator.form.NumberField
import com.errerererrerer.kalkulator.form.OutcomeView
import com.errerererrerer.kalkulator.form.TabPage
import com.errerererrerer.kalkulator.form.messageFor

@Composable
fun VatScreen(
    state: FormState<VatForm, VatResult>,
    onChange: ((VatForm) -> VatForm) -> Unit,
    modifier: Modifier = Modifier
) {
    val form = state.form
    TabPage(stringResource(R.string.vat_title), modifier) {
        ChoiceRow(
            label = stringResource(R.string.amount_kind),
            choices = listOf(false, true),
            selected = form.fromGross,
            name = { stringResource(if (it) R.string.vat_gross else R.string.vat_net) },
            onSelect = { fromGross -> onChange { it.copy(fromGross = fromGross) } }
        )
        ChoiceRow(
            label = stringResource(R.string.vat_rate),
            choices = VatForm.RATES,
            selected = form.rate,
            name = { stringResource(R.string.whole_percent, it) },
            onSelect = { rate -> onChange { it.copy(rate = rate) } }
        )
        NumberField(
            label = stringResource(R.string.vat_amount),
            value = form.amount,
            unit = stringResource(R.string.currency),
            onChange = { text -> onChange { it.copy(amount = text) } },
            modifier = Modifier.fillMaxWidth(),
            error = state.outcome.messageFor(RejectedField.AMOUNT)
        )
        OutcomeView(state, stringResource(R.string.enter_amount)) { result ->
            if (form.fromGross) {
                BigAmount(stringResource(R.string.vat_net), result.net)
            } else {
                BigAmount(stringResource(R.string.vat_gross), result.gross)
            }
            AmountRow(stringResource(R.string.vat_net), result.net)
            AmountRow(stringResource(R.string.vat_title), result.vat)
            AmountRow(stringResource(R.string.vat_gross), result.gross)
        }
    }
}
