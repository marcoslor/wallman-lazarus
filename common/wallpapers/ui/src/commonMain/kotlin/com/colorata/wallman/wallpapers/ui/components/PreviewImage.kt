package com.colorata.wallman.wallpapers.ui.components

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.colorata.wallman.core.data.bitmapAsset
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
 */
@Composable
internal fun PreviewImage(
    resource: String,
    contentDescription: String,
    modifier: Modifier = Modifier
) {
    val rotationState = rememberRotationState()
    Box(
        modifier
            .detectRotation(rotationState)
            .displayRotation(rotationState, layer = 0.5f)
            .clip(PosterShape)
            .background(MaterialTheme.colorScheme.surfaceContainerHighest)
            .semantics { this.contentDescription = contentDescription },
    ) {
        Image(
            bitmap = bitmapAsset(resource),
            contentDescription = null,
            modifier = Modifier.fillMaxSize(),
            contentScale = ContentScale.Crop
        )
    }
}

@LightDarkPreview
@Composable
private fun PreviewImagePreview() {
    WallManPreviewTheme {
        PreviewImage("", contentDescription = "")
    }
}
