package com.colorata.wallman.core.data

import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asAndroidBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.painter.Painter
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext

@Composable
actual fun painterDrawable(resource: Resource.Drawable): Painter {
    val id = remember(resource) { mapResourceToId(resource) }
    return painterResource(id)
}

private fun mapResourceToId(resource: Resource.Drawable): Int =
    // TODO: Add actual mapping (unused placeholder; androidx.core no longer ships ic_call_answer)
    when (resource) {
        Resource.Drawable.CLEVER -> android.R.drawable.sym_def_app_icon
        Resource.Drawable.CIRCLE -> android.R.drawable.sym_def_app_icon
        Resource.Drawable.LOGO -> android.R.drawable.sym_def_app_icon
        Resource.Drawable.SCALLOP -> android.R.drawable.sym_def_app_icon
        Resource.Drawable.SQUARE -> android.R.drawable.sym_def_app_icon
    }

/** Where a preview lives in the APK's assets. */
enum class PreviewSize(val folder: String) { Small("previews/thumb"), Full("previews/full") }

/**
 * Decodes a bundled wallpaper preview. [sampleSize] > 1 decodes a smaller copy (for widgets);
 * [hardware] keeps the pixels in graphics memory (only for images that are just drawn).
 */
fun Context.decodePreviewAsset(
    assetName: String,
    size: PreviewSize = PreviewSize.Small,
    sampleSize: Int = 1,
    hardware: Boolean = false,
): Bitmap {
    val options = BitmapFactory.Options().apply {
        inSampleSize = sampleSize
        inPreferredConfig = if (hardware) Bitmap.Config.HARDWARE else Bitmap.Config.ARGB_8888
    }
    return assets.open("${size.folder}/$assetName.webp").use { BitmapFactory.decodeStream(it, null, options) }
        ?: error("Preview '$assetName' could not be decoded")
}

private class BitmapLru(maxBytes: Int) : LruCache<String, ImageBitmap>(maxBytes) {
    override fun sizeOf(key: String, value: ImageBitmap) = value.asAndroidBitmap().allocationByteCount
}

private class AndroidBitmapAssetStore(private val context: Context) : BitmapAssetStore {
    // Small previews: up to ~1/8 of the heap (a phone holds the whole catalogue). Full previews
    // live in graphics memory and only a handful are on screen at once.
    private val small = BitmapLru((Runtime.getRuntime().maxMemory() / 8).toInt())
    private val full = BitmapLru(96 * 1024 * 1024)

    override fun get(assetName: String): ImageBitmap =
        small.get(assetName) ?: context.decodePreviewAsset(assetName).asImageBitmap()
            .also { it.prepareToDraw(); small.put(assetName, it) }

    override fun peekFull(assetName: String): ImageBitmap? = full.get(assetName)

    override suspend fun getFull(assetName: String): ImageBitmap = full.get(assetName)
        ?: withContext(Dispatchers.IO) {
            runCatching { context.decodePreviewAsset(assetName, PreviewSize.Full, hardware = true) }
                .map { it.asImageBitmap().also { bitmap -> full.put(assetName, bitmap) } }
                .getOrElse { get(assetName) }
        }
}

@Composable
fun ProvideBitmapAssetStore(content: @Composable () -> Unit) {
    val context = LocalContext.current.applicationContext
    val store = remember { AndroidBitmapAssetStore(context) }
    CompositionLocalProvider(LocalBitmapAssetStore provides store) {
        content()
    }
}


@Composable
actual fun bitmapAsset(assetName: String): ImageBitmap {
    val store = LocalBitmapAssetStore.current
    return remember(assetName) { store.get(assetName) }
}

@Composable
actual fun fullBitmapAsset(assetName: String): ImageBitmap {
    val store = LocalBitmapAssetStore.current
    // Keyed on the name so a variant switch shows the new picture on the very next frame.
    val bitmap = remember(assetName) { mutableStateOf(store.peekFull(assetName) ?: store.get(assetName)) }
    LaunchedEffect(assetName) { bitmap.value = store.getFull(assetName) }
    return bitmap.value
}
