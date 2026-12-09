package com.colorata.wallman.wallpapers.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.heading
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.colorata.wallman.core.data.Destinations
import com.colorata.wallman.core.data.MaterialNavGraphBuilder
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.flatComposable
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.data.viewModel
import com.colorata.wallman.core.ui.components.WallpaperPalette
import com.colorata.wallman.core.ui.theme.LocalAppWallpaper
import com.colorata.wallman.core.ui.theme.screenPadding
import com.colorata.wallman.core.ui.theme.spacing
import com.colorata.wallman.core.ui.util.LocalWindowSizeConfiguration
import com.colorata.wallman.core.ui.util.isCompact
import com.colorata.wallman.wallpapers.MainDestination
import com.colorata.wallman.wallpapers.WallpaperI
import com.colorata.wallman.wallpapers.WallpapersModule
import com.colorata.wallman.wallpapers.firstPreviewRes
import com.colorata.wallman.wallpapers.ui.components.FeaturedWallpapersCarousel
import com.colorata.wallman.wallpapers.ui.components.FilteredWallpaperCards
import com.colorata.wallman.wallpapers.viewmodel.MainViewModel
import kotlinx.collections.immutable.ImmutableList
import kotlinx.collections.immutable.toImmutableList

context(module: WallpapersModule)
fun MaterialNavGraphBuilder.mainScreen() {
    flatComposable(Destinations.MainDestination()) {
        FeaturedScreen(module)
    }
}

@Composable
fun FeaturedScreen(module: WallpapersModule, modifier: Modifier = Modifier) {
    val viewModel = viewModel { module.MainViewModel() }
    val state by viewModel.state.collectAsStateWithLifecycle()
    FeaturedScreen(state, modifier)
}

/**
 * Explore. The app takes its colours from the featured wallpaper in the middle of the hero
 * carousel (see LocalAppWallpaper): swiping to the next poster washes the palette over to that
 * wallpaper's, the same relationship Android draws between a wallpaper and the system colours.
 */
@Composable
private fun FeaturedScreen(state: MainViewModel.MainScreenState, modifier: Modifier = Modifier) {
    val windowSize = LocalWindowSizeConfiguration.current
    val featuredWallpapers = remember(windowSize, state.featuredWallpapers) {
        state.featuredWallpapers.takeLast(if (windowSize.isCompact()) 6 else 10).reversed()
            .toImmutableList()
    }
    val appWallpaper = LocalAppWallpaper.current
    LaunchedEffect(featuredWallpapers) {
        if (appWallpaper.value == null) appWallpaper.value = featuredWallpapers.firstOrNull()?.firstPreviewRes()
    }
    FilteredWallpaperCards(
            onClick = {
                state.onEvent(MainViewModel.MainScreenEvent.ClickOnWallpaper(it))
            },
            name = rememberString(Strings.exploreNew),
            modifier = modifier,
            header = {
                ExploreHeader(
                    featuredWallpapers,
                    onClick = { state.onEvent(MainViewModel.MainScreenEvent.ClickOnWallpaper(it)) },
                    onCurrentChange = { appWallpaper.value = it.firstPreviewRes() },
                )
            },
            sectionTitle = rememberString(Strings.allWallpapers),
            typeFilter = true,
            wallpapers = state.wallpapers,
            onRandomWallpaper = {
                state.onEvent(MainViewModel.MainScreenEvent.RandomWallpaper)
            },
    )
}

/** Masthead in poster type, the featured hero carousel and the current palette. */
@Composable
private fun ExploreHeader(
    featuredWallpapers: ImmutableList<WallpaperI>,
    onClick: (WallpaperI) -> Unit,
    onCurrentChange: (WallpaperI) -> Unit,
    modifier: Modifier = Modifier,
) {
    val windowSize = LocalWindowSizeConfiguration.current
    val horizontal = MaterialTheme.spacing.screenPadding
    Column(
        modifier.statusBarsPadding(),
        verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.large)
    ) {
        Column(
            Modifier.padding(start = horizontal, end = horizontal, top = MaterialTheme.spacing.extraLarge),
        ) {
            Text(
                rememberString(Strings.appName),
                style = MaterialTheme.typography.labelLargeEmphasized,
                color = MaterialTheme.colorScheme.primary,
            )
            Text(
                rememberString(Strings.exploreNew),
                style = MaterialTheme.typography.displayLargeEmphasized,
                color = MaterialTheme.colorScheme.onSurface,
                modifier = Modifier.semantics { heading() }
            )
        }
        FeaturedWallpapersCarousel(
            featuredWallpapers,
            onClick = onClick,
            height = if (windowSize.isCompact()) 480.dp else 540.dp,
            contentPadding = PaddingValues(horizontal = horizontal),
            onCurrentChange = onCurrentChange,
        )
        WallpaperPalette(Modifier.padding(horizontal = horizontal))
    }
}
