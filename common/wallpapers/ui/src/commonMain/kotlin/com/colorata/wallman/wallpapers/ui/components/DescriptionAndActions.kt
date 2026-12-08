package com.colorata.wallman.wallpapers.ui.components

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.SizeTransform
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.Image
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.AccountCircle
import androidx.compose.material.icons.filled.LocationOn
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.AssistChip
import androidx.compose.material3.AssistChipDefaults
import androidx.compose.material3.ButtonGroupDefaults
import androidx.compose.material3.ExperimentalMaterial3ExpressiveApi
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.ToggleButton
import androidx.compose.material3.ToggleButtonDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.selected
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.colorata.wallman.core.data.Polyglot
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.bitmapAsset
import com.colorata.wallman.core.data.formatted
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.ui.LightDarkPreview
import com.colorata.wallman.core.ui.animation.animateVisibility
import com.colorata.wallman.core.ui.list.VisibilityList
import com.colorata.wallman.core.ui.list.animatedAtLaunch
import com.colorata.wallman.core.ui.list.rememberVisibilityList
import com.colorata.wallman.core.ui.modifiers.disabledWhen
import com.colorata.wallman.core.data.animation
import com.colorata.wallman.core.ui.theme.WallManPreviewTheme
import com.colorata.wallman.core.ui.theme.emphasizedEnterExit
import com.colorata.wallman.core.ui.theme.spacing
import com.colorata.wallman.ui.icons.SdCard
import com.colorata.wallman.wallpapers.BaseWallpaper
import com.colorata.wallman.wallpapers.DynamicWallpaper
import com.colorata.wallman.wallpapers.WallpaperI
import com.colorata.wallman.wallpapers.firstBaseWallpaper
import com.colorata.wallman.wallpapers.sizeInMb
import com.colorata.wallman.wallpapers.supportsDynamicWallpapers
import com.colorata.wallman.wallpapers.viewmodel.WallpaperDetailsViewModel
import com.colorata.wallman.wallpapers.viewmodel.WallpaperDetailsViewModel.WallpaperDetailsScreenEvent
import com.colorata.wallman.wallpapers.walls
import kotlinx.collections.immutable.ImmutableList
import kotlinx.collections.immutable.persistentListOf

/** Title, description, type toggle, info chips and variants of the details screen. */
@Composable
internal fun DescriptionAndActions(
    state: WallpaperDetailsViewModel.WallpaperDetailsScreenState,
    visibilityList: VisibilityList<Unit>,
    modifier: Modifier = Modifier
) {
    val transition = MaterialTheme.animation.emphasizedEnterExit()
    val wallpaper = state.wallpaper
    val selectedBaseWallpaper = state.selectedWallpaper
    Column(
        modifier,
        verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.large)
    ) {
        Column(
            Modifier.animateVisibility(visibilityList.visible[1], transition),
            verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.small)
        ) {
            AnimatedPolyglot(
                selectedBaseWallpaper.previewName,
                style = MaterialTheme.typography.displaySmallEmphasized
            )
            AnimatedPolyglot(
                selectedBaseWallpaper.description,
                style = MaterialTheme.typography.bodyLarge,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )
        }
        WallpaperTypeToggle(
            supportsDynamicWallpaper = remember(wallpaper) { wallpaper.supportsDynamicWallpapers() },
            selectedWallpaperType = state.selectedWallpaperType,
            onSelect = { state.onEvent(WallpaperDetailsScreenEvent.SelectWallpaperType(it)) },
            disableNotSelected = state.selectorsDisabled,
            modifier = Modifier.animateVisibility(visibilityList.visible[2], transition)
        )
        InfoChips(
            state,
            Modifier.animateVisibility(visibilityList.visible[3], transition)
        )
        if (state.wallpaperVariants.size > 1) Variants(
            state.wallpaperVariants,
            selectedWallpaper = state.selectedWallpaper,
            onClick = { state.onEvent(WallpaperDetailsScreenEvent.SelectBaseWallpaper(it)) },
            disableNotSelected = state.selectorsDisabled,
            modifier = Modifier.animateVisibility(visibilityList.visible[4], transition)
        )
    }
}

@Composable
private fun AnimatedPolyglot(
    text: Polyglot,
    style: androidx.compose.ui.text.TextStyle,
    modifier: Modifier = Modifier,
    color: androidx.compose.ui.graphics.Color = MaterialTheme.colorScheme.onSurface,
) {
    val motion = MaterialTheme.motionScheme
    AnimatedContent(
        targetState = text,
        transitionSpec = {
            (slideInHorizontally(motion.defaultSpatialSpec()) { it / 8 } + fadeIn(motion.defaultEffectsSpec()))
                .togetherWith(fadeOut(motion.fastEffectsSpec())) using SizeTransform(clip = false)
        },
        label = "Text",
        modifier = modifier
    ) { animated ->
        Text(text = rememberString(animated), style = style, color = color)
    }
}

/** Dynamic / Static as a connected button group of toggle buttons (single selection). */
@OptIn(ExperimentalMaterial3ExpressiveApi::class)
@Composable
private fun WallpaperTypeToggle(
    supportsDynamicWallpaper: Boolean,
    selectedWallpaperType: WallpaperI.SelectedWallpaperType,
    onSelect: (WallpaperI.SelectedWallpaperType) -> Unit,
    modifier: Modifier = Modifier,
    disableNotSelected: Boolean = false
) {
    val types = remember(supportsDynamicWallpaper) {
        if (supportsDynamicWallpaper) WallpaperI.SelectedWallpaperType.entries
        else listOf(WallpaperI.SelectedWallpaperType.Static)
    }
    Row(
        modifier
            .fillMaxWidth()
            .selectableGroup(),
        horizontalArrangement = Arrangement.spacedBy(ButtonGroupDefaults.ConnectedSpaceBetween)
    ) {
        types.forEachIndexed { index, type ->
            val checked = type == selectedWallpaperType
            ToggleButton(
                checked = checked,
                onCheckedChange = { if (!checked) onSelect(type) },
                enabled = checked || !disableNotSelected,
                shapes = when {
                    types.size == 1 -> ToggleButtonDefaults.shapesFor(56.dp)
                    index == 0 -> ButtonGroupDefaults.connectedLeadingButtonShapes()
                    index == types.lastIndex -> ButtonGroupDefaults.connectedTrailingButtonShapes()
                    else -> ButtonGroupDefaults.connectedMiddleButtonShapes()
                },
                modifier = Modifier
                    .weight(1f)
                    .height(56.dp)
                    .semantics { role = Role.RadioButton }
            ) {
                Icon(type.icon, contentDescription = null)
                Spacer(Modifier.size(ToggleButtonDefaults.IconSpacing))
                Text(rememberString(type.label), style = MaterialTheme.typography.labelLargeEmphasized)
            }
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun InfoChips(
    state: WallpaperDetailsViewModel.WallpaperDetailsScreenState,
    modifier: Modifier = Modifier
) {
    val wallpaper = state.wallpaper
    FlowRow(
        modifier = modifier.fillMaxWidth(),
        horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.small),
    ) {
        if (state.selectedWallpaper.coordinates != null) AssistChip(
            onClick = { state.onEvent(WallpaperDetailsScreenEvent.GoToMaps) },
            label = { Text(rememberString(Strings.goToMaps)) },
            leadingIcon = {
                Icon(Icons.Default.LocationOn, null, Modifier.size(AssistChipDefaults.IconSize))
            }
        )
        if (state.showLocationPermissionShortcut) AssistChip(
            onClick = { state.onEvent(WallpaperDetailsScreenEvent.GoToLocationSettings) },
            label = { Text(rememberString(Strings.locationPermission)) },
            leadingIcon = {
                Icon(Icons.Default.Settings, null, Modifier.size(AssistChipDefaults.IconSize))
            },
            colors = AssistChipDefaults.assistChipColors(
                containerColor = MaterialTheme.colorScheme.tertiaryContainer,
                labelColor = MaterialTheme.colorScheme.onTertiaryContainer,
                leadingIconContentColor = MaterialTheme.colorScheme.onTertiaryContainer
            ),
            border = null
        )
        if (remember(wallpaper) { wallpaper.supportsDynamicWallpapers() }) InfoTag(
            rememberString(remember(wallpaper) { Strings.size.formatted(wallpaper.parent.sizeInMb()) }),
            Icons.Default.SdCard
        )
        InfoTag(rememberString(wallpaper.author), Icons.Default.AccountCircle)
    }
}

/** Non-interactive chip-styled label (pack size, author). */
@Composable
private fun InfoTag(text: String, icon: ImageVector, modifier: Modifier = Modifier) {
    Surface(
        shape = MaterialTheme.shapes.small,
        color = MaterialTheme.colorScheme.surfaceContainerHigh,
        contentColor = MaterialTheme.colorScheme.onSurfaceVariant,
        modifier = modifier.padding(vertical = 8.dp)
    ) {
        Row(
            Modifier
                .height(32.dp)
                .padding(horizontal = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            Icon(icon, contentDescription = null, modifier = Modifier.size(18.dp))
            Text(text, style = MaterialTheme.typography.labelLarge)
        }
    }
}

/**
 * Variant picker: the selected variant expands (weight + corner springs) while the others shrink
 * to pills. Each variant is a selectable item for accessibility services.
 */
@Composable
private fun Variants(
    wallpaperVariants: ImmutableList<BaseWallpaper>,
    selectedWallpaper: BaseWallpaper,
    onClick: (updatedWallpaper: BaseWallpaper) -> Unit,
    modifier: Modifier = Modifier,
    disableNotSelected: Boolean = false
) {
    val motion = MaterialTheme.motionScheme
    Column(modifier, verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.small)) {
        Text(
            rememberString(Strings.variants),
            style = MaterialTheme.typography.titleMediumEmphasized,
            color = MaterialTheme.colorScheme.onSurface
        )
        Row(
            Modifier
                .fillMaxWidth()
                .height(160.dp)
                .selectableGroup(),
            horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.small)
        ) {
            wallpaperVariants.forEach { variant ->
                val selected = selectedWallpaper.previewRes == variant.previewRes
                val weight by animateFloatAsState(
                    if (selected) 3f else 1f, motion.defaultSpatialSpec(), label = "Variant weight"
                )
                val corner by animateDpAsState(
                    if (selected) 28.dp else 80.dp, motion.defaultSpatialSpec(), label = "Variant corner"
                )
                val name = rememberString(variant.previewName)
                Image(
                    bitmap = bitmapAsset(variant.previewRes),
                    contentDescription = null,
                    modifier = Modifier
                        .weight(weight)
                        .height(160.dp)
                        .clip(RoundedCornerShape(corner))
                        .disabledWhen(!selected && disableNotSelected)
                        .clickable(
                            enabled = !(disableNotSelected && !selected),
                            role = Role.RadioButton
                        ) { onClick(variant) }
                        .semantics {
                            this.selected = selected
                            contentDescription = name
                        },
                    contentScale = ContentScale.Crop
                )
            }
        }
    }
}

@LightDarkPreview
@Composable
private fun DescriptionAndActionsPreview() {
    WallManPreviewTheme {
        DescriptionAndActions(
            WallpaperDetailsViewModel.WallpaperDetailsScreenState(
                actionType = WallpaperI.ActionType.Install(available = true),
                cacheState = DynamicWallpaper.DynamicWallpaperCacheState.Cached,
                downloadProgress = 100f,
                selectedWallpaper = walls[0].firstBaseWallpaper(),
                selectedWallpaperType = WallpaperI.SelectedWallpaperType.Dynamic,
                wallpaper = walls[0],
                wallpaperVariants = persistentListOf()
            ) {}, visibilityList = rememberVisibilityList(count = 10).animatedAtLaunch()
        )
    }
}
