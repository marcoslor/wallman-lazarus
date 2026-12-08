package com.colorata.wallman.core.ui.components

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.unit.dp
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.bitmapAsset
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.ui.theme.LocalAppWallpaper
import com.colorata.wallman.core.ui.theme.spacing

/**
 * A wide crop of the wallpaper the app is currently dressed in, with its palette and a line
 * saying where the colours come from. Decorative: screen readers get the sentence only. Shows
 * nothing until Explore has picked a featured wallpaper.
 */
@Composable
fun ThemeSourceCard(modifier: Modifier = Modifier) {
    val asset = LocalAppWallpaper.current.value ?: return
    val label = rememberString(Strings.colorsFromFeatured)
    Surface(
        shape = MaterialTheme.shapes.extraLarge,
        color = MaterialTheme.colorScheme.surfaceContainer,
        modifier = modifier
            .fillMaxWidth()
            .height(176.dp)
            .clearAndSetSemantics { contentDescription = label }
    ) {
        Box(Modifier.fillMaxSize()) {
            Image(
                bitmap = bitmapAsset(asset),
                contentDescription = null,
                contentScale = ContentScale.Crop,
                modifier = Modifier.fillMaxSize()
            )
            // Scrim so the white label stays legible over any wallpaper (WCAG AA on the text).
            Box(
                Modifier
                    .fillMaxSize()
                    .background(
                        Brush.verticalGradient(
                            0.35f to Color.Transparent,
                            1f to Color.Black.copy(alpha = 0.72f)
                        )
                    )
            )
            Column(
                Modifier
                    .align(Alignment.BottomStart)
                    .padding(MaterialTheme.spacing.large),
                verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.small)
            ) {
                WallpaperPalette(chipSize = 24.dp, showLabel = false)
                Text(
                    label,
                    style = MaterialTheme.typography.titleMediumEmphasized,
                    color = Color.White,
                )
            }
        }
    }
}
