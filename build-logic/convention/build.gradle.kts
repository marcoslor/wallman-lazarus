import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    `kotlin-dsl`
}

group = "com.colorata.wallman.buildlogic"

java {
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17
}

kotlin {
    compilerOptions {
        jvmTarget.set(JvmTarget.JVM_17)
    }
}

dependencies {
    compileOnly(libs.gradle.plugin.android)
    compileOnly(libs.gradle.plugin.kotlin)
    compileOnly(libs.gradle.plugin.compose.compiler)
}

gradlePlugin {
    plugins {
        register("configuration") {
            id = "configuration"
            implementationClass = "ConfigurationPlugin"
        }
        register("serialization") {
            id = "serialization"
            implementationClass = "SerializationPlugin"
        }
        register("app") {
            id = "app"
            implementationClass = "ApplicationPlugin"
        }
    }
}
