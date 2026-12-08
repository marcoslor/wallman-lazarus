plugins {
    id("serialization")
    alias(libs.plugins.configuration)
}

configuration {
    external {
        +libs.kotlin.coroutines
        +libs.kotlin.immutable
        +libs.compose.navigation
        +libs.kotlin.serialization
        +libs.compose.runtime
        +libs.compose.material.icons
        // MaterialNavGraphBuilder exposes the theme's MotionScheme, so material3 is API here.
        +libs.compose.material3
    }
    namespace = "core.data"
}