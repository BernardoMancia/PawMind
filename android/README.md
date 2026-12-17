<div align="center">

# PawMind Android (`v1.7.0`)

**Companheiro virtual flutuante furry de corpo inteiro com Mochila Autônoma (40 brinquedos e itens 100% livres), Radar de Notícias 100% PT-BR, Notebook PawOS + Terminal `/comandos`, Efeitos Climáticos, Super Cérebro Neural LIF v7 (14 neuromoduladores, 10 camadas cognitivas, teto estrito 8 GB RAM), Voz Expressiva PT-BR e leitor nativo de QR Code para sincronizar com o PC.**

`v1.7.0` (`versionCode 107000–107003`, `com.manciastudios.pawmind`) · Android 8.0+ (API 26–35) · APKs `universal`, `arm64-v8a`, `armeabi-v7a` e `x86_64`

</div>

---

## Novidades da `v1.7.0`

- **Paridade Completa de Autonomia, Cartões Interativos & Voz TTS (`android_brain.py`, `PetService.java`, `MainActivity.java`):**
  - Fila `deque` de ações em `AndroidBrain` (impedindo descarte de ações consecutivas no mesmo tick), habilitação de memes/post-its/petiscos/expressão livre espontânea com `PetVoiceEngine.speak()` e novos controles de voz TTS e volume dinâmico (sussurro/grito) na tela principal.
  - Despacho completo de todas as ações de cartões interativos (`dance`, `ninja`, `drama`, `fireworks`, `joke`, `roulette`, `cursor_chase`, `play_music`, `draw_art`, `play_image`, `send_meme`, `invent_meme` e todos os `take:*` dos 40 brinquedos).
- **Segurança, RAM, Bateria & Estabilidade (`v1.7.0`):**
  - `SecureKeyStore` recusa fallback silencioso em texto puro; `network_security_config.xml` bloqueia `cleartext` externo (apenas `localhost`/`127.0.0.1`); `data_extraction_rules.xml` exclui `ai_chat.xml` e memória de transferências de dispositivo; `PetMemeOverlay` valida caminho canônico dentro de `files/memory/`.
  - `DeviceRamGuard` (detecção via `Process.is64Bit()`, ignora `TRIM_MEMORY_UI_HIDDEN`), `PetView` sem dreno constante de 30 FPS por `starFxEnabled`, `PetArt` decodificando fora de `synchronized`, `PetVoiceEngine` nunca desmutando em grito (`curV == 0`) e correções de concorrência em `PetService`, `MemoryActivity`, `QrScannerActivity`, `PetStudioActivity` e `android_brain.py`.
  - Inclusão de `PRIVACIDADE.md` e `NOTICE.md` nos assets do APK e links para Política de Privacidade Online, APOIA.se, Ko-fi e Hall de Créditos.

## Novidades Anteriores (`v1.5.0`–`v1.6.x`)

- **Anatomia Completa de Todos os 30 Acessórios Furry (`PetView`):**
  - Alinhamento anatômico proporcional para corpo inteiro furry em todos os 30 acessórios combináveis (asas/asas fotônicas presas às escápulas, capa nos ombros, aura orgânica, óculos/visores na linha dos olhos, bigode/barba sob o focinho, chapéus/coroas/antenas/elmo assentados na testa e coleiras/faixas/gravatas/cachecol ancorados ao pescoço) + fones ergonômicos inclinados nas orelhas.
- **Auditoria Geral de Estabilidade, Concorrência & Paridade (`v1.5.0`):**
  - `PetService`: preservação garantida do estado do Modo Duo ao encerrar, lip-sync real ligado ao `PetVoiceEngine`, restauração de `auto_backpack` ao iniciar, sincronização de `has_stars` (`efeito_estelar`), suporte a temas de caderno em cartões interativos e roleta completa (`fireworks` + `random_accessory`).
  - `PetVoiceEngine`: sussurro nunca aumenta volume de mídia mutado (`0` permanece `0`).
  - `QrScannerActivity`, `PetMemeOverlay`, `GameOverlayHost`/`BugHuntOverlay`, `FunArcadeActivity`, `TeleportActivity`, `PetStudioActivity` e `BrainTricksActivity`: encerramento de câmera sem bloqueio da UI, clamp nas 4 bordas da tela, rotação segura em overlays de jogos, preservação de nome customizado e invalidação de cache no teletransporte.

- **Super Cérebro Neural LIF v7 & Cognição v7 (Teto 8 GB RAM):**
  - 152 núcleos, 14 neuromoduladores, 10 camadas cognitivas, teto rigoroso de 8 GB RAM (`android_8gb` 64-bit ≥ 3,3M sinapses ou `android_low` ≥ 1,14M sinapses) com downgrade automático em `onTrimMemory`.
- **Radar de Notícias 100% em Português (PT-BR):**
  - 16 fontes brasileiras oficiais verificadas (g1, Agência Brasil, BBC News Brasil, InfoMoney, Money Times, Livecoins, Tecnoblog, Canaltech, IGN Brasil e ge) em 9 categorias, com suporte a descompressão `gzip` e zero feeds em inglês.
- **Notebook PawOS & Mini-Terminal `/comandos` (`PetComputerActivity`):**
  - Jornal PT-BR, Saúde do Celular (bateria, temperatura, RAM e armazenamento), Clima em tempo real (Open-Meteo PT-BR com efeitos visuais de chuva/guarda-chuva, sol/calor e frio/cachecol no `PetView`), Cotações BRL (USD/EUR/BTC), Foco/Tarefas e Estúdio Criativo (melodias chiptune + Relatório Diário / Cápsula de Memórias).
- **Mochila Autônoma & 40 Brinquedos e Itens 100% Liberados (`BackpackShopActivity`):**
  - Zero paywall: todos os 40 brinquedos e itens, 30 acessórios combináveis, 7 temas de notebook (`classic`, `cyberpunk`, `retro`, `gold`, `pastel`, `aurora`, `vaporwave`) e extras climáticos já vêm liberados desde o início, com sincronização em 2 vias via Portal QR!
- **Auditoria Completa de Estabilidade (`v1.4.0`):**
  - Áudio `SoundEngine` 100% fora da UI thread, `PetMemeOverlay` com decodificação assíncrona com `inSampleSize`, proteção contra corrida em `PetVoiceEngine`/`QrScannerActivity`/`PetService`, backup unificado v2 (`pawmind` + retrocompatibilidade `pestinha-plus`) preservando memes/módulos/RAG e `PetView` otimizado.

## Arquiteturas e Instalação

| APK | Para qual aparelho |
|---|---|
| `PawMind_v1.7.0_arm64-v8a.apk` | **Recomendado** — quase todos os celulares Android modernos (64 bits, menor tamanho) |
| `PawMind_v1.7.0_universal.apk` | Compatível com qualquer Android (`arm64-v8a` + `armeabi-v7a` + `x86_64`) |
| `PawMind_v1.7.0_armeabi-v7a.apk` | Aparelhos Android 32 bits mais antigos (experimental) |
| `PawMind_v1.7.0_x86_64.apk` | Emuladores e tablets/Chromebooks x86_64 |

## Documentação e Licença

- Guia de desenvolvimento e compilação: [`README-DEV.md`](README-DEV.md)
- Política de privacidade: [`../PRIVACIDADE.md`](../PRIVACIDADE.md)
- Histórico de versões: [`../CHANGELOG.md`](../CHANGELOG.md)
- Licença: [GNU GPL-3.0-or-later](../LICENSE)
