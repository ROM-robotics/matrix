# $\color{#00c853}{\text{Matrix Terminal Bot ဖွဲ့စည်းပုံနှင့် Program Flow}}$

ဒီဖိုင်မှာ `matrix_term_bot.py` ရဲ့ architecture, class structure, program flow နဲ့ လက်ရှိပါဝင်တဲ့ feature များကို ဖော်ပြထားပါတယ်။

## $\color{red}{\text{အရောင်သတ်မှတ်ချက်}}$

| အမျိုးအစား | အရောင် | Hex | အသုံးပြုပုံ |
| --- | --- | --- | --- |
| class | အပြာ | `#1565C0` | `AsyncClient`, parser, event, module |
| constructor / start | အပြာနု | `#90CAF9` | program စတင်တဲ့ node |
| member function / process | အစိမ်းနု | `#A5D6A7` | function နဲ့ process အဆင့်များ |
| override / error / reject | အနီ | `#EF5350` | error, timeout, stop, ignore, exit |
| structure / config / condition | gray | `#B0BEC5` | env, state, lock, condition, data |

## $\color{red}{\text{လက်ရှိ Feature များ}}$

- **`!cmd <shell command>`** — whitelisted user နဲ့ room ထဲကနေ Linux shell command run ပြီး stdout/stderr ကို ပြန်ပို့ပါတယ်
- **`!ai <prompt>`** — OpenCode CLI ကို `opencode run --format json` နဲ့ non-interactive run လုပ်ပြီး assistant reply ကို ပြန်ပို့ပါတယ်
- **Per-directory session** — folder တစ်ခုချင်းစီအတွက် OpenCode session ID ကို `AI_SESSIONS` မှာ မှတ်ထားပြီး `AI_SESSION_GEN` နဲ့ race condition ကို ကာကွယ်ပါတယ်
- **Shared working directory** — `!cmd cd <path>` နဲ့ `!ai cd <folder>` နှစ်ခုလုံးက `CURRENT_CWD` ကို ပြောင်းပြီး command တွေကြားမှာ directory ကို မှတ်ထားပါတယ်
- **Persistent `cd` detection** — shell command တိုင်းရဲ့ အဆုံးမှာ `CWD_MARKER` နဲ့ `$PWD` ကို ဖတ်ပြီး `cd` ရဲ့ ရလဒ်ကို နောက် command အတွက် သိမ်းထားပါတယ်
- **Command echo toggle** — default အနေနဲ့ output ကိုပဲ ပို့ပါတယ်; `CMD_ECHO=1` ဆိုရင် `$ command` line ပါ ထည့်ပါတယ်
- **Whitelist** — `MATRIX_ALLOWED_USER` နဲ့ `MATRIX_ALLOWED_ROOM` နှစ်ခုလုံး ကိုက်မှသာ လုပ်ဆောင်ပါတယ်; bot ရဲ့ ကိုယ်ပိုင် message နဲ့ bot startup မတိုင်ခင် message တွေကို မလုပ်ပါ
- **Shell timeout + process group kill** — `CMD_TIMEOUT` ကျော်ရင် process group တစ်ခုလုံးကို `SIGKILL` လုပ်ပြီး partial output ကို ပြန်ပို့ပါတယ်
- **OpenCode timeout + stop** — `OPENCODE_TIMEOUT` ကျော်ရင် သို့မဟုတ် `!ai stop` ရင် process group ကို `SIGINT` ပြီး grace period နောက် `SIGKILL` လုပ်ပါတယ်
- **Background event tasks** — message တစ်ခုချင်းစီကို `asyncio.create_task()` နဲ့ run လို့ `sync_forever()` ပိတ်မနေဘဲ `!ai stop` ကို အချိန်မီ လက်ခံနိုင်ပါတယ်
- **Separate locks** — shell command တွေအတွက် `_SHELL_LOCK`, OpenCode prompt တွေအတွက် `_AI_LOCK` ကို သီးသန့်ထားပါတယ်
- **NDJSON parser** — `AiOutputParser` က `opencode run --format json` ရဲ့ stdout ကနေ `sessionID`, text, tool usage, error တွေကို incremental ဖတ်ပါတယ်
- **Standalone retry** — shared OpenCode server မရရင် `OPENCODE_STANDALONE=0` အခြေအနေမှာ `--standalone` နဲ့ တစ်ခါ ပြန် run ပါတယ်
- **Output formatting** — ANSI strip, error dedup, stderr tail, `OPENCODE_MAX_OUTPUT` truncate လုပ်ပြီး reply ပို့ပါတယ် (`[tools]` summary နဲ့ running acknowledgement မပို့ပါ)
- **HTML safe reply** — `send_text()` က `html.escape()` လုပ်ပြီး 3500 char chunk စီ `<pre><code>` နဲ့ ပို့ပါတယ်
- **E2EE support** — `matrix-nio[e2e]` (vodozemac) ရှိရင် `MATRIX_STORE_PATH` မှာ Olm/Megolm store ဖွင့်ပြီး encrypted room မှာ စာဖတ်/ပို့နိုင်ပါတယ်
- **SAS verification** — Element ကနေ bot device ကို verify လုပ်ရင် `m.key.verification.request`/`start`/`key`/`mac`/`cancel` to-device events ကို ကိုင်တွယ်ပြီး room ထဲက `!verify accept|confirm|reject|cancel` command နဲ့ interactive verification လုပ်နိုင်ပါတယ်
- **Graceful shutdown** — `sync_forever()` ရပ်ရင် background task တွေ cancel လုပ်ပြီး running OpenCode process ကို terminate လုပ်ကာ `client.close()` ခေါ်ပါတယ်

## $\color{red}{\text{Environment Variables}}$

| Variable | Default | အသုံးပြုပုံ |
| --- | --- | --- |
| `MATRIX_HOMESERVER` | `https://matrix.org` | Matrix homeserver URL |
| `MATRIX_BOT_USER_ID` | (required) | Bot ရဲ့ Matrix user ID |
| `MATRIX_DEVICE_ID` | `LINUX_PC_BOT` | Bot device ID |
| `MATRIX_ACCESS_TOKEN` | (required) | Bot access token |
| `MATRIX_STORE_PATH` | `~/.local/share/matrix-term-bot/store` | Encrypted room အတွက် E2EE store directory (mode `700`) |
| `MATRIX_ALLOWED_USER` | (required) | Command လက်ခံမယ့် owner user ID |
| `MATRIX_ALLOWED_ROOM` | (required) | Command လက်ခံမယ့် room ID |
| `CMD_TIMEOUT` | `30` | `!cmd` timeout (seconds) |
| `CMD_ECHO` | `0` | `1` ဆိုရင် reply မှာ `$ command` ပါမယ် |
| `MATRIX_WORKDIR` | home directory | စတင် working directory |
| `OPENCODE_BIN` | auto-detect | OpenCode CLI path (default `~/.opencode/bin/opencode` ကို ဦးစားပေး) |
| `OPENCODE_TIMEOUT` | `600` | `!ai` prompt timeout (seconds) |
| `OPENCODE_MAX_OUTPUT` | `30000` | `!ai` reply အများဆုံး char အရေအတွက် |
| `OPENCODE_MODEL` | empty | OpenCode model override |
| `OPENCODE_AGENT` | `build` | OpenCode agent |
| `OPENCODE_AUTO` | `0` | `1` ဆိုရင် `--auto` ကို စတင်သုံးမယ် (`!ai auto` နဲ့ runtime ပြောင်းနိုင်တယ်) |
| `OPENCODE_STANDALONE` | `1` | `0` ဆိုရင် shared server သုံးပြီး မရရင် standalone retry |

## $\color{red}{\text{Command များ}}$

| Command | လုပ်ဆောင်ချက် |
| --- | --- |
| `!cmd <command>` | Shell command run ပြီး output ပြန်ပို့ |
| `!ai <prompt>` | OpenCode ကို prompt ပို့ (current folder ရဲ့ session ကို ဆက်သုံး) |
| `!ai new` | Next prompt အတွက် session အသစ်စတင် |
| `!ai stop` | လက်ရှိ run နေတဲ့ OpenCode prompt ကို ရပ် |
| `!ai status` | Folder, session, model, agent, auto-approve, timeout, binary ပြ |
| `!ai cd <folder>` | Working folder ပြောင်း (`!cmd` နဲ့ မျှဝေသုံး) |
| `!ai auto [on|off]` | `--auto` ကို toggle သို့မဟုတ် set |
| `!ai model [name|default]` | Model ပြ သို့မဟုတ် ပြောင်း |
| `!ai agent [name|default]` | Agent ပြ သို့မဟုတ် ပြောင်း |
| `!ai help` | AI command help ပြ |
| `!verify` / `!verify status` | လက်ရှိ E2EE SAS verification status နဲ့ emoji/decimal ပြ |
| `!verify accept` | Element က Verification request ကို လက်ခံ |
| `!verify confirm` | SAS emoji/decimal တူကြောင်း အတည်ပြုပြီး MAC ပို့ |
| `!verify reject` | SAS မတူကြောင်း reject လုပ်ပြီး cancel |
| `!verify cancel` | Verification ကို cancel |
| `!verify help` | Verification command help ပြ |

## $\color{red}{\text{Architecture Diagram}}$

```mermaid
flowchart LR
    subgraph Phone["Android / Element"]
        A["Owner user<br/>@yourname:matrix.org"]:::blue
        R["Private Room<br/>whitelisted room"]:::gray
    end

    subgraph HS["Matrix Homeserver"]
        S["matrix.org Sync API<br/>m.room.message"]:::blue
    end

    subgraph PC["Linux PC - systemd service"]
        B["matrix_term_bot.py<br/>AsyncClient"]:::blue
        OM["on_message()<br/>whitelist + dispatch"]:::green
        C["run_shell_command()<br/>Popen process group"]:::green
        AIC["handle_ai_command()<br/>subcommands + prompt"]:::green
        AIP["run_ai_pass()<br/>async subprocess"]:::green
        PARSER["AiOutputParser<br/>NDJSON parser"]:::blue
        OC["opencode CLI<br/>run --format json"]:::blue
        STATE["CURRENT_CWD<br/>AI_SESSIONS + AI_AUTO<br/>AI_MODEL + AI_AGENT"]:::gray
        LOCKS["asyncio.Lock<br/>shell lock + ai lock"]:::gray
        KILL["terminate_process_group()<br/>SIGINT then SIGKILL"]:::red
        OUT["send_text()<br/>html.escape + 3500 chunk"]:::green
    end

    A -->|"send !cmd or !ai"| R
    R -->|"room event"| S
    S -->|"sync_forever"| B
    B --> OM
    OM -->|"!cmd prefix"| C
    OM -->|"!ai prefix"| AIC
    C --> STATE
    AIC --> STATE
    AIC -->|"prompt"| AIP
    AIP --> OC
    OC -->|"stdout NDJSON"| PARSER
    PARSER --> AIP
    AIP -->|"timeout or !ai stop"| KILL
    C --> OUT
    AIP --> OUT
    LOCKS -.-> C
    LOCKS -.-> AIC
    OUT -->|"room_send reply"| S
    S -->|"new message"| R
    R -->|"show output"| A

    classDef blue fill:#1565C0,stroke:#0D47A1,color:#FFFFFF,stroke-width:2px;
    classDef ctor fill:#90CAF9,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef green fill:#A5D6A7,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef red fill:#EF5350,stroke:#C62828,color:#FFFFFF,stroke-width:2px;
    classDef gray fill:#B0BEC5,stroke:#78909C,color:#263238,stroke-width:2px;
```

## $\color{red}{\text{Class Structure Diagram}}$

```mermaid
classDiagram
    class AsyncClient {
        +String homeserver
        +String user_id
        +String device_id
        +String access_token
        +add_event_callback(cb, event_type)
        +sync(timeout, full_state)
        +sync_forever(timeout)
        +room_send(room_id, message_type, content)
        +close()
    }

    class AiOutputParser {
        +bytearray _buf
        +String session_id
        +list texts
        +dict tools
        +list errors
        +feed(data)
        +flush()
        +_handle_line(line)
    }

    class AiResult {
        +String session_id
        +list texts
        +dict tools
        +list errors
        +String stderr
        +int returncode
        +bool timed_out
        +bool cancelled
        +float elapsed
    }

    class matrix_term_bot {
        <<module>>
        +String HOMESERVER
        +String BOT_USER_ID
        +String ALLOWED_USER_ID
        +String ALLOWED_ROOM_ID
        +int CMD_TIMEOUT
        +int AI_TIMEOUT
        +int AI_MAX_OUTPUT
        +validate_config()
        +strip_ansi()
        +resolve_opencode_bin()
        +build_ai_argv()
        +format_ai_output()
        +run_shell_command()
        +_format_shell_output()
        +terminate_process_group()
        +run_ai_pass()
        +execute_ai_prompt()
        +stop_active_ai()
        +handle_ai_command()
        +send_text()
        +on_message()
        +main()
    }

    matrix_term_bot --> AsyncClient : uses
    matrix_term_bot --> AiOutputParser : parses NDJSON
    matrix_term_bot --> AiResult : returns
    matrix_term_bot ..> RoomMessageText : filters

    classDef blue fill:#1565C0,stroke:#0D47A1,color:#FFFFFF,stroke-width:2px;
    classDef gray fill:#B0BEC5,stroke:#78909C,color:#263238,stroke-width:2px;
    cssClass "AsyncClient" blue
    cssClass "RoomMessageText" blue
    cssClass "AiOutputParser" blue
    cssClass "AiResult" blue
    cssClass "matrix_term_bot" gray
```

## $\color{red}{\text{Main Program Flow Diagram}}$

```mermaid
flowchart TD
    Start(["Start<br/>asyncio.run(main())"]):::ctor
    Validate["validate_config()<br/>MATRIX env + timeout checks"]:::green
    Valid{"required env<br/>and positive timeouts"}:::gray
    ExitBad["SystemExit<br/>print missing or invalid config"]:::red
    Init["AsyncClient(HOMESERVER, BOT_USER_ID)<br/>set access_token and user_id"]:::blue
    Callback["add_event_callback<br/>RoomMessageText -> background task"]:::green
    InitSync["await client.sync<br/>timeout=30000, full_state=True"]:::green
    HasToken{"next_batch present"}:::gray
    SyncFail["await client.close()<br/>SystemExit sync failed"]:::red
    Online["send_text()<br/>Matrix terminal bot online."]:::green
    Forever["await client.sync_forever<br/>timeout=30000"]:::blue
    Event["RoomMessageText event"]:::blue
    Guard{"pass all filters<br/>old timestamp / self / sender / room"}:::gray
    Ignore["return without action"]:::red
    Dispatch{"message prefix"}:::gray
    ShellLock["async with shell lock<br/>cwd fallback home"]:::gray
    ShellRun["asyncio.to_thread<br/>run_shell_command Popen"]:::green
    ShellTimeout{"CMD_TIMEOUT<br/>expired"}:::gray
    KillShell["killpg SIGKILL<br/>keep partial output"]:::red
    CwdParse["_format_shell_output()<br/>remove CWD_MARKER lines<br/>update CURRENT_CWD"]:::green
    ShellError["output Error or exit code<br/>or Done no output"]:::green
    ReplyShell["reply = output<br/>or $ cmd + output if CMD_ECHO"]:::green
    Send["send_text()<br/>html.escape + chunk 3500"]:::green
    Close["finally cancel background tasks<br/>terminate OpenCode process<br/>client.close()"]:::gray

    Start --> Validate --> Valid
    Valid -->|"no"| ExitBad
    Valid -->|"yes"| Init --> Callback --> InitSync --> HasToken
    HasToken -->|"no"| SyncFail
    HasToken -->|"yes"| Online --> Forever --> Event --> Guard
    Guard -->|"no"| Ignore
    Guard -->|"yes"| Dispatch
    Dispatch -->|"!ai"| AIFlow["handle_ai_command()<br/>see AI flow diagram"]:::green
    Dispatch -->|"!cmd"| ShellLock --> ShellRun --> ShellTimeout
    ShellTimeout -->|"yes"| KillShell --> CwdParse
    ShellTimeout -->|"no"| CwdParse
    CwdParse --> ShellError --> ReplyShell --> Send
    Send --> Event
    AIFlow --> Send
    Forever -.->|"stop or interrupt"| Close

    classDef blue fill:#1565C0,stroke:#0D47A1,color:#FFFFFF,stroke-width:2px;
    classDef ctor fill:#90CAF9,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef green fill:#A5D6A7,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef red fill:#EF5350,stroke:#C62828,color:#FFFFFF,stroke-width:2px;
    classDef gray fill:#B0BEC5,stroke:#78909C,color:#263238,stroke-width:2px;
```

## $\color{red}{\text{OpenCode AI Flow Diagram}}$

```mermaid
flowchart TD
    AIStart(["handle_ai_command()"]):::ctor
    ParseAI{"subcommand or prompt"}:::gray
    Help["!ai help / status / new<br/>send_text()"]:::green
    Stop["!ai stop<br/>stop_active_ai()"]:::green
    StopProc["terminate_process_group()<br/>SIGINT -> grace 8s -> SIGKILL"]:::red
    Config["!ai auto / cd / model / agent<br/>update runtime state"]:::green
    Busy{"AI lock<br/>already held"}:::gray
    BusyMsg["send already running message"]:::red
    Running["log running prompt<br/>acquire AI lock"]:::green
    Prompt["execute_ai_prompt()<br/>session per CURRENT_CWD"]:::green
    AfterPrompt{"returncode error and<br/>server unavailable hint"}:::gray
    Retry["retry once with<br/>--standalone"]:::green
    SaveSession["save sessionID<br/>if generation unchanged"]:::gray
    Format["format_ai_output()<br/>text + errors + stderr tail<br/>truncate max output"]:::green
    AISend["send_text()<br/>chunks with HTML escape"]:::green
    AIShutdown["shutdown finally<br/>cancel tasks + terminate proc"]:::red

    AIStart --> ParseAI
    ParseAI -->|"help status new"| Help
    ParseAI -->|"stop"| Stop --> StopProc
    ParseAI -->|"auto cd model agent"| Config
    ParseAI -->|"prompt"| Busy
    Busy -->|"yes"| BusyMsg
    Busy -->|"no"| Running --> Prompt
    Prompt --> AfterPrompt
    AfterPrompt -->|"yes"| Retry
    AfterPrompt -->|"no"| SaveSession
    Retry --> SaveSession
    SaveSession --> Format --> AISend
    StopProc -.->|"cancels active prompt"| Prompt
    Running -.->|"sync stop request"| StopProc
    Format -.->|"timeout / stop"| AIShutdown

    classDef blue fill:#1565C0,stroke:#0D47A1,color:#FFFFFF,stroke-width:2px;
    classDef ctor fill:#90CAF9,stroke:#1E88E5,color:#0D47A1,stroke-width:2px;
    classDef green fill:#A5D6A7,stroke:#43A047,color:#1B5E20,stroke-width:2px;
    classDef red fill:#EF5350,stroke:#C62828,color:#FFFFFF,stroke-width:2px;
    classDef gray fill:#B0BEC5,stroke:#78909C,color:#263238,stroke-width:2px;
```

## $\color{red}{\text{အဓိက Flow အဆင့်များ}}$

1. `main()` က `validate_config()` နဲ့ required `MATRIX_*` env နဲ့ timeout/value များကို စစ်ပါတယ်။
2. `AsyncClient` ဖန်တီးပြီး `RoomMessageText` callback ကို register လုပ်ပါတယ်; event တစ်ခုချင်းစီကို background task အနေနဲ့ run ပါတယ်။
3. Initial `sync()` နဲ့ `next_batch` ယူပြီး `Matrix terminal bot online.` ပို့ကာ `sync_forever()` နဲ့ event အသစ်တွေကို စောင့်ပါတယ်။
4. `on_message()` က timestamp, sender, room ကို စစ်ပြီး `!ai` သို့မဟုတ် `!cmd ` prefix အလိုက် ခွဲပို့ပါတယ်။
5. `!cmd` ကို shell lock အောက်မှာ `asyncio.to_thread(run_shell_command)` နဲ့ run ပြီး timeout ဖြစ်ရင် process group ကို kill လုပ်ပါတယ်။ Marker ကနေ `CURRENT_CWD` ကို update လုပ်ပြီး output ကို `send_text()` နဲ့ ပို့ပါတယ်။
6. `!ai` ကို `handle_ai_command()` က subcommand (help/status/new/stop/auto/cd/model/agent) နဲ့ prompt ခွဲပါတယ်; prompt ကို AI lock အောက်မှာ `opencode run --format json` နဲ့ run ပြီး NDJSON ကို `AiOutputParser` နဲ့ ဖတ်ပါတယ်။ Running acknowledgement မပို့ဘဲ အဖြေကိုပဲ ပြန်ပို့ပါတယ်။
7. Timeout သို့မဟုတ် `!ai stop` ရင် `terminate_process_group()` က `SIGINT` ပြီး grace period နောက် `SIGKILL` လုပ်ပါတယ်; result ကို `format_ai_output()` နဲ့ ပြင်ဆင်ပြီး reply ပို့ပါတယ်။
8. ရပ်သွားချိန်မှာ background task တွေ cancel လုပ်ပြီး running OpenCode process ကို terminate လုပ်ကာ `client.close()` ခေါ်ပါတယ်။

References:
- [matrix_term_bot.py](../matrix_term_bot.py)
- [README.md](../README.md)
- [01_markdown_header_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/01_markdown_header_rules.md)
- [05_markdown_mermaid_rules.md](../rom_dynamics_rules/.rom_dynamics_rules/rules/05_markdown_mermaid_rules.md)
