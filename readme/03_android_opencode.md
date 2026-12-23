# $\color{#00c853}{\text{Android ကနေ OpenCode AI ကို သုံးခြင်း}}$

ဒီစာရွက်စာတမ်းမှာ Android ဖုန်းက Element (သို့မဟုတ် Element X) အက်ပ်ကနေ PC ပေါ်က OpenCode AI agent ကို `!ai` command နဲ့ ဘယ်လိုအသုံးပြုရမလဲ ဖော်ပြထားပါတယ်။ Shell command အတွက် `!cmd` အဟောင်းအတိုင်း သုံးနိုင်ပါတယ်။

## $\color{red}{\text{ဘာကြောင့် !cmd opencode အစား !ai သုံးသလဲ}}$

- `!cmd` ကို run တဲ့ systemd service ရဲ့ `PATH` ထဲမှာ `~/.opencode/bin` မပါပါဘူး; ထို့အပြင် `/usr/bin/opencode` က OpenCode CLI မဟုတ်ဘဲ Rune desktop launcher (`opencode-rune`) ဖြစ်နေပါတယ်။ `!ai` က `~/.opencode/bin/opencode` ကို အဓိက ရှာပါတယ်။
- `opencode` ကို argument မပါဘဲ ခေါ်ရင် interactive TUI ဖွင့်သွားပြီး Matrix message နဲ့ မသုံးနိုင်ပါဘူး။ `!ai` က non-interactive mode ဖြစ်တဲ့ `opencode run --format json` ကို ခေါ်ပါတယ်။
- OpenCode prompt တစ်ခုအတွက် အချိန် ၁–၅ မိနစ် ကြာနိုင်ပါတယ်။ `!cmd` ရဲ့ default 30s timeout အစား `!ai` က `OPENCODE_TIMEOUT` (default 600s) သုံးပြီး bot ရဲ့ Matrix connection ကို မပိတ်ဆို့ဘဲ background task အဖြစ် run ပါတယ်။
- Prompt ကို shell string အဖြစ် မထည့်ဘဲ argument array (`argv`) နဲ့ `--` separator နောက် ထည့်ပို့ပါတယ်။ ဒါကြောင့် quote သတ်မှတ်စရာ မလိုဘူးဖြစ်သလို prompt စတဲ့ `-` က OpenCode flag အဖြစ် မရောသွားပါဘူး။

## $\color{red}{\text{အသုံးပြုမှုအစီအစဉ်}}$

```text
Android Element → Matrix homeserver → matrix-term-bot (PC, systemd)
                                      └─ !ai → opencode run (v2.6.7, ~/.opencode/bin/opencode)
                                      └─ !cmd → shell command (ယခင်အတိုင်း)
```

- Bot startup မှာ မှန်ကန်တဲ့ user ID (`MATRIX_ALLOWED_USER`) နဲ့ မှန်ကန်တဲ့ room (`MATRIX_ALLOWED_ROOM`) ကနေပဲ `!ai` နဲ့ `!cmd` ကို လက်ခံပါတယ်။ Room encryption ပိတ်ထားတဲ့ unencrypted private room ဖြစ်ရပါမယ် (`readme/01_android.md` က ဖန်တီးပုံအတိုင်း)။
- Default အားဖြင့် `!ai` က `--standalone` mode သုံးပါတယ် — `opencode` command အတွင်း private server တစ်ခုနဲ့ တိုက်ရိုက်အလုပ်လုပ်ပါတယ်။ ဒါကြောင့် desktop app (Rune) ပိတ်ထားရင်၊ PC အသစ်ဖွင့်ပြီးရင်၊ shared background service မရှိရင်ပါ အလုပ်လုပ်ပါတယ်။ Session data ကိုတော့ အသက်ပေါင်းတဲ့ SQLite database (`~/.local/share/opencode/opencode.db`) မှာ သိမ်းထားပါတယ်။

## $\color{red}{\text{PC ဘက် Update လုပ်ခြင်း}}$

Repo ထဲက code အသစ်ကို `/opt/matrix-term-bot` နဲ့ systemd unit အသစ်ကို install လုပ်ပါ (`/etc/matrix-term-bot/bot.env` အဟောင်းကို မပြောင်းပါဘူး):

```bash
cd ~/Desktop/Git/matrix
sudo install -m 644 -o root -g root matrix_term_bot.py /opt/matrix-term-bot/matrix_term_bot.py
sudo install -m 644 -o root -g root matrix-term-bot.service /etc/systemd/system/matrix-term-bot.service
sudo systemctl daemon-reload
sudo systemctl restart matrix-term-bot.service
systemctl status matrix-term-bot.service --no-pager
journalctl -u matrix-term-bot.service -n 30 --no-pager
```

Room ထဲမှာ `Matrix terminal bot online.` message အသစ်ပေါ်လာရမယ်။ အသက်ဝင်နေတဲ့ `bot.env` မှာ AI setting တွေ အသစ်ထည့်ဖို့ မလိုပါဘူး; default တွေနဲ့ အလုပ်လုပ်ပါတယ်။

## $\color{red}{\text{Android Element ကနေ အသုံးပြုနည်း}}$

Element app က Owner account (`MATRIX_ALLOWED_USER` နဲ့ ကိုက်တဲ့ account) နဲ့ bot ရဲ့ private room ကို ဖွင့်ပါ။ Autocorrect က command ကို မပြောင်းအောင် ဂရုစိုက်ပါ။ Quote များစွာ ထည့်စရာ မလိုပါဘူး — အမြင်အရပျဉ်းပြုတ်ပြီး မြန်မာ/English ဘာသာနဲ့ ရိုက်နိုင်ပါတယ်။

### $\color{cyan}{\text{အခြေခံ prompt ပို့ခြင်း}}$

```text
!ai လက်ရှိ repo ရဲ့ ဖွဲ့စည်းပုံကို အနှစ်ချုပ် ပြပါ
!ai matrix_term_bot.py ထဲမှာ bug ရှိမရှိ စစ်ပေးပါ
!ai - ဤစာသားကို bullet points ၃ ခုဖြင့် ခွဲပါ
```

- ပထမ prompt ပို့လိုက်တာနဲ့ bot က `[opencode] Running in ...` ဆိုတဲ့ အကြောင်းကြားစာ အရင်ပို့ပါမယ်။
- OpenCode အလုပ် ပြီးသွားရင် အဖြေကို code block အနေနဲ့ (HTML escape လုပ်ထားပြီး) chunk 3500 စီ ပြန်ပို့ပါမယ်။ Tool အသုံးပြုမှု ရှိရင် `[tools] readx2, editx1` လို အနှစ်ချုပ် line လေးပါ ပါမယ်။
- Tool permission prompt က auto-reject ဖြစ်ခဲ့ရင် `[stderr]` အောက်မှာ `permission requested ... auto-rejecting` လို့ မြင်ရပါမယ်။

### $\color{cyan}{\text{Session နဲ့ directory ထိန်းချုပ်မှု}}$

မှတ်ထားရန်: session ID တွေကို bot memory မှာ folder အလိုက် သိမ်းထားပါတယ်။ တူညီတဲ့ folder ထဲမှာ ဆက်ပို့တဲ့ `!ai` prompt တွေက `--session <id>` နဲ့ ယခင် အကြောင်းအရာတွေကို မှတ်ထားပါမယ်။ မတူတဲ့ folder နှစ်ခုအတွက် session သီးသန့်ရှိပါမယ်။

```text
!ai status              - လက်ရှိ folder, session ID, model, agent, auto-approve အခြေအနေ ကြည့်ရန်
!ai new                 - လက်ရှိ folder အတွက် နောက်ပို့မယ့် prompt ကနေ session အသစ်စရန်
!ai cd ~/Desktop/Git/matrix - လုပ်ဆောင်မယ့် folder ပြောင်းရန် (!cmd cd နဲ့လည်း တူပါတယ်)
!ai cd                  - လက်ရှိ working directory ကြည့်ရန်
```

### $\color{cyan}{\text{အလုပ် ရပ်ခြင်း နဲ့ မော်ဒယ်/agent ပြောင်းခြင်း}}$

OpenCode အဖြေ မပြီးခင် bot က `!ai stop` ကို ချက်ချင်း ဖတ်ပြီး လုပ်ဆောင်နိုင်ပါတယ်။ `!ai stop` က process group ကို `SIGINT` အရင်ပို့ပါတယ်; OpenCode က server session ကို interrupt လုပ်ပြီးမှ ရပ်ပါတယ်။ 8 စက္ကန့်အတွင်း မရပ်ရင် `SIGKILL` နဲ့ အပြီးဖျက်ပါတယ်။ (Local တွက်နဲ့ စမ်းသပ်ထားသကဲ့သို့ essay ရေးနေတဲ့ အလုပ်ကို ၁ စက္ကန့်အတွင်း ရပ်ပြီး နောက်ထပ် prompt ကို ချက်ချင်း run နိုင်ပါတယ်။)

```text
!ai stop                         - run နေတဲ့ prompt ကို ချက်ချင်း ရပ်ရန်
!ai model                        - လက်ရှိ model ကြည့်ရန်
!ai model opencode-go/kimi-k3.2-flash - model ပြောင်းရန် (default = OpenCode ရဲ့ default model)
!ai model default                - OpenCode default model အဖြစ် ပြန်သွားရန်
!ai agent                        - လက်ရှိ agent ကြည့်ရန် (default: build)
!ai agent plan                   - plan mode အဖြစ် ပြောင်းရန်
!ai agent default                - default agent (build) အဖြစ် ပြန်သွားရန်
```

## $\color{red}{\text{Permission နဲ့ လုံခြုံရေး}}$

OpenCode က non-interactive `opencode run` အတွင်း permission မခိုးနိုင်ပါဘူး။ ကျွန်တော်တို့ binary ထဲက logic ကိုပါ စစ်ဆေးထားပါတယ်:

- `OPENCODE_AUTO=0` (default, `!ai auto off` ဖြစ်နေချိန်): OpenCode က file edit (`edit`) ဒါဘဲ shell command (`shell` / `bash`) run ဖို့ permission တောင်းရင် **auto-reject** ဖြစ်ပါမယ် (`decision: "reject"`)။ ဒါကြောင့် default state မှာ AI က ဖတ်နိုင်သမျှ ဖတ်ပြီး အကြံဉာဏ်ပေးပေမယ့် ဖိုင်ပြုပြင်ခြင်း/command အများစုကို အလိုအလျောက် မပြုလုပ်နိုင်ပါဘူး။
- `!ai auto on` (သို့ `OPENCODE_AUTO=1`): `--auto` flag ပါသွားပါမယ် — OpenCode က permission မခဲ့ထားတဲ့ edit/bash တွေကို **Matrix မှာ မမေးတော့ဘဲ အလိုအလျောက် approve** လုပ်သွားပါမယ်။ ဖုန်းကနေ လုပ်ချင်စိတ် မရှိပဲ ဖိုင်တွေ ပျက်စီးနိုင်တဲ့ အန္တရာယ် ရှိပါတယ်။
- လုံခြုံဆုံး အသုံးပြုပုံ: အများသုံး `!ai` အတွက် auto off ထားပြီး၊ project ဖိုင်တွေ edit လုပ်စေချင်တဲ့အချိန်မှာသာ `!ai auto on` လုပ်ပြီး အလုပ်ပြီးရင် `!ai auto off` ပြန်ထားပါ။ ဒါမှမဟုတ် dedicated `plan` agent သုံးပါ:
  - `!ai agent plan` + `!ai auto off` → အကြံဉာဏ်ပဲ ပါဝင်ပါမယ်။
  - `!ai agent build` + `!ai auto on` → အကြောင်းအရာအပေါ် မူတည်ပြီး edit/shell auto approve ဖြစ်ပါမယ်။ (OpenCode default `build` agent ရဲ့ permission က edit/bash ကို allow ဖြစ်နေပါတယ်။)
- မပြောင်းသင့်တဲ့ အရေးကြီး project တွေမှာ `git commit` အသစ်ထုတ်ထားပြီးမှ AI ကို အလုပ်ခိုင်းပါ။ `.env` ဖိုင်တွေကိုတော့ OpenCode default permission က `ask` ထားသမျှပါပဲ။
- ဖုန်း lock/biometric, Element session security, private room rule များကို `readme/01_android.md` အပိုင်း ၆ အတိုင်း လိုက်နာပါ။

## $\color{red}{\text{Environment settings}}$

`bot.env` ထဲမှာ optional အဖြစ် ထည့်နိုင်တဲ့ setting တွေက အောက်ပါအတိုင်းပါ (အားလုံးမထည့်ထားရင်တောင် အလုပ်လုပ်ပါတယ်):

| Setting | Default | အဓိက အသုံးပြုပုံ |
| --- | --- | --- |
| `OPENCODE_BIN` | `~/.opencode/bin/opencode` (ရှိရင်) | OpenCode CLI အပြည့်အစုံလမ်းကြောင်း; `/usr/bin/opencode` (Rune launcher) မသုံးမိစေရန် |
| `OPENCODE_TIMEOUT` | `600` | `!ai` prompt တစ်ခုအတွက် အများဆုံး စက္ကန့်; ကျော်ရင် process group ကို ရပ်ပါမယ် |
| `OPENCODE_MODEL` | OpenCode default model | ဥပမာ `opencode-go/kimi-k3.2-flash`; Matrix မှာ `!ai model` နဲ့လည်း ပြောင်းနိုင်သည် |
| `OPENCODE_AGENT` | `build` | `build`, `plan` စတဲ့ agent ID; Matrix မှာ `!ai agent` နဲ့လည်း ပြောင်းနိုင်သည် |
| `OPENCODE_AUTO` | `0` | `1` ထားရင် `--auto` (permission auto approve) အဖြစ် စတင်ပါမယ် |
| `OPENCODE_MAX_OUTPUT` | `30000` | Matrix မှာ ပြန်ပို့မယ့် အဖြေ အများဆုံး character အရေအတွက် (အဆုံးမှာ ဖျော့ထုတ်ပေးသည်) |
| `OPENCODE_STANDALONE` | `1` | `1` = private server (`--standalone`); `0` = shared background service သုံး (unreachable ဖြစ်ရင် auto fallback ဖြစ်သည်) |

> `AI_AGENT` ဆိုတဲ့ အမည်ကို အသုံးမပြုထားပါဘူး။ OpenCode ရဲ့ terminal/shell integration က ကိုယ့်ဘာသာ `AI_AGENT=opencode` ဆိုတဲ့ env variable ထုတ်လွှတ်ထားလို့ bot ကို OpenCode terminal ထဲက စတင်မိရင် conflict ဖြစ်နိုင်ပါတယ်။ ဒါကြောင့် `OPENCODE_AGENT` ကို သုံးထားပါတယ်။

ပြင်ပြီးရင် `sudo systemctl restart matrix-term-bot.service` လုပ်ပါ။ Matrix မှာ `!ai auto` ခဏ ခဏ ပြောင်းမယ်ဆိုရင် `bot.env` ပြန်မပြင်ထားသမျှ service restart ရင် `bot.env` ထဲက default အတိုင်း ပြန်သွားပါမယ်။

## $\color{red}{\text{ပြဿနာရှာဖွေခြင်း}}$

| ပြဿနာ | စစ်ဆေးရန် / ဖြေရှင်းနည်း |
| --- | --- |
| `!ai` ပို့ပေမယ့် ဘာမှ မပြန် | Room unencrypted မဟုတ်ဘူးလား၊ sender/room ID ကိုက်မကိုက်၊ `systemctl status matrix-term-bot.service` နဲ့ `journalctl -u matrix-term-bot.service -n 50` စစ်ပါ |
| `OpenCode binary not found or not executable` | `OPENCODE_BIN=/home/mr_robot/.opencode/bin/opencode` ကို `/etc/matrix-term-bot/bot.env` မှာ မှန်ကန်စွာ ထည့်ပြီး restart လုပ်ပါ |
| အဖြေမှာ `[stderr]` လိုရှိပြီး ဖိုင်မပြုပြင်ဘူး | Auto-approve ပိတ်ထားလို့ပါ: `!ai status` နဲ့ စစ်ပြီး လိုအပ်ရင် `!ai auto on` သုံးပါ |
| `Agent not found` အမှား | လွန်ခဲ့တဲ့ version က shared service (Rune 2.6.6) နဲ့ mismatch ဖြစ်နိုင်သည်; `OPENCODE_STANDALONE=1` (default) နဲ့ `OPENCODE_AGENT=build` က အခု update မှာ သတ်မှတ်ပြီးသား ဖြစ်ပါတယ်။ Service အသစ်ကို install ပြန်လုပ်ထားမထား စစ်ပါ |
| ပြီးဆုံးမအောင် ကြာမြင့်နေ | `!ai status` နဲ့ busy မဟုတ်မဟုတ် ကြည့်ပြီး လိုရင် `!ai stop` ပို့ပါ; နောက်ထပ် folder မကြောင်း အသစ်တွေ ပို့ခြင်း မပြုအပ်ပါ |
| Model မရ / quota အမှား | `!ai model` နဲ့ လက်ရှိ model ကြည့်ပြီး `!ai model opencode-go/kimi-k3.2-flash` လို သိထားတဲ့ model ကို ပြောင်းကြည့်ပါ |

## $\color{red}{\text{PC ဘက် စမ်းသပ်ခြင်း commands}}$

Unit tests က network သို့ model quota မသုံးပါဘူး; fake OpenCode script နဲ့ process lifecycle (timeout, process-group kill, stop, standalone fallback, HTML escape, whitelist) ကို စမ်းပါတယ်။

```bash
cd ~/Desktop/Git/matrix
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pytest
export PYTHONPATH=""
python -m pytest -q
deactivate
```

Code syntax နဲ့ systemd unit ကိုသာ အမြန်စစ်ချင်ရင်:

```bash
cd ~/Desktop/Git/matrix
python3 -m py_compile matrix_term_bot.py
systemd-analyze verify ./matrix-term-bot.service
```

References:
- [matrix_term_bot.py](../matrix_term_bot.py)
- [test_matrix_term_bot.py](../test_matrix_term_bot.py)
- [bot.env.example](../bot.env.example)
- [matrix-term-bot.service](../matrix-term-bot.service)
- [README.md](../README.md)
- [01_android.md](01_android.md)
- [01_markdown_header_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/01_markdown_header_rules.md)
- [04_markdown_command_line_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/04_markdown_command_line_rules.md)
