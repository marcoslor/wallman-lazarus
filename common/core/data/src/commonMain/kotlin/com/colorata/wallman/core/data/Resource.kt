package com.colorata.wallman.core.data

import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.painter.Painter

@Immutable
sealed interface Resource {
    enum class Drawable: Resource {
        LOGO,
        CIRCLE,
        CLEVER,
        SCALLOP,
        SQUARE
    }
}

/**
 * Wallpaper previews bundled with the app, in two sizes: a small one (short side 540 px) for
 * cards, the variant picker and colour extraction, and a full one (short side 1080 px) for the
 * details poster and the featured carousel.
 */
interface BitmapAssetStore {
    /** Small preview, decoded on the calling thread (cheap) and memory-cached. */
    fun get(assetName: String): ImageBitmap

    /** Full preview if it is already decoded, else null. */
    fun peekFull(assetName: String): ImageBitmap? = null

    /** Full preview, decoded off the main thread. Falls back to the small one. */
    suspend fun getFull(assetName: String): ImageBitmap = get(assetName)
}

val LocalBitmapAssetStore =
    compositionLocalOf<BitmapAssetStore> { error("No LocalBitmapAssetStore is provided") }


@Composable
expect fun painterDrawable(resource: Resource.Drawable): Painter

@Composable
expect fun bitmapAsset(assetName: String): ImageBitmap

/**
 * Full-resolution preview: the small one on the first frame (so layout and colours never wait),
 * swapped for the full one as soon as it is decoded.
 */
@Composable
expect fun fullBitmapAsset(assetName: String): ImageBitmap