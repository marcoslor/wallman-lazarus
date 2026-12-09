package com.colorata.wallman.core.data

object Strings {
    val invalidUrl: Polyglot = simplifiedLocaleOf("Invalid Link", "Неправильная ссылка")
    val required: Polyglot = simplifiedLocaleOf("*required", "*обязательно")
    val configureWidget = simplifiedLocaleOf("Configure widget shape", "Настройте форму виджета")
    val actualVersion = simplifiedLocaleOf(AppConfiguration.VERSION_NAME)
    val scallop = simplifiedLocaleOf("Scallop", "Узор")
    val clever = simplifiedLocaleOf("Clever", "Клевер")
    val square = simplifiedLocaleOf("Square", "Квадрат")
    val circle = simplifiedLocaleOf("Circle", "Круг")
    val flower = simplifiedLocaleOf("Flower", "Цветок")


    val dynamic = simplifiedLocaleOf("Dynamic", "Динамические")
    val dynamicUnavailable =
        simplifiedLocaleOf("Dynamic (Not available)", "Динамические (Недоступно)")
    val static = simplifiedLocaleOf("Static", "Статические")
    val live = simplifiedLocaleOf("Live", "Живые")
    val all = simplifiedLocaleOf("All", "Все")
    val filterWallpapers = simplifiedLocaleOf("Filter wallpapers", "Фильтр обоев")
    val holdToPlay = simplifiedLocaleOf("Touch and hold to play", "Нажмите и удерживайте для воспроизведения")
    val main = simplifiedLocaleOf("Main", "Главная")
    val explore = simplifiedLocaleOf("Explore", "Познавайте")
    val features = simplifiedLocaleOf("Features", "Функции")
    val more = simplifiedLocaleOf("More", "Больше")
    val exploreNew = simplifiedLocaleOf("Explore new", "Познавайте больше")
    val featured = simplifiedLocaleOf("Featured", "Избранное")
    val allWallpapers = simplifiedLocaleOf("All wallpapers", "Все обои")
    val shuffle = simplifiedLocaleOf("Shuffle", "Случайные")
    val back = simplifiedLocaleOf("Back", "Назад")
    val apply = simplifiedLocaleOf("Apply", "Применить")
    val downloadingPercent = simplifiedLocaleOf("Downloading %s%%", "Загрузка %s%%")
    val wallpaperType = simplifiedLocaleOf("Wallpaper type", "Тип обоев")
    val variants = simplifiedLocaleOf("Variants", "Варианты")
    val wallpaperPalette = simplifiedLocaleOf("Wallpaper palette", "Палитра обоев")
    val colorsFromFeatured = simplifiedLocaleOf(
        "Colours come from the featured wallpaper",
        "Цвета взяты из избранных обоев"
    )
    val wallpaperCount = simplifiedLocaleOf("%s wallpapers", "Обоев: %s")
    val selected = simplifiedLocaleOf("Selected", "Выбрано")
    val goToMaps = simplifiedLocaleOf("Go to maps", "Найти на карте")
    val ok = simplifiedLocaleOf("Ok", "Ок")
    val confirm = simplifiedLocaleOf("Confirm", "Подтвердить")
    val size = simplifiedLocaleOf("Size: %s MB", "Размер: %s MB")
    val categories = simplifiedLocaleOf("Categories", "Категории")
    val adaptWallpaperToTheme =
        simplifiedLocaleOf("Adapt wallpaper to theme", "Адаптировать обои под тему")

    val new = simplifiedLocaleOf("NEW")
    val retro = simplifiedLocaleOf("RETRO")

    val mapsAppNotInstalled =
        simplifiedLocaleOf("Maps app is not installed", "Приложение для карт не установлено")
    val wallpaperNotFound = simplifiedLocaleOf("Wallpaper not found", "Обои не найдены")
    val browserNotInstalled =
        simplifiedLocaleOf("Browser is not installed", "Браузер не установлен")
    val permissionNeeded = simplifiedLocaleOf("Permission needed", "Нужно разрешение")
    val locationPermission =
        simplifiedLocaleOf("Location permission", "Доступ к геолокации")
    val appSettingsNotAvailable =
        simplifiedLocaleOf("Couldn't open app settings", "Не удалось открыть настройки приложения")
    val permissionNeededDescription =
        simplifiedLocaleOf(
            "WallMan Lazarus needs \"Install unknown apps\" permission because wallpaper " +
                    "packs are packaged into apps",
            "WallMan Lazarus нужно разрешение \"Устанавливать неизвестные приложения\", " +
                    "потому что паки обоев являются приложениями"
        )

    val performanceWarning = simplifiedLocaleOf(
        "Download anyway?",
        "Все равно скачать?"
    )
    val performanceWarningDescription = simplifiedLocaleOf(
        "These wallpapers can be demanding on performance. On low-performance devices, they can slow down and consume more power.",
        "Эти обои могут быть требовательны к производительности. На малопроизводительных устройствах они могут тормозить и потреблять больше энергии"
    )

    val remove = simplifiedLocaleOf("Remove", "Удалить")
    val install = simplifiedLocaleOf("Install", "Установить")
    val cancel = simplifiedLocaleOf("Cancel", "Отмена")
    val download = simplifiedLocaleOf("Download", "Скачать")
    val downloadManager = simplifiedLocaleOf("Download Manager", "Менеджер загрузки")
    val errors = simplifiedLocaleOf("Errors", "Ошибки")
    val clearCache = simplifiedLocaleOf("Clear cache", "Очистить кеш")
    val mirrors = simplifiedLocaleOf("Mirrors", "Зеркала")
    val mirror = simplifiedLocaleOf("Mirror", "Зеркало")
    val githubMirror = simplifiedLocaleOf("Github Mirror", "Зеркало Github")
    val githackMirror = simplifiedLocaleOf("Githack Mirror", "Зеркало Githack")

    val aboutWallMan = simplifiedLocaleOf("About WallMan Lazarus", "О WallMan Lazarus")
    val versionOfWallMan = simplifiedLocaleOf("Version of WallMan Lazarus", "Версия WallMan Lazarus")
    val developer = simplifiedLocaleOf("Developer", "Разработчик")
    val colorata = simplifiedLocaleOf("Colorata", "Colorata")
    val appName = simplifiedLocaleOf("WallMan Lazarus", "WallMan Lazarus")
    val basedOnWallMan = simplifiedLocaleOf(
        "A revival of WallMan, the original app by Colorata",
        "Возрождение WallMan — оригинального приложения от Colorata"
    )
    val originalApp = simplifiedLocaleOf("Original WallMan", "Оригинальный WallMan")
    val maintainer = simplifiedLocaleOf("Lazarus fork", "Форк Lazarus")
    val tapToOpen = simplifiedLocaleOf("Tap to open", "Нажмите, чтобы открыть")
    val github = simplifiedLocaleOf("GitHub", "GitHub")
    val reportBug = simplifiedLocaleOf("Report bug", "Сообщить об ошибке")
    val copyLogs = simplifiedLocaleOf("Copy logs", "Скопировать журнал сообщений")
    val logs = simplifiedLocaleOf("Logs", "Журнал сообщений")
    val tapToCopy = simplifiedLocaleOf("Tap to copy", "Нажмите, чтобы скопировать")
    val requiresAccountInGithub =
        simplifiedLocaleOf("Requires a GitHub account", "Требуется аккаунт GitHub")

    val animations = simplifiedLocaleOf("Animations", "Анимации")
    val animationsDescription = simplifiedLocaleOf("Customize app animations", "Настройте анимации приложения")
    val slide = simplifiedLocaleOf("Slide", "Скольжение")
    val scale = simplifiedLocaleOf("Scale", "Масштаб")
    val fade = simplifiedLocaleOf("Fade", "Угасание")

    val memoryOptimization = simplifiedLocaleOf("Memory Optimization", "Оптимизация памяти")

    val appMotion = simplifiedLocaleOf("App Motion", "Анимации приложения")
    val makeMotionYourOwn =
        simplifiedLocaleOf("Make motion your own", "Настройте анимацию под себя")
    val keepYourMemoryFree = simplifiedLocaleOf(
        "Keep your memory free of unnecessary files", "Держите память телефона в чистоте"
    )
    val youCanAddOtherMirrorIfCurrentDoesNotWork = simplifiedLocaleOf(
        "You can add other mirror if current doesn't work",
        "Вы можете добавить новое зеркало, если текущее не работает"
    )
    val contactInfoDevelopersMore = simplifiedLocaleOf(
        "Contact info, developers, more", "Контактная информация, разработчики и так далее"
    )

    val full = simplifiedLocaleOf("Full", "Полные")
    val fullAnimationExperience =
        simplifiedLocaleOf("Full animation experience", "Полный опыт анимации")
    val simplified = simplifiedLocaleOf("Simplified", "Упрощенные")
    val someAnimationsWereSimplified =
        simplifiedLocaleOf("Some animations were simplified", "Некоторые анимации упрощены")

    object ApplyStates {
        val notApplied = simplifiedLocaleOf("Apply", "Установить")
        val sure = simplifiedLocaleOf("Sure?", "Уверены?")
        val applying = simplifiedLocaleOf("Applying...", "Установка...")
        val applied = simplifiedLocaleOf("Applied", "Установлено")
        val error = simplifiedLocaleOf("Error", "Ошибка")
    }
}