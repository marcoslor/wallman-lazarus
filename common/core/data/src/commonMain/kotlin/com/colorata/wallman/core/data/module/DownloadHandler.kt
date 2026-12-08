package com.colorata.wallman.core.data.module

import com.colorata.wallman.core.data.Result

interface DownloadHandler {
    suspend fun downloadFile(url: String, path: String, update: (Float) -> Unit = { }): Result<Unit>

    object NoopDownloadHandler : DownloadHandler {
        override suspend fun downloadFile(
            url: String,
            path: String,
            update: (Float) -> Unit
        ): Result<Unit> {
            return Result.Error(Throwable("DownloadHandler not provided"))
        }
    }
}
