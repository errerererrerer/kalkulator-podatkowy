package com.errerererrerer.kalkulator

import androidx.annotation.DrawableRes
import androidx.annotation.StringRes
import androidx.compose.foundation.layout.consumeWindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.saveable.rememberSaveableStateHolder
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.res.stringResource
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.errerererrerer.kalkulator.business.BusinessScreen
import com.errerererrerer.kalkulator.salary.SalaryScreen
import com.errerererrerer.kalkulator.vat.VatScreen

private enum class Tab(@StringRes val label: Int, @DrawableRes val icon: Int) {
    CONTRACT(R.string.contract_tab, R.drawable.ic_tab_contract),
    BUSINESS(R.string.business_tab, R.drawable.ic_tab_business),
    VAT(R.string.vat_title, R.drawable.ic_tab_vat)
}

@Composable
fun MainScreen(viewModel: CalculatorViewModel) {
    var selected by rememberSaveable { mutableStateOf(Tab.CONTRACT) }
    // keeps the scroll position and the open options of the tabs that are not shown
    val tabStates = rememberSaveableStateHolder()
    Scaffold(
        bottomBar = {
            NavigationBar {
                for (tab in Tab.entries) {
                    NavigationBarItem(
                        selected = tab == selected,
                        onClick = { selected = tab },
                        icon = { Icon(painterResource(tab.icon), contentDescription = null) },
                        label = { Text(stringResource(tab.label)) }
                    )
                }
            }
        }
    ) { padding ->
        val page = Modifier
            .fillMaxSize()
            .padding(padding)
            .consumeWindowInsets(padding)
            .imePadding()
        tabStates.SaveableStateProvider(selected.name) {
            TabContent(selected, viewModel, page)
        }
    }
}

@Composable
private fun TabContent(tab: Tab, viewModel: CalculatorViewModel, modifier: Modifier) {
    val years by viewModel.years.collectAsStateWithLifecycle()
    when (tab) {
        Tab.CONTRACT -> {
            val state by viewModel.salary.state.collectAsStateWithLifecycle()
            SalaryScreen(state, years, viewModel.salary::change, modifier)
        }
        Tab.BUSINESS -> {
            val state by viewModel.business.state.collectAsStateWithLifecycle()
            BusinessScreen(state, years, viewModel.business::change, modifier)
        }
        Tab.VAT -> {
            val state by viewModel.vat.state.collectAsStateWithLifecycle()
            VatScreen(state, viewModel.vat::change, modifier)
        }
    }
}
