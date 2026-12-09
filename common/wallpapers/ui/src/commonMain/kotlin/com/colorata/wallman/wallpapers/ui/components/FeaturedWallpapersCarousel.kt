package com.colorata.wallman.wallpapers.ui.components

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.carousel.HorizontalCenteredHeroCarousel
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
import com.colorata.wallman.core.data.fullBitmapAsset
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
 * The Explore hero: an M3 centered-hero carousel of featured wallpapers. One tall poster sits in
 * the middle with slivers of its neighbours on both sides, so the screen opens on a single image
 * at near-wallpaper proportions. The poster carries the wallpaper's name in heavy condensed type
 * and its position ("02 / 06"). The caption's opacity is tied to the item's size while it is
 * dragged, so captions never overlap the narrow neighbours; nothing fades on a timer.
 *
 * [onCurrentChange] reports the wallpaper in the middle, which Explore uses to re-theme itself.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun FeaturedWallpapersCarousel(
    wallpapers: ImmutableList<WallpaperI>,
    onClick: (WallpaperI) -> Unit,
    modifier: Modifier = Modifier,
    height: Dp = 460.dp,
    contentPadding: PaddingValues = PaddingValues(horizontal = 16.dp),
    onCurrentChange: (WallpaperI) -> Unit = {}
) {
    if (wallpapers.isEmpty()) return
    val state = rememberCarouselState { wallpapers.size }
    LaunchedEffect(state, wallpapers) {
        snapshotFlow { state.currentItem }.distinctUntilChanged().collect {
            onCurrentChange(wallpapers[it.coerceIn(wallpapers.indices)])
        }
    }
    HorizontalCenteredHeroCarousel(
        state = state,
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
                .maskClip(RoundedCornerShape(36.dp))
                .clickable(role = Role.Button) { onClick(wallpaper) }
                .semantics {
                    contentDescription = name
                    collectionItemInfo = CollectionItemInfo(0, 1, index, 1)
                }
                .testTag("Wallpaper")
        ) {
            Image(
                bitmap = fullBitmapAsset(livePreviewRes(remember(wallpaper) { wallpaper.firstPreviewRes() })),
                contentDescription = null,
                modifier = Modifier.fillMaxSize(),
                contentScale = ContentScale.Crop
            )
            val info = carouselItemDrawInfo
            Column(
                Modifier
                    .fillMaxSize()
                    .graphicsLayer {
                        val fraction = if (info.maxSize > 0f) info.size / info.maxSize else 1f
                        alpha = ((fraction - 0.75f) / 0.25f).coerceIn(0f, 1f)
                    }
                    .background(
                        Brush.verticalGradient(
                            0.5f to Color.Transparent,
                            1f to Color.Black.copy(alpha = 0.72f)
                        )
                    )
                    .padding(24.dp),
                verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.extraSmall, Alignment.Bottom)
            ) {
                Text(
                    text = "%02d / %02d".format(index + 1, wallpapers.size),
                    style = MaterialTheme.typography.labelLargeEmphasized,
                    color = Color.White.copy(alpha = 0.85f),
                )
                Text(
                    text = name,
                    style = MaterialTheme.typography.displaySmallEmphasized,
                    color = Color.White,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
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
