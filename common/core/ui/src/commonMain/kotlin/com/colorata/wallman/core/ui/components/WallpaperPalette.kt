package com.colorata.wallman.core.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.clearAndSetSemantics
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.ui.LightDarkPreview
import com.colorata.wallman.core.ui.theme.WallManPreviewTheme
import com.colorata.wallman.core.ui.theme.spacing

/**
 * The key colours of the current (wallpaper-derived) scheme as overlapping paint chips with a
 * label. It explains why the screen is tinted the way it is and previews the palette the
 * wallpaper produces. The chips are decorative, so accessibility services only read the label.
 */
@Composable
fun WallpaperPalette(
    modifier: Modifier = Modifier,
    chipSize: Dp = 28.dp,
    showLabel: Boolean = true,
) {
    val colors = MaterialTheme.colorScheme
    val label = rememberString(Strings.wallpaperPalette)
    Row(
        modifier.clearAndSetSemantics { contentDescription = label },
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.medium)
    ) {
        Box {
            listOf(colors.primary, colors.secondary, colors.tertiary, colors.primaryContainer)
                .forEachIndexed { index, color ->
                    Box(
                        Modifier
                            .offset(x = chipSize * 0.7f * index)
                            .size(chipSize)
                            .border(2.dp, colors.surface, CircleShape)
                            .background(color, CircleShape)
                    )
                }
            // Reserve the width of the overlapping row.
            Box(Modifier.size(width = chipSize * (1 + 0.7f * 3), height = chipSize))
        }
        if (showLabel) Text(
            label,
            style = MaterialTheme.typography.labelLarge,
            color = colors.onSurfaceVariant
        )
    }
}

@LightDarkPreview
@Composable
private fun WallpaperPalettePreview() {
    WallManPreviewTheme {
        WallpaperPalette()
    }
}
