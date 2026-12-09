package com.colorata.wallman.wallpapers.ui.components

import android.content.Context
import android.provider.Settings
import android.view.TextureView
import androidx.annotation.OptIn
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.animate
import androidx.compose.animation.core.tween
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.waitForUpOrCancellation
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.requiredSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.lifecycle.compose.currentStateAsState
import androidx.media3.common.MediaItem
import androidx.media3.common.Player
import androidx.media3.common.util.UnstableApi
import androidx.media3.database.StandaloneDatabaseProvider
import androidx.media3.datasource.DefaultDataSource
import androidx.media3.datasource.DefaultHttpDataSource
import androidx.media3.datasource.cache.CacheDataSource
import androidx.media3.datasource.cache.LeastRecentlyUsedCacheEvictor
import androidx.media3.datasource.cache.SimpleCache
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import kotlinx.coroutines.withTimeoutOrNull
import org.json.JSONObject
import java.io.File
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.roundToInt

/**
 * A screen recording of a live wallpaper running on a phone, hosted next to the packs. [stillMs]
 * is the frame that best matches the wallpaper's still image, so the two can hand over to each
 * other without a visible jump.
 */
@Immutable
data class MotionClip(val url: String, val stillMs: Long, val durationMs: Long)

/** Clips listed in the bundled `previews/motion.json`, keyed by the live wallpaper's preview. */
internal object MotionClips {
    @Volatile
    private var clips: Map<String, MotionClip>? = null

    fun get(context: Context, previewRes: String): MotionClip? = all(context)[previewRes]

    private fun all(context: Context): Map<String, MotionClip> = clips ?: synchronized(this) {
        clips ?: runCatching {
            val json = JSONObject(context.assets.open("previews/motion.json").bufferedReader().use { it.readText() })
            val base = json.getString("base")
            val entries = json.getJSONObject("clips")
            entries.keys().asSequence().associateWith { key ->
                val clip = entries.getJSONObject(key)
                MotionClip(
                    url = base + clip.optString("file", "$key.mp4"),
                    stillMs = clip.getLong("still"),
                    durationMs = clip.getLong("duration")
                )
            }
        }.getOrDefault(emptyMap()).also { clips = it }
    }
}

/** Clips are streamed once and kept on disk (LRU), so revisiting a wallpaper plays at once. */
@OptIn(UnstableApi::class)
private object MotionCache {
    @Volatile
    private var cache: SimpleCache? = null

    fun dataSourceFactory(context: Context): CacheDataSource.Factory {
        val app = context.applicationContext
        val cache = cache ?: synchronized(this) {
            cache ?: SimpleCache(
                File(app.cacheDir, "motion-previews"),
                LeastRecentlyUsedCacheEvictor(256L * 1024 * 1024),
                StandaloneDatabaseProvider(app)
            ).also { cache = it }
        }
        val upstream = DefaultDataSource.Factory(
            app,
            DefaultHttpDataSource.Factory().setAllowCrossProtocolRedirects(true)
        )
        return CacheDataSource.Factory()
            .setCache(cache)
            .setUpstreamDataSourceFactory(upstream)
            .setFlags(CacheDataSource.FLAG_IGNORE_CACHE_ON_ERROR)
    }
}

/** Emphasized easing: the scrub leaves quickly and lands softly on the still frame. */
private val ScrubEasing = CubicBezierEasing(0.2f, 0f, 0f, 1f)

/** Playback ramps up from a crawl, like a Live Photo waking up. */
private val WakeEasing = CubicBezierEasing(0.3f, 0f, 0.8f, 0.15f)

/**
 * The wallpaper's motion, drawn under its still image ([still], a composable filling the same
 * box). Behaves like a Live Photo:
 *
 * - [live] (Dynamic selected): the still fades out on the frame it matches and the clip wakes up
 *   from slow motion to full speed, then loops.
 * - Not live (Static selected): the clip rewinds or advances, whichever is shorter, to the
 *   still frame on an eased scrub, then the still settles back over it.
 * - Touching and holding the poster while Static plays the motion until the finger lifts.
 *
 * The clip is center-cropped to [aspectRatio] (the still's), matching ContentScale.Crop. Nothing
 * autoplays when the system's animations are off or the screen isn't resumed.
 */
@OptIn(UnstableApi::class)
@Composable
internal fun MotionPreview(
    clip: MotionClip,
    live: Boolean,
    aspectRatio: Float,
    modifier: Modifier = Modifier,
    still: @Composable (alpha: () -> Float) -> Unit,
) {
    val context = LocalContext.current
    val animationsOn = remember {
        Settings.Global.getFloat(context.contentResolver, Settings.Global.ANIMATOR_DURATION_SCALE, 1f) > 0f
    }
    val lifecycleState by LocalLifecycleOwner.current.lifecycle.currentStateAsState()
    val resumed = lifecycleState.isAtLeast(Lifecycle.State.RESUMED)

    val player = remember(clip.url) {
        ExoPlayer.Builder(context)
            .setMediaSourceFactory(DefaultMediaSourceFactory(MotionCache.dataSourceFactory(context)))
            .build()
            .apply {
                volume = 0f
                repeatMode = Player.REPEAT_MODE_ONE
                setMediaItem(MediaItem.fromUri(clip.url))
                seekTo(clip.stillMs)
                prepare()
            }
    }
    var frameReady by remember(player) { mutableStateOf(false) }
    DisposableEffect(player) {
        val listener = object : Player.Listener {
            override fun onRenderedFirstFrame() {
                frameReady = true
            }
        }
        player.addListener(listener)
        onDispose {
            player.removeListener(listener)
            player.release()
        }
    }

    var holding by remember { mutableStateOf(false) }
    val stillAlpha = remember(player) { Animatable(1f) }
    val wantsMotion = (live || holding) && resumed && animationsOn

    LaunchedEffect(player, wantsMotion, frameReady) {
        if (!frameReady) return@LaunchedEffect
        if (wantsMotion) {
            player.isScrubbingModeEnabled = false
            // The clip is parked on the still frame: reveal it, then let it wake up.
            player.setPlaybackSpeed(0.1f)
            player.play()
            stillAlpha.animateTo(0f, tween(160))
            animate(0.1f, 1f, animationSpec = tween(900, easing = WakeEasing)) { speed, _ ->
                player.setPlaybackSpeed(speed)
            }
        } else {
            player.pause()
            val duration = max(player.duration.takeIf { it > 0 } ?: clip.durationMs, 1L)
            val from = player.currentPosition
            // Shortest way round the loop: rewind or advance. The clips loop seamlessly, so
            // crossing the seam doesn't show.
            var delta = (clip.stillMs - from) % duration
            if (delta > duration / 2) delta -= duration
            if (delta < -duration / 2) delta += duration
            if (abs(delta) > 40 && stillAlpha.value < 1f) {
                player.isScrubbingModeEnabled = true
                val scrubMs = (abs(delta) / 5).toInt().coerceIn(260, 900)
                animate(0f, 1f, animationSpec = tween(scrubMs, easing = ScrubEasing)) { f, _ ->
                    player.seekTo(Math.floorMod(from + (delta * f).roundToInt(), duration))
                }
                player.isScrubbingModeEnabled = false
            }
            player.seekTo(clip.stillMs)
            stillAlpha.animateTo(1f, tween(240))
        }
    }

    val viewConfiguration = androidx.compose.ui.platform.LocalViewConfiguration.current
    BoxWithConstraints(
        modifier
            .clipToBounds()
            .pointerInput(live) {
                if (live) return@pointerInput
                // Touch and hold plays; a drag (the poster's 3D tilt) consumes the pointer and
                // cancels it.
                awaitEachGesture {
                    awaitFirstDown(requireUnconsumed = false)
                    val released = withTimeoutOrNull(viewConfiguration.longPressTimeoutMillis) {
                        waitForUpOrCancellation()
                        true
                    }
                    if (released == null) {
                        holding = true
                        waitForUpOrCancellation()
                        holding = false
                    }
                }
            }
    ) {
        // Cover the box with the clip at the still's aspect ratio (ContentScale.Crop).
        val boxRatio = constraints.maxWidth.toFloat() / constraints.maxHeight.coerceAtLeast(1)
        val density = LocalDensity.current
        val width: Float
        val height: Float
        if (aspectRatio > boxRatio) {
            height = constraints.maxHeight.toFloat(); width = height * aspectRatio
        } else {
            width = constraints.maxWidth.toFloat(); height = width / aspectRatio
        }
        Box(Modifier.requiredSize(with(density) { width.toDp() }, with(density) { height.toDp() })) {
            AndroidView(
                factory = { TextureView(it).also { view -> player.setVideoTextureView(view) } },
                update = { player.setVideoTextureView(it) },
                modifier = Modifier
                    .requiredSize(with(density) { width.toDp() }, with(density) { height.toDp() })
                    .graphicsLayer { alpha = if (frameReady) 1f else 0f }
            )
        }
        still { stillAlpha.value }
    }
}
