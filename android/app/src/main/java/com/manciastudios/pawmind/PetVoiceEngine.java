package com.manciastudios.pawmind;

import android.content.Context;
import android.media.AudioManager;
import android.os.Handler;
import android.os.Looper;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import java.util.Locale;
import java.util.UUID;

public final class PetVoiceEngine {
    public interface SpeakingListener {
        void onSpeakingChanged(boolean speaking);
    }

    private final Context ctx;
    private final AudioManager audioManager;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private TextToSpeech tts;
    private volatile boolean ready = false;
    private volatile boolean released = false;
    private volatile boolean enabled = true;
    private volatile boolean allowDynamicVolume = true;
    private volatile float maxShoutCap = 0.85f;
    private volatile String activePetId = "palacio";
    private volatile SpeakingListener speakingListener = null;
    private String activeUtteranceId = null;
    private Integer savedStreamVol = null;
    private final Runnable restoreWatchdog = () -> {
        restoreVolumeLocked();
        notifySpeaking(false);
    };

    public PetVoiceEngine(Context context) {
        this.ctx = context.getApplicationContext();
        this.audioManager = (AudioManager) this.ctx.getSystemService(Context.AUDIO_SERVICE);
        final TextToSpeech[] holder = new TextToSpeech[1];
        TextToSpeech created = new TextToSpeech(this.ctx, status -> {
            synchronized (PetVoiceEngine.this) {
                TextToSpeech cur = this.tts != null ? this.tts : holder[0];
                if (released) {
                    if (cur != null) {
                        try { cur.stop(); } catch (Throwable ignored) {}
                        try { cur.shutdown(); } catch (Throwable ignored) {}
                    }
                    this.tts = null;
                    ready = false;
                    return;
                }
                if (status == TextToSpeech.SUCCESS && cur != null) {
                    this.tts = cur;
                    int rc = cur.setLanguage(new Locale("pt", "BR"));
                    if (rc == TextToSpeech.LANG_MISSING_DATA || rc == TextToSpeech.LANG_NOT_SUPPORTED) {
                        rc = cur.setLanguage(new Locale("pt"));
                    }
                    ready = rc != TextToSpeech.LANG_MISSING_DATA && rc != TextToSpeech.LANG_NOT_SUPPORTED;
                    cur.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                        @Override public void onStart(String utteranceId) {
                            synchronized (PetVoiceEngine.this) {
                                if (activeUtteranceId != null && !activeUtteranceId.equals(utteranceId)) return;
                            }
                            notifySpeaking(true);
                        }
                        @Override public void onDone(String utteranceId) { onUtteranceFinished(utteranceId); }
                        @Override public void onError(String utteranceId) { onUtteranceFinished(utteranceId); }
                        @Override public void onError(String utteranceId, int errorCode) { onUtteranceFinished(utteranceId); }
                        @Override public void onStop(String utteranceId, boolean interrupted) { onUtteranceFinished(utteranceId); }
                    });
                }
            }
        });
        synchronized (this) {
            holder[0] = created;
            if (released) {
                try { created.stop(); } catch (Throwable ignored) {}
                try { created.shutdown(); } catch (Throwable ignored) {}
                this.tts = null;
            } else if (this.tts == null) {
                this.tts = created;
            }
        }
    }

    public synchronized void setEnabled(boolean on) {
        this.enabled = on;
        if (!on) {
            activeUtteranceId = null;
            if (tts != null) {
                try { tts.stop(); } catch (Throwable ignored) {}
            }
            restoreVolumeLocked();
            notifySpeaking(false);
        }
    }

    private void onUtteranceFinished(String utteranceId) {
        boolean mine;
        synchronized (this) {
            mine = utteranceId == null || activeUtteranceId == null || activeUtteranceId.equals(utteranceId);
            if (mine) {
                activeUtteranceId = null;
                restoreVolumeLocked();
            }
        }
        if (mine) {
            notifySpeaking(false);
        }
    }
    public void setAllowDynamicVolume(boolean on) { this.allowDynamicVolume = on; }
    public void setMaxShoutCap(float cap) { this.maxShoutCap = Math.max(0.35f, Math.min(1.0f, cap)); }
    public void setPetId(String petId) { this.activePetId = petId == null ? "palacio" : petId.trim().toLowerCase(Locale.ROOT); }
    public void setSpeakingListener(SpeakingListener listener) { this.speakingListener = listener; }

    private void notifySpeaking(boolean speaking) {
        SpeakingListener l = speakingListener;
        if (l != null) {
            try { l.onSpeakingChanged(speaking); } catch (Throwable ignored) {}
        }
    }

    private float[] characterTimbre(String petId) {
        String pid = petId == null ? "" : petId.trim().toLowerCase(Locale.ROOT);
        switch (pid) {
            case "palacio": return new float[]{0.96f, 0.96f};
            case "lupy": return new float[]{1.05f, 1.06f};
            case "dokkie": return new float[]{1.09f, 1.07f};
            case "delphy": return new float[]{1.07f, 1.01f};
            case "luke": return new float[]{1.04f, 0.98f};
            default: return new float[]{1.0f, 1.0f};
        }
    }

    private float[] prosodyFor(String emotion, String delivery) {
        float pitch = 1.0f;
        float rate = 1.0f;
        String em = emotion == null ? "observando" : emotion.toLowerCase(Locale.ROOT);
        switch (em) {
            case "feliz": pitch = 1.12f; rate = 1.10f; break;
            case "empolgado": pitch = 1.18f; rate = 1.18f; break;
            case "contente": pitch = 1.06f; rate = 1.03f; break;
            case "curioso": pitch = 1.10f; rate = 1.06f; break;
            case "bravo": pitch = 0.96f; rate = 1.14f; break;
            case "triste": pitch = 0.86f; rate = 0.86f; break;
            case "assustado": pitch = 1.22f; rate = 1.18f; break;
            case "dramatico": pitch = 1.08f; rate = 0.94f; break;
            case "dormindo": pitch = 0.84f; rate = 0.78f; break;
            case "apaixonado": pitch = 1.08f; rate = 0.92f; break;
            case "sarcastico": pitch = 0.92f; rate = 0.93f; break;
            case "entediado": pitch = 0.88f; rate = 0.82f; break;
            case "orgulhoso": pitch = 1.04f; rate = 1.02f; break;
            case "confuso": pitch = 1.10f; rate = 0.95f; break;
            case "envergonhado": pitch = 1.08f; rate = 0.92f; break;
            case "inspirado": pitch = 1.12f; rate = 1.10f; break;
            case "travesso": pitch = 1.14f; rate = 1.12f; break;
            default: break;
        }
        float[] sig = characterTimbre(activePetId);
        pitch *= sig[0];
        rate *= sig[1];
        if ("whisper".equalsIgnoreCase(delivery)) {
            rate *= 0.88f;
            pitch *= 0.96f;
        } else if ("shout".equalsIgnoreCase(delivery)) {
            rate *= 1.08f;
            pitch *= 1.08f;
        }
        return new float[]{Math.max(0.68f, Math.min(1.42f, pitch)), Math.max(0.68f, Math.min(1.42f, rate))};
    }

    public synchronized void speak(String text, String emotion, String delivery) {
        if (released || !enabled || !ready || tts == null || text == null || text.trim().isEmpty()) return;
        String clean = text.trim();
        if (clean.length() > 280) clean = clean.substring(0, 280);
        String dlv = delivery == null ? "normal" : delivery.trim().toLowerCase(Locale.ROOT);

        if (allowDynamicVolume && audioManager != null && ("whisper".equals(dlv) || "shout".equals(dlv))) {
            int ringer = audioManager.getRingerMode();
            if (ringer == AudioManager.RINGER_MODE_NORMAL) {
                int maxV = Math.max(1, audioManager.getStreamMaxVolume(AudioManager.STREAM_MUSIC));
                int curV = audioManager.getStreamVolume(AudioManager.STREAM_MUSIC);
                if (savedStreamVol == null) savedStreamVol = curV;
                int targetV = curV;
                if ("whisper".equals(dlv)) {
                    targetV = curV <= 0 ? 0 : Math.max(1, Math.min(curV, Math.round(curV * 0.45f)));
                } else if (curV > 0) {
                    int capV = Math.max(1, Math.round(maxV * maxShoutCap));
                    int boostV = Math.min(capV, curV + Math.max(1, Math.round(maxV * 0.18f)));
                    targetV = Math.max(curV, boostV);
                } else {
                    targetV = 0;
                }
                if (targetV != curV) {
                    try { audioManager.setStreamVolume(AudioManager.STREAM_MUSIC, targetV, 0); } catch (Throwable ignored) {}
                }
                handler.removeCallbacks(restoreWatchdog);
                handler.postDelayed(restoreWatchdog, 16000L);
            }
        }

        float[] pr = prosodyFor(emotion, dlv);
        tts.setPitch(pr[0]);
        tts.setSpeechRate(pr[1]);
        String uttId = "pet_" + UUID.randomUUID().toString();
        activeUtteranceId = uttId;
        tts.speak(clean, TextToSpeech.QUEUE_FLUSH, null, uttId);
    }

    public synchronized void restoreVolumeLocked() {
        handler.removeCallbacks(restoreWatchdog);
        if (savedStreamVol != null && audioManager != null) {
            try { audioManager.setStreamVolume(AudioManager.STREAM_MUSIC, savedStreamVol, 0); } catch (Throwable ignored) {}
            savedStreamVol = null;
        }
    }

    public synchronized void shutdown() {
        released = true;
        restoreVolumeLocked();
        notifySpeaking(false);
        ready = false;
        if (tts != null) {
            try { tts.stop(); } catch (Throwable ignored) {}
            try { tts.shutdown(); } catch (Throwable ignored) {}
            tts = null;
        }
    }
}
