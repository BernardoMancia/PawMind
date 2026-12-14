package com.manciastudios.pawmind;

import android.content.Context;
import android.graphics.*;
import android.os.SystemClock;
import android.view.View;
import org.json.JSONObject;
import java.util.ArrayList;
import java.util.Calendar;

public class PetView extends View {
    private static final class Particle {
        float x, y, vx, vy, age, life;
        int color;
        String kind;
    }

    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    public String emotion = "observando";
    public float bodyAngle = 0;
    public boolean notebook = false, corner = false, caressing = false, autoAnimate = false, speaking = false;
    public boolean dayNightEnabled = true;
    public String notebookTheme = "classic";
    public String notebookApp = "";
    public String weatherFx = "";
    public boolean weatherFxEnabled = true;
    public boolean hasUmbrella = false;
    public boolean hasScarf = false;
    public boolean starFxEnabled = false;
    public float walkSpeed = 0f;
    public boolean waitingUser = false, sitting = false, grounded = true, held = false;
    private float walkPhase = 0f;
    private float squashX = 1f, squashY = 1f;
    private String livingAnim = "";
    private long livingAnimStart = 0L, livingAnimUntil = 0L;
    private float livingAnimDir = 1f;
    private final Typeface mediumTypeface = Typeface.create("sans-serif-medium", Typeface.NORMAL);
    private final int[] exhaustSides = {-1, 1};
    private final int[] confettiPalette = {
            Color.rgb(255, 82, 82), Color.rgb(255, 215, 64), Color.rgb(105, 240, 174),
            Color.rgb(64, 196, 255), Color.rgb(224, 64, 251), Color.rgb(255, 171, 64)
    };
    private LinearGradient frameGradCache = null;
    private LinearGradient screenGradCache = null;
    private int gradCacheFrame = 0, gradCacheShell = 0, gradCacheScreen = 0;

    private int frame = Color.parseColor("#63e56f"), shell = Color.parseColor("#101512"),
            screen = Color.parseColor("#171e19"), eye = Color.parseColor("#3ee877"), shine = Color.parseColor("#c8ffd8");
    private Bitmap detailed;
    private PetArt.RigParts rigParts;
    private String artId = "palacio";
    private boolean skipTie = false, skipHelmet = false, skipBow = false, skipBeard = false, skipSash = false;
    private boolean skipPizzaNecklace = false, skipNeonMane = false, skipGoodBoyCollar = false, skipChefHat = false, skipDragonHorns = false;
    private boolean skipHeadset = false, skipWings = false;
    private boolean forceLayeredAccessories = false;
    private int tie = 0, glasses = 0, helmet = 0, bow = 0, beard = 0, sash = 0;
    private int crown = 0, headset = 0, wizardHat = 0, shades = 0, neonAura = 0;
    private int cape = 0, wings = 0, mustache = 0, topHat = 0, pirateHat = 0, jetpack = 0;
    private int synapticHalo = 0, neuralVisor = 0;
    private int quantumCrown = 0, photonicWings = 0, holoVisor = 0, runicNecklace = 0, singularityAura = 0, cosmicAntenna = 0;
    private int pizzaNecklace = 0, neonMane = 0, goodBoyCollar = 0, chefHat = 0, dragonHorns = 0;
    public float jetpackThrust = 0f;
    private float audioGroove = 0f;
    private float audioBeat = 0f;
    private float walkBlend = 0f;

    public void setAudioLevel(float groove, float beat) {
        audioGroove = Math.max(0f, Math.min(1f, groove));
        audioBeat = Math.max(0f, Math.min(1f, beat));
    }

    public boolean hasJetpack() {
        return jetpack != 0;
    }

    private final float[] shape = {30, 40, .14f, 0, 0, 0};
    private float[] target = {30, 40, .14f, 0, 0, 0};
    private long previous = 0;
    private final ArrayList<Particle> particles = new ArrayList<>();
    private final RectF detailedDst = new RectF(-80, -86, 80, 74);
    private final RectF partDst = new RectF();
    private final float[] poseBuf = new float[16];
    private final Path eyePath = new Path();
    private final Path lidPath = new Path();
    private final Path cutPath = new Path();
    private final Path tmpPath = new Path();
    private final int[] eyeSides = {-1, 1};
    private long lastDanceNoteAt = 0L;
    private long portalUntil = 0;
    private long portalDurationMs = 1100;
    private boolean portalOut = true;
    private long danceUntil = 0, ninjaUntil = 0, dramaUntil = 0;
    private int artGeneration = 0;
    private int cachedHour = 12;
    private long cachedHourAtMs = 0L;

    public PetView(Context c) {
        super(c);
        setContentDescription("PawMind");
        rigParts = PetArt.getCachedRig("palacio");
        detailed = (rigParts != null && rigParts.isComplete()) ? null : PetArt.getCached("palacio", frame);
        if (rigParts == null || !rigParts.isComplete()) {
            final int gen = ++artGeneration;
            PetArt.loadRigAsync(c, "palacio", rig -> {
                if (artGeneration == gen) {
                    rigParts = rig;
                    if (rig == null || !rig.isComplete()) {
                        PetArt.loadAsync(c, "palacio", frame, bmp -> {
                            if (artGeneration == gen) {
                                detailed = bmp;
                                invalidate();
                            }
                        });
                    }
                    invalidate();
                }
            });
        }
    }

    public void emitParticles(String kind, int count) {
        int col = "hearts".equals(kind) ? Color.rgb(255, 107, 157)
                : "sparks".equals(kind) ? Color.rgb(255, 112, 67)
                : "stars".equals(kind) ? Color.rgb(255, 213, 79)
                : "notes".equals(kind) ? Color.rgb(234, 128, 252)
                : "smoke".equals(kind) ? Color.rgb(176, 190, 197)
                : "flame".equals(kind) ? Color.rgb(255, 167, 38)
                : "portal".equals(kind) ? Color.rgb(0, 229, 255) : eye;
        for (int i = 0; i < Math.max(1, count); i++) {
            Particle pt = new Particle();
            double ang = Math.random() * Math.PI * 2;
            boolean conf = "confetti".equals(kind);
            float spd = (conf ? 42f : 25f) + (float) (Math.random() * (conf ? 68f : 55f));
            pt.x = (float) ((Math.random() - 0.5) * 44);
            pt.y = (float) ((Math.random() - 0.5) * 32 - 6);
            pt.vx = (float) (Math.cos(ang) * spd * 0.6);
            pt.vy = -(float) (Math.abs(Math.sin(ang) * spd) + (conf ? 36f : 22f));
            pt.age = 0;
            pt.life = 0.65f + (float) (Math.random() * 0.55f);
            pt.kind = kind;
            pt.color = conf ? confettiPalette[i % confettiPalette.length] : col;
            particles.add(pt);
        }
        while (particles.size() > 36) particles.remove(0);
        invalidate();
    }

    public void emitJetpackExhaust(float thrust) {
        float t = Math.max(0f, Math.min(1f, thrust));
        if (t <= 0.08f) return;
        for (int side : exhaustSides) {
            Particle pt = new Particle();
            pt.x = side * 29f + (float) ((Math.random() - 0.5) * 5.0);
            pt.y = 44f;
            pt.vx = (float) ((Math.random() - 0.5) * 22.0);
            pt.vy = 62f + (float) (Math.random() * 72f) * (0.6f + 0.45f * t);
            pt.age = 0;
            pt.life = 0.20f + (float) (Math.random() * 0.24f);
            double r = Math.random();
            if (r < 0.48) {
                pt.kind = "flame";
                pt.color = Color.rgb(255, 171, 64);
            } else if (r < 0.78) {
                pt.kind = "sparks";
                pt.color = Color.rgb(0, 229, 255);
            } else {
                pt.kind = "smoke";
                pt.color = Color.rgb(207, 216, 220);
            }
            particles.add(pt);
        }
        while (particles.size() > 40) particles.remove(0);
    }

    public void startPortal(boolean outgoing, long durationMs) {
        portalOut = outgoing;
        portalDurationMs = Math.max(300, durationMs);
        portalUntil = SystemClock.uptimeMillis() + portalDurationMs;
        emitParticles("portal", 14);
    }

    public void startDance(long durationMs) {
        dramaUntil = 0;
        danceUntil = SystemClock.uptimeMillis() + Math.max(1000, durationMs);
        emitParticles("notes", 10);
        invalidate();
    }

    public void startNinja(long durationMs) {
        dramaUntil = 0;
        ninjaUntil = SystemClock.uptimeMillis() + Math.max(1000, durationMs);
        emitParticles("smoke", 12);
        invalidate();
    }

    public void startDrama(long durationMs) {
        dramaUntil = SystemClock.uptimeMillis() + Math.max(1500, durationMs);
        emitParticles("sparks", 8);
        invalidate();
    }

    public void clearDrama() {
        dramaUntil = 0;
    }

    public void pulseSquash(float sx, float sy) {
        squashX = sx;
        squashY = sy;
    }

    public void triggerLivingAnim(String name, long durationMs) {
        if (name == null || name.isEmpty()) return;
        dramaUntil = 0;
        long now = SystemClock.uptimeMillis();
        livingAnim = name;
        livingAnimStart = now;
        livingAnimUntil = now + Math.max(500L, durationMs);
        livingAnimDir = Math.random() < 0.5 ? -1f : 1f;
        if ("celebrate".equals(name)) {
            emitParticles("confetti", 14);
            emitParticles("stars", 6);
        } else if ("joy_bounce".equals(name)) {
            emitParticles("hearts", 8);
            emitParticles("stars", 4);
        } else if ("wave_hello".equals(name)) {
            emitParticles("stars", 6);
        } else if ("wiggle_excite".equals(name)) {
            emitParticles("sparks", 6);
        } else if ("purr_glow".equals(name)) {
            emitParticles("hearts", 7);
        }
        invalidate();
    }

    static String resolveArtId(String requested, boolean hasTie, boolean hasHelmet, boolean hasBow, boolean hasBeard, boolean hasSash, boolean forceLayered) {
        return resolveArtId(requested, hasTie, hasHelmet, hasBow, hasBeard, hasSash, false, false, false, false, false, forceLayered);
    }

    static String resolveArtId(
            String requested,
            boolean hasTie,
            boolean hasHelmet,
            boolean hasBow,
            boolean hasBeard,
            boolean hasSash,
            boolean hasPizza,
            boolean hasNeonMane,
            boolean hasGoodBoyCollar,
            boolean hasChefHat,
            boolean hasDragonHorns,
            boolean forceLayered
    ) {
        if (requested == null) return "";
        if ("palacio".equals(requested)) return "palacio";
        if ("lupy".equals(requested)) return "lupy";
        if ("dokkie".equals(requested)) return "dokkie";
        if ("delphy".equals(requested)) return "delphy";
        if ("luke".equals(requested)) return "luke";
        return "";
    }

    public void appearance(JSONObject data) {
        frame = Color.parseColor("#63e56f");
        shell = Color.parseColor("#101512");
        screen = Color.parseColor("#171e19");
        eye = Color.parseColor("#3ee877");
        shine = Color.parseColor("#c8ffd8");
        tie = glasses = helmet = bow = beard = sash = 0;
        crown = headset = wizardHat = shades = neonAura = 0;
        cape = wings = mustache = topHat = pirateHat = jetpack = 0;
        synapticHalo = neuralVisor = 0;
        quantumCrown = photonicWings = holoVisor = runicNecklace = singularityAura = cosmicAntenna = 0;
        pizzaNecklace = neonMane = goodBoyCollar = chefHat = dragonHorns = 0;
        forceLayeredAccessories = false;
        if (data != null) {
            forceLayeredAccessories = data.optBoolean("camadas_extras", false);
            frame = color(data, "moldura", frame);
            shell = color(data, "casca", shell);
            screen = color(data, "tela", screen);
            eye = color(data, "olho", eye);
            shine = color(data, "brilho", shine);
            JSONObject accessories = data.optJSONObject("acessorios");
            if (accessories != null) {
                if (accessories.has("faixa")) sash = color(accessories, "faixa", Color.GREEN);
                if (accessories.has("laco")) bow = color(accessories, "laco", Color.MAGENTA);
                if (accessories.has("barba")) beard = color(accessories, "barba", Color.WHITE);
                if (accessories.has("gravata")) tie = color(accessories, "gravata", Color.parseColor("#b3261e"));
                if (accessories.has("oculos")) glasses = color(accessories, "oculos", Color.LTGRAY);
                if (accessories.has("elmo_viking")) helmet = color(accessories, "elmo_viking", Color.rgb(119, 146, 156));
                if (accessories.has("coroa")) crown = color(accessories, "coroa", Color.parseColor("#ffd54f"));
                if (accessories.has("fone_gamer")) headset = color(accessories, "fone_gamer", Color.parseColor("#4fc3f7"));
                if (accessories.has("chapeu_mago")) wizardHat = color(accessories, "chapeu_mago", Color.parseColor("#7e57c2"));
                if (accessories.has("oculos_escuros")) shades = color(accessories, "oculos_escuros", Color.parseColor("#263238"));
                if (accessories.has("aura_neon")) neonAura = color(accessories, "aura_neon", Color.parseColor("#00e5ff"));
                if (accessories.has("capa")) cape = color(accessories, "capa", Color.parseColor("#e53935"));
                if (accessories.has("asas")) wings = color(accessories, "asas", Color.parseColor("#80deea"));
                if (accessories.has("bigode")) mustache = color(accessories, "bigode", Color.parseColor("#5d4037"));
                if (accessories.has("cartola")) topHat = color(accessories, "cartola", Color.parseColor("#26222e"));
                if (accessories.has("pirata")) pirateHat = color(accessories, "pirata", Color.parseColor("#1e272e"));
                if (accessories.has("jetpack")) jetpack = color(accessories, "jetpack", Color.parseColor("#546e7a"));
                if (accessories.has("halo_sinaptico")) synapticHalo = color(accessories, "halo_sinaptico", Color.parseColor("#00f5d4"));
                if (accessories.has("oculos_neural")) neuralVisor = color(accessories, "oculos_neural", Color.parseColor("#7c4dff"));
                if (accessories.has("coroa_quantica")) quantumCrown = color(accessories, "coroa_quantica", Color.parseColor("#00e5ff"));
                if (accessories.has("asas_fotonicas")) photonicWings = color(accessories, "asas_fotonicas", Color.parseColor("#ff6ec7"));
                if (accessories.has("visor_holografico")) holoVisor = color(accessories, "visor_holografico", Color.parseColor("#18ffff"));
                if (accessories.has("colar_runico")) runicNecklace = color(accessories, "colar_runico", Color.parseColor("#ffd740"));
                if (accessories.has("aura_singularidade")) singularityAura = color(accessories, "aura_singularidade", Color.parseColor("#b388ff"));
                if (accessories.has("antena_cosmica")) cosmicAntenna = color(accessories, "antena_cosmica", Color.parseColor("#69f0ae"));
                if (accessories.has("colar_pizza")) pizzaNecklace = color(accessories, "colar_pizza", Color.parseColor("#ffb300"));
                if (accessories.has("juba_neon")) neonMane = color(accessories, "juba_neon", Color.parseColor("#00f0ff"));
                if (accessories.has("coleira_goodboy")) goodBoyCollar = color(accessories, "coleira_goodboy", Color.parseColor("#29b6f6"));
                if (accessories.has("chapeu_chef")) chefHat = color(accessories, "chapeu_chef", Color.parseColor("#f5f4ec"));
                if (accessories.has("chifres_dragao")) dragonHorns = color(accessories, "chifres_dragao", Color.parseColor("#d4eefc"));
            }
        }
        String inferred = pizzaNecklace != 0 ? "palacio"
                : neonMane != 0 ? "lupy"
                : goodBoyCollar != 0 ? "dokkie"
                : chefHat != 0 ? "delphy"
                : dragonHorns != 0 ? "luke"
                : "";
        String requested = data == null ? "palacio" : data.optString("arte", inferred);
        artId = resolveArtId(
                requested,
                tie != 0,
                helmet != 0,
                bow != 0,
                beard != 0,
                sash != 0,
                pizzaNecklace != 0,
                neonMane != 0,
                goodBoyCollar != 0,
                chefHat != 0,
                dragonHorns != 0,
                forceLayeredAccessories
        );
        skipTie = false;
        skipHelmet = false;
        skipBow = false;
        skipBeard = false;
        skipSash = false;
        skipPizzaNecklace = "palacio".equals(artId);
        skipNeonMane = "lupy".equals(artId);
        skipHeadset = "lupy".equals(artId);
        skipGoodBoyCollar = "dokkie".equals(artId) || "luke".equals(artId);
        skipChefHat = "delphy".equals(artId);
        skipDragonHorns = "luke".equals(artId);
        skipWings = "luke".equals(artId);
        PetArt.RigParts cachedRig = PetArt.getCachedRig(artId);
        rigParts = cachedRig;
        boolean rigReady = cachedRig != null && cachedRig.isComplete();
        detailed = rigReady ? null : PetArt.getCached(artId, frame);
        if (artId != null && !artId.isEmpty() && !rigReady) {
            final int gen = ++artGeneration;
            final String reqArt = artId;
            final int reqFrame = frame;
            PetArt.loadRigAsync(getContext(), reqArt, rig -> {
                if (artGeneration == gen) {
                    rigParts = rig;
                    if ((rig == null || !rig.isComplete()) && detailed == null) {
                        PetArt.loadAsync(getContext(), reqArt, reqFrame, bmp -> {
                            if (artGeneration == gen) {
                                detailed = bmp;
                                invalidate();
                            }
                        });
                    }
                    invalidate();
                }
            });
        }
        invalidate();
    }

    private int color(JSONObject d, String key, int fallback) {
        try {
            String value = d.optString(key);
            return value.matches("#[0-9a-fA-F]{6}") ? Color.parseColor(value) : fallback;
        } catch (Exception e) {
            return fallback;
        }
    }

    public void face(JSONObject data, boolean caring) {
        caressing = caring;
        if (data != null)
            face((float) data.optDouble("w", 30), (float) data.optDouble("h", 40), (float) data.optDouble("inner", .14),
                    (float) data.optDouble("outer", 0), (float) data.optDouble("smile", 0), (float) data.optDouble("dy", 0), caring);
        else face(30f, 40f, .14f, 0f, 0f, 0f, caring);
    }

    public void face(float w, float h, float inner, float outer, float smile, float dy, boolean caring) {
        caressing = caring;
        target[0] = w;
        target[1] = h;
        target[2] = inner;
        target[3] = outer;
        target[4] = smile;
        target[5] = dy;
    }

    @Override protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        long now = SystemClock.uptimeMillis();
        float dt = previous == 0 ? .033f : Math.min(.1f, (now - previous) / 1000f);
        previous = now;
        float k = 1 - (float) Math.exp(-dt / .12);
        for (int i = 0; i < shape.length; i++) shape[i] += (target[i] - shape[i]) * k;

        if (grounded && Math.abs(walkSpeed) > 6f && !notebook && !corner && !waitingUser) {
            walkPhase += Math.abs(walkSpeed) * dt * 0.085f;
        }

        float scale = Math.min(getWidth() / 176f, getHeight() / 186f);
        canvas.save();
        canvas.translate(getWidth() / 2f, getHeight() / 2f + 2f * scale);
        canvas.scale(scale, scale);

        float portalScale = 1f;
        float portalSpin = 0f;
        if (now < portalUntil) {
            float frac = Math.max(0f, Math.min(1f, (portalUntil - now) / (float) portalDurationMs));
            float prog = 1f - frac;
            portalScale = portalOut ? Math.max(0.1f, 1f - prog) : Math.max(0.1f, prog);
            portalSpin = prog * 540f;
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(3f);
            for (int r = 0; r < 3; r++) {
                p.setColor(r % 2 == 0 ? Color.argb((int) (200 * frac), 0, 229, 255) : Color.argb((int) (180 * frac), 179, 136, 255));
                float rad = 32f + r * 16f + (float) Math.sin(now / 120.0 + r) * 5f;
                canvas.drawOval(-rad, -rad * 0.78f, rad, rad * 0.78f, p);
            }
            p.setStyle(Paint.Style.FILL);
        }

        boolean dancing = now < danceUntil;
        boolean ninja = now < ninjaUntil;
        boolean dramatic = now < dramaUntil;
        boolean ninjaFaded = false;
        boolean hasLiving = livingAnim != null && !livingAnim.isEmpty() && now < livingAnimUntil;
        float animProg = hasLiving ? Math.max(0f, Math.min(1f, (now - livingAnimStart) / (float) Math.max(200L, livingAnimUntil - livingAnimStart))) : 0f;
        float relax = Math.min(1f, dt * 11f);
        squashX += (1f - squashX) * relax;
        squashY += (1f - squashY) * relax;
        float breath = (float) Math.sin(now / 1000.0 * (emotion.equals("dormindo") ? 1.5 : 2.4));
        float sx = squashX * (1f - (emotion.equals("dormindo") ? 0.016f : 0.010f) * breath);
        float sy = squashY * (1f + (emotion.equals("dormindo") ? 0.018f : 0.012f) * breath);
        float extraAngle = 0f;
        float extraY = 0f;
        int winkSide = 0;
        float blush = caressing ? 0.85f
                : ("envergonhado".equals(emotion) ? 0.95f
                : ("apaixonado".equals(emotion) ? 0.78f
                : ("feliz".equals(emotion) ? 0.45f : 0f)));
        boolean starEyes = "empolgado".equals(emotion) || "inspirado".equals(emotion);
        float purrGlow = (caressing || "apaixonado".equals(emotion)) ? (0.35f + 0.25f * (float) Math.sin(now / 180.0)) : 0f;
        float yawn = 0f;
        String badgeGlyph = "assustado".equals(emotion) ? "!" : ("confuso".equals(emotion) ? "?" : ("inspirado".equals(emotion) ? "✦" : ""));

        if (dancing) {
            if (now - lastDanceNoteAt >= 280L) {
                lastDanceNoteAt = now;
                post(() -> emitParticles("notes", 1));
            }
        } else if (dramatic) {
            extraAngle = 180f - bodyAngle;
        } else if (ninja) {
            long left = ninjaUntil - now;
            ninjaFaded = left > 1400 && left < 2800;
            canvas.translate((float) Math.sin(now / 100.0) * 8f, 0);
        } else if (hasLiving) {
            float bell = (float) Math.sin(animProg * Math.PI);
            if ("stretch_yawn".equals(livingAnim)) {
                sx *= 1f - 0.05f * bell;
                sy *= 1f + 0.07f * bell;
                yawn = bell;
            } else if ("wave_hello".equals(livingAnim)) {
                if (animProg > 0.25f && animProg < 0.72f) winkSide = 1;
                blush = Math.max(blush, 0.55f * bell);
            } else if ("wiggle_excite".equals(livingAnim)) {
                float w = (float) Math.sin(animProg * Math.PI * 10.0);
                sx *= 1f + 0.05f * w * bell;
                sy *= 1f - 0.05f * w * bell;
                starEyes = true;
            } else if ("celebrate".equals(livingAnim)) {
                extraAngle += animProg * 360f * livingAnimDir;
                extraY -= bell * 18f;
                starEyes = true;
                blush = 0.75f;
            } else if ("curious_tilt".equals(livingAnim)) {
                badgeGlyph = "?";
            } else if ("joy_bounce".equals(livingAnim)) {
                float hop = (float) Math.abs(Math.sin(animProg * Math.PI * 3.0));
                sx *= 1f - 0.05f * hop;
                sy *= 1f + 0.06f * hop;
                starEyes = true;
                blush = 0.75f;
            } else if ("purr_glow".equals(livingAnim)) {
                purrGlow = 0.5f + 0.5f * (float) Math.sin(now / 150.0) * bell;
                blush = Math.max(blush, 0.95f * bell);
            }
        }
        int ninjaLayer = ninjaFaded ? canvas.saveLayerAlpha(-120, -120, 120, 120, 56) : -1;
        canvas.translate(0, extraY);
        canvas.rotate(bodyAngle + portalSpin + extraAngle);
        canvas.scale(portalScale * sx, portalScale * sy);

        float nowSec = now / 1000f;
        boolean flyingNow = jetpackThrust > 0.05f;
        boolean canWalkNow = grounded && !flyingNow && !held && !waitingUser && !(sitting || notebook);
        float targetWalkBlend = canWalkNow ? Math.max(0f, Math.min(1f, (Math.abs(walkSpeed) - 4f) / 36f)) : 0f;
        float blendRate = targetWalkBlend > walkBlend ? 10.5f : 8.0f;
        walkBlend += (targetWalkBlend - walkBlend) * Math.min(1f, dt * blendRate);
        if (walkBlend < 0.005f && targetWalkBlend == 0f) walkBlend = 0f;
        String faceEmo = dramatic ? "drama_morto" : (dancing ? "feliz" : emotion);
        boolean happyClosed = caressing || (hasLiving && ("stretch_yawn".equals(livingAnim) || "purr_glow".equals(livingAnim)));
        computeFullbodyPose(
                poseBuf, nowSec, faceEmo, walkSpeed, walkPhase, walkBlend, grounded, flyingNow, held,
                dancing, waitingUser, sitting || notebook, speaking, happyClosed,
                hasLiving ? livingAnim : "", animProg, livingAnimDir, audioGroove, audioBeat
        );

        if (purrGlow > 0.02f) {
            p.setStyle(Paint.Style.FILL);
            p.setShader(null);
            p.setColor(Color.argb(Math.min(130, (int) (45 + 75 * purrGlow)), 255, 128, 171));
            float rGlow = 68f + 8f * purrGlow;
            canvas.drawOval(-rGlow, -rGlow * 0.88f, rGlow, rGlow * 0.88f, p);
        }
        if (starFxEnabled) {
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.argb(190, 255, 241, 118));
            for (int sIdx = 0; sIdx < 4; sIdx++) {
                double aSt = (now / 1100.0) + sIdx * (Math.PI / 2.0);
                float sxp = (float) Math.cos(aSt) * 72f;
                float syp = (float) Math.sin(aSt) * 64f;
                canvas.drawCircle(sxp, syp, 2.6f, p);
            }
        }
        if (neonAura != 0) drawNeonAura(canvas);
        if (singularityAura != 0) drawSingularityAura(canvas);

        boolean hasRig = rigParts != null && rigParts.isComplete();
        boolean hasDetailed = hasRig || detailed != null;
        float blink = now % 4800 < 110 ? .08f : 1f;
        if (hasRig) {
            drawOrganicFullbodyRig(
                    canvas, artId, rigParts, poseBuf, now, blink, faceEmo,
                    happyClosed, winkSide, blush, starEyes, yawn, speaking, nowSec
            );
        } else if (detailed != null) {
            drawFurryTail(canvas, artId, poseBuf, nowSec);
            p.setShader(null);
            p.setAlpha(255);
            canvas.save();
            canvas.translate(poseBuf[0], poseBuf[1]);
            canvas.rotate(poseBuf[2]);
            drawBackAccessories(canvas, now, skipWings);
            canvas.drawBitmap(detailed, null, detailedDst, p);
            drawCollarAccessories(canvas, artId, true);
            drawOrganicFurryOverlay(canvas, artId, blink, faceEmo, happyClosed, winkSide, blush, starEyes, yawn, speaking, nowSec);
            drawHeadAccessoriesOnly(canvas, true);
            canvas.restore();
        } else {
            drawOrganicFurryVector(
                    canvas, poseBuf, now, blink, faceEmo, happyClosed, winkSide,
                    blush, starEyes, yawn, speaking, nowSec
            );
        }

        p.setStyle(Paint.Style.FILL);
        if (notebook) {
            int nbShell = "cyberpunk".equals(notebookTheme) ? Color.rgb(35, 25, 66)
                    : "retro".equals(notebookTheme) ? Color.rgb(28, 43, 30)
                    : "gold".equals(notebookTheme) ? Color.rgb(140, 109, 31)
                    : "pastel".equals(notebookTheme) ? Color.rgb(126, 107, 196)
                    : "aurora".equals(notebookTheme) ? Color.rgb(20, 58, 77)
                    : "vaporwave".equals(notebookTheme) ? Color.rgb(74, 25, 66)
                    : Color.rgb(95, 110, 103);
            int nbAccent = "cyberpunk".equals(notebookTheme) ? Color.rgb(0, 229, 255)
                    : "retro".equals(notebookTheme) ? Color.rgb(140, 255, 102)
                    : "gold".equals(notebookTheme) ? Color.rgb(255, 213, 79)
                    : "pastel".equals(notebookTheme) ? Color.rgb(255, 158, 187)
                    : "aurora".equals(notebookTheme) ? Color.rgb(100, 255, 218)
                    : "vaporwave".equals(notebookTheme) ? Color.rgb(255, 113, 206)
                    : Color.rgb(99, 229, 111);
            int nbBase = "cyberpunk".equals(notebookTheme) ? Color.rgb(255, 42, 133)
                    : "gold".equals(notebookTheme) ? Color.rgb(243, 217, 139)
                    : "aurora".equals(notebookTheme) ? Color.rgb(178, 235, 242)
                    : "vaporwave".equals(notebookTheme) ? Color.rgb(1, 205, 254)
                    : Color.rgb(160, 179, 164);
            p.setColor(nbShell);
            canvas.drawRoundRect(-42, 16, 42, 49, 4, 4, p);
            p.setColor(Color.rgb(16, 24, 19));
            canvas.drawRoundRect(-38, 20, 38, 45, 3, 3, p);
            p.setColor(nbAccent);
            if (notebookApp != null && !notebookApp.isEmpty()) {
                p.setTextSize(8f);
                p.setTextAlign(Paint.Align.CENTER);
                canvas.drawText(notebookApp, 0, 35, p);
                p.setTextAlign(Paint.Align.LEFT);
            } else {
                canvas.drawCircle(0, 32, 4, p);
            }
            p.setColor(nbBase);
            canvas.drawRoundRect(-48, 47, 48, 52, 3, 3, p);
        }
        if (weatherFxEnabled && weatherFx != null && !weatherFx.isEmpty()) {
            drawWeatherFx(canvas, now);
        }
        if (corner) {
            p.setColor(frame);
            p.setTextSize(10);
            p.setTypeface(mediumTypeface);
            canvas.drawText("CANTINHO", -25, -52, p);
        }
        if (badgeGlyph != null && !badgeGlyph.isEmpty()) {
            p.setColor("?".equals(badgeGlyph) ? Color.rgb(255, 213, 79) : Color.rgb(255, 82, 82));
            p.setTextSize(16f);
            p.setTypeface(mediumTypeface);
            canvas.drawText(badgeGlyph, 32f, -72f + (float) Math.sin(now / 180.0) * 3f, p);
        }
        if (dayNightEnabled && !hasDetailed) {
            if (cachedHourAtMs == 0L || now - cachedHourAtMs > 60000L) {
                cachedHour = Calendar.getInstance().get(Calendar.HOUR_OF_DAY);
                cachedHourAtMs = now;
            }
            if (cachedHour >= 20 || cachedHour < 6) {
                p.setColor(Color.argb(24, 30, 56, 120));
                canvas.drawOval(-64, -60, 64, 60, p);
            }
        }
        if (emotion.equals("dormindo")) {
            for (int i = 0; i < 3; i++) {
                float t = ((now / 2500f) + i / 3f) % 1;
                p.setColor(eye);
                p.setAlpha((int) (255 * Math.min(1, t * 5) * Math.pow(1 - t, .6)));
                p.setTextSize(8 + 9 * t);
                canvas.drawText("Z", 38 + 25 * t, -38 - 17 * t, p);
            }
            p.setAlpha(255);
        }

        if (!particles.isEmpty()) {
            for (int i = particles.size() - 1; i >= 0; i--) {
                Particle pt = particles.get(i);
                pt.x += pt.vx * dt;
                pt.y += pt.vy * dt;
                if ("confetti".equals(pt.kind)) pt.vy += 155f * dt;
                pt.age += dt;
                if (pt.age >= pt.life) {
                    particles.remove(i);
                    continue;
                }
                int alpha = (int) (255 * Math.max(0f, 1f - pt.age / pt.life));
                p.setColor(Color.argb(alpha, Color.red(pt.color), Color.green(pt.color), Color.blue(pt.color)));
                if ("hearts".equals(pt.kind)) {
                    p.setTextSize(12);
                    canvas.drawText("♥", pt.x, pt.y, p);
                } else if ("stars".equals(pt.kind)) {
                    p.setTextSize(12);
                    canvas.drawText("★", pt.x, pt.y, p);
                } else if ("notes".equals(pt.kind)) {
                    p.setTextSize(13);
                    canvas.drawText("♪", pt.x, pt.y, p);
                } else if ("confetti".equals(pt.kind)) {
                    canvas.drawRect(pt.x - 3.5f, pt.y - 2.2f, pt.x + 3.5f, pt.y + 2.2f, p);
                } else if ("smoke".equals(pt.kind)) {
                    canvas.drawCircle(pt.x, pt.y, 6f, p);
                } else if ("flame".equals(pt.kind)) {
                    canvas.drawCircle(pt.x, pt.y, 4.4f, p);
                } else {
                    canvas.drawCircle(pt.x, pt.y, 3.2f, p);
                }
            }
            p.setAlpha(255);
        }

        if (ninjaLayer >= 0) canvas.restoreToCount(ninjaLayer);
        canvas.restore();
        boolean weatherAnimated = weatherFxEnabled && ("rain".equals(weatherFx) || "storm".equals(weatherFx)
                || "hot".equals(weatherFx) || "cold".equals(weatherFx));
        boolean activeAnim = now < portalUntil || now < danceUntil || now < ninjaUntil || now < dramaUntil
                || hasLiving || jetpackThrust > 0.05f || weatherAnimated || starFxEnabled;
        if ((autoAnimate || !particles.isEmpty() || activeAnim) && isShown()) {
            long delay = (!particles.isEmpty() || activeAnim) ? 33 : (emotion.equals("dormindo") ? 180 : 66);
            postInvalidateDelayed(delay);
        }
    }

    private void drawWeatherFx(Canvas c, long now) {
        float t = now / 1000f;
        if ("rain".equals(weatherFx) || "storm".equals(weatherFx)) {
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.8f);
            p.setColor("storm".equals(weatherFx) ? Color.argb(200, 144, 202, 249) : Color.argb(195, 79, 195, 247));
            for (int i = 0; i < 7; i++) {
                float rx = -60f + ((i * 22f + t * 28f) % 120f);
                float ry = -55f + ((i * 23f + t * 130f) % 105f);
                c.drawLine(rx, ry, rx - 4f, ry + 10f, p);
            }
            if (hasUmbrella) {
                p.setColor(Color.rgb(236, 239, 241));
                c.drawLine(0f, -64f, 0f, -44f, p);
                p.setStyle(Paint.Style.FILL);
                p.setColor("storm".equals(weatherFx) ? Color.rgb(126, 87, 194) : Color.rgb(41, 182, 246));
                c.drawArc(-38f, -80f, 38f, -44f, 180f, 180f, true, p);
            }
            p.setStyle(Paint.Style.FILL);
        } else if ("hot".equals(weatherFx)) {
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.argb(220, 255, 213, 79));
            c.drawCircle(52f, -44f, 8f, p);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.8f);
            p.setColor(Color.argb(220, 255, 179, 0));
            for (int k = 0; k < 6; k++) {
                double ang = t * 0.8 + k * (Math.PI / 3.0);
                c.drawLine(52f + (float) Math.cos(ang) * 10f, -44f + (float) Math.sin(ang) * 10f,
                        52f + (float) Math.cos(ang) * 14f, -44f + (float) Math.sin(ang) * 14f, p);
            }
            p.setStyle(Paint.Style.FILL);
        } else if ("cold".equals(weatherFx)) {
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.argb(215, 225, 245, 254));
            for (int i = 0; i < 6; i++) {
                float sx = -54f + ((i * 23f + (float) Math.sin(t * 1.4 + i) * 10f) % 108f);
                float sy = -52f + ((i * 21f + t * 34f) % 98f);
                c.drawCircle(sx, sy, 2.5f, p);
            }
        } else if ("night".equals(weatherFx)) {
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.argb(210, 255, 241, 118));
            p.setTextSize(11f);
            c.drawText("✦", 46f, -40f, p);
        }
    }

    private void drawNeonAura(Canvas c) {
        p.setStyle(Paint.Style.STROKE);
        int[] alphas = {55, 95, 155};
        float[] expands = {12f, 8f, 4f};
        float[] widths = {6f, 4f, 2.5f};
        for (int i = 0; i < 3; i++) {
            float rx = 56f + expands[i];
            float ry = 75f + expands[i];
            p.setColor(Color.argb(alphas[i], Color.red(neonAura), Color.green(neonAura), Color.blue(neonAura)));
            p.setStrokeWidth(widths[i]);
            c.drawOval(-rx, -6f - ry, rx, -6f + ry, p);
        }
        p.setStyle(Paint.Style.FILL);
    }

    private void drawSingularityAura(Canvas c) {
        p.setStyle(Paint.Style.STROKE);
        for (int i = 0; i < 3; i++) {
            float exp = 16f - i * 5.5f;
            float rx = 62.7f + exp;
            float ry = 80.4f + exp;
            p.setColor(Color.argb(48 + i * 55, Color.red(singularityAura), Color.green(singularityAura), Color.blue(singularityAura)));
            p.setStrokeWidth(7f - i * 2.2f);
            c.drawOval(-rx, -6f - ry, rx, -6f + ry, p);
        }
        p.setStyle(Paint.Style.FILL);
    }

    private void drawPhotonicWings(Canvas c) {
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.argb(185, Color.red(photonicWings), Color.green(photonicWings), Color.blue(photonicWings)));
        for (int side : eyeSides) {
            tmpPath.reset();
            tmpPath.moveTo(side * 18f, -10f);
            tmpPath.lineTo(side * 72f, -32f);
            tmpPath.lineTo(side * 62f, -2f);
            tmpPath.lineTo(side * 70f, 14f);
            tmpPath.lineTo(side * 20f, 18f);
            tmpPath.close();
            c.drawPath(tmpPath, p);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(Color.WHITE);
            p.setStrokeWidth(1.5f);
            c.drawPath(tmpPath, p);
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.argb(185, Color.red(photonicWings), Color.green(photonicWings), Color.blue(photonicWings)));
        }
    }

    private void drawHoloVisor(Canvas c) {
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.argb(95, Color.red(holoVisor), Color.green(holoVisor), Color.blue(holoVisor)));
        c.drawRoundRect(-38f, -12f, 38f, 12f, 9f, 9f, p);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(2.0f);
        p.setColor(mix(holoVisor, Color.WHITE, .28f));
        c.drawRoundRect(-38f, -12f, 38f, 12f, 9f, 9f, p);
        p.setColor(Color.WHITE);
        p.setStrokeWidth(1.4f);
        c.drawLine(-30f, -3f, 30f, -3f, p);
        c.drawLine(-18f, 4f, 18f, 4f, p);
        p.setStyle(Paint.Style.FILL);
    }

    private void drawRunicNecklace(Canvas c) {
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(2.2f);
        p.setColor(runicNecklace);
        c.drawArc(-24f, -10f, 24f, 12f, 20f, 140f, false, p);
        tmpPath.reset();
        tmpPath.moveTo(0f, 8f);
        tmpPath.lineTo(5.5f, 15.5f);
        tmpPath.lineTo(0f, 23f);
        tmpPath.lineTo(-5.5f, 15.5f);
        tmpPath.close();
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.parseColor("#00e5ff"));
        c.drawPath(tmpPath, p);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(1.4f);
        p.setColor(runicNecklace);
        c.drawPath(tmpPath, p);
        p.setStyle(Paint.Style.FILL);
    }

    private void drawQuantumCrown(Canvas c) {
        p.setStyle(Paint.Style.FILL);
        p.setColor(quantumCrown);
        tmpPath.reset();
        tmpPath.moveTo(-26f, -46f);
        tmpPath.lineTo(-30f, -68f);
        tmpPath.lineTo(-14f, -56f);
        tmpPath.lineTo(0f, -74f);
        tmpPath.lineTo(14f, -56f);
        tmpPath.lineTo(30f, -68f);
        tmpPath.lineTo(26f, -46f);
        tmpPath.close();
        c.drawPath(tmpPath, p);
        p.setColor(Color.WHITE);
        c.drawCircle(0f, -59f, 3.8f, p);
    }

    private void drawCosmicAntenna(Canvas c) {
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(3f);
        p.setColor(cosmicAntenna);
        c.drawLine(0f, -38f, 0f, -66f, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.WHITE);
        c.drawCircle(0f, -69f, 5.6f, p);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(2.2f);
        p.setColor(cosmicAntenna);
        c.drawCircle(0f, -69f, 5.6f, p);
        p.setStyle(Paint.Style.FILL);
    }

    private void drawGlasses(Canvas c) {
        int glassFill = Color.argb(28, Color.red(glasses), Color.green(glasses), Color.blue(glasses));
        for (int side : exhaustSides) {
            float l = side * 19f - 14f, t = -11f, r = side * 19f + 14f, b = 11f;
            p.setStyle(Paint.Style.FILL);
            p.setColor(glassFill);
            c.drawRoundRect(l, t, r, b, 8f, 8f, p);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(glasses);
            p.setStrokeWidth(2.2f);
            c.drawRoundRect(l, t, r, b, 8f, 8f, p);
            p.setStrokeWidth(3.6f);
            c.drawLine(l + 4f, t, r - 4f, t, p);
        }
        p.setStyle(Paint.Style.STROKE);
        p.setColor(glasses);
        p.setStrokeWidth(2.6f);
        c.drawLine(-5f, -2f, 5f, -2f, p);
        p.setStyle(Paint.Style.FILL);
    }

    private void drawShades(Canvas c) {
        for (int side : exhaustSides) {
            float l = side * 19f - 15f, t = -11f, r = side * 19f + 15f, b = 11f;
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.argb(218, Color.red(shades), Color.green(shades), Color.blue(shades)));
            c.drawRoundRect(l, t, r, b, 7f, 7f, p);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(Color.rgb(207, 216, 220));
            p.setStrokeWidth(2.0f);
            c.drawRoundRect(l, t, r, b, 7f, 7f, p);
            p.setColor(Color.argb(95, 255, 255, 255));
            p.setStrokeWidth(2.2f);
            c.drawLine(l + 5f, t + 5f, l + 14f, t + 14f, p);
        }
        p.setColor(Color.rgb(207, 216, 220));
        p.setStrokeWidth(2.8f);
        c.drawLine(-4f, -3f, 4f, -3f, p);
        p.setStyle(Paint.Style.FILL);
    }

    private void drawHeadset(Canvas c, String id) {
        float[] er = furryEarRig(id);
        float ex = er[0], ey = er[1], ang = er[2], ew = er[3], eh = er[4], by = er[5];
        double radL = Math.toRadians(-ang);
        double radR = Math.toRadians(ang);
        float lx0 = ew * 0.24f, ly0 = -eh * 0.26f;
        float lhX = -ex + (float) (lx0 * Math.cos(radL) - ly0 * Math.sin(radL));
        float lhY = ey + (float) (lx0 * Math.sin(radL) + ly0 * Math.cos(radL));
        float rx0 = -ew * 0.24f, ry0 = -eh * 0.26f;
        float rhX = ex + (float) (rx0 * Math.cos(radR) - ry0 * Math.sin(radR));
        float rhY = ey + (float) (rx0 * Math.sin(radR) + ry0 * Math.cos(radR));
        float midY = (lhY + rhY) * 0.5f;
        float ctrlY = by - Math.max(2.2f, (midY - by) * 0.42f);

        Paint.Cap prevCap = p.getStrokeCap();
        p.setStrokeCap(Paint.Cap.ROUND);
        p.setStyle(Paint.Style.STROKE);

        tmpPath.reset();
        tmpPath.moveTo(lhX, lhY);
        tmpPath.cubicTo(lhX * 0.62f, ctrlY, rhX * 0.62f, ctrlY, rhX, rhY);
        p.setColor(Color.rgb(17, 23, 27));
        p.setStrokeWidth(6.2f);
        c.drawPath(tmpPath, p);
        p.setColor(Color.rgb(38, 50, 56));
        p.setStrokeWidth(4.2f);
        c.drawPath(tmpPath, p);
        p.setColor(headset);
        p.setStrokeWidth(1.9f);
        c.drawPath(tmpPath, p);

        float padY = by + 1.5f;
        tmpPath.reset();
        tmpPath.moveTo(-ex * 0.34f, padY + 1.3f);
        tmpPath.quadTo(0f, padY - 0.9f, ex * 0.34f, padY + 1.3f);
        p.setColor(Color.rgb(21, 29, 35));
        p.setStrokeWidth(2.8f);
        c.drawPath(tmpPath, p);

        int ledLight = mix(headset, Color.WHITE, 0.24f);
        int ledGlow = Color.argb(95, Color.red(headset), Color.green(headset), Color.blue(headset));

        for (int side : exhaustSides) {
            c.save();
            c.translate(side * ex, ey);
            c.rotate(side * ang);

            float yokeX = side > 0 ? -ew * 0.30f : ew * 0.30f;
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.rgb(69, 90, 100));
            c.drawRoundRect(yokeX - 2.2f, -eh * 0.40f, yokeX + 2.2f, -eh * 0.40f + 6.2f, 1.8f, 1.8f, p);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(Color.rgb(16, 22, 26));
            p.setStrokeWidth(1.3f);
            c.drawRoundRect(yokeX - 2.2f, -eh * 0.40f, yokeX + 2.2f, -eh * 0.40f + 6.2f, 1.8f, 1.8f, p);

            float cushL = side > 0 ? -ew * 0.60f : -ew * 0.34f;
            float cushR = cushL + ew * 0.94f;
            float cushT = -eh * 0.50f, cushB = eh * 0.50f;
            float cushRad = ew * 0.44f;
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.rgb(22, 30, 36));
            c.drawRoundRect(cushL, cushT, cushR, cushB, cushRad, cushRad, p);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(Color.rgb(14, 20, 24));
            p.setStrokeWidth(1.8f);
            c.drawRoundRect(cushL, cushT, cushR, cushB, cushRad, cushRad, p);

            float shL = side > 0 ? -ew * 0.28f : -ew * 0.56f;
            float shR = shL + ew * 0.84f;
            float shT = -eh * 0.45f, shB = eh * 0.45f;
            float shRad = ew * 0.38f;
            p.setStyle(Paint.Style.FILL);
            p.setShader(new LinearGradient(shL, shT, shR, shB, Color.rgb(61, 79, 88), Color.rgb(22, 31, 36), Shader.TileMode.CLAMP));
            c.drawRoundRect(shL, shT, shR, shB, shRad, shRad, p);
            p.setShader(null);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(Color.rgb(16, 22, 26));
            p.setStrokeWidth(1.4f);
            c.drawRoundRect(shL, shT, shR, shB, shRad, shRad, p);

            p.setColor(headset);
            p.setStrokeWidth(1.8f);
            c.drawRoundRect(shL + 1.3f, shT + 1.3f, shR - 1.3f, shB - 1.3f, ew * 0.32f, ew * 0.32f, p);

            float shCx = (shL + shR) * 0.5f;
            float ledX = shCx + side * 0.7f;
            p.setColor(ledGlow);
            p.setStrokeWidth(3.4f);
            c.drawLine(ledX, -eh * 0.16f, ledX, eh * 0.16f, p);
            p.setColor(ledLight);
            p.setStrokeWidth(1.4f);
            c.drawLine(ledX, -eh * 0.16f, ledX, eh * 0.16f, p);

            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.argb(120, 255, 255, 255));
            c.drawOval(shCx - side * 1.1f - 1.3f, -eh * 0.24f - 2.0f, shCx - side * 1.1f + 1.3f, -eh * 0.24f + 2.0f, p);

            c.restore();
        }
        p.setStrokeCap(prevCap);
        p.setStyle(Paint.Style.FILL);
    }

    private void drawNeonManeEars(Canvas c, String id) {
        float[] er = furryEarRig(id);
        float ex = er[0], ey = er[1], ang = er[2], ew = er[3] * 0.72f, eh = er[4] * 0.78f;
        float rad = ew * 0.36f;
        for (int side : exhaustSides) {
            c.save();
            c.translate(side * ex, ey);
            c.rotate(side * ang);
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.rgb(38, 50, 56));
            c.drawRoundRect(-ew * 0.5f, -eh * 0.5f, ew * 0.5f, eh * 0.5f, rad, rad, p);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(neonMane);
            p.setStrokeWidth(1.8f);
            c.drawRoundRect(-ew * 0.5f, -eh * 0.5f, ew * 0.5f, eh * 0.5f, rad, rad, p);
            c.restore();
        }
        p.setStyle(Paint.Style.FILL);
    }

    private void drawCrown(Canvas c) {
        Path poly = new Path();
        poly.moveTo(-24, -44);
        poly.lineTo(-28, -64);
        poly.lineTo(-11, -52);
        poly.lineTo(0, -68);
        poly.lineTo(11, -52);
        poly.lineTo(28, -64);
        poly.lineTo(24, -44);
        poly.close();
        p.setStyle(Paint.Style.FILL);
        p.setShader(new LinearGradient(0, -68, 0, -44, mix(crown, Color.WHITE, .42f), shade(crown, .78f), Shader.TileMode.CLAMP));
        c.drawPath(poly, p);
        p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(shade(crown, 0.55f));
        p.setStrokeWidth(1.8f);
        c.drawPath(poly, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.rgb(229, 57, 53));
        c.drawCircle(0, -51, 3.4f, p);
        p.setColor(Color.argb(200, 255, 255, 255));
        c.drawCircle(-1f, -52.2f, 1.1f, p);
    }

    private void drawWizardHat(Canvas c) {
        p.setStyle(Paint.Style.FILL);
        p.setShader(new LinearGradient(-46, -52, 46, -38, mix(wizardHat, Color.WHITE, .28f), shade(wizardHat, .68f), Shader.TileMode.CLAMP));
        c.drawOval(-46, -52, 46, -38, p);
        Path cone = new Path();
        cone.moveTo(-28, -44);
        cone.lineTo(4, -84);
        cone.lineTo(26, -44);
        cone.close();
        p.setShader(new LinearGradient(-10, -84, 16, -44, mix(wizardHat, Color.WHITE, .36f), shade(wizardHat, .62f), Shader.TileMode.CLAMP));
        c.drawPath(cone, p);
        p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(shade(wizardHat, .45f));
        p.setStrokeWidth(1.5f);
        c.drawPath(cone, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.rgb(255, 213, 79));
        c.drawRoundRect(-26, -49, 26, -43, 2, 2, p);
        c.drawCircle(0, -64, 3.2f, p);
    }

    private void drawBow(Canvas c) {
        p.setStyle(Paint.Style.FILL);
        p.setShader(new LinearGradient(-44, -45, -12, -27, mix(bow, Color.WHITE, .35f), shade(bow, .72f), Shader.TileMode.CLAMP));
        tmpPath.reset();
        tmpPath.moveTo(-28, -36);
        tmpPath.lineTo(-44, -45);
        tmpPath.lineTo(-44, -27);
        tmpPath.close();
        tmpPath.moveTo(-28, -36);
        tmpPath.lineTo(-12, -45);
        tmpPath.lineTo(-12, -27);
        tmpPath.close();
        c.drawPath(tmpPath, p);
        p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(shade(bow, .52f));
        p.setStrokeWidth(1.5f);
        c.drawPath(tmpPath, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(mix(bow, Color.WHITE, .22f));
        c.drawCircle(-28, -36, 4.6f, p);
    }

    private void drawBeard(Canvas c) {
        p.setStyle(Paint.Style.FILL);
        p.setShader(new LinearGradient(0, 4, 0, 27, mix(beard, Color.WHITE, .25f), shade(beard, .78f), Shader.TileMode.CLAMP));
        tmpPath.reset();
        tmpPath.moveTo(-22, 4);
        tmpPath.quadTo(-18, 25, 0, 27);
        tmpPath.quadTo(18, 25, 22, 4);
        tmpPath.quadTo(10, 12, 0, 9);
        tmpPath.quadTo(-10, 12, -22, 4);
        tmpPath.close();
        c.drawPath(tmpPath, p);
        p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(shade(beard, .62f));
        p.setStrokeWidth(1.4f);
        c.drawPath(tmpPath, p);
        p.setStyle(Paint.Style.FILL);
    }

    private int mix(int a, int b, float t) {
        return Color.rgb(Math.round(Color.red(a) * (1 - t) + Color.red(b) * t), Math.round(Color.green(a) * (1 - t) + Color.green(b) * t), Math.round(Color.blue(a) * (1 - t) + Color.blue(b) * t));
    }

    private void drawSash(Canvas c) {
        c.save();
        cutPath.reset();
        cutPath.addRoundRect(-25, -2, 25, 50, 12, 12, Path.Direction.CW);
        c.clipPath(cutPath);
        p.setStyle(Paint.Style.FILL);
        p.setColor(sash);
        tmpPath.reset();
        tmpPath.moveTo(-28, -4); tmpPath.lineTo(-14, -4); tmpPath.lineTo(28, 34); tmpPath.lineTo(28, 48); tmpPath.close();
        c.drawPath(tmpPath, p);
        p.setColor(0xffefcd58);
        tmpPath.reset();
        tmpPath.moveTo(-24, -4); tmpPath.lineTo(-19, -4); tmpPath.lineTo(28, 39); tmpPath.lineTo(28, 44); tmpPath.close();
        c.drawPath(tmpPath, p);
        c.drawCircle(3, 19, 5.6f, p);
        p.setColor(0xff194c92);
        c.drawCircle(3, 19, 3.3f, p);
        c.restore();
    }

    private int shade(int color, float factor) {
        return Color.rgb(Math.round(Color.red(color) * factor), Math.round(Color.green(color) * factor), Math.round(Color.blue(color) * factor));
    }

    private void drawHelmet(Canvas c) {
        final int brass = Color.rgb(211, 180, 125), ivory = Color.rgb(234, 223, 195), outline = Color.rgb(48, 63, 68);
        tmpPath.reset();
        tmpPath.moveTo(-32, -38);
        tmpPath.cubicTo(-46, -35, -58, -45, -51, -60);
        tmpPath.cubicTo(-50, -50, -43, -45, -33, -47);
        tmpPath.close();
        for (int side : exhaustSides) {
            c.save(); c.scale(side, 1);
            p.setStyle(Paint.Style.FILL); p.setColor(ivory); c.drawPath(tmpPath, p);
            p.setStyle(Paint.Style.STROKE); p.setColor(outline); p.setStrokeWidth(1.5f); c.drawPath(tmpPath, p);
            c.restore();
        }
        tmpPath.reset();
        tmpPath.moveTo(-36, -34); tmpPath.cubicTo(-34, -50, -20, -61, 0, -60); tmpPath.cubicTo(20, -61, 34, -50, 36, -34);
        tmpPath.lineTo(36, -29); tmpPath.lineTo(-36, -29); tmpPath.close();
        p.setStyle(Paint.Style.FILL); p.setColor(helmet); c.drawPath(tmpPath, p);
        p.setStyle(Paint.Style.STROKE); p.setStrokeWidth(1.8f); p.setColor(outline); c.drawPath(tmpPath, p);
        p.setStyle(Paint.Style.FILL); p.setColor(brass); c.drawRoundRect(-38, -37, 38, -30, 3, 3, p);
        c.drawRoundRect(-3.5f, -60, 3.5f, -29, 2, 2, p);
    }

    private void drawTie(Canvas c) {
        p.setStyle(Paint.Style.FILL);
        p.setShader(new LinearGradient(0, 0, 0, 25, mix(tie, Color.WHITE, .32f), shade(tie, .66f), Shader.TileMode.CLAMP));
        tmpPath.reset();
        tmpPath.moveTo(-4.5f, 0f); tmpPath.lineTo(4.5f, 0f); tmpPath.lineTo(3.5f, 6f); tmpPath.lineTo(6.2f, 19f); tmpPath.lineTo(0f, 25f); tmpPath.lineTo(-6.2f, 19f); tmpPath.lineTo(-3.5f, 6f); tmpPath.close();
        c.drawPath(tmpPath, p);
        p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(shade(tie, .48f));
        p.setStrokeWidth(1.3f);
        c.drawPath(tmpPath, p);
        p.setStyle(Paint.Style.FILL);
    }

    private void drawCape(Canvas c) {
        p.setStyle(Paint.Style.FILL);
        p.setShader(new LinearGradient(0, -14, 0, 54, mix(cape, Color.WHITE, .22f), shade(cape, .58f), Shader.TileMode.CLAMP));
        tmpPath.reset();
        tmpPath.moveTo(-24, -14); tmpPath.lineTo(-54, 54); tmpPath.lineTo(0, 46); tmpPath.lineTo(54, 54); tmpPath.lineTo(24, -14); tmpPath.close();
        c.drawPath(tmpPath, p);
        p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(shade(cape, .45f));
        p.setStrokeWidth(1.5f);
        c.drawPath(tmpPath, p);
        p.setStyle(Paint.Style.FILL);
    }

    private void drawWings(Canvas c) {
        for (int side : exhaustSides) {
            p.setStyle(Paint.Style.FILL);
            p.setShader(new LinearGradient(side * 18, -28, side * 66, 18, mix(wings, Color.WHITE, .4f), shade(wings, .72f), Shader.TileMode.CLAMP));
            tmpPath.reset();
            tmpPath.moveTo(side * 18, -8); tmpPath.lineTo(side * 66, -28); tmpPath.lineTo(side * 58, 2); tmpPath.lineTo(side * 64, 16); tmpPath.lineTo(side * 20, 18); tmpPath.close();
            c.drawPath(tmpPath, p);
            p.setShader(null);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(shade(wings, .55f));
            p.setStrokeWidth(1.5f);
            c.drawPath(tmpPath, p);
        }
        p.setStyle(Paint.Style.FILL);
    }

    private void drawMustache(Canvas c) {
        for (int side : exhaustSides) {
            p.setStyle(Paint.Style.FILL);
            p.setShader(new LinearGradient(0, -11, side * 24, 5, mix(mustache, Color.WHITE, .24f), shade(mustache, .62f), Shader.TileMode.CLAMP));
            tmpPath.reset();
            tmpPath.moveTo(0, -6);
            tmpPath.cubicTo(side * 9, -11, side * 20, 0, side * 24, -7);
            tmpPath.cubicTo(side * 18, 5, side * 6, 2, 0, -2);
            tmpPath.close();
            c.drawPath(tmpPath, p);
            p.setShader(null);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(shade(mustache, .42f));
            p.setStrokeWidth(1.2f);
            c.drawPath(tmpPath, p);
        }
        p.setStyle(Paint.Style.FILL);
    }

    private void drawTopHat(Canvas c) {
        p.setStyle(Paint.Style.FILL);
        p.setShader(new LinearGradient(-25, -82, 25, -41, mix(topHat, Color.WHITE, .26f), shade(topHat, .55f), Shader.TileMode.CLAMP));
        c.drawRoundRect(-42, -50, 42, -41, 4, 4, p);
        c.drawRoundRect(-25, -82, 25, -48, 4, 4, p);
        p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(shade(topHat, .35f));
        p.setStrokeWidth(1.4f);
        c.drawRoundRect(-25, -82, 25, -48, 4, 4, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.rgb(229, 57, 53));
        c.drawRect(-24, -55, 24, -49, p);
    }

    private void drawPirateHat(Canvas c) {
        p.setStyle(Paint.Style.FILL);
        p.setShader(new LinearGradient(0, -74, 0, -40, mix(pirateHat, Color.WHITE, .24f), shade(pirateHat, .52f), Shader.TileMode.CLAMP));
        Path hat = new Path();
        hat.moveTo(-48, -40);
        hat.cubicTo(-34, -74, 34, -74, 48, -40);
        hat.close();
        c.drawPath(hat, p);
        p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(Color.rgb(255, 213, 79));
        p.setStrokeWidth(1.6f);
        c.drawPath(hat, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.WHITE);
        c.drawOval(-6, -61, 6, -51, p);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(2f);
        c.drawLine(-8, -48, 8, -54, p);
        c.drawLine(-8, -54, 8, -48, p);
        p.setStyle(Paint.Style.FILL);
    }

    private void drawJetpackHarness(Canvas c, long now) {
        float t = Math.max(0f, Math.min(1f, jetpackThrust));
        c.save();
        for (int side : exhaustSides) {
            tmpPath.reset();
            tmpPath.moveTo(side * 21.0f, 2.0f);
            tmpPath.quadTo(side * 15.5f, 14.0f, side * 5.2f, 22.0f);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeCap(Paint.Cap.ROUND);
            p.setColor(Color.rgb(17, 23, 27));
            p.setStrokeWidth(5.6f);
            c.drawPath(tmpPath, p);
            p.setColor(Color.rgb(38, 50, 56));
            p.setStrokeWidth(4.0f);
            c.drawPath(tmpPath, p);
            p.setColor(mix(jetpack, Color.WHITE, .28f));
            p.setStrokeWidth(1.0f);
            c.drawPath(tmpPath, p);
        }
        p.setStyle(Paint.Style.FILL);
        p.setShader(new LinearGradient(-6.8f, 17.8f, 6.8f, 26.4f, mix(jetpack, Color.WHITE, .36f), shade(jetpack, .52f), Shader.TileMode.CLAMP));
        c.drawRoundRect(-6.8f, 17.8f, 6.8f, 26.4f, 3.4f, 3.4f, p);
        p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(Color.rgb(20, 27, 31));
        p.setStrokeWidth(1.3f);
        c.drawRoundRect(-6.8f, 17.8f, 6.8f, 26.4f, 3.4f, 3.4f, p);

        p.setStyle(Paint.Style.FILL);
        float pulse = 0.5f + 0.5f * (float) Math.sin(now / 110.0);
        if (t > 0.05f) {
            p.setColor(Color.argb((int) (60 + 60 * t), 0, 229, 255));
            c.drawOval(-5.8f, 17.9f, 5.8f, 26.3f, p);
        }
        p.setColor(t > 0.05f ? Color.argb((int) (195 + 55 * pulse), 0, 229, 255) : Color.argb(165, 77, 208, 225));
        c.drawOval(-2.6f, 19.9f, 2.6f, 24.3f, p);
        p.setColor(Color.WHITE);
        c.drawCircle(-0.5f, 21.6f, 0.95f, p);
        c.restore();
    }

    private void drawJetpack(Canvas c, long now) {
        float t = Math.max(0f, Math.min(1f, jetpackThrust));
        float b = Math.max(0f, Math.min(1f, (t - 0.65f) / 0.35f));
        float vecAng = t > 0.05f ? Math.max(-16f, Math.min(16f, -walkSpeed * 0.044f)) : 0f;
        c.save();
        c.scale(0.84f, 0.84f);

        p.setStyle(Paint.Style.FILL);
        p.setShader(new LinearGradient(-30f, -24f, 30f, 22f, mix(jetpack, Color.WHITE, .36f), shade(jetpack, .48f), Shader.TileMode.CLAMP));
        c.drawRoundRect(-29f, -21f, 29f, 19f, 11f, 11f, p);
        p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(shade(jetpack, .34f));
        p.setStrokeWidth(1.6f);
        c.drawRoundRect(-29f, -21f, 29f, 19f, 11f, 11f, p);

        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.rgb(38, 50, 56));
        c.drawRoundRect(-22f, -15f, 22f, 13f, 7f, 7f, p);

        p.setStyle(Paint.Style.STROKE);
        p.setColor(Color.rgb(55, 71, 79));
        p.setStrokeWidth(3.2f);
        c.drawLine(-21f, -22f, -10f, -6f, p);
        c.drawLine(21f, -22f, 10f, -6f, p);

        p.setStyle(Paint.Style.FILL);
        float corePulse = 0.5f + 0.5f * (float) Math.sin(now / 95.0);
        if (t > 0.05f) {
            p.setColor(Color.argb((int) (75 + 65 * t), 0, 229, 255));
            c.drawCircle(0f, -1f, 12.5f + 4.5f * t, p);
        }
        p.setColor(t > 0.05f ? Color.argb((int) (195 + 55 * corePulse), 0, 229, 255) : Color.argb(165, 77, 208, 225));
        c.drawCircle(0f, -1f, 6.8f + 1.8f * t, p);
        p.setColor(Color.WHITE);
        c.drawCircle(0f, -1f, 3.3f + 0.6f * b, p);

        for (int side : exhaustSides) {
            float cx = side * 37.0f;
            c.save();
            c.translate(cx, 0f);
            c.rotate(vecAng * 0.52f);

            p.setStyle(Paint.Style.FILL);
            p.setColor(shade(jetpack, .70f));
            float sx = side > 0 ? -8.5f : -9.5f;
            c.drawRoundRect(sx, -12f, sx + 18f, 6f, 4f, 4f, p);

            tmpPath.reset();
            tmpPath.moveTo(side * 8.5f, -21f);
            tmpPath.quadTo(side * 24.5f, -8f, side * 25.5f, 10.5f);
            tmpPath.lineTo(side * 21f, 21.5f);
            tmpPath.quadTo(side * 14f, 19f, side * 8.5f, 16.5f);
            tmpPath.close();
            p.setShader(new LinearGradient(0f, -21f, side * 25.5f, 21.5f, Color.rgb(255, 158, 102), b > 0.3f ? Color.rgb(0, 229, 255) : Color.rgb(198, 60, 18), Shader.TileMode.CLAMP));
            c.drawPath(tmpPath, p);
            p.setShader(null);

            p.setShader(new LinearGradient(-12f, -32f, 12f, 28f, mix(jetpack, Color.WHITE, .48f), shade(jetpack, .48f), Shader.TileMode.CLAMP));
            c.drawRoundRect(-11.5f, -32f, 11.5f, 26f, 10.5f, 10.5f, p);
            p.setShader(null);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(shade(jetpack, .35f));
            p.setStrokeWidth(1.65f);
            c.drawRoundRect(-11.5f, -32f, 11.5f, 26f, 10.5f, 10.5f, p);

            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.rgb(28, 38, 43));
            c.drawRoundRect(-7.5f, -30f, 7.5f, -24.5f, 2.5f, 2.5f, p);
            p.setColor(Color.argb(155, 255, 255, 255));
            c.drawRoundRect(-7.2f, -22.5f, -3.4f, 11.5f, 1.9f, 1.9f, p);
            p.setColor(Color.rgb(255, 112, 67));
            c.drawRect(-10.5f, -15.5f, 10.5f, -10.7f, p);

            float barX = side * 3.0f - 2.0f;
            p.setColor(Color.argb(220, 12, 18, 22));
            c.drawRoundRect(barX, -6.5f, barX + 4.0f, 14.5f, 1.8f, 1.8f, p);
            p.setColor(t > 0.05f ? Color.rgb(0, 229, 255) : Color.rgb(77, 208, 225));
            c.drawRoundRect(barX + 0.6f, -4.5f, barX + 3.4f, 13.5f, 1.2f, 1.2f, p);

            tmpPath.reset();
            tmpPath.moveTo(-8.5f, 25f);
            tmpPath.lineTo(8.5f, 25f);
            tmpPath.lineTo(11.2f, 36.5f);
            tmpPath.lineTo(-11.2f, 36.5f);
            tmpPath.close();
            p.setColor(Color.rgb(38, 50, 56));
            c.drawPath(tmpPath, p);

            if (t > 0.05f) {
                c.save();
                c.translate(0f, 36.2f);
                c.rotate(vecAng * 0.45f);
                float flick = 1f + 0.14f * (float) Math.sin(now / 30.0 + side * 1.6);
                float outerLen = (24f + 32f * t + 12f * b) * flick;
                float midLen = outerLen * (0.74f + 0.08f * b);
                float innerLen = outerLen * (0.48f + 0.08f * b);

                p.setColor(b > 0.30f ? Color.argb((int) (72 + 58 * b), 0, 229, 255) : Color.argb((int) (58 + 50 * t), 255, 196, 88));
                c.drawOval(-(14.5f + 5.5f * t), outerLen * 0.32f - outerLen * 0.54f, 14.5f + 5.5f * t, outerLen * 0.32f + outerLen * 0.54f, p);

                tmpPath.reset();
                tmpPath.moveTo(-10.2f, 0f);
                tmpPath.cubicTo(-11f, outerLen * 0.34f, -4.6f, outerLen * 0.78f, 0f, outerLen);
                tmpPath.cubicTo(4.6f, outerLen * 0.78f, 11f, outerLen * 0.34f, 10.2f, 0f);
                tmpPath.close();
                p.setShader(new LinearGradient(0f, 0f, 0f, outerLen, Color.argb(252, 255, 245, 157), Color.argb(20, 255, 61, 0), Shader.TileMode.CLAMP));
                c.drawPath(tmpPath, p);

                tmpPath.reset();
                tmpPath.moveTo(-6.8f, 0f);
                tmpPath.cubicTo(-7.0f, midLen * 0.35f, -2.6f, midLen * 0.78f, 0f, midLen);
                tmpPath.cubicTo(2.6f, midLen * 0.78f, 7.0f, midLen * 0.35f, 6.8f, 0f);
                tmpPath.close();
                p.setShader(new LinearGradient(0f, 0f, 0f, midLen, Color.argb(250, 235, 252, 255), Color.argb(30, 0, 176, 255), Shader.TileMode.CLAMP));
                c.drawPath(tmpPath, p);
                p.setShader(null);

                tmpPath.reset();
                tmpPath.moveTo(-3.6f, 0f);
                tmpPath.quadTo(-2.5f, innerLen * 0.55f, 0f, innerLen);
                tmpPath.quadTo(2.5f, innerLen * 0.55f, 3.6f, 0f);
                tmpPath.close();
                p.setColor(Color.argb(250, 255, 255, 255));
                c.drawPath(tmpPath, p);
                c.restore();
            }
            c.restore();
        }
        c.restore();
        p.setStyle(Paint.Style.FILL);
    }

    private void drawNeuralVisor(Canvas c) {
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.argb(120, Color.red(neuralVisor), Color.green(neuralVisor), Color.blue(neuralVisor)));
        c.drawRoundRect(-36f, -12f, 36f, 12f, 10f, 10f, p);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(mix(neuralVisor, Color.WHITE, .28f));
        p.setStrokeWidth(2.2f);
        c.drawRoundRect(-36f, -12f, 36f, 12f, 10f, 10f, p);
        p.setColor(Color.argb(215, 0, 245, 212));
        p.setStrokeWidth(1.9f);
        c.drawLine(-29f, 0f, -8f, 0f, p);
        c.drawLine(8f, 0f, 29f, 0f, p);
        p.setStyle(Paint.Style.FILL);
        c.drawCircle(-34f, 0f, 3.0f, p);
        c.drawCircle(34f, 0f, 3.0f, p);
    }

    private void drawSynapticHalo(Canvas c) {
        p.setStyle(Paint.Style.STROKE);
        p.setColor(Color.argb(80, Color.red(synapticHalo), Color.green(synapticHalo), Color.blue(synapticHalo)));
        p.setStrokeWidth(7.5f);
        c.drawOval(-38f, -72f, 38f, -54f, p);
        p.setColor(mix(synapticHalo, Color.WHITE, .25f));
        p.setStrokeWidth(2.6f);
        c.drawOval(-38f, -72f, 38f, -54f, p);
        p.setStyle(Paint.Style.FILL);
        float[][] nodes = {{-34f, -63f}, {-16f, -71f}, {0f, -56f}, {16f, -71f}, {34f, -63f}};
        for (float[] nd : nodes) {
            p.setColor(synapticHalo);
            c.drawCircle(nd[0], nd[1], 4.0f, p);
            p.setColor(Color.WHITE);
            c.drawCircle(nd[0], nd[1], 1.7f, p);
        }
    }

    private void drawPizzaNecklace(Canvas c) {
        p.setStyle(Paint.Style.STROKE);
        p.setColor(Color.rgb(198, 40, 40));
        p.setStrokeWidth(2.2f);
        p.setStrokeCap(Paint.Cap.ROUND);
        c.drawArc(-24f, -10f, 24f, 12f, 20f, 140f, false, p);
        tmpPath.reset();
        tmpPath.moveTo(-8f, 10f);
        tmpPath.lineTo(8f, 10f);
        tmpPath.lineTo(0f, 27f);
        tmpPath.close();
        p.setStyle(Paint.Style.FILL);
        p.setColor(pizzaNecklace);
        c.drawPath(tmpPath, p);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(Color.rgb(141, 78, 21));
        p.setStrokeWidth(1.5f);
        c.drawPath(tmpPath, p);
        p.setColor(Color.rgb(217, 130, 43));
        p.setStrokeWidth(2.6f);
        c.drawLine(-8f, 10f, 8f, 10f, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.rgb(211, 47, 47));
        c.drawCircle(-2.2f, 15.5f, 1.8f, p);
        c.drawCircle(2.5f, 17.0f, 1.6f, p);
        c.drawCircle(0.0f, 21.5f, 1.5f, p);
    }

    private void drawNeonMane(Canvas c) {
        tmpPath.reset();
        tmpPath.moveTo(-24f, -40f);
        tmpPath.lineTo(-15f, -62f);
        tmpPath.lineTo(-4f, -52f);
        tmpPath.lineTo(6f, -68f);
        tmpPath.lineTo(15f, -52f);
        tmpPath.lineTo(26f, -60f);
        tmpPath.lineTo(22f, -38f);
        tmpPath.close();
        p.setStyle(Paint.Style.STROKE);
        p.setColor(Color.argb(95, Color.red(neonMane), Color.green(neonMane), Color.blue(neonMane)));
        p.setStrokeWidth(4.5f);
        c.drawPath(tmpPath, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(neonMane);
        c.drawPath(tmpPath, p);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(shade(neonMane, .62f));
        p.setStrokeWidth(1.8f);
        c.drawPath(tmpPath, p);
        p.setStyle(Paint.Style.FILL);
    }

    private void drawGoodBoyCollar(Canvas c) {
        p.setStyle(Paint.Style.FILL);
        p.setColor(goodBoyCollar);
        c.drawRoundRect(-25f, -2f, 25f, 7f, 4.5f, 4.5f, p);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(shade(goodBoyCollar, .65f));
        p.setStrokeWidth(1.6f);
        c.drawRoundRect(-25f, -2f, 25f, 7f, 4.5f, 4.5f, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.rgb(255, 213, 79));
        c.drawCircle(0f, 11.5f, 6.5f, p);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(Color.rgb(178, 135, 4));
        p.setStrokeWidth(1.5f);
        c.drawCircle(0f, 11.5f, 6.5f, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.rgb(141, 91, 0));
        c.drawOval(-2.4f, 10.9f, 2.4f, 14.7f, p);
        c.drawCircle(-2.6f, 9.2f, 1.0f, p);
        c.drawCircle(0.0f, 8.2f, 1.0f, p);
        c.drawCircle(2.6f, 9.2f, 1.0f, p);
    }

    private void drawChefHat(Canvas c) {
        c.save();
        c.translate(-6f, -44f);
        c.rotate(-10f);
        p.setStyle(Paint.Style.FILL);
        p.setColor(chefHat);
        c.drawOval(-25f, -26f, -3f, -6f, p);
        c.drawOval(-13f, -33f, 13f, -9f, p);
        c.drawOval(3f, -26f, 25f, -6f, p);
        c.drawRoundRect(-18f, -14f, 18f, 1f, 4f, 4f, p);
        p.setStyle(Paint.Style.STROKE);
        p.setColor(Color.rgb(69, 90, 100));
        p.setStrokeWidth(1.8f);
        c.drawRoundRect(-18f, -14f, 18f, 1f, 4f, 4f, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.rgb(20, 184, 166));
        c.drawRoundRect(-18f, -3f, 18f, 3f, 2f, 2f, p);
        c.restore();
    }

    private void drawDragonHorns(Canvas c) {
        for (int side : eyeSides) {
            Path horn = new Path();
            horn.moveTo(side * 22f, -43f);
            horn.lineTo(side * 36f, -68f);
            horn.lineTo(side * 29f, -56f);
            horn.lineTo(side * 12f, -45f);
            horn.close();
            p.setStyle(Paint.Style.FILL);
            p.setColor(dragonHorns);
            c.drawPath(horn, p);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(shade(dragonHorns, .68f));
            p.setStrokeWidth(1.8f);
            c.drawPath(horn, p);
        }
        p.setStyle(Paint.Style.STROKE);
        p.setColor(Color.rgb(212, 238, 252));
        p.setStrokeWidth(2.6f);
        p.setStrokeCap(Paint.Cap.ROUND);
        c.drawLine(-8f, -38f, 0f, -45f, p);
        c.drawLine(0f, -45f, 8f, -38f, p);
        p.setStyle(Paint.Style.FILL);
    }

    private float[] furryRig(String id) {
        if ("palacio".equals(id)) return new float[]{-13.8f, 13.8f, -36.5f, 14.8f, 16.0f, -47.5f, -16.2f, 25.0f, -26.0f};
        if ("lupy".equals(id)) return new float[]{-11.2f, 11.2f, -42.5f, 12.8f, 14.5f, -53.0f, -26.0f, 21.5f, -33.0f};
        if ("dokkie".equals(id)) return new float[]{-12.5f, 12.5f, -42.0f, 13.8f, 15.0f, -52.5f, -23.2f, 23.5f, -31.0f};
        if ("delphy".equals(id)) return new float[]{-12.0f, 12.0f, -30.5f, 13.2f, 13.8f, -41.0f, -13.4f, 23.0f, -21.0f};
        if ("luke".equals(id)) return new float[]{-11.6f, 11.6f, -38.0f, 14.0f, 15.8f, -49.0f, -21.0f, 22.5f, -28.0f};
        return new float[]{-12.5f, 12.5f, -36.0f, 13.5f, 14.5f, -46.5f, -18.0f, 22.0f, -26.0f};
    }

    private int furryLidColor(String id) {
        if ("palacio".equals(id)) return Color.parseColor("#534f4a");
        if ("lupy".equals(id)) return Color.parseColor("#b8bec2");
        if ("dokkie".equals(id)) return Color.parseColor("#f7f7f2");
        if ("delphy".equals(id)) return Color.parseColor("#5e646a");
        if ("luke".equals(id)) return Color.parseColor("#39b9f4");
        return frame;
    }

    private int furryLidInk(String id) {
        if ("palacio".equals(id)) return Color.parseColor("#161412");
        if ("lupy".equals(id)) return Color.parseColor("#202830");
        if ("dokkie".equals(id)) return Color.parseColor("#1d2733");
        if ("delphy".equals(id)) return Color.parseColor("#1c1f24");
        if ("luke".equals(id)) return Color.parseColor("#173042");
        return Color.parseColor("#1f242c");
    }

    private float[] furryMouthRig(String id) {
        if ("palacio".equals(id)) return new float[]{-16.2f, 9.6f, 5.2f, -21.0f, -10.0f, 15.0f, 9.0f, -20.0f, -999.0f, 0.0f, -19.4f};
        if ("lupy".equals(id)) return new float[]{-26.0f, 8.6f, 5.4f, -32.2f, -19.0f, 13.6f, 7.4f, -29.2f, -999.0f, 1.0f, -28.6f};
        if ("dokkie".equals(id)) return new float[]{-23.2f, 10.2f, 7.2f, -31.5f, -12.6f, 15.6f, 8.8f, -27.2f, -999.0f, 1.0f, -26.5f};
        if ("delphy".equals(id)) return new float[]{-13.4f, 8.4f, 4.4f, -18.5f, -8.8f, 13.4f, 7.5f, -16.2f, -999.0f, 0.0f, -15.6f};
        if ("luke".equals(id)) return new float[]{-21.0f, 7.6f, 4.6f, -21.8f, -15.4f, 7.2f, 6.4f, -999.0f, -21.8f, 1.0f, -21.8f};
        return new float[]{-18.0f, 8.6f, 5.2f, -21.0f, -12.0f, 11.5f, 7.5f, -999.0f, -999.0f, 0.0f, -20.0f};
    }

    private float[] furryEarRig(String id) {
        if ("palacio".equals(id)) return new float[]{27.2f, -62.2f, 27.0f, 14.2f, 20.0f, -74.2f};
        if ("lupy".equals(id)) return new float[]{22.5f, -66.5f, 15.0f, 13.0f, 18.6f, -76.5f};
        if ("dokkie".equals(id)) return new float[]{22.8f, -65.2f, 15.0f, 13.0f, 18.6f, -76.0f};
        if ("delphy".equals(id)) return new float[]{24.6f, -59.5f, 21.0f, 13.0f, 18.6f, -70.2f};
        if ("luke".equals(id)) return new float[]{29.0f, -59.0f, 31.0f, 13.6f, 19.4f, -70.6f};
        return new float[]{25.8f, -58.2f, 22.0f, 13.8f, 19.4f, -69.8f};
    }

    private float[] furryAccessoryAnchors(String id) {
        if ("palacio".equals(id)) return new float[]{-36.5f, -79.0f, -4.0f, -16.2f};
        if ("lupy".equals(id)) return new float[]{-42.5f, -80.0f, -6.0f, -26.0f};
        if ("dokkie".equals(id)) return new float[]{-42.0f, -80.0f, -9.0f, -23.2f};
        if ("delphy".equals(id)) return new float[]{-30.5f, -82.0f, -5.0f, -13.4f};
        if ("luke".equals(id)) return new float[]{-38.0f, -80.0f, -10.0f, -21.0f};
        return new float[]{-36.0f, -76.0f, -6.0f, -18.0f};
    }

    private int furryMuzzleColor(String id) {
        if ("palacio".equals(id)) return Color.parseColor("#ece9dd");
        if ("lupy".equals(id)) return Color.parseColor("#ece9da");
        if ("dokkie".equals(id)) return Color.parseColor("#f8f8f3");
        if ("delphy".equals(id)) return Color.parseColor("#f6ebd5");
        if ("luke".equals(id)) return Color.parseColor("#e9f6fc");
        return Color.parseColor("#f5efe6");
    }

    private float[] rigRect(String id, String part) {
        if ("palacio".equals(id)) {
            if ("head".equals(part)) return new float[]{-43.12f, -80.38f, 86.25f, 75.47f};
            if ("torso".equals(part)) return new float[]{-26.56f, -12.41f, 52.97f, 59.06f};
            if ("larm".equals(part)) return new float[]{-48.91f, -5.84f, 31.56f, 38.12f};
            if ("rarm".equals(part)) return new float[]{17.50f, -5.69f, 31.41f, 37.19f};
            if ("lleg".equals(part)) return new float[]{-26.25f, 34.47f, 26.56f, 33.91f};
            if ("rleg".equals(part)) return new float[]{-0.31f, 34.47f, 26.56f, 33.91f};
        } else if ("lupy".equals(id)) {
            if ("head".equals(part)) return new float[]{-37.03f, -80.38f, 73.91f, 80.47f};
            if ("torso".equals(part)) return new float[]{-22.66f, -10.06f, 45.47f, 55.47f};
            if ("larm".equals(part)) return new float[]{-37.03f, -10.22f, 23.44f, 50.00f};
            if ("rarm".equals(part)) return new float[]{13.75f, -10.06f, 23.12f, 49.84f};
            if ("lleg".equals(part)) return new float[]{-26.72f, 33.22f, 25.62f, 35.16f};
            if ("rleg".equals(part)) return new float[]{0.94f, 33.22f, 25.62f, 35.16f};
        } else if ("dokkie".equals(id)) {
            if ("head".equals(part)) return new float[]{-33.28f, -80.38f, 66.41f, 70.47f};
            if ("torso".equals(part)) return new float[]{-23.59f, -16.47f, 47.34f, 58.91f};
            if ("larm".equals(part)) return new float[]{-46.56f, -10.69f, 32.19f, 44.22f};
            if ("rarm".equals(part)) return new float[]{14.53f, -10.69f, 31.88f, 44.22f};
            if ("lleg".equals(part)) return new float[]{-26.25f, 27.28f, 26.88f, 41.09f};
            if ("rleg".equals(part)) return new float[]{-0.62f, 27.28f, 26.56f, 41.09f};
        } else if ("delphy".equals(id)) {
            if ("head".equals(part)) return new float[]{-34.84f, -80.38f, 69.38f, 74.84f};
            if ("torso".equals(part)) return new float[]{-22.97f, -11.31f, 46.09f, 59.84f};
            if ("larm".equals(part)) return new float[]{-45.47f, -3.34f, 31.41f, 36.88f};
            if ("rarm".equals(part)) return new float[]{14.22f, -3.34f, 31.09f, 36.88f};
            if ("lleg".equals(part)) return new float[]{-26.09f, 35.09f, 26.72f, 33.28f};
            if ("rleg".equals(part)) return new float[]{-0.62f, 35.09f, 26.41f, 33.28f};
        } else if ("luke".equals(id)) {
            if ("head".equals(part)) return new float[]{-38.91f, -80.38f, 77.81f, 68.28f};
            if ("torso".equals(part)) return new float[]{-22.03f, -18.19f, 44.22f, 60.62f};
            if ("larm".equals(part)) return new float[]{-47.50f, 0.41f, 34.38f, 35.47f};
            if ("rarm".equals(part)) return new float[]{13.28f, 0.41f, 34.22f, 35.47f};
            if ("lleg".equals(part)) return new float[]{-27.34f, 27.59f, 27.97f, 40.78f};
            if ("rleg".equals(part)) return new float[]{-0.62f, 27.59f, 27.81f, 40.78f};
            if ("lwing".equals(part)) return new float[]{-50.94f, -22.41f, 38.28f, 36.09f};
            if ("rwing".equals(part)) return new float[]{12.81f, -22.41f, 38.12f, 36.09f};
        }
        return new float[]{-40f, -40f, 80f, 80f};
    }

    private float[] rigPivot(String id, String joint) {
        if ("palacio".equals(id)) {
            if ("neck".equals(joint)) return new float[]{0.0f, -7.56f};
            if ("larm".equals(joint)) return new float[]{-23.12f, 1.19f};
            if ("rarm".equals(joint)) return new float[]{23.12f, 1.19f};
            if ("lleg".equals(joint)) return new float[]{-12.81f, 41.81f};
            if ("rleg".equals(joint)) return new float[]{12.81f, 41.81f};
            if ("tail".equals(joint)) return new float[]{9.38f, 35.09f};
        } else if ("lupy".equals(id)) {
            if ("neck".equals(joint)) return new float[]{0.0f, -13.81f};
            if ("larm".equals(joint)) return new float[]{-19.38f, -4.75f};
            if ("rarm".equals(joint)) return new float[]{19.38f, -4.75f};
            if ("lleg".equals(joint)) return new float[]{-11.56f, 40.56f};
            if ("rleg".equals(joint)) return new float[]{11.56f, 40.56f};
            if ("tail".equals(joint)) return new float[]{9.69f, 34.31f};
        } else if ("dokkie".equals(id)) {
            if ("neck".equals(joint)) return new float[]{0.0f, -11.94f};
            if ("larm".equals(joint)) return new float[]{-20.00f, -1.62f};
            if ("rarm".equals(joint)) return new float[]{20.00f, -1.62f};
            if ("lleg".equals(joint)) return new float[]{-12.50f, 35.56f};
            if ("rleg".equals(joint)) return new float[]{12.50f, 35.56f};
            if ("tail".equals(joint)) return new float[]{10.00f, 32.44f};
        } else if ("delphy".equals(id)) {
            if ("neck".equals(joint)) return new float[]{0.0f, -8.19f};
            if ("larm".equals(joint)) return new float[]{-19.69f, 1.19f};
            if ("rarm".equals(joint)) return new float[]{19.69f, 1.19f};
            if ("lleg".equals(joint)) return new float[]{-11.25f, 42.44f};
            if ("rleg".equals(joint)) return new float[]{11.25f, 42.44f};
            if ("tail".equals(joint)) return new float[]{9.69f, 36.66f};
        } else if ("luke".equals(id)) {
            if ("neck".equals(joint)) return new float[]{0.0f, -14.12f};
            if ("larm".equals(joint)) return new float[]{-18.44f, 6.81f};
            if ("rarm".equals(joint)) return new float[]{18.44f, 6.81f};
            if ("lleg".equals(joint)) return new float[]{-12.50f, 35.88f};
            if ("rleg".equals(joint)) return new float[]{12.50f, 35.88f};
            if ("tail".equals(joint)) return new float[]{10.00f, 32.12f};
            if ("lwing".equals(joint)) return new float[]{-19.06f, -3.81f};
            if ("rwing".equals(joint)) return new float[]{19.06f, -3.81f};
        }
        if ("neck".equals(joint)) return new float[]{0.0f, -8.0f};
        if ("larm".equals(joint)) return new float[]{-18.0f, 2.0f};
        if ("rarm".equals(joint)) return new float[]{18.0f, 2.0f};
        if ("lleg".equals(joint)) return new float[]{-11.0f, 38.0f};
        if ("rleg".equals(joint)) return new float[]{11.0f, 38.0f};
        return new float[]{10.0f, 34.0f};
    }

    private void computeFullbodyPose(
            float[] out, float now, String emo, float walkVx, float wPhase, float rawWalkBlend,
            boolean isGrounded, boolean isFlying, boolean isHeld, boolean isDancing,
            boolean isWaiting, boolean isSitting, boolean isSpeaking, boolean isCarinho,
            String anim, float animProg, float animDir, float groove, float beatPulse
    ) {
        float breath = (float) Math.sin(now * ("dormindo".equals(emo) ? 1.45f : 2.25f));
        float bodyDx = 0f;
        float bodyDy = 0.9f * breath;
        float torsoRot = 0f;
        float headRot = (float) Math.sin(now * 1.1f) * 1.6f;
        float headDy = -0.7f * breath;
        float larmRot = 3.0f * breath;
        float rarmRot = -3.0f * breath;
        float llegRot = 0f;
        float rlegRot = 0f;
        float llegDy = 0f;
        float rlegDy = 0f;
        float tailSpeed = 3.2f;
        float tailAmp = 11.0f;
        float tailBias = 0f;
        float wingFlap = (float) Math.sin(now * 2.6f) * 5.0f;
        float shadowScale = 1.0f;

        boolean canWalk = isGrounded && !isFlying && !isHeld && !isWaiting && !isSitting;
        float rb = canWalk ? Math.max(0f, Math.min(1f, rawWalkBlend)) : 0f;
        float wBlend = rb * rb * (3f - 2f * rb);
        boolean walking = wBlend > 0.015f;
        float walkSpd = Math.min(1f, Math.abs(walkVx) / 175f) * wBlend;
        float walkDir = walkVx >= 0f ? 1f : -1f;

        if ("dormindo".equals(emo)) {
            bodyDy = 12.0f + 1.4f * breath;
            headRot = 9.0f + 2.5f * breath;
            headDy = 3.2f + 0.8f * breath;
            larmRot = -14f + 1.8f * breath;
            rarmRot = 14f - 1.8f * breath;
            llegRot = 38f;
            rlegRot = -38f;
            llegDy = -5.5f;
            rlegDy = -5.5f;
            tailSpeed = 1.2f;
            tailAmp = 4.5f;
            tailBias = -18f;
            wingFlap = -8f + 2f * breath;
            shadowScale = 1.12f;
        } else if (isFlying) {
            bodyDy = (float) Math.sin(now * 6.5f) * 3.5f;
            torsoRot = Math.max(-14f, Math.min(14f, walkVx * 0.04f));
            headRot = -torsoRot * 0.45f;
            larmRot = 26f + (float) Math.sin(now * 8f) * 8f;
            rarmRot = -26f - (float) Math.sin(now * 8f) * 8f;
            float trail = Math.max(-18f, Math.min(18f, -walkVx * 0.05f));
            llegRot = 14f + trail + (float) Math.sin(now * 9.5f) * 9f;
            rlegRot = -14f + trail - (float) Math.sin(now * 9.5f) * 9f;
            llegDy = -2f;
            rlegDy = -2f;
            tailSpeed = 9f;
            tailAmp = 15f;
            wingFlap = (float) Math.sin(now * 16f) * 26f;
            shadowScale = 0.55f;
        } else if (isHeld) {
            float sw = (float) Math.sin(now * 7f);
            larmRot = 48f + sw * 12f;
            rarmRot = -48f + sw * 12f;
            llegRot = 10f + sw * 14f;
            rlegRot = -10f - sw * 14f;
            tailSpeed = 7.5f;
            tailAmp = 14f;
            wingFlap = (float) Math.sin(now * 12f) * 18f;
            shadowScale = 0.45f;
        } else if (!isGrounded) {
            larmRot = 42f;
            rarmRot = -42f;
            llegRot = 18f;
            rlegRot = -18f;
            llegDy = -4f;
            rlegDy = -4f;
            wingFlap = (float) Math.sin(now * 14f) * 22f;
            shadowScale = 0.65f;
        } else if (isDancing) {
            float beat = (float) Math.sin(now * 10.5f);
            float hop = Math.abs(beat);
            bodyDy = -hop * 9.5f;
            torsoRot = beat * 9f;
            headRot = -beat * 7.5f;
            larmRot = 48f + beat * 42f;
            rarmRot = -48f + beat * 42f;
            llegRot = beat * 16f;
            rlegRot = -beat * 16f;
            llegDy = -Math.max(0f, beat) * 5f;
            rlegDy = -Math.max(0f, -beat) * 5f;
            tailSpeed = 11f;
            tailAmp = 22f;
            wingFlap = beat * 20f;
            shadowScale = 1f - 0.14f * hop;
        } else if (walking) {
            float s = (float) Math.sin(wPhase);
            float c2 = (float) Math.cos(2.0 * wPhase);
            float sLag = (float) Math.sin(wPhase - 0.52f);
            float cLag = (float) Math.cos(wPhase - 0.45f);
            float smoothBob = 0.5f - 0.5f * c2;
            float strideScale = 0.45f + 0.55f * walkSpd;
            bodyDx = s * 1.6f * wBlend;
            bodyDy = (0.9f * breath) * (1f - wBlend) - smoothBob * (4.4f * strideScale) * wBlend;
            torsoRot = (walkDir * (2.6f + 3.2f * walkSpd) + s * 2.6f * strideScale) * wBlend;
            headRot = (-torsoRot * 0.36f + cLag * 2.4f * strideScale) * wBlend;
            headDy = (-0.7f * breath) * (1f - wBlend) - (0.5f - 0.5f * (float) Math.cos(2.0 * (wPhase - 0.35f))) * 1.6f * wBlend;
            float legAmp = (12.5f + 7.5f * walkSpd) * wBlend;
            float lLift = (float) Math.pow(Math.max(0f, s), 1.35) * wBlend;
            float rLift = (float) Math.pow(Math.max(0f, -s), 1.35) * wBlend;
            llegRot = -walkDir * s * legAmp - walkDir * lLift * 4.5f;
            rlegRot = walkDir * s * legAmp - walkDir * rLift * 4.5f;
            llegDy = -lLift * (6.2f + 2.4f * walkSpd);
            rlegDy = -rLift * (6.2f + 2.4f * walkSpd);
            float armAmp = (14.0f + 10.5f * walkSpd) * wBlend;
            larmRot = (3.0f * breath) * (1f - wBlend) + walkDir * s * armAmp;
            rarmRot = (-3.0f * breath) * (1f - wBlend) - walkDir * s * armAmp;
            tailSpeed = 3.2f + (5.2f + 2.6f * walkSpd) * wBlend;
            tailAmp = 11.0f + (7.0f + 5.0f * walkSpd) * wBlend;
            wingFlap = sLag * 11.5f * wBlend + (float) Math.sin(now * 2.6f) * 4.0f * (1f - wBlend);
            shadowScale = 1f - 0.09f * smoothBob * wBlend;
        } else if (isWaiting) {
            bodyDy = 9.0f + 0.8f * breath;
            headRot = 6.0f + (float) Math.sin(now * 1.8f) * 1.5f;
            headDy = -0.5f + 0.4f * breath;
            larmRot = -16f + 2f * breath;
            rarmRot = -32f + (float) Math.sin(now * 2.4f) * 5f;
            llegRot = 36f;
            rlegRot = -36f;
            llegDy = -4.5f;
            rlegDy = -4.5f;
            tailSpeed = 3.8f;
            tailAmp = 12f;
            wingFlap = (float) Math.sin(now * 3f) * 6f;
            shadowScale = 1.08f;
        } else if (isSitting) {
            bodyDy = 10.0f + 0.9f * breath;
            headRot = (float) Math.sin(now * 1.0f) * 1.8f;
            larmRot = -12f + 2f * breath;
            rarmRot = 12f - 2f * breath;
            llegRot = 38f;
            rlegRot = -38f;
            llegDy = -5f;
            rlegDy = -5f;
            tailSpeed = 2.4f;
            tailAmp = 9f;
            shadowScale = 1.08f;
        }

        if (anim != null && !anim.isEmpty() && animProg >= 0f && animProg <= 1f) {
            float bell = (float) Math.sin(animProg * Math.PI);
            if ("wave_hello".equals(anim)) {
                float wv = (float) Math.sin(animProg * Math.PI * 7.0);
                rarmRot = -82f * bell + wv * 20f * bell;
                larmRot = -10f * bell;
                headRot += 7f * bell;
                bodyDy -= Math.abs(wv) * 3f * bell;
                tailSpeed = 10f;
                tailAmp = 22f;
                wingFlap = 16f * bell + wv * 10f;
            } else if ("celebrate".equals(anim) || "joy_bounce".equals(anim)) {
                float hop = (float) Math.abs(Math.sin(animProg * Math.PI * 4.0));
                larmRot = 66f * bell;
                rarmRot = -66f * bell;
                bodyDy -= hop * 9f;
                llegRot = 14f * hop;
                rlegRot = -14f * hop;
                tailSpeed = 11f;
                tailAmp = 24f;
                wingFlap = 22f * bell;
            } else if ("stretch_yawn".equals(anim)) {
                larmRot = 58f * bell;
                rarmRot = -58f * bell;
                bodyDy -= 3f * bell;
                headRot = -6f * bell;
            } else if ("curious_tilt".equals(anim)) {
                headRot += 14f * animDir * bell;
                larmRot -= 12f * bell;
            } else if ("nod_off".equals(anim)) {
                float nod = (float) Math.sin(animProg * Math.PI * 4.0);
                headRot += nod * 8f;
                headDy += Math.max(0f, nod) * 4f;
            }
        }

        if ((groove >= 0.12f || beatPulse >= 0.16f) && isGrounded && !"dormindo".equals(emo) && !isDancing) {
            float gInt = Math.min(1f, Math.max(groove, beatPulse * 0.85f));
            float bInt = Math.min(1f, beatPulse);
            float gb = (float) Math.sin(now * 7.6f);
            float gb2 = 0.5f - 0.5f * (float) Math.cos(now * 15.2f);
            float damp = (walking || isSitting || isWaiting) ? 0.55f : 1f;
            bodyDy -= (bInt * 6.4f + gInt * gb2 * 3.6f) * damp;
            torsoRot += gb * (5.2f * gInt + 2.4f * bInt) * damp;
            headRot += gb * (6.8f * gInt + 4.2f * bInt);
            headDy -= (bInt * 2.2f + gInt * gb2 * 1.4f) * damp;
            if (!walking) {
                larmRot += (10f + gb * 22f) * gInt * damp;
                rarmRot += (-10f + gb * 22f) * gInt * damp;
            }
            tailSpeed = Math.max(tailSpeed, 7.5f + 4.0f * gInt);
            tailAmp = Math.max(tailAmp, 16f + 9f * gInt);
            wingFlap += gb * (12f * gInt + 8f * bInt) * damp;
        }

        if (isSpeaking && !"dormindo".equals(emo)) {
            float g = (float) Math.sin(now * 9.0f);
            headRot += g * 2.6f;
            headDy -= Math.abs(g) * 1.1f;
            rarmRot -= 12f + Math.abs(g) * 10f;
            larmRot += 5f + g * 5f;
        }
        if (isCarinho || "feliz".equals(emo) || "empolgado".equals(emo)) {
            tailSpeed = Math.max(tailSpeed, 7.5f);
            tailAmp = Math.max(tailAmp, 17f);
        }

        out[0] = bodyDx;
        out[1] = bodyDy;
        out[2] = torsoRot;
        out[3] = headRot;
        out[4] = headDy;
        out[5] = larmRot;
        out[6] = rarmRot;
        out[7] = llegRot;
        out[8] = rlegRot;
        out[9] = llegDy;
        out[10] = rlegDy;
        out[11] = tailSpeed;
        out[12] = tailAmp;
        out[13] = tailBias;
        out[14] = wingFlap;
        out[15] = shadowScale;
    }

    private void drawFurryTail(Canvas c, String id, float[] pose, float nowSec) {
        float[] tp = rigPivot(id, "tail");
        float wag = pose[13] + (float) Math.sin(nowSec * pose[11]) * pose[12];
        int baseCol = "palacio".equals(id) ? Color.parseColor("#6f6d6c")
                : "lupy".equals(id) ? Color.parseColor("#8e969e")
                : "dokkie".equals(id) ? Color.parseColor("#66b5f5")
                : "delphy".equals(id) ? Color.parseColor("#4c5158")
                : "luke".equals(id) ? Color.parseColor("#36b6f4") : frame;
        int accCol = "palacio".equals(id) ? Color.parseColor("#2d2a2a")
                : "lupy".equals(id) ? Color.parseColor("#22f0ff")
                : "dokkie".equals(id) ? Color.parseColor("#f8f9fc")
                : "delphy".equals(id) ? Color.parseColor("#f6ebd5")
                : "luke".equals(id) ? Color.parseColor("#f1f9fe") : Color.parseColor("#f5efe6");
        int ink = furryLidInk(id);

        c.save();
        c.translate(pose[0] + tp[0], pose[1] + tp[1]);
        c.rotate(pose[2] * 0.7f + wag);

        eyePath.reset();
        if ("dragon".equals("luke".equals(id) ? "dragon" : "")) {
            eyePath.moveTo(0f, -2f);
            eyePath.cubicTo(16f, -4f, 28f, -14f, 34f, -24f);
            eyePath.cubicTo(40f, -18f, 36f, -2f, 24f, 6f);
            eyePath.cubicTo(14f, 11f, 4f, 10f, 0f, 6f);
            eyePath.close();
        } else {
            eyePath.moveTo(0f, -3f);
            eyePath.cubicTo(18f, -10f, 32f, -22f, 36f, -30f);
            eyePath.cubicTo(44f, -22f, 42f, 0f, 28f, 10f);
            eyePath.cubicTo(16f, 16f, 5f, 12f, 0f, 6f);
            eyePath.close();
        }
        p.setShader(null);
        p.setStyle(Paint.Style.FILL);
        p.setColor(baseCol);
        c.drawPath(eyePath, p);

        c.save();
        c.clipPath(eyePath);
        p.setColor(accCol);
        if ("palacio".equals(id)) {
            c.drawRect(10f, -22f, 17f, 18f, p);
            c.drawRect(22f, -30f, 29f, 16f, p);
            c.drawCircle(35f, -24f, 7f, p);
        } else if ("lupy".equals(id)) {
            c.drawCircle(33f, -22f, 13f, p);
            p.setColor(Color.argb(140, 224, 252, 255));
            c.drawCircle(36f, -25f, 7f, p);
        } else if ("luke".equals(id)) {
            c.drawCircle(34f, -22f, 11f, p);
        } else {
            c.drawCircle(34f, -22f, 12f, p);
        }
        c.restore();

        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(2.6f);
        p.setStrokeJoin(Paint.Join.ROUND);
        p.setColor(ink);
        c.drawPath(eyePath, p);
        p.setStyle(Paint.Style.FILL);
        c.restore();
    }

    private void drawRigPart(Canvas c, Bitmap bmp, float[] r, float px, float py, float rotDeg, float dx, float dy) {
        if (bmp == null || bmp.isRecycled()) return;
        c.save();
        c.translate(px + dx, py + dy);
        c.rotate(rotDeg);
        partDst.set(r[0] - px, r[1] - py, r[0] + r[2] - px, r[1] + r[3] - py);
        p.setShader(null);
        p.setAlpha(255);
        c.drawBitmap(bmp, null, partDst, p);
        c.restore();
    }

    private void drawOrganicFullbodyRig(
            Canvas c, String id, PetArt.RigParts rig, float[] pose, long now,
            float blink, String emo, boolean happyClosed, int winkSide,
            float blushVal, boolean starEyes, float yawnVal, boolean isSpeaking, float nowSec
    ) {
        if (grounded) {
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.argb(54, 8, 12, 18));
            float sr = 32f * pose[15];
            c.drawOval(-sr, 63f, sr, 73f, p);
        }

        drawFurryTail(c, id, pose, nowSec);

        c.save();
        c.translate(pose[0], pose[1]);
        c.rotate(pose[2]);

        drawBackAccessories(c, now, skipWings);

        if ("luke".equals(id) && rig.lwing != null && rig.rwing != null) {
            float[] lwp = rigPivot(id, "lwing");
            float[] rwp = rigPivot(id, "rwing");
            drawRigPart(c, rig.lwing, rigRect(id, "lwing"), lwp[0], lwp[1], pose[14], 0f, 0f);
            drawRigPart(c, rig.rwing, rigRect(id, "rwing"), rwp[0], rwp[1], -pose[14], 0f, 0f);
        }

        float[] llp = rigPivot(id, "lleg");
        float[] rlp = rigPivot(id, "rleg");
        drawRigPart(c, rig.lleg, rigRect(id, "lleg"), llp[0], llp[1], pose[7], 0f, pose[9]);
        drawRigPart(c, rig.rleg, rigRect(id, "rleg"), rlp[0], rlp[1], pose[8], 0f, pose[10]);

        float[] tr = rigRect(id, "torso");
        partDst.set(tr[0], tr[1], tr[0] + tr[2], tr[1] + tr[3]);
        p.setShader(null);
        p.setAlpha(255);
        c.drawBitmap(rig.torso, null, partDst, p);

        drawCollarAccessories(c, id, true);

        float[] lap = rigPivot(id, "larm");
        float[] rap = rigPivot(id, "rarm");
        drawRigPart(c, rig.larm, rigRect(id, "larm"), lap[0], lap[1], pose[5], 0f, 0f);
        drawRigPart(c, rig.rarm, rigRect(id, "rarm"), rap[0], rap[1], pose[6], 0f, 0f);

        float[] np = rigPivot(id, "neck");
        c.save();
        c.translate(np[0], np[1] + pose[4]);
        c.rotate(pose[3]);
        c.translate(-np[0], -np[1]);
        float[] hr = rigRect(id, "head");
        partDst.set(hr[0], hr[1], hr[0] + hr[2], hr[1] + hr[3]);
        p.setShader(null);
        p.setAlpha(255);
        c.drawBitmap(rig.head, null, partDst, p);
        drawOrganicFurryOverlay(c, id, blink, emo, happyClosed, winkSide, blushVal, starEyes, yawnVal, isSpeaking, nowSec);
        drawHeadAccessoriesOnly(c, true);
        c.restore();

        c.restore();
    }

    private void drawBackAccessories(Canvas c, long now, boolean skipBakedWings) {
        if (cape != 0) {
            c.save();
            c.translate(0f, 4f);
            c.scale(0.84f, 0.90f);
            drawCape(c);
            c.restore();
        }
        if (wings != 0 && !skipBakedWings) {
            c.save();
            c.translate(0f, -2f);
            c.scale(0.84f, 0.84f);
            drawWings(c);
            c.restore();
        }
        if (photonicWings != 0) {
            c.save();
            c.translate(0f, -2f);
            c.scale(0.84f, 0.84f);
            drawPhotonicWings(c);
            c.restore();
        }
        if (jetpack != 0) {
            c.save();
            c.translate(0f, 4.5f);
            drawJetpack(c, now);
            c.restore();
        }
    }

    private void drawCollarAccessories(Canvas c, String id, boolean hasDetailed) {
        boolean showScarf = weatherFxEnabled && "cold".equals(weatherFx) && hasScarf;
        boolean hasAny = showScarf
                || jetpack != 0
                || (sash != 0 && !(hasDetailed && skipSash))
                || (tie != 0 && !(hasDetailed && skipTie))
                || (pizzaNecklace != 0 && !(hasDetailed && skipPizzaNecklace))
                || (goodBoyCollar != 0 && !(hasDetailed && skipGoodBoyCollar))
                || runicNecklace != 0;
        if (!hasAny) return;
        float[] anchors = furryAccessoryAnchors(hasDetailed ? id : "");
        c.save();
        c.translate(0f, anchors[2]);
        c.scale(0.82f, 0.82f);
        if (jetpack != 0) drawJetpackHarness(c, SystemClock.uptimeMillis());
        if (sash != 0 && !(hasDetailed && skipSash)) drawSash(c);
        if (tie != 0 && !(hasDetailed && skipTie)) drawTie(c);
        if (runicNecklace != 0) drawRunicNecklace(c);
        if (pizzaNecklace != 0 && !(hasDetailed && skipPizzaNecklace)) drawPizzaNecklace(c);
        if (goodBoyCollar != 0 && !(hasDetailed && skipGoodBoyCollar)) drawGoodBoyCollar(c);
        if (showScarf) {
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.rgb(239, 83, 80));
            c.drawRoundRect(-25f, -3f, 25f, 7f, 4f, 4f, p);
            c.drawRoundRect(10f, 3f, 19f, 20f, 3f, 3f, p);
        }
        c.restore();
    }

    private void drawHeadAccessoriesOnly(Canvas c, boolean hasDetailed) {
        String id = hasDetailed ? artId : "";
        float[] anchors = furryAccessoryAnchors(id);
        if (glasses != 0 || shades != 0 || neuralVisor != 0 || holoVisor != 0) {
            c.save();
            c.translate(0f, anchors[0]);
            c.scale(0.74f, 0.74f);
            if (glasses != 0) drawGlasses(c);
            if (shades != 0) drawShades(c);
            if (neuralVisor != 0) drawNeuralVisor(c);
            if (holoVisor != 0) drawHoloVisor(c);
            c.restore();
        }
        if ((beard != 0 && !(hasDetailed && skipBeard)) || mustache != 0) {
            c.save();
            c.translate(0f, anchors[3]);
            c.scale(0.74f, 0.74f);
            if (beard != 0 && !(hasDetailed && skipBeard)) drawBeard(c);
            if (mustache != 0) drawMustache(c);
            c.restore();
        }
        if (headset != 0 && !(hasDetailed && skipHeadset)) drawHeadset(c, id);
        if (neonMane != 0 && !(hasDetailed && skipNeonMane)) drawNeonManeEars(c, id);
        if (synapticHalo != 0) {
            c.save();
            c.translate(0f, anchors[1] + 34f);
            c.scale(0.76f, 0.76f);
            drawSynapticHalo(c);
            c.restore();
        }
        c.save();
        c.translate(0f, anchors[1] + 44f);
        c.scale(0.76f, 0.76f);
        if (bow != 0 && !(hasDetailed && skipBow)) drawBow(c);
        if (helmet != 0 && !(hasDetailed && skipHelmet)) drawHelmet(c);
        if (crown != 0) drawCrown(c);
        if (wizardHat != 0) drawWizardHat(c);
        if (topHat != 0) drawTopHat(c);
        if (pirateHat != 0) drawPirateHat(c);
        if (quantumCrown != 0) drawQuantumCrown(c);
        if (cosmicAntenna != 0) drawCosmicAntenna(c);
        if (neonMane != 0 && !(hasDetailed && skipNeonMane)) drawNeonMane(c);
        if (chefHat != 0 && !(hasDetailed && skipChefHat)) drawChefHat(c);
        if (dragonHorns != 0 && !(hasDetailed && skipDragonHorns)) drawDragonHorns(c);
        c.restore();
    }

    private void maskFurryMouth(Canvas c, float[] mr, int muzzleColor, boolean hideCorners) {
        float y0 = mr[3], y1 = mr[4], rxt = mr[5], rxb = mr[6], snoutTop = mr[8], midY = mr[10];
        float ym = y0 + (y1 - y0) * .45f;
        p.setStyle(Paint.Style.FILL);
        p.setColor(muzzleColor);
        if (snoutTop > -900f) {
            lidPath.reset();
            lidPath.moveTo(-rxt, y0 + 1.0f);
            lidPath.quadTo(0f, y0 - .45f, rxt, y0 + 1.0f);
            lidPath.cubicTo(rxt * .88f, y1 - 1.2f, rxb * .56f, y1 + .35f, 0f, y1 + .35f);
            lidPath.cubicTo(-rxb * .56f, y1 + .35f, -rxt * .88f, y1 - 1.2f, -rxt, y0 + 1.0f);
            lidPath.close();
            c.drawPath(lidPath, p);
            return;
        }
        lidPath.reset();
        lidPath.moveTo(-rxt, y0);
        lidPath.cubicTo(-rxt * .56f, y0 + .35f, -rxt * .36f, midY, 0f, midY);
        lidPath.cubicTo(rxt * .36f, midY, rxt * .56f, y0 + .35f, rxt, y0);
        lidPath.cubicTo(rxt * .96f, ym + 1.4f, rxb * 1.06f, y1 - 1.4f, rxb * .72f, y1);
        lidPath.quadTo(0f, y1 + .95f, -rxb * .72f, y1);
        lidPath.cubicTo(-rxb * 1.06f, y1 - 1.4f, -rxt * .96f, ym + 1.4f, -rxt, y0);
        lidPath.close();
        c.drawPath(lidPath, p);
    }

    private void drawFurryPhiltrum(Canvas c, float[] mr, int ink, float lipCenterY) {
        float py0 = mr[7];
        if (py0 < -900f || lipCenterY <= py0 + .55f) return;
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(1.6f);
        p.setStrokeCap(Paint.Cap.ROUND);
        p.setColor(ink);
        c.drawLine(0f, py0, 0f, lipCenterY, p);
        p.setStyle(Paint.Style.FILL);
    }

    private void drawFurryUpperLip(Canvas c, float my, float mw, int ink, float lift, float widthScale) {
        float w = mw * widthScale;
        cutPath.reset();
        cutPath.moveTo(-w, my - 1.1f - lift);
        cutPath.quadTo(-w * .45f, my + 2.0f - lift * .3f, 0f, my - .35f);
        cutPath.quadTo(w * .45f, my + 2.0f - lift * .3f, w, my - 1.1f - lift);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(1.9f);
        p.setStrokeCap(Paint.Cap.ROUND);
        p.setStrokeJoin(Paint.Join.ROUND);
        p.setColor(ink);
        c.drawPath(cutPath, p);
        p.setStyle(Paint.Style.FILL);
    }

    private void drawOpenFurrySmile(Canvas c, float my, float mw, float depth, int ink, boolean showFangs, boolean useSnoutLip) {
        float jawW = mw * .84f;
        float topY = my - .2f;
        float botY = my + depth;
        eyePath.reset();
        if (useSnoutLip) {
            eyePath.moveTo(-jawW, topY - .18f);
            eyePath.quadTo(0f, topY - 1.35f, jawW, topY - .18f);
        } else {
            eyePath.moveTo(-jawW, topY - .55f);
            eyePath.quadTo(-jawW * .44f, topY + 1.65f, 0f, topY - .45f);
            eyePath.quadTo(jawW * .44f, topY + 1.65f, jawW, topY - .55f);
        }
        eyePath.cubicTo(jawW * .86f, botY - depth * .14f, jawW * .42f, botY + .75f, 0f, botY + .75f);
        eyePath.cubicTo(-jawW * .42f, botY + .75f, -jawW * .86f, botY - depth * .14f, -jawW, useSnoutLip ? topY - .18f : topY - .55f);
        eyePath.close();

        p.setStyle(Paint.Style.FILL);
        p.setColor(Color.parseColor("#57232e"));
        c.drawPath(eyePath, p);

        c.save();
        c.clipPath(eyePath);
        if (depth >= 2.5f) {
            float txr = jawW * .68f;
            float tyr = Math.max(1.6f, depth * .52f);
            float tyc = botY - tyr * .32f;
            p.setColor(Color.parseColor("#ef8c90"));
            c.drawOval(-txr, tyc - tyr, txr, tyc + tyr, p);
            p.setColor(Color.parseColor("#f9b7b9"));
            c.drawOval(-txr * .58f, tyc - tyr * .25f - tyr * .36f, txr * .58f, tyc - tyr * .25f + tyr * .36f, p);
        }
        if (showFangs && depth >= 3.8f) {
            p.setColor(Color.parseColor("#fffdf8"));
            for (int side : eyeSides) {
                float fx = side * jawW * .56f;
                cutPath.reset();
                cutPath.moveTo(fx - 1.4f, topY + .2f);
                cutPath.lineTo(fx + 1.4f, topY + .2f);
                cutPath.lineTo(fx, topY + 2.3f);
                cutPath.close();
                c.drawPath(cutPath, p);
            }
        }
        c.restore();

        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(1.8f);
        p.setStrokeCap(Paint.Cap.ROUND);
        p.setStrokeJoin(Paint.Join.ROUND);
        p.setColor(ink);
        c.drawPath(eyePath, p);
        p.setStyle(Paint.Style.FILL);
        if (!useSnoutLip) drawFurryUpperLip(c, my, mw, ink, .45f, .96f);
    }

    private void drawFurryLiveMouth(Canvas c, String id, String emo, boolean happyClosed, float yawnVal, boolean isSpeaking, float speechPhase, int ink) {
        float[] mr = furryMouthRig(id);
        float my = mr[0], mw = mr[1], maxOpen = mr[2];
        boolean useSnoutLip = mr[8] > -900f;
        boolean hasOpenBase = mr[9] > .5f;
        int muzzleColor = furryMuzzleColor(id);

        if (yawnVal > .08f) {
            maskFurryMouth(c, mr, muzzleColor, true);
            float rxm = Math.min(mw * .52f, 3.1f + 2.0f * yawnVal);
            float rym = Math.min(maxOpen * .72f, 2.2f + 3.1f * yawnVal);
            float cy = my + rym * .65f + .55f;
            eyePath.reset();
            eyePath.addOval(-rxm, cy - rym, rxm, cy + rym, Path.Direction.CW);
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.parseColor("#57232e"));
            c.drawPath(eyePath, p);
            c.save();
            c.clipPath(eyePath);
            p.setColor(Color.parseColor("#ef8c90"));
            c.drawOval(-rxm * .72f, cy + rym * .45f - rym * .50f, rxm * .72f, cy + rym * .45f + rym * .50f, p);
            c.restore();
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.8f);
            p.setColor(ink);
            c.drawPath(eyePath, p);
            p.setStyle(Paint.Style.FILL);
            return;
        }

        if (isSpeaking) {
            float wave = Math.abs((float) Math.sin(speechPhase * 14.0f));
            maskFurryMouth(c, mr, muzzleColor, true);
            if (wave < .20f) {
                if (useSnoutLip) {
                    cutPath.reset();
                    cutPath.moveTo(-mw * .82f, my - .1f);
                    cutPath.quadTo(0f, my + 2.0f, mw * .82f, my - .1f);
                    p.setStyle(Paint.Style.STROKE);
                    p.setStrokeWidth(1.9f);
                    p.setStrokeCap(Paint.Cap.ROUND);
                    p.setColor(ink);
                    c.drawPath(cutPath, p);
                    p.setStyle(Paint.Style.FILL);
                } else {
                    drawFurryPhiltrum(c, mr, ink, my + .2f);
                    drawFurryUpperLip(c, my + .55f, mw, ink, .18f, .88f);
                }
            } else {
                float norm = (wave - .20f) / .80f;
                float depth = 2.4f + norm * maxOpen;
                drawOpenFurrySmile(c, my, mw * (.86f + .14f * norm), depth, ink, norm > .52f, useSnoutLip);
                if (!useSnoutLip) drawFurryPhiltrum(c, mr, ink, my - .35f);
            }
            return;
        }

        if (happyClosed) return;
        if ("observando".equals(emo) || "curioso".equals(emo) || "feliz".equals(emo) || "contente".equals(emo)
                || "apaixonado".equals(emo) || "orgulhoso".equals(emo) || "inspirado".equals(emo)) {
            return;
        }

        if ("empolgado".equals(emo)) {
            if (hasOpenBase) return;
            maskFurryMouth(c, mr, muzzleColor, true);
            drawOpenFurrySmile(c, my, mw * .96f, maxOpen * .88f, ink, true, useSnoutLip);
            drawFurryPhiltrum(c, mr, ink, my - .35f);
            return;
        }

        if ("dormindo".equals(emo)) {
            if (!hasOpenBase) return;
            maskFurryMouth(c, mr, muzzleColor, true);
            if (useSnoutLip) {
                cutPath.reset();
                cutPath.moveTo(-mw * .82f, my - .1f);
                cutPath.quadTo(0f, my + .75f, mw * .82f, my - .1f);
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(1.9f);
                p.setStrokeCap(Paint.Cap.ROUND);
                p.setColor(ink);
                c.drawPath(cutPath, p);
                p.setStyle(Paint.Style.FILL);
            } else {
                drawFurryPhiltrum(c, mr, ink, my + .55f);
                drawFurryUpperLip(c, my + .90f, mw, ink, 0f, .68f);
            }
            return;
        }

        if ("bravo".equals(emo)) {
            maskFurryMouth(c, mr, muzzleColor, true);
            float fw = mw * .66f;
            float fy = my + 2.2f;
            float fx = fw * .42f;
            cutPath.reset();
            cutPath.moveTo(fx - 1.4f, fy + .2f);
            cutPath.lineTo(fx + 1.4f, fy + .85f);
            cutPath.lineTo(fx - .1f, fy + 3.1f);
            cutPath.close();
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.parseColor("#fffdf8"));
            c.drawPath(cutPath, p);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.25f);
            p.setColor(ink);
            c.drawPath(cutPath, p);
            cutPath.reset();
            cutPath.moveTo(-fw, fy + 2.2f);
            cutPath.quadTo(0f, fy - 2.4f, fw, fy + 2.2f);
            p.setStrokeWidth(2.0f);
            p.setStrokeCap(Paint.Cap.ROUND);
            c.drawPath(cutPath, p);
            p.setStyle(Paint.Style.FILL);
            return;
        }

        if ("triste".equals(emo)) {
            maskFurryMouth(c, mr, muzzleColor, true);
            float sw = mw * .62f;
            float sy = my + 2.0f;
            cutPath.reset();
            cutPath.moveTo(-sw, sy + 2.4f);
            cutPath.quadTo(0f, sy - 2.0f, sw, sy + 2.4f);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.9f);
            p.setStrokeCap(Paint.Cap.ROUND);
            p.setColor(ink);
            c.drawPath(cutPath, p);
            p.setStyle(Paint.Style.FILL);
            return;
        }

        if ("assustado".equals(emo)) {
            maskFurryMouth(c, mr, muzzleColor, true);
            float rxm = Math.min(mw * .38f, 3.5f);
            float rym = Math.min(maxOpen * .62f, 3.8f);
            float cy = my + rym * .72f + .55f;
            eyePath.reset();
            eyePath.addOval(-rxm, cy - rym, rxm, cy + rym, Path.Direction.CW);
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.parseColor("#57232e"));
            c.drawPath(eyePath, p);
            c.save();
            c.clipPath(eyePath);
            p.setColor(Color.parseColor("#ef8c90"));
            c.drawOval(-rxm * .72f, cy + rym * .48f - rym * .44f, rxm * .72f, cy + rym * .48f + rym * .44f, p);
            c.restore();
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.8f);
            p.setColor(ink);
            c.drawPath(eyePath, p);
            p.setStyle(Paint.Style.FILL);
            return;
        }

        if ("dramatico".equals(emo) || "drama_morto".equals(emo)) {
            maskFurryMouth(c, mr, muzzleColor, true);
            float ww = mw * .68f;
            float wy = my + 2.0f;
            if ("drama_morto".equals(emo)) {
                cutPath.reset();
                cutPath.moveTo(1.1f, wy + .35f);
                cutPath.quadTo(1.1f, wy + 5.1f, 4.0f, wy + 4.7f);
                cutPath.quadTo(6.2f, wy + 4.3f, 5.7f, wy + .35f);
                cutPath.close();
                p.setStyle(Paint.Style.FILL);
                p.setColor(Color.parseColor("#ef8c90"));
                c.drawPath(cutPath, p);
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(1.4f);
                p.setColor(ink);
                c.drawPath(cutPath, p);
            }
            cutPath.reset();
            cutPath.moveTo(-ww, wy + .9f);
            cutPath.quadTo(-ww * .5f, wy - 1.8f, 0f, wy + .75f);
            cutPath.quadTo(ww * .5f, wy + 2.9f, ww, wy + .2f);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.9f);
            p.setStrokeCap(Paint.Cap.ROUND);
            p.setColor(ink);
            c.drawPath(cutPath, p);
            p.setStyle(Paint.Style.FILL);
            return;
        }

        if ("travesso".equals(emo)) {
            maskFurryMouth(c, mr, muzzleColor, true);
            float bw = Math.min(3.5f, mw * .36f);
            float bh = Math.min(4.2f, maxOpen * .72f);
            float by0 = my + .75f;
            cutPath.reset();
            cutPath.moveTo(-bw, by0);
            cutPath.quadTo(-bw, by0 + bh, 0f, by0 + bh);
            cutPath.quadTo(bw, by0 + bh, bw, by0);
            cutPath.close();
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.parseColor("#ef8c90"));
            c.drawPath(cutPath, p);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.5f);
            p.setColor(ink);
            c.drawPath(cutPath, p);
            drawFurryPhiltrum(c, mr, ink, my - .2f);
            drawFurryUpperLip(c, my + .18f, mw, ink, .72f, .92f);
            return;
        }

        if ("sarcastico".equals(emo)) {
            maskFurryMouth(c, mr, muzzleColor, true);
            float sw = mw * .68f;
            float sy = my + 1.65f;
            cutPath.reset();
            cutPath.moveTo(-sw * .78f, sy + 1.1f);
            cutPath.quadTo(sw * .2f, sy + 1.45f, sw, sy - 1.45f);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.9f);
            p.setStrokeCap(Paint.Cap.ROUND);
            p.setColor(ink);
            c.drawPath(cutPath, p);
            p.setStyle(Paint.Style.FILL);
            return;
        }

        if ("entediado".equals(emo)) {
            maskFurryMouth(c, mr, muzzleColor, true);
            float bw = mw * .58f;
            float by = my + 1.85f;
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.9f);
            p.setStrokeCap(Paint.Cap.ROUND);
            p.setColor(ink);
            c.drawLine(-bw, by, bw, by + .35f, p);
            p.setStyle(Paint.Style.FILL);
            return;
        }

        if ("confuso".equals(emo) || "envergonhado".equals(emo)) {
            maskFurryMouth(c, mr, muzzleColor, true);
            float cw = mw * .56f;
            float cy = my + 1.85f;
            cutPath.reset();
            cutPath.moveTo(-cw, cy + .55f);
            cutPath.quadTo(-cw * .42f, cy - 1.45f, 0f, cy + .55f);
            cutPath.quadTo(cw * .42f, cy + 2.2f, cw, cy - .18f);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(1.8f);
            p.setStrokeCap(Paint.Cap.ROUND);
            p.setColor(ink);
            c.drawPath(cutPath, p);
            p.setStyle(Paint.Style.FILL);
        }
    }

    private void drawOrganicFurryVector(
            Canvas c, float[] pose, long now, float blink, String emo, boolean happyClosed,
            int winkSide, float blushVal, boolean starEyes, float yawnVal, boolean isSpeaking, float nowSec
    ) {
        int fur = frame;
        int furLight = mix(fur, Color.WHITE, .28f);
        int furDark = shade(fur, .68f);
        int cream = Color.parseColor("#f5efe6");
        int outline = Color.parseColor("#1f242c");

        drawFurryTail(c, "", pose, nowSec);

        c.save();
        c.translate(pose[0], pose[1]);
        c.rotate(pose[2]);

        drawBackAccessories(c, now, false);

        for (int idx = 0; idx < 2; idx++) {
            int side = idx == 0 ? -1 : 1;
            c.save();
            c.translate(side * 11f, 36f + (idx == 0 ? pose[9] : pose[10]));
            c.rotate(idx == 0 ? pose[7] : pose[8]);
            p.setShader(null);
            p.setStyle(Paint.Style.FILL);
            p.setColor(furDark);
            c.drawRoundRect(-9f, -4f, 9f, 27f, 8f, 8f, p);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(2.6f);
            p.setColor(outline);
            c.drawRoundRect(-9f, -4f, 9f, 27f, 8f, 8f, p);
            p.setStyle(Paint.Style.FILL);
            p.setColor(cream);
            c.drawOval(-8f, 19f, 8f, 29f, p);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(outline);
            c.drawOval(-8f, 19f, 8f, 29f, p);
            c.restore();
        }

        p.setStyle(Paint.Style.FILL);
        p.setColor(fur);
        c.drawRoundRect(-23f, -12f, 23f, 44f, 18f, 18f, p);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(2.8f);
        p.setColor(outline);
        c.drawRoundRect(-23f, -12f, 23f, 44f, 18f, 18f, p);
        p.setStyle(Paint.Style.FILL);
        p.setColor(cream);
        c.drawOval(-13f, -3f, 13f, 36f, p);

        drawCollarAccessories(c, "", false);

        for (int idx = 0; idx < 2; idx++) {
            int side = idx == 0 ? -1 : 1;
            c.save();
            c.translate(side * 20f, 0f);
            c.rotate(idx == 0 ? pose[5] : pose[6]);
            p.setStyle(Paint.Style.FILL);
            p.setColor(fur);
            c.drawRoundRect(-7.5f, -4f, 7.5f, 30f, 7f, 7f, p);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(2.5f);
            p.setColor(outline);
            c.drawRoundRect(-7.5f, -4f, 7.5f, 30f, 7f, 7f, p);
            p.setStyle(Paint.Style.FILL);
            p.setColor(cream);
            c.drawCircle(0f, 28f, 6.5f, p);
            p.setStyle(Paint.Style.STROKE);
            p.setColor(outline);
            c.drawCircle(0f, 28f, 6.5f, p);
            c.restore();
        }

        c.save();
        c.translate(0f, -8f + pose[4]);
        c.rotate(pose[3]);
        c.translate(0f, 8f);

        for (int side : eyeSides) {
            eyePath.reset();
            eyePath.moveTo(side * 12f, -55f);
            eyePath.quadTo(side * 33f, -82f, side * 35f, -71f);
            eyePath.quadTo(side * 37f, -49f, side * 28f, -35f);
            eyePath.close();
            p.setShader(null);
            p.setStyle(Paint.Style.FILL);
            p.setColor(fur);
            c.drawPath(eyePath, p);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(2.8f);
            p.setStrokeJoin(Paint.Join.ROUND);
            p.setColor(outline);
            c.drawPath(eyePath, p);

            lidPath.reset();
            lidPath.moveTo(side * 16f, -54f);
            lidPath.quadTo(side * 29f, -72f, side * 30f, -65f);
            lidPath.quadTo(side * 31f, -52f, side * 25f, -42f);
            lidPath.close();
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.parseColor("#f4a4be"));
            c.drawPath(lidPath, p);
        }

        if (frameGradCache == null || gradCacheFrame != frame || gradCacheShell != shell || gradCacheScreen != screen) {
            gradCacheFrame = frame;
            gradCacheShell = shell;
            gradCacheScreen = screen;
            frameGradCache = new LinearGradient(0, -66, 0, -4, new int[]{furLight, fur, furDark}, new float[]{0f, .55f, 1f}, Shader.TileMode.CLAMP);
        }
        eyePath.reset();
        eyePath.moveTo(0f, -65f);
        eyePath.cubicTo(19f, -65f, 33f, -52f, 34f, -35f);
        eyePath.lineTo(42f, -27f);
        eyePath.quadTo(34f, -21f, 36f, -16f);
        eyePath.quadTo(27f, -8f, 17f, -4f);
        eyePath.quadTo(0f, 2f, -17f, -4f);
        eyePath.quadTo(-27f, -8f, -36f, -16f);
        eyePath.quadTo(-34f, -21f, -42f, -27f);
        eyePath.lineTo(-34f, -35f);
        eyePath.cubicTo(-33f, -52f, -19f, -65f, 0f, -65f);
        eyePath.close();
        p.setStyle(Paint.Style.FILL);
        p.setShader(frameGradCache);
        c.drawPath(eyePath, p);
        p.setShader(null);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(2.8f);
        p.setColor(outline);
        c.drawPath(eyePath, p);

        p.setStyle(Paint.Style.FILL);
        p.setColor(cream);
        c.drawOval(-20f, -33f, 20f, -6f, p);

        for (int side : eyeSides) {
            float cx = side * 12.5f, cy = -36f;
            p.setStyle(Paint.Style.FILL);
            p.setColor(Color.WHITE);
            c.drawOval(cx - 7.5f, cy - 8.5f, cx + 7.5f, cy + 8.5f, p);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(2.0f);
            p.setColor(outline);
            c.drawOval(cx - 7.5f, cy - 8.5f, cx + 7.5f, cy + 8.5f, p);
            p.setStyle(Paint.Style.FILL);
            p.setColor(eye);
            c.drawOval(cx - 5.2f, cy - 6.2f, cx + 5.2f, cy + 6.2f, p);
            p.setColor(Color.parseColor("#141820"));
            c.drawOval(cx - 2.6f, cy - 3.3f, cx + 2.6f, cy + 3.3f, p);
            p.setColor(Color.WHITE);
            c.drawCircle(cx - 2.0f, cy - 2.6f, 1.9f, p);
        }

        lidPath.reset();
        lidPath.moveTo(-4.5f, -26.5f);
        lidPath.quadTo(0f, -28.5f, 4.5f, -26.5f);
        lidPath.quadTo(0f, -20.5f, -4.5f, -26.5f);
        lidPath.close();
        p.setStyle(Paint.Style.FILL);
        p.setColor(outline);
        c.drawPath(lidPath, p);

        cutPath.reset();
        cutPath.moveTo(-8f, -17.5f);
        cutPath.quadTo(-4f, -13f, 0f, -17.5f);
        cutPath.quadTo(4f, -13f, 8f, -17.5f);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(2.0f);
        p.setStrokeCap(Paint.Cap.ROUND);
        p.setColor(outline);
        c.drawPath(cutPath, p);
        p.setStyle(Paint.Style.FILL);

        drawOrganicFurryOverlay(c, "", blink, emo, happyClosed, winkSide, blushVal, starEyes, yawnVal, isSpeaking, nowSec);
        drawHeadAccessoriesOnly(c, false);

        c.restore();
        c.restore();
    }

    private void drawFurryLid(Canvas c, float cx, float cy, float ew, float eh, int lidColor, int lidInk, String mode) {
        p.setStyle(Paint.Style.FILL);
        p.setColor(lidColor);
        c.drawOval(cx - ew * .64f, cy - eh * .65f, cx + ew * .64f, cy + eh * .65f, p);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeCap(Paint.Cap.ROUND);
        p.setColor(lidInk);
        if ("happy".equals(mode)) {
            p.setStrokeWidth(2.8f);
            c.drawArc(cx - ew * .48f, cy - eh * .25f, cx + ew * .48f, cy + eh * .40f, 195f, 150f, false, p);
        } else if ("sleep".equals(mode) || "blink".equals(mode)) {
            p.setStrokeWidth(2.8f);
            c.drawArc(cx - ew * .46f, cy - eh * .20f, cx + ew * .46f, cy + eh * .34f, 15f, 150f, false, p);
        } else if ("drama_x".equals(mode)) {
            float r = ew * .34f;
            p.setStrokeWidth(3.2f);
            c.drawLine(cx - r, cy - r, cx + r, cy + r, p);
            c.drawLine(cx - r, cy + r, cx + r, cy - r, p);
        }
        p.setStyle(Paint.Style.FILL);
    }

    private void drawFurryHalfLid(Canvas c, float cx, float cy, float ew, float eh, int lidColor, int lidInk, float innerDrop, float outerDrop, int side) {
        c.save();
        eyePath.reset();
        eyePath.addOval(cx - ew * .58f, cy - eh * .58f, cx + ew * .58f, cy + eh * .58f, Path.Direction.CW);
        c.clipPath(eyePath);
        float top = cy - eh * .60f;
        float h = eh * 1.15f;
        float yl = top + (side < 0 ? outerDrop : innerDrop) * h;
        float yr = top + (side < 0 ? innerDrop : outerDrop) * h;
        lidPath.reset();
        lidPath.moveTo(cx - ew * .70f, top - 6f);
        lidPath.lineTo(cx + ew * .70f, top - 6f);
        lidPath.lineTo(cx + ew * .70f, yr);
        lidPath.lineTo(cx - ew * .70f, yl);
        lidPath.close();
        p.setStyle(Paint.Style.FILL);
        p.setColor(lidColor);
        c.drawPath(lidPath, p);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(2.2f);
        p.setColor(lidInk);
        c.drawLine(cx - ew * .62f, yl, cx + ew * .62f, yr, p);
        c.restore();
        p.setStyle(Paint.Style.FILL);
    }

    private void drawOrganicFurryOverlay(
            Canvas c,
            String id,
            float blink,
            String emoRaw,
            boolean happyClosed,
            int winkSide,
            float blushVal,
            boolean starEyes,
            float yawnVal,
            boolean isSpeaking,
            float speechPhase
    ) {
        float[] r = furryRig(id);
        float lx = r[0], rx = r[1], ey = r[2], ew = r[3], eh = r[4], by = r[5], my = r[6], chx = r[7], chy = r[8];
        int lidColor = furryLidColor(id);
        int lidInk = furryLidInk(id);
        String emo = emoRaw == null ? "observando" : emoRaw.toLowerCase(java.util.Locale.ROOT);

        if ("drama_morto".equals(emo)) {
            drawFurryLid(c, lx, ey, ew, eh, lidColor, lidInk, "drama_x");
            drawFurryLid(c, rx, ey, ew, eh, lidColor, lidInk, "drama_x");
        } else if ("dormindo".equals(emo)) {
            drawFurryLid(c, lx, ey, ew, eh, lidColor, lidInk, "sleep");
            drawFurryLid(c, rx, ey, ew, eh, lidColor, lidInk, "sleep");
        } else if (happyClosed || "orgulhoso".equals(emo)) {
            drawFurryLid(c, lx, ey, ew, eh, lidColor, lidInk, "happy");
            drawFurryLid(c, rx, ey, ew, eh, lidColor, lidInk, "happy");
        } else if (blink < .5f) {
            drawFurryLid(c, lx, ey, ew, eh, lidColor, lidInk, "blink");
            drawFurryLid(c, rx, ey, ew, eh, lidColor, lidInk, "blink");
        } else {
            for (int side : eyeSides) {
                float cx = side < 0 ? lx : rx;
                if (winkSide == side) {
                    drawFurryLid(c, cx, ey, ew, eh, lidColor, lidInk, "happy");
                    continue;
                }
                if ("apaixonado".equals(emo)) {
                    p.setStyle(Paint.Style.FILL);
                    p.setColor(Color.parseColor("#ff4d88"));
                    c.drawCircle(cx - 2.3f, ey - 1.5f, 3.2f, p);
                    c.drawCircle(cx + 2.3f, ey - 1.5f, 3.2f, p);
                    cutPath.reset();
                    cutPath.moveTo(cx - 5.2f, ey - 0.5f);
                    cutPath.lineTo(cx, ey + 5.2f);
                    cutPath.lineTo(cx + 5.2f, ey - 0.5f);
                    cutPath.close();
                    c.drawPath(cutPath, p);
                } else if (starEyes || "empolgado".equals(emo) || "inspirado".equals(emo)) {
                    p.setStyle(Paint.Style.STROKE);
                    p.setStrokeWidth(2.2f);
                    p.setColor(Color.rgb(255, 245, 157));
                    c.drawLine(cx - 5f, ey - 1f, cx + 5f, ey - 1f, p);
                    c.drawLine(cx, ey - 6f, cx, ey + 4f, p);
                    p.setStyle(Paint.Style.FILL);
                }
                if ("bravo".equals(emo)) drawFurryHalfLid(c, cx, ey, ew, eh, lidColor, lidInk, .44f, .14f, side);
                else if ("triste".equals(emo)) drawFurryHalfLid(c, cx, ey, ew, eh, lidColor, lidInk, .12f, .36f, side);
                else if ("sarcastico".equals(emo) || "entediado".equals(emo)) drawFurryHalfLid(c, cx, ey, ew, eh, lidColor, lidInk, .44f, .44f, side);
                else if ("travesso".equals(emo)) drawFurryHalfLid(c, cx, ey, ew, eh, lidColor, lidInk, .34f, .16f, side);
            }
        }

        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(3f);
        p.setStrokeCap(Paint.Cap.ROUND);
        p.setColor(lidInk);
        if ("bravo".equals(emo)) {
            c.drawLine(lx - 8.5f, by - 2f, lx + 6.5f, by + 5f, p);
            c.drawLine(rx + 8.5f, by - 2f, rx - 6.5f, by + 5f, p);
        } else if ("triste".equals(emo)) {
            c.drawLine(lx - 8.5f, by + 4.5f, lx + 6f, by - 2f, p);
            c.drawLine(rx + 8.5f, by + 4.5f, rx - 6f, by - 2f, p);
        } else if ("assustado".equals(emo)) {
            c.drawArc(lx - 8f, by - 7f, lx + 8f, by + 2f, 200f, 140f, false, p);
            c.drawArc(rx - 8f, by - 7f, rx + 8f, by + 2f, 200f, 140f, false, p);
        } else if ("confuso".equals(emo)) {
            c.drawLine(lx - 8f, by + 2.5f, lx + 6f, by + 1f, p);
            c.drawArc(rx - 7.5f, by - 6.5f, rx + 7.5f, by + 2f, 200f, 140f, false, p);
        }
        p.setStyle(Paint.Style.FILL);

        float effBlush = Math.max(blushVal, "envergonhado".equals(emo) ? .95f : "apaixonado".equals(emo) ? .85f : happyClosed ? .55f : 0f);
        if (effBlush > .02f) {
            p.setColor(Color.argb(Math.min(185, (int) (145 * effBlush)), 255, 118, 156));
            c.drawOval(-chx - 8.5f, chy - 4.8f, -chx + 8.5f, chy + 4.8f, p);
            c.drawOval(chx - 8.5f, chy - 4.8f, chx + 8.5f, chy + 4.8f, p);
        }

        if ("triste".equals(emo)) {
            p.setColor(Color.argb(225, 96, 206, 255));
            for (int side : eyeSides) {
                float tx = (side < 0 ? lx : rx) + side * 4.5f;
                float ty = ey + 9.5f;
                c.drawCircle(tx, ty + 2f, 3.2f, p);
            }
        } else if ("bravo".equals(emo)) {
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(2.4f);
            p.setColor(Color.parseColor("#ff4757"));
            c.drawLine(31f, by - 12f, 39f, by - 4f, p);
            c.drawLine(39f, by - 12f, 31f, by - 4f, p);
            p.setStyle(Paint.Style.FILL);
        }

        drawFurryLiveMouth(c, id, emo, happyClosed, yawnVal, isSpeaking, speechPhase, lidInk);
    }
}
