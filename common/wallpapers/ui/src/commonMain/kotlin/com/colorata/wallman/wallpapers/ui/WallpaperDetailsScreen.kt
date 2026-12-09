package com.colorata.wallman.wallpapers.ui

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.ContentTransform
import androidx.compose.animation.AnimatedContentTransitionScope
import androidx.compose.animation.SizeTransform
import androidx.compose.animation.expandVertically
import androidx.compose.animation.shrinkVertically
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Warning
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3ExpressiveApi
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.FloatingToolbarDefaults
import androidx.compose.material3.HorizontalFloatingToolbar
import androidx.compose.material3.Icon
import androidx.compose.material3.LinearWavyProgressIndicator
import androidx.compose.material3.LoadingIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.MotionScheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.windowsizeclass.WindowWidthSizeClass
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.semantics.LiveRegionMode
import androidx.compose.ui.semantics.liveRegion
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.colorata.wallman.core.data.Destinations
import com.colorata.wallman.core.data.MaterialNavGraphBuilder
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.continuousComposable
import com.colorata.wallman.core.data.icons.InstallMobile
import com.colorata.wallman.core.data.parameter
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.data.viewModel
import com.colorata.wallman.core.ui.LightDarkPreview
import com.colorata.wallman.core.ui.components.BackButton
import com.colorata.wallman.core.ui.theme.WallManContentTheme
import com.colorata.wallman.core.ui.theme.WallManPreviewTheme
import com.colorata.wallman.core.ui.theme.spacing
import com.colorata.wallman.core.ui.util.LocalWindowSizeConfiguration
import com.colorata.wallman.ui.icons.Download
import com.colorata.wallman.wallpapers.DynamicWallpaper
import com.colorata.wallman.wallpapers.WallpaperDetailsDestination
import com.colorata.wallman.wallpapers.WallpaperI
import com.colorata.wallman.wallpapers.WallpapersModule
import com.colorata.wallman.wallpapers.canBe
import com.colorata.wallman.wallpapers.supportsDynamicWallpapers
import com.colorata.wallman.wallpapers.ui.components.MotionClips
import com.colorata.wallman.wallpapers.ui.components.livePreviewRes
import com.colorata.wallman.wallpapers.ui.components.DescriptionAndActions
import com.colorata.wallman.wallpapers.ui.components.PreviewImage
import com.colorata.wallman.wallpapers.viewmodel.WallpaperDetailsViewModel
import com.colorata.wallman.wallpapers.viewmodel.WallpaperDetailsViewModel.WallpaperDetailsScreenEvent
import com.colorata.wallman.wallpapers.walls
import kotlin.math.roundToInt

context(module: WallpapersModule)
fun MaterialNavGraphBuilder.wallpaperDetailsScreen() {
    continuousComposable(Destinations.WallpaperDetailsDestination()) {
        val index by parameter()
        WallpaperDetailsScreen(module, wallpaperIndex = index?.toInt() ?: 0)
    }
}

@Composable
fun WallpaperDetailsScreen(module: WallpapersModule, wallpaperIndex: Int, modifier: Modifier = Modifier) {
    val viewModel = viewModel { module.WallpaperDetailsViewModel(wallpaperIndex) }
    val state by viewModel.state.collectAsStateWithLifecycle()
    WallpaperDetailsScreen(state, onBack = { module.navigationController.pop() }, modifier)
}

/**
 * Wallpaper details, tinted with a content-based scheme extracted from the wallpaper. The
 * wallpaper itself leads as a tall poster (drag it to tilt it in 3D, as in the original app),
 * followed by the name in poster type, the wallpaper palette, the Dynamic/Static button group,
 * info chips and variants. Actions live in a floating toolbar; while a pack downloads, a wavy
 * progress indicator with the percentage rides above it. Nothing animates in on entry.
 */
@Composable
private fun WallpaperDetailsScreen(
    state: WallpaperDetailsViewModel.WallpaperDetailsScreenState,
    onBack: () -> Unit,
    modifier: Modifier = Modifier
) {
    val scrollState = rememberScrollState()
    val windowSize = LocalWindowSizeConfiguration.current

    val live = state.selectedWallpaperType == WallpaperI.SelectedWallpaperType.Dynamic
    // A live wallpaper that follows the dark theme shows its night shot while it is the one selected.
    val poster = if (live) livePreviewRes(state.selectedWallpaper.previewRes) else state.selectedWallpaper.previewRes
    val dark = isSystemInDarkTheme()

    WallManContentTheme(poster) {
        if (state.showPermissionRequest) {
            PermissionRequestDialog(
                onDismiss = { state.onEvent(WallpaperDetailsScreenEvent.DismissPermissionRequest) },
                onConfirm = { state.onEvent(WallpaperDetailsScreenEvent.GoToInstallAppsPermissionsPage) }
            )
        }
        if (state.showPerformanceWarning) {
            PerformanceWarningDialog(
                onDismiss = { state.onEvent(WallpaperDetailsScreenEvent.DismissPerformanceWarning) },
                onConfirm = { state.onEvent(WallpaperDetailsScreenEvent.ProceedPerformanceWarning) }
            )
        }
        val heroDescription = rememberString(state.selectedWallpaper.previewName)
        // The live wallpaper behind the selected picture (the static variant of a live wallpaper
        // shares its preview), and its recording if there is one.
        val context = LocalContext.current
        val motion = remember(state.wallpaper, state.selectedWallpaper, dark) {
            state.wallpaper.dynamicWallpapers
                .firstOrNull { it.canBe(state.selectedWallpaper) }
                ?.takeIf { state.wallpaper.supportsDynamicWallpapers() }
                ?.let { MotionClips.get(context, it.previewRes, dark) }
        }

        Box(
            modifier
                .fillMaxSize()
                .background(MaterialTheme.colorScheme.surface)
        ) {
            if (windowSize.widthSizeClass == WindowWidthSizeClass.Compact) {
                Column(
                    Modifier
                        .fillMaxSize()
                        .verticalScroll(scrollState),
                    verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.extraLarge)
                ) {
                    Box(
                        Modifier
                            .statusBarsPadding()
                            .padding(horizontal = MaterialTheme.spacing.medium)
                            .padding(top = MaterialTheme.spacing.small)
                    ) {
                        PreviewImage(
                            resource = poster,
                            contentDescription = heroDescription,
                            motion = motion,
                            live = live,
                            modifier = Modifier
                                .fillMaxWidth()
                                .aspectRatio(0.8f)
                        )
                        BackButton(onBack, Modifier.padding(MaterialTheme.spacing.large))
                    }
                    DescriptionAndActions(
                        state,
                        Modifier.padding(horizontal = MaterialTheme.spacing.extraLarge - MaterialTheme.spacing.extraSmall)
                    )
                    Spacer(Modifier.navigationBarsPadding().height(140.dp))
                }
                ActionsToolbar(state, Modifier.align(Alignment.BottomCenter))
            } else {
                Row(Modifier.fillMaxSize()) {
                    Box(
                        Modifier
                            .weight(1f)
                            .fillMaxHeight()
                            .statusBarsPadding()
                            .navigationBarsPadding()
                            .padding(MaterialTheme.spacing.large)
                    ) {
                        PreviewImage(
                            resource = poster,
                            contentDescription = heroDescription,
                            motion = motion,
                            live = live,
                            modifier = Modifier.fillMaxSize()
                        )
                        BackButton(onBack, Modifier.padding(MaterialTheme.spacing.large))
                    }
                    Box(
                        Modifier
                            .weight(1f)
                            .fillMaxHeight()
                    ) {
                        Column(
                            Modifier
                                .fillMaxSize()
                                .verticalScroll(scrollState)
                                .statusBarsPadding()
                                .padding(MaterialTheme.spacing.extraLarge),
                            verticalArrangement = Arrangement.Center
                        ) {
                            DescriptionAndActions(state)
                            Spacer(Modifier.navigationBarsPadding().height(140.dp))
                        }
                        ActionsToolbar(state, Modifier.align(Alignment.BottomCenter))
                    }
                }
            }
        }
    }
}

private val DynamicWallpaper.DynamicWallpaperCacheState.icon: ImageVector
    get() = when (this) {
        DynamicWallpaper.DynamicWallpaperCacheState.NotCached -> Icons.Default.Download
        DynamicWallpaper.DynamicWallpaperCacheState.Downloading -> Icons.Default.Close
        DynamicWallpaper.DynamicWallpaperCacheState.Cached -> Icons.Default.InstallMobile
        DynamicWallpaper.DynamicWallpaperCacheState.Installed -> Icons.Default.Delete
    }

/**
 * Floating toolbar (M3 Expressive) with the pack control (Download / Cancel / Install / Remove)
 * and the primary Apply action. Download progress is shown above it as a wavy linear indicator.
 */
@OptIn(ExperimentalMaterial3ExpressiveApi::class)
@Composable
private fun ActionsToolbar(
    state: WallpaperDetailsViewModel.WallpaperDetailsScreenState,
    modifier: Modifier = Modifier,
) {
    val motion = MaterialTheme.motionScheme
    val downloading = state.cacheState == DynamicWallpaper.DynamicWallpaperCacheState.Downloading
    val packControlEnabled =
        state.selectedWallpaperType == WallpaperI.SelectedWallpaperType.Dynamic &&
                remember(state.wallpaper) { state.wallpaper.supportsDynamicWallpapers() }
    Column(
        modifier
            .navigationBarsPadding()
            .padding(bottom = FloatingToolbarDefaults.ScreenOffset)
            .padding(horizontal = MaterialTheme.spacing.large),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.small)
    ) {
        AnimatedVisibility(
            visible = downloading,
            enter = expandVertically(motion.defaultSpatialSpec(), expandFrom = Alignment.Bottom),
            exit = shrinkVertically(motion.fastSpatialSpec(), shrinkTowards = Alignment.Bottom),
        ) {
            DownloadProgress(progress = state.downloadProgress)
        }
        HorizontalFloatingToolbar(
            expanded = true,
            colors = FloatingToolbarDefaults.standardFloatingToolbarColors(),
            modifier = Modifier.widthIn(max = 480.dp)
        ) {
            TextButton(
                onClick = { state.onEvent(WallpaperDetailsScreenEvent.ClickOnDownload) },
                enabled = packControlEnabled,
                shapes = ButtonDefaults.shapes(),
                modifier = Modifier
                    .height(48.dp)
                    .testTag("PackControl")
            ) {
                AnimatedContent(
                    targetState = state.cacheState,
                    transitionSpec = { swapTransition(motion) },
                    label = "Pack control"
                ) { cacheState ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(cacheState.icon, contentDescription = null, Modifier.size(20.dp))
                        Spacer(Modifier.width(ButtonDefaults.IconSpacing))
                        Text(rememberString(cacheState.label), style = MaterialTheme.typography.labelLargeEmphasized)
                    }
                }
            }
            Spacer(Modifier.width(MaterialTheme.spacing.small))
            Button(
                onClick = { state.onEvent(WallpaperDetailsScreenEvent.ClickOnActionButton) },
                enabled = state.actionType.available,
                shapes = ButtonDefaults.shapes(),
                modifier = Modifier
                    .height(56.dp)
                    .testTag("Apply"),
                contentPadding = ButtonDefaults.MediumContentPadding
            ) {
                AnimatedContent(
                    targetState = state.actionType,
                    transitionSpec = { swapTransition(motion) },
                    contentKey = { it.label },
                    label = "Apply"
                ) { actionType ->
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        if (actionType is WallpaperI.ActionType.Installing) {
                            LoadingIndicator(
                                Modifier.size(24.dp),
                                color = MaterialTheme.colorScheme.onPrimary
                            )
                        } else {
                            Icon(state.selectedWallpaperType.icon, contentDescription = null)
                        }
                        Spacer(Modifier.width(ButtonDefaults.IconSpacing))
                        Text(
                            rememberString(actionType.label),
                            style = MaterialTheme.typography.titleMediumEmphasized
                        )
                    }
                }
            }
        }
    }
}

/**
 * Odometer-style roll used when a button's label changes (e.g. Download → Cancel → Install): the
 * new label pushes the old one out vertically inside the button's clip. Spatial only, no fade.
 */
private fun AnimatedContentTransitionScope<*>.swapTransition(motion: MotionScheme): ContentTransform =
    slideInVertically(motion.defaultSpatialSpec()) { it }
        .togetherWith(slideOutVertically(motion.defaultSpatialSpec()) { -it })
        .using(SizeTransform(clip = true))

@OptIn(ExperimentalMaterial3ExpressiveApi::class)
@Composable
private fun DownloadProgress(progress: Float, modifier: Modifier = Modifier) {
    val percent = progress.coerceIn(0f, 100f).roundToInt()
    Surface(
        shape = MaterialTheme.shapes.extraLarge,
        color = MaterialTheme.colorScheme.surfaceContainerHigh,
        modifier = modifier.widthIn(max = 480.dp)
    ) {
        Row(
            Modifier.padding(horizontal = 20.dp, vertical = 14.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(MaterialTheme.spacing.large)
        ) {
            LinearWavyProgressIndicator(
                progress = { (progress / 100f).coerceIn(0f, 1f) },
                modifier = Modifier
                    .weight(1f)
                    .testTag("DownloadProgress")
            )
            Text(
                rememberString(Strings.downloadingPercent, percent),
                style = MaterialTheme.typography.labelLargeEmphasized,
                color = MaterialTheme.colorScheme.onSurface,
                modifier = Modifier.semantics { liveRegion = LiveRegionMode.Polite }
            )
        }
    }
}

@LightDarkPreview
@Composable
private fun WallpaperDetailsPreview() {
    WallManPreviewTheme {
        WallpaperDetailsScreen(
            WallpaperDetailsViewModel.WallpaperDetailsScreenState(
                walls[42],
                actionType = WallpaperI.ActionType.Install(true),
                cacheState = DynamicWallpaper.DynamicWallpaperCacheState.Downloading,
                downloadProgress = 50f,
                selectedWallpaper = walls[42].dynamicWallpapers[0],
                selectedWallpaperType = WallpaperI.SelectedWallpaperType.Dynamic,
                wallpaperVariants = walls[42].staticWallpapers,
                onEvent = { }),
            onBack = {}
        )
    }
}

@Composable
fun PermissionRequestDialog(
    onDismiss: () -> Unit,
    onConfirm: () -> Unit,
    modifier: Modifier = Modifier
) {
    AlertDialog(onDismissRequest = onDismiss, confirmButton = {
        Button(onClick = onConfirm, shapes = ButtonDefaults.shapes()) {
            Text(rememberString(Strings.ok))
        }
    }, icon = {
        Icon(Icons.Default.InstallMobile, contentDescription = null)
    }, title = {
        Text(rememberString(Strings.permissionNeeded))
    }, text = {
        Text(rememberString(Strings.permissionNeededDescription))
    }, modifier = modifier)
}

@Composable
fun PerformanceWarningDialog(
    onDismiss: () -> Unit,
    onConfirm: () -> Unit,
    modifier: Modifier = Modifier
) {
    AlertDialog(onDismissRequest = onDismiss, confirmButton = {
        Button(onClick = onConfirm, shapes = ButtonDefaults.shapes()) {
            Text(rememberString(Strings.download))
        }
    }, dismissButton = {
        OutlinedButton(onClick = onDismiss, shapes = ButtonDefaults.shapes()) {
            Text(rememberString(Strings.cancel))
        }
    }, icon = {
        Icon(Icons.Default.Warning, contentDescription = null)
    }, title = {
        Text(rememberString(Strings.performanceWarning))
    }, text = {
        Text(rememberString(Strings.performanceWarningDescription))
    }, modifier = modifier)
}
