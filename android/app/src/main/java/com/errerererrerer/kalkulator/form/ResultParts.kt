package com.errerererrerer.kalkulator.form

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.errerererrerer.kalkulator.R
import com.errerererrerer.kalkulator.calc.RejectedField

private const val OLD_RESULT_ALPHA = 0.5f

/** The frame of a tab: a title, the content and the note that this is not tax advice. */
@Composable
fun TabPage(
    title: String,
    modifier: Modifier = Modifier,
    content: @Composable ColumnScope.() -> Unit
) {
    Column(
        modifier = modifier
            .verticalScroll(rememberScrollState())
            .padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        Text(text = title, style = MaterialTheme.typography.headlineMedium)
        content()
        Text(
            text = stringResource(R.string.not_advice),
            style = MaterialTheme.typography.bodySmall
        )
    }
}

fun Outcome<*>.messageFor(field: RejectedField): String? =
    (this as? Outcome.Rejected)?.takeIf { it.field == field }?.message

/** A refusal shows nothing here, because its message is next to the refused field. */
@Composable
fun <R> OutcomeView(
    state: FormState<*, R>,
    incompleteText: String,
    content: @Composable ColumnScope.(R) -> Unit
) {
    Column(
        modifier = Modifier
            .heightIn(min = 88.dp)
            .alpha(if (state.updating) OLD_RESULT_ALPHA else 1f),
        verticalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        when (val outcome = state.outcome) {
            Outcome.Loading -> Row(
                horizontalArrangement = Arrangement.spacedBy(12.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                CircularProgressIndicator(modifier = Modifier.size(24.dp))
                Text(stringResource(R.string.loading))
            }
            Outcome.Incomplete -> Text(incompleteText)
            is Outcome.Done -> content(outcome.result)
            is Outcome.Rejected -> Unit
            Outcome.Failed -> Text(
                text = stringResource(R.string.calculation_failed),
                color = MaterialTheme.colorScheme.error
            )
        }
    }
}

@Composable
fun SectionTitle(text: String) {
    Text(
        text = text,
        modifier = Modifier.padding(top = 8.dp),
        style = MaterialTheme.typography.titleMedium
    )
}

@Composable
fun BigAmount(label: String, amount: String) {
    Text(label)
    Text(
        text = stringResource(R.string.amount, amount),
        style = MaterialTheme.typography.displaySmall
    )
}

@Composable
fun AmountRow(label: String, amount: String) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        Text(text = label, modifier = Modifier.weight(1f))
        Text(stringResource(R.string.amount, amount))
    }
}

/** A table row: the first cell is a name, the others are numbers aligned to the right. */
@Composable
fun TableRow(name: String, cells: List<String>, strong: Boolean = false) {
    val weight = if (strong) FontWeight.Bold else null
    Row(
        modifier = Modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(8.dp)
    ) {
        Text(
            text = name,
            modifier = Modifier.weight(1f),
            fontWeight = weight,
            style = MaterialTheme.typography.bodyMedium
        )
        for (cell in cells) {
            Text(
                text = cell,
                modifier = Modifier.weight(1f),
                fontWeight = weight,
                textAlign = TextAlign.End,
                style = MaterialTheme.typography.bodyMedium
            )
        }
    }
}
