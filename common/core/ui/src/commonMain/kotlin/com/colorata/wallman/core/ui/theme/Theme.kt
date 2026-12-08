package com.colorata.wallman.core.ui.theme

import android.os.Build
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Box
import androidx.compose.material3.ColorScheme
import androidx.compose.material3.MaterialExpressiveTheme
import androidx.compose.material3.MotionScheme
import androidx.compose.material3.Shapes
import androidx.compose.material3.Surface
import androidx.compose.material3.dynamicDarkColorScheme
import androidx.compose.material3.dynamicLightColorScheme
import androidx.compose.material3.windowsizeclass.ExperimentalMaterial3WindowSizeClassApi
import androidx.compose.material3.windowsizeclass.WindowSizeClass
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.DpSize
import androidx.compose.ui.unit.toSize
import com.colorata.wallman.core.ui.util.ProvideBitmapAssetStorePreview
import com.colorata.wallman.core.ui.util.ProvideWindowSize

/** Material 3 Expressive shape scale (includes the large-increased / extra-extra-large steps). */
val WallManShapes = Shapes()

/** Expressive motion: spatial springs that overshoot slightly, effects springs that don't. */
val WallManMotion: MotionScheme = MotionScheme.expressive()

/**
 * Dynamic color (Android 12+) with a seed-based tonal-spot fallback that fills every role,
 * including surface containers.
 */
@Composable
fun wallManColorScheme(darkTheme: Boolean, dynamicColor: Boolean = true): ColorScheme =
    if (dynamicColor && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
        val context = LocalContext.current
        if (darkTheme) dynamicDarkColorScheme(context) else dynamicLightColorScheme(context)
    } else if (darkTheme) DarkColorScheme else LightColorScheme

@Composable
internal fun WallManMaterialTheme(colorScheme: ColorScheme, content: @Composable () -> Unit) {
    MaterialExpressiveTheme(
        colorScheme = colorScheme,
        motionScheme = WallManMotion,
        shapes = WallManShapes,
        typography = Typography,
        content = content
    )
}

@Composable
fun WallManTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    dynamicColor: Boolean = true,
    content: @Composable () -> Unit
) {
    val colorScheme = wallManColorScheme(darkTheme, dynamicColor)
    CompositionLocalProvider(
        LocalSpacing provides remember { Spacing() },
    ) {
        ProvideWindowSize {
            WallManMaterialTheme(colorScheme) {
                Surface {
                    content()
                }
            }
        }
    }
}


@OptIn(ExperimentalMaterial3WindowSizeClassApi::class)
@Composable
fun WallManPreviewTheme(
    darkTheme: Boolean = isSystemInDarkTheme(),
    colorScheme: ColorScheme? = null,
    dynamicColor: Boolean = true,
    content: @Composable () -> Unit
) {
    val finalColorScheme = colorScheme ?: wallManColorScheme(darkTheme, dynamicColor)

    var windowSize by remember { mutableStateOf(WindowSizeClass.calculateFromSize(DpSize.Zero)) }
    val density = LocalDensity.current
    CompositionLocalProvider(
        LocalSpacing provides Spacing(),
    ) {
        Box(Modifier.onSizeChanged {
            with(density) { windowSize = WindowSizeClass.calculateFromSize(it.toSize().toDpSize()) }
        }) {
            ProvideBitmapAssetStorePreview {
                ProvideWindowSize(windowSize) {
                    WallManMaterialTheme(finalColorScheme) {
                        Surface {
                            content()
                        }
                    }
                }
            }
        }
    }
}
