package com.colorata.wallman.core.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.contentColorFor
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.unit.dp
import com.colorata.wallman.core.ui.LightDarkPreview
import com.colorata.wallman.core.ui.R
import com.colorata.wallman.core.ui.theme.WallManPreviewTheme

/** "NEW" / "RETRO" badge in the pixel font, on an asymmetric leaf-cornered container. */
@Composable
fun PixelatedBadge(
    text: String,
    modifier: Modifier = Modifier,
    containerColor: Color = MaterialTheme.colorScheme.tertiaryContainer
) {
    Text(
        text,
        fontFamily = remember { FontFamily(Font(R.font.sf_pixelate)) },
        modifier = modifier
            .background(
                color = containerColor,
                shape = RoundedCornerShape(topStart = 12.dp, bottomEnd = 12.dp, topEnd = 4.dp, bottomStart = 4.dp)
            )
            .padding(horizontal = 10.dp, vertical = 6.dp),
        style = MaterialTheme.typography.labelMediumEmphasized,
        color = contentColorFor(containerColor)
    )
}

@LightDarkPreview
@Composable
private fun PixelatedBadgePreview() {
    WallManPreviewTheme {
        PixelatedBadge("RETRO")
    }
}
