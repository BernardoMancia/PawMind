package com.manciastudios.pawmind;

import android.app.ActivityManager;
import android.content.ComponentCallbacks2;
import android.content.Context;
import android.os.Process;

public final class DeviceRamGuard {
    public static final long STRICT_MAX_RAM_MB = 8192L;
    public static final long HIGH_PROFILE_THRESHOLD_MB = 7200L;

    private DeviceRamGuard() {}

    public static long totalRamMb(Context ctx) {
        try {
            ActivityManager am = (ActivityManager) ctx.getSystemService(Context.ACTIVITY_SERVICE);
            if (am == null) return 4096L;
            ActivityManager.MemoryInfo mi = new ActivityManager.MemoryInfo();
            am.getMemoryInfo(mi);
            return Math.max(1024L, mi.totalMem / (1024L * 1024L));
        } catch (Throwable ignored) {
            return 4096L;
        }
    }

    public static long effectiveRamMb(Context ctx) {
        return Math.min(totalRamMb(ctx), STRICT_MAX_RAM_MB);
    }

    public static boolean isLowMemory(Context ctx) {
        try {
            ActivityManager am = (ActivityManager) ctx.getSystemService(Context.ACTIVITY_SERVICE);
            if (am == null) return false;
            ActivityManager.MemoryInfo mi = new ActivityManager.MemoryInfo();
            am.getMemoryInfo(mi);
            return mi.lowMemory || am.isLowRamDevice();
        } catch (Throwable ignored) {
            return false;
        }
    }

    public static boolean is64Bit() {
        try {
            return Process.is64Bit();
        } catch (Throwable ignored) {
            return false;
        }
    }

    public static String selectProfile(Context ctx) {
        if (isLowMemory(ctx) || !is64Bit()) return "android_low";
        long eff = effectiveRamMb(ctx);
        return eff >= HIGH_PROFILE_THRESHOLD_MB ? "android_8gb" : "android_low";
    }

    public static boolean shouldDowngradeOnTrim(int level) {
        if (level == ComponentCallbacks2.TRIM_MEMORY_UI_HIDDEN) return false;
        return level == ComponentCallbacks2.TRIM_MEMORY_RUNNING_LOW
                || level == ComponentCallbacks2.TRIM_MEMORY_RUNNING_CRITICAL
                || level >= ComponentCallbacks2.TRIM_MEMORY_MODERATE;
    }

    public static boolean shouldDropSecondaryOnTrim(int level) {
        if (level == ComponentCallbacks2.TRIM_MEMORY_UI_HIDDEN) return false;
        return level == ComponentCallbacks2.TRIM_MEMORY_RUNNING_CRITICAL
                || level >= ComponentCallbacks2.TRIM_MEMORY_COMPLETE;
    }

    public static String describe(Context ctx) {
        long raw = totalRamMb(ctx);
        long eff = effectiveRamMb(ctx);
        String prof = selectProfile(ctx);
        return "Perfil " + prof + " (RAM efetiva " + eff + " MB / teto estrito 8192 MB · física " + raw + " MB)";
    }
}
