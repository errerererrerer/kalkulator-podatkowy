package com.errerererrerer.kalkulator

import android.app.Application
import com.errerererrerer.kalkulator.calc.PythonTaxEngine
import com.errerererrerer.kalkulator.calc.TaxCalculator
import kotlinx.coroutines.Dispatchers

class KalkulatorApplication : Application() {
    val calculator: TaxCalculator by lazy { TaxCalculator(PythonTaxEngine(this), Dispatchers.IO) }
}
