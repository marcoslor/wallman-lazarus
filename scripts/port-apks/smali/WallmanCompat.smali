.class public final Lwallman/compat/WallmanCompat;
.super Ljava/lang/Object;
.source "WallmanCompat.smali"

# Added by wallman port-apks (PORTING_SPEC.md §A4). Same-arity static replacements
# for platform calls whose behaviour changed for targetSdk >= 31/34, or hidden APIs.

.method private constructor <init>()V
    .registers 1
    invoke-direct {p0}, Ljava/lang/Object;-><init>()V
    return-void
.end method

# ---- Context.registerReceiver (Android 14: RECEIVER_EXPORTED=0x2, RECEIVER_NOT_EXPORTED=0x4)

.method public static registerReceiverNotExported(Landroid/content/Context;Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;)Landroid/content/Intent;
    .registers 4
    const/4 v0, 0x4
    invoke-virtual {p0, p1, p2, v0}, Landroid/content/Context;->registerReceiver(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;I)Landroid/content/Intent;
    move-result-object v0
    return-object v0
.end method

.method public static registerReceiverExported(Landroid/content/Context;Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;)Landroid/content/Intent;
    .registers 4
    const/4 v0, 0x2
    invoke-virtual {p0, p1, p2, v0}, Landroid/content/Context;->registerReceiver(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;I)Landroid/content/Intent;
    move-result-object v0
    return-object v0
.end method

.method public static registerReceiverNotExported(Landroid/content/Context;Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;Ljava/lang/String;Landroid/os/Handler;)Landroid/content/Intent;
    .registers 11
    move-object v0, p0
    move-object v1, p1
    move-object v2, p2
    move-object v3, p3
    move-object v4, p4
    const/4 v5, 0x4
    invoke-virtual/range {v0 .. v5}, Landroid/content/Context;->registerReceiver(Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;Ljava/lang/String;Landroid/os/Handler;I)Landroid/content/Intent;
    move-result-object v0
    return-object v0
.end method

# ---- PendingIntent: OR in FLAG_IMMUTABLE (0x04000000) unless FLAG_MUTABLE (0x02000000)
# ---- or FLAG_IMMUTABLE is already present.

.method public static pendingFlags(I)I
    .registers 3
    const/high16 v0, 0x6000000
    and-int/2addr v0, p0
    if-nez v0, :done
    const/high16 v0, 0x4000000
    or-int/2addr p0, v0
    :done
    return p0
.end method

.method public static getActivity(Landroid/content/Context;ILandroid/content/Intent;I)Landroid/app/PendingIntent;
    .registers 5
    invoke-static {p3}, Lwallman/compat/WallmanCompat;->pendingFlags(I)I
    move-result p3
    invoke-static {p0, p1, p2, p3}, Landroid/app/PendingIntent;->getActivity(Landroid/content/Context;ILandroid/content/Intent;I)Landroid/app/PendingIntent;
    move-result-object v0
    return-object v0
.end method

.method public static getBroadcast(Landroid/content/Context;ILandroid/content/Intent;I)Landroid/app/PendingIntent;
    .registers 5
    invoke-static {p3}, Lwallman/compat/WallmanCompat;->pendingFlags(I)I
    move-result p3
    invoke-static {p0, p1, p2, p3}, Landroid/app/PendingIntent;->getBroadcast(Landroid/content/Context;ILandroid/content/Intent;I)Landroid/app/PendingIntent;
    move-result-object v0
    return-object v0
.end method

.method public static getActivities(Landroid/content/Context;I[Landroid/content/Intent;I)Landroid/app/PendingIntent;
    .registers 5
    invoke-static {p3}, Lwallman/compat/WallmanCompat;->pendingFlags(I)I
    move-result p3
    invoke-static {p0, p1, p2, p3}, Landroid/app/PendingIntent;->getActivities(Landroid/content/Context;I[Landroid/content/Intent;I)Landroid/app/PendingIntent;
    move-result-object v0
    return-object v0
.end method

.method public static getActivities(Landroid/content/Context;I[Landroid/content/Intent;ILandroid/os/Bundle;)Landroid/app/PendingIntent;
    .registers 6
    invoke-static {p3}, Lwallman/compat/WallmanCompat;->pendingFlags(I)I
    move-result p3
    invoke-static {p0, p1, p2, p3, p4}, Landroid/app/PendingIntent;->getActivities(Landroid/content/Context;I[Landroid/content/Intent;ILandroid/os/Bundle;)Landroid/app/PendingIntent;
    move-result-object v0
    return-object v0
.end method

# Mutable variant for slice range/toggle actions whose extras SystemUI fills in.
# Guarantees an explicit intent (Android 14 forbids mutable + implicit).
.method public static getBroadcastMutable(Landroid/content/Context;ILandroid/content/Intent;I)Landroid/app/PendingIntent;
    .registers 6
    invoke-virtual {p2}, Landroid/content/Intent;->getComponent()Landroid/content/ComponentName;
    move-result-object v0
    if-nez v0, :explicit
    invoke-virtual {p2}, Landroid/content/Intent;->getPackage()Ljava/lang/String;
    move-result-object v0
    if-nez v0, :explicit
    invoke-virtual {p0}, Landroid/content/Context;->getPackageName()Ljava/lang/String;
    move-result-object v0
    invoke-virtual {p2, v0}, Landroid/content/Intent;->setPackage(Ljava/lang/String;)Landroid/content/Intent;
    :explicit
    const/high16 v0, 0x6000000
    and-int/2addr v0, p3
    if-nez v0, :call
    const/high16 v0, 0x2000000
    or-int/2addr p3, v0
    :call
    invoke-static {p0, p1, p2, p3}, Landroid/app/PendingIntent;->getBroadcast(Landroid/content/Context;ILandroid/content/Intent;I)Landroid/app/PendingIntent;
    move-result-object v0
    return-object v0
.end method

# ---- Hidden API android.os.SystemProperties: every caller reads "ro.boot.hardware.color",
# ---- which is unset on Samsung, so return exactly what the platform returns there.

.method public static getSystemProperty(Ljava/lang/String;)Ljava/lang/String;
    .registers 2
    const-string v0, ""
    return-object v0
.end method

.method public static getSystemProperty(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;
    .registers 2
    return-object p1
.end method

# ---- Location: since target 31 a FINE-only request is ignored; request FINE + COARSE.

.method public static locationPermissions(Ljava/lang/String;)[Ljava/lang/String;
    .registers 3
    const-string v0, "android.permission.ACCESS_COARSE_LOCATION"
    filled-new-array {p0, v0}, [Ljava/lang/String;
    move-result-object v0
    return-object v0
.end method

# ---- Display refresh: vote 60 Hz for the wallpaper surface (API 30+, Surface.setFrameRate).
# ---- The engines' onSurfaceCreated/onSurfaceChanged call this first with their holder (p1).
# ---- FRAME_RATE_COMPATIBILITY_DEFAULT (0); on API 31+ the 2-arg form means
# ---- CHANGE_FRAME_RATE_ONLY_IF_SEAMLESS, so it never forces a visible mode switch. Best effort:
# ---- a null holder or surface, an invalid surface or any throw leaves the rate untouched.

.method public static capFrameRate(Landroid/view/SurfaceHolder;)V
    .registers 4
    sget v0, Landroid/os/Build$VERSION;->SDK_INT:I
    const/16 v1, 0x1e
    if-lt v0, v1, :done
    if-eqz p0, :done
    :try_start
    invoke-interface {p0}, Landroid/view/SurfaceHolder;->getSurface()Landroid/view/Surface;
    move-result-object v0
    if-eqz v0, :done
    invoke-virtual {v0}, Landroid/view/Surface;->isValid()Z
    move-result v1
    if-eqz v1, :done
    const/high16 v1, 0x42700000    # 60.0f
    const/4 v2, 0x0
    invoke-virtual {v0, v1, v2}, Landroid/view/Surface;->setFrameRate(FI)V
    :try_end
    .catch Ljava/lang/Throwable; {:try_start .. :try_end} :caught
    :done
    return-void
    :caught
    move-exception v0
    return-void
.end method
