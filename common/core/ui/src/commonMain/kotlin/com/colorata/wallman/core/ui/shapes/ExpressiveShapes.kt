@file:OptIn(ExperimentalMaterial3ExpressiveApi::class)

package com.colorata.wallman.core.ui.shapes

import androidx.compose.animation.core.Animatable
import androidx.compose.material3.ExperimentalMaterial3ExpressiveApi
import androidx.compose.material3.MaterialShapes
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.toPath
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.geometry.center
import androidx.compose.ui.graphics.Matrix
import androidx.compose.ui.graphics.Outline
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.unit.Density
import androidx.compose.ui.unit.LayoutDirection
import androidx.graphics.shapes.Morph
import androidx.graphics.shapes.RoundedPolygon
import kotlinx.collections.immutable.persistentListOf

/**
 * The Material 3 Expressive shape library entries used for wallpaper imagery. Each wallpaper gets
 * a stable shape from this set (see [wallpaperShapeFor]) so the hero image keeps its identity
 * between the grid and the details screen.
 */
val WallpaperShapes = persistentListOf(
    MaterialShapes.Cookie9Sided,
    MaterialShapes.Cookie12Sided,
    MaterialShapes.Sunny,
    MaterialShapes.Clover4Leaf,
    MaterialShapes.SoftBurst,
    MaterialShapes.Flower,
    MaterialShapes.Puffy,
    MaterialShapes.Pentagon,
    MaterialShapes.Gem,
    MaterialShapes.Arch,
    MaterialShapes.Cookie7Sided,
    MaterialShapes.Ghostish,
)

fun wallpaperShapeFor(key: Any): RoundedPolygon =
    WallpaperShapes[Math.floorMod(key.hashCode(), WallpaperShapes.size)]

/** A [Shape] drawing a [Morph] at a given progress, scaled to fill the layout bounds. */
class MorphShape(
    private val morph: Morph,
    private val progress: Float,
    private val rotation: Float = 0f,
) : Shape {
    private val matrix = Matrix()
    override fun createOutline(
        size: Size,
        layoutDirection: LayoutDirection,
        density: Density
    ): Outline {
        val path: Path = morph.toPath(progress = progress)
        matrix.reset()
        matrix.scale(size.width, size.height)
        path.transform(matrix)
        path.translate(size.center - path.getBounds().center)
        if (rotation != 0f) {
            matrix.reset()
            matrix.translate(size.width / 2, size.height / 2)
            matrix.rotateZ(rotation)
            matrix.translate(-size.width / 2, -size.height / 2)
            path.transform(matrix)
        }
        return Outline.Generic(path)
    }
}

/**
 * Animates between Material shapes with the theme's spatial spring every time [target] changes —
 * the "shape morph" expressive pattern.
 */
@Composable
fun rememberMorphingShape(target: RoundedPolygon): Shape {
    var from by remember { mutableStateOf(target) }
    var to by remember { mutableStateOf(target) }
    val progress = remember { Animatable(1f) }
    val spec = MaterialTheme.motionScheme.slowSpatialSpec<Float>()
    LaunchedEffect(target) {
        if (target != to) {
            from = to
            to = target
            progress.snapTo(0f)
            progress.animateTo(1f, spec)
        }
    }
    val morph = remember(from, to) { Morph(from, to) }
    return MorphShape(morph, progress.value)
}
