package com.errerererrerer.kalkulator.calc

import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.add
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.int
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonArray

enum class SocialKind(val code: String) {
    FULL("full"),
    PREFERENTIAL("preferential"),
    START_RELIEF("start_relief")
}

/** One's own business, monthly amounts without VAT. A null [year] means the newest one. */
data class BusinessForm(
    val amount: String = "",
    val fromNet: Boolean = false,
    val costs: String = "0",
    val year: Int? = null,
    val social: SocialKind = SocialKind.FULL,
    val labourFund: Boolean = true
) : CalculationForm<BusinessForm> {
    override val isIncomplete: Boolean
        get() = amount.isBlank()

    /** Only the full contributions include the labour fund. */
    val allowsLabourFund: Boolean
        get() = social == SocialKind.FULL

    override fun withoutTypedText(): BusinessForm = copy(amount = "", costs = "")

    override fun toRequest(): JsonObject = buildJsonObject {
        putJsonArray("amounts") { add(amount.withoutSpaces()) }
        if (year != null) put("year", year)
        if (fromNet) put("from_net", true)
        val monthlyCosts = costs.withoutSpaces()
        if (monthlyCosts.isNotEmpty() && monthlyCosts != "0") put("costs", monthlyCosts)
        if (social != SocialKind.FULL) put("social", social.code)
        if (allowsLabourFund && !labourFund) put("labour_fund", false)
    }
}

/** Amounts of a business in the order of the screen; [field] is the name in the Python answer. */
enum class BusinessItem(val field: String) {
    REVENUE("revenue"),
    COSTS("costs"),
    SOCIAL("social"),
    HEALTH("health"),
    TAX("tax"),
    NET("net")
}

/** The same amount under the tax scale and under the flat tax. */
data class BusinessRow(val item: BusinessItem, val scale: String, val flat: String)

/** [month] is the average month of the year. Rows with two zeros are left out. */
data class BusinessResult(
    val year: Int,
    val month: List<BusinessRow>,
    val wholeYear: List<BusinessRow>
)

internal fun readBusiness(answer: JsonObject): BusinessResult {
    fun rows(period: String): List<BusinessRow> {
        val scale = answer.getValue("scale").jsonObject.getValue(period).jsonObject
        val flat = answer.getValue("flat").jsonObject.getValue(period).jsonObject
        return BusinessItem.entries
            .map { BusinessRow(it, scale.amount(it.field), flat.amount(it.field)) }
            .filterNot { it.scale == ZERO_AMOUNT && it.flat == ZERO_AMOUNT }
    }
    return BusinessResult(
        year = answer.getValue("year").jsonPrimitive.int,
        month = rows("month"),
        wholeYear = rows("year")
    )
}
