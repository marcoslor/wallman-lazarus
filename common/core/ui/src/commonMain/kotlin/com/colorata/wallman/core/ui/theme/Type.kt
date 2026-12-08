package com.colorata.wallman.core.ui.theme

import androidx.compose.material3.Typography
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import com.colorata.wallman.core.ui.R

private val flexWeights = listOf(
    FontWeight.Normal,
    FontWeight.Medium,
    FontWeight.SemiBold,
    FontWeight.Bold,
    FontWeight.ExtraBold
)

/**
 * Roboto Flex (variable) bound to the weight axis so the Material type scale, and its emphasized
 * variants, render with real weight changes rather than synthetic bolding.
 */
val RobotoFlex: FontFamily = FontFamily(
    flexWeights.map { weight ->
        Font(
            R.font.robot_flex,
            weight = weight,
            variationSettings = FontVariation.Settings(FontVariation.weight(weight.weight))
        )
    }
)

private fun TextStyle.flex() = copy(fontFamily = RobotoFlex)

/**
 * Material 3 Expressive type scale: baseline + emphasized styles (Typography tokens from
 * material3 1.5), all set in Roboto Flex. Display/headline emphasized styles are used for hero
 * titles; label emphasized styles for primary actions.
 */
val Typography: Typography = Typography().let { t ->
    Typography(
        displayLarge = t.displayLarge.flex(),
        displayMedium = t.displayMedium.flex(),
        displaySmall = t.displaySmall.flex(),
        headlineLarge = t.headlineLarge.flex(),
        headlineMedium = t.headlineMedium.flex(),
        headlineSmall = t.headlineSmall.flex(),
        titleLarge = t.titleLarge.flex(),
        titleMedium = t.titleMedium.flex(),
        titleSmall = t.titleSmall.flex(),
        bodyLarge = t.bodyLarge.flex(),
        bodyMedium = t.bodyMedium.flex(),
        bodySmall = t.bodySmall.flex(),
        labelLarge = t.labelLarge.flex(),
        labelMedium = t.labelMedium.flex(),
        labelSmall = t.labelSmall.flex(),
        displayLargeEmphasized = t.displayLargeEmphasized.flex(),
        displayMediumEmphasized = t.displayMediumEmphasized.flex(),
        displaySmallEmphasized = t.displaySmallEmphasized.flex(),
        headlineLargeEmphasized = t.headlineLargeEmphasized.flex(),
        headlineMediumEmphasized = t.headlineMediumEmphasized.flex(),
        headlineSmallEmphasized = t.headlineSmallEmphasized.flex(),
        titleLargeEmphasized = t.titleLargeEmphasized.flex(),
        titleMediumEmphasized = t.titleMediumEmphasized.flex(),
        titleSmallEmphasized = t.titleSmallEmphasized.flex(),
        bodyLargeEmphasized = t.bodyLargeEmphasized.flex(),
        bodyMediumEmphasized = t.bodyMediumEmphasized.flex(),
        bodySmallEmphasized = t.bodySmallEmphasized.flex(),
        labelLargeEmphasized = t.labelLargeEmphasized.flex(),
        labelMediumEmphasized = t.labelMediumEmphasized.flex(),
        labelSmallEmphasized = t.labelSmallEmphasized.flex(),
    )
}
