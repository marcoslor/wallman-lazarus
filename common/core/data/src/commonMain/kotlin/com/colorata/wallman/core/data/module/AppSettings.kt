package com.colorata.wallman.core.data.module

import com.colorata.wallman.core.data.AnimationType
import kotlinx.collections.immutable.ImmutableList
import kotlinx.collections.immutable.persistentListOf
import kotlinx.serialization.Serializable

@Serializable
data class AppSettings(
    val mirror: String = "https://raw.githubusercontent.com/marcoslor/WallManAssets/main/",
    val mirrors: ImmutableList<String> =
        persistentListOf("https://raw.githubusercontent.com/marcoslor/WallManAssets/main/"),
    val animationType: AnimationType = AnimationType.Slide
)
