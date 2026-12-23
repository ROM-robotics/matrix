# $\color{#00c853}{\text{Android မှ Matrix Terminal Bot ကို ထိန်းချုပ်ခြင်း}}$

ဒီစာရွက်စာတမ်းက Android ဖုန်းကနေ Element (Matrix) သုံးပြီး PC ပေါ်မှာ run ထားတဲ့ `matrix-term-bot` ကို ဘယ်လိုထိန်းချုပ်ရမလဲ ဖော်ပြထားပါတယ်။ Bot က PC ပေါ်မှာ run နေပြီး Android က Element app ကနေ message ပို့/ဖတ်ရုံပဲ လုပ်ပါတယ်။

## $\color{red}{\text{လိုအပ်ချက်များ}}$

- PC ဘက်မှာ `matrix-term-bot.service` run နေပြီး `bot.env` ထဲမှာ `MATRIX_ALLOWED_USER` နဲ့ `MATRIX_ALLOWED_ROOM` ဖြည့်ထားပြီးဖြစ်ရမယ်
- Android ဖုန်းမှာ Element (သို့မဟုတ် Element X) install ထားရမယ်
- Owner account ရဲ့ user ID (ဥပမာ `@yourname:matrix.org`) နဲ့ password/login ရှိရမယ်

## $\color{red}{\text{၁။ Element Install နဲ့ Login}}$

- Play Store သို့မဟုတ် F-Droid ကနေ **Element** install ပါ
- **Bot account မဟုတ်ဘဲ Owner account** နဲ့ login ဝင်ပါ
- Element ရဲ့ profile/settings ထဲမှာ ပြသတဲ့ user ID က `MATRIX_ALLOWED_USER` နဲ့ တိတိကျကျတူရပါမယ်
- Same owner account ကို device အများကြီးကနေ login ဝင်လို့ရပါတယ်; whitelist က device မဟုတ်ဘဲ user ID ကို စစ်တာပါ

## $\color{red}{\text{၂။ Private Room ဖန်တီးခြင်း}}$

- Bot အတွက် **private room အသစ်တစ်ခု** ဖန်တီးပါ
- Room ကို public directory မှာ မပြပါနဲ့; Guest access ပိတ်ထားပါ
- Bot account (ဥပမာ `@pc_bot:matrix.org`) ကို room ထဲ invite ပါ
- အခြားလူတွေ မဖိတ်ပါနဲ့ — owner နဲ့ bot နှစ်ဦးတည်း ထားပါ
- **Room encryption ပိတ်ထားပါ** — လက်ရှိ bot က unencrypted room အတွက်သာ ဖြစ်ပါတယ်။ Encrypted room မှာ `!cmd` ပို့ရင် bot က မဖတ်နိုင်ပါဘူး
- Room ID ကို ယူရန်: Room Settings → Advanced → Internal room ID (သို့မဟုတ် Room ID) ကို copy လုပ်ပါ။ `!roomid:server` ပုံစံ ဖြစ်ရမယ်
- Element X မှာ Room ID မတွေ့ရင် Element Classic သို့မဟုတ် PC က Element ကနေ ယူပါ

## $\color{red}{\text{၃။ Room ID ကို PC ဘက်မှာ ထည့်ခြင်း}}$

PC ပေါ်က environment file ထဲမှာ ရလာတဲ့ Room ID ကို ထည့်ပါ:

```bash
sudo nano /etc/matrix-term-bot/bot.env
```

```ini
MATRIX_ALLOWED_ROOM=!roomid:matrix.org
```

ပြင်ပြီးရင် service ကို restart လုပ်ပြီး status စစ်ပါ:

```bash
sudo systemctl restart matrix-term-bot.service
systemctl status matrix-term-bot.service --no-pager
journalctl -u matrix-term-bot.service -n 50 --no-pager
```

Element room ထဲမှာ `Matrix terminal bot online.` message ပေါ်လာရမယ်။

## $\color{red}{\text{၄။ Command ပို့ပြီး စမ်းသပ်ခြင်း}}$

- Room ထဲမှာ `!cmd uptime` လို့ ပို့ပါ
- `!cmd ` မှာ အစမှာ `!` ပါရမယ်၊ `cmd` နဲ့ command ကြားမှာ space တစ်ခု ပါရမယ်
- Output က `$ uptime` နဲ့ output အောက်မှာ code block အနေနဲ့ ပြန်လာရမယ်
- `!cmd` မပါတဲ့ စာတွေကို bot က လုံးဝ မလုပ်ပါဘူး
- Autocorrect က command စာသားကို မပြောင်းအောင် ဂရုစိုက်ပါ; command ကို plain text အနေနဲ့ ပို့ပါ

စမ်းသပ်ရန် ဥပမာ command များ:

```text
!cmd uname -a
!cmd df -h
!cmd systemctl --user status
```

## $\color{red}{\text{၅။ Notification နဲ့ ကြာမြင့်တဲ့ Job}}$

- Element ကို Android Settings ထဲမှာ **Battery Optimization မလုပ်ရ (Unrestricted)** ထားပါ
- OEM ဖုန်းတွေမှာ Autostart ဖွင့်ပြီး Recent apps ထဲမှာ Element ကို lock ထားပါ
- F-Droid က Element သုံးရင် push notification အတွက် ntfy/UnifiedPush လိုအပ်နိုင်ပါတယ်
- 30 စက္ကန့်ထက်ကြာမယ့် job တွေအတွက် တိုက်ရိုက်မစောင့်ဘဲ PC ဘက်မှာ tmux နဲ့ detach လုပ်ပါ:

```text
!cmd tmux new-session -d -s build 'make -j4 > /tmp/build.log 2>&1'
!cmd tail -n 50 /tmp/build.log
```

- tmux session ရဲ့ screen ကို ကြည့်ချင်ရင်:

```text
!cmd tmux capture-pane -pt build | tail -n 50
```

- PC မှာ OpenCode AI ကို Matrix ကနေ တိုက်ရိုက် မေးချင်ရင် `!ai` command တွေ သုံးနိုင်ပါတယ် (timeout 600s, `!ai stop` နဲ့ ရပ်နိုင်သည်): [03_android_opencode.md](03_android_opencode.md) ကို ကြည့်ပါ။

## $\color{red}{\text{၆။ လုံခြုံရေး Checklist}}$

- ဖုန်းမှာ Screen lock နဲ့ Element app lock/biometric ဖွင့်ထားပါ
- **Bot access token ကို ဖုန်းထဲ မသိမ်းပါနဲ့** — token က PC ရဲ့ `/etc/matrix-term-bot/bot.env` မှာပဲ ရှိရမယ်
- `bot.env` permission ကို `root:root`, `600` ဖြစ်နေဆဲ စစ်ပါ
- Room ထဲက output တွေမှာ IP, path, log တွေ ပါနိုင်လို့ screenshot/share လုပ်တဲ့အခါ သတိထားပါ
- Owner account မှာ 2FA/recovery key ထားပါ
- ဖုန်းပျောက်ရင် Element → Settings → Security & Privacy → Session Manager ကနေ session ကို remote revoke လုပ်ပါ
- Room ကို private ထားပြီး bot နဲ့ owner ကလွဲလို့ ဘယ်သူကိုမှ invite မလုပ်ပါနဲ့

## $\color{red}{\text{ပြဿနာရှာဖွေခြင်း}}$

| ပြဿနာ | စစ်ဆေးရန် |
| --- | --- |
| `!cmd` ပို့ပေမယ့် ဘာမှ မပြန် | Room ID နဲ့ `MATRIX_ALLOWED_ROOM` တူမတူ၊ `MATRIX_ALLOWED_USER` ကိုယ့် user ID ဟုတ်မဟုတ်၊ room encryption ပိတ်ထားမထား၊ `systemctl status` |
| `Matrix terminal bot online.` မပေါ် | `journalctl -u matrix-term-bot.service -n 50` မှာ auth/token error ရှိမရှိ၊ token revoke ဖြစ်နေမနေ |
| အဖြေနှေးပြီး notification မလာ | Element battery optimization ပိတ်၊ background data ခွင့်ပြု |
| `Timeout after 30s` | `CMD_TIMEOUT` တိုးမထားဘဲ tmux နဲ့ detach လုပ်ပါ (AI prompt အတွက်က `!ai` ကို သုံးပါ) |
| Encrypted room မှာ မရ | Unencrypted private room အသစ်ဖန်တီးပါ သို့မဟုတ် `matrix-nio[e2e]` + Olm store ထည့်ပါ |

References:
- [README.md](README.md)
- [bot.env.example](bot.env.example)
- [matrix-term-bot.service](matrix-term-bot.service)
- [matrix_term_bot.py](matrix_term_bot.py)
- [01_markdown_header_rules.md](rom_dynamics_rules/.rom_dynamics_rules/rules/01_markdown_header_rules.md)
