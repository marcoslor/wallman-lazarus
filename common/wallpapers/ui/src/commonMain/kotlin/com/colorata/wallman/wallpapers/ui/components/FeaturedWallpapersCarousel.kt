package com.colorata.wallman.wallpapers.ui.components

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.carousel.HorizontalMultiBrowseCarousel
import androidx.compose.material3.carousel.rememberCarouselState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.CollectionInfo
import androidx.compose.ui.semantics.CollectionItemInfo
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.collectionInfo
import androidx.compose.ui.semantics.collectionItemInfo
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.colorata.wallman.core.data.bitmapAsset
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.ui.LightDarkPreview
import com.colorata.wallman.core.ui.theme.WallManPreviewTheme
import com.colorata.wallman.core.ui.theme.spacing
import com.colorata.wallman.wallpapers.WallpaperI
import com.colorata.wallman.wallpapers.firstPreviewRes
import com.colorata.wallman.wallpapers.shortName
import com.colorata.wallman.wallpapers.walls
import kotlinx.collections.immutable.ImmutableList
import kotlinx.collections.immutable.toImmutableList
import kotlinx.coroutines.flow.distinctUntilChanged

/**
 * Featured wallpapers as an M3 multi-browse carousel: one large hero item plus medium and small
 * peeking items. Items are mask-clipped with the extra-large shape, and the label fades in as an
 * item grows to full size.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun FeaturedWallpapersCarousel(
    wallpapers: ImmutableList<WallpaperI>,
    onClick: (WallpaperI) -> Unit,
    modifier: Modifier = Modifier,
    height: Dp = 320.dp,
    contentPadding: PaddingValues = PaddingValues(horizontal = 16.dp),
    onWallpaperRotation: (WallpaperI) -> Unit = {}
) {
    if (wallpapers.isEmpty()) return
    val state = rememberCarouselState { wallpapers.size }
    LaunchedEffect(state, wallpapers) {
        snapshotFlow { state.currentItem }.distinctUntilChanged().collect {
            onWallpaperRotation(wallpapers[it.coerceIn(wallpapers.indices)])
        }
    }
    HorizontalMultiBrowseCarousel(
        state = state,
        preferredItemWidth = 260.dp,
        itemSpacing = MaterialTheme.spacing.small,
        contentPadding = contentPadding,
        modifier = modifier
            .fillMaxWidth()
            .height(height)
            // TalkBack announces "item N of M" from the collection semantics (M3 carousel a11y).
            .semantics { collectionInfo = CollectionInfo(rowCount = 1, columnCount = wallpapers.size) }
    ) { index ->
        val wallpaper = wallpapers[index]
        val name = rememberString(remember(wallpaper) { wallpaper.shortName() })
        Box(
            Modifier
                .fillMaxSize()
                .maskClip(MaterialTheme.shapes.extraLarge)
                .clickable(role = Role.Button) { onClick(wallpaper) }
                .semantics {
                    contentDescription = name
                    collectionItemInfo = CollectionItemInfo(0, 1, index, 1)
                }
                .testTag("Wallpaper")
        ) {
            Image(
                bitmap = bitmapAsset(remember(wallpaper) { wallpaper.firstPreviewRes() }),
                contentDescription = null,
                modifier = Modifier.fillMaxSize(),
                contentScale = ContentScale.Crop
            )
            val info = carouselItemDrawInfo
            Box(
                Modifier
                    .fillMaxSize()
                    .graphicsLayer {
                        // Fade the label in as the item approaches its full (hero) size.
                        val fraction = if (info.maxSize > 0f) info.size / info.maxSize else 1f
                        alpha = ((fraction - 0.9f) / 0.1f).coerceIn(0f, 1f)
                    }
                    .background(
                        Brush.verticalGradient(
                            0.55f to Color.Transparent,
                            1f to Color.Black.copy(alpha = 0.6f)
                        )
                    ),
                contentAlignment = Alignment.BottomStart
            ) {
                Text(
                    text = name,
                    style = MaterialTheme.typography.headlineSmallEmphasized,
                    color = Color.White,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.padding(20.dp)
                )
            }
        }
    }
}

@LightDarkPreview
@Composable
private fun FeaturedWallpapersCarouselPreview() {
    WallManPreviewTheme {
        FeaturedWallpapersCarousel(walls.take(5).toImmutableList(), onClick = {})
    }
}
