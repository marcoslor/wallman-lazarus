package com.colorata.wallman.widget.ui

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.foundation.BorderStroke
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.asPaddingValues
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.itemsIndexed
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.selection.selectableGroup
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Check
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBarDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.scale
import androidx.compose.ui.input.nestedscroll.nestedScroll
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.colorata.wallman.core.data.Destinations
import com.colorata.wallman.core.data.MaterialNavGraphBuilder
import com.colorata.wallman.core.data.Strings
import com.colorata.wallman.core.data.flatComposable
import com.colorata.wallman.core.data.rememberString
import com.colorata.wallman.core.data.viewModel
import com.colorata.wallman.core.ui.components.WallManTopAppBar
import com.colorata.wallman.widget.api.ShapeConfiguration
import com.colorata.wallman.widget.api.ShapePickerDestination
import com.colorata.wallman.widget.api.WidgetModule
import com.colorata.wallman.widget.viewmodel.ShapePickerViewModel

context(module: WidgetModule)
fun MaterialNavGraphBuilder.shapePickerScreen() {
    flatComposable(Destinations.ShapePickerDestination()) {
        ShapePickerScreen(module)
    }
}

@Composable
fun ShapePickerScreen(module: WidgetModule, modifier: Modifier = Modifier) {
    val viewModel = viewModel { module.ShapePickerViewModel() }
    val state by viewModel.state.collectAsState()
    ShapePickerScreen(state, modifier)
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun ShapePickerScreen(state: ShapePickerViewModel.ScreenState, modifier: Modifier = Modifier) {
    val scrollBehavior = TopAppBarDefaults.exitUntilCollapsedScrollBehavior()
    Scaffold(
        modifier = modifier
            .fillMaxSize()
            .nestedScroll(scrollBehavior.nestedScrollConnection),
        topBar = {
            WallManTopAppBar(
                title = rememberString(Strings.configureWidget),
                scrollBehavior = scrollBehavior
            )
        },
        contentWindowInsets = WindowInsets(0)
    ) { padding ->
        val navBarsBottom = WindowInsets.navigationBars.asPaddingValues().calculateBottomPadding()
        LazyVerticalGrid(
            columns = GridCells.Adaptive(152.dp),
            contentPadding = PaddingValues(
                start = 16.dp,
                end = 16.dp,
                top = padding.calculateTopPadding() + 8.dp,
                bottom = navBarsBottom + 24.dp
            ),
            verticalArrangement = Arrangement.spacedBy(12.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            modifier = Modifier
                .fillMaxSize()
                .selectableGroup()
        ) {
            itemsIndexed(state.shapes, key = { _, shape -> shape.resId }) { _, shape ->
                ShapeOption(
                    shape = shape,
                    selected = shape == state.selectedShape,
                    onClick = { state.onEvent(ShapePickerViewModel.ScreenEvent.ClickOnShape(shape)) }
                )
            }
        }
    }
}

/**
 * One widget shape: a tonal tile whose corners round further and whose fill switches to
 * primaryContainer when selected (Expressive shape morph + spring motion), with a check badge.
 */
@Composable
private fun ShapeOption(
    shape: ShapeConfiguration,
    selected: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val motion = MaterialTheme.motionScheme
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val corner by animateDpAsState(
        if (selected) 48.dp else 24.dp,
        motion.defaultSpatialSpec(),
        label = "corner"
    )
    val scale by animateFloatAsState(
        if (pressed) 0.94f else 1f,
        motion.fastSpatialSpec(),
        label = "scale"
    )
    // Colour changes take effects springs (no overshoot); geometry takes spatial springs.
    val container by animateColorAsState(
        if (selected) MaterialTheme.colorScheme.primaryContainer
        else MaterialTheme.colorScheme.surfaceContainerHigh,
        motion.defaultEffectsSpec(),
        label = "container"
    )
    val glyph by animateColorAsState(
        if (selected) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.outlineVariant,
        motion.defaultEffectsSpec(),
        label = "glyph"
    )
    val name = rememberString(shape.name)
    Surface(
        shape = RoundedCornerShape(corner),
        color = container,
        contentColor = if (selected) MaterialTheme.colorScheme.onPrimaryContainer
        else MaterialTheme.colorScheme.onSurface,
        modifier = modifier
            .fillMaxWidth()
            .scale(scale)
            .selectable(
                selected = selected,
                interactionSource = interaction,
                indication = androidx.compose.material3.ripple(),
                role = Role.RadioButton,
                onClick = onClick
            )
    ) {
        Column(
            Modifier.padding(16.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Box(Modifier.fillMaxWidth().aspectRatio(1f), contentAlignment = Alignment.Center) {
                Icon(
                    painter = painterResource(id = shape.resId),
                    contentDescription = null,
                    modifier = Modifier.fillMaxSize().padding(6.dp),
                    tint = glyph
                )
                if (selected) {
                    Surface(
                        shape = CircleShape,
                        color = MaterialTheme.colorScheme.primary,
                        contentColor = MaterialTheme.colorScheme.onPrimary,
                        border = BorderStroke(4.dp, MaterialTheme.colorScheme.primaryContainer),
                        modifier = Modifier.align(Alignment.BottomEnd)
                    ) {
                        Icon(
                            Icons.Default.Check,
                            contentDescription = null,
                            modifier = Modifier.padding(10.dp).size(20.dp)
                        )
                    }
                }
            }
            Text(
                text = name,
                style = if (selected) MaterialTheme.typography.titleSmallEmphasized
                else MaterialTheme.typography.titleSmall,
                textAlign = TextAlign.Center
            )
        }
    }
}
