package com.colorata.wallman.settings.mirror.ui

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.material.icons.Icons
import androidx.compose.material3.ListItemDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.RadioButton
import androidx.compose.material3.SegmentedListItem
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.role
import androidx.compose.ui.semantics.semantics
import com.colorata.wallman.core.data.Destinations
import com.colorata.wallman.core.data.MaterialNavGraphBuilder
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.animation
import com.colorata.wallman.core.data.continuousComposable
import com.colorata.wallman.core.data.module.CoreModule
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.data.viewModel
import com.colorata.wallman.core.ui.animation.animateVisibility
import com.colorata.wallman.core.ui.components.ListIcon
import com.colorata.wallman.core.ui.components.SettingsScaffold
import com.colorata.wallman.core.ui.components.settingsItemWidth
import com.colorata.wallman.core.ui.list.animatedAtLaunch
import com.colorata.wallman.core.ui.list.rememberVisibilityList
import com.colorata.wallman.core.ui.theme.emphasizedEnterExit
import com.colorata.wallman.settings.mirror.api.MirrorDestination
import com.colorata.wallman.settings.mirror.viewmodel.MirrorViewModel
import com.colorata.wallman.ui.icons.Public

context(module: CoreModule)
fun MaterialNavGraphBuilder.mirrorScreen() {
    continuousComposable(Destinations.MirrorDestination()) {
        MirrorScreen(module)
    }
}

@Composable
fun MirrorScreen(module: CoreModule, modifier: Modifier = Modifier) {
    val viewModel = viewModel { module.MirrorViewModel() }
    val state by viewModel.state.collectAsState()
    MirrorScreen(state, onBack = { module.navigationController.pop() }, modifier)
}

/** Mirror picker: a single-choice segmented list; the selected row uses the selected container. */
@Composable
fun MirrorScreen(
    state: MirrorViewModel.MirrorScreenState,
    onBack: () -> Unit,
    modifier: Modifier = Modifier
) {
    val animatedMirrors = rememberVisibilityList { state.mirrors }.animatedAtLaunch()
    val transition = MaterialTheme.animation.emphasizedEnterExit()
    SettingsScaffold(
        title = rememberString(Strings.mirrors),
        subtitle = rememberString(Strings.youCanAddOtherMirrorIfCurrentDoesNotWork),
        onBack = onBack,
        modifier = modifier.semantics { }
    ) {
        itemsIndexed(animatedMirrors) { index, mirror ->
            val selected = state.selectedMirror == mirror
            SegmentedListItem(
                selected = selected,
                onClick = { state.onEvent(MirrorViewModel.MirrorScreenEvent.SelectMirror(mirror)) },
                shapes = ListItemDefaults.segmentedShapes(index, animatedMirrors.size),
                colors = ListItemDefaults.segmentedColors(containerColor = MaterialTheme.colorScheme.surfaceContainer),
                leadingContent = { ListIcon(Icons.Default.Public) },
                trailingContent = { RadioButton(selected = selected, onClick = null) },
                supportingContent = { Text(mirror.url, style = MaterialTheme.typography.bodySmall) },
                modifier = Modifier
                    .settingsItemWidth()
                    .fillMaxWidth()
                    .selectableGroup()
                    .semantics { role = Role.RadioButton }
                    .animateVisibility(animatedMirrors.visible[index], transition)
            ) {
                Text(rememberString(mirror.name), style = MaterialTheme.typography.titleMedium)
            }
        }
    }
}
