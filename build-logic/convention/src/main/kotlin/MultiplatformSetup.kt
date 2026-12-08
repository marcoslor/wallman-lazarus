import com.android.build.api.dsl.KotlinMultiplatformAndroidLibraryTarget
import org.gradle.api.Project
import org.jetbrains.kotlin.compose.compiler.gradle.ComposeCompilerGradlePluginExtension
import org.jetbrains.kotlin.gradle.dsl.JvmTarget
import org.jetbrains.kotlin.gradle.dsl.KotlinMultiplatformExtension
import org.jetbrains.kotlin.gradle.tasks.KotlinCompilationTask

internal fun Project.setupMultiplatform() {
    val config = projectConfiguration
    extensions.configure(KotlinMultiplatformExtension::class.java) {
        targets.withType(KotlinMultiplatformAndroidLibraryTarget::class.java).configureEach {
            compileSdk = config.compileSdk
            minSdk = config.minSdk
            // Drawables, fonts and xml live in src/androidMain/res; wallpaper previews in
            // src/androidMain/assets.
            androidResources {
                enable = true
            }
            compilerOptions {
                jvmTarget.set(JvmTarget.JVM_17)
            }
        }
    }
}

internal fun Project.androidTarget(block: KotlinMultiplatformAndroidLibraryTarget.() -> Unit) {
    extensions.configure(KotlinMultiplatformExtension::class.java) {
        targets.withType(KotlinMultiplatformAndroidLibraryTarget::class.java).configureEach(block)
    }
}

fun Project.setupKotlin() {
    tasks.withType(KotlinCompilationTask::class.java).configureEach {
        compilerOptions {
            freeCompilerArgs.addAll(
                // Screens receive their feature module as a context parameter.
                "-Xcontext-parameters",
                "-Xexpect-actual-classes",
            )
        }
    }
}

fun Project.setupComposeCompiler() {
    extensions.configure(ComposeCompilerGradlePluginExtension::class.java) {
        reportsDestination.set(layout.buildDirectory.dir("compose_compiler"))
    }
}
