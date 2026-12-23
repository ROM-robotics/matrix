# $\color{#00c853}{\text{iPhone 17 Pro Max အတွက် Element X နှင့် ဗမာ ASR Pipeline}}$

ဒီစာရွက်စာတမ်းက Element X iOS ကို fork/customize လုပ်ပြီး chat group ထဲမှာ mic ကနေ အသံယူကာ **on-device Burmese ASR** နဲ့ transcript ရပြီးမှ message အဖြစ် ပို့နိုင်တဲ့ pipeline ကို အကြံပြုထားပါတယ်။

## $\color{red}{\text{ရည်ရွယ်ချက်နှင့် ကန့်သတ်ချက်များ}}$

- **Target device:** iPhone 17 Pro Max (iOS 26 / Xcode 26 environment)
- **Target app:** Element X iOS (`element-hq/element-x-ios`) ကို အခြေခံကာ customize
- **Input:** in-app mic button (chat composer အနီး)၊ အသံကို device ပေါ်မှာပဲ ဖတ်မယ်
- **Output:** Burmese transcript ကို composer ထဲ ထည့်ပြီး user က အတည်ပြု/edit ပြီးမှ ပို့မယ်
- **Privacy:** audio နဲ့ transcript ကို cloud/Gemini server ဆီ မပို့ဘဲ Apple Speech သို့မဟုတ် WhisperKit CoreML နဲ့ on-device လုပ်မယ်
- **Matrix:** Element X ရဲ့ existing `matrix-rust-sdk` send + E2EE pipeline ကို ဆက်သုံးမယ်; Matrix protocol ကို အသစ်ရေးစရာမလို

## $\color{red}{\text{အကြံပြု Pipeline Diagram}}$

```mermaid
flowchart LR
    subgraph Device["iPhone 17 Pro Max - on device"]
        MIC["AVAudioEngine<br/>16 kHz mono PCM capture"]:::blue
        PERM{"Mic permission<br/>granted?"}:::gray
        DENY["Show Settings alert<br/>no recording"]:::red
        VAD["Voice activity / press-to-talk<br/>silence auto stop"]:::green
        SUPPORT{"Burmese on-device<br/>locale supported?"}:::gray
        APPLE["Apple Speech framework<br/>SpeechTranscriber or<br/>SFSpeechRecognizer on-device"]:::blue
        WK["WhisperKit CoreML<br/>multilingual Whisper<br/>language = my"]:::blue
        FALLBACK["ASR error or low confidence<br/>retry or edit transcript"]:::red
        POST["Transcript cleanup<br/>trim + optional punctuation"]:::green
        PREVIEW["Composer preview<br/>editable Burmese transcript"]:::green
        SEND["Element X send pipeline<br/>matrix-rust-sdk + E2EE"]:::blue
    end

    HS["Matrix Homeserver<br/>encrypted room"]:::gray
    MEMBERS["Room members"]:::blue

    MIC --> PERM
    PERM -->|"no"| DENY
    PERM -->|"yes"| VAD --> SUPPORT
    SUPPORT -->|"yes"| APPLE --> POST
    SUPPORT -->|"no"| WK --> POST
    APPLE -.->|"fail"| FALLBACK
    WK -.->|"fail"| FALLBACK
    POST --> PREVIEW --> SEND --> HS --> MEMBERS

    classDef blue fill:#1565C0,stroke:#0D47A1,color:#FFFFFF,stroke-width:2px;
    classDef ctor fill:#90CAF9,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef green fill:#A5D6A7,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef red fill:#EF5350,stroke:#C62828,color:#FFFFFF,stroke-width:2px;
    classDef gray fill:#B0BEC5,stroke:#78909C,color:#263238,stroke-width:2px;
```

## $\color{red}{\text{အဆင့်လိုက် Pipeline အသေးစိတ်}}$

### $\color{cyan}{\text{အဆင့် ၁ — Microphone Capture}}$

- `AVAudioEngine` သို့မဟုတ် `AVAudioRecorder` နဲ့ mic input ယူပါ
- WhisperKit/ASR အတွက် **16 kHz, mono, PCM Float32** ပြောင်းပါ
- `AVAudioSession` ကို `.record` သို့မဟုတ် `.playAndRecord` mode သတ်မှတ်ပြီး interruption/route change ကို ကိုင်တွယ်ပါ
- Boult/voice processing လိုရင် `setVoiceProcessingEnabled(true)` သုံးနိုင်တယ်; noise များတဲ့ချိန် accuracy စမ်းပါ
- `Info.plist` မှာ `NSMicrophoneUsageDescription` (Apple Speech သုံးရင် `NSSpeechRecognitionUsageDescription` ပါ) ထည့်ပါ

### $\color{cyan}{\text{အဆင့် ၂ — Recording UX နှင့် VAD}}$

- Composer ရဲ့ mic button ကို **tap-to-start / tap-to-stop** ဒါမှမဟုတ် **hold-to-talk** ဒီဇိုင်းရွေးပါ
- အလွယ်ဆုံး MVP: tap နှိပ်ရင် recording စ၊ တစ်​ခေါက် tap သို့မဟုတ် silence 1.5–2 စက္ကန့်ရင် ရပ်
- စကားပြောနေစဉ် partial transcript ပြချင်ရင် streaming/chunked ASR သုံးပါ; MVP အတွက် recording ပြီးမှ တစ်ခါတည်း transcribe လုပ်တာ ပိုရိုးရှင်းတယ်
- Cancellation အတွက် recording ကို ပယ်ဖျက်နိုင်တဲ့ Cancel button ထားပါ

### $\color{cyan}{\text{အဆင့် ၃ — On-device Burmese ASR}}$

**Primary option — Apple Speech framework**

- iOS 26 ရဲ့ `SpeechTranscriber` / `SpeechAnalyzer` သို့မဟုတ် `SFSpeechRecognizer(locale: Locale(identifier: "my-MM"))` ကို သုံးပါ
- `requiresOnDeviceRecognition = true` သတ်မှတ်ပြီး locale ကို `supportedLocales` နဲ့ စစ်ပါ
- Burmese on-device asset မရှိရင် `supportsOnDeviceRecognition` က false ဖြစ်နိုင်လို့ runtime မှာ စစ်ပြီး error ပြပါ; cloud recognition ကို အလိုအလျောက် မသုံးပါနဲ့
- Apple Speech ရဲ့ Burmese accuracy/support ကို device ပေါ်မှာ သေချာစမ်းရပါမယ်; locale support မရှိရင် အောက်က fallback ကို သုံးပါ

**Fallback option — WhisperKit CoreML**

- [WhisperKit](https://github.com/argmaxinc/WhisperKit) ကို Swift Package Manager နဲ့ ထည့်ပါ
- Multilingual Whisper model (`large-v3-turbo` သို့မဟုတ် `medium`) ကို `language: "my"` နဲ့ run ပါ
- CoreML/Neural Engine သုံးလို့ iPhone 17 Pro Max ပေါ်မှာ on-device run နိုင်တယ်; model size နဲ့ memory ကို device ပေါ်မှာ တိုင်းပါ
- Model ကို app bundle ထဲ ထည့်ထားရင် အစကတည်းက offline; bundle မထည့်ဘဲ ပထမအကြိမ် download လုပ်ရင် download progress/error UI ထည့်ပါ
- Whisper prompt/hotwords မှာ project-specific English terms (ဥပမာ `opencode`, `matrix`, `service`) ထည့်ပြီး mixed Burmese/English accuracy ကို မြှင့်နိုင်တယ်

### $\color{cyan}{\text{အဆင့် ၄ — Transcript Post-processing}}$

- ရလာတဲ့ transcript ကို trim လုပ်ပါ; ဗမာ punctuation/space ကို အလွန်အကျွံ မပြင်ဘဲ သန့်ရှင်းရုံသာ လုပ်ပါ
- ဗမာစာသားထဲ technical English term တွေ ပါနိုင်တာကို ခွင့်ပြုပါ
- **Composer preview** မှာ transcript ကို ပြပြီး user က edit/confirm လုပ်မှ ပို့ပါ (အသံမှားဖတ်တာကို မတော်တဆ မပို့စေရန်)
- Send မလုပ်ခင် transcript ကို Element X ရဲ့ composer text field ထဲ ထည့်ထားရုံသာ လုပ်တာက အန္တရာယ်အကင်းဆုံးပါ

### $\color{cyan}{\text{အဆင့် ၅ — Matrix Sending နှင့် E2EE}}$

- Element X iOS ရဲ့ existing message composer/timeline send API ကို ဆက်သုံးပါ; Matrix room encryption (Olm/Megolm) ကို `matrix-rust-sdk` က ကိုင်တွယ်ပြီးသားဖြစ်လို့ audio ကို upload မလုပ်ဘဲ transcript ကို message အဖြစ်ပဲ ပို့ပါ
- Voice message အဖြစ် audio file ပါ ပို့ချင်ရင်တော့ `m.audio`/attachment upload သီးသန့် လိုအပ်ပြီး pipeline ပိုရှုပ်တယ်; MVP မှာ transcript-only ပိုသင့်တော်တယ်
- Group room မှာ အသုံးပြုမယ်ဆိုရင် mic button ကို room အလိုက် enable/disable လုပ်နိုင်တဲ့ setting ထည့်ပါ
- Send ပြီးရင် mic state ကို reset လုပ်ပြီး permission/error state ကို UI မှာ ရှင်းရှင်းလင်းလင်း ပြပါ

## $\color{red}{\text{Element X iOS Customization Plan}}$

### $\color{cyan}{\text{Repository နှင့် Build}}$

1. `element-hq/element-x-ios` ကို fork/clone လုပ်ပါ; license (AGPL-3.0 စည်းကမ်း) ကို စစ်ပြီး လိုက်နာပါ
2. Xcode 26 နဲ့ open လုပ်ပြီး Swift Package Dependencies ထဲ WhisperKit ထည့်ပါ
3. Signing & Capabilities မှာ Apple Developer team ရွေးပြီး iPhone 17 Pro Max ကို run target အဖြစ်ရွေးပါ
4. `Info.plist` မှာ microphone/speech usage description နဲ့ privacy manifest လိုအပ်ချက်တွေ ဖြည့်ပါ
5. Built-in Matrix SDK/rust binary version တွေကို repo lockfile အတိုင်းပဲ ထားပါ; upgrade မလုပ်ဘဲ feature ကို သီးသန့် module အနေနဲ့ ထည့်ပါ

### $\color{cyan}{\text{Code Module အကြံပြုပုံ}}$

```text
ElementX/VoiceInput/
├── VoiceInputController.swift      # mic start/stop/permission state
├── BurmeseASRService.swift         # protocol + engine selection
├── AppleSpeechEngine.swift         # SpeechTranscriber / SFSpeechRecognizer
├── WhisperKitEngine.swift          # WhisperKit CoreML fallback
├── TranscriptPostProcessor.swift   # trim/cleanup
└── VoiceInputView.swift            # mic bar + transcript preview UI
```

- `BurmeseASRService` protocol ကို `AppleSpeechEngine` နဲ့ `WhisperKitEngine` နှစ်ခုက conform လုပ်ပြီး runtime မှာ engine ရွေးပါ
- Composer view ထဲ mic button ထည့်ပြီး transcript ကို existing composer text binding ထဲ ထည့်ပါ
- UI state: `idle` → `requestingPermission` → `recording` → `transcribing` → `preview` / `error`
- App ကို background ထွက်သွားရင် recording ကို ရပ်ပါ; interruption (phone call/Siri) ဖြစ်ရင် အလိုအလျောက် cancel/retry လုပ်ပါ

## $\color{red}{\text{Implementation Phases}}$

### $\color{cyan}{\text{Phase 1 — Standalone ASR POC}}$

- Element X မပြင်ရသေးဘဲ SwiftUI test app လေးနဲ့ mic → Burmese transcript ကို စမ်းပါ
- Apple Speech on-device support ရှိမရှိနဲ့ WhisperKit model latency/memory/accuracy ကို iPhone 17 Pro Max ပေါ်မှာ တိုင်းပါ
- ဗမာစကားသီးသန့်၊ ဗမာ+English mixed၊ ဆူညံတဲ့ပတ်ဝန်းကျင် sample 10–20 ခုနဲ့ စမ်းပါ

### $\color{cyan}{\text{Phase 2 — Element X Composer Integration}}$

- Mic button ကို composer ထဲ ထည့်ပြီး transcript ကို editable preview အနေနဲ့ ပြပါ
- Send နှိပ်ရင် existing timeline send pipeline ကနေတဆင့် room ထဲ ပို့ပါ
- Permission denied, no speech, ASR failure, timeout စတဲ့ error state တွေ အကုန်ထည့်ပါ

### $\color{cyan}{\text{Phase 3 — Hardening နှင့် Testing}}$

- Airplane mode (model download ပြီးနောက်) မှာ လုံးဝ offline အလုပ်လုပ်ကြောင်း စစ်ပါ
- E2EE room နဲ့ group room မှာ ပို့/ဖတ် စမ်းပါ
- ဖုန်းခေါ်ဆိုမှု/Siri/lock screen ဝင်လာချိန် audio session interruption ကို စမ်းပါ
- Battery/CPU/memory နဲ့ latency (recording ရပ်ပြီး transcript ပေါ်ချိန်) ကို မှတ်တမ်းတင်ပါ
- ဗမာ transcript မမှန်တဲ့အခါ user edit လုပ်နိုင်ကြောင်း သေချာပါ

## $\color{red}{\text{စမ်းသပ်ရမယ့် Checklist}}$

| Test | စစ်ဆေးရန် |
| --- | --- |
| Permission | ပထမအကြိမ် mic prompt၊ ငြင်းပယ်ရင် Settings alert ပြ |
| Offline | Airplane mode မှာ ASR နဲ့ send အလုပ်လုပ် |
| Burmese | ဗမာစကားသီးသန့် transcript မှန်မှု |
| Mixed language | ဗမာ + English technical terms |
| Noise | ဆူညံတဲ့နေရာမှာ accuracy/latency |
| Interruption | ဖုန်းခေါ်/Siri/lock ဖြစ်ချိန် mic session ပြန်ကောင်း |
| E2EE | Encrypted room ထဲ transcript ပို့ပြီး အခြား device မှာ ဖတ် |
| Error | Model မရှိ/ASR fail/timeout ဖြစ်ရင် retry/error UI |

## $\color{red}{\text{လုံခြုံရေးနှင့် ဥပဒေရေးရာ သတိပြုချက်}}$

- Audio ကို on-device ပဲ ထားပြီး server/cloud မပို့ပါ; WhisperKit model download ကလွဲလို့ network မလိုပါ
- Transcript ကို auto-send မလုပ်ဘဲ edit/confirm လုပ်ခွင့်ပေးပါ
- Element X iOS license (AGPL စည်းကမ်း) နဲ့ Apple App Store privacy requirements ကို လိုက်နာပါ
- Distribution လုပ်ရင် modified source code ကို license အတိုင်း ထုတ်ဖော်ရနိုင်တာကို ကြိုတင်စစ်ပါ
- WhisperKit / Apple Speech model asset တွေရဲ့ license နဲ့ attribution ကို စစ်ပါ

References:
- [Element X iOS](https://github.com/element-hq/element-x-ios)
- [WhisperKit](https://github.com/argmaxinc/WhisperKit)
- [Apple Speech framework](https://developer.apple.com/documentation/speech)
- [Apple AVAudioEngine](https://developer.apple.com/documentation/avfaudio/avaudioengine)
- [01_markdown_header_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/01_markdown_header_rules.md)
- [05_markdown_mermaid_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/05_markdown_mermaid_rules.md)
