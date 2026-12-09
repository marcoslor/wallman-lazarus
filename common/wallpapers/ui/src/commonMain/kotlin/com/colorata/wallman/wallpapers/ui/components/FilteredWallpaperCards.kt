package com.colorata.wallman.wallpapers.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.layout.windowInsetsTopHeight
import androidx.compose.foundation.lazy.staggeredgrid.LazyVerticalStaggeredGrid
import androidx.compose.foundation.lazy.staggeredgrid.StaggeredGridCells
import androidx.compose.foundation.lazy.staggeredgrid.StaggeredGridItemSpan
import androidx.compose.foundation.lazy.staggeredgrid.itemsIndexed
import androidx.compose.foundation.lazy.staggeredgrid.rememberLazyStaggeredGridState
import androidx.compose.material.icons.Icons
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExperimentalMaterial3ExpressiveApi
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.MediumExtendedFloatingActionButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.material3.windowsizeclass.WindowWidthSizeClass
import androidx.compose.runtime.Composable
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.layout.calculateEndPadding
import androidx.compose.foundation.layout.calculateStartPadding
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.ui.components.WallManTopAppBar
import com.colorata.wallman.core.ui.modifiers.withoutHorizontalPadding
import com.colorata.wallman.core.ui.theme.LocalPaddings
import com.colorata.wallman.core.ui.theme.screenPadding
import com.colorata.wallman.core.ui.theme.spacing
import com.colorata.wallman.core.ui.util.LocalWindowSizeConfiguration
import com.colorata.wallman.ui.icons.Shuffle
import com.colorata.wallman.wallpapers.WallpaperI
import kotlinx.collections.immutable.ImmutableList
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.material3.ButtonGroupDefaults
import androidx.compose.material3.ToggleButton
import androidx.compose.material3.ToggleButtonDefaults
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.role
import com.colorata.wallman.core.data.Polyglot
import com.colorata.wallman.ui.icons.Bolt
import com.colorata.wallman.ui.icons.Image
import com.colorata.wallman.wallpapers.supportsDynamicWallpapers
import kotlinx.collections.immutable.toImmutableList

/**
 * Masonry rhythm for the gallery: cards alternate between tall (close to a phone's proportions)
 * and shorter crops. The staggered grid drops each card into the shortest column, so the wall
 * never lines up into rows.
 */
private val gridRhythm = floatArrayOf(0.66f, 0.84f, 0.92f, 0.7f, 0.8f, 0.62f)

/**
 * Wallpaper gallery used by Explore and category details: a staggered (masonry) grid of
 * wallpapers, a section heading with the count, and an extended "Shuffle" FAB that collapses to
 * its icon once the user scrolls.
 *
 * With a [header] (Explore), the header scrolls with the content and replaces the top app bar;
 * the status bar gets a surface-coloured protection strip. Without one (category details), a
 * large flexible top app bar with [name], [description] and a back button is used.
 */
@OptIn(ExperimentalMaterial3Api::class, ExperimentalMaterial3ExpressiveApi::class)
@Composable
fun FilteredWallpaperCards(
    onClick: (WallpaperI) -> Unit,
    name: String,
    modifier: Modifier = Modifier,
    header: (@Composable () -> Unit)? = null,
    description: String = "",
    wallpapers: ImmutableList<WallpaperI>,
    onRandomWallpaper: () -> Unit,
    onBack: (() -> Unit)? = null,
    sectionTitle: String? = null,
    typeFilter: Boolean = false,
) {
    var filter by rememberSaveable { mutableStateOf(WallpaperTypeFilter.All) }
    val shownWallpapers = remember(wallpapers, filter) {
        if (filter == WallpaperTypeFilter.All) wallpapers
        else wallpapers.filter { filter.matches(it) }.toImmutableList()
    }
    val windowSize = LocalWindowSizeConfiguration.current
    val columns = remember(windowSize) {
        when (windowSize.widthSizeClass) {
            WindowWidthSizeClass.Compact -> 2
            WindowWidthSizeClass.Medium -> 3
            else -> 4
        }
    }
    val gridState = rememberLazyStaggeredGridState()
    val scrollBehavior = TopAppBarDefaults.exitUntilCollapsedScrollBehavior()
    val fabExpanded by remember {
        derivedStateOf { gridState.firstVisibleItemIndex == 0 && gridState.firstVisibleItemScrollOffset < 200 }
    }
    val bottomInset = LocalPaddings.current.calculateBottomPadding()
    val horizontal = MaterialTheme.spacing.screenPadding

    Scaffold(
        modifier = modifier
            .fillMaxSize()
            .then(if (header == null) Modifier.nestedScroll(scrollBehavior.nestedScrollConnection) else Modifier),
        topBar = {
            if (header == null) WallManTopAppBar(
                title = name,
                subtitle = description.takeIf { it.isNotBlank() },
                scrollBehavior = scrollBehavior,
                onBack = onBack
            )
        },
        floatingActionButton = {
            MediumExtendedFloatingActionButton(
                text = { Text(rememberString(Strings.shuffle)) },
                icon = { Icon(Icons.Default.Shuffle, contentDescription = null) },
                onClick = onRandomWallpaper,
                expanded = fabExpanded,
                modifier = Modifier
                    .padding(bottom = bottomInset)
                    .testTag("Shuffle")
            )
        },
        contentWindowInsets = WindowInsets(0),
    ) { padding ->
        val layoutDirection = LocalLayoutDirection.current
        Box(Modifier.fillMaxSize()) {
            LazyVerticalStaggeredGrid(
                columns = StaggeredGridCells.Fixed(columns),
                state = gridState,
                contentPadding = PaddingValues(
                    top = padding.calculateTopPadding() + MaterialTheme.spacing.small,
                    bottom = bottomInset + 112.dp,
                    start = horizontal + padding.calculateStartPadding(layoutDirection),
                    end = horizontal + padding.calculateEndPadding(layoutDirection)
                ),
                horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.medium),
                verticalItemSpacing = MaterialTheme.spacing.large,
                modifier = Modifier
                    .fillMaxSize()
                    .testTag("WallpaperList")
            ) {
                if (header != null) {
                    item(span = StaggeredGridItemSpan.FullLine, contentType = "header") {
                        // The header may bleed to the screen edges (carousel).
                        Box(Modifier.withoutHorizontalPadding(horizontal)) { header() }
                    }
                }
                if (sectionTitle != null) {
                    item(span = StaggeredGridItemSpan.FullLine, contentType = "section") {
                        SectionHeading(sectionTitle, shownWallpapers.size)
                    }
                }
                if (typeFilter) {
                    item(span = StaggeredGridItemSpan.FullLine, contentType = "filter") {
                        TypeFilter(filter, onSelect = { filter = it })
                    }
                }
                itemsIndexed(
                    shownWallpapers,
                    key = { _, it -> it.hashCode() },
                    contentType = { _, _ -> "wallpaper" }
                ) { index, wallpaper ->
                    WallpaperCard(
                        wallpaper = wallpaper,
                        aspectRatio = gridRhythm[index % gridRhythm.size],
                        // No animateItem(): nothing here reorders, and its placement spring
                        // lags the column width while the screen pushes in, so cards overlap.
                        modifier = Modifier.testTag("Wallpaper"),
                        onClick = { onClick(wallpaper) }
                    )
                }
            }
            if (header != null) {
                // Status bar protection while the gallery scrolls underneath it.
                Box(
                    Modifier
                        .fillMaxWidth()
                        .windowInsetsTopHeight(WindowInsets.statusBars)
                        .background(MaterialTheme.colorScheme.surface.copy(alpha = 0.94f))
                )
            }
        }
    }
}

/** Explore's type filter: every wallpaper, only the ones that move, or only still images. */
enum class WallpaperTypeFilter(val label: Polyglot, val icon: ImageVector?) {
    All(Strings.all, null),
    Live(Strings.live, Icons.Default.Bolt),
    Static(Strings.static, Icons.Default.Image);

    fun matches(wallpaper: WallpaperI) = when (this) {
        All -> true
        Live -> wallpaper.supportsDynamicWallpapers()
        Static -> !wallpaper.supportsDynamicWallpapers()
    }
}

/** Connected button group (single selection), the same shape language as Dynamic / Static. */
@OptIn(ExperimentalMaterial3ExpressiveApi::class)
@Composable
private fun TypeFilter(
    selected: WallpaperTypeFilter,
    onSelect: (WallpaperTypeFilter) -> Unit,
    modifier: Modifier = Modifier
) {
    val description = rememberString(Strings.filterWallpapers)
    Row(
        modifier
            .fillMaxWidth()
            .selectableGroup()
            .semantics { contentDescription = description },
        horizontalArrangement = Arrangement.spacedBy(ButtonGroupDefaults.ConnectedSpaceBetween)
    ) {
        val types = WallpaperTypeFilter.entries
        types.forEachIndexed { index, type ->
            val checked = type == selected
            ToggleButton(
                checked = checked,
                onCheckedChange = { if (!checked) onSelect(type) },
                shapes = when (index) {
                    0 -> ButtonGroupDefaults.connectedLeadingButtonShapes()
                    types.lastIndex -> ButtonGroupDefaults.connectedTrailingButtonShapes()
                    else -> ButtonGroupDefaults.connectedMiddleButtonShapes()
                },
                modifier = Modifier
                    .weight(1f)
                    .height(48.dp)
                    .testTag("Filter${type.name}")
                    .semantics { role = Role.RadioButton }
            ) {
                if (type.icon != null) {
                    Icon(type.icon, contentDescription = null, Modifier.size(18.dp))
                    Spacer(Modifier.size(ToggleButtonDefaults.IconSpacing))
                }
                Text(rememberString(type.label), style = MaterialTheme.typography.labelLargeEmphasized)
            }
        }
    }
}

/** "All wallpapers" in poster type with the number of wallpapers next to it. */
@Composable
private fun SectionHeading(title: String, count: Int, modifier: Modifier = Modifier) {
    Row(
        modifier
            .fillMaxWidth()
            .padding(top = MaterialTheme.spacing.large, bottom = MaterialTheme.spacing.extraSmall),
        verticalAlignment = Alignment.Bottom,
        horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.medium)
    ) {
        Text(
            title,
            style = MaterialTheme.typography.headlineLargeEmphasized,
            color = MaterialTheme.colorScheme.onSurface,
            modifier = Modifier
                .weight(1f, fill = false)
                .semantics { heading() }
        )
        Text(
            count.toString(),
            style = MaterialTheme.typography.headlineLarge,
            color = MaterialTheme.colorScheme.primary,
        )
    }
}
