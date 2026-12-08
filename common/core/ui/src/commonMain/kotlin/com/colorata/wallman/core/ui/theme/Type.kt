package com.colorata.wallman.core.ui.theme

import androidx.compose.material3.Typography
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.em
import com.colorata.wallman.core.ui.R

private val flexWeights = listOf(
    FontWeight.Normal,
    FontWeight.Medium,
    FontWeight.SemiBold,
    FontWeight.Bold,
    FontWeight.ExtraBold
)

/**
 * Roboto Flex (variable) bound to the weight axis so the reading styles (title, body, label)
 * render with real weight changes rather than synthetic bolding.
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

/**
 * The "poster" cut of Roboto Flex used for display and headline roles: the same variable font
 * pushed to a heavy weight and a narrow width. Condensed, heavy headlines are what give WallMan
 * Lazarus its gallery-wall voice; they also fit long wallpaper names on one or two lines at large
 * sizes. Baseline styles use the heavy cut, emphasized styles the heaviest and narrowest one.
 */
private fun posterFont(weight: Int, width: Float) = FontFamily(
    Font(
        R.font.robot_flex,
        weight = FontWeight(weight.coerceAtMost(1000)),
        variationSettings = FontVariation.Settings(
            FontVariation.weight(weight),
            FontVariation.width(width),
            FontVariation.grade(0),
        )
    )
)

private val Poster = posterFont(weight = 780, width = 40f)
private val PosterEmphasized = posterFont(weight = 900, width = 30f)

private fun TextStyle.flex() = copy(fontFamily = RobotoFlex)

private fun TextStyle.poster(emphasized: Boolean) = copy(
    fontFamily = if (emphasized) PosterEmphasized else Poster,
    // Condensed heavy type needs tighter tracking and leading to read as one block.
    letterSpacing = (-0.01).em,
    lineHeight = fontSize * 1.04f,
)

/**
 * Material 3 Expressive type scale (baseline + emphasized roles from material3 1.5).
 * Display and headline roles use the poster cut; title, body and label roles stay in regular
 * Roboto Flex for comfortable reading.
 */
val Typography: Typography = Typography().let { t ->
    Typography(
        displayLarge = t.displayLarge.poster(false),
        displayMedium = t.displayMedium.poster(false),
        displaySmall = t.displaySmall.poster(false),
        headlineLarge = t.headlineLarge.poster(false),
        headlineMedium = t.headlineMedium.poster(false),
        headlineSmall = t.headlineSmall.poster(false),
        titleLarge = t.titleLarge.flex(),
        titleMedium = t.titleMedium.flex(),
        titleSmall = t.titleSmall.flex(),
        bodyLarge = t.bodyLarge.flex(),
        bodyMedium = t.bodyMedium.flex(),
        bodySmall = t.bodySmall.flex(),
        labelLarge = t.labelLarge.flex(),
        labelMedium = t.labelMedium.flex(),
        labelSmall = t.labelSmall.flex(),
        displayLargeEmphasized = t.displayLargeEmphasized.poster(true),
        displayMediumEmphasized = t.displayMediumEmphasized.poster(true),
        displaySmallEmphasized = t.displaySmallEmphasized.poster(true),
        headlineLargeEmphasized = t.headlineLargeEmphasized.poster(true),
        headlineMediumEmphasized = t.headlineMediumEmphasized.poster(true),
        headlineSmallEmphasized = t.headlineSmallEmphasized.poster(true),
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
