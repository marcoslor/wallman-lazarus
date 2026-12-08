@file:OptIn(ExperimentalMaterial3ExpressiveApi::class)

package com.colorata.wallman.categories.ui.components

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.Image
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.ExperimentalMaterial3ExpressiveApi
import androidx.compose.material3.MaterialShapes
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.toShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.semantics
import com.colorata.wallman.categories.api.WallpaperCategory
import com.colorata.wallman.core.data.bitmapAsset
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.ui.LightDarkPreview
import com.colorata.wallman.core.ui.theme.WallManPreviewTheme
import com.colorata.wallman.core.ui.theme.spacing
import com.colorata.wallman.wallpapers.WallpaperI
import com.colorata.wallman.wallpapers.firstPreviewRes
import com.colorata.wallman.wallpapers.hasBadge
import com.colorata.wallman.wallpapers.ui.components.OptionsBadge
import com.colorata.wallman.wallpapers.unifiedOptions
import com.colorata.wallman.wallpapers.walls
import kotlinx.collections.immutable.ImmutableList
import kotlinx.collections.immutable.toImmutableList

/** Preview trio shapes per category, from the Material shape library. */
private val categoryShapeSets = listOf(
    listOf(MaterialShapes.Cookie9Sided, MaterialShapes.Pill, MaterialShapes.Clover4Leaf),
    listOf(MaterialShapes.Arch, MaterialShapes.Sunny, MaterialShapes.Circle),
    listOf(MaterialShapes.Flower, MaterialShapes.Gem, MaterialShapes.Cookie6Sided),
    listOf(MaterialShapes.SoftBurst, MaterialShapes.Square, MaterialShapes.Puffy),
)

/**
 * Category card: a filled tonal card with three wallpaper previews cut into expressive shapes,
 * an emphasized title (with NEW/RETRO badge) and the category description.
 */
@Composable
fun CategoryCard(
    category: WallpaperCategory,
    wallpapers: ImmutableList<WallpaperI>,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    shapeSet: Int = category.ordinal,
) {
    val options = remember(wallpapers) { wallpapers.unifiedOptions() }
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()
    val scale by animateFloatAsState(
        if (pressed) 0.97f else 1f, MaterialTheme.motionScheme.fastSpatialSpec(), label = "Card scale"
    )
    val shapes = categoryShapeSets[shapeSet % categoryShapeSets.size]
    Card(
        onClick = onClick,
        interactionSource = interactionSource,
        shape = MaterialTheme.shapes.extraLarge,
        colors = CardDefaults.cardColors(containerColor = MaterialTheme.colorScheme.surfaceContainerHigh),
        modifier = modifier
            .graphicsLayer {
                scaleX = scale
                scaleY = scale
            }
            .semantics { role = Role.Button }
    ) {
        Column(
            Modifier.padding(MaterialTheme.spacing.large),
            verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.small)
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.small)
            ) {
                for (index in 0..2) {
                    val wallpaper = wallpapers.getOrNull(index) ?: continue
                    val wide = shapes[index] == MaterialShapes.Pill
                    Image(
                        bitmap = bitmapAsset(wallpaper.firstPreviewRes()),
                        contentDescription = null,
                        modifier = Modifier
                            .weight(if (wide) 1.6f else 1f)
                            .aspectRatio(if (wide) 1.6f else 1f)
                            .clip(shapes[index].toShape()),
                        contentScale = ContentScale.Crop
                    )
                }
            }
            Row(
                horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.small),
                verticalAlignment = Alignment.CenterVertically,
                modifier = Modifier.padding(top = MaterialTheme.spacing.small)
            ) {
                Text(
                    text = rememberString(string = category.locale.name),
                    style = MaterialTheme.typography.headlineSmallEmphasized,
                    color = MaterialTheme.colorScheme.onSurface
                )
                if (options.hasBadge()) {
                    OptionsBadge(options, containerColor = MaterialTheme.colorScheme.tertiary)
                }
            }
            Text(
                text = rememberString(string = category.locale.description),
                style = MaterialTheme.typography.bodyMedium,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
    }
}

@LightDarkPreview
@Composable
private fun CategorySample() {
    WallManPreviewTheme {
        CategoryCard(
            category = WallpaperCategory.Garden,
            walls.takeLast(5).toImmutableList(),
            {})
    }
}
