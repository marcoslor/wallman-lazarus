package com.colorata.wallman.core.impl

import android.content.Context
import com.colorata.wallman.core.data.Result
import com.colorata.wallman.core.data.module.DownloadHandler
import com.colorata.wallman.core.data.module.Logger
import io.ktor.client.HttpClient
import io.ktor.client.request.prepareGet
import io.ktor.client.statement.bodyAsChannel
import io.ktor.http.contentLength
import io.ktor.http.isSuccess
import io.ktor.utils.io.ByteReadChannel
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.yield
import java.io.File
import java.io.IOException

class DownloadHandlerImpl(
    @Suppress("UNUSED_PARAMETER") context: Context,
    @Suppress("UNUSED_PARAMETER") scope: CoroutineScope,
    @Suppress("UNUSED_PARAMETER") logger: Logger
) : DownloadHandler {
    private val client by lazy { HttpClient() }

    override suspend fun downloadFile(
        url: String,
        path: String,
        update: (Float) -> Unit
    ): Result<Unit> =
        try {
            client.downloadLarge(url, path, update)
            Result.Success(Unit)
        } catch (e: CancellationException) {
            File(path).delete()
            File("$path.part").delete()
            throw e
        } catch (e: Throwable) {
            File(path).delete()
            File("$path.part").delete()
            Result.Error(e)
        }
}

private suspend fun HttpClient.downloadLarge(
    url: String,
    path: String,
    update: (Float) -> Unit = {}
) {
    val target = File(path)
    val part = File("$path.part")
    target.parentFile?.mkdirs()
    target.delete()
    part.delete()
    prepareGet(url).execute { response ->
        if (!response.status.isSuccess()) throw IOException("HTTP ${response.status.value}")
        val total = response.contentLength()?.takeIf { it > 0 }
        val channel: ByteReadChannel = response.bodyAsChannel()
        val buffer = ByteArray(64 * 1024)
        var written = 0L
        var lastPermille = -1
        // A single buffered stream: no reopen per chunk, no appendBytes.
        part.outputStream().buffered(1 shl 16).use { out ->
            while (true) {
                val read = channel.readAvailable(buffer, 0, buffer.size)
                if (read == -1) break
                if (read == 0) {
                    yield()
                    continue
                }
                out.write(buffer, 0, read)
                written += read
                if (total != null) {
                    val permille = (written * 1000 / total).toInt()
                    if (permille != lastPermille) {
                        lastPermille = permille
                        update(written.toFloat() / total)
                    }
                }
            }
        }
        if (total != null && written != total) throw IOException("short read")
    }
    if (!part.renameTo(target)) throw IOException("rename failed")
}
