package com.colorata.wallman.wallpapers.ui.components

import androidx.compose.animation.Crossfade
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.foundation.layout.padding
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.ui.theme.spacing
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.colorata.wallman.core.data.fullBitmapAsset
import com.colorata.wallman.core.ui.LightDarkPreview
import com.colorata.wallman.core.ui.modifiers.detectRotation
import com.colorata.wallman.core.ui.modifiers.displayRotation
import com.colorata.wallman.core.ui.modifiers.rememberRotationState
import com.colorata.wallman.core.ui.theme.WallManPreviewTheme

/** Corner of the details poster: rounder than the gallery cards, so the hero reads as "picked up". */
private val PosterShape = RoundedCornerShape(40.dp)

/**
 * Hero image of the details screen: the wallpaper as a tall poster. Switching variants swaps the
 * picture immediately (the variant picker already shows the change). Dragging the image still
 * tilts it in 3D, as in the original app.
 *
 * With a [motion] clip, the poster is a Live Photo of the wallpaper (see [MotionPreview]): it
 * moves while [live] is set, otherwise it rests on the still and plays while touched and held.
 * Its still cross-fades when [resource] changes, as it does between a night shot and the static
 * picture.
 */
@Composable
internal fun PreviewImage(
    resource: String,
    contentDescription: String,
    modifier: Modifier = Modifier,
    motion: MotionClip? = null,
    live: Boolean = false,
) {
    val rotationState = rememberRotationState()
    val bitmap = fullBitmapAsset(resource)
    Box(
        modifier
            .detectRotation(rotationState)
            .displayRotation(rotationState, layer = 0.5f)
            .clip(PosterShape)
            .background(MaterialTheme.colorScheme.surfaceContainerHighest)
            .semantics { this.contentDescription = contentDescription },
    ) {
        if (motion == null) {
            Image(
                bitmap = bitmap,
                contentDescription = null,
                modifier = Modifier.fillMaxSize(),
                contentScale = ContentScale.Crop
            )
        } else {
            MotionPreview(
                clip = motion,
                live = live,
                aspectRatio = bitmap.width.toFloat() / bitmap.height,
                modifier = Modifier.fillMaxSize()
            ) { alpha ->
                // The still changes between the static picture and a night shot with Dynamic/Static.
                Crossfade(bitmap, Modifier.graphicsLayer { this.alpha = alpha() }, tween(240), "Still") {
                    Image(
                        bitmap = it,
                        contentDescription = null,
                        modifier = Modifier.fillMaxSize(),
                        contentScale = ContentScale.Crop
                    )
                }
            }
            if (!live) {
                val hint = rememberString(Strings.holdToPlay)
                LiveTag(
                    rememberString(Strings.live),
                    Modifier
                        .align(Alignment.TopEnd)
                        .padding(MaterialTheme.spacing.large)
                        .semantics { this.contentDescription = hint }
                )
            }
        }
    }
}

@LightDarkPreview
@Composable
private fun PreviewImagePreview() {
    WallManPreviewTheme {
        PreviewImage("", contentDescription = "")
    }
}
