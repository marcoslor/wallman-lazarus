package com.colorata.wallman.wallpapers.ui.components

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import com.colorata.wallman.core.data.bitmapAsset
import com.colorata.wallman.core.ui.LightDarkPreview
import com.colorata.wallman.core.ui.modifiers.detectRotation
import com.colorata.wallman.core.ui.modifiers.displayRotation
import com.colorata.wallman.core.ui.modifiers.rememberRotationState
import com.colorata.wallman.core.ui.shapes.rememberMorphingShape
import com.colorata.wallman.core.ui.shapes.wallpaperShapeFor
import com.colorata.wallman.core.ui.theme.WallManPreviewTheme

/**
 * Hero image of the details screen. Each variant has its own shape from the Material shape
 * library; switching variants morphs between them on the slow spatial spring while the image
 * cross-fades. Dragging the image still tilts it in 3D, as in the original app.
 */
@Composable
internal fun PreviewImage(
    resource: String,
    contentDescription: String,
    modifier: Modifier = Modifier
) {
    val rotationState = rememberRotationState()
    val shape = rememberMorphingShape(wallpaperShapeFor(resource))
    val motion = MaterialTheme.motionScheme
    Box(
        modifier
            .aspectRatio(1f)
            .detectRotation(rotationState)
            .displayRotation(rotationState, layer = 0.5f)
            .clip(shape)
            .background(MaterialTheme.colorScheme.surfaceContainerHighest)
            .semantics { this.contentDescription = contentDescription },
        contentAlignment = Alignment.Center
    ) {
        AnimatedContent(
            targetState = resource,
            transitionSpec = {
                (fadeIn(motion.slowEffectsSpec()) + scaleIn(motion.slowSpatialSpec(), initialScale = 1.1f))
                    .togetherWith(fadeOut(motion.fastEffectsSpec()))
            },
            label = "Preview image",
            modifier = Modifier.fillMaxSize()
        ) { imageName ->
            Image(
                bitmap = bitmapAsset(imageName),
                contentDescription = null,
                modifier = Modifier.fillMaxSize(),
                contentScale = ContentScale.Crop
            )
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
