# $\color{#00c853}{\text{Matrix Terminal Bot}}$

Element (Matrix) room ကနေ Linux terminal (`!cmd`) နဲ့ OpenCode AI agent (`!ai`) ကို remote ခိုင်းနိုင်တဲ့ Python bot ပါ။
Whitelist လုပ်ထားတဲ့ user တစ်ဦးနဲ့ room တစ်ခုကနေ `!cmd <command>` သို့မဟုတ် `!ai <prompt>` ပို့မှသာ လုပ်ဆောင်ပါတယ်။ Encrypted room (`matrix-nio[e2e]`) နဲ့ `!verify` SAS verification ကိုလည်း ပံ့ပိုးပါတယ်။

## $\color{red}{\text{ဖိုင်စာရင်း}}$

- `matrix_term_bot.py` — bot script (`matrix-nio` AsyncClient, `!cmd` + `!ai` + `!verify`, E2EE store)
- `test_matrix_term_bot.py` — unit tests (whitelist, HTML escape, timeout, `!ai` lifecycle, SAS verification)
- `requirements.txt` — Python dependencies (`matrix-nio[e2e]` / vodozemac)
- `bot.env.example` — `/etc/matrix-term-bot/bot.env` template
- `matrix-term-bot.service` — systemd unit template
- `apps/gui/matrix_term_bot_gui.py` — PyQt6 service manager GUI (Install / Update, Uninstall, status/log)
- `apps/gui/matrix_term_bot_service_helper.py` — pkexec သုံးတဲ့ privileged service helper (`.env` ကို bot.env အဖြစ် install)
- `apps/gui/install_desktop.sh` — Desktop icon/app launcher install script
- `readme/01_android.md` — Android Element ကနေ `!cmd` ကို ထိန်းချုပ်ရန် လမ်းညွှန်
- `readme/02_matrix_term_bot.md` — bot architecture နဲ့ Mermaid diagrams
- `readme/03_android_opencode.md` — Android Element ကနေ OpenCode AI (`!ai`) သုံးရန် လမ်းညွှန်
- `TODO.md` — ဆက်လုပ်ရမယ့် task စာရင်း
- `.gitignore` — `.env`, `.venv`, cache များ commit မဖြစ်အောင် ကာကွယ်ပေးသည်

## $\color{red}{\text{Local စမ်းသပ်ခြင်းနည်းလမ်း}}$

### $\color{cyan}{\text{Virtual Environment ပြင်ဆင်ခြင်း}}$

```bash
cd ~/Desktop/Git/matrix
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp bot.env.example .env   # edit values
chmod 600 .env
deactivate

sudo apt install python3-pyqt6
```

- `MATRIX_DEVICE_ID` သည် `MATRIX_ACCESS_TOKEN` ရဲ့ `/account/whoami` `device_id` နဲ့ တိတိကျကျ တူရမယ် (အောက်က Device ID စစ်ဆေးခြင်း ကြည့်ပါ)
- `.env` ထဲမှာ token/user/room အားလုံး ဖြည့်ပြီးမှ run ပါ; `MATRIX_ACCESS_TOKEN` နဲ့ `MATRIX_REFRESH_TOKEN` နှစ်ခုအနက် အနည်းဆုံးတစ်ခု လိုပါတယ်
- **Token အလိုအလျောက် refresh:** Matrix refresh-token flow သုံးချင်ရင် `.env` မှာ `MATRIX_REFRESH_TOKEN` ထည့်ပါ။ Bot က startup နဲ့ သက်တမ်းကုန်ခါနီးမှာ `/_matrix/client/v3/refresh` ခေါ်ပြီး access token အသစ်ယူပါတယ်။ Matrix က refresh token ကို rotate လုပ်တတ်တာမို့ token အသစ်တွေကို `MATRIX_TOKEN_STATE_PATH` (default `~/.local/share/matrix-term-bot/token.json`, mode `600`) မှာ သိမ်းထားပါတယ်။ ဒါကြောင့် state file ကို မဖျက်ပါနဲ့; `.env` မှာ `MATRIX_REFRESH_TOKEN` အသစ်ထည့်လျှင် cached state ကို အလိုအလျောက် reset လုပ်ပါတယ်။

### $\color{cyan}{\text{Device ID စစ်ဆေးခြင်း}}$

Token ရဲ့ real `device_id` ကို server ကနေ ရယူရန် (token ကို screen မှာ မပြပါ):

```bash
cd ~/Desktop/Git/matrix
set -a; source .env; set +a

curl -sS -H "Authorization: Bearer ${MATRIX_ACCESS_TOKEN}" \
  "https://matrix.org/_matrix/client/v3/account/whoami" | python3 -m json.tool
```

ရလာတဲ့ `device_id` ကို `.env`/`bot.env` ရဲ့ `MATRIX_DEVICE_ID` နဲ့ တူအောင်ထားပါ။
`whoami` က `M_UNKNOWN_TOKEN: Token is not active` ပြန်ရင် token က expire/revoke ဖြစ်နေတာမို့ Element မှာ bot account ကို login ပြန်ဝင်ပြီး token/refresh token အသစ်ယူရပါမယ်။

**Refresh token ရယူနည်း (တစ်ခါတည်း bootstrap):** bot account password နဲ့ login API ကို `"refresh_token": true` ထည့်ခေါ်ပြီး ရလာတဲ့ `refresh_token` ကို `.env`/`bot.env` ရဲ့ `MATRIX_REFRESH_TOKEN` မှာ ထည့်ပါ (password ကို bot.env ထဲ မသိမ်းပါနဲ့)။ ရလာတဲ့ `device_id` ကို `MATRIX_DEVICE_ID` နဲ့ တိုက်ပါ — device တူရင် E2EE store ကို ဆက်သုံးနိုင်ပါတယ်။

### $\color{cyan}{\text{CLI Run ခြင်း}}$

```bash
# CLI
cd ~/Desktop/Git/matrix
source .venv/bin/activate
export PYTHONPATH=""
set -a; source .env; set +a
python matrix_term_bot.py
# Ctrl+C နဲ့ ရပ်ပြီးရင်
deactivate
```

Element room ထဲမှာ `!cmd uptime` လို့ ပို့ပြီး စမ်းပါ။

- Bot ရဲ့ reply မှာ command စာသားကို ပြန်မထည့်ဘဲ output ကိုပဲ ပို့ပါတယ်; `$ command` line ပါစေချင်ရင် `CMD_ECHO=1` ထည့်ပါ
- Command တွေက default အားဖြင့် service user ရဲ့ home directory မှာ run ပါတယ်; `MATRIX_WORKDIR` env နဲ့ default directory ပြောင်းနိုင်ပါတယ်
- `!cmd cd /path` သို့မဟုတ် `!cmd cd /path && ls` လို command ရဲ့ directory ပြောင်းမှုကို နောက်ထပ် `!cmd` တွေအတွက် မှတ်ထားပါတယ်
- Encrypted room သုံးရင် first run မှာ `~/.local/share/matrix-term-bot/store` (mode `700`) ကို အလိုအလျောက် ဖန်တီးမယ်; store directory ကို မဖျက်ပါနဲ့
- **Systemd service နဲ့ CLI ကို တစ်ပြိုင်နက် မမ run ပါနဲ့** — device/store တစ်ခုတည်းကို နှစ်ခုသုံးရင် key upload conflict ဖြစ်နိုင်ပါတယ်

## $\color{red}{\text{Systemd Service အဖြစ် Install လုပ်ခြင်း}}$

```bash
cd ~/Desktop/Git/matrix
# 1) unit ထဲက User/Group ကို သင့် Linux username နဲ့ ကိုက်အောင် ပြင်ပါ (template default: mr_robot)
nano matrix-term-bot.service

# 2) files + venv + E2EE dependencies
sudo mkdir -p /etc/matrix-term-bot /opt/matrix-term-bot
sudo cp matrix_term_bot.py requirements.txt /opt/matrix-term-bot/
sudo python3 -m venv /opt/matrix-term-bot/.venv
sudo /opt/matrix-term-bot/.venv/bin/pip install --disable-pip-version-check -r /opt/matrix-term-bot/requirements.txt

# 3) runtime config (root-only, bot.env mode 600) — real values ထည့်ပါ
sudo chmod 700 /etc/matrix-term-bot
sudo install -m 600 -o root -g root bot.env.example /etc/matrix-term-bot/bot.env
sudo nano /etc/matrix-term-bot/bot.env

# 4) systemd unit enable + start
sudo cp matrix-term-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now matrix-term-bot.service
```

- `bot.env` တွင် ဖြည့်ရမည့်အဓိကတန်ဖိုးများ — `MATRIX_HOMESERVER`, `MATRIX_BOT_USER_ID`, `MATRIX_DEVICE_ID`, `MATRIX_ACCESS_TOKEN` (သို့မဟုတ် `MATRIX_REFRESH_TOKEN`), `MATRIX_ALLOWED_USER`, `MATRIX_ALLOWED_ROOM`
- Token အလိုအလျောက် refresh အတွက် `MATRIX_REFRESH_TOKEN` ကို ထည့်နိုင်ပြီး rotated-token state ကို `MATRIX_TOKEN_STATE_PATH` (default `~/.local/share/matrix-term-bot/token.json`) မှာ mode `600` နဲ့ သိမ်းပါတယ်; state file ကို မဖျက်ပါနဲ့ (token အသစ်နဲ့ reset လုပ်ချင်မှသာ ဖျက်ပါ)
- `MATRIX_DEVICE_ID` သည် `MATRIX_ACCESS_TOKEN` ရဲ့ `/account/whoami` `device_id` နဲ့ တူရမယ်; Element ထဲ login ဝင်ထားတဲ့ device ကို bot အတွက် မသုံးဘဲ bot အတွက် device/token သီးသန့်သုံးပါ
- `MATRIX_STORE_PATH` (default `~/.local/share/matrix-term-bot/store`), `SAS_AUTO_VERIFY` စတဲ့ optional တန်ဖိုးတွေကို `bot.env` မှာ ထည့်နိုင်တယ်; `/etc/matrix-term-bot` သည် `root:root` mode `700` နဲ့ `bot.env` သည် mode `600` ဖြစ်ရမယ်
- E2EE store directory ကို service user (`User=`) ရဲ့ home အောက်မှာ mode `700` နဲ့ ဖန်တီးမယ်; store directory ကို မဖျက်ပါနဲ့
- Systemd service ဖွင့်ထားချိန် CLI ကို တစ်ပြိုင်နက် မမ run ပါနဲ့ (device/store conflict ဖြစ်နိုင်သည်)

### $\color{cyan}{\text{Code update လုပ်ခြင်း}}$

```bash
cd ~/Desktop/Git/matrix
sudo cp matrix_term_bot.py requirements.txt /opt/matrix-term-bot/
sudo /opt/matrix-term-bot/.venv/bin/pip install --disable-pip-version-check -r /opt/matrix-term-bot/requirements.txt
sudo systemctl restart matrix-term-bot.service
```

## $\color{red}{\text{Service စစ်ဆေးခြင်း}}$

```bash
systemctl status matrix-term-bot.service --no-pager
journalctl -u matrix-term-bot.service -n 50 --no-pager
journalctl -u matrix-term-bot.service -f
```

Log မှာ `E2EE enabled (store: ...)` နဲ့ `Matrix terminal bot online.` ပေါ်ရမယ်။
`matrix-nio E2EE dependencies are missing` ပေါ်ရင် `/opt/matrix-term-bot/.venv` ထဲကို `requirements.txt` (e2e အပါ) install ပြန်လုပ်ပါ။

**Troubleshooting — `Initial sync failed: SyncError: M_UNKNOWN_TOKEN Token is not active`:** ဒါက code/GUI update မဟုတ်ဘဲ token က server က ငြင်းပယ်နေတာပါ (expire/revoke/logout ဖြစ်ခြင်း)။
1. `.env` ထဲက token ကို `whoami` နဲ့ စစ်ပါ; active မဖြစ်တော့ရင် Element မှာ bot account ကို login ပြန်ဝင်ပြီး token အသစ် (သို့) `MATRIX_REFRESH_TOKEN` အသစ် ယူပါ။
2. `MATRIX_REFRESH_TOKEN` သုံးထားရင် token state file ကို မဖျက်ဘဲ `.env` ကို update လုပ်ပြီး GUI **Install / Update** နှိပ်ပါ။
3. `device_id` ပြောင်းသွားရင် `MATRIX_DEVICE_ID` ကိုပါ update လုပ်ပါ။

## $\color{red}{\text{SAS Device Verification}}$

Encrypted room မှာ Element က bot device ကို verified မလုပ်ထားလည်း room key sharing အလုပ်လုပ်နိုင်ပါတယ် (verified လုပ်ခြင်းက extra trust အတွက်သာ)။

- `!verify` — လက်ရှိ verification status နဲ့ emoji/decimal ပြ
- `!verify start [device_id]` — bot ကနေ သင့် device ဆီ legacy SAS verification စတင်
- `!verify accept` — Element ကနေ လာတဲ့ request ကို လက်ခံ
- `!verify confirm` / `!verify reject` / `!verify cancel` — SAS အတည်ပြုခြင်း / ငြင်းပယ်ခြင်း / ရပ်ခြင်း
- `SAS_AUTO_VERIFY=1` — bot က auto-accept လုပ်ပြီး emoji ပြပေးမယ်; Element ဘက်က “They match” ကို user က နှိပ်ရမယ်

မှတ်ချက် — Element Web version အသစ်ရဲ့ **Verify User** သည် DM room ထဲက **in-chat key verification** (`m.key.verification.request` room message) ကို သုံးတာဖြစ်ပြီး `matrix-nio 0.26` က မပံ့ပိုးသေးပါ။ ဒါကြောင့် အဲဒီ Verify User prompt ကို bot က မဖြေကြားနိုင်ပါဘူး; `!verify start` ကို စမ်းနိုင်ပေမယ့် Element Web က legacy prompt မပြဘဲ cancel လုပ်နိုင်ပါတယ်။ Verification မဖြစ်သေးလည်း encrypted `!cmd`/`!ai` ကို ဆက်သုံးနိုင်ပါတယ်။

## $\color{red}{\text{OpenCode AI သုံးခြင်း}}$

`!cmd` အပြင် OpenCode AI agent ကို Matrix room ကနေ တိုက်ရိုက် မေးမြန်းနိုင်ပါတယ် (အသေးစိတ် Android လမ်းညွှန်ကို [readme/03_android_opencode.md](readme/03_android_opencode.md) ကြည့်ပါ):

- `!ai <prompt>` — OpenCode `run --format json` နဲ့ အဖြေ ထုတ်ပြီး Matrix မှာ ပြန်ပို့ပါတယ် (quote မထည့်လည်း ရပါတယ်)
- Session က folder အလိုက် မှတ်ထားပါတယ်; `!ai new` နဲ့ အသစ်စ, `!ai status` နဲ့ အခြေအနေကြည့်, `!ai stop` နဲ့ run နေတာကို ချက်ချင်း ရပ်ပါ
- `!ai cd <folder>` နဲ့ လုပ်ဆောင်မယ့် directory ပြောင်းပါ (`!cmd` ရဲ့ `CURRENT_CWD` နဲ့ မျှဝေပါတယ်)
- Default (`OPENCODE_AUTO=0`) မှာ OpenCode permission prompt တွေကို auto-reject လုပ်ပါတယ် (edit/shell ကို မခေါ်ခွင့်မပြုပါ); လိုအပ်မှ `!ai auto on` သုံးပါ
- Default က `OPENCODE_STANDALONE=1` (`--standalone` private server) နဲ့ `OPENCODE_AGENT=build` ဖြစ်ပါတယ် — `/usr/bin/opencode` Rune launcher အစား `~/.opencode/bin/opencode` ကို အသုံးပြုပါတယ်
- `!ai` timeout က `OPENCODE_TIMEOUT` (default 600s); `!cmd` timeout က `CMD_TIMEOUT` (default 30s) အတိုင်း ဖြစ်ပါတယ်

Unit tests run ရန် (network သို့ model quota မသုံးပါ):

```bash
cd ~/Desktop/Git/matrix
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt pytest
export PYTHONPATH=""
python -m pytest -q
deactivate
```

## $\color{red}{\text{GUI Manager နဲ့ Desktop Icon}}$

PyQt6 GUI က service status နဲ့ log ကိုပြပြီး **Install / Update** နဲ့ **Uninstall** ကိုပဲ လုပ်ဆောင်နိုင်ပါတယ်။ GUI က token/key များကို မေးမဟောင်းတော့ဘူး — repo ထဲက `.env` ကို `/etc/matrix-term-bot/bot.env` (root:root, mode `600`) အဖြစ် copy လုပ်ပြီး code, venv နဲ့ `matrix-nio[e2e]` dependencies ကို `/opt/matrix-term-bot` ထဲကို install လုပ်ပေးတယ်။

- Repo `.env` မရှိရင် ရှိပြီးသား `/etc/matrix-term-bot/bot.env` ကို ထိန်းထားတယ်; နှစ်ခုလုံးမရှိရင် error ပြတယ်
- Install မလုပ်ခင် `.env` ထဲမှာ real values ဖြည့်ထားပြီး mode `600` ထားပါ; service user ကို repo `.env` ပိုင်ရှင် (သို့မဟုတ် pkexec လုပ်သူ) ကနေ ယူတယ်
- Uninstall က service unit, `/etc/matrix-term-bot`, `/opt/matrix-term-bot` ကို ဖျက်ပြီး service user home ထဲက E2EE store ကို ထိန်းထားတယ်
- Privileged operation များကို `pkexec` နဲ့ လုပ်ပါတယ်

```bash
cd ~/Desktop/Git/matrix
./apps/gui/install_desktop.sh
```

- `~/Desktop/matrix-term-bot-manager.desktop` နဲ့ app menu ထဲမှာ **Matrix Terminal Bot Manager** icon ပေါ်လာမယ်
- GUI ကို တိုက်ရိုက် run ချင်ရင်:

```bash
cd ~/Desktop/Git/matrix
/usr/bin/python3 apps/gui/matrix_term_bot_gui.py
```

- Note: GUI က system `/usr/bin/python3` နဲ့ PyQt6 ကို သုံးပါတယ်; bot service ကတော့ `/opt/matrix-term-bot/.venv` ကို သုံးပါတယ်။

## $\color{red}{\text{လုံခြုံရေးမှတ်ချက်များ}}$

- Token ကို code ထဲ ဘယ်တော့မှ hardcode မလုပ်ပါနဲ့; `bot.env` ကို `root:root`, `600` ထားပါ။ `/etc/matrix-term-bot` ကို mode `700` ထားပါ။
- `.env` ကို mode `600` ထားပါ; `.env` နဲ့ `bot.env` ကို git commit မလုပ်ပါနဲ့ — `.gitignore` ထဲမှာ ကာကွယ်ထားပါတယ်။
- `MATRIX_REFRESH_TOKEN` နဲ့ token state (`MATRIX_TOKEN_STATE_PATH`, default `~/.local/share/matrix-term-bot/token.json`) ကို mode `600` ထားပြီး ဘယ်သူနဲ့မှ မမျှဝေပါနဲ့; access token/recovery key တွေကို Desktop ပေါ်မှာ plaintext ဖိုင်နဲ့ မသိမ်းပါနဲ့။
- Token state file ကို မဖျက်ပါနဲ့ — rotated refresh token တွေ ပါတာမို့ ဖျက်ရင် နောက် restart မှာ refresh မလုပ်နိုင်တော့ပါဘူး; `.env` မှာ `MATRIX_REFRESH_TOKEN` အသစ်ထည့်ရင်တော့ cached state ကို အလိုအလျောက် reset လုပ်ပါတယ်။
- `MATRIX_ACCESS_TOKEN`/`MATRIX_DEVICE_ID` ကို `/account/whoami` နဲ့ စစ်ပါ; `MATRIX_DEVICE_ID` မကိုက်ရင် E2EE keys upload နဲ့ verification မအလုပ်လုပ်ပါဘူး။
- E2EE store (`MATRIX_STORE_PATH`, default `~/.local/share/matrix-term-bot/store`, mode `700`) မှာ Olm account, sessions နဲ့ verified-device state ရှိတာမို့ store directory ကို မဖျက်ပါနဲ့; ဖျက်ရင် device keys အသစ်ဖြစ်ပြီး verify/key sharing ပြန်လုပ်ရပါမယ်။
- `MATRIX_ALLOWED_USER` နဲ့ `MATRIX_ALLOWED_ROOM` နှစ်ခုလုံး ကိုက်မှ command run ပါတယ်။
- Output ကို HTML escape လုပ်ပြီး ပို့ပါတယ်။
- `CMD_TIMEOUT` default 30s ဖြစ်ပါတယ်။ ကြာမယ့် shell job တွေအတွက် `tmux new-session -d ...` နဲ့ detach လုပ်ပြီး `tmux capture-pane` / `tail` နဲ့ ပြန်စစ်ပါ။ `!cmd` timeout သက်ရောက်ရင် process group တစ်ခုလုံးကို သတ်ပစ်ပါတယ်။
- `!ai` က Matrix sync ကို မပိတ်ဆို့ဘဲ background task မှာ run ပါတယ်; `!ai stop` က process group ကို `SIGINT` ပြီးရင် မရပ်ရင် `SIGKILL` နဲ့ ရပ်ပါတယ်။
- OpenCode `!ai` အတွက် `!ai auto on` (`OPENCODE_AUTO=1`) ဟာ file edit နဲ့ shell command တွေကို အလိုအလျောက် ခွင့်ပြုသွားပါတယ်; မလိုအပ်ပါက off ထားပါ။
- Public IP / port forwarding / VPS မလိုပါဘူး — PC ဘက်က homeserver ဆီ outbound ချိတ်ပါတယ်။
- Encrypted room သုံးချင်ရင် `requirements.txt` ထဲက `matrix-nio[e2e]` (vodozemac) ကို install လုပ်ထားရမယ်; service venv ထဲကို `pip install -r /opt/matrix-term-bot/requirements.txt` နဲ့ ထည့်ပါ။ Element မှာ room encryption ဖွင့်ပါ။
- `!cmd`/`!ai`/`!verify` အားလုံးသည် whitelisted `MATRIX_ALLOWED_USER` နဲ့ `MATRIX_ALLOWED_ROOM` အတွက်သာ အလုပ်လုပ်ပါတယ်; encrypted room မှာ bot device ကို verify မလုပ်ရသေးလည်း Element က room key share လုပ်နိုင်ပါတယ်။
- Element Web အသစ်ရဲ့ in-chat verification ကို `matrix-nio 0.26` မပံ့ပိုးသေးပါ; verification မဖြစ်သေးလည်း encrypted `!cmd` အလုပ်လုပ်ပါတယ်။

References:
- [AGENTS.md](AGENTS.md)
- [01_android.md](readme/01_android.md)
- [03_android_opencode.md](readme/03_android_opencode.md)
- [bot.env.example](bot.env.example)
- [matrix-term-bot.service](matrix-term-bot.service)
- [01_markdown_header_rules.md](rom_dynamics_rules/.rom_dynamics_rules/rules/01_markdown_header_rules.md)
- [04_markdown_command_line_rules.md](rom_dynamics_rules/.rom_dynamics_rules/rules/04_markdown_command_line_rules.md)