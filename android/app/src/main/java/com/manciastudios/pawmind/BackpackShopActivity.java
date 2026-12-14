package com.manciastudios.pawmind;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.widget.CheckBox;
import android.widget.HorizontalScrollView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import org.json.JSONArray;
import org.json.JSONObject;

public class BackpackShopActivity extends Activity {
    private final ExecutorService worker = Executors.newSingleThreadExecutor();
    private final Handler ui = new Handler(Looper.getMainLooper());
    private TextView lblStatus;
    private LinearLayout filterRow, backpackBox, themesBox;
    private String selectedCategory = "todos";
    private JSONObject lastInv, lastShop;

    private String memDir() { return MemoryActivity.directory(this).getAbsolutePath(); }

    @Override protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        ScrollView scroll = new ScrollView(this);
        LinearLayout layout = Design.column(this);
        int pad = Design.dp(this, 20);
        layout.setPadding(pad, Design.dp(this, 24), pad, Design.dp(this, 36));
        scroll.addView(layout);

        Design.label(layout, "MOCHILA & BRINQUEDOS LIVRES");
        TextView title = Design.text(this, "40 Brinquedos 100% Liberados", 26, Design.TEXT);
        layout.addView(title);
        lblStatus = Design.text(this, "Carregando mochila...", 15, Design.ACCENT);
        lblStatus.setPadding(0, Design.dp(this, 4), 0, Design.dp(this, 10));
        layout.addView(lblStatus);

        LinearLayout prefsCard = Design.card(this, layout);
        CheckBox autoBp = new CheckBox(this);
        autoBp.setText("Mochila Autônoma (pet pega, brinca e guarda sozinho)");
        autoBp.setChecked(getSharedPreferences("pet", 0).getBoolean("auto_backpack", true));
        autoBp.setOnCheckedChangeListener((b, on) -> {
            getSharedPreferences("pet", 0).edit().putBoolean("auto_backpack", on).apply();
            if (PetService.running) {
                startService(new Intent(this, PetService.class).setAction("auto_backpack:" + (on ? "1" : "0")));
            }
        });
        prefsCard.addView(autoBp);
        Design.iconButton(prefsCard, "sparkles", "Pegar Brinquedo Aleatório Agora", "primary", this::takeRandomToy);
        Design.iconButton(prefsCard, "backpack", "Guardar Todos os Brinquedos", "secondary", this::stowAllToys);

        Design.label(layout, "FILTRAR POR CATEGORIA");
        HorizontalScrollView hScroll = new HorizontalScrollView(this);
        filterRow = new LinearLayout(this);
        filterRow.setOrientation(LinearLayout.HORIZONTAL);
        hScroll.addView(filterRow);
        layout.addView(hScroll);

        Design.label(layout, "TODOS OS 40 BRINQUEDOS & ITENS (SEM LOJA)");
        backpackBox = Design.column(this);
        layout.addView(backpackBox);

        Design.label(layout, "TEMAS DO NOTEBOOK & EXTRAS LIVRES");
        themesBox = Design.column(this);
        layout.addView(themesBox);

        setContentView(scroll);
        Design.install(this, scroll);
        reload();
    }

    private void reload() {
        worker.execute(() -> {
            try {
                String invRaw = PythonBridge.module(this).callAttr("inventory_api", memDir(), "status", "{}").toString();
                String shopRaw = PythonBridge.module(this).callAttr("shop_api", memDir(), "status", "{}").toString();
                JSONObject inv = new JSONObject(invRaw);
                JSONObject shop = new JSONObject(shopRaw);
                ui.post(() -> { if (!isDestroyed()) { lastInv = inv; lastShop = shop; render(inv, shop); } });
            } catch (Exception err) {
                ui.post(() -> { if (!isDestroyed()) lblStatus.setText("Erro ao carregar: " + err.getMessage()); });
            }
        });
    }

    private void renderFilters() {
        filterRow.removeAllViews();
        String[][] cats = {
                {"todos", "Todos"},
                {"na_tela", "Na Tela"},
                {"esporte", "Esporte"},
                {"acao", "Ação"},
                {"musica", "Música"},
                {"magia", "Mágica"},
                {"tech", "Tech"},
                {"fofo", "Fofo"},
                {"essencial", "Essencial"}
        };
        for (String[] c : cats) {
            boolean active = c[0].equals(selectedCategory);
            android.widget.Button btn = Design.button(filterRow, c[1], active ? "primary" : "secondary", () -> {
                selectedCategory = c[0];
                if (lastInv != null && lastShop != null) render(lastInv, lastShop);
            });
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(-2, -2);
            lp.rightMargin = Design.dp(this, 6);
            btn.setLayoutParams(lp);
        }
        Design.styleTree(filterRow);
    }

    private void render(JSONObject inv, JSONObject shop) {
        renderFilters();
        JSONArray items = inv.optJSONArray("items");
        int totalToys = items != null ? items.length() : 40;
        int outCount = 0;
        if (items != null) {
            for (int i = 0; i < items.length(); i++) {
                JSONObject row = items.optJSONObject(i);
                if (row != null && row.optBoolean("out")) outCount++;
            }
        }
        lblStatus.setText(totalToys + " brinquedos livres · " + outCount + " na tela · Tema: " + shop.optString("notebook_theme", "classic"));
        backpackBox.removeAllViews();
        if (items != null) {
            for (int i = 0; i < items.length(); i++) {
                JSONObject row = items.optJSONObject(i);
                if (row == null) continue;
                String id = row.optString("id");
                String nome = row.optString("nome");
                String cat = row.optString("categoria", "esporte");
                boolean out = row.optBoolean("out");
                boolean locked = row.optBoolean("locked");
                if ("na_tela".equals(selectedCategory) && !out) continue;
                if (!"todos".equals(selectedCategory) && !"na_tela".equals(selectedCategory) && !selectedCategory.equals(cat)) continue;
                LinearLayout card = Design.card(this, backpackBox);
                int uses = row.optInt("uses", 0);
                card.addView(Design.text(this, nome + (locked ? " [Travado]" : "") + (uses > 0 ? " · Usos: " + uses : ""), 17, Design.TEXT));
                card.addView(Design.text(this, (out ? "Na tela agora" : "Na mochila") + " — " + row.optString("descricao", ""), 12, Design.MUTED));
                String btnTxt = "treat".equals(id) ? "Jogar Petisco na Tela" : (out ? "Guardar na Mochila" : "Usar Brinquedo");
                Design.iconButton(card, row.optString("icone", "backpack"), btnTxt, out ? "secondary" : "primary", () -> toggleItem(id, out));
                Design.iconButton(card, "lock", locked ? "Destravar (permitir pet mexer)" : "Travar (impedir pet mexer)", "secondary", () -> setLock(id, !locked));
            }
        }
        themesBox.removeAllViews();
        String curTheme = shop.optString("notebook_theme", "classic");
        String[][] themes = {
                {"classic", "Clássico Grafite"},
                {"cyberpunk", "Cyber Neon"},
                {"retro", "Retro Terminal"},
                {"gold", "Edição Ouro"},
                {"pastel", "Pastel Kawaii"},
                {"aurora", "Aurora Boreal"},
                {"vaporwave", "Vaporwave Synth"}
        };
        for (String[] pair : themes) {
            boolean active = pair[0].equals(curTheme);
            LinearLayout card = Design.card(this, themesBox);
            card.addView(Design.text(this, "Tema Notebook: " + pair[1] + (active ? " [Ativo]" : ""), 15, Design.TEXT));
            Design.iconButton(card, "work", active ? "Ativo ✓" : "Aplicar Tema", active ? "secondary" : "primary", () -> equipTheme(pair[0]));
        }
        String[][] extras = {
                {"guarda_chuva", "Guarda-Chuva Climático", "Abre guarda-chuva estiloso na chuva.", "has_umbrella"},
                {"cachecol", "Cachecol de Inverno", "Cachecol animado em dias frios.", "has_scarf"},
                {"efeito_estelar", "Partículas Estelares", "Estrelas douradas nas vitórias e brinquedos.", "has_stars"}
        };
        for (String[] ex : extras) {
            boolean active = shop.optBoolean(ex[3], true);
            LinearLayout card = Design.card(this, themesBox);
            card.addView(Design.text(this, ex[1] + (active ? " [Ativo]" : " [Desativado]"), 15, Design.TEXT));
            card.addView(Design.text(this, ex[2], 12, Design.MUTED));
            Design.iconButton(card, "sparkles", active ? "Desativar" : "Ativar", active ? "secondary" : "primary", () -> toggleExtra(ex[0]));
        }
        Design.styleTree(backpackBox);
        Design.styleTree(themesBox);
    }

    private void takeRandomToy() {
        String cat = "na_tela".equals(selectedCategory) ? "todos" : selectedCategory;
        worker.execute(() -> {
            try {
                String raw = PythonBridge.module(this)
                        .callAttr("inventory_api", memDir(), "take_random", new JSONObject().put("category", cat).toString()).toString();
                JSONObject res = new JSONObject(raw);
                ui.post(() -> {
                    if (isDestroyed()) return;
                    Toast.makeText(this, res.optString("message", ""), Toast.LENGTH_SHORT).show();
                    String picked = res.optString("item", "");
                    if (res.optBoolean("ok") && !picked.isEmpty()) {
                        SoundEngine.play(this, "pickup");
                        if (PetService.running) {
                            startService(new Intent(this, PetService.class).setAction("backpack_take").putExtra("item", picked));
                        }
                    }
                    reload();
                });
            } catch (Exception err) {
                ui.post(() -> { if (!isDestroyed()) Toast.makeText(this, err.getMessage(), Toast.LENGTH_SHORT).show(); });
            }
        });
    }

    private void stowAllToys() {
        worker.execute(() -> {
            try {
                String raw = PythonBridge.module(this).callAttr("inventory_api", memDir(), "stow_all", "{}").toString();
                JSONObject res = new JSONObject(raw);
                ui.post(() -> {
                    if (isDestroyed()) return;
                    Toast.makeText(this, res.optString("message", ""), Toast.LENGTH_SHORT).show();
                    SoundEngine.play(this, "stow");
                    if (PetService.running) {
                        startService(new Intent(this, PetService.class).setAction("backpack_stow_all"));
                    }
                    reload();
                });
            } catch (Exception err) {
                ui.post(() -> { if (!isDestroyed()) Toast.makeText(this, err.getMessage(), Toast.LENGTH_SHORT).show(); });
            }
        });
    }

    private void toggleItem(String id, boolean currentlyOut) {
        String action = (!currentlyOut || "treat".equals(id)) ? "take" : "stow";
        worker.execute(() -> {
            try {
                String raw = PythonBridge.module(this)
                        .callAttr("inventory_api", memDir(), action, new JSONObject().put("item", id).toString()).toString();
                JSONObject res = new JSONObject(raw);
                ui.post(() -> {
                    if (isDestroyed()) return;
                    Toast.makeText(this, res.optString("message", ""), Toast.LENGTH_SHORT).show();
                    if (res.optBoolean("ok")) {
                        SoundEngine.play(this, "take".equals(action) ? "pickup" : "stow");
                        if (PetService.running) {
                            startService(new Intent(this, PetService.class).setAction("take".equals(action) ? "backpack_take" : "backpack_stow").putExtra("item", id));
                        }
                    }
                    reload();
                });
            } catch (Exception err) {
                ui.post(() -> { if (!isDestroyed()) Toast.makeText(this, err.getMessage(), Toast.LENGTH_SHORT).show(); });
            }
        });
    }

    private void setLock(String id, boolean locked) {
        worker.execute(() -> {
            try {
                PythonBridge.module(this)
                        .callAttr("inventory_api", memDir(), "lock", new JSONObject().put("item", id).put("locked", locked).toString());
                ui.post(() -> { if (!isDestroyed()) reload(); });
            } catch (Exception ignored) {}
        });
    }

    private void equipTheme(String themeId) {
        worker.execute(() -> {
            try {
                String raw = PythonBridge.module(this)
                        .callAttr("shop_api", memDir(), "equip_theme", new JSONObject().put("theme", themeId).toString()).toString();
                JSONObject res = new JSONObject(raw);
                ui.post(() -> {
                    if (isDestroyed()) return;
                    Toast.makeText(this, res.optString("message", ""), Toast.LENGTH_SHORT).show();
                    if (res.optBoolean("ok") && PetService.running) {
                        startService(new Intent(this, PetService.class).setAction("shop_sync")
                                .putExtra("theme", res.optString("notebook_theme", "classic"))
                                .putExtra("umbrella", res.optBoolean("has_umbrella", true))
                                .putExtra("scarf", res.optBoolean("has_scarf", true))
                                .putExtra("stars", res.optBoolean("has_stars", true)));
                    }
                    reload();
                });
            } catch (Exception err) {
                ui.post(() -> { if (!isDestroyed()) Toast.makeText(this, err.getMessage(), Toast.LENGTH_SHORT).show(); });
            }
        });
    }

    private void toggleExtra(String id) {
        worker.execute(() -> {
            try {
                String raw = PythonBridge.module(this)
                        .callAttr("shop_api", memDir(), "toggle_extra", new JSONObject().put("item", id).toString()).toString();
                JSONObject res = new JSONObject(raw);
                ui.post(() -> {
                    if (isDestroyed()) return;
                    Toast.makeText(this, res.optString("message", ""), Toast.LENGTH_SHORT).show();
                    if (res.optBoolean("ok") && PetService.running) {
                        startService(new Intent(this, PetService.class).setAction("shop_sync")
                                .putExtra("theme", res.optString("notebook_theme", "classic"))
                                .putExtra("umbrella", res.optBoolean("has_umbrella", true))
                                .putExtra("scarf", res.optBoolean("has_scarf", true))
                                .putExtra("stars", res.optBoolean("has_stars", true)));
                    }
                    reload();
                });
            } catch (Exception err) {
                ui.post(() -> { if (!isDestroyed()) Toast.makeText(this, err.getMessage(), Toast.LENGTH_SHORT).show(); });
            }
        });
    }

    @Override protected void onDestroy() {
        worker.shutdownNow();
        super.onDestroy();
    }
}
