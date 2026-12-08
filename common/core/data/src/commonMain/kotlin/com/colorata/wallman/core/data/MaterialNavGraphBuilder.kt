package com.colorata.wallman.core.data

import androidx.compose.animation.scaleOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.material3.MotionScheme
import androidx.compose.animation.*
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
 * Navigation transitions: spatial only, no cross-fades.
 *
 * - Switching top-level destinations (navigation bar / rail) is an immediate swap: the selected
 *   destination indicator already explains the change, and a fade would only delay the content.
 * - Opening a child screen is a push along the X axis on the Expressive spatial spring: the new
 *   screen slides in over the previous one, which drifts a quarter of the way out.
 * - Going back reverses the push and scales the leaving screen down slightly. Navigation Compose
 *   seeks pop transitions with the predictive back gesture, so the scale tracks the finger.
 *
 * Every destination draws an opaque surface, so overlapping slides never show through.
 */

private fun MaterialNavGraphBuilder.pushIn(): EnterTransition =
    slideInHorizontally(motion.defaultSpatialSpec()) { it }

private fun MaterialNavGraphBuilder.pushOut(): ExitTransition =
    slideOutHorizontally(motion.defaultSpatialSpec()) { -it / 4 }

private fun MaterialNavGraphBuilder.popIn(): EnterTransition =
    slideInHorizontally(motion.defaultSpatialSpec()) { -it / 4 }

private fun MaterialNavGraphBuilder.popOut(): ExitTransition =
    slideOutHorizontally(motion.defaultSpatialSpec()) { it } +
            scaleOut(motion.defaultSpatialSpec(), targetScale = 0.92f)

fun MaterialNavGraphBuilder.flatComposable(
    destination: Destination,
    hasContinuousChildren: Boolean = false,
    enterTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> EnterTransition = {
        EnterTransition.None
    },
    exitTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> ExitTransition = {
        // Hidden under the incoming screen on a tab switch; visible behind a pushed child.
        pushOut()
    },
    popEnterTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> EnterTransition = {
        popIn()
    },
    popExitTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> ExitTransition = {
        ExitTransition.None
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
        pushIn()
    },
    exitTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> ExitTransition = {
        pushOut()
    },
    popEnterTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> EnterTransition = {
        popIn()
    },
    popExitTransition: AnimatedContentTransitionScope<NavBackStackEntry>.() -> ExitTransition = {
        popOut()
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
