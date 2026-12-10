package com.colorata.wallman.wallpapers.ui.components

import android.content.Context
import android.graphics.BitmapFactory
import androidx.compose.foundation.Image
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.produceState
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import android.provider.Settings
import android.view.TextureView
import androidx.annotation.OptIn
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.animate
import androidx.compose.animation.core.tween
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.isSystemInDarkTheme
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
 * A recording of a live wallpaper running on a phone, hosted next to the packs: its start
 * animation (up to [introMs], played once) followed by a seamless loop (up to [durationMs]).
 * [stillMs], inside the loop, is the frame that best matches the wallpaper's still image, so the
 * two can hand over to each other without a visible jump. [opening] is the bundled asset of the
 * clip's first frame, shown until playback starts on it.
 */
@Immutable
data class MotionClip(
    val url: String,
    val introMs: Long,
    val stillMs: Long,
    val durationMs: Long,
    val opening: String? = null,
) {
    val loopMs get() = durationMs - introMs
}

/**
 * Clips listed in the bundled `previews/motion.json`, keyed by the live wallpaper's preview. Live
 * wallpapers that follow the system's dark theme also have a night recording, and a night shot of
 * its resting frame bundled as `<previewRes>_night`, which the dark theme shows instead.
 */
internal object MotionClips {
    private class Recordings(val day: MotionClip, val night: MotionClip?)

    @Volatile
    private var clips: Map<String, Recordings>? = null

    fun get(context: Context, previewRes: String, dark: Boolean): MotionClip? =
        all(context)[previewRes]?.let { if (dark) it.night ?: it.day else it.day }

    fun hasNight(context: Context, previewRes: String): Boolean = all(context)[previewRes]?.night != null

    private fun all(context: Context): Map<String, Recordings> = clips ?: synchronized(this) {
        clips ?: runCatching {
            val json = JSONObject(context.assets.open("previews/motion.json").bufferedReader().use { it.readText() })
            val base = json.getString("base")
            val entries = json.getJSONObject("clips")
            // "v" is the clip's content hash: a re-recorded clip keeps its file name but gets a
            // new URL, so the disk cache (keyed by URL) never serves the old recording.
            fun JSONObject.clip(key: String) = MotionClip(
                url = base + optString("file", "$key.mp4") +
                    optString("v").takeIf { it.isNotEmpty() }?.let { "?v=$it" }.orEmpty(),
                introMs = optLong("intro", 0),
                stillMs = getLong("still"),
                durationMs = getLong("duration"),
                opening = optString("opening").takeIf { it.isNotEmpty() }?.let { "previews/opening/$it" }
            )
            entries.keys().asSequence().associateWith { key ->
                val clip = entries.getJSONObject(key)
                Recordings(clip.clip(key), clip.optJSONObject("night")?.clip(key))
            }
        }.getOrDefault(emptyMap()).also { clips = it }
    }
}

/**
 * The picture to show for the live wallpaper behind [previewRes]: its night shot under the dark
 * theme when it has one, so the picture matches the clip [MotionClips] plays.
 */
@Composable
internal fun livePreviewRes(previewRes: String): String {
    val context = LocalContext.current
    val dark = isSystemInDarkTheme()
    return remember(previewRes, dark) {
        if (dark && MotionClips.hasNight(context, previewRes)) "${previewRes}_night" else previewRes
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

/** Position in the whole clip (start animation + loop), whichever cut is playing. */
private fun Player.clipPosition(clip: MotionClip): Long =
    if (mediaItemCount > 1 && currentMediaItemIndex == 0) currentPosition
    else clip.introMs + currentPosition

/** Seeks to a position in the whole clip. */
private fun Player.seekToClip(clip: MotionClip, positionMs: Long) {
    if (mediaItemCount > 1 && positionMs < clip.introMs) seekTo(0, positionMs)
    else seekTo(mediaItemCount - 1, positionMs - clip.introMs)
}

/** Emphasized easing: the scrub leaves quickly and lands softly on the still frame. */
private val ScrubEasing = CubicBezierEasing(0.2f, 0f, 0f, 1f)

/** Playback ramps up from a crawl, like a Live Photo waking up. */
private val WakeEasing = CubicBezierEasing(0.3f, 0f, 0.8f, 0.15f)

/**
 * The wallpaper's motion, drawn under its still image ([still], a composable filling the same
 * box). Behaves like a Live Photo:
 *
 * - Opening on [live] (Dynamic selected): the poster is the clip's first frame ([MotionClip.opening])
 *   until the clip takes over on that same frame, so the wallpaper's start animation begins
 *   without a jump; then it loops.
 * - Becoming [live]: the still fades out on the frame it matches and the clip wakes up from slow
 *   motion to full speed, then loops.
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
                // The start animation once, then the loop on repeat: two cuts of the same file.
                // Both cuts meet on a keyframe, so the hand-over is gapless.
                val intro = MediaItem.Builder().setUri(clip.url).setClippingConfiguration(
                    MediaItem.ClippingConfiguration.Builder().setEndPositionMs(clip.introMs).build()
                ).build()
                val loop = MediaItem.Builder().setUri(clip.url).setClippingConfiguration(
                    MediaItem.ClippingConfiguration.Builder().setStartPositionMs(clip.introMs).build()
                ).build()
                setMediaItems(if (clip.introMs > 0) listOf(intro, loop) else listOf(loop))
                if (!live) seekToClip(clip, clip.stillMs)
                prepare()
            }
    }
    var frameReady by remember(player) { mutableStateOf(false) }
    DisposableEffect(player) {
        val listener = object : Player.Listener {
            override fun onRenderedFirstFrame() {
                frameReady = true
            }

            override fun onMediaItemTransition(mediaItem: MediaItem?, reason: Int) {
                player.repeatMode =
                    if (player.currentMediaItemIndex == player.mediaItemCount - 1) Player.REPEAT_MODE_ONE
                    else Player.REPEAT_MODE_OFF
            }
        }
        player.addListener(listener)
        onDispose {
            player.removeListener(listener)
            player.release()
        }
    }

    // Opening on Dynamic: show the clip's first frame, not the still, until the clip draws it.
    val opensOnIntro = remember(player) { live && animationsOn && clip.introMs > 0 && clip.opening != null }
    val opening by produceState<ImageBitmap?>(null, clip.opening) {
        val asset = clip.opening ?: return@produceState
        value = withContext(Dispatchers.IO) {
            runCatching { context.assets.open(asset).use { BitmapFactory.decodeStream(it) }?.asImageBitmap() }
                .getOrNull()
        }
    }

    var holding by remember { mutableStateOf(false) }
    val stillAlpha = remember(player) { Animatable(if (opensOnIntro) 0f else 1f) }
    val wantsMotion = (live || holding) && resumed && animationsOn

    LaunchedEffect(player, wantsMotion, frameReady) {
        if (!frameReady) return@LaunchedEffect
        if (wantsMotion) {
            player.isScrubbingModeEnabled = false
            if (player.clipPosition(clip) < clip.introMs) {
                // Opening on Dynamic: the wallpaper's own start animation, at its own pace. With
                // an opening frame the still is already hidden, and the clip starts on that frame.
                player.setPlaybackSpeed(1f)
                player.play()
                stillAlpha.animateTo(0f, tween(240))
            } else {
                // Parked on the still frame: reveal it, then let it wake up.
                player.setPlaybackSpeed(0.1f)
                player.play()
                stillAlpha.animateTo(0f, tween(160))
                animate(0.1f, 1f, animationSpec = tween(900, easing = WakeEasing)) { speed, _ ->
                    player.setPlaybackSpeed(speed)
                }
            }
        } else {
            player.pause()
            val loop = max(clip.loopMs, 1L)
            val from = player.clipPosition(clip)
            // From the start animation, advance into the loop. Inside the loop, take the
            // shortest way round: rewind or advance. The loop is seamless, so crossing its seam
            // doesn't show.
            var delta = clip.stillMs - from
            if (from >= clip.introMs) {
                delta %= loop
                if (delta > loop / 2) delta -= loop
                if (delta < -loop / 2) delta += loop
            }
            if (abs(delta) > 40 && stillAlpha.value < 1f) {
                player.isScrubbingModeEnabled = true
                val scrubMs = (abs(delta) / 5).toInt().coerceIn(260, 900)
                animate(0f, 1f, animationSpec = tween(scrubMs, easing = ScrubEasing)) { f, _ ->
                    val target = from + (delta * f).roundToInt()
                    player.seekToClip(
                        clip,
                        if (target < clip.introMs) target
                        else clip.introMs + Math.floorMod(target - clip.introMs, loop)
                    )
                }
                player.isScrubbingModeEnabled = false
            }
            player.seekToClip(clip, clip.stillMs)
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
        val openingFrame = opening
        if (opensOnIntro && !frameReady && openingFrame != null) {
            Image(
                bitmap = openingFrame,
                contentDescription = null,
                modifier = Modifier.fillMaxSize(),
                contentScale = ContentScale.Crop
            )
        }
        still { stillAlpha.value }
    }
}
