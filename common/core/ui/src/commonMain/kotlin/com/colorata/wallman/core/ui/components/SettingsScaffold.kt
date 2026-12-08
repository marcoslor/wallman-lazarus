package com.colorata.wallman.core.ui.components

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListScope
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ListItemDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.max
import com.colorata.wallman.core.ui.theme.LocalPaddings
import com.colorata.wallman.core.ui.theme.screenPadding
import com.colorata.wallman.core.ui.theme.spacing

/**
 * Common layout for list-style screens (More, About, Mirrors, Memory, Animation): a large
 * flexible top app bar that collapses on scroll, and a width-capped lazy column whose rows sit
 * 2dp apart, as Expressive segmented lists do.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SettingsScaffold(
    title: String,
    modifier: Modifier = Modifier,
    subtitle: String? = null,
    onBack: (() -> Unit)? = null,
    itemSpacing: androidx.compose.ui.unit.Dp = ListItemDefaults.SegmentedGap,
    content: LazyListScope.() -> Unit,
) {
    val scrollBehavior = TopAppBarDefaults.exitUntilCollapsedScrollBehavior()
    val bottom = max(
        LocalPaddings.current.calculateBottomPadding(),
        WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding()
    )
    val horizontal = MaterialTheme.spacing.screenPadding
    Scaffold(
        modifier = modifier
            .fillMaxSize()
            .nestedScroll(scrollBehavior.nestedScrollConnection),
        topBar = {
            WallManTopAppBar(
                title = title,
                subtitle = subtitle,
                scrollBehavior = scrollBehavior,
                onBack = onBack
            )
        },
        contentWindowInsets = WindowInsets(0)
    ) { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(itemSpacing),
            contentPadding = PaddingValues(
                top = padding.calculateTopPadding() + MaterialTheme.spacing.small,
                bottom = bottom + MaterialTheme.spacing.large,
                start = horizontal,
                end = horizontal
            ),
            content = content
        )
    }
}

/** Constrains list content on wide windows so rows stay readable. */
val SettingsContentMaxWidth = 640.dp

fun Modifier.settingsItemWidth() = widthIn(max = SettingsContentMaxWidth)
