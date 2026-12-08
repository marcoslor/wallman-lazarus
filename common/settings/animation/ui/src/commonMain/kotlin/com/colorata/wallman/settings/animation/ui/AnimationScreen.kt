@file:OptIn(ExperimentalMaterial3ExpressiveApi::class)

package com.colorata.wallman.settings.animation.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.material3.ButtonGroupDefaults
import androidx.compose.material3.ExperimentalMaterial3ExpressiveApi
import androidx.compose.material3.MaterialShapes
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.ToggleButton
import androidx.compose.material3.toShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.colorata.wallman.core.data.AnimationType
import com.colorata.wallman.core.data.Destinations
import com.colorata.wallman.core.data.MaterialNavGraphBuilder
import com.colorata.wallman.core.data.Polyglot
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.animation
import com.colorata.wallman.core.data.continuousComposable
import com.colorata.wallman.core.data.module.CoreModule
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.data.viewModel
import com.colorata.wallman.core.ui.LightDarkPreview
import com.colorata.wallman.core.ui.animation.animateVisibility
import com.colorata.wallman.core.ui.components.SettingsScaffold
import com.colorata.wallman.core.ui.components.settingsItemWidth
import com.colorata.wallman.core.ui.theme.WallManPreviewTheme
import com.colorata.wallman.core.ui.theme.emphasizedEnterExit
import com.colorata.wallman.core.ui.theme.spacing
import com.colorata.wallman.settings.animation.api.AnimationScreen
import com.colorata.wallman.settings.animation.viewmodel.AnimationEvent
import com.colorata.wallman.settings.animation.viewmodel.AnimationState
import com.colorata.wallman.settings.animation.viewmodel.AnimationViewModel
import kotlinx.collections.immutable.toImmutableList
import kotlinx.coroutines.delay

context(module: CoreModule)
fun MaterialNavGraphBuilder.animationScreen() {
    continuousComposable(Destinations.AnimationScreen()) {
        AnimationScreen(module)
    }
}

@Composable
fun AnimationScreen(module: CoreModule, modifier: Modifier = Modifier) {
    val viewModel = viewModel { module.AnimationViewModel() }
    val state by viewModel.state.collectAsState()
    AnimationScreen(state, onBack = { module.navigationController.pop() }, modifier)
}

/**
 * App motion setting: a live preview of the entrance transition above a connected button group
 * (Slide / Scale / Fade). The choice is still stored in AppSettings.animationType.
 */
@Composable
fun AnimationScreen(state: AnimationState, onBack: () -> Unit, modifier: Modifier = Modifier) {
    SettingsScaffold(
        title = rememberString(Strings.animations),
        subtitle = rememberString(Strings.makeMotionYourOwn),
        onBack = onBack,
        modifier = modifier,
        itemSpacing = MaterialTheme.spacing.large
    ) {
        item {
            AnimationPreview(
                state.selectedAnimationType,
                Modifier
                    .settingsItemWidth()
                    .fillMaxWidth()
                    .height(280.dp)
            )
        }
        item {
            Row(
                Modifier
                    .settingsItemWidth()
                    .fillMaxWidth()
                    .selectableGroup(),
                horizontalArrangement = Arrangement.spacedBy(ButtonGroupDefaults.ConnectedSpaceBetween)
            ) {
                val types = state.availableTypes
                types.forEachIndexed { index, type ->
                    val checked = type == state.selectedAnimationType
                    ToggleButton(
                        checked = checked,
                        onCheckedChange = { state.onEvent(AnimationEvent.SelectAnimationType(type)) },
                        shapes = when (index) {
                            0 -> ButtonGroupDefaults.connectedLeadingButtonShapes()
                            types.lastIndex -> ButtonGroupDefaults.connectedTrailingButtonShapes()
                            else -> ButtonGroupDefaults.connectedMiddleButtonShapes()
                        },
                        modifier = Modifier
                            .weight(1f)
                            .height(56.dp)
                            .semantics { role = Role.RadioButton }
                    ) {
                        Text(rememberString(stringForAnimationType(type)))
                    }
                }
            }
        }
    }
}

fun stringForAnimationType(animationType: AnimationType): Polyglot {
    return when (animationType) {
        AnimationType.Slide -> Strings.slide
        AnimationType.Scale -> Strings.scale
        AnimationType.Fade -> Strings.fade
    }
}

@Composable
private fun AnimationPreview(type: AnimationType, modifier: Modifier = Modifier) {
    var visible by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) {
        while (true) {
            visible = !visible
            delay(1600)
        }
    }
    val animation = MaterialTheme.animation.copy(animationType = type)
    Surface(
        shape = MaterialTheme.shapes.extraLarge,
        color = MaterialTheme.colorScheme.surfaceContainer,
        modifier = modifier
    ) {
        Box(contentAlignment = Alignment.Center) {
            Row(horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.medium)) {
                listOf(MaterialShapes.Cookie9Sided, MaterialShapes.Clover4Leaf, MaterialShapes.Sunny)
                    .forEachIndexed { index, polygon ->
                        val shape = polygon.toShape()
                        val color = when (index) {
                            0 -> MaterialTheme.colorScheme.primary
                            1 -> MaterialTheme.colorScheme.tertiary
                            else -> MaterialTheme.colorScheme.secondary
                        }
                        Box(
                            Modifier
                                .animateVisibility(visible, animation.emphasizedEnterExit())
                                .size(80.dp)
                                .background(color, shape)
                        )
                    }
            }
        }
    }
}

@LightDarkPreview
@Composable
private fun AnimationScreenPreview() {
    WallManPreviewTheme {
        var selected by remember { mutableStateOf(AnimationType.Slide) }
        AnimationScreen(AnimationState(selected, AnimationType.entries.toImmutableList()) {
            when (it) {
                is AnimationEvent.SelectAnimationType -> selected = it.type
            }
        }, onBack = {})
    }
}
