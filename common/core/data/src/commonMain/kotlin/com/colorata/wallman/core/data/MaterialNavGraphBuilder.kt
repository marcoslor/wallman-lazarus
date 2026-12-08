package com.colorata.wallman.core.data

import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.material3.MotionScheme
import androidx.compose.animation.*
import androidx.compose.animation.core.FastOutLinearInEasing
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.remember
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.navigation.NamedNavArgument
import androidx.navigation.NavBackStackEntry
import androidx.navigation.NavDeepLink
import androidx.navigation.NavGraphBuilder
import androidx.navigation.NavType
import androidx.navigation.compose.composable
import androidx.navigation.navArgument
import kotlin.reflect.KProperty


class MaterialNavGraphBuilder(
    private val builder: NavGraphBuilder,
    val animation: Animation,
    /** Expressive motion scheme of the current theme; nav transitions are spring-based. */
    val motion: MotionScheme = MotionScheme.expressive(),
) {
    fun composable(
        route: String,
        arguments: List<NamedNavArgument> = emptyList(),
        deepLinks: List<NavDeepLink> = emptyList(),
        enterTransition: (AnimatedContentTransitionScope<NavBackStackEntry>.() -> EnterTransition?)? = null,
        exitTransition: (AnimatedContentTransitionScope<NavBackStackEntry>.() -> ExitTransition?)? = null,
        popEnterTransition: (AnimatedContentTransitionScope<NavBackStackEntry>.() -> EnterTransition?)? = enterTransition,
        popExitTransition: (AnimatedContentTransitionScope<NavBackStackEntry>.() -> ExitTransition?)? = exitTransition,
        content: @Composable AnimatedVisibilityScope.(NavBackStackEntry) -> Unit,
    ) {
        builder.composable(
            route = route,
            arguments = arguments,
            deepLinks = deepLinks,
            enterTransition = enterTransition,
            exitTransition = exitTransition,
            popEnterTransition = popEnterTransition,
            popExitTransition = popExitTransition,
            content = content
        )
    }

    fun DestinationArgument.toNavArgument() = navArgument(name) {
        type = NavType.StringType
        this.defaultValue = this@toNavArgument.defaultValue
    }
}

@Immutable
interface NavigationDestinationScope {
    operator fun getValue(thisObj: Any?, property: KProperty<Any?>): String?
}

internal class NavigationDestinationScopeImpl(private val entry: NavBackStackEntry) :
    NavigationDestinationScope {
    override operator fun getValue(thisObj: Any?, property: KProperty<Any?>): String? {
        return entry.arguments?.getString(property.name)
    }
}

fun NavigationDestinationScope.parameter(): NavigationDestinationScope = this

/*
 * Navigation transitions use the Expressive MotionScheme springs.
 *
 * - Top-level destinations (flat): fade-through with a subtle spatial scale.
 * - Child destinations (continuous): shared-axis X forward/back.
 * - Pop exits shrink toward 90 % while fading, matching the in-app predictive-back pattern;
 *   Navigation Compose seeks these pop transitions while the back gesture is in progress.
 */

private fun MaterialNavGraphBuilder.fadeThroughIn(): EnterTransition =
    fadeIn(motion.defaultEffectsSpec()) + scaleIn(motion.defaultSpatialSpec(), initialScale = 0.94f)

private fun MaterialNavGraphBuilder.fadeThroughOut(): ExitTransition =
    fadeOut(motion.fastEffectsSpec())

private fun MaterialNavGraphBuilder.predictiveBackOut(): ExitTransition =
    fadeOut(motion.defaultEffectsSpec()) + scaleOut(motion.defaultSpatialSpec(), targetScale = 0.9f)

private fun MaterialNavGraphBuilder.sharedAxisXIn(forward: Boolean): EnterTransition =
    slideInHorizontally(motion.defaultSpatialSpec()) { if (forward) it / 6 else -it / 6 } +
            fadeIn(motion.defaultEffectsSpec())

private fun MaterialNavGraphBuilder.sharedAxisXOut(forward: Boolean): ExitTransition =
    slideOutHorizontally(motion.defaultSpatialSpec()) { if (forward) -it / 6 else it / 6 } +
            fadeOut(motion.fastEffectsSpec())

fun MaterialNavGraphBuilder.flatComposable(
    destination: Destination,
    hasContinuousChildren: Boolean = false,
    enterTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> EnterTransition = {
        fadeThroughIn()
    },
    exitTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> ExitTransition = {
        if (hasContinuousChildren) sharedAxisXOut(forward = true) else fadeThroughOut()
    },
    popEnterTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> EnterTransition = {
        if (hasContinuousChildren) sharedAxisXIn(forward = false) else fadeThroughIn()
    },
    popExitTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> ExitTransition = {
        predictiveBackOut()
    },
    content: @Composable NavigationDestinationScope.() -> Unit
) {
    composable(
        destination.name,
        arguments = destination.arguments.map { it.toNavArgument() },
        enterTransition = enterTransition,
        exitTransition = exitTransition,
        popEnterTransition = popEnterTransition,
        popExitTransition = popExitTransition
    ) {
        val scope = remember { NavigationDestinationScopeImpl(it) }
        content(scope)
    }
}

fun MaterialNavGraphBuilder.continuousComposable(
    destination: Destination,
    hasContinuousChildren: Boolean = false,
    enterTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> EnterTransition = {
        sharedAxisXIn(forward = true)
    },
    exitTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> ExitTransition = {
        if (hasContinuousChildren) sharedAxisXOut(forward = true) else fadeThroughOut()
    },
    popEnterTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> EnterTransition = {
        if (hasContinuousChildren) sharedAxisXIn(forward = false) else fadeThroughIn()
    },
    popExitTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> ExitTransition = {
        predictiveBackOut() + slideOutHorizontally(motion.defaultSpatialSpec()) { it / 8 }
    },
    content: @Composable NavigationDestinationScope.() -> Unit
) = flatComposable(
    destination,
    hasContinuousChildren,
    enterTransition,
    exitTransition,
    popEnterTransition,
    popExitTransition,
    content
)
