# $\color{#00c853}{\text{Mac ပေါ်တွင် Xcode 26 ထည့်သွင်းပြီး Burmese ASR Probe ကို iPhone ပေါ်သို့ Install လုပ်ခြင်း}}$

ဒီစာရွက်စာတမ်းမှာ `apple/poc/BurmeseASRProbe/` က SwiftUI POC code ကို Mac ပေါ်မှာ Xcode 26 နဲ့ build/sign လုပ်ပြီး iPhone 17 Pro Max ပေါ်သို့ install လုပ်သည်အထိ အဆင့်လိုက် ဖော်ပြထားပါတယ်။

## $\color{red}{\text{လိုအပ်ချက်များ}}$

| အမျိုးအစား | လိုအပ်ချက် | မှတ်ချက် |
| --- | --- | --- |
| Mac | Apple silicon Mac အကြံပြု | Intel Mac ဖြစ်ရင်လည်း Xcode 26 requirement နဲ့ ကိုက်ရမယ် |
| macOS | macOS latest / macOS Tahoe 26 အကြံပြု | Xcode 26 ရဲ့ minimum macOS version ကို Apple Developer page မှာ စစ်ပါ |
| Xcode | Xcode 26 | App Store သို့မဟုတ် Apple Developer download |
| iPhone | iPhone 17 Pro Max, iOS 26 | USB-C data cable နဲ့ Mac ချိတ်ရမယ် |
| Apple ID | Apple ID + 2FA | Free Personal Team ဖြင့် install လုပ်နိုင်တယ်; ၇ ရက်ခံတယ် |
| Disk | အနည်းဆုံး GB 30–50 လွတ်လပ်စွာ | Xcode, iOS platform, WhisperKit model အတွက် |
| Network | Internet လိုတယ် | Xcode download, SPM package, WhisperKit model ပထမအကြိမ် download အတွက် |

## $\color{red}{\text{Build နှင့် Install လုပ်ငန်းစဉ် Diagram}}$

```mermaid
flowchart TD
    Start(["Start<br/>Mac + iPhone 17 Pro Max"]):::ctor
    MacOS["macOS update<br/>System Settings > Software Update"]:::green
    Xcode{"Xcode 26 installed?"}:::gray
    GetXcode["Install Xcode 26<br/>App Store or Apple Developer"]:::green
    FirstLaunch["xcode-select + license accept<br/>runFirstLaunch + Apple ID sign in"]:::green
    Repo["Copy or clone repo<br/>~/Desktop/Git/matrix"]:::gray
    NewProject["Create iOS App project<br/>BurmeseASRProbe SwiftUI"]:::green
    AddCode["Delete template files<br/>add POC Swift files"]:::green
    InfoKeys["Add Info.plist privacy keys<br/>microphone + speech"]:::gray
    Whisper{"WhisperKit fallback<br/>needed?"}:::gray
    AddSPM["Add Swift Package<br/>argmax-oss-swift WhisperKit"]:::green
    Sign["Signing and Capabilities<br/>Personal Team + bundle id"]:::green
    Connect["Connect iPhone via USB-C<br/>Trust This Computer"]:::green
    DevMode{"Developer Mode enabled?"}:::gray
    EnableDev["Settings > Privacy and Security<br/>Developer Mode > restart iPhone"]:::green
    Select["Select iPhone 17 Pro Max<br/>as run destination"]:::green
    BuildRun["Product > Build then Run<br/>Cmd+B then Cmd+R"]:::green
    Trust{"Untrusted Developer<br/>prompt?"}:::gray
    TrustCert["Settings > General > VPN and Device Management<br/>Developer App > Trust"]:::green
    Permissions["Allow Microphone<br/>Allow Speech Recognition"]:::green
    Test["Record Burmese sample<br/>Stop and Transcribe"]:::green
    Show["Editable transcript preview<br/>Latency and engine shown"]:::green
    Fail["Read error message<br/>apply troubleshooting"]:::red

    Start --> MacOS --> Xcode
    Xcode -->|"no"| GetXcode --> FirstLaunch
    Xcode -->|"yes"| FirstLaunch
    FirstLaunch --> Repo --> NewProject --> AddCode --> InfoKeys --> Whisper
    Whisper -->|"yes"| AddSPM --> Sign
    Whisper -->|"no"| Sign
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

- `BurmeseASRProbeApp.swift`
- `ContentView.swift`
- `VoiceInputController.swift`
- `AudioRecorder.swift`
- `BurmeseASRService.swift`
- `AppleSpeechEngine.swift`
- `WhisperKitEngine.swift`
- `TranscriptPostProcessor.swift`
- `Info.plist`

## $\color{red}{\text{အဆင့် ၃ — Xcode Project ဖန်တီးခြင်း}}$

### $\color{cyan}{\text{၃.၁ Project အသစ်ဖန်တီးခြင်း}}$

1. Xcode ဖွင့်ပါ
2. **File** > **New** > **Project…** ကို ရွေးပါ
3. **iOS** tab အောက်က **App** ကို ရွေးပြီး **Next** နှိပ်ပါ
4. အောက်ပါအတိုင်း ဖြည့်ပါ:

| Field | Value |
| --- | --- |
| Product Name | `BurmeseASRProbe` |
| Team | `None` (နောက်မှ Signing မှာ ရွေးမယ်) |
| Organization Identifier | `com.yourname` စသဖြင့် သင့်ရဲ့ unique identifier |
| Interface | `SwiftUI` |
| Language | `Swift` |
| Testing System | `None` သို့မဟုတ် default ထားပါ |
| Storage | `None` |
| Include Tests | လိုအပ်မှသာ check ပါ |

5. **Next** နှိပ်ပါ
6. Save location ကို **အသစ်ဖြစ်တဲ့ folder** ရွေးပါ — ဥပမာ `~/Desktop/Git/matrix/apple/BurmeseASRProbe/`
   - ရှိပြီးသား `apple/poc/BurmeseASRProbe/` source folder နဲ့ မတိုက်မိစေရန် သီးသန့် folder သုံးပါ
7. **Create** နှိပ်ပါ

### $\color{cyan}{\text{၃.၂ Template File များဖယ်ခြင်းနှင့် POC Code ထည့်ခြင်း}}$

Xcode က project အသစ်ဖန်တီးတဲ့အခါ `BurmeseASRProbeApp.swift` နဲ့ `ContentView.swift` ကို အလိုအလျောက် ဖန်တီးပေးတယ်။ ငါတို့ရဲ့ file တွေနဲ့ နာမည်တူတာကြောင့် duplicate symbol error ဖြစ်နိုင်တယ်။

1. Project navigator ထဲက template **`BurmeseASRProbeApp.swift`** နဲ့ **`ContentView.swift`** ကို ရွေးပြီး **Delete** လုပ်ပါ (Move to Trash)
2. Finder မှာ `~/Desktop/Git/matrix/apple/poc/BurmeseASRProbe/` ကို ဖွင့်ပါ
3. အောက်ပါ `.swift` ဖိုင်များကို Xcode project navigator ထဲ drag လုပ်ထည့်ပါ:
   - `BurmeseASRProbeApp.swift`
   - `ContentView.swift`
   - `VoiceInputController.swift`
   - `AudioRecorder.swift`
   - `BurmeseASRService.swift`
   - `AppleSpeechEngine.swift`
   - `WhisperKitEngine.swift`
   - `TranscriptPostProcessor.swift`
4. Drag dialog မှာ အောက်ပါအတိုင်း ရွေးပါ:
   - **Copy items if needed** — check လုပ်ပါ
   - **Added folders** — `Create groups` ရွေးပါ
   - **Add to targets** — `BurmeseASRProbe` ကို check လုပ်ပါ
5. `Info.plist` ကို project navigator ထဲ **မထည့်ပါနဲ့** — သူ့ရဲ့ privacy key တွေကို အောက်က ၃.၄ မှာ Info tab ကနေ ထည့်မယ်

### $\color{cyan}{\text{၃.၃ Project Settings စစ်ဆေးခြင်း}}$

1. Project navigator ရဲ့ ထိပ်ဆုံးက **BurmeseASRProbe** project ကို ရွေးပါ
2. **TARGETS** အောက်က **BurmeseASRProbe** ကို ရွေးပါ
3. **General** tab မှာ:
   - **Minimum Deployments** ကို **iOS 17.0** သို့မဟုတ် **iOS 26.0** ရွေးပါ (iPhone 17 Pro Max က iOS 26 ဖြစ်တာကြောင့် 26.0 ရွေးလည်းရတယ်; ပိုကျယ်ကျယ်စမ်းချင်ရင် 17.0 ရွေးပါ)
   - **Supported Destinations** မှာ **iPhone** ပါရမယ်
4. **Build Settings** tab မှာ **Swift Language Version** ကို default အတိုင်းထားပါ (Swift 5/6 mode နှစ်ခုလုံးအတွက် code ရေးထားပါတယ်)

### $\color{cyan}{\text{၃.၄ Info.plist Privacy Key များထည့်ခြင်း}}$

Microphone နဲ့ Speech Recognition အသုံးပြုမှုအတွက် key နှစ်ခု မဖြစ်မနေလိုတယ်။

1. Target **BurmeseASRProbe** ကို ရွေးပါ
2. **Info** tab ကို ဖွင့်ပါ
3. **Custom iOS Target Properties** စာရင်းထဲက item တစ်ခုခုပေါ် right-click လုပ်ပြီး **Add Row** ရွေးပါ
4. အောက်ပါ key နှစ်ခု ထည့်ပါ:

| Key | Type | Value |
| --- | --- | --- |
| `Privacy - Microphone Usage Description` | String | `Records Burmese speech locally on device for transcription.` |
| `Privacy - Speech Recognition Usage Description` | String | `Transcribes recorded Burmese speech on device using Apple Speech.` |

`Info.plist` ဖိုင်ကို တိုက်ရိုက်သုံးချင်ရင် Target > **Build Settings** > **Info.plist File** မှာ `BurmeseASRProbe/Info.plist` ကို ထည့်ပြီး **Generate Info.plist File** ကို **No** လုပ်ပါ။ ဒါပေမဲ့ Xcode project အသစ်အတွက် Info tab ကနေ key ထည့်တာက ပိုရိုးရှင်းပါတယ်။

### $\color{cyan}{\text{၃.၅ WhisperKit Swift Package ထည့်ခြင်း — ရွေးချယ်နိုင်သော Fallback}}$

Apple Speech ပဲ စမ်းမယ်ဆိုရင် ဒီအဆင့်ကို ကျော်လို့ရတယ်။ WhisperKit fallback ပါ စမ်းချင်ရင်:

1. Xcode menu > **File** > **Add Package Dependencies…** ကို ဖွင့်ပါ
2. ညာဘက် search box မှာ အောက်ပါ URL ကို paste လုပ်ပါ:

```text
https://github.com/argmaxinc/argmax-oss-swift
```

3. Dependency Rule ကို **Up to Next Major Version** ရွေးပြီး version ကို `0.9.0` သို့မဟုတ် လက်ရှိ stable version ထည့်ပါ
4. **Add Package** နှိပ်ပါ
5. Product ရွေးတဲ့အဆင့်မှာ **WhisperKit** ကို ရွေးပြီး **Add to Target** မှာ `BurmeseASRProbe` ရွေးပါ
6. **Add Package** နှိပ်ပါ
7. Package resolve ပြီးသည်အထိ စောင့်ပါ

ပထမအကြိမ် WhisperKit ကို run တဲ့အခါ `large-v3-v20240930_626MB` model ကို HuggingFace ကနေ download လုပ်မယ်။ Wi-Fi နဲ့ ချိတ်ထားပြီး app ကို foreground မှာ ထားပါ။ Model download မလုပ်ချင်ရင် Apple Speech ကိုပဲ သုံးပါ။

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
6. **Bundle Identifier** ကို unique ဖြစ်အောင် ပြင်ပါ — ဥပမာ `com.yourname.burmeseasrprobe2026`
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
4. Mac ပေါ်မှာ Xcode > **Window** > **Devices and Simulators** ကို ဖွင့်ပါ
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
- ဒါမှမဟုတ် Xcode > **Window** > **Devices and Simulators** မှာ iPhone ကို ရွေးပြီး trust/refresh လုပ်ပါ

### $\color{cyan}{\text{၅.၃ Run Destination ရွေးခြင်း}}$

1. Xcode toolbar ရဲ့ အပေါ်ဘက် scheme/destination selector ကို click လုပ်ပါ
2. Simulator မဟုတ်ဘဲ **iPhone 17 Pro Max** ကို ရွေးပါ
3. မပေါ်ရင် **Window** > **Devices and Simulators** မှာ iPhone ချိတ်ထားကြောင်း ပြန်စစ်ပါ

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
3. **“Allow BurmeseASRProbe to access speech recognition?”** မေးရင် **Allow** နှိပ်ပါ

### $\color{cyan}{\text{၆.၃ Command Line ကနေ Device/Project စစ်ချင်ရင်}}$

```bash
cd ~/Desktop/Git/matrix
xcodebuild -version
xcodebuild -showsdks | grep iphoneos
xcrun devicectl list devices
```

`xcrun devicectl list devices` မှာ iPhone 17 Pro Max ရဲ့ identifier နဲ့ connected status ပေါ်ရမယ်။ Build/install ကို Xcode GUI ကနေ လုပ်တာက signing အတွက် ပိုလွယ်ကူပါတယ်။

## $\color{red}{\text{အဆင့် ၇ — App ကို စမ်းသပ်ခြင်း}}$

### $\color{cyan}{\text{၇.၁ Apple Speech Engine စမ်းခြင်း}}$

1. App ဖွင့်ပြီး engine picker မှာ **Apple Speech** ရွေးထားကြောင်းစစ်ပါ
2. **Start Recording** နှိပ်ပါ
3. ဗမာလို စကားတစ်ကြောင်း ပြောပါ (ဥပမာ “မင်္ဂလာပါ၊ ဒီနေ့ ရာသီဥတု ကောင်းတယ်”)
4. **Stop & Transcribe** နှိပ်ပါ
5. Transcript က TextEditor ထဲမှာ ပေါ်လာရမယ်; အောက်မှာ latency နဲ့ engine ပြမယ်
6. Transcript ကို edit လုပ်လို့ရမယ်; **Copy** နဲ့ clipboard ကို copy လုပ်နိုင်တယ်

Error တွေ့ရင်:

- `On-device Burmese speech recognition is not supported on this device.` — Apple Speech on-device support မရှိဘူး; **WhisperKit** ကို ပြောင်းစမ်းပါ
- `Speech recognition permission denied` — iPhone Settings > Privacy & Security > Speech Recognition > BurmeseASRProbe ကို enable လုပ်ပါ
- `Microphone permission denied` — iPhone Settings > Privacy & Security > Microphone > BurmeseASRProbe ကို enable လုပ်ပါ

### $\color{cyan}{\text{၇.၂ WhisperKit Engine စမ်းခြင်း}}$

1. Engine picker မှာ **WhisperKit** ရွေးပါ
2. **Start Recording** > ဗမာလိုပြော > **Stop & Transcribe** နှိပ်ပါ
3. ပထမအကြိမ်ဆိုရင် model download လုပ်တဲ့အတွက် အချိန်ကြာနိုင်တယ်; Wi-Fi နဲ့ internet ရှိရမယ်
4. Model download ပြီးရင် transcript ပေါ်လာရမယ်

WhisperKit package မထည့်ထားရင် `WhisperKit package is not linked` error ပြမယ်; အဲဒီအခါ ၃.၅ အတိုင်း package ထည့်ပါ။

### $\color{cyan}{\text{၇.၃ Offline နှင့် အရည်အသွေးစမ်းသပ်ခြင်း}}$

| Test | လုပ်ဆောင်ချက် | စစ်ဆေးရန် |
| --- | --- | --- |
| Offline — Apple Speech | On-device asset ရပြီးနောက် Airplane mode ဖွင့် | Transcript ထွက်ရမယ် |
| Offline — WhisperKit | Model download ပြီးနောက် Airplane mode ဖွင့် | Transcript ထွက်ရမယ် |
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
| WhisperKit `canImport` true မဖြစ်ခြင်း | File > Add Package Dependencies ကနေ `argmax-oss-swift` ထည့်ပြီး product **WhisperKit** ကို target dependency မှာ သေချာထည့်ပါ |
| WhisperKit model download မရခြင်း | Internet/Wi-Fi စစ်ပါ၊ app foreground ထားပါ၊ storage လွတ်စေပါ၊ ပြန် run ကြည့်ပါ |
| Apple Speech on-device မရခြင်း | Device ပေါ်မှာ `my-MM` on-device asset/support ရှိမရှိစစ်ပါ; မရရင် **WhisperKit** ကို သုံးပါ |
| Mic/Speech permission ငြင်းပြီး ပြန်မေးမလာခြင်း | iPhone Settings > Privacy & Security > Microphone / Speech Recognition > BurmeseASRProbe ကို enable လုပ်ပါ |
| App ၇ ရက်နောက် ဖွင့်မရခြင်း | Free Personal Team သက်တမ်းကုန်ခြင်း; Xcode ကနေ ပြန် Run/Install လုပ်ပါ |

## $\color{red}{\text{နောက်ဆက်တွဲ — Phase 2 အကူးအပြောင်း}}$

POC မှာ Apple Speech နဲ့ WhisperKit ရဲ့ accuracy, latency, memory ကို iPhone 17 Pro Max ပေါ်မှာ တိုင်းပြီးရင်:

1. ပိုကောင်းတဲ့ engine ကို ရွေးပါ
2. `apple/01_element_x_burmese_asr_pipeline.md` ထဲက composer integration အဆင့်ကို ဆက်လုပ်ပါ
3. Element X iOS fork ရဲ့ composer ထဲ mic button ထည့်ပြီး transcript ကို editable preview အနေနဲ့ ပြပါ
4. User confirm လုပ်မှ `matrix-rust-sdk` send pipeline နဲ့ room ထဲပို့ပါ

References:
- [01_element_x_burmese_asr_pipeline.md](01_element_x_burmese_asr_pipeline.md)
- [poc/BurmeseASRProbe](poc/BurmeseASRProbe)
- [Apple Developer Downloads](https://developer.apple.com/download/all/)
- [Apple Developer Program](https://developer.apple.com/programs/)
- [WhisperKit — argmax-oss-swift](https://github.com/argmaxinc/argmax-oss-swift)
- [01_markdown_header_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/01_markdown_header_rules.md)
- [02_markdown_update_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/02_markdown_update_rules.md)
- [03_markdown_reference_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/03_markdown_reference_rules.md)
- [05_markdown_mermaid_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/05_markdown_mermaid_rules.md)
