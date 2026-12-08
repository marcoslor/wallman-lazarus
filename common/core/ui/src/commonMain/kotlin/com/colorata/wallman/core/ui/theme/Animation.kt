package com.colorata.wallman.core.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.MotionScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.TransformOrigin
import com.colorata.wallman.core.data.Animation
import com.colorata.wallman.core.data.AnimationType
import com.colorata.wallman.core.ui.animation.Transition
import com.colorata.wallman.core.ui.animation.fade
import com.colorata.wallman.core.ui.animation.scale
import com.colorata.wallman.core.ui.animation.scaleHorizontally
import com.colorata.wallman.core.ui.animation.scaleVertically
import com.colorata.wallman.core.ui.animation.slide

/*
 * Entrance/exit transitions for staggered lists. The user still picks Slide / Scale / Fade in
 * Settings › Animation (AppSettings.animationType); the motion itself now uses the theme's
 * Expressive MotionScheme springs: spatial springs (which may overshoot) for movement and
 * scale, effects springs (no overshoot) for alpha.
 */

@Composable
fun Animation.emphasizedEnterExit(
    from: Float = 100f,
    scaleAlignment: Alignment.Vertical = Alignment.Top
): Transition {
    val motion = MaterialTheme.motionScheme
    return remember(animationType, motion, from, scaleAlignment) {
        when (animationType) {
            AnimationType.Slide -> motion.slideIn(Offset(0f, from))
            AnimationType.Scale -> {
                val origin = TransformOrigin(0.5f, pivotFor(scaleAlignment))
                scaleVertically(0.8f, motion.defaultSpatialSpec(), origin) +
                        fade(animationSpec = motion.defaultEffectsSpec())
            }

            AnimationType.Fade -> fade(animationSpec = motion.defaultEffectsSpec())
        }
    }
}

@Composable
fun Animation.emphasizedHorizontalEnterExit(from: Float = -100f): Transition {
    val motion = MaterialTheme.motionScheme
    return remember(animationType, motion, from) {
        when (animationType) {
            AnimationType.Slide -> motion.slideIn(Offset(from, 0f))
            AnimationType.Scale -> scaleHorizontally(
                0.8f, motion.defaultSpatialSpec(), TransformOrigin(0f, 0.5f)
            ) + fade(animationSpec = motion.defaultEffectsSpec())

            AnimationType.Fade -> fade(animationSpec = motion.defaultEffectsSpec())
        }
    }
}

@Composable
fun Animation.emphasizedFade(): Transition {
    val motion = MaterialTheme.motionScheme
    return remember(motion) { fade(animationSpec = motion.defaultEffectsSpec()) }
}

private fun MotionScheme.slideIn(from: Offset): Transition =
    fade(animationSpec = defaultEffectsSpec()) +
            slide(from, defaultSpatialSpec()) +
            scale(0.96f, defaultSpatialSpec())

private fun pivotFor(alignment: Alignment.Vertical) = when (alignment) {
    Alignment.Top -> 0f
    Alignment.CenterVertically -> 0.5f
    Alignment.Bottom -> 1f
    else -> 0f
}
