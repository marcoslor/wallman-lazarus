package com.colorata.wallman.core.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.RoundRect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.graphics.drawscope.rotate
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.drawscope.translate

/**
 * The WallMan Lazarus mark drawn from the current colour scheme, so in the app it wears the
 * colours of the featured wallpaper. Two poster cards fanned like the Explore hero carousel; the
 * front one holds a sun over a hill. Geometry mirrors the launcher icon
 * (`res/drawable/ic_launcher_foreground.xml`, 108-unit viewport): keep the two in sync.
 */
@Composable
fun WallManMark(
    modifier: Modifier = Modifier,
    backCard: Color = MaterialTheme.colorScheme.tertiary,
    frontCard: Color = MaterialTheme.colorScheme.primary,
    detail: Color = MaterialTheme.colorScheme.onPrimary,
) {
    Canvas(modifier) {
        val unit = size.minDimension / 108f
        translate(
            left = (size.width - 108f * unit) / 2f,
            top = (size.height - 108f * unit) / 2f
        ) {
            scale(unit, pivot = Offset.Zero) {
                scale(0.92f, pivot = Offset(54f, 54f)) {
                    translate(left = 1.5f) {
                        rotate(-12f, pivot = Offset(45f, 54f)) {
                            drawRoundRect(
                                color = backCard,
                                topLeft = Offset(31f, 31f),
                                size = Size(28f, 46f),
                                cornerRadius = CornerRadius(10f)
                            )
                        }
                        rotate(8f, pivot = Offset(58f, 54f)) {
                            val card = Path().apply {
                                addRoundRect(RoundRect(Rect(43f, 28f, 73f, 80f), CornerRadius(11f)))
                            }
                            drawPath(card, frontCard)
                            clipPath(card) {
                                val hill = Path().apply {
                                    moveTo(43f, 66f)
                                    cubicTo(51f, 58f, 60f, 71f, 73f, 60f)
                                    lineTo(73f, 80f)
                                    lineTo(43f, 80f)
                                    close()
                                }
                                drawPath(hill, detail.copy(alpha = 0.38f))
                            }
                            drawCircle(detail, radius = 5.5f, center = Offset(63.5f, 41f))
                        }
                    }
                }
            }
        }
    }
}
