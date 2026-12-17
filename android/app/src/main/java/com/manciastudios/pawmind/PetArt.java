package com.manciastudios.pawmind;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.os.Handler;
import android.os.Looper;
import java.io.IOException;
import java.io.InputStream;
import java.util.Arrays;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

final class PetArt {
    interface Callback {
        void onLoaded(Bitmap bitmap);
    }

    interface RigCallback {
        void onLoaded(RigParts rig);
    }

    static final class RigParts {
        final Bitmap head;
        final Bitmap torso;
        final Bitmap larm;
        final Bitmap rarm;
        final Bitmap lleg;
        final Bitmap rleg;
        final Bitmap lwing;
        final Bitmap rwing;

        RigParts(Bitmap head, Bitmap torso, Bitmap larm, Bitmap rarm, Bitmap lleg, Bitmap rleg, Bitmap lwing, Bitmap rwing) {
            this.head = head;
            this.torso = torso;
            this.larm = larm;
            this.rarm = rarm;
            this.lleg = lleg;
            this.rleg = rleg;
            this.lwing = lwing;
            this.rwing = rwing;
        }

        boolean isComplete() {
            return head != null && torso != null && larm != null && rarm != null && lleg != null && rleg != null;
        }

        int byteCount() {
            Bitmap[] all = {head, torso, larm, rarm, lleg, rleg, lwing, rwing};
            int sum = 0;
            for (Bitmap b : all) {
                if (b != null && !b.isRecycled()) sum += b.getWidth() * b.getHeight() * 4;
            }
            return sum;
        }
    }

    static final int DEFAULT_TARGET_SIZE = 256;
    private static final int MAX_CACHE_ENTRIES = 8;
    private static final int MAX_RIG_CACHE_ENTRIES = 4;
    private static final LinkedHashMap<String, Bitmap> cache = new LinkedHashMap<>(MAX_CACHE_ENTRIES, .75f, true);
    private static final LinkedHashMap<String, RigParts> rigCache = new LinkedHashMap<>(MAX_RIG_CACHE_ENTRIES, .75f, true);
    private static final HashMap<String, boolean[]> maskCache = new HashMap<>();
    private static ExecutorService loader;
    private static Handler ui;

    private static synchronized ExecutorService getLoader() {
        if (loader == null) {
            loader = Executors.newSingleThreadExecutor();
        }
        return loader;
    }

    private static synchronized Handler getUi() {
        if (ui == null) {
            try {
                Looper main = Looper.getMainLooper();
                if (main != null) ui = new Handler(main);
            } catch (RuntimeException ignored) {
                ui = null;
            }
        }
        return ui;
    }

    static int calculateInSampleSize(int rawWidth, int rawHeight, int reqWidth, int reqHeight) {
        int inSampleSize = 1;
        if (rawHeight > reqHeight || rawWidth > reqWidth) {
            int halfHeight = rawHeight / 2;
            int halfWidth = rawWidth / 2;
            while ((halfHeight / inSampleSize) >= reqHeight && (halfWidth / inSampleSize) >= reqWidth) {
                inSampleSize *= 2;
            }
        }
        return Math.max(1, inSampleSize);
    }

    static synchronized int cacheBytes() {
        int total = 0;
        for (Bitmap bmp : cache.values()) {
            if (bmp != null && !bmp.isRecycled()) {
                total += bmp.getWidth() * bmp.getHeight() * 4;
            }
        }
        for (RigParts rig : rigCache.values()) {
            if (rig != null) total += rig.byteCount();
        }
        return total;
    }

    static synchronized void clearCache() {
        cache.clear();
        rigCache.clear();
        maskCache.clear();
    }

    static String standaloneAssetFor(String id) {
        if ("palacio".equals(id)) return "art/palacio-furry.png";
        if ("lupy".equals(id)) return "art/lupy-furry.png";
        if ("dokkie".equals(id)) return "art/dokkie-furry.png";
        if ("delphy".equals(id)) return "art/delphy-furry.png";
        if ("luke".equals(id)) return "art/luke-furry.png";
        return null;
    }

    static synchronized Bitmap getCached(String id, int frame) {
        if (standaloneAssetFor(id) == null) return null;
        return cache.get(id + ":" + frame + ":" + DEFAULT_TARGET_SIZE);
    }

    static synchronized RigParts getCachedRig(String id) {
        if (standaloneAssetFor(id) == null) return null;
        return rigCache.get(id);
    }

    static void loadRigAsync(Context context, String id, RigCallback cb) {
        if (standaloneAssetFor(id) == null) {
            cb.onLoaded(null);
            return;
        }
        RigParts hit = getCachedRig(id);
        if (hit != null) {
            cb.onLoaded(hit);
            return;
        }
        final Context appCtx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        getLoader().execute(() -> {
            RigParts loaded = loadRig(appCtx, id);
            Handler h = getUi();
            if (h != null) h.post(() -> cb.onLoaded(loaded));
            else cb.onLoaded(loaded);
        });
    }

    static RigParts loadRig(Context context, String id) {
        if (standaloneAssetFor(id) == null) return null;
        synchronized (PetArt.class) {
            if (rigCache.containsKey(id)) return rigCache.get(id);
        }
        try {
            String base = "art/rig/" + id + "/";
            Bitmap head = decodeRigPart(context, base + "head.png", 256);
            Bitmap torso = decodeRigPart(context, base + "torso.png", 256);
            Bitmap larm = decodeRigPart(context, base + "larm.png", 192);
            Bitmap rarm = decodeRigPart(context, base + "rarm.png", 192);
            Bitmap lleg = decodeRigPart(context, base + "lleg.png", 192);
            Bitmap rleg = decodeRigPart(context, base + "rleg.png", 192);
            if (head == null || torso == null || larm == null || rarm == null || lleg == null || rleg == null) {
                return null;
            }
            Bitmap lwing = "luke".equals(id) ? decodeRigPart(context, base + "lwing.png", 192) : null;
            Bitmap rwing = "luke".equals(id) ? decodeRigPart(context, base + "rwing.png", 192) : null;
            RigParts rig = new RigParts(head, torso, larm, rarm, lleg, rleg, lwing, rwing);
            synchronized (PetArt.class) {
                RigParts existing = rigCache.get(id);
                if (existing != null) return existing;
                rigCache.put(id, rig);
                while (rigCache.size() > MAX_RIG_CACHE_ENTRIES) {
                    rigCache.remove(rigCache.keySet().iterator().next());
                }
            }
            return rig;
        } catch (OutOfMemoryError | RuntimeException e) {
            return null;
        }
    }

    private static Bitmap decodeRigPart(Context context, String assetPath, int maxEdge) {
        try {
            Bitmap raw = decodeSampled(context, assetPath, maxEdge, maxEdge);
            if (raw == null) return null;
            Bitmap scaled = scaleDownIfNeeded(raw, maxEdge);
            if (scaled != raw) raw.recycle();
            return scaled;
        } catch (IOException | IllegalArgumentException | OutOfMemoryError e) {
            return null;
        }
    }

    static void loadAsync(Context context, String id, int frame, Callback cb) {
        if (standaloneAssetFor(id) == null) {
            cb.onLoaded(null);
            return;
        }
        Bitmap hit = getCached(id, frame);
        if (hit != null) {
            cb.onLoaded(hit);
            return;
        }
        final Context appCtx = context.getApplicationContext() != null ? context.getApplicationContext() : context;
        getLoader().execute(() -> {
            Bitmap bmp = load(appCtx, id, frame, DEFAULT_TARGET_SIZE);
            Handler h = getUi();
            if (h != null) h.post(() -> cb.onLoaded(bmp));
            else cb.onLoaded(bmp);
        });
    }

    static Bitmap load(Context context, String id, int frame) {
        return load(context, id, frame, DEFAULT_TARGET_SIZE);
    }

    static Bitmap load(Context context, String id, int frame, int targetSize) {
        int size = Math.max(96, Math.min(384, targetSize));
        String asset = standaloneAssetFor(id);
        if (asset == null) return null;
        String key = id + ":" + frame + ":" + size;
        synchronized (PetArt.class) {
            if (cache.containsKey(key)) return cache.get(key);
        }
        try {
            Bitmap raw = decodeSampled(context, asset, size, size);
            if (raw == null) return null;

            Bitmap scaled = scaleDownIfNeeded(raw, size);
            if (scaled != raw) raw.recycle();
            Bitmap image = scaled.isMutable() && scaled.getConfig() == Bitmap.Config.ARGB_8888
                    ? scaled
                    : scaled.copy(Bitmap.Config.ARGB_8888, true);
            if (image != scaled) scaled.recycle();
            if (image == null) return null;

            int w = image.getWidth(), h = image.getHeight();
            int[] pixels = new int[w * h];
            image.getPixels(pixels, 0, w, 0, 0, w, h);
            String maskKey = id + ":" + w + "x" + h;
            boolean[] keep;
            synchronized (PetArt.class) {
                keep = maskCache.get(maskKey);
            }
            if (keep == null || keep.length != pixels.length) {
                keep = computeKeepMask(pixels, w, h);
                synchronized (PetArt.class) {
                    if (maskCache.size() > 16) maskCache.clear();
                    maskCache.put(maskKey, keep);
                }
            }
            for (int i = 0; i < pixels.length; i++) {
                if (!keep[i]) pixels[i] = 0;
            }
            image.setPixels(pixels, 0, w, 0, 0, w, h);
            synchronized (PetArt.class) {
                Bitmap existing = cache.get(key);
                if (existing != null) {
                    image.recycle();
                    return existing;
                }
                cache.put(key, image);
                while (cache.size() > MAX_CACHE_ENTRIES) {
                    cache.remove(cache.keySet().iterator().next());
                }
            }
            return image;
        } catch (IOException | IllegalArgumentException | OutOfMemoryError e) {
            return null;
        }
    }

    private static Bitmap decodeSampled(Context context, String assetPath, int reqW, int reqH) throws IOException {
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        try (InputStream in = context.getAssets().open(assetPath)) {
            BitmapFactory.decodeStream(in, null, bounds);
        }
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) return null;
        BitmapFactory.Options opts = new BitmapFactory.Options();
        opts.inSampleSize = calculateInSampleSize(bounds.outWidth, bounds.outHeight, reqW, reqH);
        opts.inPreferredConfig = Bitmap.Config.ARGB_8888;
        try (InputStream in = context.getAssets().open(assetPath)) {
            return BitmapFactory.decodeStream(in, null, opts);
        }
    }

    private static Bitmap scaleDownIfNeeded(Bitmap src, int maxEdge) {
        int w = src.getWidth(), h = src.getHeight();
        int longest = Math.max(w, h);
        if (longest <= maxEdge) return src;
        float ratio = maxEdge / (float) longest;
        int nw = Math.max(1, Math.round(w * ratio));
        int nh = Math.max(1, Math.round(h * ratio));
        return Bitmap.createScaledBitmap(src, nw, nh, true);
    }

    private static boolean[] computeKeepMask(int[] pixels, int w, int h) {
        boolean[] seen = new boolean[pixels.length];
        int[] queue = new int[pixels.length];
        int[] best = new int[0];
        for (int start = 0; start < pixels.length; start++) {
            if (seen[start] || Color.alpha(pixels[start]) < 48) continue;
            int head = 0, tail = 1;
            queue[0] = start;
            seen[start] = true;
            while (head < tail) {
                int at = queue[head++], x = at % w, y = at / w;
                if (x > 0 && !seen[at - 1] && Color.alpha(pixels[at - 1]) >= 48) {
                    seen[at - 1] = true;
                    queue[tail++] = at - 1;
                }
                if (x + 1 < w && !seen[at + 1] && Color.alpha(pixels[at + 1]) >= 48) {
                    seen[at + 1] = true;
                    queue[tail++] = at + 1;
                }
                if (y > 0 && !seen[at - w] && Color.alpha(pixels[at - w]) >= 48) {
                    seen[at - w] = true;
                    queue[tail++] = at - w;
                }
                if (y + 1 < h && !seen[at + w] && Color.alpha(pixels[at + w]) >= 48) {
                    seen[at + w] = true;
                    queue[tail++] = at + w;
                }
            }
            if (tail > best.length) best = Arrays.copyOf(queue, tail);
        }
        boolean[] keep = new boolean[pixels.length];
        for (int at : best) keep[at] = true;
        return keep;
    }
}
