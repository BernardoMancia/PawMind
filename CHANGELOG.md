# Changelog — PawMind

Todas as mudanças notáveis do **PawMind** são documentadas neste arquivo.

## [1.0.0] — 2026-12-10

### Lançamento Inicial Independente (Rebrand + Redesign Furry Orgânico + Assistente Pessoal)

- **Nova Identidade & Repositório Independente:** Projeto lançado de forma independente como **PawMind** (`com.manciastudios.pawmind`), com estrutura limpa (`desktop/`, `android/`, `tools/`, `docs/`), ícone próprio e banner institucional.
- **Visual 100% Furry Orgânico (Zero Caixa Quadrada):**
  - Elenco exclusivamente autoral de **5 mascotes furry cel-shaded** em alta definição (`1024×1024` RGBA transparente no PC e Android): **Palacio Corleone** (padrão), **Lupy**, **Dokkie**, **Delphy** e **Luke** (com coleira rosa e cristal).
  - Rig facial vivo sobre a arte furry (`furry_face.py` / `PetView.java`): piscadas suaves na cor do pelo, acompanhamento do cursor, **lip-sync animado durante a fala por voz**, 18 emoções expressivas (lágrimas, blush, estrelinhas, corações, veia de raiva, sono, bocejo, drama) e acessórios reposicionados organicamente (incluindo Jetpack Voador com propulsores visíveis e chamas animadas).
  - **Fallback Vetorial Furry Orgânico:** personagens criados no Estúdio PawMind agora renderizam uma cabeça furry orgânica estilizada (orelhas, bochechas felpudas, focinho e olhos expressivos) — sem moldura quadrada.
  - **Suporte a Sprite-Packs Customizados:** basta colocar frames PNG em `pets/<id>/sprites/` (`idle`, `blink`, `talking`, `happy`, `sleepy`, `angry`, `sad`, `surprised`, `love`).
- **Sistema de Assistente Pessoal & Meus Lembretes (PC & Android):**
  - Novo gerenciador **`Meus Lembretes`** (`core/reminders.py` + aba `Lembretes & Assistente`) com persistência atômica local, recorrência (`Uma vez`, `Todo dia`, `Dias úteis`, `A cada X min`), cartão interativo clicável (`Concluído ✅` / `Adiar 10 min ⏰` / `Adiar 30 min 💤`), aviso por voz e parser natural em PT-BR no Chat e no Microfone (ex.: *"me lembre às 19h30 de enviar relatório"*, *"daqui a 25 minutos tomar água"*).
  - Novo **`Modo Assistente Pessoal`** (`core/assistant_mode.py`) que pausa travessuras automáticas durante o trabalho e envia lembretes gentis de salvar (`Ctrl+S`), pausas/café e hidratação com frases personalizadas de cada mascote.
  - Menu de contexto assistant-first (Conversar, Meus Lembretes, Modo Assistente Pessoal, Central PawMind).
- **Super Cérebro LIF v7, Voz Neural, Microfone, Música & 14 Brinquedos Liberados:**
  - Núcleo neural LIF v7 compartilhado entre PC (CPU 2,2M+ sinapses / CUDA NVRTC nativo até 250M+ sinapses) e Android (até 8 GB RAM), com 14 neuromoduladores, 10 camadas cognitivas, 18 emoções, Modo Debug de Sentimentos, síntese de voz PT-BR com controle seguro de volume (`winmm.dll`), escuta de microfone (`faster-whisper`), composição musical polifônica e todos os 14 brinquedos desbloqueados.
- **Garantia Estrita Zero-Memória no Git e nos Pacotes:**
  - `.gitignore` endurecido + auditor automatizado `tools/audit_clean_repo.py` + teste de regressão `test_repo_clean_zero_memory_and_zero_secrets` garantindo que **zero** memórias aprendidas (`memory/`, `nervous.json`, `episodes.jsonl`, `reminders.json`) ou segredos jamais entrem no repositório ou no ZIP portátil.
