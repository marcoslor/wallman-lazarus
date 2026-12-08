package com.colorata.wallman.categories.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.lazy.staggeredgrid.LazyVerticalStaggeredGrid
import androidx.compose.foundation.lazy.staggeredgrid.StaggeredGridCells
import androidx.compose.foundation.lazy.staggeredgrid.rememberLazyStaggeredGridState
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.platform.testTag
import androidx.compose.material3.windowsizeclass.WindowWidthSizeClass
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.colorata.wallman.categories.api.CategoriesDestination
import com.colorata.wallman.categories.ui.components.CategoryCard
import com.colorata.wallman.categories.viewmodel.CategoriesViewModel
import com.colorata.wallman.core.data.Destinations
import com.colorata.wallman.core.data.MaterialNavGraphBuilder
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.flatComposable
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.data.viewModel
import com.colorata.wallman.core.ui.components.WallManTopAppBar
import com.colorata.wallman.core.ui.list.animatedAsGridAtLaunch
import com.colorata.wallman.core.ui.list.rememberVisibilityList
import com.colorata.wallman.core.ui.list.visibilityItemsIndexed
import com.colorata.wallman.core.ui.theme.LocalPaddings
import com.colorata.wallman.core.ui.theme.screenPadding
import com.colorata.wallman.core.ui.theme.spacing
import com.colorata.wallman.core.ui.util.LocalWindowSizeConfiguration
import com.colorata.wallman.wallpapers.WallpapersModule
import com.colorata.wallman.wallpapers.categoryWallpapers
import kotlinx.collections.immutable.toImmutableList

context(module: WallpapersModule)
fun MaterialNavGraphBuilder.categoriesScreen() {
    flatComposable(Destinations.CategoriesDestination(), hasContinuousChildren = true) {
        CategoriesScreen(module)
    }
}

@Composable
fun CategoriesScreen(module: WallpapersModule, modifier: Modifier = Modifier) {
    val viewModel = viewModel { module.CategoriesViewModel() }
    val state by viewModel.state.collectAsStateWithLifecycle()
    CategoriesScreen(state, modifier)
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun CategoriesScreen(
    state: CategoriesViewModel.CategoriesScreenState, modifier: Modifier = Modifier
) {
    val windowSize = LocalWindowSizeConfiguration.current
    val cellsCount = when (windowSize.widthSizeClass) {
        WindowWidthSizeClass.Compact -> 1
        WindowWidthSizeClass.Medium -> 2
        else -> 3
    }
    val gridState = rememberLazyStaggeredGridState()
    val animatedList = rememberVisibilityList { state.categories }
        .animatedAsGridAtLaunch(cellsCount, gridState)
    val scrollBehavior = TopAppBarDefaults.exitUntilCollapsedScrollBehavior()
    val horizontal = MaterialTheme.spacing.screenPadding
    val bottomInset = LocalPaddings.current.calculateBottomPadding()

    Scaffold(
        modifier = modifier
            .fillMaxSize()
            .nestedScroll(scrollBehavior.nestedScrollConnection),
        topBar = {
            WallManTopAppBar(rememberString(Strings.categories), scrollBehavior)
        },
        contentWindowInsets = WindowInsets(0)
    ) { padding ->
        LazyVerticalStaggeredGrid(
            StaggeredGridCells.Fixed(cellsCount),
            state = gridState,
            modifier = Modifier
                .fillMaxSize()
                .testTag("CategoriesList"),
            verticalItemSpacing = MaterialTheme.spacing.medium,
            horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.medium),
            contentPadding = PaddingValues(
                top = padding.calculateTopPadding() + MaterialTheme.spacing.small,
                start = horizontal,
                end = horizontal,
                bottom = bottomInset + horizontal
            )
        ) {
            visibilityItemsIndexed(animatedList, key = { _, it -> it.name }) { index, category ->
                CategoryCard(
                    category = category,
                    wallpapers = remember(category, state.wallpapers) {
                        category.categoryWallpapers(state.wallpapers).toImmutableList()
                    },
                    onClick = {
                        state.onEvent(CategoriesViewModel.CategoriesScreenEvent.ClickOnCategory(index))
                    },
                    shapeSet = index
                )
            }
        }
    }
}
