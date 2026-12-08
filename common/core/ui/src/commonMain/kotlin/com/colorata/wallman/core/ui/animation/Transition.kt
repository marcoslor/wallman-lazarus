package com.colorata.wallman.core.ui.animation

import androidx.compose.animation.core.FiniteAnimationSpec
import androidx.compose.animation.core.spring
import androidx.compose.runtime.Immutable
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.TransformOrigin

/**
 * Describes how an element looks while hidden (alpha, translation, scale) and which spring
 * animates it back to its resting state. Replaces the third-party animation library's Transition;
 * the specs come from the theme's [androidx.compose.material3.MotionScheme].
 */
@Immutable
data class Transition(
    val fade: Fade? = null,
    val slide: Slide? = null,
    val scale: Scale? = null,
) {
    @Immutable
    data class Fade(val from: Float, val animationSpec: FiniteAnimationSpec<Float>)

    @Immutable
    data class Slide(val from: Offset, val animationSpec: FiniteAnimationSpec<Offset>)

    @Immutable
    data class Scale(
        val from: Offset,
        val animationSpec: FiniteAnimationSpec<Float>,
        val transformOrigin: TransformOrigin = TransformOrigin.Center,
    )

    operator fun plus(other: Transition) = Transition(
        fade = other.fade ?: fade,
        slide = other.slide ?: slide,
        scale = other.scale ?: scale,
    )
}

fun fade(from: Float = 0f, animationSpec: FiniteAnimationSpec<Float> = spring()) =
    Transition(fade = Transition.Fade(from, animationSpec))

fun slide(from: Offset, animationSpec: FiniteAnimationSpec<Offset> = spring()) =
    Transition(slide = Transition.Slide(from, animationSpec))

fun slideVertically(from: Float, animationSpec: FiniteAnimationSpec<Offset> = spring()) =
    slide(Offset(0f, from), animationSpec)

fun slideHorizontally(from: Float, animationSpec: FiniteAnimationSpec<Offset> = spring()) =
    slide(Offset(from, 0f), animationSpec)

fun scale(
    from: Float,
    animationSpec: FiniteAnimationSpec<Float> = spring(),
    transformOrigin: TransformOrigin = TransformOrigin.Center,
) = Transition(scale = Transition.Scale(Offset(from, from), animationSpec, transformOrigin))

fun scaleVertically(
    from: Float,
    animationSpec: FiniteAnimationSpec<Float> = spring(),
    transformOrigin: TransformOrigin = TransformOrigin.Center,
) = Transition(scale = Transition.Scale(Offset(1f, from), animationSpec, transformOrigin))

fun scaleHorizontally(
    from: Float,
    animationSpec: FiniteAnimationSpec<Float> = spring(),
    transformOrigin: TransformOrigin = TransformOrigin.Center,
) = Transition(scale = Transition.Scale(Offset(from, 1f), animationSpec, transformOrigin))
