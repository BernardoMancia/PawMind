package com.manciastudios.pawmind;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.graphics.drawable.GradientDrawable;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.io.File;
import java.io.InputStream;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONObject;

public final class PetMemeOverlay {
    public interface Listener {
        void onFeedback(JSONObject spec, boolean liked);
        void onClosed(JSONObject spec);
    }

    private final Context ctx;
    private final WindowManager wm;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private final ExecutorService imgExec = Executors.newSingleThreadExecutor();
    private View rootView;
    private JSONObject currentSpec;
    private Listener currentListener;
    private int showGen = 0;
    private volatile boolean attached = false;
    private volatile boolean closed = false;
    private final Runnable autoHide = () -> dismiss(true);

    public PetMemeOverlay(Context context, WindowManager windowManager) {
        this.ctx = context;
        this.wm = windowManager;
    }

    public boolean isShowing() {
        return attached && rootView != null;
    }

    public void show(JSONObject spec, int anchorX, int anchorY, Listener listener) {
        if (closed || spec == null || wm == null) return;
        dismiss(false);
        currentSpec = spec;
        currentListener = listener;
        final int gen = ++showGen;

        LinearLayout box = new LinearLayout(ctx);
        box.setOrientation(LinearLayout.VERTICAL);
        int p = Design.dp(ctx, 12);
        box.setPadding(p, p, p, p);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(Color.argb(244, 15, 23, 19));
        bg.setCornerRadius(Design.dp(ctx, 14));
        bg.setStroke(Design.dp(ctx, 2), Color.parseColor("#69f0ae"));
        box.setBackground(bg);

        TextView title = new TextView(ctx);
        title.setText(spec.optString("sticker_emoji", "✨") + " " + spec.optString("title", "Criação do Pet"));
        title.setTextColor(Color.parseColor("#b9f6ca"));
        title.setTextSize(13f);
        box.addView(title);

        ImageView iv = new ImageView(ctx);
        iv.setAdjustViewBounds(true);
        iv.setScaleType(ImageView.ScaleType.FIT_CENTER);
        iv.setVisibility(View.GONE);
        LinearLayout.LayoutParams ivLp = new LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                Design.dp(ctx, 178)
        );
        ivLp.topMargin = Design.dp(ctx, 6);
        ivLp.bottomMargin = Design.dp(ctx, 6);
        box.addView(iv, ivLp);
        if (!closed && !imgExec.isShutdown()) {
            try {
                imgExec.execute(() -> {
                    Bitmap bmp = loadMemeBitmap(spec);
                    if (bmp == null) return;
                    ui.post(() -> {
                        if (!closed && showGen == gen && attached && rootView == box) {
                            iv.setImageBitmap(bmp);
                            iv.setVisibility(View.VISIBLE);
                        } else {
                            bmp.recycle();
                        }
                    });
                });
            } catch (Throwable ignored) {}
        }

        String topTxt = spec.optString("top", "");
        if (!topTxt.isEmpty()) {
            TextView tvTop = new TextView(ctx);
            tvTop.setText(topTxt);
            tvTop.setTextColor(Color.parseColor("#ffd54f"));
            tvTop.setTextSize(15f);
            tvTop.setPadding(0, Design.dp(ctx, 6), 0, Design.dp(ctx, 4));
            box.addView(tvTop);
        }

        String botTxt = spec.optString("bottom", "");
        if (!botTxt.isEmpty()) {
            TextView tvBot = new TextView(ctx);
            tvBot.setText(botTxt);
            tvBot.setTextColor(Color.WHITE);
            tvBot.setTextSize(13f);
            tvBot.setPadding(0, Design.dp(ctx, 2), 0, Design.dp(ctx, 8));
            box.addView(tvBot);
        }

        LinearLayout row = new LinearLayout(ctx);
        row.setOrientation(LinearLayout.HORIZONTAL);
        Button bLike = new Button(ctx);
        bLike.setText("👍 Curti");
        bLike.setOnClickListener(v -> {
            JSONObject s = currentSpec;
            dismiss(false);
            if (listener != null && s != null) listener.onFeedback(s, true);
        });
        Button bMeh = new Button(ctx);
        bMeh.setText("👎 Meh");
        bMeh.setOnClickListener(v -> {
            JSONObject s = currentSpec;
            dismiss(false);
            if (listener != null && s != null) listener.onFeedback(s, false);
        });
        Button bClose = new Button(ctx);
        bClose.setText("×");
        bClose.setOnClickListener(v -> {
            JSONObject s = currentSpec;
            dismiss(false);
            if (listener != null && s != null) listener.onClosed(s);
        });
        row.addView(bLike);
        row.addView(bMeh);
        row.addView(bClose);
        box.addView(row);

        int cardW = Design.dp(ctx, 286);
        int estH = Design.dp(ctx, 310);
        int margin = Design.dp(ctx, 12);
        Rect sc = ScreenBoundsHelper.usableBounds(ctx, wm);
        int minX = sc.left + margin;
        int maxX = Math.max(minX, sc.right - cardW - margin);
        int minY = sc.top + margin;
        int maxY = Math.max(minY, sc.bottom - estH - margin);
        WindowManager.LayoutParams lp = new WindowManager.LayoutParams(
                cardW,
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.TRANSLUCENT
        );
        lp.gravity = Gravity.TOP | Gravity.START;
        lp.x = Math.max(minX, Math.min(maxX, anchorX - cardW / 2));
        lp.y = Math.max(minY, Math.min(maxY, anchorY - Design.dp(ctx, 190)));

        try {
            wm.addView(box, lp);
            rootView = box;
            attached = true;
            long durMs = Math.max(8000L, Math.round(spec.optDouble("duration", 24.0) * 1000.0));
            ui.removeCallbacks(autoHide);
            ui.postDelayed(autoHide, durMs);
        } catch (Throwable ignored) {
            rootView = null;
            attached = false;
        }
    }

    private Bitmap decodeSampledAsset(String assetPath, int reqW, int reqH) {
        try {
            BitmapFactory.Options opts = new BitmapFactory.Options();
            opts.inJustDecodeBounds = true;
            try (InputStream is1 = ctx.getAssets().open(assetPath)) {
                BitmapFactory.decodeStream(is1, null, opts);
            }
            opts.inSampleSize = PetArt.calculateInSampleSize(opts.outWidth, opts.outHeight, reqW, reqH);
            opts.inJustDecodeBounds = false;
            try (InputStream is2 = ctx.getAssets().open(assetPath)) {
                return BitmapFactory.decodeStream(is2, null, opts);
            }
        } catch (Throwable ignored) {
            return null;
        }
    }

    private Bitmap decodeSampledFile(String filePath, int reqW, int reqH) {
        try {
            BitmapFactory.Options opts = new BitmapFactory.Options();
            opts.inJustDecodeBounds = true;
            BitmapFactory.decodeFile(filePath, opts);
            opts.inSampleSize = PetArt.calculateInSampleSize(opts.outWidth, opts.outHeight, reqW, reqH);
            opts.inJustDecodeBounds = false;
            return BitmapFactory.decodeFile(filePath, opts);
        } catch (Throwable ignored) {
            return null;
        }
    }

    private Bitmap loadMemeBitmap(JSONObject spec) {
        int reqW = Math.max(256, Design.dp(ctx, 280));
        int reqH = Math.max(256, Design.dp(ctx, 200));
        String assetPath = spec.optString("asset_image", "");
        if (!assetPath.isEmpty()) {
            Bitmap b = decodeSampledAsset(assetPath, reqW, reqH);
            if (b != null) return b;
        }
        String filePath = spec.optString("image_path", "");
        if (!filePath.isEmpty()) {
            try {
                File f = new File(filePath).getCanonicalFile();
                File memRoot = new File(ctx.getFilesDir(), "memory").getCanonicalFile();
                String rootPrefix = memRoot.getPath() + File.separator;
                if (f.isFile() && f.getPath().startsWith(rootPrefix)) {
                    return decodeSampledFile(f.getAbsolutePath(), reqW, reqH);
                }
            } catch (Throwable ignored) {}
        }
        return null;
    }

    public void dismiss(boolean notify) {
        showGen++;
        boolean wasAttached = attached;
        attached = false;
        ui.removeCallbacks(autoHide);
        if (rootView != null && wm != null) {
            try { wm.removeView(rootView); } catch (Throwable ignored) {}
            rootView = null;
        }
        JSONObject specSnap = currentSpec;
        Listener lSnap = currentListener;
        currentSpec = null;
        currentListener = null;
        if (notify && wasAttached && lSnap != null && specSnap != null) {
            try { lSnap.onClosed(specSnap); } catch (Throwable ignored) {}
        }
    }

    public void close() {
        closed = true;
        dismiss(false);
        imgExec.shutdownNow();
    }
}
