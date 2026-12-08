package com.colorata.wallman.core.ui.util

import android.app.Activity
import androidx.compose.material3.windowsizeclass.ExperimentalMaterial3WindowSizeClassApi
import androidx.compose.material3.windowsizeclass.WindowHeightSizeClass
import androidx.compose.material3.windowsizeclass.WindowSizeClass
import androidx.compose.material3.windowsizeclass.WindowWidthSizeClass
import androidx.compose.material3.windowsizeclass.calculateWindowSizeClass
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.ui.platform.LocalContext

@OptIn(ExperimentalMaterial3WindowSizeClassApi::class)
@Composable
fun rememberWindowSize() = calculateWindowSizeClass(LocalContext.current as Activity)

val LocalWindowSizeConfiguration =
    compositionLocalOf<WindowSizeClass> { error("No windowSize is provided") }

/** Compact width (phones in portrait) or compact height (phones in landscape). */
fun WindowSizeClass.isCompact(): Boolean =
    widthSizeClass == WindowWidthSizeClass.Compact || heightSizeClass == WindowHeightSizeClass.Compact

/** Compact width only: the bottom navigation bar layout. */
fun WindowSizeClass.isCompactWidth(): Boolean = widthSizeClass == WindowWidthSizeClass.Compact

@Composable
fun ProvideWindowSize(
    windowSize: WindowSizeClass = rememberWindowSize(),
    content: @Composable () -> Unit
) {
    CompositionLocalProvider(LocalWindowSizeConfiguration provides windowSize) {
        content()
    }
}
