import org.gradle.api.Plugin
import org.gradle.api.Project

/**
 * Convention for the `common/` and `shared` feature modules: Kotlin Multiplatform with a single
 * Android target, built with AGP's Android-KMP library plugin and the Kotlin Compose compiler.
 */
class ConfigurationPlugin : Plugin<Project> {
    override fun apply(project: Project) {
        with(project.pluginManager) {
            apply("org.jetbrains.kotlin.multiplatform")
            apply("com.android.kotlin.multiplatform.library")
            apply("org.jetbrains.kotlin.plugin.compose")
        }
        project.setupMultiplatform()
        project.setupKotlin()
        project.setupComposeCompiler()
    }
}
