# $\color{#00c853}{\text{MATRIX\_REFRESH\_TOKEN အသုံးပြုနည်း}}$

ဒီဖိုင်မှာ `matrix-term-bot` ရဲ့ `MATRIX_REFRESH_TOKEN` ကို ဘယ်လိုရယူရမလဲ၊ `.env`/`bot.env` မှာ ဘယ်လိုထည့်ရမလဲ၊ bot က refresh token ကို ဘယ်လို အလိုအလျောက် သုံးပြီး token အသစ်ယူရမလဲ၊ ပြဿနာတက်ရင် ဘယ်လိုပြင်ရမလဲ ဆိုတာတွေကို ဖော်ပြထားပါတယ်။

## $\color{red}{\text{Refresh token ဆိုတာ ဘာလဲ}}$

- `MATRIX_ACCESS_TOKEN` က Matrix API ခေါ်ဖို့ ခဏတာ သုံးရတဲ့ token ဖြစ်ပြီး သက်တမ်းကုန်တတ်ပါတယ်။
- `MATRIX_REFRESH_TOKEN` က access token သက်တမ်းကုန်ခါနီး/ကုန်သွားရင် `POST /_matrix/client/v3/refresh` ခေါ်ပြီး access token အသစ် (နဲ့ တစ်ခါတစ်ရံ refresh token အသစ်) ယူဖို့ သုံးတဲ့ token ဖြစ်ပါတယ်။
- `MATRIX_REFRESH_TOKEN` ထည့်ထားရင် bot ကို ပြန် login မလုပ်ရဘဲ token ကို အလိုအလျောက် အသစ်လုပ်ပေးနိုင်ပါတယ်။
- `MATRIX_ACCESS_TOKEN` နဲ့ `MATRIX_REFRESH_TOKEN` နှစ်ခုအနက် **အနည်းဆုံးတစ်ခု** လိုပါတယ်။ `MATRIX_REFRESH_TOKEN` ရှိရင် `MATRIX_ACCESS_TOKEN` ကို placeholder/အဟောင်း ထားခဲ့နိုင်ပါတယ် — startup မှာ refresh token နဲ့ access token အသစ်ယူပြီး အစားထိုးပါတယ်။

## $\color{red}{\text{သက်ဆိုင်ရာ Environment Variables}}$

| Variable | Default | အသုံးပြုပုံ |
| --- | --- | --- |
| `MATRIX_REFRESH_TOKEN` | (none) | refresh-token flow အတွက် ကနဦး refresh token။ ထည့်ထားမှ automatic refresh အလုပ်လုပ်ပါတယ် |
| `MATRIX_TOKEN_STATE_PATH` | `~/.local/share/matrix-term-bot/token.json` | rotated access/refresh token နဲ့ expiry ကို သိမ်းတဲ့ state file (mode `600`) |
| `MATRIX_DEVICE_ID` | — | login က ပြန်လာတဲ့ `device_id` နဲ့ တိတိကျကျ တူရမယ် (E2EE store အတွက်) |
| `MATRIX_ACCESS_TOKEN` | — | static fallback access token (refresh token ရှိရင် placeholder ထားနိုင်တယ်) |

## $\color{blue}{\text{အဆင့် ၁ — Refresh token ရယူခြင်း (bootstrap)}}$

Bot account password နဲ့ login API ကို `"refresh_token": true` ထည့်ခေါ်ပြီး `refresh_token` ကို တစ်ခါတည်း ယူပါ။ password ကို `bot.env` ထဲ သို့မဟုတ် shell history ထဲ မသိမ်းပါနဲ့။

```bash
curl -sS -X POST "https://matrix.org/_matrix/client/v3/login" \
  -H "Content-Type: application/json" \
  --data '{"type":"m.login.password","identifier":{"type":"m.id.user","user":"@pc_bot:matrix.org"},"password":"<PASSWORD>","initial_device_display_name":"matrix-term-bot","refresh_token":true}' | python3 -m json.tool
```

- Response ထဲက `refresh_token` ကိုပဲ ကူးယူပါ။
- `device_id` ကိုလည်း မှတ်ထားပါ — `MATRIX_DEVICE_ID` နဲ့ တူရပါမယ်။
- E2EE store ရှိပြီးသား device ကို ဆက်သုံးချင်ရင် request body ထဲမှာ `"device_id":"<EXISTING_DEVICE_ID>"` ထည့်ပါ။ မထည့်ရင် server က `device_id` အသစ်ပေးပြီး E2EE store ကို ဆက်မသုံးနိုင်တော့ပါဘူး။

## $\color{blue}{\text{အဆင့် ၂ — .env / bot.env မှာ ထည့်ခြင်း}}$

```env
MATRIX_HOMESERVER=https://matrix.org
MATRIX_BOT_USER_ID=@pc_bot:matrix.org
MATRIX_DEVICE_ID=LINUX_PC_BOT
MATRIX_REFRESH_TOKEN=<refresh_token_from_login>
# MATRIX_ACCESS_TOKEN=syt_old_or_placeholder
# MATRIX_TOKEN_STATE_PATH=/home/mr_robot/.local/share/matrix-term-bot/token.json
```

- `MATRIX_DEVICE_ID` က login response ရဲ့ `device_id` နဲ့ တူအောင်ထားပါ။
- `.env` / `/etc/matrix-term-bot/bot.env` ကို mode `600` ထားပါ။ `/etc/matrix-term-bot` က mode `700` ဖြစ်ရမယ်။
- `MATRIX_TOKEN_STATE_PATH` ကို ချိန်ညှိချင်မှ ထည့်ပါ; မထည့်ရင် default ကို သုံးပါတယ်။

## $\color{blue}{\text{အဆင့် ၃ — Run ပြီး စစ်ဆေးခြင်း}}$

```bash
cd ~/Desktop/Git/matrix
source .venv/bin/activate
export PYTHONPATH=""
set -a; source .env; set +a
python matrix_term_bot.py
```

Systemd နဲ့ run ရင် `bot.env` update ပြီး:

```bash
sudo systemctl restart matrix-term-bot.service
systemctl status matrix-term-bot.service --no-pager
journalctl -u matrix-term-bot.service -n 50 --no-pager
```

Log ထဲမှာ အောက်ပါအတိုင်း တွေ့ရပါမယ်:

- `Matrix access token refreshed (expires in <N>s)` — refresh အောင်မြင်ပြီး expiry သိရှိတယ်
- `Matrix access token refreshed` — refresh အောင်မြင်ပြီး `expires_in_ms` မပါဘူး
- `MATRIX_REFRESH_TOKEN changed; resetting cached token state` — env ထဲက refresh token အသစ်နဲ့ state file မကိုက်တဲ့အခါ cached state ကို reset လုပ်တယ်

Log ထဲမှာ access token သို့မဟုတ် refresh token ကို ဘယ်တော့မှ မရေးထုတ်ပါဘူး။

## $\color{red}{\text{Bot ရဲ့ Refresh Flow (အလိုအလျောက်)}}$

1. **Startup (`TokenManager.initialize`)**
   - State file ကို ဖတ်ပါတယ်။ ဖိုင်ထဲက `user_id`/`device_id` က လက်ရှိ config နဲ့ မကိုက်ရင် မလုပ်ပါဘူး။
   - State ထဲက `seed_hash` နဲ့ env က `MATRIX_REFRESH_TOKEN` ရဲ့ hash မကိုက်ရင် (token အသစ်ထည့်ထား) cached state ကို reset လုပ်ပြီး env က token ကို သုံးပါတယ်။
   - Cached access token မကုန်သေးရင် အဲဒါကို သုံးပါတယ်။ မရှိ/ကုန်ခါနီးရင် `/_matrix/client/v3/refresh` ခေါ်ပါတယ်။
   - Startup refresh မအောင်မြင်ပေမယ့် static `MATRIX_ACCESS_TOKEN` ရှိရင် warning ထုတ်ပြီး အဲဒါနဲ့ ဆက်လုပ်ပါတယ်။ နှစ်ခုလုံးမရရင် exit လုပ်ပါတယ်။
2. **Background refresh loop (`run_refresh_loop`)**
   - `expires_in_ms` ရှိရင် သက်တမ်းမကုန်ခင် (`skew = min(60s, max(5s, lifetime × 0.2))`) refresh လုပ်ပါတယ်။
   - `expires_in_ms` မရှိရင် ၁ နာရီ (3600s) တစ်ခါ refresh လုပ်ပါတယ်။
   - Refresh မအောင်မြင်ရင် ၆၀ စက္ကန့်နောက်မှ ပြန်ကြိုးစားပါတယ်။
3. **`M_UNKNOWN_TOKEN` တွေ့ရင် (`handle_unknown_token`)**
   - Access token expire/revoke ဖြစ်နေရင် refresh token နဲ့ access token အသစ်ယူပြီး ဆက်လုပ်ပါတယ်။ မအောင်မြင်ရင် ၆၀ စက္ကန့်စောင့်ပြီး ပြန်ကြိုးစားပါတယ်။
4. **State သိမ်းခြင်း**
   - Refresh တစ်ခါလုပ်တိုင်း `access_token`, `refresh_token`, `expires_at`, `lifetime`, `seed_hash`, `updated_at` ကို `MATRIX_TOKEN_STATE_PATH` မှာ atomic ဖြစ်အောင် (`tmp` + `os.replace`) mode `600` နဲ့ သိမ်းပါတယ်။ ဖိုင်ရှိပြီးသား parent directory ကို mode `700` နဲ့ ဖန်တီးပါတယ်။

## $\color{#EF5350}{\text{Token State File ကို မဖျက်ပါနဲ့}}$

Matrix က refresh token ကို refresh တစ်ခါလုပ်တိုင်း **rotate** လုပ်တတ်ပါတယ်။ ဒါကြောင့် နောက်ဆုံးရ token စုံကို state file မှာ သိမ်းထားတာပါ။

- State file ကို ဖျက်ရင် သို့မဟုတ် ပျက်သွားရင် နောက် restart မှာ env ထဲက refresh token (သုံးပြီးသား/rotate ဖြစ်သွားတဲ့ token) ကို ပြန်သုံးရတာမို့ refresh မလုပ်နိုင်တော့ဘူး။
- State file ကို မဖျက်ဘဲ **env ထဲက `MATRIX_REFRESH_TOKEN` ကို အသစ်ပြောင်းလိုက်ရင်** bot က `seed_hash` မကိုက်တာကို သိပြီး cached state ကို အလိုအလျောက် reset လုပ်ပါတယ်။
- State file ကို mode `600` ထားပြီး backup/ကူးယူတဲ့အခါလည်း လုံခြုံအောင် သတိထားပါ။
- `matrix-term-bot.service` နဲ့ CLI ကို တစ်ပြိုင်နက် မမ run ပါနဲ့ — token state နဲ့ E2EE store တစ်ခုတည်းကို နှစ်ခုသုံးရင် ပဋိပက္ခဖြစ်နိုင်ပါတယ်။

## $\color{#1565C0}{\text{ပြဿနာတက်ရင် ပြင်နည်း}}$

| လက္ခဏာ | အကြောင်းရင်း | ဖြေရှင်းနည်း |
| --- | --- | --- |
| Log မှာ `HTTP 401: M_UNKNOWN_TOKEN ...` | Refresh token expire/revoke ဖြစ်နေတယ် | Element မှာ bot account ကို login ပြန်ဝင်ပြီး refresh token အသစ်ယူပါ; `.env`/`bot.env` ရဲ့ `MATRIX_REFRESH_TOKEN` ကို အသစ်ပြောင်းပါ (state file ကို မဖျက်ပါနဲ့) |
| Startup မှာ `Token refresh failed: ...` ပြီး exit | Refresh token မမှန်ဘူး၊ network မရဘူး၊ static access token လည်း မရှိဘူး | Token/`MATRIX_HOMESERVER` စစ်ပါ; လိုအပ်ရင် refresh token အသစ်ယူပါ |
| `M_UNKNOWN_TOKEN: Token is not active` | Access token expire/revoke ဖြစ်နေတယ် | Refresh token ရှိရင် bot က အလိုအလျောက် refresh လုပ်နိုင်ပါတယ်; မလုပ်နိုင်ရင် refresh token အသစ်ယူပါ |
| Refresh ပြီးနောက် restart မှာ refresh မလုပ်နိုင်တော့ | Token state file ပျက်သွား/ဖျက်မိ | Refresh token အသစ်ယူပြီး `.env`/`bot.env` မှာ ထည့်ပါ (cached state auto reset ဖြစ်တယ်) |
| `Ignoring token state for a different user/device` | State file က အခြား user/device အတွက် | `MATRIX_BOT_USER_ID`/`MATRIX_DEVICE_ID` ကို login response နဲ့ တိုက်စစ်ပါ |

## $\color{red}{\text{လုံခြုံရေး သတိပြုရန်}}$

- `MATRIX_REFRESH_TOKEN`, `MATRIX_ACCESS_TOKEN`, token state file နဲ့ E2EE recovery key တွေကို ဘယ်သူနဲ့မှ မမျှဝေပါနဲ့။
- Password ကို `bot.env` သို့မဟုတ် shell history ထဲ မသိမ်းပါနဲ့; bootstrap login ကို လိုအပ်ချိန်မှပဲ run ပါ။
- Token/recovery key တွေကို Desktop ပေါ်မှာ plaintext ဖိုင်နဲ့ မသိမ်းပါနဲ့။
- `bot.env` ကို `root:root` mode `600`, `/etc/matrix-term-bot` ကို mode `700` ထားပါ။
- Git ထဲကို real `bot.env`/`.env` ဘယ်တော့မှ commit မလုပ်ပါနဲ့ — `bot.env.example` ကို placeholder အတိုင်းသာ ထားပါ။
