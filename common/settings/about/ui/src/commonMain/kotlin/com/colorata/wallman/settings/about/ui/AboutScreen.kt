@file:OptIn(ExperimentalMaterial3ExpressiveApi::class)

package com.colorata.wallman.settings.about.ui

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Person
import androidx.compose.material3.ExperimentalMaterial3ExpressiveApi
import androidx.compose.material3.MaterialShapes
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.tooling.preview.Preview
import androidx.compose.ui.unit.dp
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.LinearEasing
import androidx.graphics.shapes.Morph
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.colorata.wallman.core.data.Destinations
import com.colorata.wallman.core.data.MaterialNavGraphBuilder
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.animation
import com.colorata.wallman.core.data.continuousComposable
import com.colorata.wallman.core.data.module.CoreModule
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.data.viewModel
import com.colorata.wallman.core.ui.R
import com.colorata.wallman.core.ui.animation.animateVisibility
import com.colorata.wallman.core.ui.components.ListItem
import com.colorata.wallman.core.ui.components.SegmentedListRow
import com.colorata.wallman.core.ui.components.SettingsScaffold
import com.colorata.wallman.core.ui.components.settingsItemWidth
import com.colorata.wallman.core.ui.list.animatedAtLaunch
import com.colorata.wallman.core.ui.list.rememberVisibilityList
import com.colorata.wallman.core.ui.modifiers.detectRotation
import com.colorata.wallman.core.ui.modifiers.displayRotation
import com.colorata.wallman.core.ui.modifiers.rememberRotationState
import com.colorata.wallman.core.ui.shapes.MorphShape
import com.colorata.wallman.core.ui.theme.WallManPreviewTheme
import com.colorata.wallman.core.ui.theme.emphasizedEnterExit
import com.colorata.wallman.core.ui.theme.spacing
import com.colorata.wallman.settings.about.api.AboutDestination
import com.colorata.wallman.settings.about.viewmodel.AboutViewModel
import com.colorata.wallman.ui.icons.BugReport
import com.colorata.wallman.ui.icons.Code
import kotlinx.collections.immutable.persistentListOf

context(module: CoreModule)
fun MaterialNavGraphBuilder.aboutScreen() {
    continuousComposable(Destinations.AboutDestination()) {
        AboutScreen(module)
    }
}

@Composable
fun AboutScreen(module: CoreModule, modifier: Modifier = Modifier) {
    val viewModel = viewModel { module.AboutViewModel() }
    val state by viewModel.state.collectAsStateWithLifecycle()
    AboutScreen(state, onBack = { module.navigationController.pop() }, modifier)
}

/**
 * About WallMan Lazarus: a slowly morphing logo badge (soft burst ↔ cookie), the app name with a
 * credit line for Colorata's original WallMan, and a segmented list of actions.
 */
@Composable
private fun AboutScreen(
    state: AboutViewModel.AboutScreenState,
    onBack: () -> Unit,
    modifier: Modifier = Modifier
) {
    val animatedItems = rememberVisibilityList { state.aboutItems }.animatedAtLaunch()
    val transition = MaterialTheme.animation.emphasizedEnterExit()
    SettingsScaffold(
        title = rememberString(Strings.aboutWallMan),
        onBack = onBack,
        modifier = modifier
    ) {
        item(contentType = "header") {
            Column(
                Modifier
                    .settingsItemWidth()
                    .fillMaxWidth()
                    .padding(bottom = MaterialTheme.spacing.extraLarge),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.medium)
            ) {
                Logo(Modifier.size(220.dp))
                Text(
                    rememberString(Strings.appName),
                    style = MaterialTheme.typography.headlineLargeEmphasized,
                    color = MaterialTheme.colorScheme.onSurface,
                    textAlign = TextAlign.Center
                )
                Text(
                    rememberString(Strings.basedOnWallMan),
                    style = MaterialTheme.typography.bodyLarge,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    textAlign = TextAlign.Center
                )
            }
        }
        itemsIndexed(animatedItems) { index, item ->
            SegmentedListRow(
                remember(item) { ListItem(item.name, item.description, item.icon) },
                index = index,
                count = animatedItems.size,
                onClick = item.onClick,
                modifier = Modifier
                    .settingsItemWidth()
                    .fillMaxWidth()
                    .animateVisibility(animatedItems.visible[index], transition)
            )
        }
    }
}

@Composable
private fun Logo(modifier: Modifier = Modifier) {
    val morph = remember { Morph(MaterialShapes.SoftBurst, MaterialShapes.Cookie12Sided) }
    val infinite = rememberInfiniteTransition(label = "Logo")
    val progress by infinite.animateFloat(
        0f, 1f,
        infiniteRepeatable(tween(4000), RepeatMode.Reverse),
        label = "Logo morph"
    )
    val rotation by infinite.animateFloat(
        0f, 360f,
        infiniteRepeatable(tween(40000, easing = LinearEasing)),
        label = "Logo rotation"
    )
    val rotationState = rememberRotationState()
    Box(
        modifier
            .detectRotation(rotationState)
            .displayRotation(rotationState),
        contentAlignment = Alignment.Center
    ) {
        Box(
            Modifier
                .fillMaxSize()
                .clip(MorphShape(morph, progress, rotation))
                .background(Color(0xFF2F3032))
        )
        Image(
            painter = painterResource(id = R.drawable.ic_launcher_foreground),
            contentDescription = null,
            modifier = Modifier
                .fillMaxSize()
                .graphicsLayer {
                    scaleX = 1.3f
                    scaleY = 1.3f
                },
            contentScale = ContentScale.Crop
        )
    }
}

@Preview(widthDp = 400, heightDp = 900)
@Composable
private fun AboutScreenPreview() {
    WallManPreviewTheme {
        val state = remember {
            AboutViewModel.AboutScreenState(
                aboutItems = persistentListOf(
                    AboutViewModel.AboutItem(Strings.versionOfWallMan, Strings.actualVersion, Icons.Default.Info) {},
                    AboutViewModel.AboutItem(Strings.originalApp, Strings.colorata, Icons.Default.Person) {},
                    AboutViewModel.AboutItem(Strings.github, Strings.tapToOpen, Icons.Default.Code) {},
                    AboutViewModel.AboutItem(Strings.reportBug, Strings.requiresAccountInGithub, Icons.Default.BugReport) {}
                ), clicksOnVersion = 0
            ) { }
        }
        AboutScreen(state = state, onBack = {})
    }
}
