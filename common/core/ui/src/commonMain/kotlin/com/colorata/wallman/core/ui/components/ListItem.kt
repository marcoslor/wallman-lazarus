package com.colorata.wallman.core.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.size
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Info
import androidx.compose.material3.ExperimentalMaterial3ExpressiveApi
import androidx.compose.material3.Icon
import androidx.compose.material3.ListItemDefaults
import androidx.compose.material3.MaterialShapes
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.SegmentedListItem
import androidx.compose.material3.Text
import androidx.compose.material3.toShape
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.unit.dp
import com.colorata.wallman.core.data.Polyglot
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.ui.LightDarkPreview
import com.colorata.wallman.core.ui.theme.WallManPreviewTheme

data class ListItem(
    val name: Polyglot,
    val description: Polyglot,
    val icon: ImageVector
)

/**
 * A row of an Expressive segmented list: items in a group share a container whose outer corners
 * are fully rounded and whose inner corners are tight, with a 2dp gap between rows.
 */
@Composable
fun SegmentedListRow(
    item: ListItem,
    index: Int,
    count: Int,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    trailingContent: @Composable (() -> Unit)? = null,
) {
    SegmentedListItem(
        onClick = onClick,
        shapes = ListItemDefaults.segmentedShapes(index, count),
        modifier = modifier,
        leadingContent = { ListIcon(item.icon) },
        supportingContent = { Text(rememberString(item.description)) },
        trailingContent = trailingContent,
        colors = ListItemDefaults.segmentedColors(containerColor = MaterialTheme.colorScheme.surfaceContainer),
    ) {
        Text(rememberString(item.name), style = MaterialTheme.typography.titleMedium)
    }
}

/** Icon on a soft cookie-shaped tonal container, the list leading element. */
@OptIn(ExperimentalMaterial3ExpressiveApi::class)
@Composable
fun ListIcon(icon: ImageVector, modifier: Modifier = Modifier) {
    Box(
        modifier
            .size(40.dp)
            .background(
                MaterialTheme.colorScheme.secondaryContainer,
                MaterialShapes.Cookie6Sided.toShape()
            ),
        contentAlignment = Alignment.Center
    ) {
        Icon(
            imageVector = icon,
            contentDescription = null,
            tint = MaterialTheme.colorScheme.onSecondaryContainer,
            modifier = Modifier.size(22.dp)
        )
    }
}

/** A whole segmented group, laid out in a Column. */
@Composable
fun SegmentedListGroup(
    items: List<ListItem>,
    onClick: (index: Int) -> Unit,
    modifier: Modifier = Modifier,
) {
    Column(modifier, verticalArrangement = Arrangement.spacedBy(ListItemDefaults.SegmentedGap)) {
        items.forEachIndexed { index, item ->
            SegmentedListRow(item, index, items.size, onClick = { onClick(index) })
        }
    }
}

@LightDarkPreview
@Composable
private fun ListItemPreview() {
    WallManPreviewTheme {
        SegmentedListGroup(
            listOf(
                ListItem(Strings.aboutWallMan, Strings.animationsDescription, Icons.Default.Info),
                ListItem(Strings.mirrors, Strings.animationsDescription, Icons.Default.Info),
            ), onClick = {})
    }
}
