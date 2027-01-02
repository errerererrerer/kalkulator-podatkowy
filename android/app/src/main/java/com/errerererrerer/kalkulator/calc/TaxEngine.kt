package com.errerererrerer.kalkulator.calc

/** Runs one request of the Python bridge. Blocks, so callers use a background thread. */
fun interface TaxEngine {
    fun answer(kind: String, body: String): String
}

class TaxEngineException(message: String, cause: Throwable? = null) : Exception(message, cause)
