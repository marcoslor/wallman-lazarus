package com.colorata.wallman.wallpapers.ui.components

import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.indication
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.ripple
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.bitmapAsset
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.ui.theme.WallManPreviewTheme
import com.colorata.wallman.core.ui.theme.spacing
import com.colorata.wallman.wallpapers.WallpaperI
import com.colorata.wallman.wallpapers.WallpaperOptions
import com.colorata.wallman.wallpapers.countIcon
import com.colorata.wallman.wallpapers.firstPreviewRes
import com.colorata.wallman.wallpapers.maxWallpaperCount
import com.colorata.wallman.wallpapers.shortName
import com.colorata.wallman.wallpapers.supportsDynamicWallpapers
import com.colorata.wallman.ui.icons.Bolt
import com.colorata.wallman.wallpapers.walls

/**
 * Gallery card for the masonry grid. The image is the card: no container, just the picture at
 * the [aspectRatio] the grid's rhythm asks for, with a caption underneath. Pressing it rounds the
 * corners further and squishes it slightly on the fast spatial spring, so the touch is felt on
 * the image itself.
 */
@Composable
fun WallpaperCard(
    wallpaper: WallpaperI,
    modifier: Modifier = Modifier,
    aspectRatio: Float = 0.8f,
    onClick: () -> Unit = { }
) {
    val interactionSource = remember { MutableInteractionSource() }
    val pressed by interactionSource.collectIsPressedAsState()
    val motion = MaterialTheme.motionScheme
    val corner by animateDpAsState(
        if (pressed) 56.dp else 24.dp, motion.fastSpatialSpec(), label = "Card corner"
    )
    val scale by animateFloatAsState(
        if (pressed) 0.96f else 1f, motion.fastSpatialSpec(), label = "Card scale"
    )
    val name = rememberString(string = remember(wallpaper) { wallpaper.shortName() })
    val count = remember(wallpaper) { wallpaper.maxWallpaperCount() }
    val countLabel = if (count > 1) rememberString(Strings.wallpaperCount, count) else null
    val live = remember(wallpaper) { wallpaper.supportsDynamicWallpapers() }
    val liveLabel = if (live) rememberString(Strings.live) else null
    Column(
        modifier
            .graphicsLayer {
                scaleX = scale
                scaleY = scale
            }
            .clickable(
                interactionSource = interactionSource,
                indication = null,
                role = Role.Button,
                onClick = onClick
            )
            .semantics(mergeDescendants = true) {
                contentDescription = listOfNotNull(name, liveLabel, countLabel).joinToString(", ")
            },
        verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.small)
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .aspectRatio(aspectRatio)
                .clip(RoundedCornerShape(corner))
                .background(MaterialTheme.colorScheme.surfaceContainerHighest)
                // The ripple lives on the image so it follows the morphing corners.
                .indication(interactionSource, ripple())
        ) {
            Image(
                bitmap = bitmapAsset(livePreviewRes(remember(wallpaper) { wallpaper.firstPreviewRes() })),
                contentDescription = null,
                modifier = Modifier.fillMaxSize(),
                contentScale = ContentScale.Crop
            )
            val options = wallpaper.options
            if (options.isNew || options.isRetro) {
                OptionsBadge(
                    options, Modifier
                        .padding(MaterialTheme.spacing.medium)
                        .align(Alignment.TopStart)
                )
            }
            if (liveLabel != null) {
                LiveTag(
                    liveLabel,
                    Modifier
                        .align(Alignment.BottomStart)
                        .padding(MaterialTheme.spacing.medium)
                )
            }
            val countIcon = remember(wallpaper) { wallpaper.countIcon() }
            if (countIcon != null) {
                Icon(
                    imageVector = countIcon,
                    contentDescription = null,
                    modifier = Modifier
                        .align(Alignment.BottomEnd)
                        .padding(MaterialTheme.spacing.medium)
                        .clip(CircleShape)
                        .background(MaterialTheme.colorScheme.primaryContainer)
                        .padding(MaterialTheme.spacing.small)
                        .size(18.dp),
                    tint = MaterialTheme.colorScheme.onPrimaryContainer
                )
            }
        }

        Text(
            text = name,
            style = MaterialTheme.typography.titleSmallEmphasized,
            color = MaterialTheme.colorScheme.onSurface,
            overflow = TextOverflow.Ellipsis,
            maxLines = 2,
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = MaterialTheme.spacing.extraSmall)
        )
    }
}

/** "Live" pill on wallpapers that move: the bolt the Dynamic toggle uses, plus the word. */
@Composable
fun LiveTag(label: String, modifier: Modifier = Modifier) {
    Row(
        modifier
            .clip(CircleShape)
            .background(MaterialTheme.colorScheme.secondaryContainer)
            .padding(start = 8.dp, end = 10.dp, top = 4.dp, bottom = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(4.dp)
    ) {
        Icon(
            Icons.Default.Bolt,
            contentDescription = null,
            modifier = Modifier.size(16.dp),
            tint = MaterialTheme.colorScheme.onSecondaryContainer
        )
        Text(
            label,
            style = MaterialTheme.typography.labelMediumEmphasized,
            color = MaterialTheme.colorScheme.onSecondaryContainer
        )
    }
}

@Preview(widthDp = 200, heightDp = 300)
@Composable
private fun WallpaperCardPreview() {
    WallManPreviewTheme {
        WallpaperCard(walls.last().copy(options = WallpaperOptions(isRetro = true)))
    }
}
