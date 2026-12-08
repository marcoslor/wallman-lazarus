import com.android.build.api.dsl.ApplicationExtension
import com.android.build.api.variant.ApplicationAndroidComponentsExtension
import org.gradle.api.JavaVersion
import org.gradle.api.Plugin
import org.gradle.api.Project
import org.gradle.kotlin.dsl.configure

class ApplicationPlugin : Plugin<Project> {
    override fun apply(project: Project) {
        with(project.pluginManager) {
            apply("com.android.application")
            apply("org.jetbrains.kotlin.android")
            apply("androidx.baselineprofile")
        }
        project.configureApp {
            val config = project.projectConfiguration
            // Keep the Kotlin/Java namespace and app module R class stable: the manifest
            // uses relative component names that resolve against it.
            namespace = "com.colorata.wallman"
            compileSdk = config.compileSdk
            packaging {
                resources {
                    excludes += "/META-INF/{AL2.0,LGPL2.1}"
                }
            }
            signingConfigs {
                create("release") {
                    // Signing material never lives in the repository. Provide it either through
                    // the environment (KEYSTORE_PATH, KEYSTORE_ALIAS, KEYSTORE_PASS, KEY_PASS)
                    // or through a keystore.env file: ./gradlew ... -PwallmanKeystoreEnv=/path/to/keystore.env
                    val signing = project.signingEnvironment()
                    if (signing != null) {
                        storeFile = project.file(signing.getValue("KEYSTORE_PATH"))
                        storePassword = signing.getValue("KEYSTORE_PASS")
                        keyAlias = signing.getValue("KEYSTORE_ALIAS")
                        keyPassword = signing.getValue("KEY_PASS")
                    }
                }
            }
            defaultConfig {
                applicationId = config.id
                minSdk = config.minSdk
                compileSdk = config.compileSdk
                targetSdk = config.targetSdk
                versionCode = config.versionCode
                versionName = config.versionName

                testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
                vectorDrawables {
                    useSupportLibrary = true
                }
            }
            buildTypes {
                getByName("release") {
                    isMinifyEnabled = true
                    isShrinkResources = true
                    // Without keystore material the release APK is built unsigned instead of
                    // failing at configuration time.
                    signingConfig = signingConfigs.getByName("release").takeIf { it.storeFile != null }
                    proguardFiles(
                        getDefaultProguardFile("proguard-android.txt"),
                        "proguard-rules.pro"
                    )
                }
                getByName("nonMinifiedRelease") {
                    proguardFiles(
                        getDefaultProguardFile("proguard-android.txt"),
                        "proguard-rules.pro"
                    )
                }
            }
            buildFeatures {
                compose = true
                buildConfig = false
            }
            composeOptions {
                kotlinCompilerExtensionVersion =
                    project.libs.findVersion("compose_compiler").get().displayName
            }
            compileOptions {
                sourceCompatibility = JavaVersion.VERSION_17
                targetCompatibility = JavaVersion.VERSION_17
            }
        }
    }
}

private const val KEYSTORE_ENV_ARGUMENT = "wallmanKeystoreEnv"
private val signingVariables = listOf("KEYSTORE_PATH", "KEYSTORE_ALIAS", "KEYSTORE_PASS", "KEY_PASS")

/**
 * Resolves release signing material from, in order: a keystore.env file passed through
 * `-PwallmanKeystoreEnv=<path>`, and the process environment. Returns null when no keystore
 * path is configured, which builds an unsigned release APK.
 */
private fun Project.signingEnvironment(): Map<String, String>? {
    val envFile = (findProperty(KEYSTORE_ENV_ARGUMENT) as String?)
        ?: System.getenv("WALLMAN_KEYSTORE_ENV")
    if (envFile != null) {
        val file = file(envFile)
        check(file.isFile) { "$KEYSTORE_ENV_ARGUMENT points to a missing file" }
        val values = file.readLines().parseKeystoreEnv()
        check(values["KEYSTORE_PATH"] != null) { "$KEYSTORE_ENV_ARGUMENT has no KEYSTORE_PATH" }
        return complete(values)
    }
    val values = signingVariables.mapNotNull { name -> System.getenv(name)?.let { name to it } }.toMap()
    if (values["KEYSTORE_PATH"] == null) return null
    return complete(values)
}

private fun complete(values: Map<String, String>): Map<String, String> {
    val missing = signingVariables.filter { values[it].isNullOrEmpty() }
    check(missing.isEmpty()) { "Signing is missing ${missing.joinToString(", ")}" }
    return values
}

private fun List<String>.parseKeystoreEnv(): Map<String, String> =
    mapNotNull { rawLine ->
        val line = rawLine.trim().removePrefix("export ").trim()
        if (line.isEmpty() || line.startsWith("#")) return@mapNotNull null
        val separator = line.indexOf('=')
        if (separator <= 0) return@mapNotNull null
        val name = line.substring(0, separator).trim()
        val value = line.substring(separator + 1).trim().unquote()
        name to value
    }.toMap()

private fun String.unquote(): String {
    val quoted = length >= 2 && ((startsWith("\"") && endsWith("\"")) || (startsWith("'") && endsWith("'")))
    return if (quoted) substring(1, length - 1) else this
}

private fun Project.configureApp(block: ApplicationExtension.() -> Unit) {
    project.configure<ApplicationAndroidComponentsExtension> {
        finalizeDsl {
            it.block()
        }
    }
}
