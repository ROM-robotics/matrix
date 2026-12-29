# $\color{#00c853}{\text{iPhone 17 Pro Max အတွက် Element X နှင့် ဗမာ ASR Pipeline}}$

ဒီစာရွက်စာတမ်းက Element X iOS ကို fork/customize လုပ်ပြီး chat group ထဲမှာ mic ကနေ အသံယူကာ ဗမာ transcript ရပြီးမှ message အဖြစ် ပို့နိုင်တဲ့ pipeline ကို အကြံပြုထားပါတယ်။ Standalone POC (`apple/poc/BurmeseASRProbe/`) နှင့် `element-x-ios` fork မှာ **model ၄ မျိုး** — Apple Speech (English, on-device), Gemini Transcribe 1 (cloud, free tier), OpenAI Transcribe (cloud, `gpt-transcribe`), OpenCode Transcribe (cloud, `gpt-transcribe`) — ကိုပဲ သုံးထားပြီး local Whisper/CoreML model အားလုံးကို ဖျက်ထားပါတယ်။ Cloud model ၃ မျိုးကို user ကိုယ်တိုင် ရွေးပြီး API key ထည့်မှသာ သုံးပါတယ်။ Element X fork မှာ `!ai` mode နဲ့ ပို့လိုက်တဲ့ message အတွက် bot reply ကို ဗမာလို translate ပြီး အသံဖတ်ပေးတဲ့ feature ကိုလည်း ထည့်ထားပါတယ်။

## $\color{red}{\text{ရည်ရွယ်ချက်နှင့် ကန့်သတ်ချက်များ}}$

- **Target device:** iPhone 17 Pro Max (iOS 26 / Xcode 27.3 environment)
- **Target app:** Element X iOS (`element-hq/element-x-ios`) ကို အခြေခံကာ customize
- **Input:** in-app mic button (chat composer အနီး)၊ အသံကို 16 kHz mono 16-bit WAV အဖြစ် record
- **Output:** Cloud model ၃ မျိုးအတွက် Burmese transcript ကို English လို translate ပြီး composer ထဲ ထည့်မယ်; user က English message ကို အတည်ပြု/edit ပြီးမှ ပို့မယ် (Apple Speech EN က English transcript ကို တိုက်ရိုက်ထည့်မယ်); `!ai` bot reply တွေကို ဗမာလို translate ပြီး အသံဖတ်မယ်
- **Privacy:** Default က on-device Apple Speech (English) ဖြစ်တယ်။ Gemini/OpenAI/OpenCode cloud model ကို user ရွေးပြီး API key ထည့်မှသာ သုံးမယ်; ထိုအခါ audio က သက်ဆိုင်ရာ cloud server ဆီ ပို့မယ်
- **Matrix:** Element X ရဲ့ existing `matrix-rust-sdk` send + E2EE pipeline ကို ဆက်သုံးမယ်; Matrix protocol ကို အသစ်ရေးစရာမလို

## $\color{red}{\text{အကြံပြု Pipeline Diagram}}$

```mermaid
flowchart LR
    subgraph Device["iPhone 17 Pro Max"]
        MIC["AVAudioRecorder<br/>16 kHz mono WAV"]:::blue
        PERM{"Mic permission<br/>granted?"}:::gray
        DENY["Show Settings alert<br/>no recording"]:::red
        VAD["Tap to record / Stop<br/>waveform feedback"]:::green
        MODEL{"ဘယ် model?"}:::gray
        APPLE["Apple Speech<br/>English on-device"]:::green
        GEM["Gemini cloud<br/>gemini-transcribe-1"]:::red
        OAI["OpenAI cloud<br/>gpt-transcribe"]:::blue
        OC["OpenCode cloud<br/>gpt-transcribe"]:::blue
        POST["Transcript cleanup<br/>trim + Burmese cleanup"]:::green
        TR["Cloud translation<br/>Burmese → English"]:::red
        PREVIEW["Composer preview<br/>editable English message"]:::green
        SEND["Element X send pipeline<br/>matrix-rust-sdk + E2EE"]:::blue
    end

    HS["Matrix Homeserver<br/>encrypted room"]:::gray
    MEMBERS["Room members"]:::blue

    MIC --> PERM
    PERM -->|"no"| DENY
    PERM -->|"yes"| VAD --> MODEL
    MODEL -->|"Apple Speech EN"| APPLE --> POST --> PREVIEW
    MODEL -->|"cloud free tier<br/>internet + API key"| GEM --> POST --> TR
    MODEL -->|"cloud<br/>internet + API key"| OAI --> POST --> TR
    MODEL -->|"cloud<br/>internet + API key"| OC --> POST --> TR
    TR -->|"English translation"| PREVIEW
    APPLE -.->|"error"| PREVIEW
    GEM -.->|"error"| PREVIEW
    OAI -.->|"error"| PREVIEW
    OC -.->|"error"| PREVIEW
    PREVIEW --> SEND --> HS --> MEMBERS

    classDef blue fill:#1565C0,stroke:#0D47A1,color:#FFFFFF,stroke-width:2px;
    classDef ctor fill:#90CAF9,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef green fill:#A5D6A7,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef red fill:#EF5350,stroke:#C62828,color:#FFFFFF,stroke-width:2px;
    classDef gray fill:#B0BEC5,stroke:#78909C,color:#263238,stroke-width:2px;
```

## $\color{red}{\text{အဆင့်လိုက် Pipeline အသေးစိတ်}}$

### $\color{cyan}{\text{အဆင့် ၁ — Microphone Capture}}$

- `AVAudioRecorder` နဲ့ 16 kHz, mono, 16-bit PCM WAV ဖြစ်အောင် record လုပ်ပါ (Gemini `audio/wav` နှင့် OpenAI/OpenCode multipart WAV အတွက် သင့်တော်)
- `AVAudioSession` ကို `.record` သို့မဟုတ် `.playAndRecord` mode သတ်မှတ်ပြီး interruption/route change ကို ကိုင်တွယ်ပါ
- Boult/voice processing လိုရင် `setVoiceProcessingEnabled(true)` သုံးနိုင်တယ်; noise များတဲ့ချိန် accuracy စမ်းပါ
- `Info.plist` မှာ `NSMicrophoneUsageDescription` နှင့် Apple Speech အတွက် `NSSpeechRecognitionUsageDescription` နှစ်ခုလိုအပ်ပါတယ်

### $\color{cyan}{\text{အဆင့် ၂ — Recording UX နှင့် VAD}}$

- Composer ရဲ့ mic button ကို **tap-to-start / tap-to-stop** ဒါမှမဟုတ် **hold-to-talk** ဒီဇိုင်းရွေးပါ
- အလွယ်ဆုံး MVP: tap နှိပ်ရင် recording စ၊ တစ်ချက် tap သို့မဟုတ် silence 1.5–2 စက္ကန့်ရင် ရပ်
- စကားပြောနေစဉ် partial transcript ပြချင်ရင် streaming/chunked ASR သုံးပါ; MVP အတွက် recording ပြီးမှ တစ်ခါတည်း transcribe လုပ်တာ ပိုရိုးရှင်းတယ်
- Recording/requesting permission အတွင်း waveform ပြပါ; ပြီးရင် Record/Stop button ကို ပြန်သုံးနိုင်အောင် keep enable လုပ်ပါ
- Cancellation အတွက် recording/request/cancel လုပ်နိုင်တဲ့ Cancel button ထားပါ

### $\color{cyan}{\text{အဆင့် ၃ — ASR (Apple Speech + Burmese Model ၃ မျိုး)}}$

**On-device English option — Apple Speech**

- iOS Speech framework ရဲ့ `SFSpeechRecognizer` ကို `en-US` နဲ့ on-device (`requiresOnDeviceRecognition = true`) run ပါ
- Model load မလိုအပ်ပါ; ပထမအကြိမ် transcribe လုပ်ချိန်မှာ Speech Recognition permission တောင်းပါ
- Audio ကို device ပေါ်မှာပဲ ထားပြီး offline အလုပ်လုပ်နိုင်ပါတယ် (en-US on-device asset ရှိပြီးသားဖြစ်ရမယ်)

**Cloud option ၁ — Gemini Transcribe 1 (free tier)**

- Google Gemini API ရဲ့ `gemini-transcribe-1` ကို `POST https://generativelanguage.googleapis.com/v1beta/interactions` သို့ inline base64 WAV (`type: audio`, `mime_type: audio/wav`) နဲ့ ပို့ပါ
- `generation_config.transcription_config.language_codes: ["my-MM"]` နှင့် default verbatim mode သုံးပါ
- User ကိုယ်တိုင် [Google AI Studio](https://aistudio.google.com/apikey) ကနေ ရယူထားတဲ့ free-tier API key ကို iOS Keychain မှာ သိမ်းပါ; source code/Repo/Git ထဲ ဘယ်တော့မှ မထည့်ပါ
- Internet လိုအပ်ပြီး free-tier limit (30 requests/min · 100,000 tokens/min · 300 requests/day) ရှိတယ်; free-tier content ကို Google က product ပိုကောင်းအောင် သုံးနိုင်တယ်

**Cloud option ၂ — OpenAI Transcribe (`gpt-transcribe`)**

- `POST https://api.openai.com/v1/audio/transcriptions` ကို multipart form-data (`file` WAV, `model=gpt-transcribe`, `languages[]=my`) နဲ့ ပို့ပါ
- User ကိုယ်တိုင် [OpenAI API keys](https://platform.openai.com/api-keys) ကနေ ရယူထားတဲ့ API key ကို iOS Keychain (`openai-api-key`) မှာ သိမ်းပါ; source code/Repo/Git ထဲ ဘယ်တော့မှ မထည့်ပါ
- Internet နှင့် OpenAI API credits/balance လိုအပ်ပြီး file size guard က 25 MB ဖြစ်တယ်; audio ကို OpenAI ဆီ ပို့တယ်

**Cloud option ၃ — OpenCode Transcribe (`gpt-transcribe`)**

- `POST https://opencode.ai/inference/openai/v1/audio/transcriptions` ကို OpenAI-compatible multipart form-data (`file` WAV, `model=gpt-transcribe`, `languages[]=my`) နဲ့ ပို့ပါ
- User ကိုယ်တိုင် [OpenCode Console](https://opencode.ai/console) ကနေ ရယူထားတဲ့ API key (`oc_sk_...`) ကို iOS Keychain (`opencode-api-key`) မှာ သိမ်းပါ
- Internet နှင့် OpenCode credits/balance လိုအပ်ပြီး file size guard က 25 MB ဖြစ်တယ်; audio ကို OpenCode ဆီ ပို့တယ်

### $\color{cyan}{\text{အဆင့် ၄ — Transcript Post-processing နှင့် English Translation}}$

- ရလာတဲ့ transcript ကို trim လုပ်ပါ; ဗမာ punctuation/space ကို အလွန်အကျွံ မပြင်ဘဲ သန့်ရှင်းရုံသာ လုပ်ပါ
- ဗမာစာသားထဲ technical English term တွေ ပါနိုင်တာကို ခွင့်ပြုပါ
- **Cloud model ၃ မျိုး** အတွက် ဗမာ transcript ကို သက်ဆိုင်ရာ provider ရဲ့ text model နဲ့ English လို translate လုပ်ပါ (Gemini `gemini-flash-lite-latest` → `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite`, OpenAI `gpt-5.4-mini` → `gpt-5.6-luna` → `gpt-6-luna`, OpenCode `glm-5.3-flash` → `minimax-m3.1-flash` → `deepseek-v4.1-flash`)။ Name/technical term/shell command/code/URL/number တွေကို မပျက်အောင်ထားပြီး English translation သီးသန့်ပဲ ပြန်ခိုင်းပါ; model မရှိတော့ရင် fallback ကို အလိုအလျောက် ပြောင်းသုံးပါ
- **Composer preview** မှာ English message ကို ပြပြီး user က edit/confirm လုပ်မှ ပို့ပါ (အသံမှားဖတ်တာ/translation မှားတာကို မတော်တဆ မပို့စေရန်)
- Send မလုပ်ခင် English message ကို Element X ရဲ့ composer text field ထဲ ထည့်ထားရုံသာ လုပ်တာက အန္တရာယ်အကင်းဆုံးပါ; auto-send မလုပ်ပါ

### $\color{cyan}{\text{အဆင့် ၅ — Matrix Sending နှင့် E2EE}}$

- Element X iOS ရဲ့ existing message composer/timeline send API ကို ဆက်သုံးပါ; Matrix room encryption (Olm/Megolm) ကို `matrix-rust-sdk` က ကိုင်တွယ်ပြီးသားဖြစ်လို့ audio ကို upload မလုပ်ဘဲ transcript ကို message အဖြစ်ပဲ ပို့ပါ
- Voice message အဖြစ် audio file ပါ ပို့ချင်ရင်တော့ `m.audio`/attachment upload သီးသန့် လိုအပ်ပြီး pipeline ပိုရှုပ်တယ်; MVP မှာ transcript-only ပိုသင့်တော်တယ်
- Group room မှာ အသုံးပြုမယ်ဆိုရင် mic button ကို room အလိုက် enable/disable လုပ်နိုင်တဲ့ setting ထည့်ပါ
- Send ပြီးရင် mic state ကို reset လုပ်ပြီး permission/error state ကို UI မှာ ရှင်းရှင်းလင်းလင်း ပြပါ

## $\color{red}{\text{Element X iOS Customization Plan}}$

### $\color{cyan}{\text{Repository နှင့် Build}}$

1. `element-hq/element-x-ios` ကို fork/clone လုပ်ပါ; license (AGPL-3.0 စည်းကမ်း) ကို စစ်ပြီး လိုက်နာပါ
2. Xcode 26/27 နဲ့ `ElementX.xcodeproj` ကို open လုပ်ပါ (WhisperKit သို့မဟုတ် local model မလိုပါ)
3. Signing & Capabilities မှာ Apple Developer/Personal team ရွေးပြီး iPhone 17 Pro Max ကို run target အဖြစ်ရွေးပါ
4. `Info.plist` မှာ `NSMicrophoneUsageDescription`၊ `NSSpeechRecognitionUsageDescription` နှင့် privacy manifest လိုအပ်ချက်တွေ ဖြည့်ပါ
5. Built-in Matrix SDK/rust binary version တွေကို repo lockfile အတိုင်းပဲ ထားပါ; upgrade မလုပ်ဘဲ feature ကို သီးသန့် module အနေနဲ့ ထည့်ပါ

### $\color{cyan}{\text{Code Module အကြံပြုပုံ}}$

```text
ElementX/Sources/Services/BurmeseASR/
├── BurmeseASRService.swift         # protocol + ASRModel (4 choices)
├── AppleSpeechEngine.swift         # Apple Speech English on-device
├── GeminiEngine.swift              # Gemini cloud Interactions API
├── OpenAITranscriptionEngine.swift # OpenAI / OpenCode cloud multipart API
├── CloudKeyStore.swift             # provider API keys in Keychain
├── BurmeseTranslationService.swift # !ai reply → Burmese translation + speech summary provider fallback
├── GeminiTextToSpeechEngine.swift  # Gemini free-tier TTS (gemini-3.8-flash-tts) Burmese WAV
├── BurmeseSpeechSynthesizer.swift  # Gemini TTS playback + Apple en-US English fallback queue
└── BurmeseAudioRecorder.swift      # 16 kHz mono WAV + level meter

ElementX/Sources/Screens/BurmeseASR/
├── BurmeseASRController.swift      # mic start/stop/permission/model/key state
└── BurmeseASRSheet.swift           # model/key UI + waveform + recorder
```

- `BurmeseASRService` protocol ကို `AppleSpeechEngine` (on-device English), `GeminiEngine` (Gemini cloud), `OpenAITranscriptionEngine` (OpenAI/OpenCode cloud) က conform လုပ်ပြီး ရွေးထားတဲ့ model အလိုက် engine ဖန်တီးပါ
- Standalone POC ရဲ့ source ကို `apple/poc/BurmeseASRProbe/` မှာ ကြည့်နိုင်ပြီး Element X composer integration ကို `~/Desktop/Git/element-x-ios` fork (`release/26.12.3` base) မှာ အကောင်အထည်ဖော်ထားပါတယ်
- Composer toolbar ရဲ့ attachment picker ဘေးမှာ `waveform.badge.mic` button ထည့်ပြီး **Burmese Voice Input** sheet ဖွင့်ပါတယ်
- Sheet ထဲမှာ model ၄ မျိုး ရွေး၊ cloud model ၃ မျိုးအတွက် API key (Keychain) ထည့်ပြီး Record/Stop လုပ်နိုင်ပါတယ်; model load မလိုပါ
- Transcribe ပြီးရင် cloud model ၃ မျိုးအတွက် ဗမာ transcript ကို English လို translate လုပ်ပြီးမှ composer text field ထဲ ထည့်ကာ sheet ပိတ်ပါတယ်; user က English message ကို edit/confirm လုပ်ပြီး **Send** နှိပ်မှ room ထဲ ပို့ပါတယ် (auto-send မလုပ်ပါ)
- UI state: `idle` → `requestingPermission` → `recording` → `transcribing` → `translating` → `preview` / `error`
- App ကို background ထွက်သွားရင် recording ကို ရပ်ပါ; interruption (phone call/Siri) ဖြစ်ရင် အလိုအလျောက် cancel/retry လုပ်ပါ

## $\color{red}{\text{Implementation Phases}}$

### $\color{cyan}{\text{Phase 1 — Standalone ASR POC}}$

- Element X မပြင်ရသေးဘဲ SwiftUI test app (`apple/poc/BurmeseASRProbe`) နဲ့ mic → Burmese transcript ကို စမ်းပါ
- Apple Speech (English, on-device), Gemini Transcribe 1, OpenAI `gpt-transcribe`, OpenCode `gpt-transcribe` တို့ရဲ့ latency/memory/accuracy ကို iPhone 17 Pro Max ပေါ်မှာ တိုင်းပါ
- ဗမာစကားသီးသန့်၊ ဗမာ+English mixed၊ ဆူညံတဲ့ပတ်ဝန်းကျင် sample 10–20 ခုနဲ့ စမ်းပါ

### $\color{cyan}{\text{Phase 2 — Element X Composer Integration}}$

- `element-x-ios` fork (`release/26.12.3` base) ထဲမှာ `ElementX/Sources/Services/BurmeseASR/` (engines + recorder) နှင့် `ElementX/Sources/Screens/BurmeseASR/` (controller + sheet UI) ထည့်ပြီးသားဖြစ်ပါတယ်
- Composer toolbar ရဲ့ attachment picker ဘေးက mic button က Burmese Voice Input sheet ဖွင့်ပြီး transcript ကို composer text field ထဲ ထည့်ပါတယ်; user က **Send** နှိပ်မှ existing timeline send pipeline ကနေတဆင့် room ထဲ ပို့ပါတယ်
- `project.yml`/`target.yml` ထဲက WhisperKit SPM package နှင့် `Models` folder reference ကို ဖယ်ထားပြီး `ElementX/Sources/Services/BurmeseASR/` (engines + `CloudKeyStore`) နှင့် `ElementX/Sources/Screens/BurmeseASR/` (controller + sheet UI) ကို ထည့်ထားပါတယ်
- Permission denied, no speech, ASR failure, timeout, Gemini network/key error စတဲ့ error state တွေ အကုန်ထည့်ထားပါတယ်
- Composer mode မှာ `!ai` နှင့် `!cmd` ရွေးထားရင် ပို့တဲ့အချိန် prefix ကို အလိုအလျောက် ထည့်ပါတယ်
- `matrix_term_bot.py` က `!ai` reply chunk တိုင်းမှာ user message ကို Matrix reply လုပ်ပေးပြီး Element X က `TextRoomTimelineItem.isAIReply` နဲ့ ခွဲခြားကာ `BurmeseTranslationService` + `BurmeseSpeechSynthesizer` နဲ့ ဗမာ translation နှင့် အသံဖတ်ခြင်းကို လုပ်ပါတယ်; full translation ကို chat မှာပြပြီး TTS အတွက် concise summary ကိုသာ ဖတ်ပါတယ်။ room ဖွင့်ထားစဉ် အသစ်ရောက်တဲ့ reply ကို auto လုပ်ပြီး အဟောင်း reply အတွက် button နဲ့ manual လုပ်နိုင်ပါတယ်
- iOS `AVSpeechSynthesizer` မှာ ဗမာအသံ မပါဝင်သဖြင့် ဗမာအသံဖတ်ခြင်းကို Gemini free-tier TTS (`gemini-3.8-flash-tts`) နဲ့ summary ဖတ်ပြီး Gemini key မရှိ/error/quota ဖြစ်ရင် Apple en-US voice နဲ့ English summary ကို ဖတ်ပါတယ် (screen ပေါ်မှာ ဗမာ full translation ဆက်ပြ)

### $\color{cyan}{\text{Phase 3 — Hardening နှင့် Testing}}$

- Apple Speech (EN) အတွက် Airplane mode မှာ လုံးဝ offline အလုပ်လုပ်ကြောင်း စစ်ပါ
- Gemini cloud အတွက် internet မရှိရင်/key မှားရင် error ရှင်းရှင်းလင်းလင်း ပြကြောင်း စစ်ပါ
- E2EE room နဲ့ group room မှာ ပို့/ဖတ် စမ်းပါ
- ဖုန်းခေါ်ဆိုမှု/Siri/lock screen ဝင်လာချိန် audio session interruption ကို စမ်းပါ
- Battery/CPU/memory နဲ့ latency (recording ရပ်ပြီး transcript ပေါ်ချိန်) ကို မှတ်တမ်းတင်ပါ
- ဗမာ transcript မမှန်တဲ့အခါ user edit လုပ်နိုင်ကြောင်း သေချာပါ
- `!ai` reply ကို ဗမာလို translate ပြီး full translation ကို chat မှာပြ၊ Gemini TTS (`gemini-3.8-flash-tts`) ဗမာအသံနဲ့ summary ကိုသာ ဖတ်ကြောင်း၊ chunk များအစဉ်လိုက်ဖတ်ကြောင်း၊ stop/read aloud/retry buttons အလုပ်လုပ်ကြောင်း စမ်းပါ
- Gemini key မရှိ/ဖျက်ထား/network ပိတ်ထားချိန်မှာ Apple en-US voice နဲ့ English reply ဖတ်ပြီး screen ပေါ်မှာ ဗမာ translation ဆက်ပေါ်ကြောင်း စမ်းပါ
- `!cmd` output နှင့် အခြား message များမှာ `!ai` reply translation/TTS မပေါ်ကြောင်း စမ်းပါ

## $\color{red}{\text{စမ်းသပ်ရမယ့် Checklist}}$

| Test | စစ်ဆေးရန် |
| --- | --- |
| Permission | ပထမအကြိမ် mic prompt၊ Apple Speech အတွက် Speech Recognition prompt၊ ငြင်းပယ်ရင် Settings alert ပြ |
| Composer insert | Cloud model မှ Burmese Voice Input sheet ထွက်လာရင် English translation က composer text field ထဲ ရောက်ပြီး user edit/confirm + Send နှိပ်မှသာ room ထဲ ပို့ |
| Offline | Airplane mode မှာ Apple Speech (EN) ASR နှင့် send အလုပ်လုပ် |
| Cloud | Gemini/OpenAI/OpenCode ရွေးပြီး API key ထည့်၊ internet ရှိရင် ဗမာ transcript → English translation ထွက်; internet မရှိရင် error ပြ |
| Burmese | ဗမာစကားသီးသန့် transcript မှန်မှု |
| Mixed language | ဗမာ + English technical terms |
| Noise | ဆူညံတဲ့နေရာမှာ accuracy/latency |
| Interruption | ဖုန်းခေါ်/Siri/lock ဖြစ်ချိန် mic session ပြန်ကောင်း |
| E2EE | Encrypted room ထဲ transcript ပို့ပြီး အခြား device မှာ ဖတ် |
| Error | Model မရှိ/ASR fail/timeout/network/key error ဖြစ်ရင် retry/error UI |
| `!ai` reply | `!ai` mode နဲ့ ပို့ပြီး bot reply ရောက်လာရင် ဗမာ full translation ပေါ်ပြီး summary ကို အသံဖတ်ခြင်း၊ chunk များအစဉ်လိုက်၊ stop/read aloud/retry အလုပ်လုပ် |
| `!cmd` scope | `!cmd` output နှင့် အခြား message များမှာ `!ai` reply translation/TTS မပေါ် |

## $\color{red}{\text{လုံခြုံရေးနှင့် ဥပဒေရေးရာ သတိပြုချက်}}$

- Default က audio ကို on-device ပဲ ထားပြီး server/cloud မပို့ပါ; Apple Speech ကလွပ် network မလိုပါ
- Gemini/OpenAI/OpenCode cloud ကို user ကိုယ်တိုင် ရွေးမှသာ audio က သက်ဆိုင်ရာ server ဆီ ပို့ပါ; API key များကို Keychain မှာ သိမ်းပြီး code/plist/Git ထဲ ဘယ်တော့မှ မထည့်ပါ
- Transcript ကို auto-send မလုပ်ဘဲ edit/confirm လုပ်ခွင့်ပေးပါ
- Element X iOS license (AGPL စည်းကမ်း) နဲ့ Apple App Store privacy requirements ကို လိုက်နာပါ
- Distribution လုပ်ရင် modified source code ကို license အတိုင်း ထုတ်ဖော်ရနိုင်တာကို ကြိုတင်စစ်ပါ
- OpenAI/OpenCode/Gemini API terms, data retention နှင့် credits/billing ကို စစ်ပါ

References:
- [Element X iOS](https://github.com/element-hq/element-x-ios)
- [Apple Speech framework — SFSpeechRecognizer](https://developer.apple.com/documentation/speech/sfspeechrecognizer)
- [OpenAI — File transcription (gpt-transcribe)](https://platform.openai.com/docs/guides/speech-to-text)
- [OpenAI API keys](https://platform.openai.com/api-keys)
- [OpenCode Console API](https://opencode.ai/docs/console/api/)
- [OpenCode Console models and transcription endpoints](https://opencode.ai/docs/zen/)
- [Gemini API — Audio transcription](https://ai.google.dev/gemini-api/docs/transcribe)
- [Gemini Transcribe 1 model](https://ai.google.dev/gemini-api/docs/models/gemini-transcribe-1)
- [Gemini Interactions API](https://ai.google.dev/api/interactions)
- [Google AI Studio API key](https://aistudio.google.com/apikey)
- [02_how_to_build_in_mac.md](02_how_to_build_in_mac.md)
- [03_asr_models_and_flow.md](03_asr_models_and_flow.md)
- [Apple AVAudioEngine](https://developer.apple.com/documentation/avfaudio/avaudioengine)
- [01_markdown_header_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/01_markdown_header_rules.md)
- [05_markdown_mermaid_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/05_markdown_mermaid_rules.md)
