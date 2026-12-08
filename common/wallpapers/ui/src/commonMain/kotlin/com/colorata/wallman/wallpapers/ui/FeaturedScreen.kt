package com.colorata.wallman.wallpapers.ui

import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.colorata.wallman.core.data.Destinations
import com.colorata.wallman.core.data.MaterialNavGraphBuilder
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.flatComposable
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.data.viewModel
import com.colorata.wallman.core.ui.util.LocalWindowSizeConfiguration
import com.colorata.wallman.core.ui.util.isCompact
import com.colorata.wallman.wallpapers.MainDestination
import com.colorata.wallman.wallpapers.WallpapersModule
import com.colorata.wallman.wallpapers.ui.components.FeaturedWallpapersCarousel
import com.colorata.wallman.wallpapers.ui.components.FilteredWallpaperCards
import com.colorata.wallman.wallpapers.viewmodel.MainViewModel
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

@Composable
private fun FeaturedScreen(state: MainViewModel.MainScreenState, modifier: Modifier = Modifier) {
    val windowSize = LocalWindowSizeConfiguration.current
    val featuredWallpapers = remember(windowSize, state.featuredWallpapers) {
        state.featuredWallpapers.takeLast(if (windowSize.isCompact()) 6 else 10).reversed()
            .toImmutableList()
    }
    FilteredWallpaperCards(
        onClick = {
            state.onEvent(MainViewModel.MainScreenEvent.ClickOnWallpaper(it))
        },
        name = rememberString(Strings.exploreNew),
        modifier = modifier,
        startItem = { padding ->
            FeaturedWallpapersCarousel(
                featuredWallpapers,
                onClick = {
                    state.onEvent(MainViewModel.MainScreenEvent.ClickOnWallpaper(it))
                },
                contentPadding = padding,
            )
        },
        sectionTitle = rememberString(Strings.allWallpapers),
        wallpapers = state.wallpapers,
        onRandomWallpaper = {
            state.onEvent(MainViewModel.MainScreenEvent.RandomWallpaper)
        },
    )
}
