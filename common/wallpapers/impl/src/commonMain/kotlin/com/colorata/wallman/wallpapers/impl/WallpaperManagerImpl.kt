package com.colorata.wallman.wallpapers.impl

import com.colorata.wallman.core.data.AppConfiguration
import com.colorata.wallman.core.data.Result
import com.colorata.wallman.core.data.mapLoading
import com.colorata.wallman.core.data.module.ApplicationSettings
import com.colorata.wallman.core.data.module.AppsProvider
import com.colorata.wallman.core.data.module.DownloadHandler
import com.colorata.wallman.core.data.module.SystemProvider
import com.colorata.wallman.core.data.mutate
import com.colorata.wallman.core.data.runResulting
import com.colorata.wallman.wallpapers.StaticWallpaper
import com.colorata.wallman.wallpapers.WallpaperManager
import com.colorata.wallman.wallpapers.WallpaperPacks
import com.colorata.wallman.wallpapers.WallpaperProvider
import com.colorata.wallman.wallpapers.fullUrl
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.channelFlow
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.security.MessageDigest
import java.util.concurrent.ConcurrentHashMap

class WallpaperManagerImpl(
    private val systemProvider: SystemProvider,
    private val appsProvider: AppsProvider,
    private val downloadHandler: DownloadHandler,
    applicationSettings: ApplicationSettings,
    private val wallpaperProvider: WallpaperProvider,
    private val scope: CoroutineScope
) : WallpaperManager {
    private val settings = applicationSettings.settings()
    private val wallpaperPacks by lazy { WallpaperPacks.entries }

    // Static wallpapers keep the external cache; pack APKs live in internal storage that is
    // exposed read-only through the FileProvider cache-path "apk/" (see provider_paths.xml).
    private val cacheStorage by lazy { systemProvider.externalCacheDirectoryPath }
    private val apkStorage by lazy { systemProvider.cacheDirectoryPath + "/apk" }

    private val _installedWallpaperPacks by lazy {
        appsProvider.installedApps().map { apps ->
            apps.filter { packageName -> wallpaperPacks.any { it.packageName == packageName } }
                .map { packageName -> wallpaperPacks.first { it.packageName == packageName } }
        }.stateIn(scope, SharingStarted.Eagerly, initialValue = listOf())
    }

    private val downloadJobs = ConcurrentHashMap<WallpaperPacks, Job>()
    private val _downloadingWallpaperPacks =
        ConcurrentHashMap<WallpaperPacks, MutableStateFlow<Result<Unit>>>()

    private val _cachedWallpaperPacks by lazy {
        MutableStateFlow(getCachedWallpapers())
    }

    override fun installedWallpaperPacks(): StateFlow<List<WallpaperPacks>> {
        return _installedWallpaperPacks
    }

    override fun cachedWallpaperPacks(): StateFlow<List<WallpaperPacks>> {
        return _cachedWallpaperPacks
    }

    override suspend fun installWallpaperPack(pack: WallpaperPacks): Result<Unit> =
        withContext(Dispatchers.IO) {
            val file = File("$apkStorage/${pack.url}")
            when {
                !pack.includesDynamic -> Result.Error(Throwable("Pack has no live wallpapers"))
                !file.isFile -> Result.Error(Throwable("Pack not downloaded"))
                !verifyApk(file, pack) -> {
                    file.delete()
                    _cachedWallpaperPacks.update { it.mutate { remove(pack) } }
                    Result.Error(Throwable("Integrity check failed"))
                }

                else -> appsProvider.installApp(path = file.path)
            }
        }

    override suspend fun deleteWallpaperPack(pack: WallpaperPacks): Result<Unit> {
        return appsProvider.deleteApp(packageName = pack.packageName)
    }

    override fun downloadWallpaperPack(pack: WallpaperPacks): Flow<Result<Unit>> {
        if (!pack.includesDynamic) {
            return flowOf(Result.Error(Throwable("Pack has no live wallpapers")))
        }
        _downloadingWallpaperPacks[pack]?.let { return it }
        val state = MutableStateFlow<Result<Unit>>(Result.Loading(0f))
        _downloadingWallpaperPacks[pack] = state
        val path = "$apkStorage/${pack.url}"
        downloadJobs[pack] = scope.launch(Dispatchers.IO) {
            val result = downloadHandler.downloadFile(AppConfiguration.APK_BASE_URL + pack.url, path) {
                state.value = Result.Loading(it * 0.95f)
            }
            state.value = when {
                result is Result.Error -> result
                verifyApk(File(path), pack) -> Result.Success(Unit)
                else -> {
                    File(path).delete()
                    Result.Error(Throwable("Integrity check failed"))
                }
            }
            if (state.value is Result.Success) {
                _cachedWallpaperPacks.update { (it - pack) + pack }
            } else {
                _cachedWallpaperPacks.update { it.mutate { remove(pack) } }
            }
        }.also { job ->
            job.invokeOnCompletion {
                _downloadingWallpaperPacks.remove(pack)
                downloadJobs.remove(pack)
            }
        }
        return state
    }

    override fun resultForDownloadWallpaperPack(pack: WallpaperPacks): Flow<Result<Unit>>? {
        return _downloadingWallpaperPacks[pack]
    }

    override fun deleteWallpaperPackCache(pack: WallpaperPacks): Result<Unit> {
        return runResulting {
            File("$apkStorage/${pack.url}").delete()
            _cachedWallpaperPacks.update { it.mutate { remove(pack) } }
        }
    }

    override fun stopDownloadingWallpaperPack(pack: WallpaperPacks) {
        // downloadFile deletes the target and its .part file on cancellation.
        downloadJobs.remove(pack)?.cancel()
        _downloadingWallpaperPacks.remove(pack)
    }

    override fun installStaticWallpaper(wallpaper: StaticWallpaper): Flow<Result<Unit>> {
        val subPath = wallpaper.fullUrl()
        return channelFlow {
            send(Result.Loading(0f))
            val localPath = "$cacheStorage/$subPath"
            val downloadResult = downloadHandler.downloadFile(
                settings.value.mirror + subPath,
                localPath
            ) {
                launch {
                    send(Result.Loading(it / 3f))
                }
            }
            if (downloadResult is Result.Error) {
                send(downloadResult)
                return@channelFlow
            }
            wallpaperProvider.installStaticWallpaper(localPath).collect { result ->
                send(when (result) {
                    is Result.Loading -> result.mapLoading { 0.5f + result.progress / 2f }
                    else -> result
                })
            }
        }
    }

    override fun currentlyInstalledDynamicWallpaper(): Flow<WallpaperProvider.LiveWallpaper?> {
        return wallpaperProvider.currentLiveWallpaper()
    }

    /**
     * Size and SHA-256 check. Startup uses [getCachedWallpapers], which is size-only so that a
     * cold start does not hash hundreds of megabytes; the digest runs at download and at install.
     */
    private fun verifyApk(file: File, pack: WallpaperPacks): Boolean {
        return file.isFile &&
                file.length() == pack.checksum &&
                pack.sha256.isNotEmpty() &&
                sha256Hex(file).equals(pack.sha256, ignoreCase = true)
    }

    private fun sha256Hex(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        file.inputStream().buffered(64 * 1024).use { input ->
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val read = input.read(buffer)
                if (read == -1) break
                digest.update(buffer, 0, read)
            }
        }
        // Locale-independent lowercase hex; String.format would follow the device locale.
        val hash = digest.digest()
        return buildString(hash.size * 2) {
            hash.forEach { byte ->
                val value = byte.toInt() and 0xff
                append(HEX_DIGITS[value shr 4])
                append(HEX_DIGITS[value and 0x0f])
            }
        }
    }

    private companion object {
        const val HEX_DIGITS = "0123456789abcdef"
    }

    private fun getCachedWallpapers(): List<WallpaperPacks> {
        return File(apkStorage).listFiles()?.mapNotNull { file ->
            wallpaperPacks.firstOrNull { pack ->
                pack.includesDynamic && pack.url == file.name && file.length() == pack.checksum
            }
        } ?: listOf()
    }
}
