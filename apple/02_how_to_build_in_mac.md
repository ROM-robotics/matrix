# $\color{#00c853}{\text{Mac ပေါ်တွင် Xcode 26 ထည့်သွင်းပြီး Burmese ASR Probe ကို iPhone ပေါ်သို့ Install လုပ်ခြင်း}}$

ဒီစာရွက်စာတမ်းမှာ `apple/poc/BurmeseASRProbe/` က SwiftUI POC အတွက် ပြင်ဆင်ပြီးသား `BurmeseASRProbe.xcodeproj` ကို Mac ပေါ်မှာ Xcode 26 နဲ့ build/sign လုပ်ပြီး iPhone 17 Pro Max ပေါ်သို့ install လုပ်သည်အထိ အဆင့်လိုက် ဖော်ပြထားပါတယ်။ Xcode project အသစ် ကိုယ်တိုင်ဖန်တီးစရာ မလိုပါဘူး။

## $\color{red}{\text{လိုအပ်ချက်များ}}$

| အမျိုးအစား | လိုအပ်ချက် | မှတ်ချက် |
| --- | --- | --- |
| Mac | Apple silicon Mac အကြံပြု | Intel Mac ဖြစ်ရင်လည်း Xcode 26 requirement နဲ့ ကိုက်ရမယ် |
| macOS | macOS latest / macOS Tahoe 26 အကြံပြု | Xcode 26 ရဲ့ minimum macOS version ကို Apple Developer page မှာ စစ်ပါ |
| Xcode | Xcode 26 | App Store သို့မဟုတ် Apple Developer download |
| iPhone | iPhone 17 Pro Max, iOS 26 | USB-C data cable နဲ့ Mac ချိတ်ရမယ် |
| Apple ID | Apple ID + 2FA | Free Personal Team ဖြင့် install လုပ်နိုင်တယ်; ၇ ရက်ခံတယ် |
| Disk | အနည်းဆုံး GB 30–50 လွတ်လပ်စွာ | Xcode နှင့် iOS platform အတွက် |
| Network | Cloud model စမ်းရင် Internet လိုတယ် | Xcode download; Gemini/OpenAI/OpenCode API request အတွက် |

## $\color{red}{\text{Build နှင့် Install လုပ်ငန်းစဉ် Diagram}}$

```mermaid
flowchart TD
    Start(["Start<br/>Mac + iPhone 17 Pro Max"]):::ctor
    MacOS["macOS update<br/>System Settings > Software Update"]:::green
    Xcode{"Xcode 26 installed?"}:::gray
    GetXcode["Install Xcode 26<br/>App Store or Apple Developer"]:::green
    FirstLaunch["xcode-select + license accept<br/>runFirstLaunch + Apple ID sign in"]:::green
    Repo["Copy or clone repo<br/>~/Desktop/Git/matrix"]:::gray
    OpenProject["Open BurmeseASRProbe.xcodeproj<br/>ready-made Xcode project"]:::green
    Sign["Signing and Capabilities<br/>Personal Team + bundle id"]:::green
    Connect["Connect iPhone via USB-C<br/>Trust This Computer"]:::green
    DevMode{"Developer Mode enabled?"}:::gray
    EnableDev["Settings > Privacy and Security<br/>Developer Mode > restart iPhone"]:::green
    Select["Select iPhone 17 Pro Max<br/>as run destination"]:::green
    BuildRun["Product > Build then Run<br/>Cmd+B then Cmd+R"]:::green
    Trust{"Untrusted Developer<br/>prompt?"}:::gray
    TrustCert["Settings > General > VPN and Device Management<br/>Developer App > Trust"]:::green
    Permissions["Allow Microphone<br/>Allow Speech Recognition"]:::green
    Test["Record sample<br/>Stop and Transcribe"]:::green
    Show["Editable transcript preview<br/>Latency and engine shown"]:::green
    Fail["Read error message<br/>apply troubleshooting"]:::red

    Start --> MacOS --> Xcode
    Xcode -->|"no"| GetXcode --> FirstLaunch
    Xcode -->|"yes"| FirstLaunch
    FirstLaunch --> Repo --> OpenProject --> Sign
    Sign --> Connect --> DevMode
    DevMode -->|"no"| EnableDev --> Select
    DevMode -->|"yes"| Select
    Select --> BuildRun --> Trust
    Trust -->|"yes"| TrustCert --> Permissions
    Trust -->|"no"| Permissions
    Permissions --> Test
    Test -->|"success"| Show
    Test -->|"error"| Fail

    classDef blue fill:#1565C0,stroke:#0D47A1,color:#FFFFFF,stroke-width:2px;
    classDef ctor fill:#90CAF9,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef green fill:#A5D6A7,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef red fill:#EF5350,stroke:#C62828,color:#FFFFFF,stroke-width:2px;
    classDef gray fill:#B0BEC5,stroke:#78909C,color:#263238,stroke-width:2px;
```

## $\color{red}{\text{အဆင့် ၁ — Mac နှင့် Xcode 26 ပြင်ဆင်ခြင်း}}$

Mac ပေါ်မှာ repo ကို `~/Desktop/Git/matrix` အဖြစ် clone သို့မဟုတ် copy ထားပြီးသားဖြစ်ရမယ်။ အောက်က command block များကို အဲဒီ directory ကနေ run ပါ။

### $\color{cyan}{\text{၁.၁ macOS Update စစ်ဆေးခြင်း}}$

1. Apple menu > **System Settings** > **General** > **Software Update** ကို ဖွင့်ပါ
2. macOS update ရှိရင် **Update Now** နှိပ်ပြီး restart လုပ်ပါ
3. Xcode 26 ရဲ့ minimum macOS version ထက်နိမ့်ရင် App Store မှာ Xcode 26 ကို install လုပ်လို့မရနိုင်ပါ

### $\color{cyan}{\text{၁.၂ Xcode 26 ထည့်သွင်းခြင်း}}$

**နည်းလမ်း ၁ — Mac App Store**

1. **App Store** ကို ဖွင့်ပါ
2. `Xcode` လို့ ရှာပါ
3. **Get** သို့မဟုတ် **Install** နှိပ်ပါ (Apple ID နဲ့ sign in လုပ်ရနိုင်တယ်)
4. Download/Install ပြီးတဲ့အထိ စောင့်ပါ (size ကြီးလို့ အချိန်ကြာနိုင်တယ်)
5. Xcode ကို **Applications** ထဲမှာ install လုပ်ပြီးသားဖြစ်မယ်

**နည်းလမ်း ၂ — Apple Developer Website**

1. [https://developer.apple.com/download/all/](https://developer.apple.com/download/all/) ကို browser နဲ့ ဖွင့်ပါ
2. Apple ID နဲ့ sign in လုပ်ပါ
3. **Xcode 26** ကို ရှာပြီး `.xip` ဖိုင်ကို download လုပ်ပါ
4. `.xip` ဖိုင်ကို double-click လုပ်ပြီး extract လုပ်ပါ
5. ထွက်လာတဲ့ `Xcode.app` ကို `/Applications/` ထဲ drag လုပ်ထည့်ပါ
6. `/Applications/` ထဲမှာ Xcode အဟောင်းရှိရင် အသစ်နဲ့ အစားထိုးပါ သို့မဟုတ် နာမည်ခွဲထားပါ

### $\color{cyan}{\text{၁.၃ Command Line Tools နှင့် First Launch ပြင်ဆင်ခြင်း}}$

Terminal ကို ဖွင့်ပြီး အောက်ပါ command များကို run ပါ။

```bash
cd ~/Desktop/Git/matrix
sudo xcode-select -s /Applications/Xcode.app/Contents/Developer
sudo xcodebuild -license accept
sudo xcodebuild -runFirstLaunch
xcodebuild -version
xcode-select -p
```

- Xcode app နာမည် `Xcode.app` မဟုတ်ဘဲ `Xcode-26.app` စသဖြင့် ဖြစ်နေရင် သက်ဆိုင်ရာ path ကို ပြောင်းသုံးပါ
- `xcodebuild -license accept` မှာ license ဖတ်ပြီး `agree` ရိုက်ရနိုင်တယ်
- Password မေးရင် Mac login password ထည့်ပါ
- `xcodebuild -version` မှာ **Xcode 26.x** ပြရမယ်
- `xcodebuild -runFirstLaunch` က additional components တွေကို install လုပ်ပေးမယ်

### $\color{cyan}{\text{၁.၄ Xcode ကို ပထမဆုံးဖွင့်ခြင်းနှင့် Apple ID ထည့်ခြင်း}}$

1. **Applications** ထဲက **Xcode** ကို ဖွင့်ပါ
2. “Install additional required components” မေးရင် **Install** နှိပ်ပြီး password ထည့်ပါ
3. Xcode menu > **Settings…** > **Accounts** ကို ဖွင့်ပါ
4. ဘယ်ဘက်အောက်က **+** နှိပ်ပြီး **Apple ID** ရွေးကာ သင့် Apple ID နဲ့ sign in လုပ်ပါ
5. 2FA code မေးရင် iPhone ပေါ်မှာ ပြတဲ့ code ထည့်ပါ
6. **Settings…** > **Components** သို့မဟုတ် **Platforms** မှာ **iOS 26** platform/SDK ရှိမရှိ စစ်ပါ
7. မရှိရင် install/download နှိပ်ပြီး ပြီးဆုံးသည်အထိ စောင့်ပါ

Terminal ကနေ SDK ရှိမရှိ စစ်ချင်ရင်:

```bash
cd ~/Desktop/Git/matrix
xcodebuild -showsdks | grep iphoneos
xcrun simctl list runtimes
```

## $\color{red}{\text{အဆင့် ၂ — Repo နှင့် POC Source Code စစ်ဆေးခြင်း}}$

Mac ပေါ်မှာ repo မရှိသေးရင် Linux machine ကနေ copy လုပ်ခြင်း သို့မဟုတ် Git remote ကနေ clone လုပ်ခြင်းဖြင့် `~/Desktop/Git/matrix` ထဲကို ရောက်အောင်လုပ်ပါ။

Repo ထဲမှာ POC file တွေ ရှိမရှိ စစ်ပါ:

```bash
cd ~/Desktop/Git/matrix
ls -la apple/poc/BurmeseASRProbe
```

အောက်ပါ file များ ရှိရမယ်:

- `BurmeseASRProbe.xcodeproj` (နဲ့ `xcshareddata/xcschemes/BurmeseASRProbe.xcscheme`)
- `BurmeseASRProbeApp.swift`
- `ContentView.swift`
- `VoiceInputController.swift`
- `AudioRecorder.swift`
- `BurmeseASRService.swift`
- `AppleSpeechEngine.swift`
- `GeminiEngine.swift`
- `OpenAITranscriptionEngine.swift`
- `CloudKeyStore.swift`
- `ComputeUsageMonitor.swift`
- `TranscriptPostProcessor.swift`
- `Info.plist`

## $\color{red}{\text{အဆင့် ၃ — Xcode Project ဖွင့်ခြင်းနှင့် စစ်ဆေးခြင်း}}$

### $\color{cyan}{\text{၃.၁ Project ဖွင့်ခြင်း}}$

`BurmeseASRProbe.xcodeproj` က Swift source ၁၁ ခု၊ `Info.plist` နဲ့ shared scheme အားလုံး ပါပြီးသားဖြစ်တယ်။ Project အသစ်ဖန်တီးရန်၊ SPM package ထည့်ရန် သို့မဟုတ် file တွေ drag ထည့်ရန် မလိုပါ။

Terminal ကနေ ဖွင့်ချင်ရင်:

```bash
cd ~/Desktop/Git/matrix
open apple/poc/BurmeseASRProbe/BurmeseASRProbe.xcodeproj
```

သို့မဟုတ် Xcode > **File** > **Open…** ကနေ အထက်ပါ `.xcodeproj` ကို ရွေးပါ။

Project ထဲမှာ ကြိုသတ်ထားတာများ:

| Setting | Value |
| --- | --- |
| Minimum Deployments | `iOS 17.0` (iPhone 17 Pro Max / iOS 26 မှာ အဆင်ပြေ) |
| Supported Destinations | `iPhone` |
| Swift Language Version | `Swift 5` |
| Info.plist File | `Info.plist` (`GENERATE_INFOPLIST_FILE = NO`) |
| Bundle Identifier | `com.mrrobot.burmeseasrprobe2026` (unique ဖြစ်အောင် ပြောင်းနိုင်တယ်) |
| Signing | `Automatic`, Team ကို ကိုယ်တိုင်ရွေးရမယ် |

### $\color{cyan}{\text{၃.၂ Project Settings စစ်ဆေးခြင်း}}$

1. Project navigator ရဲ့ ထိပ်ဆုံးက **BurmeseASRProbe** project ကို ရွေးပါ
2. **TARGETS** အောက်က **BurmeseASRProbe** ကို ရွေးပါ
3. **General** tab မှာ **Minimum Deployments** `iOS 17.0` နဲ့ **Supported Destinations** မှာ **iPhone** ပါနေကြောင်း စစ်ပါ (iPhone 17 Pro Max အတွက် `iOS 26.0` တိုးပြောင်းလည်းရတယ်)
4. **Build Settings** tab မှာ **Swift Language Version** က `Swift 5` ဖြစ်နေကြောင်း စစ်ပါ

### $\color{cyan}{\text{၃.၃ Info.plist Privacy Key များစစ်ဆေးခြင်း}}$

Microphone နဲ့ Apple Speech အတွက် လိုအပ်တဲ့ key နှစ်ခုက `Info.plist` ထဲမှာ ပါပြီးသားဖြစ်တယ်။ ထပ်ထည့်စရာ မလိုပါ:

| Key | Value |
| --- | --- |
| `NSMicrophoneUsageDescription` | `Records speech for transcription with Apple Speech, Gemini, OpenAI, or OpenCode cloud.` |
| `NSSpeechRecognitionUsageDescription` | `Transcribes recorded English speech on device using Apple Speech.` |

စာသားပြင်ချင်ရင် `apple/poc/BurmeseASRProbe/Info.plist` ကို တိုက်ရိုက်ပြင်နိုင်ပါတယ်။

### $\color{cyan}{\text{၃.၄ Model ၄ မျိုးနှင့် Cloud API Keys စစ်ဆေးခြင်း}}$

App မှာ model **၄ မျိုး** ရွေးနိုင်ပါတယ် — **Apple Speech (EN, on-device)**, **Gemini Transcribe 1** (cloud free tier), **OpenAI Transcribe** (cloud `gpt-transcribe`) နှင့် **OpenCode Transcribe** (cloud `gpt-transcribe`)။ Local Whisper/CoreML model နှင့် SPM package မလိုပါ။

Cloud model ၃ မျိုးအတွက် API key များကို app UI ထဲမှာ ထည့်ပြီး **Save** လုပ်ရပါမယ် (iOS Keychain မှာ သီးသန့်သိမ်းတယ်; source code/Git ထဲ မထည့်ရ):

- Gemini — [Google AI Studio API key](https://aistudio.google.com/apikey)
- OpenAI — [OpenAI API keys](https://platform.openai.com/api-keys)
- OpenCode — [OpenCode Console](https://opencode.ai/console) API key (`oc_sk_...`)

Model flow အသေးစိတ်ကို [03_asr_models_and_flow.md](03_asr_models_and_flow.md) မှာ ရေးထားပါတယ်။

## $\color{red}{\text{အဆင့် ၄ — Apple ID Signing ပြင်ဆင်ခြင်း}}$

### $\color{cyan}{\text{၄.၁ သင့် Apple ID ကို Xcode ထဲထည့်ထားကြောင်းစစ်ခြင်း}}$

1. Xcode > **Settings…** > **Accounts** မှာ သင့် Apple ID ရှိရမယ်
2. မရှိသေးရင် **+** > **Apple ID** နှိပ်ပြီး sign in လုပ်ပါ
3. Sign in ပြီးရင် Accounts စာရင်းမှာ သင့် Apple ID အောက် **Personal Team** ပေါ်လာမယ်

### $\color{cyan}{\text{၄.၂ Signing & Capabilities သတ်မှတ်ခြင်း}}$

1. Project navigator မှာ project **BurmeseASRProbe** ကို ရွေးပါ
2. **TARGETS** အောက်က **BurmeseASRProbe** ကို ရွေးပါ
3. **Signing & Capabilities** tab ကို ဖွင့်ပါ
4. **Automatically manage signing** ကို check လုပ်ပါ
5. **Team** dropdown မှာ **Personal Team (သင့်နာမည်)** ကို ရွေးပါ
6. **Bundle Identifier** ကို unique ဖြစ်အောင် ပြင်ပါ — project ထဲမှာ ကြိုတင်ထားတာက `com.mrrobot.burmeseasrprobe2026` ဖြစ်လို့ သင့်အတွက် မသင့်တော်ရင် ဥပမာ `com.yourname.burmeseasrprobe2026` ပြောင်းပါ
   - `com.yourname` နေရာမှာ သင့် Apple ID/အမည်နဲ့ ကိုက်တဲ့ unique string ထည့်ပါ
   - တစ်ခြားသူသုံးထားတဲ့ bundle id ဖြစ်ရင် Apple register လုပ်လို့မရဘဲ error တက်နိုင်တယ်
7. **Failed to register bundle identifier** error တက်ရင် bundle id ကို နောက်ထပ် unique ဖြစ်အောင်ပြောင်းပြီး ပြန် build ကြည့်ပါ

Free Personal Team နဲ့ build/sign လုပ်ရင်:

- App က device ပေါ်မှာ **၇ ရက်ခံ** တယ်
- ၇ ရက်နောက် app ဖွင့်လို့မရတော့ဘဲ Xcode ကနေ ပြန် run/install လုပ်ရမယ်
- တစ်ချိန်တည်းမှာ free account အတွက် app အရေအတွက် ကန့်သတ်ချက် ရှိတယ် (ဥပမာ ၃ ခု)
- Push notification စတဲ့ capability အချို့ မရနိုင်ပါ

## $\color{red}{\text{အဆင့် ၅ — iPhone 17 Pro Max ချိတ်ဆက်ခြင်းနှင့် Developer Mode ဖွင့်ခြင်း}}$

### $\color{cyan}{\text{၅.၁ USB-C နဲ့ချိတ်ဆက်ခြင်း}}$

1. iPhone 17 Pro Max ကို data transfer ရတဲ့ USB-C cable နဲ့ Mac မှာ ချိတ်ပါ (charge-only cable မသုံးပါနဲ့)
2. iPhone ကို unlock လုပ်ပါ
3. iPhone ပေါ်မှာ **Trust This Computer?** မေးရင် **Trust** နှိပ်ပြီး passcode ထည့်ပါ
4. Mac ပေါ်မှာ device စာရင်းကို ဖွင့်ပါ:
   - **Xcode 26:** Xcode > **Window** > **Devices and Simulators**
   - **Xcode 27:** Xcode > **Open Developer Tool** > **Device Hub** (သို့မဟုတ် run destination ထဲက **Manage Devices…**, သို့မဟုတ် Terminal ကနေ `open -a DeviceHub`)
5. ဘယ်ဘက်စာရင်းမှာ **iPhone 17 Pro Max** ပေါ်လာရမယ်
   - မပေါ်ရင် cable အသစ်စမ်း၊ iPhone unlock လုပ်ထားကြောင်းစစ်၊ Mac ကို trust လုပ်ထားကြောင်းစစ်ပါ
   - ပထမဆုံးအကြိမ် ချိတ်တဲ့အခါ Mac မှာ “Allow accessory to connect?” မေးရင် **Allow** နှိပ်ပါ

### $\color{cyan}{\text{၅.၂ iPhone မှာ Developer Mode ဖွင့်ခြင်း}}$

1. iPhone မှာ **Settings** > **Privacy & Security** ကို ဖွင့်ပါ
2. အောက်ဆုံးနားက **Developer Mode** ကို ဖွင့်ပါ
3. **Turn On** နှိပ်ပြီး iPhone ကို restart လုပ်ပါ
4. Restart ပြီးနောက် unlock လုပ်တဲ့အခါ **Turn On Developer Mode** မေးရင် confirm လုပ်ပါ

Developer Mode menu မပေါ်သေးရင်:

- Xcode မှာ iPhone ကို device အဖြစ် ရွေးပြီး **Cmd+R** ကို တစ်ချက်နှိပ်ကြည့်ပါ — iPhone ကို developer device အဖြစ် register လုပ်ပြီး menu ပေါ်လာနိုင်တယ်
- ဒါမှမဟုတ် **Devices and Simulators** (Xcode 26) / **Device Hub** (Xcode 27) မှာ iPhone ကို ရွေးပြီး trust/refresh လုပ်ပါ

### $\color{cyan}{\text{၅.၃ Run Destination ရွေးခြင်း}}$

1. Xcode toolbar ရဲ့ အပေါ်ဘက် scheme/destination selector ကို click လုပ်ပါ
2. Simulator မဟုတ်ဘဲ **iPhone 17 Pro Max** ကို ရွေးပါ
3. မပေါ်ရင် **Window > Devices and Simulators** (Xcode 26) သို့မဟုတ် **Xcode > Open Developer Tool > Device Hub** (Xcode 27) မှာ iPhone ချိတ်ထားကြောင်း ပြန်စစ်ပါ

## $\color{red}{\text{အဆင့် ၆ — Build ခြင်းနှင့် iPhone ပေါ်သို့ Install လုပ်ခြင်း}}$

### $\color{cyan}{\text{၆.၁ Build စစ်ဆေးခြင်း}}$

1. Xcode menu > **Product** > **Build** (သို့မဟုတ် **Cmd+B**) ကို နှိပ်ပါ
2. အောက်ဘက် Issue navigator မှာ **Build Succeeded** ပြရမယ်
3. Error ရှိရင် error message ကို ဖတ်ပြီး အောက်က ပြဿနာဖြေရှင်းနည်းဇယားအတိုင်း ပြင်ပါ

Build အောင်မြင်ရင် **Product** > **Run** (သို့မဟုတ် **Cmd+R**) ကို နှိပ်ပါ။ Xcode က app ကို archive/sign လုပ်ပြီး iPhone ပေါ်သို့ install လုပ်ကာ launch လုပ်ပေးမယ်။

### $\color{cyan}{\text{၆.၂ ပထမအကြိမ် Install လုပ်ပြီးနောက် iPhone မှာ Trust လုပ်ခြင်း}}$

App ကို launch လုပ်တဲ့အခါ အောက်ပါ prompt တွေ ပေါ်နိုင်တယ်:

1. **“Untrusted Developer”** သို့မဟုတ် **“Developer App”** error ပေါ်ရင်:
   - iPhone **Settings** > **General** > **VPN & Device Management** ကို ဖွင့်ပါ
   - **Developer App** အောက်က သင့် Apple ID (ဥပမာ `Apple Development: your@email`) ကို နှိပ်ပါ
   - **Trust “Apple Development: …”** > **Trust** နှိပ်ပါ
   - Home screen ကနေ **BurmeseASRProbe** ကို ပြန်ဖွင့်ပါ
2. **“Allow BurmeseASRProbe to access the microphone?”** မေးရင် **Allow** နှိပ်ပါ
3. Apple Speech model ရွေးပြီး ပထမဆုံး transcribe လုပ်ချိန်မှာ **“Allow BurmeseASRProbe to access speech recognition?”** မေးရင် **Allow** နှိပ်ပါ
4. Gemini cloud model အတွက် API key ကို app UI ထဲမှာ ထည့်ပြီး Save လုပ်ပါ (Keychain မှာ သိမ်းမယ်)

### $\color{cyan}{\text{၆.၃ Command Line ကနေ Device/Project စစ်ချင်ရင်}}$

```bash
cd ~/Desktop/Git/matrix
xcodebuild -version
xcodebuild -showsdks | grep iphoneos
xcrun devicectl list devices
```

`xcrun devicectl list devices` မှာ iPhone 17 Pro Max ရဲ့ identifier နဲ့ connected status ပေါ်ရမယ်။ Build/install ကို Xcode GUI ကနေ လုပ်တာက signing အတွက် ပိုလွယ်ကူပါတယ်။

Command line ကနေ build စစ်ချင်ရင် (signing မလိုတဲ့ simulator build):

```bash
cd ~/Desktop/Git/matrix
xcodebuild -project apple/poc/BurmeseASRProbe/BurmeseASRProbe.xcodeproj \
  -scheme BurmeseASRProbe -sdk iphonesimulator -configuration Debug build
```

Device SDK အတွက် compile စစ်ချင်ရင် (signing မလုပ်ဘဲ):

```bash
cd ~/Desktop/Git/matrix
xcodebuild -project apple/poc/BurmeseASRProbe/BurmeseASRProbe.xcodeproj \
  -scheme BurmeseASRProbe -sdk iphoneos -configuration Release CODE_SIGNING_ALLOWED=NO build
```

`xcodebuild: error: tool 'xcodebuild' requires Xcode` ဆိုရင် အဆင့် ၁.၃ အတိုင်း `sudo xcode-select -s /Applications/Xcode.app/Contents/Developer` run ပါ။

## $\color{red}{\text{အဆင့် ၇ — App ကို စမ်းသပ်ခြင်း}}$

### $\color{cyan}{\text{၇.၁ Apple Speech Engine စမ်းခြင်း (English သီးသန့်)}}$

1. App ဖွင့်ပြီး **Model** menu မှာ **`Apple Speech (EN) · on-device`** ရွေးပါ (`en-US`)
2. **Record** နှိပ်ပါ — Apple Speech အတွက် model load မလိုပါ (ပထမဆုံး transcribe လုပ်ချိန်မှာ Speech Recognition permission တောင်းမယ်)
3. **အင်္ဂလိပ်လို** စကားတစ်ကြောင်း ပြောပါ (ဥပမာ “Hello, this is a speech recognition test.”)
4. **Stop** နှိပ်ပါ
5. Transcript က TextEditor ထဲမှာ ပေါ်လာရမယ်; အောက်မှာ latency နဲ့ engine ပြမယ်
6. Transcript ကို edit လုပ်လို့ရမယ်; **Copy** နဲ့ clipboard ကို copy လုပ်နိုင်တယ်

Error တွေ့ရင်:

- `English on-device speech recognizer (en-US) is not available on this device` — ဒီ device မှာ `en-US` on-device asset မရသေးဘူး; **Gemini/OpenAI/OpenCode** cloud model ကို ရွေးပါ
- `Speech recognition permission denied` — iPhone Settings > Privacy & Security > Speech Recognition > BurmeseASRProbe ကို enable လုပ်ပါ
- `Microphone permission denied` — iPhone Settings > Privacy & Security > Microphone > BurmeseASRProbe ကို enable လုပ်ပါ

### $\color{cyan}{\text{၇.၂ Cloud Models စမ်းခြင်း (Gemini / OpenAI / OpenCode)}}$

1. **Model** menu မှာ လိုချင်တဲ့ cloud model ကို ရွေးပါ — `Gemini Transcribe 1 · cloud · free tier`, `OpenAI Transcribe · cloud · gpt-transcribe`, သို့မဟုတ် `OpenCode Transcribe · cloud · gpt-transcribe`
2. သက်ဆိုင်ရာ API key ကို ရယူပါ:
   - Gemini — [Google AI Studio API key](https://aistudio.google.com/apikey) (billing မလို)
   - OpenAI — [OpenAI API keys](https://platform.openai.com/api-keys) (credits/balance လိုတယ်)
   - OpenCode — [OpenCode Console](https://opencode.ai/console) API key (`oc_sk_...`, credits လိုတယ်)
3. App ရဲ့ API key field မှာ key ထည့်ပြီး **Save** နှိပ်ပါ (Keychain မှာ သီးသန့်သိမ်းမယ်; key ကို screen ပေါ်/Repo ထဲ မပြပါ)
4. `API key saved in Keychain` ပြပြီး **Record** enable ဖြစ်လာမယ်; **Record** > ဗမာလိုပြော > **Stop** နှိပ်ပါ
5. Internet လိုအပ်တယ်:
   - Gemini — base64 WAV ကို `POST https://generativelanguage.googleapis.com/v1beta/interactions` ကို `gemini-transcribe-1` + `language_codes: ["my-MM"]` နဲ့ ပို့တယ်။ Free tier: 30 requests/min · 100,000 tokens/min · 300 requests/day; free-tier content ကို Google က product ပိုကောင်းအောင် သုံးနိုင်တယ်
   - OpenAI — multipart WAV ကို `POST https://api.openai.com/v1/audio/transcriptions` ကို `gpt-transcribe`, `languages[]=my` နဲ့ ပို့တယ် (25 MB guard)
   - OpenCode — multipart WAV ကို `POST https://opencode.ai/inference/openai/v1/audio/transcriptions` ကို `gpt-transcribe`, `languages[]=my` နဲ့ ပို့တယ် (25 MB guard)
6. Error တွေ့ရင်: `... API key missing` — key ထည့်ပါ; `... request failed: ...` — internet/key/quota/credits error message ကို စစ်ပါ; `Microphone permission denied` — iPhone Settings > Privacy & Security > Microphone > BurmeseASRProbe ကို enable လုပ်ပါ

### $\color{cyan}{\text{၇.၃ Offline နှင့် အရည်အသွေးစမ်းသပ်ခြင်း}}$

| Test | လုပ်ဆောင်ချက် | စစ်ဆေးရန် |
| --- | --- | --- |
| Offline — Apple Speech | en-US on-device asset ရပြီးနောက် Airplane mode ဖွင့် | English transcript ထွက်ရမယ် |
| Cloud — Gemini/OpenAI/OpenCode | Internet ရှိပြီး API key သိမ်းထား | Transcript ထွက်ရမယ်; Airplane mode မှာ network error ရှင်းရှင်းလင်းလင်း ပြရမယ် |
| Burmese only | ဗမာစကားသီးသန့် ၁၀–၂၀ ခု | စာသားမှန်မှု၊ latency |
| Mixed language | ဗမာ + English technical terms (`matrix`, `service`, `opencode`) | English term မပျက်ခြင်း |
| Noise | ဆူညံတဲ့ ပတ်ဝန်းကျင် | Accuracy နဲ့ error handling |
| Interruption | ဖုန်းခေါ်/Siri/lock screen | Recording ရပ်ပြီး app ပြန်အလုပ်လုပ်ခြင်း |
| Permission | Permission ငြင်းပယ်ကြည့် | Error message ပြပြီး crash မဖြစ်ခြင်း |

## $\color{red}{\text{Free Apple ID နှင့် Paid Developer Program ကွာခြားချက်}}$

| အချက် | Free Personal Team | Paid Apple Developer Program |
| --- | --- | --- |
| ကုန်ကျစရိတ် | အခမဲ့ | USD 99 / year |
| Signing သက်တမ်း | ၇ ရက် | ၁ နှစ် |
| Device အရေအတွက် | ကန့်သတ်ချက် ရှိ | များစွာ |
| App expiry နောက် | Xcode ကနေ ပြန် install ရမယ် | သက်တမ်းတိုင်း ပြန် install မလိုပါ |
| Capability အချို့ | မရနိုင် | ရနိုင် |
| POC အတွက် | လုံလောက် | Production/Element X fork အတွက် ပိုသင့်တော် |

## $\color{red}{\text{ပြဿနာများနှင့် ဖြေရှင်းနည်း}}$

| ပြဿနာ | ဖြေရှင်းနည်း |
| --- | --- |
| App Store မှာ Xcode 26 မတွေ့ | macOS update လုပ်ပါ; မရရင် developer.apple.com/download/all ကနေ `.xip` download လုပ်ပါ |
| `xcodebuild: error: The directory ... does not contain an Xcode project` | Xcode project ကို မဖွင့်ထားခြင်း သို့မဟုတ် Terminal directory မှားနေခြင်း; `cd` လုပ်ပြီး project path စစ်ပါ |
| `command not found: xcodebuild` | `sudo xcode-select -s /Applications/Xcode.app/Contents/Developer` ကို run ပါ |
| Xcode က iPhone ကို မမြင်ခြင်း | USB-C data cable စမ်း၊ iPhone unlock လုပ်ပါ၊ Trust This Computer ကို Trust လုပ်ပါ၊ Developer Mode ဖွင့်ပါ၊ `xcrun devicectl list devices` စစ်ပါ |
| `Developer Mode disabled` | iPhone Settings > Privacy & Security > Developer Mode > On > restart > confirm |
| `Untrusted Developer` | Settings > General > VPN & Device Management > Developer App > Trust |
| `Failed to register bundle identifier` | Bundle Identifier ကို unique ဖြစ်အောင်ပြောင်းပါ |
| `No profiles for ... were found` | Signing & Capabilities မှာ Team ရွေးထားကြောင်းနဲ့ Automatically manage signing check ဖြစ်ကြောင်းစစ်ပါ |
| `The maximum number of apps for free provisioning has been reached` | Free account ရဲ့ app limit ပြည့်နေခြင်း; app အဟောင်း/မလိုတာကို ဖျက်ပါ သို့မဟုတ် paid account သုံးပါ |
| Gemini `API key missing` / `request failed` | Model card မှာ AI Studio key ထည့်ပြီး Save လုပ်ပါ; internet/key/quota (30 RPM, 300/day) စစ်ပါ; key မှားရင် Remove ပြီး ပြန်ထည့်ပါ |
| OpenAI/OpenCode `API key missing` / `request failed` | သက်ဆိုင်ရာ API key ကို field မှာ ထည့်/Save လုပ်ပါ; internet, key, credits/balance နဲ့ 25 MB file limit စစ်ပါ |
| Apple Speech en-US on-device မရခြင်း | Device ပေါ်မှာ English on-device asset ရှိမရှိစစ်ပါ; မရရင် Gemini/OpenAI/OpenCode cloud ကို သုံးပါ |
| Speech recognition permission ငြင်းပြီး ပြန်မေးမလာခြင်း | iPhone Settings > Privacy & Security > Speech Recognition > BurmeseASRProbe ကို enable လုပ်ပါ |
| Mic permission ငြင်းပြီး ပြန်မေးမလာခြင်း | iPhone Settings > Privacy & Security > Microphone > BurmeseASRProbe ကို enable လုပ်ပါ |
| App ၇ ရက်နောက် ဖွင့်မရခြင်း | Free Personal Team သက်တမ်းကုန်ခြင်း; Xcode ကနေ ပြန် Run/Install လုပ်ပါ |

## $\color{red}{\text{နောက်ဆက်တွဲ — Phase 2 အကူးအပြောင်း}}$

POC မှာ Apple Speech (EN, on-device), Gemini Transcribe 1, OpenAI `gpt-transcribe`, OpenCode `gpt-transcribe` တို့ရဲ့ accuracy, latency, memory ကို iPhone 17 Pro Max ပေါ်မှာ တိုင်းပြီးရင်:

1. ပိုကောင်းတဲ့ engine ကို ရွေးပါ
2. `apple/01_element_x_burmese_asr_pipeline.md` ထဲက composer integration အဆင့်ကို ဆက်လုပ်ပါ
3. Element X iOS fork ရဲ့ composer ထဲ mic button ထည့်ပြီး transcript ကို editable preview အနေနဲ့ ပြပါ
4. User confirm လုပ်မှ `matrix-rust-sdk` send pipeline နဲ့ room ထဲပို့ပါ

References:
- [01_element_x_burmese_asr_pipeline.md](01_element_x_burmese_asr_pipeline.md)
- [03_asr_models_and_flow.md](03_asr_models_and_flow.md)
- [poc/BurmeseASRProbe](poc/BurmeseASRProbe)
- [Apple Developer Downloads](https://developer.apple.com/download/all/)
- [Apple Developer Program](https://developer.apple.com/programs/)
- [Apple Speech framework — SFSpeechRecognizer](https://developer.apple.com/documentation/speech/sfspeechrecognizer)
- [Gemini API — Audio transcription](https://ai.google.dev/gemini-api/docs/transcribe)
- [Gemini Transcribe 1 model](https://ai.google.dev/gemini-api/docs/models/gemini-transcribe-1)
- [Google AI Studio API key](https://aistudio.google.com/apikey)
- [OpenAI — File transcription (gpt-transcribe)](https://platform.openai.com/docs/guides/speech-to-text)
- [OpenAI API keys](https://platform.openai.com/api-keys)
- [OpenCode Console API](https://opencode.ai/docs/console/api/)
- [OpenCode Console](https://opencode.ai/console)
- [Managing your simulated and physical devices in Device Hub](https://developer.apple.com/documentation/xcode/managing-your-simulated-and-physical-devices-in-device-hub)
- [01_markdown_header_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/01_markdown_header_rules.md)
- [02_markdown_update_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/02_markdown_update_rules.md)
- [03_markdown_reference_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/03_markdown_reference_rules.md)
- [05_markdown_mermaid_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/05_markdown_mermaid_rules.md)
