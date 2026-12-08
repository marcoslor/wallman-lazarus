@file:OptIn(ExperimentalMaterial3ExpressiveApi::class)

package com.colorata.wallman.settings.memory.ui

import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.outlined.Delete
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ButtonGroupDefaults
import androidx.compose.material3.ExperimentalMaterial3ExpressiveApi
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.toShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.colorata.wallman.core.data.Destinations
import com.colorata.wallman.core.data.MaterialNavGraphBuilder
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.animation
import com.colorata.wallman.core.data.bitmapAsset
import com.colorata.wallman.core.data.continuousComposable
import com.colorata.wallman.core.data.mutate
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.data.viewModel
import com.colorata.wallman.core.ui.animation.animateVisibility
import com.colorata.wallman.core.ui.components.SettingsScaffold
import com.colorata.wallman.core.ui.components.settingsItemWidth
import com.colorata.wallman.core.ui.list.animatedAtLaunch
import com.colorata.wallman.core.ui.list.rememberVisibilityList
import com.colorata.wallman.core.ui.shapes.wallpaperShapeFor
import com.colorata.wallman.core.ui.theme.emphasizedEnterExit
import com.colorata.wallman.core.ui.theme.spacing
import com.colorata.wallman.settings.memory.api.MemoryDestination
import com.colorata.wallman.settings.memory.viewmodel.CacheViewModel
import com.colorata.wallman.wallpapers.WallpaperPacks
import com.colorata.wallman.wallpapers.WallpapersModule
import com.colorata.wallman.wallpapers.sizeInMb

context(module: WallpapersModule)
fun MaterialNavGraphBuilder.cacheScreen() {
    continuousComposable(Destinations.MemoryDestination()) {
        CacheScreen(module)
    }
}

@Composable
fun CacheScreen(module: WallpapersModule, modifier: Modifier = Modifier) {
    val viewModel = viewModel { module.CacheViewModel() }
    val state by viewModel.state.collectAsStateWithLifecycle()
    CacheScreen(state, onBack = { module.navigationController.pop() }, modifier)
}

/** Shape of a row inside a segmented group: outer corners round, inner corners tight. */
private fun segmentShape(index: Int, count: Int) = RoundedCornerShape(
    topStart = if (index == 0) 28.dp else 6.dp,
    topEnd = if (index == 0) 28.dp else 6.dp,
    bottomStart = if (index == count - 1) 28.dp else 6.dp,
    bottomEnd = if (index == count - 1) 28.dp else 6.dp,
)

@Composable
private fun CacheScreen(
    state: CacheViewModel.CacheScreenState,
    onBack: () -> Unit,
    modifier: Modifier = Modifier
) {
    val packs = rememberVisibilityList {
        WallpaperPacks.entries.mutate { removeAll { pack -> !pack.includesDynamic } }
    }.animatedAtLaunch()
    val transition = MaterialTheme.animation.emphasizedEnterExit()
    SettingsScaffold(
        title = rememberString(Strings.memoryOptimization),
        subtitle = rememberString(Strings.keepYourMemoryFree),
        onBack = onBack,
        modifier = modifier
    ) {
        itemsIndexed(packs) { index, pack ->
            CachePackRow(
                pack = pack,
                size = rememberString(Strings.size, remember { pack.sizeInMb() }),
                isCacheEnabled = state.downloadedWallpaperPacks.any { it == pack },
                isDeleteEnabled = state.installedWallpaperPacks.any { it == pack },
                onClearCache = { state.onEvent(CacheViewModel.CacheScreenEvent.ClearCache(pack)) },
                onDelete = { state.onEvent(CacheViewModel.CacheScreenEvent.DeletePack(pack)) },
                shape = segmentShape(index, packs.size),
                modifier = Modifier
                    .settingsItemWidth()
                    .fillMaxWidth()
                    .animateVisibility(packs.visible[index], transition)
            )
        }
    }
}

@Composable
private fun CachePackRow(
    pack: WallpaperPacks,
    size: String,
    isCacheEnabled: Boolean,
    isDeleteEnabled: Boolean,
    onClearCache: () -> Unit,
    onDelete: () -> Unit,
    shape: androidx.compose.ui.graphics.Shape,
    modifier: Modifier = Modifier
) {
    Surface(
        shape = shape,
        color = MaterialTheme.colorScheme.surfaceContainer,
        modifier = modifier
    ) {
        Column(
            Modifier.padding(MaterialTheme.spacing.large),
            verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.medium)
        ) {
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.large)
            ) {
                Image(
                    bitmap = bitmapAsset(pack.previewRes),
                    contentDescription = null,
                    modifier = Modifier
                        .size(72.dp)
                        .clip(wallpaperShapeFor(pack.name).toShape()),
                    contentScale = ContentScale.Crop
                )
                Column(verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.extraSmall)) {
                    Text(
                        text = rememberString(pack.previewName),
                        style = MaterialTheme.typography.titleMediumEmphasized,
                        color = MaterialTheme.colorScheme.onSurface
                    )
                    Text(
                        text = size,
                        style = MaterialTheme.typography.bodyMedium,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
            }
            // Connected button group: the two destructive actions for this pack.
            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(ButtonGroupDefaults.ConnectedSpaceBetween)
            ) {
                FilledTonalButton(
                    onClick = onClearCache,
                    enabled = isCacheEnabled,
                    shapes = ButtonGroupDefaults.connectedLeadingButtonShapes().let {
                        ButtonDefaults.shapes(it.shape, it.pressedShape)
                    },
                    modifier = Modifier.weight(1f)
                ) {
                    Icon(Icons.Outlined.Delete, contentDescription = null, Modifier.size(18.dp))
                    Spacer(Modifier.width(ButtonDefaults.IconSpacing))
                    Text(rememberString(Strings.clearCache), maxLines = 1)
                }
                Button(
                    onClick = onDelete,
                    enabled = isDeleteEnabled,
                    shapes = ButtonGroupDefaults.connectedTrailingButtonShapes().let {
                        ButtonDefaults.shapes(it.shape, it.pressedShape)
                    },
                    modifier = Modifier.weight(1f)
                ) {
                    Icon(Icons.Default.Delete, contentDescription = null, Modifier.size(18.dp))
                    Spacer(Modifier.width(ButtonDefaults.IconSpacing))
                    Text(rememberString(Strings.remove), maxLines = 1)
                }
            }
        }
    }
}
