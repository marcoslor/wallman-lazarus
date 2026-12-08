package com.colorata.wallman.wallpapers.ui.components

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.calculateEndPadding
import androidx.compose.foundation.layout.calculateStartPadding
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.GridItemSpan
import androidx.compose.foundation.lazy.grid.LazyGridItemScope
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.rememberLazyGridState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.material.icons.Icons
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExperimentalMaterial3ExpressiveApi
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.MediumExtendedFloatingActionButton
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.platform.LocalLayoutDirection
import androidx.compose.ui.platform.testTag
import androidx.compose.material3.windowsizeclass.WindowWidthSizeClass
import androidx.compose.ui.unit.dp
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.animation
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.ui.components.WallManTopAppBar
import com.colorata.wallman.core.ui.list.animatedAsGridAtLaunch
import com.colorata.wallman.core.ui.list.rememberVisibilityList
import com.colorata.wallman.core.ui.list.visibilityItemsIndexed
import com.colorata.wallman.core.ui.modifiers.withoutHorizontalPadding
import com.colorata.wallman.core.ui.theme.LocalPaddings
import com.colorata.wallman.core.ui.theme.emphasizedEnterExit
import com.colorata.wallman.core.ui.theme.screenPadding
import com.colorata.wallman.core.ui.theme.spacing
import com.colorata.wallman.core.ui.util.LocalWindowSizeConfiguration
import com.colorata.wallman.ui.icons.Shuffle
import com.colorata.wallman.wallpapers.WallpaperI
import kotlinx.collections.immutable.ImmutableList

/**
 * Shared wallpaper grid used by Explore and category details:
 * large flexible top app bar (collapses on scroll), optional full-width header slot (the featured
 * carousel on Explore), a responsive grid of hero cards, and an extended "Shuffle" FAB that
 * collapses to its icon once the user scrolls.
 */
@OptIn(ExperimentalMaterial3Api::class, ExperimentalMaterial3ExpressiveApi::class)
@Composable
fun FilteredWallpaperCards(
    onClick: (WallpaperI) -> Unit,
    name: String,
    modifier: Modifier = Modifier,
    startItem: @Composable (LazyGridItemScope.(contentPadding: PaddingValues) -> Unit)? = null,
    description: String = "",
    wallpapers: ImmutableList<WallpaperI>,
    onRandomWallpaper: () -> Unit,
    onBack: (() -> Unit)? = null,
    sectionTitle: String? = null,
) {
    val windowSize = LocalWindowSizeConfiguration.current
    val columns = remember(windowSize) {
        when (windowSize.widthSizeClass) {
            WindowWidthSizeClass.Compact -> 2
            WindowWidthSizeClass.Medium -> 3
            else -> 4
        }
    }
    val gridState = rememberLazyGridState()
    val sortedWallpapers =
        rememberVisibilityList { wallpapers }.animatedAsGridAtLaunch(
            cells = columns,
            gridState = gridState,
            indexOffset = if (startItem != null || sectionTitle != null) 1 else 0
        )
    val scrollBehavior = TopAppBarDefaults.exitUntilCollapsedScrollBehavior()
    val fabExpanded by remember {
        derivedStateOf { gridState.firstVisibleItemIndex == 0 && gridState.firstVisibleItemScrollOffset < 200 }
    }
    val bottomInset = LocalPaddings.current.calculateBottomPadding()
    val horizontal = MaterialTheme.spacing.screenPadding

    Scaffold(
        modifier = modifier
            .fillMaxSize()
            .nestedScroll(scrollBehavior.nestedScrollConnection),
        topBar = {
            WallManTopAppBar(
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
        LazyVerticalGrid(
            columns = GridCells.Fixed(columns),
            state = gridState,
            contentPadding = PaddingValues(
                top = padding.calculateTopPadding() + MaterialTheme.spacing.small,
                bottom = bottomInset + 112.dp,
                start = horizontal + padding.calculateStartPadding(layoutDirection),
                end = horizontal + padding.calculateEndPadding(layoutDirection)
            ),
            horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.medium),
            verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.medium),
            modifier = Modifier.testTag("WallpaperList")
        ) {
            if (startItem != null || sectionTitle != null) {
                item(span = { GridItemSpan(maxLineSpan) }, contentType = "header") {
                    Box {
                        androidx.compose.foundation.layout.Column {
                            if (startItem != null) {
                                // The header can bleed to the screen edges (carousel).
                                Box(
                                    Modifier
                                        .withoutHorizontalPadding(horizontal)
                                        .padding(bottom = MaterialTheme.spacing.extraLarge)
                                ) {
                                    startItem(PaddingValues(horizontal = horizontal))
                                }
                            }
                            if (sectionTitle != null) Text(
                                sectionTitle,
                                style = MaterialTheme.typography.titleLargeEmphasized,
                                color = MaterialTheme.colorScheme.onSurface,
                                modifier = Modifier.padding(
                                    start = MaterialTheme.spacing.extraSmall,
                                    bottom = MaterialTheme.spacing.small
                                )
                            )
                        }
                    }
                }
            }
            visibilityItemsIndexed(
                sortedWallpapers,
                key = { _, it -> it.hashCode() },
                transition = { _, _ -> MaterialTheme.animation.emphasizedEnterExit() }
            ) { _, wallpaper ->
                WallpaperCard(
                    wallpaper = wallpaper,
                    modifier = Modifier
                        .animateItem()
                        .testTag("Wallpaper"),
                    onClick = { onClick(wallpaper) }
                )
            }
        }
    }
}
