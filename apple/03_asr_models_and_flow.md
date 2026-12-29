# $\color{#00c853}{\text{Burmese ASR Probe — Model ၄ မျိုးနှင့် ASR Flow}}$

ဒီစာရွက်စာတမ်းက `apple/poc/BurmeseASRProbe/` နှင့် `element-x-ios` fork ထဲမှာ သုံးတဲ့ ASR model **၄ မျိုး** — Apple Speech (English, on-device), Gemini Transcribe 1 (cloud, free tier), OpenAI Transcribe (cloud, `gpt-transcribe`), OpenCode Transcribe (cloud, `gpt-transcribe`) — ရဲ့ အရင်းအမြစ်၊ သိမ်းဆည်းပုံ၊ ချိတ်ဆက်ပုံနှင့် run လုပ်ပုံကို ရှင်းပြထားပါတယ်။ Element X fork မှာ cloud model ၃ မျိုးက ဗမာ transcript ကို အရင်ရပြီး **English လို translate** လုပ်ကာ composer ထဲ ထည့်ပေးပါတယ်; user က English message ကို edit လုပ်ပြီးမှ **Send** နှိပ်ရပါတယ်။ Local Whisper/CoreML model ဖိုင်များနှင့် WhisperKit code များကို အားလုံး ဖယ်ရှားထားပါတယ်။

## $\color{red}{\text{Model ၄ မျိုး ဘယ်မှာရှိလဲ}}$

| # | Model | အသေးစိတ် | ဘယ်ကလာ | ဘယ်မှာ သိမ်းတယ် | လိုအပ်ချက် |
| --- | --- | --- | --- | --- | --- |
| 1 | Apple Speech (`en-US`) | iOS Speech framework · English on-device | iOS built-in `SFSpeechRecognizer` | iOS on-device asset (app bundle မလို) | Speech Recognition permission · offline (asset ရှိပြီးသားဖြစ်ရမယ်) |
| 2 | `gemini-transcribe-1` | Google Gemini Transcribe 1 · cloud · free tier | `https://generativelanguage.googleapis.com/v1beta/interactions` | Cloud မှာ run; app ထဲ API key ကို iOS Keychain မှာ သိမ်း | Internet + Google AI Studio API key |
| 3 | `gpt-transcribe` (OpenAI) | OpenAI Audio Transcriptions API · cloud | `https://api.openai.com/v1/audio/transcriptions` | Cloud မှာ run; app ထဲ API key ကို iOS Keychain မှာ သိမ်း | Internet + OpenAI API key + credits |
| 4 | `gpt-transcribe` (OpenCode) | OpenCode Console inference gateway · cloud | `https://opencode.ai/inference/openai/v1/audio/transcriptions` | Cloud မှာ run; app ထဲ API key ကို iOS Keychain မှာ သိမ်း | Internet + OpenCode API key (`oc_sk_...`) + credits |

**မှတ်ချက်:** App ထဲမှာ model ရွေးတဲ့ menu တစ်ခုတည်းရှိပြီး အထက်ပါ ၄ မျိုးကိုပဲ ရွေးနိုင်ပါတယ်။ အားလုံးမှာ model load မလုပ်ရပါဘူး။ Cloud model ၃ မျိုးအတွက် user ကိုယ်တိုင် API key ထည့်ရပါတယ် — code/Repo ထဲ ဘယ်တော့မှ hardcode မထားပါဘူး။

## $\color{red}{\text{Model Flow Diagram}}$

```mermaid
flowchart TD
    START["App ဖွင့်ပြီး Model menu ရွေး"]:::ctor
    PICK{"ဘယ် model?"}:::gray

    APPLE["Apple Speech<br/>English on-device"]:::green
    GEMINI["Gemini Transcribe 1<br/>cloud free tier"]:::red
    OPENAI["OpenAI Transcribe<br/>cloud gpt-transcribe"]:::blue
    OPENCODE["OpenCode Transcribe<br/>cloud gpt-transcribe"]:::blue

    KEY{"API key ရှိပြီးလား?"}:::gray
    KEYIN["API key ထည့်<br/>iOS Keychain မှာ သိမ်း"]:::blue

    REC["Record enable<br/>အသံဖမ်း"]:::green
    APTR["Apple Speech en-US<br/>SFSpeechRecognizer on-device"]:::green
    GTR["POST /v1beta/interactions<br/>inline base64 WAV + my-MM"]:::red
    OATR["POST /v1/audio/transcriptions<br/>multipart WAV + gpt-transcribe + my"]:::blue
    OCTR["POST /inference/openai/v1/audio/transcriptions<br/>multipart WAV + gpt-transcribe + my"]:::blue
    ATR["English transcript<br/>edit / copy"]:::green
    BTR["Burmese transcript"]:::green
    TRANS["Translate Burmese to English<br/>Gemini 2.5 Flash Lite / GPT-5.4 mini / GLM 5.3 Flash"]:::red
    COMPOSER["English message in Element X composer<br/>editable · not auto-sent"]:::green
    SEND["User taps Send"]:::blue

    START --> PICK
    PICK -->|"Apple Speech"| APPLE --> REC
    PICK -->|"Gemini"| GEMINI --> KEY
    PICK -->|"OpenAI"| OPENAI --> KEY
    PICK -->|"OpenCode"| OPENCODE --> KEY
    KEY -->|"မရှိ"| KEYIN --> REC
    KEY -->|"ရှိ"| REC
    REC --> APTR --> ATR --> COMPOSER
    REC --> GTR --> BTR --> TRANS --> COMPOSER
    REC --> OATR --> BTR
    REC --> OCTR --> BTR
    COMPOSER --> SEND

    classDef blue fill:#1565C0,stroke:#0D47A1,color:#FFFFFF,stroke-width:2px;
    classDef ctor fill:#90CAF9,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef green fill:#A5D6A7,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef red fill:#EF5350,stroke:#C62828,color:#FFFFFF,stroke-width:2px;
    classDef gray fill:#B0BEC5,stroke:#78909C,color:#263238,stroke-width:2px;
```

## $\color{red}{\text{Apple Speech (English, On-Device) ချိတ်ဆက်ပုံ}}$

- `AppleSpeechEngine` က `SFSpeechRecognizer(locale: Locale(identifier: "en-US"))` ကိုသုံးပြီး `SFSpeechURLRecognitionRequest` မှာ `requiresOnDeviceRecognition = true` သတ်မှတ်ပါတယ်။
- Model load မလိုအပ်လို့ Record ကို တန်းနှိပ်နိုင်ပါတယ်။
- ပထမအကြိမ် transcribe လုပ်ချိန်မှာ `SFSpeechRecognizer.requestAuthorization` က Speech Recognition permission တောင်းပါတယ်။ `Info.plist` ထဲက `NSSpeechRecognitionUsageDescription` ကို သုံးပါတယ်။
- Recording ပြီးရင် `SFSpeechURLRecognitionRequest` နဲ့ on-device ကို transcribe လုပ်ပြီး `bestTranscription.formattedString` ကို ပြန်ပါတယ်။ Transcript title ကို `English transcript` လို့ ပြပါတယ်။
- ဒီ option က English သီးသန့်ဖြစ်ပြီး ဗမာအတွက် Gemini/OpenAI/OpenCode cloud ကို ရွေးရပါမယ်။

## $\color{red}{\text{Cloud API Key ချိတ်ဆက်ပုံ}}$

- `CloudKeyStore` က API key များကို **iOS Keychain** (`kSecClassGenericPassword`, `kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly`) မှာ provider အလိုက် သီးသန့် သိမ်းပါတယ်:
  - `gemini-api-key` — Google AI Studio
  - `openai-api-key` — OpenAI
  - `opencode-api-key` — OpenCode Console
- Key ကို app UI ထဲက SecureField မှာ ထည့်ပြီး **Save** နှိပ်ရပါတယ်; **Remove** နှိပ်ရင် Keychain ကနေ ဖျက်ပါတယ်။
- Source code, plist, Git ထဲ key မပါပါ။
- Cloud model ရွေးထားပြီး key မရှိသေးရင် **Record** button disable ဖြစ်ပြီး status မှာ `API key missing — enter your key below` ပြပါတယ်။

## $\color{red}{\text{Gemini Transcribe 1 Request ပုံစံ}}$

```http
POST https://generativelanguage.googleapis.com/v1beta/interactions
x-goog-api-key: <user API key>
Content-Type: application/json

{
  "model": "gemini-transcribe-1",
  "input": [
    { "type": "audio", "data": "<base64 WAV>", "mime_type": "audio/wav" }
  ],
  "generation_config": {
    "transcription_config": {
      "language_codes": ["my-MM"],
      "mode": { "type": "verbatim" }
    }
  }
}
```

- Recording ကို 16 kHz mono 16-bit WAV အဖြစ် base64 ပြောင်းပြီး inline `audio` block နဲ့ ပို့ပါတယ် (50 MB အထက် ကြီးရင် error ပြပါတယ်)။
- Response က `output_text` သို့မဟုတ် `steps[].content[].text` / `outputs[].text` ထဲက စာသားကို ဖတ်ပါတယ်။
- **Free tier အကန့်အသတ်:** 30 requests/min · 100,000 tokens/min · 300 requests/day (project တစ်ခုချင်းစီအတွက်; နေ့စဉ် quota ကို Pacific midnight မှာ reset)။ Free tier မှာ ပို့တဲ့ content ကို Google က product ပိုကောင်းအောင် သုံးနိုင်ပါတယ်။ Internet လိုအပ်ပါတယ်။

## $\color{red}{\text{OpenAI နှင့် OpenCode Transcribe Request ပုံစံ}}$

နှစ်ခုလုံးက OpenAI-compatible multipart `/audio/transcriptions` endpoint ကို သုံးပြီး model ID `gpt-transcribe`, language `my` ပို့ပါတယ်။

| Provider | Endpoint | Authorization | Model |
| --- | --- | --- | --- |
| OpenAI | `https://api.openai.com/v1/audio/transcriptions` | `Bearer <OpenAI API key>` | `gpt-transcribe` |
| OpenCode | `https://opencode.ai/inference/openai/v1/audio/transcriptions` | `Bearer <OpenCode API key oc_sk_...>` | `gpt-transcribe` |

```http
POST <endpoint>
Authorization: Bearer <user API key>
Content-Type: multipart/form-data; boundary=Boundary-...

--Boundary-...
Content-Disposition: form-data; name="model"

gpt-transcribe
--Boundary-...
Content-Disposition: form-data; name="languages[]"

my
--Boundary-...
Content-Disposition: form-data; name="file"; filename="recording.wav"
Content-Type: audio/wav

<WAV bytes>
--Boundary-...--
```

- Recording WAV ကို 16 kHz mono 16-bit PCM အဖြစ် ဖမ်းပြီး multipart form-data နဲ့ ပို့ပါတယ်။ File size guard က **25 MB** ဖြစ်ပါတယ်။
- Response JSON ထဲက `text` ကို transcript အဖြစ် ယူပါတယ်; error ဖြစ်ရင် `error.message` ကို ပြပါတယ်။
- OpenAI API အတွက် [platform.openai.com/api-keys](https://platform.openai.com/api-keys) ကနေ key ယူပါ; OpenCode API အတွက် [opencode.ai/console](https://opencode.ai/console) မှာ API key (`oc_sk_...`) ဖန်တီးပါ။ နှစ်ခုလုံး internet နှင့် credits/balance လိုအပ်ပါတယ်။

```mermaid
flowchart LR
    MIC["Record WAV<br/>16 kHz mono"]:::ctor
    BODY["multipart form-data<br/>file + model + languages[]=my"]:::blue
    KEY["Keychain API key<br/>Authorization Bearer"]:::blue
    API["OpenAI or OpenCode endpoint<br/>gpt-transcribe"]:::red
    PARSE["Parse JSON text"]:::green
    OUT["Burmese transcript"]:::green

    MIC --> BODY --> API
    KEY --> API
    API --> PARSE --> OUT

    classDef blue fill:#1565C0,stroke:#0D47A1,color:#FFFFFF,stroke-width:2px;
    classDef ctor fill:#90CAF9,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef green fill:#A5D6A7,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef red fill:#EF5350,stroke:#C62828,color:#FFFFFF,stroke-width:2px;
    classDef gray fill:#B0BEC5,stroke:#78909C,color:#263238,stroke-width:2px;
```

## $\color{red}{\text{Cloud Transcript ကို English သို့ Translate လုပ်ခြင်း}}$

Element X fork မှာ Gemini/OpenAI/OpenCode cloud model ၃ မျိုးသုံးပြီး ဗမာစကားပြောရင် transcript ကို ဗမာလိုပဲ ထားမပို့ဘဲ **English လို translate** လုပ်ပြီးမှ composer ထဲ ထည့်ပါတယ်။ User က composer ထဲက English message ကို မပို့မီ edit/confirm လုပ်နိုင်ပြီး **Send** နှိပ်မှ room ထဲ ပို့ပါတယ်။

| Model | Translation endpoint | Translation model (ပထမရွေးချယ်မှု → fallback) | Auth |
| --- | --- | --- | --- |
| Gemini | `https://generativelanguage.googleapis.com/v1beta/interactions` | `gemini-flash-lite-latest` → `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite` | `x-goog-api-key: <Gemini API key>` |
| OpenAI | `https://api.openai.com/v1/chat/completions` | `gpt-5.4-mini` → `gpt-5.6-luna` → `gpt-6-luna` | `Bearer <OpenAI API key>` |
| OpenCode | `https://opencode.ai/inference/openai/v1/chat/completions` | `glm-5.3-flash` → `minimax-m3.1-flash` → `deepseek-v4.1-flash` | `Bearer <OpenCode API key>` |

**Free model ပြောင်းလဲမှုကို ခံနိုင်ရည်ရှိအောင် လုပ်ထားပုံ:**

- Gemini မှာ version သတ်မှတ်ထားတဲ့ free model (`gemini-2.5-flash-lite` စသည်) ကို new user တွေအတွက် ရပ်လိုက်တဲ့အခါ error ဖြစ်တတ်ပါတယ်။ ဒါကြောင့် `gemini-flash-lite-latest` alias ကို ပထမဆုံးသုံးပြီး provider က model မရှိ/အဟောင်း/ပြောင်းထားလို့ error ပြန်ရင် နောက် model ကို အလိုအလျောက် ထပ်ကြိုးစားပါတယ်။
- Gemini transcription model အတွက်လည်း `gemini-transcribe-1` → `gemini-3.5-transcribe` fallback ထားပါတယ်။
- OpenAI/OpenCode translation အတွက်လည်း model list ကို fallback အနေနဲ့ ထားပြီး 404/410 သို့မဟုတ် “no longer available / not found / deprecated / update your code” စတဲ့ error ဆိုရင် နောက် model ကို အလိုအလျောက် ပြောင်းသုံးပါတယ်။
- အားလုံးမရရင် user ကို နောက်ဆုံး provider error message ကို ပြပါတယ်; auto-send မလုပ်ပါ။

- Apple Speech (`en-US`) က English on-device recognizer ဖြစ်တာကြောင့် translation အပိုမလုပ်ဘဲ transcript ကို တိုက်ရိုက် composer ထဲ ထည့်ပါတယ်။
- Translation prompt က ဗမာစာသားအားလုံးကို သဘာဝကျတဲ့ English ဖြစ်အောင် translate ဖို့၊ name/technical term/shell command/code/URL/number တွေကို မပျက်အောင်ထားဖို့ နှင့် ရှင်းပြချက်/အဖြေမပါဘဲ English translation သီးသန့်ပဲ ပြန်ပေးဖို့ သတ်မှတ်ထားပါတယ်။
- ဗမာ transcript ကို `cleaned` လုပ်ပြီးမှ translate လုပ်ပါတယ်; translation ရလာတဲ့ English ကို ထပ်မံ သန့်ရှင်းပြီး composer text field ထဲ ထည့်ပါတယ်။ Empty translation/HTTP error/network error ဖြစ်ရင် sheet ထဲမှာ error ပြပြီး auto-send မလုပ်ပါ။
- UI state အသစ်: `idle` → `requestingPermission` → `recording` → `transcribing` → `translating` → `preview` / `error`။

```mermaid
flowchart LR
    AUD["Recorded WAV"]:::ctor
    ASR["Cloud ASR<br/>Burmese transcript"]:::red
    TR["Cloud translation request<br/>Burmese → English"]:::blue
    EDIT["English text in composer<br/>user edit / confirm"]:::green
    SEND["Send button<br/>Matrix room"]:::blue

    AUD --> ASR --> TR --> EDIT --> SEND

    classDef blue fill:#1565C0,stroke:#0D47A1,color:#FFFFFF,stroke-width:2px;
    classDef ctor fill:#90CAF9,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef green fill:#A5D6A7,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef red fill:#EF5350,stroke:#C62828,color:#FFFFFF,stroke-width:2px;
    classDef gray fill:#B0BEC5,stroke:#78909C,color:#263238,stroke-width:2px;
```

## $\color{red}{\text{AI Reply ဗမာဘာသာပြန်ခြင်းနှင့် အသံဖတ်ခြင်း}}$

Element X fork မှာ `!ai` mode နဲ့ ပို့လိုက်တဲ့ message အတွက် bot က ပြန်ပို့တဲ့ reply တွေကို ဗမာလို translate ပြီး အသံဖတ်ပေးပါတယ်။ ဒါက `!ai` reply တွေအတွက်ပဲ သက်ဆိုင်ပြီး `!cmd` output တွေမှာ မပြုလုပ်ပါဘူး။

- `matrix_term_bot.py` ရဲ့ `send_text` က `reply_to_event_id` ကို optional လက်ခံပြီး `!ai` reply chunk တစ်ခုချင်းစီမှာ Matrix reply relation (`m.relates_to.m.in_reply_to.event_id`) ကို ထည့်ပါတယ်; `!ai` help/status/new/stop/model/agent reply တွေနဲ့ long reply chunk တွေအားလုံးပါ ပါဝင်ပါတယ်။
- Element X က incoming text event ရဲ့ `properties.replyDetails` က `.loaded` ဖြစ်ပြီး မူလ message body က `!ai` နဲ့ စတဲ့ user message ဖြစ်ရင် `TextRoomTimelineItem.isAIReply` ကို true ပေးပါတယ်။ ကိုယ့် outgoing message နဲ့ reply မဟုတ်တဲ့ message တွေကို မယူပါ။
- Reply ရဲ့ reply content ကို `BurmeseTranslationService` က cloud provider ရွေးပြီး ဗမာလို translate လုပ်ပါတယ်။ User ရွေးထားတဲ့ cloud model (Gemini/OpenAI/OpenCode) ကို အရင်စမ်းပြီး Keychain မှာ key ရှိတဲ့ ကျန် provider တွေကို အစဉ်လိုက် စမ်းပါတယ်။ Key မရှိရင် `API key missing` error ကို reply အောက်မှာ ပြပါတယ်။
- Translation request က transcription အတွက်သုံးတဲ့ endpoint/model fallback အတူတူကိုပဲ သုံးပြီး `TranslationPrompt.aiReplySystemInstruction` နဲ့ (၁) English prose ကို ဗမာလို translate ဖို့ — code block/inline code/shell command/file path/URL/number/Markdown structure/technical identifier တွေကို မပြောင်းဖို့ — နှင့် (၂) TTS အတွက် concise ဗမာ/English summary ကို tag format နဲ့ ထုတ်ဖို့ သတ်မှတ်ပါတယ်။ `AIReplyTranslationParser` က full translation ကို chat display အတွက်ခွဲပြီး summary ကို speech အတွက်ခွဲပါတယ်။ Tag မပါရင် first paragraph extractive summary ကို speech အတွက်သုံးပါတယ်။
- iOS ရဲ့ `AVSpeechSynthesizer` မှာ ဗမာအသံ (`my-MM` / `my`) မပါဝင်တာကြောင့် ဗမာအသံဖတ်ခြင်းကို **Gemini TTS free model** ဖြစ်တဲ့ `gemini-3.8-flash-tts` (Gemini API, `v1beta/interactions`, voice `Kore`, 130+ languages ထဲမှာ Burmese ပါဝင်) နဲ့ `GeminiTextToSpeechEngine` က လုပ်ပါတယ်။ ဒါက transcription/translation အတွက် သိမ်းထားတဲ့ **Gemini API key (Keychain)** ကိုပဲ ပြန်သုံးပါတယ်; key အသစ် မလိုပါ။
- Gemini TTS free tier က input/output free ဖြစ်ပြီး တိုင်းတာထားတဲ့ limit က ~3 requests/min, ~10 requests/day ဖြစ်ပါတယ်; free-tier content ကို Google က product improve အတွက် သုံးနိုင်ပါတယ်။ Unary request က 24 kHz mono 16-bit WAV ကို `steps[].content[].data` (base64) နဲ့ ပြန်ပေးပြီး `AVAudioPlayer` နဲ့ ဖွင့်ပါတယ်။
- Gemini key မရှိ/network error/quota ပြည့်/model error ဖြစ်ရင် **Apple en-US `AVSpeechSynthesizer`** နဲ့ **English summary** ကို ဖတ်ပေးပြီး screen ပေါ်မှာ ဗမာ full translation ကို ဆက်ပြပါတယ်; info toast နဲ့ fallback သုံးကြောင်း အသိပေးပါတယ်။
- OpenAI နဲ့ OpenCode မှာ free Burmese TTS မရှိပါ (OpenAI TTS က paid ဖြစ်ပြီး Burmese မပံ့ပိုး; OpenCode speech models က free tier/Go မပါ); ဒါကြောင့် TTS အတွက် Gemini key ကိုပဲ သုံးပါတယ်။
- Chunk တွေကို queue လုပ်ပြီး အစဉ်လိုက် synthesize/play လုပ်ပါတယ်။ Room ဖွင့်ထားစဉ် အသစ်ရောက်လာတဲ့ `!ai` reply တွေကို အလိုအလျောက် translate + summary ဖတ်ပြီး၊ အဟောင်း reply တွေအတွက် `Translate to Burmese & read aloud` button နဲ့ manual လုပ်နိုင်ပါတယ်။ ဖတ်နေစဉ် `Stop reading`, ပြီးရင် `Read aloud` ကို ပြန်နှိပ်နိုင်ပါတယ်; `Stop` က လက်ရှိ network request/audio player/Apple voice အားလုံးကို ရပ်ပါတယ်။
- Error/empty translation ကို reply bubble အောက်မှာ ပြပြီး `Retry translation` ပေးပါတယ်; auto-send မလုပ်ပါ။
- UI state က `idle` → `loading` → `loaded` / `failed` ဖြစ်ပြီး speaking state ကို item အလိုက် သီးသန့်ထားပါတယ်။

```mermaid
flowchart TD
    USER["User sends !ai prompt"]:::ctor
    BOT["matrix_term_bot.py<br/>send_text reply relation"]:::blue
    CHUNK["Chunked m.text events<br/>each replies to prompt"]:::blue
    DETECT{"TextRoomTimelineItem.isAIReply?"}:::gray
    SKIP["Keep normal message UI"]:::gray
    AUTO{"New reply while room open?"}:::gray
    MANUAL["Manual button<br/>older reply translate/read"]:::ctor
    PROMPT["TranslationPrompt<br/>burmeseSystemInstruction"]:::green
    TR["BurmeseTranslationService<br/>Keychain providers + fallback"]:::red
    STATE["Per-item state<br/>idle / loading / loaded / failed"]:::green
    UI["TextRoomTimelineView<br/>Burmese translation inline"]:::green
    TTS["BurmeseSpeechSynthesizer<br/>chunk queue + audio session"]:::blue
    CLOUDTTS["GeminiTextToSpeechEngine<br/>gemini-3.8-flash-tts free tier"]:::red
    PLAY["AVAudioPlayer<br/>WAV playback"]:::green
    FALLBACK["Apple AVSpeechSynthesizer<br/>en-US reads English reply"]:::ctor
    NOTICE["Info toast<br/>fallback voice used"]:::gray
    ERR["Inline error + retry<br/>no auto-send"]:::red

    USER --> BOT --> CHUNK --> DETECT
    DETECT -->|"no"| SKIP
    DETECT -->|"yes"| AUTO
    AUTO -->|"yes: auto translate + read"| TR
    AUTO -->|"no: manual action"| MANUAL --> TR
    PROMPT --> TR
    TR --> STATE --> UI
    STATE -->|"loaded text"| TTS
    TTS -->|"Gemini key + success"| CLOUDTTS --> PLAY
    TTS -->|"no key / error / quota"| FALLBACK --> NOTICE
    TR -->|"error"| ERR

    classDef blue fill:#1565C0,stroke:#0D47A1,color:#FFFFFF,stroke-width:2px;
    classDef ctor fill:#90CAF9,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef green fill:#A5D6A7,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef red fill:#EF5350,stroke:#C62828,color:#FFFFFF,stroke-width:2px;
    classDef gray fill:#B0BEC5,stroke:#78909C,color:#263238,stroke-width:2px;
```

## $\color{red}{\text{File တစ်ခုချင်း တာဝန်}}$

| ဖိုင် | တာဝန် |
| --- | --- |
| `BurmeseASRService.swift` | `ASRModel` (၄ မျိုး), `ASREngineKind`, `ASRError`, `BurmeseASRService` protocol (`transcribe` + `translateToEnglish` + `translateToBurmese`) နှင့် `TranslationPrompt` (English/Burmese system instruction) |
| `BurmeseTranslationService.swift` | `!ai` reply ကို ဗမာလို translate လုပ်ဖို့ Keychain ထဲက cloud provider ရွေးချယ်ခြင်း၊ provider fallback နှင့် translation/summary tag parsing |
| `GeminiTextToSpeechEngine.swift` | Gemini free-tier TTS (`gemini-3.8-flash-tts`, `v1beta/interactions`, voice `Kore`) နဲ့ ဗမာစာကို WAV အဖြစ်ထုတ်ခြင်း; response `steps[].content[].data` base64 ဖတ်ခြင်း |
| `BurmeseSpeechSynthesizer.swift` | Chunk queue, Gemini TTS → `AVAudioPlayer`, key/error/quota ဖြစ်ရင် Apple `AVSpeechSynthesizer` en-US နဲ့ English summary ဖတ်ခြင်း, stop/speaking state နှင့် fallback notice |
| `VoiceInputController.swift` (POC) / `BurmeseASRController.swift` (Element X) | Model selection/persist, Record/Stop/Cancel, cloud API key save/remove, transcribe → translate → preview state |
| `AppleSpeechEngine.swift` | Apple Speech `en-US` on-device recognizer နှင့် Speech permission; translation မလိုဘဲ text ကို ပြန်ပေး |
| `GeminiEngine.swift` | `gemini-transcribe-1` Interactions API REST client (fallback `gemini-3.5-transcribe`) နှင့် latest/fallback flash-lite translation (English နှင့် Burmese output) |
| `OpenAITranscriptionEngine.swift` | OpenAI / OpenCode multipart `/audio/transcriptions` client နှင့် fallback ပါတဲ့ chat completions translation (English နှင့် Burmese output) |
| `CloudKeyStore.swift` | Provider API keys ကို iOS Keychain မှာ သိမ်း/ဖတ်/ဖျက် |
| `TextRoomTimelineItem.swift` | `!ai` user message ကို reply လုပ်ထားတဲ့ bot reply ကို `isAIReply` နဲ့ ခွဲခြားခြင်း |
| `TextRoomTimelineView.swift` | `!ai` reply အောက်မှာ ဗမာ translation နှင့် read aloud/stop/retry controls ပြခြင်း |
| `TimelineViewModel.swift` | အသစ်ရောက်လာတဲ့ `!ai` reply ကို auto translate + TTS လုပ်ခြင်း၊ item အလိုက် translation state နှင့် manual actions ကိုင်တွယ်ခြင်း |
| `matrix_term_bot.py` | `!ai` reply/chunk တိုင်းမှာ Matrix reply relation ထည့်ပြီး Element X က reply ကို မှတ်မိနိုင်စေခြင်း |
| `ContentView.swift` (POC) / `BurmeseASRSheet.swift` (Element X) | Model picker, API key UI, Record + waveform, transcript |
| `AudioRecorder.swift` / `BurmeseAudioRecorder.swift` | 16 kHz mono 16-bit WAV recording နှင့် level metering |
| `ComputeUsageMonitor.swift` | CPU/RAM/wall timing နှင့် signpost log |
| `TranscriptPostProcessor.swift` | ပိုလျှံ space ရှင်းခြင်း/ဗမာသတ်ပုံ သန့်ရှင်းခြင်း |

## $\color{red}{\text{Build နှင့် စမ်းသပ်နည်း}}$

```bash
# POC (matrix repo)
xcodebuild -project apple/poc/BurmeseASRProbe/BurmeseASRProbe.xcodeproj \
  -scheme BurmeseASRProbe -sdk iphonesimulator -configuration Debug build

# Element X fork
cd ~/Desktop/Git/element-x-ios
xcodebuild -project ElementX.xcodeproj -scheme ElementX \
  -configuration Debug -destination 'generic/platform=iOS Simulator' \
  ARCHS=arm64 ONLY_ACTIVE_ARCH=YES CODE_SIGNING_ALLOWED=NO build
```

- Apple Speech စမ်းရန် Model menu မှာ `Apple Speech (EN) · on-device` ရွေး → **Record** → အင်္ဂလိပ်လိုပြော → **Stop** (ပထမအကြိမ် Speech Recognition permission ခွင့်ပြုပါ)။
- Gemini စမ်းရန် `Gemini Transcribe 1 · cloud · free tier` ရွေး → AI Studio key ထည့်/Save → **Record** → ဗမာလိုပြော → **Stop**။
- OpenAI စမ်းရန် `OpenAI Transcribe · cloud · gpt-transcribe` ရွေး → OpenAI API key ထည့်/Save → **Record** → ဗမာလိုပြော → **Stop**။
- OpenCode စမ်းရန် `OpenCode Transcribe · cloud · gpt-transcribe` ရွေး → OpenCode API key (`oc_sk_...`) ထည့်/Save → **Record** → ဗမာလိုပြော → **Stop**။
- Element X မှာ cloud model ၃ မျိုးအတွက် ဗမာ transcript ကို English လို translate ပြီးမှ composer text field ထဲ ထည့်ပါတယ်; user က English message ကို edit/confirm လုပ်ပြီး **Send** နှိပ်မှ room ထဲ ပို့ပါတယ်။ Composer ရဲ့ `!ai` / `!cmd` mode က ပို့တဲ့အချိန် prefix ကို အလိုအလျောက် ထည့်ပေးပါတယ်။
- `!ai` mode နဲ့ ပို့ပြီး bot reply ရောက်လာရင် reply ကို ဗမာလို translate ပြီး Gemini TTS (`gemini-3.8-flash-tts`) နဲ့ summary ကိုသာ အသံဖတ်ပါတယ်; Gemini key မရှိ/error/quota ဖြစ်ရင် Apple en-US voice နဲ့ English summary ကို ဖတ်ပြီး screen မှာ ဗမာ full translation ကို ဆက်ပြပါတယ်။ အသေးစိတ်ကို အပေါ်က `AI Reply ဗမာဘာသာပြန်ခြင်းနှင့် အသံဖတ်ခြင်း` အပိုင်းမှာ ကြည့်ပါ။

## $\color{red}{\text{စစ်ဆေးမှု အခြေအနေ}}$

- `matrix_term_bot.py` ကို `python3 -m py_compile` နှင့် reply relation unit tests စစ်ဆေးပြီးပါပြီ။
- Element X fork ကို device Debug (Personal Team signed, `com.mrrobot.elementx2026`) နှင့် simulator Debug (arm64) build အောင်မြင်ပြီး paired iPhone ပေါ် install လုပ်ထားပါတယ်။
- Physical iPhone ပေါ် live login၊ mic recording၊ Gemini/OpenAI/OpenCode API live request နှင့် `!ai` reply အသံဖတ်ခြင်းကို agent က မစမ်းထားပါ — user ကိုယ်တိုင် စမ်းရပါမယ်။

## $\color{red}{\text{ဖယ်ရှားထားတဲ့ Code/Model များ}}$

- Local Whisper/CoreML model folder အားလုံး (`openai_whisper-large-v3_947MB`, `openai_whisper-small_216MB`) ကို POC နှင့် Element X fork နှစ်ခုလုံးမှ ဖျက်ထားပါတယ်။
- `WhisperKitEngine.swift`, `fetch_bundled_model.py`, WhisperKit SPM package နှင့် `Models` folder reference များကို ဖယ်ရှားထားပါတယ်။
- `AppleSpeechEngine.swift`, Gemini engine နှင့် Apple Speech option တို့ကို ဆက်ထားပါတယ်။

References:
- [Apple Speech framework — SFSpeechRecognizer](https://developer.apple.com/documentation/speech/sfspeechrecognizer)
- [Gemini API — Audio transcription](https://ai.google.dev/gemini-api/docs/transcribe)
- [Gemini Transcribe 1 model](https://ai.google.dev/gemini-api/docs/models/gemini-transcribe-1)
- [Gemini Interactions API reference](https://ai.google.dev/api/interactions)
- [Gemini API — File input methods (inline base64)](https://ai.google.dev/gemini-api/docs/file-input-methods)
- [Gemini API — Rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- [Google AI Studio API key](https://aistudio.google.com/apikey)
- [OpenAI — File transcription (gpt-transcribe)](https://platform.openai.com/docs/guides/speech-to-text)
- [OpenAI API keys](https://platform.openai.com/api-keys)
- [OpenCode Console API](https://opencode.ai/docs/console/api/)
- [OpenCode Console models and transcription endpoints](https://opencode.ai/docs/zen/)
- [OpenCode Console](https://opencode.ai/console)
- [Gemini API — Text-to-speech generation (v1beta interactions, Burmese support)](https://aistudio.google.com/docs/speech-generation)
- [Gemini 3.8 Flash TTS model & pricing (free tier)](https://aistudio.google.com/docs/models/gemini-3.8-flash-tts)
- [Gemini Developer API pricing](https://aistudio.google.com/docs/pricing)
- [OpenAI Text-to-speech (Burmese not listed; Speech API deprecated Jan 6 2027)](https://developers.openai.com/api/docs/guides/text-to-speech)
- [OpenCode Console speech models (not in free tier/Go)](https://opencode.ai/docs/console/models/)
- [AVSpeechSynthesizer — Apple Developer](https://developer.apple.com/documentation/avfaudio/avspeechsynthesizer)
- [AVAudioPlayer — Apple Developer](https://developer.apple.com/documentation/avfaudio/avaudioplayer)
- [Matrix client-server spec — m.relates_to / m.in_reply_to](https://spec.matrix.org/latest/client-server-api/#rich-replies)
