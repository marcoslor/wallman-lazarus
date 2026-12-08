package com.colorata.wallman.core.ui.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.ColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asAndroidBitmap
import com.colorata.wallman.core.data.bitmapAsset
import com.colorata.wallman.core.data.memoizeHash
import com.colorata.wallman.core.ui.util.ProvideWindowSize
import dev.sasikanth.material.color.utilities.hct.Hct
import dev.sasikanth.material.color.utilities.quantize.QuantizerCelebi
import dev.sasikanth.material.color.utilities.scheme.SchemeContent
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

/**
 * Uses Material Color Utilities api to find dominant color.
 * @param chroma chroma of generated color
 */
private fun ImageBitmap.overallDominantColor(chroma: Int = 30): Int {
    val buffer = IntArray(width * height)
    asAndroidBitmap().getPixels(buffer, 0, width, 0, 0, width, height)
    return QuantizerCelebi.quantize(buffer, maxColors = 1).toList()[0].first.let {
        Hct
            .fromInt(it)
            .apply { setChroma(chroma.toDouble()) }
            .toInt()
    }
}

/**
 * Content-based scheme (Material "content" dynamic color) derived from a wallpaper preview, so the
 * details screen is tinted by the wallpaper it shows. All roles, including surface containers,
 * come from the generated scheme.
 */
fun ImageBitmap.extractColorScheme(darkTheme: Boolean): ColorScheme {
    val dominant = overallDominantColor()
    return SchemeContent(Hct.fromInt(dominant), darkTheme, 0.0).toColorScheme()
}

private val extractedColors =
    memoizeHash({ assetName: String, (_, darkTheme) -> assetName to darkTheme }) { _: String, pair: Pair<ImageBitmap, Boolean> ->
        val (bitmap, darkTheme) = pair
        bitmap.extractColorScheme(darkTheme)
    }

@Composable
fun WallManContentTheme(
    assetName: String,
    darkTheme: Boolean = isSystemInDarkTheme(),
    content: @Composable () -> Unit
) {
    val image = bitmapAsset(assetName)
    var colorScheme by remember { mutableStateOf<ColorScheme?>(null) }
    LaunchedEffect(assetName, darkTheme) {
        colorScheme = withContext(Dispatchers.Default) {
            extractedColors(assetName, image to darkTheme)
        }
    }

    val finalColorScheme = colorScheme ?: wallManColorScheme(darkTheme)
    CompositionLocalProvider(
        LocalSpacing provides Spacing(),
    ) {
        ProvideWindowSize {
            WallManMaterialTheme(finalColorScheme) {
                content()
            }
        }
    }
}
