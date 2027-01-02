package com.errerererrerer.kalkulator.calc

import android.content.Context
import com.chaquo.python.PyException
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform

/** Calls taxcalc.bridge. The first call starts Python. */
class PythonTaxEngine(private val context: Context) : TaxEngine {
    private val bridge: PyObject by lazy {
        if (!Python.isStarted()) {
            Python.start(AndroidPlatform(context))
        }
        Python.getInstance().getModule("taxcalc.bridge")
    }

    override fun answer(kind: String, body: String): String =
        try {
            bridge.callAttr("answer", kind, body).toString()
        } catch (e: PyException) {
            throw TaxEngineException("The Python call failed", e)
        }
}
