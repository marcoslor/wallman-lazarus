package com.colorata.wallman.core.ui.components

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.blur
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.dp

@Composable
fun ScreenBackground(
    bitmap: ImageBitmap,
    modifier: Modifier = Modifier,
    imageFraction: Float = 0.5f,
    gradientType: GradientType = GradientType.Vertical,
) {
    val surfaceColor = MaterialTheme.colorScheme.surface
    val fadeSpec = MaterialTheme.motionScheme.slowEffectsSpec<Float>()
    AnimatedContent(bitmap, transitionSpec = {
        fadeIn(fadeSpec) togetherWith fadeOut(fadeSpec)
    }, label = "") { image ->
        Box(
            modifier
                .fillMaxHeight(imageFraction)
                .fillMaxWidth()
                .blur(5.dp)
                .background(MaterialTheme.colorScheme.surface),
            contentAlignment = Alignment.TopCenter
        ) {
            Image(
                image, contentDescription = null,
                Modifier
                    .drawWithContent {
                        drawContent()
                        drawRect(
                            gradientType.generateBrush(surfaceColor)
                        )
                    }
                    .fillMaxSize(),
                contentScale = ContentScale.Crop
            )
        }
    }
}

private fun GradientType.generateBrush(surfaceColor: Color): Brush {
    val colors = listOf(Color.Transparent, surfaceColor)
    return when (this) {
        GradientType.Linear -> Brush.linearGradient(colors)
        GradientType.Vertical -> Brush.verticalGradient(colors)
        GradientType.Horizontal -> Brush.horizontalGradient(colors)
    }
}

enum class GradientType {
    Linear,
    Vertical,
    Horizontal
}