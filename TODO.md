# $\color{#00c853}{\text{Matrix Terminal Bot TODO}}$

## $\color{red}{\text{အဆင့် ၁ — Git နဲ့ secret ကာကွယ်ခြင်း}}$

- [x] `.gitignore` ဖန်တီးပြီး `.venv/`, `.env`, `__pycache__/`, `*.env` တွေ ထည့်ပါ
- [x] `git init` လုပ်ပြီး `bot.env` နဲ့ token ကို commit မလုပ်ပါနဲ့
- [ ] စမ်းသပ်ရာမှာ သုံးခဲ့တဲ့ access token ကို Element → Settings → Security & Privacy → Session Manager ကနေ revoke လုပ်ပြီး token အသစ်ထုတ်ပါ (ကိုယ်တိုင်လုပ်ရန်)

## $\color{red}{\text{အဆင့် ၂ — README ကို rules နဲ့ ကိုက်အောင် ပြင်ခြင်း}}$

- [x] ခေါင်းစဉ်တွေကို LaTeX အရောင် (`#` အစိမ်း, `##` အနီ, `###` cyan) ပြောင်း
- [x] command တွေရှေ့မှာ `cd ~/Desktop/Git/matrix` ထည့်၊ venv `activate`/`deactivate` ထည့်
- [x] repo root မှာ `md_lists.md` ဖန်တီးပြီး markdown files စာရင်း ထည့်

## $\color{red}{\text{အဆင့် ၃ — Bot လုပ်ဆောင်ချက် ထပ်တိုးခြင်း}}$

- [x] Android Matrix client ကနေ OpenCode AI သုံးရန် `!ai` command (`!ai new`, `!ai stop`, `!ai status`, `!ai auto`, `!ai model`, `!ai agent`) ထည့်
- [ ] `!help` နဲ့ `!status` (`uptime`, disk, service status) command ထည့်
- [ ] Output အရမ်းရှည်ရင် ဖြတ်တောက်တာ (ဥပမာ 50KB) ထည့်
- [ ] ကြာမယ့် job တွေအတွက် `!job start <name> <cmd>` / `!job tail <name>` ဆိုတဲ့ tmux wrapper ထည့်
- [ ] Command allowlist/blocklist (ဥပမာ `sudo`, `rm -rf /` ပိတ်) စဉ်းစား
- [ ] Run လုပ်တဲ့ command တွေကို journald မှာ audit log မှတ်

## $\color{red}{\text{အဆင့် ၄ — E2EE (လိုအပ်မှသာ)}}$

- [x] Private/work data ကို server မမြင်စေချင်ရင် encrypted room + `matrix-nio[e2e]` (vodozemac) သုံးပါ
- [x] SAS verification (`!verify accept/confirm/reject/cancel`) ထည့်ပြီး `MATRIX_STORE_PATH` မှာ E2EE store သိမ်းပါ
- [ ] Element မှာ bot device verification/key backup လုပ်ပါ (ကိုယ်တိုင်လုပ်ရန်)

## $\color{red}{\text{အဆင့် ၅ — Test နဲ့ စစ်ဆေးမှု}}$

- [x] `pytest` နဲ့ unit test ရေးပါ — sender/room filter, HTML escape, chunking, `validate_config()` နဲ့ `!ai` process lifecycle ကို mock client / fake OpenCode binary နဲ့ စမ်း (`test_matrix_term_bot.py`)
- [ ] PC ကို reboot လုပ်ပြီး service auto-start ဖြစ်ကြောင်း စစ်
- [ ] `journalctl -u matrix-term-bot.service` မှာ error မရှိကြောင်း ပုံမှန် စစ်

## $\color{red}{\text{အကြံပြုအစီအစဉ်}}$

- [ ] အဆင့် ၁ + ၂ + ၅ (unit tests) ကို အရင်လုပ်ပါ

References:
- [AGENTS.md](AGENTS.md)
- [README.md](README.md)
- [01_markdown_header_rules.md](rom_dynamics_rules/.rom_dynamics_rules/rules/01_markdown_header_rules.md)
- [04_markdown_command_line_rules.md](rom_dynamics_rules/.rom_dynamics_rules/rules/04_markdown_command_line_rules.md)
