package com.manciastudios.pawmind;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.PixelFormat;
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
import org.json.JSONObject;

public final class PetMemeOverlay {
    public interface Listener {
        void onFeedback(JSONObject spec, boolean liked);
        void onClosed(JSONObject spec);
    }

    private final Context ctx;
    private final WindowManager wm;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private View rootView;
    private JSONObject currentSpec;
    private final Runnable autoHide = () -> dismiss(true);

    public PetMemeOverlay(Context context, WindowManager windowManager) {
        this.ctx = context;
        this.wm = windowManager;
    }

    public boolean isShowing() {
        return rootView != null && rootView.isAttachedToWindow();
    }

    public void show(JSONObject spec, int anchorX, int anchorY, Listener listener) {
        if (spec == null || wm == null) return;
        dismiss(false);
        currentSpec = spec;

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

        Bitmap bmp = loadMemeBitmap(spec);
        if (bmp != null) {
            ImageView iv = new ImageView(ctx);
            iv.setImageBitmap(bmp);
            iv.setAdjustViewBounds(true);
            iv.setScaleType(ImageView.ScaleType.FIT_CENTER);
            LinearLayout.LayoutParams ivLp = new LinearLayout.LayoutParams(
                    LinearLayout.LayoutParams.MATCH_PARENT,
                    Design.dp(ctx, 178)
            );
            ivLp.topMargin = Design.dp(ctx, 6);
            ivLp.bottomMargin = Design.dp(ctx, 6);
            box.addView(iv, ivLp);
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

        WindowManager.LayoutParams lp = new WindowManager.LayoutParams(
                Design.dp(ctx, 286),
                WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.TRANSLUCENT
        );
        lp.gravity = Gravity.TOP | Gravity.START;
        lp.x = Math.max(Design.dp(ctx, 12), anchorX - Design.dp(ctx, 143));
        lp.y = Math.max(Design.dp(ctx, 48), anchorY - Design.dp(ctx, 190));

        try {
            wm.addView(box, lp);
            rootView = box;
            long durMs = Math.max(8000L, Math.round(spec.optDouble("duration", 24.0) * 1000.0));
            ui.removeCallbacks(autoHide);
            ui.postDelayed(autoHide, durMs);
        } catch (Throwable ignored) {
            rootView = null;
        }
    }

    private Bitmap loadMemeBitmap(JSONObject spec) {
        String assetPath = spec.optString("asset_image", "");
        if (!assetPath.isEmpty()) {
            try (InputStream is = ctx.getAssets().open(assetPath)) {
                Bitmap b = BitmapFactory.decodeStream(is);
                if (b != null) return b;
            } catch (Throwable ignored) {}
        }
        String filePath = spec.optString("image_path", "");
        if (!filePath.isEmpty()) {
            File f = new File(filePath);
            if (f.isFile()) {
                try {
                    return BitmapFactory.decodeFile(f.getAbsolutePath());
                } catch (Throwable ignored) {}
            }
        }
        return null;
    }

    public void dismiss(boolean notify) {
        ui.removeCallbacks(autoHide);
        if (rootView != null && wm != null) {
            try { wm.removeView(rootView); } catch (Throwable ignored) {}
            rootView = null;
        }
        currentSpec = null;
    }
}
