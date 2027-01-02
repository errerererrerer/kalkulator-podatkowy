package com.errerererrerer.kalkulator

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.errerererrerer.kalkulator.calc.BusinessForm
import com.errerererrerer.kalkulator.calc.SalaryForm
import com.errerererrerer.kalkulator.calc.TaxCalculator
import com.errerererrerer.kalkulator.calc.TaxEngineException
import com.errerererrerer.kalkulator.calc.VatForm
import com.errerererrerer.kalkulator.form.FormCalculation
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.launch

class CalculatorViewModel(private val calculator: TaxCalculator) : ViewModel() {
    val salary = FormCalculation(viewModelScope, SalaryForm(FIRST_AMOUNT), calculator::salary)
    val business = FormCalculation(viewModelScope, BusinessForm(), calculator::business)
    val vat = FormCalculation(viewModelScope, VatForm(), calculator::vat)

    private val mutableYears = MutableStateFlow(emptyList<Int>())

    /** The years with known rates, empty until the first result. */
    val years: StateFlow<List<Int>> = mutableYears.asStateFlow()

    init {
        viewModelScope.launch {
            salary.state.first { !it.updating }
            mutableYears.value = try {
                calculator.years()
            } catch (_: TaxEngineException) {
                emptyList()
            }
        }
    }

    private companion object {
        const val FIRST_AMOUNT = "8000"
    }
}
