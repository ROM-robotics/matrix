# $\color{#00c853}{\text{Markdown ဖိုင်စာရင်း}}$

- [AGENTS.md](AGENTS.md) — AI agent လိုက်နာရမယ့် project rules နဲ့ verification commands
- [README.md](README.md) — setup, systemd install, `!cmd`/`!ai` အသုံးပြုပုံ နဲ့ security notes
- [TODO.md](TODO.md) — ဆက်လုပ်ရမယ့် task စာရင်း
- [readme/01_android.md](readme/01_android.md) — Android Element ကနေ bot ကို ထိန်းချုပ်ရန် လမ်းညွှန်
- [readme/02_matrix_term_bot.md](readme/02_matrix_term_bot.md) — bot architecture, class structure နဲ့ program flow Mermaid diagrams
- [readme/03_android_opencode.md](readme/03_android_opencode.md) — Android Element ကနေ OpenCode AI (`!ai`) သုံးရန် လမ်းညွှန်
- [apple/01_element_x_burmese_asr_pipeline.md](apple/01_element_x_burmese_asr_pipeline.md) — iPhone 17 Pro Max အတွက် Element X Burmese ASR pipeline အကြံပြုချက်နှင့် `element-x-ios` fork composer integration (Apple Speech EN on-device, Gemini Transcribe 1, OpenAI `gpt-transcribe`, OpenCode `gpt-transcribe` cloud options; cloud transcript ကို English translate ပြီး editable composer ထဲထည့်ကာ Send နှိပ်မှပို့; `!ai` reply ကို ဗမာ translate + Gemini TTS free model (`gemini-3.8-flash-tts`) ဖတ်ခြင်း၊ key/error ရင် Apple en-US English fallback)
- [apple/02_how_to_build_in_mac.md](apple/02_how_to_build_in_mac.md) — Mac ပေါ်တွင် Xcode 26 နဲ့ ပြင်ဆင်ပြီးသား `BurmeseASRProbe.xcodeproj` ကို build/sign လုပ်ပြီး iPhone ပေါ်သို့ install လုပ်ရန် အဆင့်လိုက်လမ်းညွှန်
- [apple/03_asr_models_and_flow.md](apple/03_asr_models_and_flow.md) — ASR model ၄ မျိုး (Apple Speech EN on-device, Gemini Transcribe 1, OpenAI `gpt-transcribe`, OpenCode `gpt-transcribe`)၊ Model flow Mermaid diagram၊ Apple Speech/cloud API key (Keychain) flow၊ Gemini Interactions + OpenAI/OpenCode multipart request ပုံစံ၊ cloud transcript ကို English သို့ translate လုပ်တဲ့ endpoint/model/prompt နှင့် editable composer flow၊ `!ai` reply ဗမာဘာသာပြန်ခြင်းနှင့် Gemini TTS (`gemini-3.8-flash-tts`) / Apple en-US fallback flow၊ build/စမ်းသပ်နည်းနှင့် ဖယ်ရှားထားတဲ့ Whisper code/model စာရင်း

References:
- [01_markdown_header_rules.md](rom_dynamics_rules/.rom_dynamics_rules/rules/01_markdown_header_rules.md)
- [02_markdown_update_rules.md](rom_dynamics_rules/.rom_dynamics_rules/rules/02_markdown_update_rules.md)
- [03_markdown_reference_rules.md](rom_dynamics_rules/.rom_dynamics_rules/rules/03_markdown_reference_rules.md)
