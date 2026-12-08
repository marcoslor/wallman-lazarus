package com.colorata.wallman.settings.about.ui

import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.material3.MaterialTheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.colorata.wallman.core.data.Destinations
import com.colorata.wallman.core.data.MaterialNavGraphBuilder
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.animation
import com.colorata.wallman.core.data.flatComposable
import com.colorata.wallman.core.data.module.CoreModule
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.data.viewModel
import com.colorata.wallman.core.ui.animation.animateVisibility
import com.colorata.wallman.core.ui.components.ListItem
import com.colorata.wallman.core.ui.components.SegmentedListRow
import com.colorata.wallman.core.ui.components.SettingsScaffold
import com.colorata.wallman.core.ui.components.settingsItemWidth
import com.colorata.wallman.core.ui.list.animatedAtLaunch
import com.colorata.wallman.core.ui.list.rememberVisibilityList
import com.colorata.wallman.core.ui.theme.emphasizedEnterExit
import com.colorata.wallman.settings.about.viewmodel.SettingsViewModel
import com.colorata.wallman.settings.overview.api.SettingsOverviewDestination

context(module: CoreModule)
fun MaterialNavGraphBuilder.settingsScreen() {
    flatComposable(Destinations.SettingsOverviewDestination(), hasContinuousChildren = true) {
        SettingsScreen(module)
    }
}

@Composable
fun SettingsScreen(module: CoreModule, modifier: Modifier = Modifier) {
    val viewModel = viewModel { module.SettingsViewModel() }
    val state by viewModel.state.collectAsStateWithLifecycle()
    SettingsScreen(state, modifier)
}

@Composable
private fun SettingsScreen(
    state: SettingsViewModel.SettingsScreenState,
    modifier: Modifier = Modifier
) {
    val animatedItems = rememberVisibilityList { state.settingsItems }.animatedAtLaunch()
    val transition = MaterialTheme.animation.emphasizedEnterExit()
    SettingsScaffold(
        title = rememberString(Strings.more),
        modifier = modifier.testTag("More")
    ) {
        itemsIndexed(animatedItems) { index, item ->
            SegmentedListRow(
                remember(item) { ListItem(item.name, item.description, item.icon) },
                index = index,
                count = animatedItems.size,
                onClick = { state.onEvent(SettingsViewModel.SettingsScreenEvent.GoToSettings(item)) },
                modifier = Modifier
                    .settingsItemWidth()
                    .fillMaxWidth()
                    .animateVisibility(animatedItems.visible[index], transition)
            )
        }
    }
}
