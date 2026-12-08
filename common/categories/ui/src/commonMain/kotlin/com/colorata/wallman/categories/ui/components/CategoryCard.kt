package com.colorata.wallman.categories.ui.components

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.Image
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.colorata.wallman.categories.api.WallpaperCategory
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.bitmapAsset
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.ui.LightDarkPreview
import com.colorata.wallman.core.ui.theme.WallManContentTheme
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

private val CardCorner = 36.dp
private val CardInset = 8.dp
private val InnerCorner = 8.dp

private fun mosaicShape(topStart: Dp = InnerCorner, topEnd: Dp = InnerCorner): Shape =
    RoundedCornerShape(topStart, topEnd, InnerCorner, InnerCorner)

/**
 * Category poster. Each card is coloured by its own lead wallpaper (content-based scheme), so the
 * four categories read as four distinct blocks before any text is read. A mosaic of three
 * wallpapers sits on top: one large, two stacked, with tight inner corners and outer corners that
 * follow the card. The name is set in poster type with the wallpaper count beneath.
 */
@Composable
fun CategoryCard(
    category: WallpaperCategory,
    wallpapers: ImmutableList<WallpaperI>,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val lead = wallpapers.firstOrNull()
    if (lead == null) {
        CategoryCardContent(category, wallpapers, onClick, modifier)
    } else {
        WallManContentTheme(remember(lead) { lead.firstPreviewRes() }) {
            CategoryCardContent(category, wallpapers, onClick, modifier)
        }
    }
}

@Composable
private fun CategoryCardContent(
    category: WallpaperCategory,
    wallpapers: ImmutableList<WallpaperI>,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val options = remember(wallpapers) { wallpapers.unifiedOptions() }
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()
    val scale by animateFloatAsState(
        if (pressed) 0.97f else 1f, MaterialTheme.motionScheme.fastSpatialSpec(), label = "Card scale"
    )
    val outer = CardCorner - CardInset
    Card(
        onClick = onClick,
        interactionSource = interactionSource,
        shape = RoundedCornerShape(CardCorner),
        colors = CardDefaults.cardColors(
            containerColor = MaterialTheme.colorScheme.primaryContainer,
            contentColor = MaterialTheme.colorScheme.onPrimaryContainer
        ),
        modifier = modifier
            .graphicsLayer {
                scaleX = scale
                scaleY = scale
            }
            .semantics { role = Role.Button }
    ) {
        Column(Modifier.padding(CardInset)) {
            Row(
                Modifier
                    .fillMaxWidth()
                    .height(220.dp),
                horizontalArrangement = Arrangement.spacedBy(4.dp)
            ) {
                MosaicImage(
                    wallpapers.getOrNull(0),
                    mosaicShape(topStart = outer),
                    Modifier
                        .weight(2f)
                        .fillMaxHeight()
                )
                Column(
                    Modifier
                        .weight(1f)
                        .fillMaxHeight(),
                    verticalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    MosaicImage(
                        wallpapers.getOrNull(1),
                        mosaicShape(topEnd = outer),
                        Modifier
                            .weight(1f)
                            .fillMaxWidth()
                    )
                    MosaicImage(
                        wallpapers.getOrNull(2),
                        mosaicShape(),
                        Modifier
                            .weight(1f)
                            .fillMaxWidth()
                    )
                }
            }
            Column(
                Modifier.padding(
                    start = MaterialTheme.spacing.large,
                    end = MaterialTheme.spacing.large,
                    top = MaterialTheme.spacing.large,
                    bottom = MaterialTheme.spacing.large
                ),
                verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.small)
            ) {
                Row(
                    horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.medium),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        text = rememberString(string = category.locale.name),
                        style = MaterialTheme.typography.headlineLargeEmphasized,
                        modifier = Modifier.weight(1f, fill = false)
                    )
                    if (options.hasBadge()) {
                        OptionsBadge(options, containerColor = MaterialTheme.colorScheme.tertiary)
                    }
                }
                Text(
                    text = rememberString(string = category.locale.description),
                    style = MaterialTheme.typography.bodyMedium,
                )
                Text(
                    text = rememberString(Strings.wallpaperCount, wallpapers.size),
                    style = MaterialTheme.typography.labelLargeEmphasized,
                    color = MaterialTheme.colorScheme.primary,
                )
            }
        }
    }
}

@Composable
private fun MosaicImage(wallpaper: WallpaperI?, shape: Shape, modifier: Modifier = Modifier) {
    if (wallpaper == null) return
    Image(
        bitmap = bitmapAsset(remember(wallpaper) { wallpaper.firstPreviewRes() }),
        contentDescription = null,
        modifier = modifier.clip(shape),
        contentScale = ContentScale.Crop
    )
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
