package com.colorata.wallman.shared

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.expandHorizontally
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.shrinkHorizontally
import androidx.compose.animation.shrinkVertically
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.ShortNavigationBar
import androidx.compose.material3.ShortNavigationBarItem
import androidx.compose.material3.Text
import androidx.compose.material3.WideNavigationRail
import androidx.compose.material3.WideNavigationRailItem
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.ExperimentalComposeUiApi
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.semantics.testTagsAsResourceId
import androidx.compose.ui.unit.max
import com.colorata.wallman.categories.ui.categoriesScreen
import com.colorata.wallman.categories.ui.categoryDetailsScreen
import com.colorata.wallman.core.data.Destination
import com.colorata.wallman.core.data.Destinations
import com.colorata.wallman.core.data.animation
import com.colorata.wallman.core.data.destination
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.di.LocalGraph
import com.colorata.wallman.core.ui.theme.LocalPaddings
import com.colorata.wallman.core.ui.util.LocalWindowSizeConfiguration
import com.colorata.wallman.core.ui.util.isCompactWidth
import com.colorata.wallman.settings.about.ui.aboutScreen
import com.colorata.wallman.settings.about.ui.settingsScreen
import com.colorata.wallman.settings.animation.ui.animationScreen
import com.colorata.wallman.settings.memory.ui.cacheScreen
import com.colorata.wallman.settings.mirror.ui.mirrorScreen
import com.colorata.wallman.wallpapers.MainDestination
import com.colorata.wallman.wallpapers.ui.mainScreen
import com.colorata.wallman.wallpapers.ui.wallpaperDetailsScreen
import com.colorata.wallman.widget.ui.shapePickerScreen

/**
 * App shell. Compact width: M3 Expressive short navigation bar. Medium/expanded width: wide
 * navigation rail (collapsed). Both are only shown on the three top-level destinations and slide
 * away, using the theme's spatial springs, on detail screens so wallpaper imagery gets the room.
 */
@OptIn(ExperimentalComposeUiApi::class)
@Composable
fun Navigation(startDestination: Destination = Destinations.MainDestination()) {
    val navController = LocalGraph.current.coreModule.navigationController
    val windowSize = LocalWindowSizeConfiguration.current
    val route by navController.currentPath.collectAsState()
    val clickOnRoute =
        remember { { newRoute: String -> navController.resetRootTo(destination(newRoute)) } }
    val isTopLevel = remember(route) {
        route.isEmpty() || route in quickAccessibleDestinations.map { it.destination.path }
    }
    val motion = MaterialTheme.motionScheme

    val compact = windowSize.isCompactWidth()
    Scaffold(
        bottomBar = {
            if (compact) AnimatedVisibility(
                visible = isTopLevel,
                enter = expandVertically(motion.defaultSpatialSpec()) + fadeIn(motion.defaultEffectsSpec()),
                exit = shrinkVertically(motion.fastSpatialSpec()) + fadeOut(motion.fastEffectsSpec()),
            ) {
                BottomBar(route, onClick = clickOnRoute)
            }
        },
        contentWindowInsets = WindowInsets(0),
        modifier = Modifier.semantics { testTagsAsResourceId = true }
    ) { padding ->
        val navigationBarInset = WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding()
        Row(Modifier.fillMaxSize()) {
            if (!compact) AnimatedVisibility(
                visible = isTopLevel,
                enter = expandHorizontally(motion.defaultSpatialSpec()) + fadeIn(motion.defaultEffectsSpec()),
                exit = shrinkHorizontally(motion.fastSpatialSpec()) + fadeOut(motion.fastEffectsSpec()),
            ) {
                SideBar(currentRoute = route, onClick = clickOnRoute)
            }
            CompositionLocalProvider(
                // Screens pad their scrolling content by this so nothing hides under the bar.
                LocalPaddings provides PaddingValues(
                    bottom = max(padding.calculateBottomPadding(), navigationBarInset)
                )
            ) {
                // Not using movableContentOf
                // because it causes "node attached multiple times" exception
                // and also ANR in android
                Navigator(startDestination = startDestination)
            }
        }
    }
}

@Composable
private fun Navigator(
    modifier: Modifier = Modifier,
    startDestination: Destination = Destinations.MainDestination()
) {
    val graph = LocalGraph.current
    val navController = graph.coreModule.navigationController
    navController.NavigationHost(
        startDestination,
        MaterialTheme.animation,
        modifier
    ) {
        with(graph.coreModule) {
            settingsScreen()
            aboutScreen()
            mirrorScreen()
            animationScreen()
        }

        with(graph.wallpapersModule) {
            mainScreen()
            wallpaperDetailsScreen()

            categoriesScreen()
            categoryDetailsScreen()

            cacheScreen()
        }

        with(graph.widgetModule) {
            shapePickerScreen()
        }
    }
}

@Composable
fun BottomBar(currentRoute: String, onClick: (route: String) -> Unit) {
    ShortNavigationBar {
        quickAccessibleDestinations.forEach {
            val destination = it.destination
            val selected = currentRoute == destination.path
            ShortNavigationBarItem(
                selected = selected,
                onClick = { if (!selected) onClick(destination.path) },
                icon = {
                    Icon(
                        imageVector = if (selected) it.filledIcon else it.outlinedIcon,
                        contentDescription = null
                    )
                },
                label = { Text(text = rememberString(string = it.previewName)) },
                modifier = Modifier.testTag(destination.path)
            )
        }
    }
}

@Composable
private fun SideBar(
    currentRoute: String,
    onClick: (route: String) -> Unit,
    modifier: Modifier = Modifier
) {
    WideNavigationRail(modifier) {
        quickAccessibleDestinations.forEach {
            val destination = it.destination
            val selected = destination.path == currentRoute
            WideNavigationRailItem(
                selected = selected,
                onClick = { if (!selected) onClick(destination.path) },
                icon = {
                    Icon(
                        imageVector = if (selected) it.filledIcon else it.outlinedIcon,
                        contentDescription = null
                    )
                },
                label = { Text(rememberString(it.previewName)) },
                railExpanded = false,
                modifier = Modifier.testTag(destination.path)
            )
        }
    }
}
