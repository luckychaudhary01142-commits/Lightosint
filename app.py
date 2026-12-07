#!/usr/bin/env python3
# =====================================================================
#  OMEGA ALL-IN-ONE BOT  v6.0  --  SINGLE WORKING FILE
#  Saari di gayi files ka poora kaam ek hi Python file me.
#  Framework: python-telegram-bot v21 (async)  -> 100% runnable
#  Rich Message format + Premium (custom) emojis everywhere.
#  Duplicate functions removed. Config = FIRST 100 LINES.
# =====================================================================

import os, re, json, random, asyncio, logging, sqlite3, httpx, contextvars
import threading as _threading
from datetime import datetime, timedelta
from html import escape as esc

# =====================================================================
#  🔧 BOOTSTRAP: sahi python-telegram-bot ensure karo
#  (Host par purana 'python-telegram' package ho to 'Update' import fail
#   hota hai -> yahan auto-fix ho jata hai. Koi manual kaam nahi.)
# =====================================================================
def _ensure_ptb():
    import sys, subprocess, importlib, os as _os
    def _drop():
        for _m in [m for m in list(sys.modules)
                   if m == "telegram" or m.startswith("telegram.")]:
            sys.modules.pop(_m, None)
    def _ok():
        _drop()
        try:
            import telegram as _tg
            return hasattr(_tg, "Update") and hasattr(_tg, "__version__")
        except Exception:
            return False
    if _ok():
        return
    print("⚙️  Correct python-telegram-bot install kiya ja raha hai...", flush=True)
    _drop()
    # local shadowing file/folder? (bot dir me telegram.py / telegram/ ho to import fail)
    try:
        here = _os.path.dirname(_os.path.abspath(__file__))
        for bad in ("telegram.py", "telegram"):
            p = _os.path.join(here, bad)
            if _os.path.exists(p):
                try:
                    _os.rename(p, p + ".bak_shadow")
                    print("⚠️  Local shadow hata diya:", bad, flush=True)
                except Exception:
                    pass
    except Exception:
        pass
    base = [sys.executable, "-m", "pip"]
    def _pip(args):
        for extra in ([], ["--break-system-packages"]):
            try:
                subprocess.run(base + args + extra, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, check=False)
            except Exception:
                pass
    # 1) install correct package (break-system-packages -> PEP 668 fix)
    _pip(["install", "-q", "--upgrade", "python-telegram-bot==21.11.1"])
    if _ok():
        return
    # 2) remove wrong packages, then install again
    _pip(["uninstall", "-y", "python-telegram"])
    _pip(["uninstall", "-y", "telegram"])
    _pip(["install", "-q", "--upgrade", "python-telegram-bot==21.11.1"])
    if _ok():
        return
    # 3) user-site fallback
    for extra in (["--user"], []):
        try:
            subprocess.run(base + ["install", "-q"] + extra +
                           ["--break-system-packages", "--upgrade",
                            "python-telegram-bot==21.11.1"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                           check=False)
        except Exception:
            pass
        if _ok():
            return
    importlib.invalidate_caches()
    _drop()

try:
    _ensure_ptb()
except Exception as _e:
    print("bootstrap warning:", _e, flush=True)

try:
    from telegram import (Update, InlineKeyboardButton, InlineKeyboardMarkup,
                          BotCommand)
    from telegram.ext import (Application, CommandHandler, CallbackQueryHandler,
                              MessageHandler, TypeHandler, filters, ContextTypes)
    from telegram.constants import ParseMode
    from telegram.error import Conflict
    import telegram as _tg_diag
    print(f"✅ python-telegram-bot {getattr(_tg_diag,'__version__','?')} "
          f"({getattr(_tg_diag,'__file__','?')})", flush=True)
except ImportError as _imp:
    raise SystemExit(
        "\n❌ python-telegram-bot load nahi hua.\n"
        "   Terminal me ye chalao:\n"
        "     pip uninstall -y python-telegram telegram\n"
        "     pip install python-telegram-bot==21.11.1\n"
        f"   Error: {_imp}\n")

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
log = logging.getLogger("OmegaAllInOne")

# =====================================================================
#  ⚡ ULTRA-FAST CACHE  (DB/network round-trips kam karne ke liye)
# =====================================================================
import time as _time
_CACHE = {}

def _cache_get(k):
    v = _CACHE.get(k)
    if v and v[0] > _time.time():
        return v[1]
    return None

def _cache_set(k, val, ttl):
    _CACHE[k] = (_time.time() + ttl, val)

def _cache_del(k):
    _CACHE.pop(k, None)

def _cache_clear(prefix=""):
    for k in list(_CACHE):
        if k.startswith(prefix):
            _CACHE.pop(k, None)

# =====================================================================
#  📄 .env SUPPORT  (KataBump / Render / local) — token/keys .env se
# =====================================================================
try:
    from dotenv import load_dotenv as _load_dotenv
    _load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
except Exception:
    pass

# =====================================================================
#  ⚙️  CONFIG  --  SIRF YAHAN 3 CHEEZEIN BADLO (FIRST 100 LINES)
# =====================================================================
BOT_TOKEN           = os.environ.get("BOT_TOKEN", "9089949945:AAFNGyztrtYwEHLtnMGu5etFmAk94p4CzfU")
ADMIN_IDS           = [int(x) for x in os.environ.get("ADMIN_IDS", "9071507112").split(",") if x.strip()]
OWNER_ID            = 9071507112
ADMIN_USERNAME      = "lighttestingbbot"
FORCE_JOIN_CHANNELS = [
    {"title": "Main Channel", "username": "@lightmodz0",
     "link": "https://t.me/lightmodz0"},
]
BOT_NAME            = "test"
DEVELOPER_NAME      = "light"
DEVELOPER_CHANNEL   = "@lightmodz0"
CONTACT_USERNAME    = "li2ht"
CONTACT_URL         = "https://t.me/li2ht"
# "bot made by @username" -- har message ke footer me (clone bots me bhi yehi)
MADE_BY_USERNAME    = ADMIN_USERNAME
# ---- 📤 PAYOUT CHANNEL (har search ka masked result yahan jata hai) ----
PAYOUT_CHANNEL      = os.environ.get("PAYOUT_CHANNEL", "")   # e.g. "-1001234567890" ya "@payoutch"
PAYOUT_LINK         = os.environ.get("PAYOUT_LINK", "")      # join button ke liye (optional)
FREE_CREDITS        = 3
REFERRAL_BONUS      = 2
SEARCH_COST         = 1
DAILY_BONUS         = 5
# 🗄️ DB ko SCRIPT ke folder me anchor karo (cwd badalne par bhi table na khoye)
BASE_DIR            = os.path.dirname(os.path.abspath(__file__))
DB_NAME             = os.path.join(BASE_DIR, "omega_bot.db")
DATA_FILE           = os.path.join(BASE_DIR, "bot_data.json")
AUTO_DELETE_SECONDS = 0

# ---- 🔑 API KEYS (yahan apni keys daalo) ----
APIHUB_BASE = "https://villagee-sms-apis-shop-store.vercel.app"
APIHUB_KEY  = os.environ.get("APIHUB_KEY", "7-DAYS-DEMO-1YeRyM9GA8jec5sAxmF5XShu")
TITAN_KEY   = os.environ.get("TITAN_KEY", "TITANKENG")
JARVIS_BASE = "https://cybersameer-jarvis-apis1.onrender.com"
JARVIS_KEY  = os.environ.get("JARVIS_KEY", "AMRITA")
# ---- DADDY OSINT API (num / aadhaar / email) -- user provided ----
DADDY_BASE  = os.environ.get("DADDY_BASE", "https://reuters-memorabilia-insulin-disclose.trycloudflare.com")
DADDY_KEY   = os.environ.get("DADDY_KEY", "DADDY")
# ---- INDONESIA SIM CARD INFO API (nik/phone -> provider etc.) -- key: Ejaz1234 ----
INDO_API    = os.environ.get("INDO_API", "https://023fb.app.super.myninja.ai")
INDO_KEY    = os.environ.get("INDO_KEY", "Ejaz1234")
INDO_DB     = os.environ.get("INDO_DB", "indo.db")   # local fallback (agar API down ho)

# ---- 🧩 FILE-2 (Isko-merge-kro) APIs -- merged in (shadow-osint + related) ----
# Ye saari APIs 2nd file se aayi hain. Jahan feature same tha wahan inhe EXTRA
# source ke roop me add kiya gaya hai (fallback chain me). Jahan naya tha wahan
# naya service bana diya gaya hai.
SHADOW_BASE   = os.environ.get("SHADOW_BASE", "https://shadow-osint.vercel.app")
SHADOW_KEY    = os.environ.get("SHADOW_KEY", "SH")
DRIFT_VEH_BASE= os.environ.get("DRIFT_VEH_BASE", "https://drift-vehicle-info.vercel.app")
DRIFT_VEH_KEY = os.environ.get("DRIFT_VEH_KEY", "DRIFT")
GST2INFO_BASE = os.environ.get("GST2INFO_BASE", "https://gst-to-info.vercel.app")
GST2INFO_KEY  = os.environ.get("GST2INFO_KEY", "SH4DAW-D4DY")
EMAIL2NUM_BASE= os.environ.get("EMAIL2NUM_BASE", "https://email-to-number-xi.vercel.app")
EMAIL2NUM_KEY = os.environ.get("EMAIL2NUM_KEY", "SH4DAW-D4DY")
# ---- 🕵️ TG DATA API (Telegram ID / username -> phone number) --------------
# ⚠️ PURANA TG2NUM system (username-usrid-to-num.onrender.com) HATA diya gaya hai.
# Ab data GitHub repo "TELEGRAM-DATA-BASE-" wale naye premium API se aata hai.
#   API1 = hosted TG-data API (apna hosted URL yahan daalo / env TG_API_BASE)
#   API2 = apna doosra API (optional / env TG_API_BASE2)
#   + LOCAL PARQUET fallback (repo se auto-download) -> API down ho to bhi chale
#   + USERBOT GROUP fallback (@osintinfooooo par /tg <id>) -> last resort
TG_API_BASE    = os.environ.get("TG_API_BASE", "").rstrip("/")
TG_API_KEY     = os.environ.get("TG_API_KEY", "premium")
TG_API_BASE2   = os.environ.get("TG_API_BASE2", "").rstrip("/")
TG_API_KEY2    = os.environ.get("TG_API_KEY2", "premium")
TGDATA_PARQUET = os.environ.get("TGDATA_PARQUET", os.path.join(BASE_DIR, "tgdata.parquet"))
TGDATA_URL     = os.environ.get(
    "TGDATA_URL",
    "https://raw.githubusercontent.com/ejazabdulrehman584/TELEGRAM-DATA-BASE-/main/data/tgdata.parquet")
TG_GROUP       = os.environ.get("TG_GROUP", "osintinfooooo")   # userbot fallback group
# ---- 💾 DB BACKUP (auto-backup -> backup group + restore on startup) -------
BACKUP_CHAT          = os.environ.get("BACKUP_CHAT", "")   # backup group/channel (@name or -100...)
BACKUP_INTERVAL      = int(os.environ.get("BACKUP_INTERVAL", "120"))        # local .bak copy (sec)
BACKUP_SEND_INTERVAL = int(os.environ.get("BACKUP_SEND_INTERVAL", "600"))   # group send (sec)
# ---- 💎 HITEK premium APIs (num / full info) -- 2nd file se ----
HITEK_FULL_API = os.environ.get("HITEK_FULL_API", "https://hitek-info.onrender.com/search?query={}")
HITEK_NUM_API  = os.environ.get("HITEK_NUM_API",
    "https://sh4dow-d4dy-hi-tek-num-info.vercel.app/?number={}&key=SH4DAW-D4DY")
# ---- 🎮 FREE FIRE (2nd file se) ----
FF_LIVE_API    = os.environ.get("FF_LIVE_API",
    "http://rajfflivebot.onrender.com/pub/rajfflive/api?num={}&key=IMMORTAL")
FF_PLAYER_API  = os.environ.get("FF_PLAYER_API", "https://sextyinfo.vercel.app/player-info?uid={}")

# ---- 🕵️ USERBOT (TG ID -> Number via @FelixInfoXbot) -------------------------
# Public Telegram Desktop credentials -> user ko apni api_id/api_hash ki zaroorat NAHI.
TG_API_ID        = int(os.environ.get("TG_API_ID", "2040"))
TG_API_HASH      = os.environ.get("TG_API_HASH", "b18441a1ff607e10a989891a5462e627")
UB_WAIT_SECONDS  = int(os.environ.get("UB_WAIT_SECONDS", "12"))   # reply ka wait (max)
# ---- 🔑 USERBOT SESSION (koi embedded/default session NAHI) ----
# ⚠️ Pehle yahan ek hardcoded session tha — wo HATA diya gaya hai.
# Ab session SIRF Admin Panel se add hota hai (phone login ya StringSession paste)
# aur wahin se remove (logout) hota hai. Env var optional hai (deploy ke liye).
USERBOT_SESSION = os.environ.get("USERBOT_SESSION", "")
# ---- 🤖 FELIX INFO BOT (TG -> Number via inline-button flow) ----
# Userbot @FelixInfoXbot par jaata hai -> 'Telegram to Number' inline button click
# -> query bhejta hai -> reply aane par premium style me user ko deta hai.
FELIX_BOT   = os.environ.get("FELIX_BOT", "FelixInfoXbot")
FELIX_BTN   = os.environ.get("FELIX_BTN", "telegram")   # inline button text (partial)
FELIX_WAIT  = float(os.environ.get("FELIX_WAIT", "5"))  # max 5 sec reply wait
# branding lines jo user ko kabhi nahi dikhne chahiye (source chhupana hai)
FELIX_HIDE = ("felix", "powered by", "powered  by", "➿", "@FelixInfoXbot".lower())

# small-caps unicode -> normal ascii (button text "ᴛᴇʟᴇɢʀᴀᴍ ᴛᴏ ɴᴜᴍ" match karne ke liye)
_SMALLCAPS = {
 "ᴀ":"a","ʙ":"b","ᴄ":"c","ᴅ":"d","ᴇ":"e","ꜰ":"f","ɢ":"g","ʜ":"h","ɪ":"i","ᴊ":"j",
 "ᴋ":"k","ʟ":"l","ᴍ":"m","ɴ":"n","ᴏ":"o","ᴘ":"p","ǫ":"q","ʀ":"r","ꜱ":"s","ᴛ":"t",
 "ᴜ":"u","ᴠ":"v","ᴡ":"w","x":"x","ʏ":"y","ᴢ":"z","ᵢ":"i","ₙ":"n","ₜ":"t",
 # lookalike (Cyrillic/Greek/small-cap) chars jo Felix messages me aate hain
 "є":"e","η":"n","ᴧ":"a","ϻ":"m","υ":"u","ϲ":"c","ϳ":"j","ᴨ":"n","ѕ":"s","і":"i",
 "ᴩ":"p","ᴦ":"r","ᴫ":"l","ᴪ":"w","ꜱ":"s","ʀ":"r","ᴅ":"d","ʟ":"l","ᴛ":"t",
}
def _norm_btn(s):
    s = (s or "").lower()
    return "".join(_SMALLCAPS.get(ch, ch) for ch in s)
# ---- PROMO BOTS: "Also try" me dikhne wale bots (har baar random honge) ----
# ⚠️ INBUILT/HARDCODED bot HATA diya gaya. Ab "Also try" sirf LIVE bots
#    (main bot + saare active clones) se auto-pick karta hai — koi purana
#    fixed username nahi. Chaaho to niche apne extra bots daal sakte ho.
PROMO_BOTS = [
    # "YourBot2",
    # "YourBot3",
]
PROMO_COUNT = 1   # "Also try" me SIRF 1 bot dikhta hai (har baar different)
# ---- 🎬 BANNER VIDEO (har /start par dikhta hai) ----
BANNER_VIDEO = os.environ.get(
    "BANNER_VIDEO",
    "https://videotourl.com/videos/1789991128688-5e4051e4-1c3d-437c-b9a5-82e786943e72.mp4")
BANNER_CAPTION = os.environ.get(
    "BANNER_CAPTION",
    "<b>OMEGA ALL-IN-ONE BOT</b> — Sab kuch ek jagah!")
# ---- MAIN BOT USERNAME (clone bot bio me: "Powered By - @<main bot>") ----
# Khali chhodo to bot khud getMe se detect kar lega.
MAIN_BOT_USERNAME   = os.environ.get("MAIN_BOT_USERNAME", "")
# ---- KEEP-ALIVE (bot 2 min me off na ho) : chhota health server + watchdog ----
KEEPALIVE_PORT      = int(os.environ.get("PORT", os.environ.get("KEEPALIVE_PORT", "8080")))
KEEPALIVE_ENABLED   = os.environ.get("KEEPALIVE", "1") == "1"
# =====================================================================

# =====================================================================
#  💎 PREMIUM (CUSTOM) EMOJI IDs  (183+ unique, deduped)
# =====================================================================
PREMIUM_EMOJI_IDS = [
 "5350444080084033572","5316544208159390529","5240273732240433933","5240440196582892216",
 "5237834654672777563","5238211374844242611","5237689553497646699","5237875087494900064",
 "5240401391553373974","5237852848154239264","6190336264940559752","6152069549442208798",
 "5039823300683891773","5280592870875612496","6264791387032523779","6179259084722675328",
 "5294338978130972025","5041792560368977040","5841276284155467413","5386367538735104399",
 "5249053508681883137","5445046442789999895","5203910550542631009","5305763715692377402",
 "5399898266265475100","6271820143962101029","5447448489149625830","5251276970301335582",
 "6329854094252970694","4956596167451346576","6269429505035606029","5888781182249738113",
 "4956324463525233747","5291824687096027834","6122931975910069044","4956599758044005301",
 "5803389106327133323","5953835475629251780","6129828611055689014","6206323709469269680",
 "6206364485888779438","6206131320704215240","6206359976173118767","6206486956881223531",
 "6206047126460308544","6266967801580231067","5465270065102334742","5213395028038132311",
 "6267291337171670780","6068631133883471225","5352712960982654265","6244678063775289843",
 "5303074215761557545","5271676351265401784","5253521782203248759","5431699131837985981",
 "5431514529848638355","5310016772697503811","5269319281803295310","5431628883352895287",
 "5231197925178089666","5206492775075295242","5336983442125001376","5208929739519051795",
 "5258055536795985112","5220172546560771831","5251316745993481601","5300963565753091828",
 "6001146803842453932","5271564802374789855","5217549292205528507","5305640029224187396",
 "5458924899462564484","5253799705242004033","6147815573314082674","5220181900999544591",
 "5431423205959024384","5368383157752064482","5429168773330378560","4962999353804325687",
 "5197531888452925507","5303268481427319662","5458783805491924599","5251402074108749050",
 "6032951633669788826","6107295619188007306","6136389070521114052","5224663892646452625",
 "6224070406962155686","5956332814428280647","6276184294591304440","5269531045165816230",
 "5893457108849923772","6129579803600231171","6217759373427478148","6129758753412619088",
 "5348193633185065135","6217732620076191135","5233297966617338498","5895735846698487922",
 "6206158293098826053","5251595639694848975","5254001839287859496","5253690290950141189",
 "6203941699132067214","5956552154113119145","6224149653403734022","5287267357427776826",
 "5251633164824113101","6129801569941592173","5438181757906069988","6084584811379299518",
 "5224257782013769471","5334818215967076232","629397346931075476","6122823747029176731",
 "6129579597441801084","5933785498844666810","6129639980387015660","5244481838117826503",
 "6073263818752922517","6332476463844951514","5803420575552508108","6239930832128056797",
 "5372849966689566579","5084613633418199991","5289722755871162900","5116414868357907335",
 "4958526153955476488","5359664288241829619","6104835156978180672","6262597302989362227",
 "6149683785303595272","6176966310920983412","6260059243605398502","6269368817147711866",
 "6269490656779965144","6285048454255220485","6194737030165959506","6280525956771745921",
 "6269530591385882451","6267315814190290529","6269243378332864932","6266827283135207188",
 "6269141158111219856","6269163801178804220","6267264360482084046","6116362711761687276",
 "6109377153613172710","6266797059450347770","6273749318717412886","6176861049862493512",
 "6280576229363946136","6267261061947200606","6147770549171918136","6271712920103555728",
 "6269180384047533905","6266818250818983044","6282939930255563041","6149840323976632107",
 "6158862632926319619","6269085886177087845",
 "6280269890821558384","6269377686255178324","6266781064992134926","6129625171339778354",
 "6129650777934798600","6129879029676776924","6267186570034419608","6264961759795221684",
 "6129782839589214594","6269532506941298061","6129616057419175458","6271607783599117330",
 "6129577213734952104","6264510702329797113","6282619933717172908","6129631914438434952",
 "6129509499280563691","6271537028307881531","6129781254746282923","5289936786976435025",
 "6266822975283008965",
]
_s = set(); PREMIUM_EMOJI_IDS = [x for x in PREMIUM_EMOJI_IDS if not (x in _s or _s.add(x))]

EMOJI = {
 "star":"5350444080084033572","wave":"5316544208159390529","money":"6190336264940559752",
 "dollar":"6152069549442208798","gift":"5039823300683891773","slot":"5280592870875612496",
 "diamond":"6264791387032523779","shield":"6179259084722675328","robot":"5294338978130972025",
 "crown":"5041792560368977040","id":"5841276284155467413","clock":"5386367538735104399",
 "user":"5249053508681883137","phone":"5445046442789999895","clipboard":"5203910550542631009",
 "one":"5305763715692377402","two":"5316544208159390529","three":"5240273732240433933","globe":"5399898266265475100","india":"6271820143962101029",
 "satellite":"5447448489149625830","file":"5251276970301335582","party":"4956596167451346576",
 "computer":"4956324463525233747","chart":"4956599758044005301","mail":"5953835475629251780",
 "check":"6129828611055689014","fire":"5438181757906069988","link":"6084584811379299518",
 "cash":"5334818215967076232","verified":"629397346931075476","thumb":"6122823747029176731",
 "chat":"6129579597441801084","eyes":"5933785498844666810","rocket":"6129639980387015660",
 "camera":"5244481838117826503","bird":"6073263818752922517","angry":"6332476463844951514",
 "hundred":"5803420575552508108","free":"5084613633418199991","refresh":"5116414868357907335",
 "hourglass":"4958526153955476488","loading":"5359664288241829619","stats":"6129801569941592173",
 "trophy":"6129801569941592173","key":"6084584811379299518","lock":"6179259084722675328",
 "unlock":"5084613633418199991","ban":"6332476463844951514","plus":"6122823747029176731",
 "minus":"6332476463844951514","back":"5116414868357907335","settings":"6264791387032523779",
 "wallet":"6190336264940559752","broadcast":"5953835475629251780","ticket":"5280592870875612496",
 "users":"5249053508681883137","bolt":"6129639980387015660","ok":"6129828611055689014",
 "card":"5334818215967076232","bank":"5334818215967076232","voter":"5841276284155467413",
 "lpg":"6129639980387015660","whois":"5399898266265475100","name":"5249053508681883137",
 "family":"5249053508681883137","aadhaar":"5841276284155467413","upi":"5334818215967076232",
 "imei":"5445046442789999895","bgmi":"6129639980387015660","ff":"5438181757906069988",
 "pakistan":"5291825606219029010","rashan":"5039823300683891773","gas":"6129639980387015660",
 "gst":"5251276970301335582","pan":"6190336264940559752","vehicle":"5294338978130972025",
}

def em(name, fb="⭐"):
    return f'<tg-emoji emoji-id="{EMOJI.get(name, PREMIUM_EMOJI_IDS[0])}">{fb}</tg-emoji>'
def rpe(fb="⭐"):
    return f'<tg-emoji emoji-id="{random.choice(PREMIUM_EMOJI_IDS)}">{fb}</tg-emoji>'
def DIV():
    return em("fire","🔥") * 12

# =====================================================================
#  🌈 RICH MESSAGE HELPERS (sendRichMessage + auto fallback)
#  NOTE: CUR_TOKEN contextvar -> cloned bots apne token se bhejte hain
# =====================================================================
CUR_TOKEN = contextvars.ContextVar("cur_token", default=BOT_TOKEN)

# ⚡ SHARED HTTP CONNECTION POOLS
# Reusing one AsyncClient per event loop avoids creating a new TCP/TLS connection
# for every Telegram/API request. This is the biggest latency fix in this file.
_HTTP_CLIENTS = {}
_HTTP_CLIENT_LOCK = _threading.Lock()

def _http_client_key():
    try:
        return asyncio.get_running_loop()
    except RuntimeError:
        return None

async def _get_http_client(timeout=20):
    loop = _http_client_key()
    if loop is None:
        raise RuntimeError("No running event loop")
    client = _HTTP_CLIENTS.get(loop)
    if client is None or client.is_closed:
        limits = httpx.Limits(
            max_connections=128,
            max_keepalive_connections=64,
            keepalive_expiry=30.0,
        )
        timeout_cfg = httpx.Timeout(
            connect=5.0,
            read=float(timeout),
            write=10.0,
            pool=5.0,
        )
        client = httpx.AsyncClient(
            timeout=timeout_cfg,
            limits=limits,
            follow_redirects=True,
            headers={"User-Agent": "OmegaBot/6.0"},
            http2=False,
        )
        _HTTP_CLIENTS[loop] = client
    return client

async def _close_http_client():
    loop = _http_client_key()
    if loop is None:
        return
    client = _HTTP_CLIENTS.pop(loop, None)
    if client is not None and not client.is_closed:
        try:
            await client.aclose()
        except Exception:
            pass

def api_base():
    return f"https://api.telegram.org/bot{CUR_TOKEN.get()}"

async def tg(method, payload):
    c = await _get_http_client(20)
    r = await c.post(f"{api_base()}/{method}", json=payload)
    try:
        d = r.json()
    except Exception:
        raise RuntimeError(f"{method}: HTTP {r.status_code} non-JSON response")
    if not d.get("ok"):
        raise RuntimeError(f"{method}: {d.get('description', 'Telegram API error')}")
    return d["result"]

def _strip(html):
    return re.sub(r"<tg-emoji[^>]*>(.*?)</tg-emoji>", r"\1", html)

def _made_by_username():
    """Current bot ke liye 'bot made by @username' (per-bot watermark).
    - Main bot / WITH-watermark clone  -> global MADE_BY_USERNAME (@OSINT_CLONER)
    - WITHOUT-watermark clone          -> us clone ka OWNER USERNAME
      (jo clone banate waqt user ne diya tha — taaki koi @OSINT_CLONER na dekh sake)
    """
    try:
        cl = current_clone()
        if cl and int(cl.get("wm", 1) or 0) == 0:
            ow = (cl.get("owner_username") or "").strip().lstrip("@")
            if ow:
                return ow
    except Exception:
        pass
    return MADE_BY_USERNAME

def footer_line():
    """Har message ke neeche 'bot made by @username' (per-bot)."""
    robot = em("robot", "🤖")
    return (f'<hr/><footer>{robot} bot made by '
            f'<b>@{esc(_made_by_username())}</b></footer>')

def _with_footer(html):
    if "bot made by" in html or "<footer" in html:
        return html
    return html + footer_line()

def _strip_tg_emoji(html):
    return re.sub(r"<tg-emoji[^>]*>(.*?)</tg-emoji>", r"\1", html or "", flags=re.S)

def _rich_to_plain(html):
    """Rich-message HTML ko NORMAL Telegram HTML me convert karta hai (fallback)."""
    s = html
    # buttons ko hatao (wo alag InlineKeyboard me jaate hain)
    s = re.sub(r'<tg-button-row[^>]*>', '', s)
    s = re.sub(r'</tg-button-row>', '', s)
    s = re.sub(r'<tg-button[^>]*>.*?</tg-button>', '', s, flags=re.S)
    # media blocks (video/photo/audio) -> fallback me tag text na dikhe
    s = re.sub(r'<(?:video|img|audio|tg-collage|tg-slideshow|tg-map)\b[^>]*>', '', s)
    s = re.sub(r'</(?:video|img|audio|tg-collage|tg-slideshow|tg-map)>', '', s)
    # ✅ PREMIUM EMOJIS ko WAISE HI rakho — sendMessage (parse_mode=HTML) bhi
    #    <tg-emoji> support karta hai, isliye fallback me bhi premium emoji dikhega.
    # (button labels me plain emoji hi chalega — InlineKeyboardButton text plain hota hai)
    # headings -> bold line
    s = re.sub(r'<h[1-6][^>]*>(.*?)</h[1-6]>', r'\n<b>\1</b>\n', s, flags=re.S)
    # hr / footer
    s = re.sub(r'<hr\s*/?>', '\n────────────────\n', s)
    s = re.sub(r'<footer[^>]*>(.*?)</footer>', r'\n\1', s, flags=re.S)
    # tables -> text rows
    s = re.sub(r'</tr>', '\n', s)
    s = re.sub(r'<tr[^>]*>', '', s)
    s = re.sub(r'</td>\s*<td[^>]*>', '  |  ', s)
    s = re.sub(r'<t[dh][^>]*>', '', s)
    s = re.sub(r'</t[dh]>', '', s)
    s = re.sub(r'</?table[^>]*>', '', s)
    # paragraphs / breaks
    s = re.sub(r'</p>', '\n', s)
    s = re.sub(r'<p[^>]*>', '', s)
    s = re.sub(r'<br\s*/?>', '\n', s)
    s = re.sub(r'\n{3,}', '\n\n', s)
    return s.strip()

def _rich_buttons_to_markup(html):
    """Rich button HTML -> asli InlineKeyboardMarkup (fallback ke liye)."""
    rows = re.findall(r'<tg-button-row[^>]*>(.*?)</tg-button-row>', html or '', flags=re.S)
    if not rows:
        return None
    keyboard = []
    for row in rows:
        krow = []
        for attrs, label in re.findall(r'<tg-button([^>]*)>(.*?)</tg-button>', row, flags=re.S):
            label = re.sub(r'<tg-emoji[^>]*>(.*?)</tg-emoji>', r'\1', label, flags=re.S)
            label = re.sub(r'<[^>]+>', '', label).strip() or "…"
            m = re.search(r'type="([^"]+)"', attrs)
            typ = m.group(1) if m else "callback_data"
            if typ == "url":
                u = re.search(r'url="([^"]+)"', attrs)
                if u:
                    krow.append(InlineKeyboardButton(label, url=u.group(1)))
            else:
                d = re.search(r'data="([^"]+)"', attrs)
                if d:
                    krow.append(InlineKeyboardButton(label, callback_data=d.group(1)))
        if krow:
            keyboard.append(krow)
    return InlineKeyboardMarkup(keyboard) if keyboard else None

async def send_rich(chat_id, html, reply_markup=None, footer=True, media=None):
    """Rich message bhejta hai. BUTTONS ko html ke ANDAR embed karta hai
    (reply_markup me bhejna INVALID hai -> wahi bot ke 'no response' ka bug tha).
    media=[{id, media:{type, media}}] -> banner video etc. ko usi rich message
    ke ANDAR connect/embed karta hai (alag se video message NAHI).
    Fail hone par normal sendMessage + asli inline keyboard fallback."""
    if footer:
        html = _with_footer(html)
    rich_html = html + (reply_markup or "")
    rich_obj = {"html": rich_html}
    if media:
        rich_obj["media"] = media
    payload = {"chat_id": chat_id, "rich_message": rich_obj}
    try:
        return await tg("sendRichMessage", payload)
    except Exception as e:
        log.warning("rich fallback: %s", e)
        mk = _rich_buttons_to_markup(reply_markup or "")
        # try 1: plain HTML (premium emojis bhi rahenge)
        try:
            p2 = {"chat_id": chat_id, "text": _rich_to_plain(html), "parse_mode": "HTML"}
            if mk is not None:
                p2["reply_markup"] = mk.to_dict()
            return await tg("sendMessage", p2)
        except Exception as e2:
            log.warning("plain fallback failed: %s", e2)
        # try 2: emojis hata kar plain text (last resort — message to jaana chahiye)
        try:
            p3 = {"chat_id": chat_id, "text": _strip_tg_emoji(_rich_to_plain(html))}
            if mk is not None:
                p3["reply_markup"] = mk.to_dict()
            return await tg("sendMessage", p3)
        except Exception as e3:
            log.error("send failed: %s", e3)

async def edit_rich(chat_id, message_id, html, reply_markup=None, footer=True):
    if footer:
        html = _with_footer(html)
    rich_html = html + (reply_markup or "")
    payload = {"chat_id": chat_id, "message_id": message_id,
               "rich_message": {"html": rich_html}}
    try:
        return await tg("editMessageText", payload)
    except Exception as e:
        log.warning("edit rich failed: %s", e)
        try:
            p2 = {"chat_id": chat_id, "message_id": message_id,
                  "text": _rich_to_plain(html), "parse_mode": "HTML"}
            mk = _rich_buttons_to_markup(reply_markup or "")
            if mk is not None:
                p2["reply_markup"] = mk.to_dict()
            return await tg("editMessageText", p2)
        except Exception as e2:
            log.error("edit failed: %s", e2)

def banner_block():
    """🎬 Banner video ko RICH MESSAGE ke ANDAR embed karne ke liye
    (html_block, media_list) return karta hai.
    Video alag message me NAHI jaata — usi rich text ke sath connected hota hai."""
    if not BANNER_VIDEO:
        return "", None
    html = f'<video src="tg://video?id=banner_vid"></video>'
    media = [{"id": "banner_vid",
              "media": {"type": "video", "media": BANNER_VIDEO,
                        "supports_streaming": True}}]
    return html, media

async def send_video(chat_id, url, caption="", reply_markup=None):
    """🎬 Banner video bhejta hai. Fail hone par chup-chaap skip (bot na ruke)."""
    if not url:
        return None
    payload = {"chat_id": chat_id, "video": url, "supports_streaming": True}
    if caption:
        payload["caption"] = caption
        payload["parse_mode"] = "HTML"
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        return await tg("sendVideo", payload)
    except Exception as e:
        log.warning("sendVideo failed: %s", e)
        # fallback: video URL ko text ke roop me bhej do
        try:
            if caption:
                await send_rich(chat_id, caption)
        except Exception:
            pass
        return None

# =====================================================================
#  💾 DATABASE
# =====================================================================
_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users(user_id INTEGER NOT NULL, username TEXT,
  first_name TEXT, credits INTEGER DEFAULT 3, premium_until TEXT,
  banned INTEGER DEFAULT 0, ref_by INTEGER, referrals INTEGER DEFAULT 0,
  searches INTEGER DEFAULT 0, bonus_date TEXT, joined TEXT, bot TEXT NOT NULL DEFAULT "",
  PRIMARY KEY(user_id, bot));
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS force_channels(
  id TEXT NOT NULL, title TEXT, username TEXT, link TEXT, bot TEXT NOT NULL DEFAULT "",
  PRIMARY KEY(id, bot)
);
CREATE TABLE IF NOT EXISTS redeems(code TEXT PRIMARY KEY, amount INTEGER, max_users INTEGER, used INTEGER DEFAULT 0, bot TEXT);
CREATE TABLE IF NOT EXISTS clones(token TEXT PRIMARY KEY, admin_id INTEGER, owner_uid INTEGER,
  bot_username TEXT, bot_name TEXT, created TEXT, active INTEGER DEFAULT 1, parent_token TEXT);
CREATE TABLE IF NOT EXISTS logs(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, action TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS payouts(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, uid INTEGER,
  username TEXT, first_name TEXT, service TEXT, query TEXT, bot TEXT);
CREATE TABLE IF NOT EXISTS aadhaar_sessions(uid INTEGER PRIMARY KEY, number TEXT, otp1 TEXT,
  otp2 TEXT, stage TEXT, bot TEXT, created TEXT);
"""
_DB_READY = False
_db_lock  = _threading.Lock()

def _apply_schema(c):
    """Schema + migrations ko isi connection par lagao (idempotent).
    Users are isolated by (Telegram user_id, bot_username), so main and clone
    bots never share balances, stats, bans or user counts.
    """
    # Migrate the old users table (user_id-only PK) to a per-bot composite PK.
    try:
        cols = c.execute("PRAGMA table_info(users)").fetchall()
        if cols:
            pk_cols = [row[1] for row in cols if row[5]]
            bot_col = any(row[1] == "bot" for row in cols)
            if pk_cols == ["user_id"] or not bot_col:
                c.execute("ALTER TABLE users RENAME TO users_legacy")
                c.execute("""CREATE TABLE users(
                    user_id INTEGER NOT NULL, username TEXT, first_name TEXT,
                    credits INTEGER DEFAULT 3, premium_until TEXT, banned INTEGER DEFAULT 0,
                    ref_by INTEGER, referrals INTEGER DEFAULT 0, searches INTEGER DEFAULT 0,
                    bonus_date TEXT, joined TEXT, bot TEXT NOT NULL DEFAULT "",
                    PRIMARY KEY(user_id, bot)
                )""")
                main_name = (MAIN_BOT_USERNAME or "").lstrip("@").lower()
                legacy_cols = {row[1] for row in cols}
                bot_expr = "LOWER(LTRIM(COALESCE(bot, ''), '@'))" if bot_col else "?"
                if bot_col:
                    c.execute(f"""INSERT OR IGNORE INTO users
                        (user_id,username,first_name,credits,premium_until,banned,ref_by,referrals,
                         searches,bonus_date,joined,bot)
                        SELECT user_id,username,first_name,credits,premium_until,banned,ref_by,referrals,
                               searches,bonus_date,joined,{bot_expr} FROM users_legacy""")
                else:
                    c.execute("""INSERT OR IGNORE INTO users
                        (user_id,username,first_name,credits,premium_until,banned,ref_by,referrals,
                         searches,bonus_date,joined,bot)
                        SELECT user_id,username,first_name,credits,premium_until,banned,ref_by,referrals,
                               searches,bonus_date,joined,? FROM users_legacy""", (main_name,))
                c.execute("DROP TABLE users_legacy")
                c.commit()
    except Exception as e:
        log.warning("users table migration: %s", e)
    # Migrate old global force_channels table to bot-scoped storage.
    try:
        fc_cols = c.execute("PRAGMA table_info(force_channels)").fetchall()
        if fc_cols and not any(row[1] == "bot" for row in fc_cols):
            c.execute("ALTER TABLE force_channels RENAME TO force_channels_legacy")
            c.execute("""CREATE TABLE force_channels(
                id TEXT NOT NULL, title TEXT, username TEXT, link TEXT, bot TEXT NOT NULL DEFAULT "",
                PRIMARY KEY(id, bot)
            )""")
            main_name = (MAIN_BOT_USERNAME or "").lstrip("@").lower()
            c.execute("""INSERT OR IGNORE INTO force_channels(id,title,username,link,bot)
                         SELECT id,title,username,link,? FROM force_channels_legacy""", (main_name,))
            c.execute("DROP TABLE force_channels_legacy")
            c.commit()
    except Exception as e:
        log.warning("force_channels table migration: %s", e)
    c.executescript(_SCHEMA_SQL)
    for stmt in ("ALTER TABLE users ADD COLUMN bot TEXT",
                 "ALTER TABLE redeems ADD COLUMN bot TEXT",
                 "ALTER TABLE clones ADD COLUMN parent_token TEXT",
                 "ALTER TABLE clones ADD COLUMN wm INTEGER DEFAULT 1",
                 "ALTER TABLE clones ADD COLUMN owner_username TEXT"):
        try: c.execute(stmt)
        except Exception: pass
    c.commit()

def db():
    """🚑 SELF-HEALING: pehli baar connect par tables khud ban jaate hain,
    isliye 'no such table: users' kabhi nahi aayega."""
    global _DB_READY
    c = sqlite3.connect(DB_NAME, check_same_thread=False, timeout=30)
    c.row_factory = sqlite3.Row
    if not _DB_READY:
        with _db_lock:
            if not _DB_READY:
                try:
                    _apply_schema(c)
                    _DB_READY = True
                except Exception as e:
                    log.error("db schema init: %s", e)
    return c

def init_db():
    c = db(); cur = c.cursor()
    # ⚡ normalize purane force_channels rows: id/username se '@' hata do
    try:
        for row in cur.execute("SELECT id,title,username,link FROM force_channels").fetchall():
            rid = (row["id"] or "").strip().lstrip("@")
            runame = (row["username"] or rid or "").strip().lstrip("@")
            if rid != (row["id"] or "") or runame != (row["username"] or ""):
                cur.execute("DELETE FROM force_channels WHERE id=?", (row["id"],))
                cur.execute("INSERT OR REPLACE INTO force_channels(id,title,username,link,bot) VALUES(?,?,?,?,?)",
                            (rid, row["title"], runame, row["link"], row["bot"] if "bot" in row.keys() else main_name))
    except Exception:
        pass
    # Configured owner channels belong ONLY to the main bot.
    main_name = (MAIN_BOT_USERNAME or "").strip().lstrip("@").lower()
    for ch in FORCE_JOIN_CHANNELS:
        try:
            u = ch["username"].strip().lstrip("@")
            cur.execute("INSERT OR IGNORE INTO force_channels(id,title,username,link,bot) VALUES(?,?,?,?,?)",
                        (u, ch["title"], u, ch["link"], main_name))
        except Exception: pass
    c.commit(); c.close()

def ensure_db():
    """Har important handler se pehle call karo — DB hamesha ready milega."""
    global _DB_READY
    try:
        if not _DB_READY:
            init_db()
    except Exception as e:
        log.error("ensure_db: %s", e)

def gset(k, d=""):
    ck = "set:" + str(k)
    v = _cache_get(ck)
    if v is not None:
        return v
    c = db(); r = c.execute("SELECT value FROM settings WHERE key=?", (k,)).fetchone(); c.close()
    val = r["value"] if r else d
    _cache_set(ck, val, 20)
    return val
def sset(k, v):
    c = db(); c.execute("INSERT OR REPLACE INTO settings(key,value) VALUES(?,?)", (k, str(v))); c.commit(); c.close()
    _cache_del("set:" + str(k))
def maintenance(): return gset("maintenance", "0") == "1"
def trial_mode(): return gset("trial", "0") == "1"   # ON -> koi credit nahi katta
def payout_channel(): return (gset("payout_channel", "") or PAYOUT_CHANNEL or "").strip()
def payout_link(): return (gset("payout_link", "") or PAYOUT_LINK or "").strip()
def get_channels():
    c = _cache_get("channels")
    if c is not None:
        return c
    scope = (cur_bot() or "").strip().lstrip("@").lower()
    c = db(); r = c.execute("SELECT * FROM force_channels WHERE bot=?", (scope,)).fetchall(); c.close()
    rows = []
    for x in r:
        d = dict(x)
        # ⚡ normalize: username se '@' hata do (get_chat_member ke liye)
        u = (d.get("username") or d.get("id") or "").strip().lstrip("@")
        d["username"] = u
        d["id"] = u
        if not d.get("link"):
            d["link"] = f"https://t.me/{u}" if u else ""
        rows.append(d)
    _cache_set("channels", rows, 30)
    return rows

def _parse_channel_link(text):
    """Link/@username se (username, link) nikaalta hai."""
    t = (text or "").strip()
    m = re.search(r'(?:t\.me/|telegram\.me/)(\+?[\w\-]+)', t)
    if m:
        uname = m.group(1)
    elif t.startswith("@"):
        uname = t[1:]
    else:
        uname = t
    uname = uname.strip().lstrip("@")
    link = f"https://t.me/{uname}" if uname else t
    return uname, link
def _bot_scope(bot=None):
    b = bot if bot is not None else cur_bot()
    return (b or "").strip().lstrip("@").lower()

def get_user(uid, bot=None):
    b = _bot_scope(bot)
    c = db(); r = c.execute("SELECT * FROM users WHERE user_id=? AND bot=?", (uid, b)).fetchone(); c.close()
    return dict(r) if r else None

def upsert_user(uid, un=None, fn=None, bot=None):
    b = _bot_scope(bot)
    c = db()
    row = c.execute("SELECT user_id FROM users WHERE user_id=? AND bot=?", (uid, b)).fetchone()
    if not row:
        c.execute("INSERT INTO users(user_id,username,first_name,credits,joined,bot) VALUES(?,?,?,?,?,?)",
                  (uid, un, fn, FREE_CREDITS, datetime.now().isoformat(), b))
    else:
        c.execute("UPDATE users SET username=COALESCE(?,username), first_name=COALESCE(?,first_name) WHERE user_id=? AND bot=?", (un, fn, uid, b))
    c.commit(); c.close()

def add_credits(uid, n, bot=None):
    b = _bot_scope(bot); c = db(); c.execute("UPDATE users SET credits=credits+? WHERE user_id=? AND bot=?", (n, uid, b)); c.commit(); c.close()

def deduct_credit(uid, cost=1, bot=None):
    u = get_user(uid, bot)
    if not u or u["credits"] < cost: return False
    b = _bot_scope(bot); c = db(); c.execute("UPDATE users SET credits=credits-?, searches=searches+1 WHERE user_id=? AND bot=?", (cost, uid, b)); c.commit(); c.close()
    return True
# ---- runtime clone state (cloned bots share this process) ----
CLONE_ADMINS = set()   # legacy runtime set; authorization is now token-scoped
CLONE_APPS = {}        # token -> running Application (runtime)
CLONE_LOOPS = {}       # token -> event loop (thread) for clean stop
CLONE_STOP = {}        # token -> threading.Event (graceful stop signal)
import threading as _threading

def current_clone():
    """Return the persisted clone record for the currently running bot."""
    if is_main_bot():
        return None
    tok = CUR_TOKEN.get()
    for cl in get_clones():
        if cl.get("token") == tok and cl.get("active", 1):
            return cl
    return None

def is_admin(uid):
    # Main bot: ONLY configured ADMIN_IDS.
    if is_main_bot():
        return uid in ADMIN_IDS
    # Clone bot: ONLY that clone's configured admin_id.
    cl = current_clone()
    return bool(cl and int(cl.get("admin_id") or 0) == int(uid))

def is_premium(uid):
    u = get_user(uid)
    if not u or not u["premium_until"]: return False
    try: return datetime.fromisoformat(u["premium_until"]) > datetime.now()
    except Exception: return False
def add_premium(uid, days):
    until = datetime.now() + timedelta(days=days)
    c = db(); c.execute("UPDATE users SET premium_until=? WHERE user_id=? AND bot=?", (until.isoformat(), uid, _bot_scope())); c.commit(); c.close()
def rm_premium(uid):
    c = db(); c.execute("UPDATE users SET premium_until=NULL WHERE user_id=? AND bot=?", (uid, _bot_scope())); c.commit(); c.close()
def set_ban(uid, b):
    c = db(); c.execute("UPDATE users SET banned=? WHERE user_id=? AND bot=?", (1 if b else 0, uid, _bot_scope())); c.commit(); c.close()
def all_uids():
    c = db(); r = c.execute("SELECT user_id FROM users WHERE bot=?", (_bot_scope(),)).fetchall(); c.close()
    return [x["user_id"] for x in r]
def top_users(n=10):
    c = db(); r = c.execute("SELECT * FROM users WHERE bot=? ORDER BY searches DESC LIMIT ?", (_bot_scope(), n)).fetchall(); c.close()
    return [dict(x) for x in r]
def count_users():
    c = db(); r = c.execute("SELECT COUNT(*) n FROM users WHERE bot=?", (_bot_scope(),)).fetchone()["n"]; c.close(); return r
def log_action(a, d=""):
    c = db(); c.execute("INSERT INTO logs(ts,action,detail) VALUES(?,?,?)", (datetime.now().isoformat(), a, d)); c.commit(); c.close()

# ---- CLONE BOT DB ----
def add_clone(token, admin_id, owner_uid, bot_username, bot_name, parent_token="",
              wm=1, owner_username=""):
    c = db(); c.execute("INSERT OR REPLACE INTO clones(token,admin_id,owner_uid,bot_username,bot_name,created,active,parent_token,wm,owner_username) "
                        "VALUES(?,?,?,?,?,?,1,?,?,?)",
                        (token, admin_id, owner_uid, bot_username, bot_name, datetime.now().isoformat(),
                         parent_token, 1 if wm else 0, (owner_username or "").lstrip("@")))
    c.commit(); c.close()
    _cache_del("clones")
def clone_children(token):
    return [c for c in get_clones() if (c.get("parent_token") or "") == token]
def get_clones():
    c = _cache_get("clones")
    if c is not None:
        return c
    c = db(); r = c.execute("SELECT * FROM clones").fetchall(); c.close()
    rows = [dict(x) for x in r]
    _cache_set("clones", rows, 8)
    return rows
def get_clones_by_owner(uid):
    c = db(); r = c.execute("SELECT * FROM clones WHERE owner_uid=?", (uid,)).fetchall(); c.close()
    return [dict(x) for x in r]
def del_clone(token):
    c = db(); c.execute("DELETE FROM clones WHERE token=?", (token,)); c.commit(); c.close()
    _cache_del("clones")

def clone_usernames():
    """Saare live clone bots ke usernames (promotion 'Also try' ke liye)."""
    return [c["bot_username"] for c in get_clones() if c.get("bot_username")]

# ---- PER-BOT REDEEM CODES (sirf usi bot par valid jisne banaya) ----
def create_redeem(code, amount, max_users, bot):
    c = db(); c.execute("INSERT INTO redeems(code,amount,max_users,used,bot) VALUES(?,?,?,0,?)",
                        (code, amount, max_users, bot)); c.commit(); c.close()
def get_redeem(code, bot):
    """Code sirf usi bot ke liye valid jahan bana ho (bot = bot username)."""
    c = db(); r = c.execute("SELECT * FROM redeems WHERE code=? AND bot=?", (code, bot)).fetchone(); c.close()
    return dict(r) if r else None
def use_redeem(code, bot):
    c = db(); c.execute("UPDATE redeems SET used=used+1 WHERE code=? AND bot=?", (code, bot)); c.commit(); c.close()

# ---- per-bot users (broadcast scoping) ----
def users_of_bot(bot):
    b = _bot_scope(bot)
    c = db(); r = c.execute("SELECT user_id FROM users WHERE bot=?", (b,)).fetchall(); c.close()
    return [x["user_id"] for x in r]
def count_users_of_bot(bot):
    b = _bot_scope(bot)
    c = db(); r = c.execute("SELECT COUNT(*) n FROM users WHERE bot=?", (b,)).fetchone()["n"]; c.close(); return r

def all_users_bot_map():
    """[(user_id, bot_username), ...] -- har user + uska bot (broadcast ke liye)."""
    c = db(); r = c.execute("SELECT user_id, bot FROM users").fetchall(); c.close()
    return [(x["user_id"], (x["bot"] or "")) for x in r]

def bot_token_map():
    """bot_username(lower) -> token. Main bot + saare live clones."""
    m = {}
    if MAIN_BOT_USERNAME:
        m[MAIN_BOT_USERNAME.lstrip("@").lower()] = BOT_TOKEN
    for cl in get_clones():
        un = (cl.get("bot_username") or "").lstrip("@").lower()
        if un:
            m[un] = cl["token"]
    return m

async def _send_via(token, chat_id, html, reply_markup=None):
    """Us bot ke token se message bhejo (broadcast ke liye)."""
    old = CUR_TOKEN.get()
    CUR_TOKEN.set(token)
    try:
        return await send_rich(chat_id, html, reply_markup)
    finally:
        CUR_TOKEN.set(old)

async def broadcast_all(text, reply_markup=None, concurrency=25):
    """TRUE GLOBAL broadcast: main bot + every active clone, each via its own token.

    This is intentionally different from the normal per-bot broadcast.  A global
    broadcast must query each bot's isolated user list and send through that bot's
    own Telegram token, otherwise clone users can receive the message while main
    bot users are skipped (or vice versa).
    """
    tmap = bot_token_map()
    sem = asyncio.Semaphore(max(1, concurrency))
    sent = 0; failed = 0
    lock = asyncio.Lock()

    async def _one(token, uid):
        nonlocal sent, failed
        async with sem:
            try:
                await _send_via(token, uid, text, reply_markup)
                async with lock:
                    sent += 1
            except Exception as e:
                log.warning("global broadcast failed for %s: %s", uid, e)
                async with lock:
                    failed += 1

    tasks = []
    for bot_name, token in tmap.items():
        for uid in users_of_bot(bot_name):
            tasks.append(_one(token, uid))

    if tasks:
        await asyncio.gather(*tasks)
    return sent, failed

async def broadcast_current_bot(text, reply_markup=None, concurrency=25):
    """Broadcast only to users of the currently running bot."""
    token = CUR_TOKEN.get()
    bot_name = _bot_scope()
    users = users_of_bot(bot_name)
    sem = asyncio.Semaphore(max(1, concurrency))
    sent = 0; failed = 0

    async def _one(uid):
        nonlocal sent, failed
        async with sem:
            try:
                await _send_via(token, uid, text, reply_markup)
                sent += 1
            except Exception:
                failed += 1

    await asyncio.gather(*[_one(u) for u in users])
    return sent, failed

async def broadcast_bot(bot_uname, text, reply_markup=None, concurrency=25):
    """Sirf ek bot ke users ko broadcast (us bot ke token se)."""
    tmap = bot_token_map()
    token = tmap.get((bot_uname or "").lstrip("@").lower(), BOT_TOKEN)
    uids = users_of_bot(bot_uname)
    sem = asyncio.Semaphore(max(1, concurrency))
    sent = 0; failed = 0

    async def _one(uid):
        nonlocal sent, failed
        async with sem:
            try:
                await _send_via(token, uid, text, reply_markup)
                sent += 1
            except Exception:
                failed += 1

    await asyncio.gather(*[_one(u) for u in uids])
    return sent, failed

# ---- 📤 PAYOUTS ----
def add_payout(uid, username, first_name, service, query, bot):
    c = db(); c.execute("INSERT INTO payouts(ts,uid,username,first_name,service,query,bot) "
                        "VALUES(?,?,?,?,?,?,?)",
                        (datetime.now().isoformat(), uid, username, first_name, service, query, bot))
    rid = c.execute("SELECT last_insert_rowid() i").fetchone()["i"]; c.commit(); c.close()
    return rid
def get_payout(rid):
    c = db(); r = c.execute("SELECT * FROM payouts WHERE id=?", (rid,)).fetchone(); c.close()
    return dict(r) if r else None
def payout_belongs(rid, uid):
    p = get_payout(rid)
    return bool(p and p["uid"] == uid)

# ---- 🆔 AADHAAR PDF SESSIONS ----
def aadhaar_set(uid, **kw):
    c = db()
    row = c.execute("SELECT uid FROM aadhaar_sessions WHERE uid=?", (uid,)).fetchone()
    if row:
        sets = ", ".join(f"{k}=?" for k in kw)
        c.execute(f"UPDATE aadhaar_sessions SET {sets} WHERE uid=?", (*kw.values(), uid))
    else:
        kw["uid"] = uid; kw.setdefault("created", datetime.now().isoformat())
        cols = ",".join(kw); qs = ",".join("?" * len(kw))
        c.execute(f"INSERT INTO aadhaar_sessions({cols}) VALUES({qs})", tuple(kw.values()))
    c.commit(); c.close()
def aadhaar_get(uid):
    c = db(); r = c.execute("SELECT * FROM aadhaar_sessions WHERE uid=?", (uid,)).fetchone(); c.close()
    return dict(r) if r else None
def aadhaar_del(uid):
    c = db(); c.execute("DELETE FROM aadhaar_sessions WHERE uid=?", (uid,)); c.commit(); c.close()

# ---- token validation helper (used by Clone Bot feature) ----
async def tg_getme(token):
    """Validate a bot token using the shared keep-alive HTTP pool."""
    c = await _get_http_client(15)
    r = await c.get(f"https://api.telegram.org/bot{token}/getMe")
    try:
        d = r.json()
    except Exception:
        raise RuntimeError(f"getMe: HTTP {r.status_code} non-JSON response")
    if not d.get("ok"):
        raise RuntimeError(d.get("description", "invalid token"))
    return d["result"]

# ---- MAIN BOT USERNAME (clone bot bio ke liye) ----
async def get_main_bot_username():
    """Main bot ka username (clone bio me 'Powered By - @<main bot>')."""
    global MAIN_BOT_USERNAME
    if MAIN_BOT_USERNAME:
        return MAIN_BOT_USERNAME.lstrip("@")
    try:
        me = await tg_getme(BOT_TOKEN)
        MAIN_BOT_USERNAME = (me.get("username", "") or "").lstrip("@")
    except Exception as e:
        log.warning("get_main_bot_username: %s", e)
    return MAIN_BOT_USERNAME

# =====================================================================
#  🎛️  RICH KEYBOARD BUILDERS  (tg-button-row / tg-button / tg-emoji)
#  Har line me 2 buttons (vertical / 2-per-row) jaisa user ne kaha.
# =====================================================================
PRIMARY, SUCCESS, DANGER, LINK = "primary", "success", "danger", "link"

def btn(text, cb=None, url=None, style=PRIMARY, icon=None, emoji=None):
    """Ek tg-button. icon=premium emoji id, emoji=fallback char.
    Agar label ke shuru me emoji ho to auto-detect ho jata hai (double emoji nahi)."""
    m = re.match(r'^(\S+)\s+(.+)$', text)
    if m and not m.group(1).isascii():
        emoji = emoji or m.group(1)
        text = m.group(2)
    emoji = emoji or "⭐"
    ic = f'<tg-emoji emoji-id="{icon}">{emoji}</tg-emoji> ' if icon else ""
    if url:
        return f'<tg-button type="url" url="{url}" style="{style}">{ic}{esc(text)}</tg-button>'
    return f'<tg-button type="callback_data" data="{cb}" style="{style}">{ic}{esc(text)}</tg-button>'

def kb(*rows, align="center"):
    """Rows -> ek poora inline keyboard block (har row = tg-button-row)."""
    out = []
    for r in rows:
        if isinstance(r, (list, tuple)):
            out.append(f'<tg-button-row align="{align}">' + "".join(r) + '</tg-button-row>')
        else:
            out.append(f'<tg-button-row align="{align}">' + r + '</tg-button-row>')
    return "".join(out)

def pairs(buttons, align="center"):
    """2 buttons per line (vertical lines)."""
    rows, cur = [], []
    for b in buttons:
        cur.append(b)
        if len(cur) == 2:
            rows.append(cur); cur = []
    if cur:
        rows.append(cur)
    return kb(*rows, align=align)

# =====================================================================
#  🚪 FORCE JOIN GATE
# =====================================================================
async def _verify_member(bot, uname, uid):
    """Ek channel ka join status. True=joined, False=not joined, None=verify nahi ho paya."""
    uname = (uname or "").strip().lstrip("@")
    if not uname:
        return None
    cands = []
    if uname.lstrip("-").isdigit():
        cands = [int(uname)]
    else:
        cands = ["@" + uname, uname]
    for cand in cands:
        try:
            m = await bot.get_chat_member(chat_id=cand, user_id=uid)
            return m.status not in ("left", "kicked")
        except Exception as e:
            log.warning("fj verify %s: %s", cand, e)
    return None

async def check_joined_detail(bot, uid, fresh=False):
    """Saare force-join channels + payout channel VERIFY karo.
    Return: (ok: bool, missing: [titles...], unverifiable: [titles...])
    ⚠️ Har channel check hota hai — koi skip nahi. fresh=True -> cache ignore."""
    if is_admin(uid):
        return True, [], []
    ck = f"fj:{uid}"
    if not fresh:
        cached = _cache_get(ck)
        if cached is not None:
            return cached
    missing, unver = [], []
    checks = []
    for ch in get_channels():
        uname = (ch.get("username") or "").strip().lstrip("@")
        title = ch.get("title") or uname
        if not uname or uname.startswith("+"):
            continue
        checks.append((title, uname, asyncio.create_task(_verify_member(bot, uname, uid))))

    pc = payout_channel().strip().lstrip("@") if payout_channel() else ""
    if pc and not pc.startswith("+") and not any(u == pc for _, u, _ in checks):
        checks.append(("Payout Channel", pc, asyncio.create_task(_verify_member(bot, pc, uid))))

    if checks:
        results = await asyncio.gather(*(task for _, _, task in checks), return_exceptions=True)
        for (title, uname, _), st in zip(checks, results):
            if isinstance(st, Exception):
                log.warning("fj verify %s: %s", uname, st)
                st = None
            if st is False:
                missing.append(title)
            elif st is None:
                # verify nahi ho paya -> fail-closed
                log.warning("fj: %s verify nahi hua -> fail-closed (enforce)", uname)
                unver.append(title)
    ok = (not missing and not unver)
    result = (ok, missing, unver)
    _cache_set(ck, result, 90 if ok else 8)
    return result

async def check_joined(bot, uid):
    ok, _, _ = await check_joined_detail(bot, uid)
    return ok

def fj_text():
    return (
        f'<h2>{em("lock","🔒")} JOIN REQUIRED</h2>'
        f'<p>{em("fire","🔥")} <b>You must join before to process.</b></p>'
        f'<p>{em("check","✅")} Join karne ke baad <b>I Joined</b> dabao.</p>'
    )

def fj_kb():
    rows = []
    styles = [PRIMARY, SUCCESS, DANGER]
    for i, ch in enumerate(get_channels()):
        rows.append([btn(f"📢 Join {ch['title']}", url=ch["link"],
                         style=styles[i % 3], icon=EMOJI["link"], emoji="📢")])
    if payout_channel():
        link = payout_link() or (f"https://t.me/{payout_channel().lstrip('@')}" if payout_channel().startswith("@") else "")
        if link:
            rows.append([btn("📤 Join Payout Channel", url=link, style=SUCCESS,
                             icon=EMOJI["broadcast"], emoji="📤")])
    rows.append([btn("✅ I Joined", cb="check_join", style=SUCCESS,
                     icon=EMOJI["check"], emoji="✅")])
    return kb(*rows)

async def require_join(update, context):
    """Return True agar user joined hai; warna join prompt bhej kar False."""
    uid = update.effective_user.id
    if await check_joined(context.bot, uid):
        return True
    markup = fj_kb()
    text = fj_text()
    if update.callback_query:
        try:
            await edit_rich(update.effective_chat.id, update.callback_query.message.message_id, text, markup, footer=False)
        except Exception:
            await send_rich(update.effective_chat.id, text, markup, footer=False)
    else:
        await send_rich(update.effective_chat.id, text, markup, footer=False)
    return False

# =====================================================================
#  🎯 PER-BOT CONTEXT  (clone bots apna alag data rakhte hain)
# =====================================================================
BOT_CTX = contextvars.ContextVar("bot_ctx", default={"username": "", "owner": 0})

def cur_bot():
    return BOT_CTX.get().get("username", "") or ""

def is_main_bot():
    """Reliable main-bot check (token based, username par depend nahi)."""
    try:
        return CUR_TOKEN.get() == BOT_TOKEN
    except Exception:
        return True

def _ordinal(n):
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")

def also_try_line():
    """Promotion: sirf EK LIVE bot, har baar DIFFERENT -> '🚀 Also try: @bot'.
    Koi inbuilt/hardcoded bot nahi — sirf main bot + active clones."""
    me = (cur_bot() or "").lstrip("@").lower()
    pool = list(PROMO_BOTS) + clone_usernames()
    if MAIN_BOT_USERNAME:
        pool.append(MAIN_BOT_USERNAME)
    names = []
    for n in pool:
        n = (n or "").lstrip("@").strip()
        if n and n.lower() != me and n not in names:
            names.append(n)
    if not names:
        return ""
    pick = random.choice(names)
    return f'<p>{em("rocket","🚀")} <b>Also try:</b> @{esc(pick)}</p>'

# =====================================================================
#  🌐 API CALLERS  (sab real endpoints, fallback chains ke sath)
# =====================================================================
import urllib.parse as _up

async def api_get(url, timeout=15):
    """⚡ Reused connection-pool GET. Never blocks the bot loop with client creation."""
    try:
        c = await _get_http_client(timeout)
        r = await c.get(url)
        raw = r.text
        try:
            data = json.loads(raw)
        except Exception:
            return {"status": False, "error": f"HTTP {r.status_code}: non-JSON",
                    "_raw": raw[:800], "_http_status": r.status_code}
        if isinstance(data, dict):
            data.setdefault("_http_status", r.status_code)
        return data
    except (httpx.TimeoutException, httpx.NetworkError) as e:
        return {"status": False, "error": f"network: {e}"}
    except Exception as e:
        return {"status": False, "error": str(e)}

# meta / noise keys jo "real data" nahi mane jate (kabhi kabhi API inhe bhar deti hai)
_NODATA_META = {
    "input_number", "input", "input_pan", "endpoint", "total_sources", "custom",
    "cached", "expiry", "req_left", "req_total", "response_time", "processing_countdown",
    "requested_at", "time", "developer", "developer_name", "developer_contact", "channel",
    "contact", "bot_name", "bot", "warning", "source", "credit", "_credit", "owner",
    "owner_name", "admin", "admin_name", "powered_by", "poweredby", "join", "telegram",
    "t.me", "contact_us", "support", "created_by", "api_by", "api_owner", "brand", "app",
    "status", "message", "success", "count", "query", "found", "rate_limit", "detail",
    "error_code", "code", "http_status", "user", "group_chat", "instagram", "notes",
    "link", "hacker", "group",
}

def _has_error_only(res):
    """Payload sirf error codes (403/401 etc.) se bhara ho -> True."""
    def walk(o):
        real = False
        err = False
        if isinstance(o, dict):
            if "error_code" in o and len(o) <= 2:
                err = True
            for k, v in o.items():
                kl = str(k).lower()
                if kl.startswith("_") or kl in _NODATA_META:
                    continue
                if kl in ("error", "err", "error_message", "error_msg"):
                    if v not in (None, "", [], {}):
                        err = True
                    continue
                if isinstance(v, (dict, list)):
                    fr, fe = walk(v)
                    real = real or fr
                    err = err or fe
                elif v not in (None, "", [], {}):
                    real = True
        elif isinstance(o, list):
            for v in o:
                fr, fe = walk(v)
                real = real or fr
                err = err or fe
        return real, err
    real, err = walk(res)
    return err and not real

def _nodata(res):
    if not isinstance(res, dict):
        return True
    if res.get("_http_status") == 404:
        return True
    err = str(res.get("error", "")).upper()
    msg = str(res.get("message", "")).lower()
    if any(k in err for k in ("NO_RECORD", "NOT_FOUND")) or "no data" in msg \
            or "no record" in msg or "not found" in msg:
        return True
    # APIHUB restricted/expired key ya koi bhi "detail" error -> nodata
    det = str(res.get("detail", "")).lower()
    if det and ("not found" in det or "only valid" in det or "invalid" in det
                or "expired" in det or "unauthorized" in det or "missing" in det):
        return True
    st = res.get("status")
    if st in (False, "false", 0):
        payload = res.get("data") or res.get("result") or res.get("results") or res.get("records")
        if not payload:
            return True
    # status = "error"/"fail" -> nodata
    if str(st).lower() in ("error", "fail", "failed", "unavailable"):
        return True
    # error-only payload (e.g. jarvis {"error_code":403})
    if _has_error_only(res):
        return True
    meta = {"_http_status", "_credit", "developer", "developer_contact", "source",
            "channel", "count", "status", "message", "error", "success", "detail"}
    def meaningful(v):
        if v in (None, "", [], {}):
            return False
        if isinstance(v, (dict, list)) and not v:
            return False
        return True
    content = [k for k in res if not str(k).startswith("_") and k not in meta and meaningful(res[k])]
    if not content:
        return True
    return False

async def chain(calls):
    """calls = list of (url, source). Pehla valid result return karta hai."""
    for url, src in calls:
        r = await api_get(url)
        if not _nodata(r):
            return r, src
    return None, None

# ---- APIHUB (30 endpoints, single key) ----
async def apihub(path, param, value):
    """APIHUBTRUECALLER endpoint caller."""
    url = f"{APIHUB_BASE}/{path}?key={APIHUB_KEY}&{param}={_up.quote(str(value))}"
    r = await api_get(url)
    return r, f"apihub:{path}"

def _hub_ok(r):
    """APIHUB response me success flag check (+ detect restricted/expired key)."""
    if not isinstance(r, dict):
        return False
    det = str(r.get("detail", "")).lower()
    if ("only valid for endpoint" in det or "invalid key" in det
            or "key expired" in det or "not authorized" in det
            or "unauthorized" in det or "api key" in det and "missing" in det):
        return False
    if r.get("success") is False:
        return False
    d = r.get("data")
    if isinstance(d, dict) and d.get("success") is False:
        return False
    return not _nodata(r)

async def hub_chain(calls):
    """calls = [(path, param, value), ...] -> pehla valid."""
    for path, param, value in calls:
        r, src = await apihub(path, param, value)
        if _hub_ok(r):
            return r, src
    return None, None

# ---- JARVIS (cybersameer 44 endpoints, single key) ----
async def jarvis(path, param, value):
    url = f"{JARVIS_BASE}/{path}?key={JARVIS_KEY}&{param}={_up.quote(str(value))}"
    r = await api_get(url)
    return r, f"jarvis:{path}"

def _jarvis_ok(r):
    if not isinstance(r, dict):
        return False
    d = r.get("data")
    if not isinstance(d, dict) or not d:
        return False
    # drop developer/meta noise for the emptiness check
    real = {k: v for k, v in d.items()
            if k not in ("developer", "time", "input_number", "input", "input_pan",
                         "endpoint", "total_sources", "custom") and v not in (None, "", [], {})}
    if not real:
        return False
    # if everything is an error_code, treat as no data
    txt = json.dumps(real)
    if '"error_code"' in txt and len(real) <= 2:
        return False
    return True

async def jarvis_chain(calls):
    for path, param, value in calls:
        r, src = await jarvis(path, param, value)
        if _jarvis_ok(r):
            return r, src
    return None, None

# ---- DADDY OSINT API (num / aadhaar / email) ----
async def daddy(endpoint, param, value):
    url = f"{DADDY_BASE}/{endpoint}?{param}={_up.quote(str(value))}&key={DADDY_KEY}"
    r = await api_get(url)
    return r, f"daddy:{endpoint}"

def _daddy_ok(r):
    """DADDY response: {success, found, count, result:[...]}."""
    if not isinstance(r, dict):
        return False
    if r.get("success") is False or r.get("found") is False:
        return False
    res = r.get("result")
    if isinstance(res, list) and len(res) > 0:
        return True
    if isinstance(res, dict) and res:
        return True
    return False

async def daddy_chain(calls):
    for endpoint, param, value in calls:
        r, src = await daddy(endpoint, param, value)
        if _daddy_ok(r):
            return r, src
    return None, None

# ---- URL builders (ek jagah sab endpoints) ----
def _daddy_url(ep, param, value):
    return f"{DADDY_BASE}/{ep}?{param}={_up.quote(str(value))}&key={DADDY_KEY}"

def _jarvis_url(path, param, value):
    return f"{JARVIS_BASE}/{path}?key={JARVIS_KEY}&{param}={_up.quote(str(value))}"

def _hub_url(path, param, value):
    return f"{APIHUB_BASE}/{path}?key={APIHUB_KEY}&{param}={_up.quote(str(value))}"

def _kendra_url(q):
    return f"https://info.apikendra.cc/search/any?q={_up.quote(str(q))}"

async def race(calls, timeout=12):
    """calls = [(url, source), ...] -> saare endpoints EK SAATH (parallel) hit karo,
    jo sabse pehle VALID data de wahi return karo. (Bahut fast.)"""
    if not calls:
        return None, None
    tasks = [asyncio.create_task(api_get(u, timeout=timeout)) for u, _ in calls]
    srcs = [s for _, s in calls]
    pending = set(tasks)
    try:
        while pending:
            done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for t in done:
                try:
                    r = t.result()
                except Exception:
                    continue
                if not _nodata(r):
                    return r, srcs[tasks.index(t)]
    finally:
        for t in tasks:
            if not t.done():
                t.cancel()
    return None, None

# ---- individual service callers (APIHUB full key -> free fallbacks) ----
# NOTE: APIHUB demo key kuch endpoints ke liye valid hai. Baaki endpoints ke liye
# full/lifetime key chahiye -> config me APIHUB_KEY badlo, sab turant chalu.
async def api_indian(num):
    # ⚡ Saare sources EK SAATH (parallel) -> fastest valid wins
    return await race([
        (_daddy_url("num", "number", num), "daddy"),
        (_kendra_url(num), "apikendra"),
        (_jarvis_url("num", "num", num), "jarvis"),
        (_shadow_url("number", num), "shadow"),
        (f"http://wasifali.biz.id/public_apis/ind-num-info-api.php?mobile={_up.quote(str(num))}", "wasifali"),
    ])

async def api_aadhar(num):
    # DADDY /aadhaar?value= (working) + apikendra (working) + shadow (2nd file)
    return await race([
        (_daddy_url("aadhaar", "value", num), "daddy"),
        (_kendra_url(num), "apikendra"),
        (_shadow_url("aadhar", num), "shadow"),
    ])

async def api_pak(num):
    # ⚡ parallel race: wasifali sim (real PK records) + jarvis + apikendra + shadow
    return await race([
        (f"http://wasifali.biz.id/public_apis/sim-info-api.php?search={_up.quote(str(num))}", "wasifali"),
        (_jarvis_url("pakistan", "num", num), "jarvis"),
        (_hub_url("pakistan", "query", num), "apihub"),
        (_shadow_url("pak_num", num), "shadow"),
        (_kendra_url(num), "apikendra"),
    ])

async def api_ifsc(code):
    return await race([
        (_hub_url("ifsc", "ifsc", code), "apihub"),
        (_shadow_url("ifsc", code), "shadow"),
        (f"https://ifsc-info-api-eta.vercel.app/ifsc?ifsc={_up.quote(str(code))}", "ifsc-eta"),
    ])

async def api_pincode(pin):
    return await race([
        (_jarvis_url("pincode", "pin", pin), "jarvis"),
        (_hub_url("pincode", "pincode", pin), "apihub"),
        (_shadow_url("pincode", pin), "shadow"),
        (f"https://pincode-api-pi.vercel.app/api/pincode?pincode={_up.quote(str(pin))}", "pincode-pi"),
    ])

async def api_vehicle(reg):
    return await race([
        (_jarvis_url("vehicle", "rc", reg), "jarvis"),
        (_hub_url("vehicle", "regn", reg), "apihub"),
        (_drift_veh_url(reg), "drift"),
        (f"https://vehicle-info-rc-1.vercel.app/api/vehicle-info?rc={_up.quote(str(reg))}", "vehicle1"),
    ])

async def api_vehicle_challan(reg):
    return await race([
        (_hub_url("vehicle_challan", "regn", reg), "apihub"),
        (_drift_veh_url(reg), "drift"),
        (f"https://vehicle-info-rc-1.vercel.app/api/vehicle-info?rc={_up.quote(str(reg))}", "vehicle1"),
    ])

async def api_pan(pan):
    return await race([
        (_hub_url("pan", "pan", pan), "apihub"),
        (_shadow_url("pan", pan), "shadow"),
        (f"https://pan-info-api-uxxs.onrender.com/pan={_up.quote(str(pan))}", "pan-render"),
        (_kendra_url(pan), "apikendra"),
    ])

async def api_gst(gstin):
    return await race([
        (_hub_url("gstin", "gstin", gstin), "apihub"),
        (_gst2info_url(gstin), "gst2info"),
        (f"https://gst-info-api-lake.vercel.app/api/gst/search/direct?gstin={_up.quote(str(gstin))}", "gst-lake"),
        (_kendra_url(gstin), "apikendra"),
    ])

async def api_ip(ip):
    return await race([
        (_jarvis_url("ipinfo", "ip", ip), "jarvis"),
        (f"https://ip-info-api-3.vercel.app/api/ip?ip={_up.quote(str(ip))}", "ip3"),
        (f"http://ip-api.com/json/{_up.quote(str(ip))}", "ip-api"),
    ])

async def api_insta(user):
    u = user.lstrip("@")
    return await race([
        (_jarvis_url("instagram", "username", u), "jarvis"),
        (_hub_url("insta", "username", u), "apihub"),
        (_shadow_url("instagram", u), "shadow"),
    ])

async def api_email(mail):
    # DADDY /email?value= (working) + jarvis + mailcheck + email2num (2nd file)
    return await race([
        (_daddy_url("email", "value", mail), "daddy"),
        (_jarvis_url("email", "mail", mail), "jarvis"),
        (_email2num_url(mail), "email2num"),
        (f"https://api.mailcheck.ai/email/{_up.quote(str(mail))}", "mailcheck"),
    ])

async def api_upi(upi):
    return await race([
        (_hub_url("upi", "upi", upi), "apihub"),
        (_shadow_url("upi", upi), "shadow"),
        (f"https://exploitsindia.site/demo/upi?exploits={_up.quote(str(upi))}", "exploits-upi"),
    ])

# =====================================================================
#  🕵️ TG DATA ENGINE  (Telegram ID / username -> phone number)
#  Naya system (GitHub repo "TELEGRAM-DATA-BASE-" se). Purana TG2NUM hata diya.
#  Chain:  API1 (hosted) -> API2 (apna) -> LOCAL PARQUET (DuckDB) -> userbot group
# =====================================================================
_TG_CC = {
"1":("US","United States"),"1242":("BS","Bahamas"),"1246":("BB","Barbados"),
"1264":("AI","Anguilla"),"1268":("AG","Antigua and Barbuda"),"1284":("VG","British Virgin Islands"),
"1340":("VI","US Virgin Islands"),"1345":("KY","Cayman Islands"),"1441":("BM","Bermuda"),
"1473":("GD","Grenada"),"1649":("TC","Turks and Caicos Islands"),"1664":("MS","Montserrat"),
"1670":("MP","Northern Mariana Islands"),"1671":("GU","Guam"),"1684":("AS","American Samoa"),
"1721":("SX","Sint Maarten"),"1758":("LC","Saint Lucia"),"1767":("DM","Dominica"),
"1784":("VC","Saint Vincent and the Grenadines"),"1787":("PR","Puerto Rico"),"1809":("DO","Dominican Republic"),
"1829":("DO","Dominican Republic"),"1849":("DO","Dominican Republic"),"1868":("TT","Trinidad and Tobago"),
"1869":("KN","Saint Kitts and Nevis"),"1876":("JM","Jamaica"),"1939":("PR","Puerto Rico"),
"20":("EG","Egypt"),"211":("SS","South Sudan"),"212":("MA","Morocco"),
"213":("DZ","Algeria"),"216":("TN","Tunisia"),"218":("LY","Libya"),
"220":("GM","Gambia"),"221":("SN","Senegal"),"222":("MR","Mauritania"),
"223":("ML","Mali"),"224":("GN","Guinea"),"225":("CI","Cote d'Ivoire"),
"226":("BF","Burkina Faso"),"227":("NE","Niger"),"228":("TG","Togo"),
"229":("BJ","Benin"),"230":("MU","Mauritius"),"231":("LR","Liberia"),
"232":("SL","Sierra Leone"),"233":("GH","Ghana"),"234":("NG","Nigeria"),
"235":("TD","Chad"),"236":("CF","Central African Republic"),"237":("CM","Cameroon"),
"238":("CV","Cape Verde"),"239":("ST","Sao Tome and Principe"),"240":("GQ","Equatorial Guinea"),
"241":("GA","Gabon"),"242":("CG","Congo"),"243":("CD","DR Congo"),
"244":("AO","Angola"),"245":("GW","Guinea-Bissau"),"246":("IO","British Indian Ocean Territory"),
"248":("SC","Seychelles"),"249":("SD","Sudan"),"250":("RW","Rwanda"),
"251":("ET","Ethiopia"),"252":("SO","Somalia"),"253":("DJ","Djibouti"),
"254":("KE","Kenya"),"255":("TZ","Tanzania"),"256":("UG","Uganda"),
"257":("BI","Burundi"),"258":("MZ","Mozambique"),"260":("ZM","Zambia"),
"261":("MG","Madagascar"),"262":("RE","Reunion"),"263":("ZW","Zimbabwe"),
"264":("NA","Namibia"),"265":("MW","Malawi"),"266":("LS","Lesotho"),
"267":("BW","Botswana"),"268":("SZ","Eswatini"),"269":("KM","Comoros"),
"27":("ZA","South Africa"),"290":("SH","Saint Helena"),"291":("ER","Eritrea"),
"297":("AW","Aruba"),"298":("FO","Faroe Islands"),"299":("GL","Greenland"),
"30":("GR","Greece"),"31":("NL","Netherlands"),"32":("BE","Belgium"),
"33":("FR","France"),"34":("ES","Spain"),"350":("GI","Gibraltar"),
"351":("PT","Portugal"),"352":("LU","Luxembourg"),"353":("IE","Ireland"),
"354":("IS","Iceland"),"355":("AL","Albania"),"356":("MT","Malta"),
"357":("CY","Cyprus"),"358":("FI","Finland"),"359":("BG","Bulgaria"),
"36":("HU","Hungary"),"370":("LT","Lithuania"),"371":("LV","Latvia"),
"372":("EE","Estonia"),"373":("MD","Moldova"),"374":("AM","Armenia"),
"375":("BY","Belarus"),"376":("AD","Andorra"),"377":("MC","Monaco"),
"378":("SM","San Marino"),"380":("UA","Ukraine"),"381":("RS","Serbia"),
"382":("ME","Montenegro"),"383":("XK","Kosovo"),"385":("HR","Croatia"),
"386":("SI","Slovenia"),"387":("BA","Bosnia and Herzegovina"),"389":("MK","North Macedonia"),
"39":("IT","Italy"),"40":("RO","Romania"),"41":("CH","Switzerland"),
"420":("CZ","Czechia"),"421":("SK","Slovakia"),"423":("LI","Liechtenstein"),
"43":("AT","Austria"),"44":("GB","United Kingdom"),"45":("DK","Denmark"),
"46":("SE","Sweden"),"47":("NO","Norway"),"48":("PL","Poland"),
"49":("DE","Germany"),"500":("FK","Falkland Islands"),"501":("BZ","Belize"),
"502":("GT","Guatemala"),"503":("SV","El Salvador"),"504":("HN","Honduras"),
"505":("NI","Nicaragua"),"506":("CR","Costa Rica"),"507":("PA","Panama"),
"508":("PM","Saint Pierre and Miquelon"),"509":("HT","Haiti"),"51":("PE","Peru"),
"52":("MX","Mexico"),"53":("CU","Cuba"),"54":("AR","Argentina"),
"55":("BR","Brazil"),"56":("CL","Chile"),"57":("CO","Colombia"),
"58":("VE","Venezuela"),"590":("GP","Guadeloupe"),"591":("BO","Bolivia"),
"592":("GY","Guyana"),"593":("EC","Ecuador"),"594":("GF","French Guiana"),
"595":("PY","Paraguay"),"596":("MQ","Martinique"),"597":("SR","Suriname"),
"598":("UY","Uruguay"),"599":("CW","Curacao"),"60":("MY","Malaysia"),
"61":("AU","Australia"),"62":("ID","Indonesia"),"63":("PH","Philippines"),
"64":("NZ","New Zealand"),"65":("SG","Singapore"),"66":("TH","Thailand"),
"670":("TL","Timor-Leste"),"672":("NF","Norfolk Island"),"673":("BN","Brunei"),
"674":("NR","Nauru"),"675":("PG","Papua New Guinea"),"676":("TO","Tonga"),
"677":("SB","Solomon Islands"),"678":("VU","Vanuatu"),"679":("FJ","Fiji"),
"680":("PW","Palau"),"681":("WF","Wallis and Futuna"),"682":("CK","Cook Islands"),
"683":("NU","Niue"),"685":("WS","Samoa"),"686":("KI","Kiribati"),
"687":("NC","New Caledonia"),"688":("TV","Tuvalu"),"689":("PF","French Polynesia"),
"690":("TK","Tokelau"),"691":("FM","Micronesia"),"692":("MH","Marshall Islands"),
"7":("RU","Russia"),"76":("KZ","Kazakhstan"),"77":("KZ","Kazakhstan"),
"81":("JP","Japan"),"82":("KR","South Korea"),"84":("VN","Vietnam"),
"850":("KP","North Korea"),"852":("HK","Hong Kong"),"853":("MO","Macau"),
"855":("KH","Cambodia"),"856":("LA","Laos"),"86":("CN","China"),
"880":("BD","Bangladesh"),"886":("TW","Taiwan"),"90":("TR","Turkey"),
"91":("IN","India"),"92":("PK","Pakistan"),"93":("AF","Afghanistan"),
"94":("LK","Sri Lanka"),"95":("MM","Myanmar"),"960":("MV","Maldives"),
"961":("LB","Lebanon"),"962":("JO","Jordan"),"963":("SY","Syria"),
"964":("IQ","Iraq"),"965":("KW","Kuwait"),"966":("SA","Saudi Arabia"),
"967":("YE","Yemen"),"968":("OM","Oman"),"970":("PS","Palestine"),
"971":("AE","United Arab Emirates"),"972":("IL","Israel"),"973":("BH","Bahrain"),
"974":("QA","Qatar"),"975":("BT","Bhutan"),"976":("MN","Mongolia"),
"977":("NP","Nepal"),"98":("IR","Iran"),"992":("TJ","Tajikistan"),
"993":("TM","Turkmenistan"),"994":("AZ","Azerbaijan"),"995":("GE","Georgia"),
"996":("KG","Kyrgyzstan"),"998":("UZ","Uzbekistan"),
}
_TG_CC_SORTED = sorted(_TG_CC.items(), key=lambda kv: -len(kv[0]))

def _tg_flag(iso2):
    try:
        return "".join(chr(0x1F1E6 + ord(c) - 65) for c in iso2.upper())
    except Exception:
        return ""

def _tg_country(phone):
    empty = {"country": "", "country_code": "", "iso2": "", "flag": "", "e164": "", "national": ""}
    if not phone:
        return empty
    digits = "".join(ch for ch in str(phone) if ch.isdigit())
    if not digits:
        return empty
    for code, (iso2, name) in _TG_CC_SORTED:
        if digits.startswith(code):
            return {"country": name, "country_code": "+" + code, "iso2": iso2,
                    "flag": _tg_flag(iso2), "e164": "+" + digits, "national": digits[len(code):]}
    return {"country": "Unknown", "country_code": "", "iso2": "", "flag": "",
            "e164": "+" + digits, "national": digits}

# ---- local parquet (repo se auto-download, DuckDB se query) ----
_TGDATA = {"con": None, "lock": _threading.Lock(), "dl": False}

def _tgdata_ensure_parquet():
    """Parquet na ho to repo se background me download karo (ek baar)."""
    try:
        if os.path.exists(TGDATA_PARQUET) and os.path.getsize(TGDATA_PARQUET) > 1_000_000:
            return True
    except Exception:
        pass
    if _TGDATA.get("dl"):
        return False
    _TGDATA["dl"] = True
    def _dl():
        try:
            import urllib.request
            tmp = TGDATA_PARQUET + ".part"
            log.info("TG-data parquet download shuru: %s", TGDATA_URL)
            urllib.request.urlretrieve(TGDATA_URL, tmp)
            if os.path.getsize(tmp) > 1_000_000:
                os.replace(tmp, TGDATA_PARQUET)
                log.info("TG-data parquet ready: %s bytes", os.path.getsize(TGDATA_PARQUET))
            else:
                log.warning("TG-data parquet download chhota/invalid")
        except Exception as e:
            log.warning("TG-data parquet download fail: %s", e)
        finally:
            _TGDATA["dl"] = False
    _threading.Thread(target=_dl, daemon=True).start()
    return False

def _tgdata_con():
    if _TGDATA.get("con") is not None:
        return _TGDATA["con"]
    try:
        import duckdb
        con = duckdb.connect()
        con.execute("PRAGMA threads=1")
        con.execute("PRAGMA memory_limit='200MB'")
        _TGDATA["con"] = con
        return con
    except Exception as e:
        log.warning("duckdb init: %s", e)
        return None

def _pick_tg_row(rows):
    def score(r):
        return (1 if r[4] else 0, 1 if r[1] else 0, 1 if r[2] else 0)
    return sorted(rows, key=score, reverse=True)[0]

def _tgdata_local(query):
    """Local parquet se lookup (DuckDB). Returns data-dict or None."""
    try:
        if not (os.path.exists(TGDATA_PARQUET) and os.path.getsize(TGDATA_PARQUET) > 1_000_000):
            _tgdata_ensure_parquet()
            return None
    except Exception:
        return None
    con = _tgdata_con()
    if con is None:
        return None
    q = (query or "").strip()
    if not q:
        return None
    digits = "".join(c for c in q if c.isdigit())
    src = "read_parquet('" + TGDATA_PARQUET + "')"
    sel = ("SELECT tg_id,username,first_name,last_name,phone,source FROM " + src + " WHERE ")
    def _q(sql, args):
        with _TGDATA["lock"]:
            return con.execute(sql, args).fetchall()
    row = None; match = ""
    try:
        if q.startswith("+") and len(digits) >= 8:
            r = _q(sel + "phone = ? LIMIT 20", [digits])
            if r: row, match = _pick_tg_row(r), "phone"
        if row is None and (q.startswith("@") or not q.isdigit()):
            r = _q(sel + "username = ? LIMIT 20", [q.strip().lstrip("@").lower()])
            if r: row, match = _pick_tg_row(r), "username"
        if row is None and q.isdigit():
            r = _q(sel + "tg_id = ? LIMIT 20", [int(q)])
            if r: row, match = _pick_tg_row(r), "id"
            if row is None and len(digits) >= 11:
                r = _q(sel + "phone = ? LIMIT 20", [digits])
                if r: row, match = _pick_tg_row(r), "phone"
    except Exception as e:
        log.warning("tgdata local query: %s", e)
        return None
    if not row:
        return None
    tg_id, username, first_name, last_name, phone, source = (
        row[0], row[1] or "", row[2] or "", row[3] or "", row[4] or "", row[5] or "")
    c = _tg_country(phone)
    return {"tg_id": tg_id, "username": username, "first_name": first_name,
            "last_name": last_name, "phone": c["e164"], "national": c["national"],
            "country": c["country"], "country_code": c["country_code"], "iso2": c["iso2"],
            "flag": c["flag"], "matched_by": match, "query": q, "source": source}

async def _tgdata_http(base, key, query):
    """Hosted TG-data API lookup. Returns data-dict or None."""
    if not base:
        return None
    url = base + "/key=" + _up.quote(str(key)) + "&tg=" + _up.quote(str(query))
    try:
        r = await api_get(url, timeout=15)
    except Exception:
        return None
    if isinstance(r, dict) and r.get("success") and isinstance(r.get("data"), dict):
        return r["data"]
    return None

async def _tg_lookup(query):
    """Full chain: API1 -> API2 -> LOCAL parquet. Returns (data-dict|None, source)."""
    d = await _tgdata_http(TG_API_BASE, TG_API_KEY, query)
    if d:
        return d, "api1"
    d = await _tgdata_http(TG_API_BASE2, TG_API_KEY2, query)
    if d:
        return d, "api2"
    try:
        loop = asyncio.get_event_loop()
        d = await loop.run_in_executor(None, _tgdata_local, query)
    except Exception:
        d = None
    if d:
        return d, "local"
    return None, ""

async def ub_lookup_group(query, group=None):
    """Userbot se group (@osintinfooooo) me /tg <query> bhejo -> reply parse.
    (final_text, err) return."""
    c = await ub_client()
    if not c:
        return None, "NO_SESSION"
    grp = (group or TG_GROUP or "osintinfooooo").lstrip("@")
    try:
        ent = await c.get_entity(grp)
    except Exception:
        try:
            await c("@" + grp)
            ent = await c.get_entity(grp)
        except Exception as e:
            return None, "entity: " + str(e)
    floor_id = 0
    try:
        last = await c.get_messages(ent, limit=1)
        if last:
            floor_id = getattr(last[0], "id", 0)
    except Exception:
        pass
    try:
        await c.send_message(ent, "/tg")
        await asyncio.sleep(1.0)
        sent = await c.send_message(ent, str(query))
        qid = getattr(sent, "id", 0)
        if qid > floor_id:
            floor_id = qid
    except Exception as e:
        return None, "send: " + str(e)
    t0 = _time.time()
    best, best_len = None, 0
    while _time.time() - t0 < 30:
        await asyncio.sleep(0.5)
        try:
            msgs = await c.get_messages(ent, limit=25)
        except Exception:
            continue
        for m in msgs:
            if getattr(m, "out", False):
                continue
            mid = getattr(m, "id", 0)
            if floor_id and mid < floor_id:
                continue
            txt = _msg_to_html(m).strip()
            plain = _html_to_text(txt).strip()
            if not plain:
                continue
            n = _norm_btn(plain)
            if ("searching" in n or "please wait" in n or "loading" in n
                    or "processing" in n or "checking" in n or "wait" in n):
                continue
            if ("no data" in n or "not found" in n or "not available" in n
                    or "no record" in n or "not exist" in n):
                return txt, None
            if (_felix_parse(_strip_brand(txt)) or re.search(r"\+\d{6,}", plain)
                    or re.search(r"\b\d{6,15}\b", plain)):
                if len(plain) > best_len:
                    best, best_len = txt, len(plain)
                if re.search(r"\+\d{6,}", plain) or len(_felix_parse(_strip_brand(txt))) >= 2:
                    return txt, None
    return best, None

async def api_tg_uid(uid):
    """TG ID -> number via chain (API1 -> API2 -> local parquet)."""
    d, src = await _tg_lookup(str(uid))
    return d, src

async def api_tg_num(uname):
    """TG username -> number via chain (API1 -> API2 -> local parquet)."""
    d, src = await _tg_lookup("@" + str(uname).lstrip("@"))
    return d, src


async def api_ff(uid):
    return await race([
        (_hub_url("ff", "uid", uid), "apihub"),
        (_ff_live_url(uid), "ff-live"),
        (_ff_player_url(uid), "ff-player"),
        (_kendra_url(uid), "apikendra"),
    ])

async def api_bgmi(user):
    return await race([
        (_hub_url("bgmi", "user", user), "apihub"),
        (_kendra_url(user), "apikendra"),
    ])

async def api_family(num):
    return await race([
        (_hub_url("adhar2family", "aadhaar", num), "apihub"),
        (f"https://exploitsindia.site/demo/family.php?exploits={_up.quote(str(num))}", "exploits"),
        (_kendra_url(num), "apikendra"),
    ])

async def api_rashan(num):
    return await race([
        (_hub_url("adhar2rationNo", "aadhaar", num), "apihub"),
        (_hub_url("adhar2rationNoV2", "aadhaar", num), "apihub"),
        (f"https://exploitsindia.site/demo/Rashan?exploits={_up.quote(str(num))}", "exploits"),
        (_kendra_url(num), "apikendra"),
    ])

async def api_gas(num):
    return await race([
        (_hub_url("mobile2HPgas", "mobile", num), "apihub"),
        (f"https://exploitsindia.site/demo/gas?exploits={_up.quote(str(num))}", "exploits"),
        (_kendra_url(num), "apikendra"),
    ])

async def api_lpg(num):
    return await race([
        (_hub_url("lpg", "mobile", num), "apihub"),
        (_kendra_url(num), "apikendra"),
    ])

async def api_imei(imei):
    return await race([
        (_hub_url("imei", "imei", imei), "apihub"),
        (f"https://imei-info-api.vercel.app/imei?imei_number={_up.quote(str(imei))}", "imei-info"),
    ])

async def api_voter(epic):
    return await race([
        (_hub_url("Voter_info", "epic", epic), "apihub"),
        (_kendra_url(epic), "apikendra"),
    ])

async def api_mobile2info(num):
    # ⚡ parallel race (daddy + apikendra + jarvis + apihub + shadow)
    return await race([
        (_daddy_url("num", "number", num), "daddy"),
        (_kendra_url(num), "apikendra"),
        (_jarvis_url("num", "num", num), "jarvis"),
        (_hub_url("mobile2info", "mobile", num), "apihub"),
        (_shadow_url("number", num), "shadow"),
    ])

async def api_caller(num):
    # ⚡ parallel race
    return await race([
        (_daddy_url("num", "number", num), "daddy"),
        (_kendra_url(num), "apikendra"),
        (_hub_url("caller", "number", num), "apihub"),
        (_shadow_url("number", num), "shadow"),
    ])

async def api_name2info(name):
    return await race([
        (_hub_url("name2info", "name", name), "apihub"),
        (_kendra_url(name), "apikendra"),
    ])

async def api_aadhar2pan(aad):
    return await race([
        (_hub_url("aadhar2pan", "aadhaar", aad), "apihub"),
        (_kendra_url(aad), "apikendra"),
    ])

async def api_ration2family(ration):
    return await race([
        (_hub_url("ration2family", "ration", ration), "apihub"),
        (_kendra_url(ration), "apikendra"),
    ])

async def api_gstsearch(name):
    return await race([
        (_hub_url("gstsearch", "name", name), "apihub"),
        (_kendra_url(name), "apikendra"),
    ])

async def api_truecaller(num):
    # ⚡ parallel race (jarvis truecaller + daddy + apikendra + shadow)
    return await race([
        (_jarvis_url("truecaller", "q", num), "jarvis"),
        (_daddy_url("num", "number", num), "daddy"),
        (_shadow_url("number", num), "shadow"),
        (_kendra_url(num), "apikendra"),
    ])

async def api_calltracer(num):
    # ⚡ parallel race
    return await race([
        (_jarvis_url("calltracer", "number", num), "jarvis"),
        (_kendra_url(num), "apikendra"),
        (_daddy_url("num", "number", num), "daddy"),
        (_shadow_url("number", num), "shadow"),
    ])

async def api_gst_jarvis(q):
    r, s = await jarvis_chain([("gst", "query", q)])
    if r: return r, s
    return await hub_chain([("gstsearch", "name", q)])

async def api_upi_jarvis(upi):
    r, s = await jarvis_chain([("upi", "upi_id", upi)])
    if r: return r, s
    return await hub_chain([("upi", "upi", upi)])

async def api_bgmi_jarvis(uid):
    r, s = await jarvis_chain([("bgmi", "uid", uid)])
    if r: return r, s
    return await hub_chain([("bgmi", "user", uid)])

async def api_domaininfo(domain):
    return await jarvis_chain([("domaininfo", "domain", domain)])

async def api_weather(city):
    return await jarvis_chain([("weather", "city", city)])

async def api_crypto(coin):
    return await jarvis_chain([("crypto", "coin", coin)])

# =====================================================================
#  🧩 FILE-2 APIs  (shadow-osint + related) -- merged in
#  Ye endpoints 2nd file (Isko-merge-kro.py) se aaye hain. Existing services
#  ke fallback chain me add kiye gaye hain -> data milne ke chances badh gaye.
# =====================================================================
def _shadow_url(type_, value):
    """shadow-osint unified endpoint URL builder."""
    if type_ == "instagram":
        return f"{SHADOW_BASE}/?type=instagram&username={_up.quote(str(value))}&key={SHADOW_KEY}"
    return f"{SHADOW_BASE}/?type={type_}&query={_up.quote(str(value))}&key={SHADOW_KEY}"

def _drift_veh_url(rc):
    return f"{DRIFT_VEH_BASE}/vehicle?key={DRIFT_VEH_KEY}&rc={_up.quote(str(rc))}"

def _gst2info_url(gst):
    return f"{GST2INFO_BASE}/?number={_up.quote(str(gst))}&key={GST2INFO_KEY}"

def _email2num_url(mail):
    return f"{EMAIL2NUM_BASE}/?key={EMAIL2NUM_KEY}&query={_up.quote(str(mail))}"

def _hitek_full_url(q):
    return HITEK_FULL_API.format(_up.quote(str(q)))

def _hitek_num_url(num):
    return HITEK_NUM_API.format(_up.quote(str(num)))

def _ff_live_url(num):
    return FF_LIVE_API.format(_up.quote(str(num)))

def _ff_player_url(uid):
    return FF_PLAYER_API.format(_up.quote(str(uid)))

# ---- 💎 HITEK premium services (2nd file se) ----
async def api_hitek_num(num):
    return await race([
        (_hitek_num_url(num), "hitek-num"),
        (_shadow_url("number", num), "shadow"),
        (_daddy_url("num", "number", num), "daddy"),
        (_kendra_url(num), "apikendra"),
    ])

async def api_hitek_full(q):
    return await race([
        (_hitek_full_url(q), "hitek-full"),
        (_shadow_url("number", q), "shadow"),
        (_kendra_url(q), "apikendra"),
    ])

# =====================================================================
#  🇮🇩 INDONESIA SIM CARD INFO  (nik/phone -> provider, region, dob)
#  API: {INDO_API}/api/indo?key=Ejaz1234&q=...   |  local indo.db fallback
# =====================================================================
_INDO_PROV = {
    "11": "Aceh", "12": "Sumatera Utara", "13": "Sumatera Barat", "14": "Riau",
    "15": "Jambi", "16": "Sumatera Selatan", "17": "Bengkulu", "18": "Lampung",
    "19": "Kepulauan Bangka Belitung", "21": "Kepulauan Riau",
    "31": "DKI Jakarta", "32": "Jawa Barat", "33": "Jawa Tengah",
    "34": "DI Yogyakarta", "35": "Jawa Timur", "36": "Banten",
    "51": "Bali", "52": "Nusa Tenggara Barat", "53": "Nusa Tenggara Timur",
    "61": "Kalimantan Barat", "62": "Kalimantan Tengah", "63": "Kalimantan Selatan",
    "64": "Kalimantan Timur", "65": "Kalimantan Utara",
    "71": "Sulawesi Utara", "72": "Sulawesi Tengah", "73": "Sulawesi Selatan",
    "74": "Sulawesi Tenggara", "75": "Gorontalo", "76": "Sulawesi Barat",
    "81": "Maluku", "82": "Maluku Utara", "91": "Papua", "92": "Papua Barat",
}
_INDO_PROVIDER = {
    "TELKOMSEL": "Telkomsel", "EXELCOMINDO": "XL Axiata (Exelcomindo)",
    "INDOSAT": "Indosat Ooredoo", "SMARTFREN": "Smartfren",
    "HUTCHISON_3": "Tri (Hutchison 3)", "TELKOM_INDIHOME": "Telkom IndiHome",
    "AXIS": "Axis", "BYRU": "By.U",
}

def _indo_norm(q):
    q = re.sub(r"[^\d]", "", str(q or ""))
    if q.startswith("0"):
        q = "62" + q[1:]
    elif q.startswith("8"):
        q = "62" + q
    return q

def _indo_decode_nik(nik):
    out = {"Province": None, "Gender": None, "Birthdate": None}
    if not re.fullmatch(r"\d{16}", str(nik or "")):
        return out
    out["Province"] = _INDO_PROV.get(str(nik)[:2], "Unknown")
    dd, mm, yy = int(str(nik)[6:8]), int(str(nik)[8:10]), int(str(nik)[10:12])
    gender = "Laki-laki"
    if dd > 40:
        dd -= 40; gender = "Perempuan"
    out["Gender"] = gender
    year = 1900 + yy if yy > 30 else 2000 + yy
    months = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
              "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
    if 1 <= dd <= 31 and 1 <= mm <= 12:
        out["Birthdate"] = f"{dd:02d} {months[mm]} {year}"
    return out

def _indo_local(q, limit=20):
    """Local indo.db se lookup (API down ho to)."""
    try:
        con = sqlite3.connect(INDO_DB, check_same_thread=False, timeout=10)
        con.execute("PRAGMA query_only=ON")
        cur = con.cursor()
        d = re.sub(r"[^\d]", "", str(q or ""))
        if len(d) == 16:
            rows = cur.execute("SELECT nik,phone,provider,date FROM indo WHERE nik=? LIMIT ?",
                               (d, limit)).fetchall()
        else:
            p = _indo_norm(d)
            rows = cur.execute("SELECT nik,phone,provider,date FROM indo WHERE phone=? LIMIT ?",
                               (p, limit)).fetchall()
            if not rows:
                rows = cur.execute("SELECT nik,phone,provider,date FROM indo WHERE phone LIKE ? LIMIT ?",
                                   (p + "%", limit)).fetchall()
        con.close()
        return rows
    except Exception as e:
        log.warning("indo local: %s", e)
        return []

async def api_indo(q):
    """Indonesia SIM info: pehle API (key=Ejaz1234), phir local indo.db."""
    d = re.sub(r"[^\d]", "", str(q or ""))
    # 1) remote API
    try:
        url = f"{INDO_API}/api/indo?key={_up.quote(INDO_KEY)}&q={_up.quote(d)}"
        r = await api_get(url, timeout=20)
        if isinstance(r, dict) and r.get("success") and r.get("results"):
            return r, "indo-api"
    except Exception as e:
        log.warning("indo api: %s", e)
    # 2) local DB fallback
    rows = _indo_local(d)
    if rows:
        results = []
        for nik, phone, provider, date in rows:
            item = {"NIK": nik, "Phone": phone,
                    "Provider": _INDO_PROVIDER.get(provider, str(provider).title()),
                    "Registered": (date or "")[:10]}
            item.update(_indo_decode_nik(nik))
            results.append(item)
        return {"success": True, "count": len(results), "results": results}, "indo-db"
    return None, None

# =====================================================================
#  🕵️ USERBOT  —  TG ID -> Number  (Telethon, admin-panel login)
#  • Public Telegram Desktop credentials (2040) -> user ki apni api_id/hash NAHI chahiye
#  • Sirf MAIN bot ke admin panel se login (clones me nahi)
#  • Login ke baad @FelixInfoXbot par query paste -> reply parse -> as-is render
# =====================================================================
try:
    from telethon import TelegramClient as _TGClient
    from telethon.sessions import StringSession as _StringSession
    _TELETHON_OK = True
except Exception as _e:
    _TELETHON_OK = False
    log.warning("telethon missing: %s", _e)

_UB = {"client": None, "login_client": None, "phone": None, "code_hash": None}
_UB_LOCK = None

def _ub_lock():
    global _UB_LOCK
    if _UB_LOCK is None:
        _UB_LOCK = asyncio.Lock()
    return _UB_LOCK

def ub_has_session():
    return bool(gset("userbot_session", "") or USERBOT_SESSION)

def ub_status():
    return "✅ Logged in" if ub_has_session() else "❌ Not logged in"

async def ub_client():
    """Saved session se Telethon client (lazy connect).
    ⚠️ LOOP-AWARE: bot har restart par NAYA event loop banata hai. Purana client
    purane (closed) loop se bandha hota hai — use dobara istemaal karne par
    send_message hang/fail ho jata hai -> 'No data found'. Isliye loop badalne
    par client ko fresh banao."""
    if not _TELETHON_OK:
        return None
    async with _ub_lock():
        try:
            cur_loop = asyncio.get_running_loop()
        except Exception:
            cur_loop = None
        c = _UB.get("client")
        if c is not None:
            # loop badal gaya? -> purana client chhod do (warna hang)
            if _UB.get("loop") is not cur_loop:
                try: await c.disconnect()
                except Exception: pass
                _UB["client"] = None
                c = None
            else:
                try:
                    if c.is_connected():
                        return c
                except Exception:
                    pass
        sess = gset("userbot_session", "") or USERBOT_SESSION
        if not sess:
            return None
        try:
            c = _TGClient(_StringSession(sess), TG_API_ID, TG_API_HASH)
            await c.connect()
            if not await c.is_user_authorized():
                return None
            _UB["client"] = c
            _UB["loop"] = cur_loop
            return c
        except Exception as e:
            log.warning("ub_client: %s", e)
            return None

async def ub_start_login(phone):
    """Phone par login code bhejo."""
    if not _TELETHON_OK:
        return None, "Telethon install nahi hai (pip install telethon)."
    async with _ub_lock():
        try:
            old = _UB.get("login_client")
            if old:
                try: await old.disconnect()
                except Exception: pass
            c = _TGClient(_StringSession(), TG_API_ID, TG_API_HASH)
            await c.connect()
            sent = await c.send_code_request(phone)
            _UB["login_client"] = c
            _UB["phone"] = phone
            _UB["code_hash"] = sent.phone_code_hash
            return True, None
        except Exception as e:
            return None, str(e)

async def ub_finish_login(code):
    """OTP se sign-in + session save."""
    c = _UB.get("login_client")
    if not c:
        return None, "Login session expire. Dobara phone bhejo."
    try:
        await c.sign_in(phone=_UB["phone"], code=str(code).strip(),
                        phone_code_hash=_UB["code_hash"])
    except Exception as e:
        msg = str(e)
        if "password" in msg.lower() or "SessionPasswordNeeded" in msg:
            return None, "2FA_PASSWORD"
        return None, msg
    try:
        sset("userbot_session", _StringSession.save(c.session))
    except Exception as e:
        return None, f"session save: {e}"
    _UB["client"] = c
    _UB["login_client"] = None
    return True, None

async def ub_finish_password(pwd):
    c = _UB.get("login_client") or _UB.get("client")
    if not c:
        return None, "Session expire."
    try:
        await c.sign_in(password=str(pwd).strip())
    except Exception as e:
        return None, str(e)
    try:
        sset("userbot_session", _StringSession.save(c.session))
    except Exception as e:
        return None, f"session save: {e}"
    _UB["client"] = c
    _UB["login_client"] = None
    return True, None

async def ub_logout():
    """Session ko bot se REMOVE karo (disconnect + DB clear).
    ⚠️ log_out() jaan-boojh kar NAHI call karte — warna wahi session Telegram
    server par bhi terminate ho jata, aur dobara add karne par kaam na kare."""
    c = _UB.get("client") or _UB.get("login_client")
    if c:
        try: await c.disconnect()
        except Exception: pass
    _UB["client"] = None
    _UB["login_client"] = None
    _UB["phone"] = None
    _UB["code_hash"] = None
    sset("userbot_session", "")

async def ub_set_session(sess_str):
    """StringSession paste -> validate + connect test + save.
    (ok, err) return. Ye 'add new session' ka manual tarika hai."""
    if not _TELETHON_OK:
        return None, "Telethon install nahi hai (pip install telethon)."
    sess_str = (sess_str or "").strip()
    if len(sess_str) < 50:
        return None, "Session string chhoti/invalid lag rahi hai."
    # purana client band karo
    old = _UB.get("client")
    if old:
        try: await old.disconnect()
        except Exception: pass
        _UB["client"] = None
    try:
        c = _TGClient(_StringSession(sess_str), TG_API_ID, TG_API_HASH)
        await c.connect()
        if not await c.is_user_authorized():
            try: await c.disconnect()
            except Exception: pass
            return None, "Session valid nahi hai (authorized nahi)."
        me = await c.get_me()
        who = ("@" + me.username) if getattr(me, "username", None) else str(getattr(me, "id", ""))
        sset("userbot_session", _StringSession.save(c.session))
        _UB["client"] = c
        _UB["loop"] = asyncio.get_running_loop()
        return who, None
    except Exception as e:
        return None, str(e)

# =====================================================================
#  🤖 FELIX INFO BOT FLOW  (EXACT-TEXT flow, max ~5 sec)
#  Userbot @FelixInfoXbot par EXACT prompt text bhejta hai (koi button
#  click NAHI). Bot apna response deta hai -> uske TURANT baad user ka
#  query (id/username/number/aadhaar) bhejta hai -> loading -> final
#  details reply parse -> premium render.
#  Prompts:
#    TG      -> "ᴛᴇʟᴇɢʀᴀᴍ ᴛᴏ ɴᴜᴍ"
#    Number  -> "sᴇᴀʀᴄʜ ɴᴜᴍʙᴇʀ"
#    Aadhaar -> "ᴀᴀᴅʜᴀʀ"
#  Poora message AS-IS copy hota hai (premium emoji same) — sirf
#  "Powered By @FelixInfoXbot" ka naam apne bot ke naam se replace hota hai.
# =====================================================================
FELIX_PROMPT        = "ᴛᴇʟᴇɢʀᴀᴍ ᴛᴏ ɴᴜᴍ"   # TG id/username -> number
FELIX_PROMPT_NUM    = "sᴇᴀʀᴄʜ ɴᴜᴍʙᴇʀ"        # phone number -> info
FELIX_PROMPT_AADHAR = "ᴀᴀᴅʜᴀʀ"              # aadhaar -> info
# number-type services (API fail -> Felix "search number")
NUMBER_SIDS = {"indian", "indo", "mobile", "caller", "truecaller",
               "calltracer", "lpg", "gas", "pak"}

def _esc_html(s):
    """HTML-escape. Agar s ek rich-text NODE (TextPlain etc.) ho to usko render
    karo (crash na ho) — warna str() par escape."""
    if s is None:
        return ""
    if not isinstance(s, str):
        if type(s).__name__.startswith("Text"):
            return _rich_text_to_html(s)
        s = str(s)
    return esc(s)

def _node_str(x):
    """Kisi bhi rich-text NODE / str ko PLAIN string banao (kabhi crash na ho).
    TextMention.text kabhi-kabhi khud ek node (TextPlain) ya dict hota hai."""
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if isinstance(x, dict):
        return re.sub(r"<[^>]+>", "", _rich_dict_to_html(x))
    if type(x).__name__.startswith("Text"):
        return re.sub(r"<[^>]+>", "", _rich_text_to_html(x))
    return str(x)

def _rich_text_to_html(node):
    """TypeRichText -> HTML. Premium (custom) emoji <tg-emoji> ke saath preserve."""
    if node is None:
        return ""
    n = type(node).__name__
    if n == "TextEmpty":
        return ""
    if n == "TextPlain":
        return _esc_html(getattr(node, "text", ""))
    if n == "TextCustomEmoji":
        did = getattr(node, "document_id", 0)
        alt = getattr(node, "alt", "") or ""
        if did:
            return f'<tg-emoji emoji-id="{did}">{_esc_html(alt)}</tg-emoji>'
        return _esc_html(alt)
    if n == "TextConcat":
        return "".join(_rich_text_to_html(t) for t in (getattr(node, "texts", None) or []))
    if n == "TextWithEntities":
        return _text_with_entities_to_html(getattr(node, "text", "") or "",
                                           getattr(node, "entities", None) or [])
    if n == "TextBold":
        return f"<b>{_rich_text_to_html(getattr(node, 'text', None))}</b>"
    if n == "TextItalic":
        return f"<i>{_rich_text_to_html(getattr(node, 'text', None))}</i>"
    if n == "TextUnderline":
        return f"<u>{_rich_text_to_html(getattr(node, 'text', None))}</u>"
    if n == "TextStrike":
        return f"<s>{_rich_text_to_html(getattr(node, 'text', None))}</s>"
    if n == "TextFixed":
        return f"<code>{_rich_text_to_html(getattr(node, 'text', None))}</code>"
    if n == "TextSpoiler":
        return f"<tg-spoiler>{_rich_text_to_html(getattr(node, 'text', None))}</tg-spoiler>"
    if n == "TextUrl":
        u = getattr(node, "url", "") or ""
        return f'<a href="{_esc_html(u)}">{_rich_text_to_html(getattr(node, "text", None))}</a>'
    if n == "TextMention":
        t = _node_str(getattr(node, "text", "")).lstrip("@")
        return _esc_html("@" + t)   # plain @username (no link, no double @@)
    t = getattr(node, "text", None)
    if t is not None:
        return _rich_text_to_html(t)
    return ""

def _text_with_entities_to_html(text, entities):
    """Normal message text + entities -> HTML (custom emoji preserve).
    Telegram offsets UTF-16 units me hote hain -> usi hisaab se slice karte hain.
    ⚠️ `text` kabhi-kabhi ek rich-text NODE (TextPlain/TextConcat/...) hota hai
    (plain str nahi) — us case me node ko render kar do (crash na ho)."""
    if text is not None and not isinstance(text, str):
        return _rich_text_to_html(text)
    text = text or ""
    if not entities:
        return _esc_html(text)
    u16 = text.encode("utf-16-le")
    def sl(a, b):
        return u16[a * 2:b * 2].decode("utf-16-le", errors="ignore")
    ents = [e for e in entities if getattr(e, "offset", None) is not None]
    ents.sort(key=lambda e: e.offset)
    out, last = [], 0
    for e in ents:
        off, ln = e.offset, e.length
        if off < last:
            continue
        out.append(_esc_html(sl(last, off)))
        seg = sl(off, off + ln)
        en = type(e).__name__
        if en == "MessageEntityCustomEmoji":
            did = getattr(e, "document_id", 0)
            out.append(f'<tg-emoji emoji-id="{did}">{_esc_html(seg)}</tg-emoji>' if did else _esc_html(seg))
        elif en == "MessageEntityBold":
            out.append(f"<b>{_esc_html(seg)}</b>")
        elif en == "MessageEntityItalic":
            out.append(f"<i>{_esc_html(seg)}</i>")
        elif en == "MessageEntityUnderline":
            out.append(f"<u>{_esc_html(seg)}</u>")
        elif en == "MessageEntityStrike":
            out.append(f"<s>{_esc_html(seg)}</s>")
        elif en == "MessageEntityCode":
            out.append(f"<code>{_esc_html(seg)}</code>")
        elif en == "MessageEntityPre":
            out.append(f"<pre>{_esc_html(seg)}</pre>")
        elif en == "MessageEntitySpoiler":
            out.append(f"<tg-spoiler>{_esc_html(seg)}</tg-spoiler>")
        elif en == "MessageEntityTextUrl":
            out.append(f'<a href="{_esc_html(getattr(e, "url", ""))}">{_esc_html(seg)}</a>')
        else:
            out.append(_esc_html(seg))
        last = off + ln
    out.append(_esc_html(sl(last, len(u16) // 2)))
    return "".join(out)

def _rich_dict_to_html(d):
    """to_dict() (dict) -> HTML. Generic + premium emoji preserve. Kabhi crash na ho."""
    if d is None:
        return ""
    if isinstance(d, str):
        return _esc_html(d)
    if isinstance(d, (int, float)):
        return _esc_html(str(d))
    if isinstance(d, list):
        return "\n".join(x for x in (_rich_dict_to_html(i) for i in d) if x)
    if not isinstance(d, dict):
        return ""
    t = d.get("_")
    if t == "TextEmpty":
        return ""
    if t == "TextCustomEmoji":
        did = d.get("document_id")
        alt = d.get("alt", "") or ""
        return f'<tg-emoji emoji-id="{did}">{_esc_html(alt)}</tg-emoji>' if did else _esc_html(alt)
    if t == "TextPlain":
        return _esc_html(d.get("text", ""))
    if t == "TextWithEntities":
        return _text_with_entities_to_html(d.get("text"), d.get("entities"))
    if t == "TextConcat":
        return "".join(_rich_dict_to_html(x) for x in (d.get("texts") or []))
    if t == "TextBold":
        return f"<b>{_rich_dict_to_html(d.get('text'))}</b>"
    if t == "TextItalic":
        return f"<i>{_rich_dict_to_html(d.get('text'))}</i>"
    if t == "TextUnderline":
        return f"<u>{_rich_dict_to_html(d.get('text'))}</u>"
    if t == "TextStrike":
        return f"<s>{_rich_dict_to_html(d.get('text'))}</s>"
    if t == "TextFixed":
        return f"<code>{_rich_dict_to_html(d.get('text'))}</code>"
    if t == "TextSpoiler":
        return f"<tg-spoiler>{_rich_dict_to_html(d.get('text'))}</tg-spoiler>"
    if t == "TextUrl":
        return f'<a href="{_esc_html(d.get("url",""))}">{_rich_dict_to_html(d.get("text"))}</a>'
    if t == "TextMention":
        tx = _node_str(d.get("text", "")).lstrip("@")
        return _esc_html("@" + tx)   # plain @username (no link, no double @@)
    if t == "PageBlockDivider":
        return "➿➿➿➿➿➿➿➿➿➿"
    # generic block: text / caption / items / rows / blocks
    if "text" in d:
        return _rich_dict_to_html(d["text"])
    if "caption" in d:
        return _rich_dict_to_html(d["caption"])
    if "items" in d:
        return "\n".join(x for x in (_rich_dict_to_html(
            (i.get("text") if isinstance(i, dict) else i)) for i in (d.get("items") or [])) if x)
    if "rows" in d:
        out = []
        for row in (d.get("rows") or []):
            cells = row.get("cells") if isinstance(row, dict) else []
            out.append("  |  ".join(x for x in (_rich_dict_to_html(
                (c.get("text") if isinstance(c, dict) else c)) for c in (cells or [])) if x))
        return "\n".join(x for x in out if x)
    if "blocks" in d:
        return "\n".join(x for x in (_rich_dict_to_html(i) for i in (d.get("blocks") or [])) if x)
    return ""

def _rich_blocks_to_html(rm):
    """RichMessage (object YA dict) -> HTML. Premium emoji + line structure preserve."""
    if rm is None:
        return ""
    if isinstance(rm, dict):
        return _rich_dict_to_html(rm)
    lines = []
    for b in (getattr(rm, "blocks", None) or []):
        bn = type(b).__name__
        if bn == "PageBlockDivider":
            lines.append("➿➿➿➿➿➿➿➿➿➿")
            continue
        got = False
        txt = getattr(b, "text", None)
        if txt is not None:
            lines.append(_rich_text_to_html(txt)); got = True
        cap = getattr(b, "caption", None)
        if cap is not None:
            lines.append(_rich_text_to_html(cap)); got = True
        items = getattr(b, "items", None)
        if items:
            for it in items:
                lines.append(_rich_text_to_html(getattr(it, "text", None)))
            got = True
        rows = getattr(b, "rows", None)
        if rows:
            for row in rows:
                cells = getattr(row, "cells", None) or []
                lines.append("  |  ".join(_rich_text_to_html(getattr(c, "text", None)) for c in cells))
            got = True
        if not got:
            # unknown block -> to_dict se generic nikaalo
            try:
                h = _rich_dict_to_html(b.to_dict())
                if h:
                    lines.append(h)
            except Exception:
                pass
    return "\n".join(x for x in lines if x is not None and x != "")

def _msg_rich(m):
    """Message ka rich_message (object ya dict) nikalo."""
    rm = getattr(m, "rich_message", None)
    if rm is None:
        try:
            rm = m.to_dict().get("rich_message")
        except Exception:
            rm = None
    return rm

def _msg_to_html(m):
    """Message -> HTML (premium emoji preserved). Har possible source try karo."""
    rm = _msg_rich(m)
    if rm is not None:
        h = _rich_blocks_to_html(rm)
        if h and h.strip():
            return h
    txt = (getattr(m, "message", None) or getattr(m, "raw_text", None)
           or getattr(m, "text", None) or "")
    ents = getattr(m, "entities", None) or []
    h = _text_with_entities_to_html(txt, ents)
    if h and h.strip():
        return h
    # last resort: to_dict se rich / message
    try:
        d = m.to_dict()
        h = _rich_dict_to_html(d.get("rich_message")) or _esc_html(d.get("message") or "")
        if h and h.strip():
            return h
    except Exception:
        pass
    return ""

def _html_to_text(html):
    """HTML -> plain text (saare tags hata kar). Node aaye to render karo."""
    if html is not None and not isinstance(html, str):
        html = (_rich_text_to_html(html)
                if type(html).__name__.startswith("Text") else str(html))
    s = re.sub(r"<tg-emoji[^>]*>(.*?)</tg-emoji>", r"\1", html or "", flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    return s

async def ub_lookup_felix(query, prompt=None):
    """@FelixInfoXbot lookup. (final_text, err) return.
    ⚡ DIRECT PASTE (default): query seedha bhejo (TG id/username) — Felix direct
    paste par hi data deta hai, koi prompt/button nahi.
    prompt diya ho (number/aadhaar) to pehle prompt, ask-marker wait, phir query.
    Fast (~3s) + robust: details message hamesha mile, ack/empty kabhi nahi."""
    c = await ub_client()
    if not c:
        return None, "NO_SESSION"
    try:
        ent = await c.get_entity(FELIX_BOT)
    except Exception:
        try:
            await c(f"@{FELIX_BOT}")
            ent = await c.get_entity(FELIX_BOT)
        except Exception as e:
            return None, f"entity: {e}"

    def _ask_marker(txt):
        n = _norm_btn(txt)
        return (("send" in n or "enter" in n) and
                ("id" in n or "username" in n or "number" in n or "aadhar" in n))

    def _msg_text(m):
        """Message ka poora content HTML me (premium emoji ke saath)."""
        return _msg_to_html(m).strip()

    def _msg_plain(m):
        """Message ka plain text (checks / parse ke liye)."""
        return _html_to_text(_msg_to_html(m)).strip()

    def _is_wait(txt):
        if "%" in txt or "▱" in txt or "▰" in txt or "░" in txt or "▓" in txt:
            return True
        # loading counter (0, 19, 20 / 0/20 / 19s ...) -> wait, data NAHI
        _t = (txt or "").strip()
        if re.fullmatch(r"\d{1,3}\s*[s%]?", _t) or re.fullmatch(r"\d{1,3}\s*/\s*\d{1,3}", _t):
            return True
        if len(txt) > 400:
            return False
        n = _norm_btn(txt)
        return ("checking" in n or "searching" in n or "loading" in n
                or "please wait" in n or "processing" in n or "fetching" in n
                or "wait" in n)

    def _is_ack(txt):
        n = _norm_btn(txt)
        return ("new search" in n or "main menu" in n
                or ("query" in n and "id" not in n and "number" not in n
                    and "phone" not in n and "username" not in n))

    def _is_welcome(txt):
        """Felix ka welcome/greeting message -> kbhi data na maano (skip)."""
        n = _norm_btn(txt)
        return ("welcome" in n or "command list" in n
                or "smooth integration" in n or "free search" in n
                or "information bot" in n
                or ("experience" in n and "user info" in n)
                or ("use" in n and "/start" in n))

    def _is_nodata(txt):
        """Felix ka clear 'no data found' reply -> turant return (8s wait na karo)."""
        n = _norm_btn(txt)
        return ("no data" in n or "not found" in n or "not available" in n
                or "no record" in n or "not exist" in n
                or "موجود نہیں" in txt or "mojood nahi" in n)

    def _score(txt):
        """Data richness score. Details = high (>=1000), ack/empty = 0."""
        if not txt:
            return 0
        clean = _strip_brand(txt)
        if not clean:
            return 0
        items = _felix_parse(clean)
        if items:
            return len(items) * 1000 + len(clean)
        # parse fail -> raw fallback (digit ho aur ack na ho) => phir bhi bhejo
        if re.search(r"\d", clean) and not _is_ack(txt):
            return len(clean)
        return 0

    # current floor = last message id (sirf FRESH reply pick karna hai)
    floor_id = 0
    try:
        last = await c.get_messages(ent, limit=1)
        if last:
            floor_id = getattr(last[0], "id", 0)
    except Exception:
        pass

    # 1) prompt diya ho to pehle prompt bhejo + ASK MARKER ka wait (number/aadhaar)
    if prompt:
        try:
            await c.send_message(ent, prompt)
        except Exception as e:
            return None, f"send_prompt: {e}"
        prompt_seen = False
        t0 = _time.time()
        while _time.time() - t0 < 3.0 and not prompt_seen:
            await asyncio.sleep(0.3)
            try:
                msgs = await c.get_messages(ent, limit=6)
            except Exception:
                continue
            for m in msgs:
                mid = getattr(m, "id", 0)
                if mid > floor_id:
                    floor_id = mid
                if getattr(m, "out", False):
                    continue
                txt = _msg_plain(m)
                if txt and _ask_marker(txt):
                    prompt_seen = True
                    break

    # 2) QUERY bhejo (direct paste / prompt ke baad)
    try:
        sent = await c.send_message(ent, str(query))
        qid = getattr(sent, "id", 0)
        if qid > floor_id:
            floor_id = qid
    except Exception as e:
        return None, f"send_query: {e}"

    def _looks_like_data(txt):
        """Data message? (phone / footer / parseable fields). Loading/empty NAHI."""
        if not txt or not txt.strip():
            return False
        if _is_wait(txt) or _ask_marker(txt) or _is_welcome(txt) or _is_ack(txt):
            return False
        n = _norm_btn(txt)
        if re.search(r"\+\d{6,}", txt):                 # intl phone number
            return True
        if "powered by" in n:                          # Felix footer line
            return True
        if re.search(r"\b\d{6,15}\b", txt) and (
                "id" in n or "number" in n or "phone" in n or "telephone" in n):
            return True
        if _felix_parse(txt):                          # parseable fields
            return True
        return False

    # 3) details reply ka wait (max ~30s; loading 0..20 tak jaata hai, phir
    #    edited details message aata hai). Jaisi hi DATA message milta hai
    #    TURANT return (speed). Loading / empty / ack skip.
    _DBG = os.environ.get("FELIX_DEBUG") == "1"
    _wait_max = float(os.environ.get("FELIX_DETAIL_WAIT", "30"))
    t0 = _time.time()
    best, best_len = None, 0
    while _time.time() - t0 < _wait_max:
        await asyncio.sleep(0.3)
        try:
            msgs = await c.get_messages(ent, limit=20)
        except Exception:
            continue
        for m in msgs:
            if getattr(m, "out", False):
                continue
            mid = getattr(m, "id", 0)
            if floor_id and mid < floor_id:
                continue                       # sirf fresh (prompt/query ke baad)
            plain = _msg_plain(m)
            if not plain:
                continue                       # empty message -> skip
            if _is_wait(plain) or _ask_marker(plain):
                if _DBG: log.info("FELIX skip id=%s wait/ask :: %r", mid, plain[:80])
                continue                       # loading / prompt skip
            if _is_welcome(plain) or _is_ack(plain):
                if _DBG: log.info("FELIX skip id=%s welcome/ack :: %r", mid, plain[:80])
                continue                       # greeting / menu -> kbhi data nahi
            if _is_nodata(plain) and not _felix_parse(plain):
                if _DBG: log.info("FELIX NODATA id=%s :: %r", mid, plain[:80])
                return _msg_text(m), None      # fast no-data
            if _looks_like_data(plain):
                # strong signal (phone / footer / 2+ fields) -> turant do
                strong = (bool(re.search(r"\+\d{6,}", plain))
                          or ("powered by" in _norm_btn(plain))
                          or len(_felix_parse(plain)) >= 2)
                if _DBG: log.info("FELIX DATA id=%s strong=%s :: %r", mid, strong, plain[:80])
                if strong:
                    return _msg_text(m), None
                if len(plain) > best_len:      # weak -> yaad rakho, thoda aur dekho
                    best, best_len = _msg_text(m), len(plain)
            elif len(plain) > best_len:        # unknown -> best fallback
                best, best_len = _msg_text(m), len(plain)
    if _DBG: log.info("FELIX TIMEOUT best_len=%s", best_len)
    if best is not None:
        return best, None
    return None, "TIMEOUT"

async def _felix_fallback(chat_id, uid, label, text, prompt):
    """API fail hone par @FelixInfoXbot se data laao + premium render.
    True return karta hai agar data mil gaya aur render ho gaya."""
    if not ub_has_session():
        return False
    raw, _e = await ub_lookup_felix(text, prompt)
    if not raw:
        return False
    low = raw.lower()
    if ("not available" in low or "no data" in low or "not found" in low
            or "mojood nahi" in low or "invalid" in low or "موجود نہیں" in raw
            or "no record" in low or "not exist" in low):
        return False
    clear_state(uid)
    try:
        urow = get_user(uid) or {}
        rid = add_payout(uid, urow.get("username"), urow.get("first_name"),
                         label, text, cur_bot())
        await send_payout(label, text,
                          {"id": uid, "username": urow.get("username"),
                           "first_name": urow.get("first_name")},
                          rid, cur_bot(), _felix_parse(_strip_brand(raw)))
    except Exception as e:
        log.warning("felix payout err: %s", e)
    await send_rich(chat_id, felix_info_html(text, raw, label) + result_kb())
    return True

# metadata / branding / UI lines jo result me nahi dikhne chahiye
_FELIX_SKIP = ("response time", "credits left", "credit left", "powered by",
               "felix", "bot made by", "osint_cloner", "osint cloner")
# UI / ack lines (details NAHI) — inko parse me skip karo
_FELIX_UI = ("new search", "main menu", "bot made by", "powered by",
             "response time", "credits left", "credit left", "osint")
# non-data keys (query/ack) — inko field na maano
_FELIX_NONDATA = {"query", "info", "status", "time", "date", "result",
                  "search", "searched", "searching"}

def _is_ts(v):
    """Timestamp/date jaisi value? (details nahi)"""
    v = (v or "").strip()
    if re.search(r"\d{1,2}:\d{2}", v):
        return True
    if re.search(r"\d{1,2}\s+[A-Za-z]{3,}\s+\d{2,4}", v):
        return True
    return False

# field label ko premium naam do
_FELIX_LABELS = {
    "id": "ID", "tg id": "Telegram ID", "user id": "User ID",
    "telegram id": "Telegram ID", "telephone": "Phone Number",
    "phone": "Phone Number", "number": "Phone Number", "mobile": "Mobile",
    "username": "Username", "user name": "Username", "name": "Name",
    "country": "Country", "country code": "Country Code", "code": "Country Code",
    "aadhar": "Aadhaar", "aadhaar": "Aadhaar", "address": "Address",
    "email": "Email", "dob": "Date of Birth", "gender": "Gender",
    "operator": "Operator", "circle": "Circle", "state": "State",
    "city": "City", "pincode": "Pincode", "pin code": "Pincode",
    "info": "Info", "status": "Status", "carrier": "Carrier",
    "father": "Father", "father name": "Father Name",
    "alt num": "Alt Number", "alt number": "Alt Number", "alt": "Alt",
    "records": "Records", "record": "Record", "page": "Page",
    "aadhaar number": "Aadhaar Number", "vid": "VID",
}
def _felix_label(k):
    key = _norm_btn(k).strip()
    return _FELIX_LABELS.get(key, _title_case(k))

def _strip_brand(raw):
    """Source branding / powered-by / metadata lines hatao (user ko source na dikhe)."""
    raw = _html_to_text(raw)   # HTML tags hatao (premium emoji -> fallback emoji)
    out = []
    for line in (raw or "").splitlines():
        low = line.lower()
        if any(h in low for h in FELIX_HIDE):
            continue
        n = _norm_btn(line)
        if any(h in n for h in _FELIX_SKIP):
            continue
        if line.strip() and set(line.strip()) <= set("➿─━═-_= ▰▱░▓█ "):
            continue
        out.append(line)
    return "\n".join(out).strip()

def _felix_parse(raw):
    """Felix reply -> ordered [(key, value)] list (STRICT — sirf real details).
    Handles 'Key: value' and 'Quote ╰ 💬ID: x / 📞 Phone: ╰ 🌍 +91...' format.
    Ack/UI/query/timestamp lines skip ho jaate hain (taaki khali/ack message na bheje)."""
    items = []
    section = ""
    for line in (raw or "").splitlines():
        line = line.strip()
        if not line:
            continue
        n = _norm_btn(line)
        # skip metadata / branding / UI
        if any(h in n for h in _FELIX_SKIP) or any(h in n for h in _FELIX_UI):
            continue
        if n.startswith("quote"):
            continue
        # "Record 1/4" separator line -> skip (sirf divider hai)
        if re.match(r"^[^\w]*record\s*\d+\s*/\s*\d+", n):
            continue
        # tree/quote glyphs hatao (╰ ├ └ │ ╭ ╮ ╯ ─ etc.)
        core = line.lstrip("╰├└│╭╮╯─━═|• ").strip()
        if not core:
            continue
        # section header: "📞 Tᴇʟᴇᴩʜᴏɴᴇ (1):"  (colon par khatam, aur value nahi)
        if core.endswith(":") and ":" not in core[:-1]:
            sec = re.sub(r"^[^\w]+", "", core[:-1]).strip()
            sec = re.sub(r"\s*\(\d+\)\s*$", "", sec).strip()
            sn = _norm_btn(sec)
            section = _felix_label(sec) if (sec and sn not in _FELIX_NONDATA) else ""
            continue
        # data line with colon: "💬ID: 5785667271"
        if ":" in core:
            if _is_ts(core):
                continue
            k, _, v = core.partition(":")
            k = re.sub(r"^[^\w]+", "", k).strip()
            v = v.strip().lstrip(":-").strip()
            kn = _norm_btn(k)
            if (k and v and kn not in _FELIX_NONDATA
                    and v.lower() not in ("none", "n/a", "null", "-", "?", "")
                    and not _is_ts(v)):
                items.append((_felix_label(k), v))
            continue
        # data line WITHOUT colon: "🌍 +919621635449" -> section ya value-like ho to lo
        val = re.sub(r"^[^\w+@]+", "", core).strip()
        if val and not _is_ts(val) and (section or re.search(r"[\d+@]", val)):
            items.append((section or "Info", val))
    return items

def felix_info_html(query, raw, title=None):
    """Felix ka reply AS-IS dikhao — premium emoji / format / text sab bilkul same.
    Sirf source bot (@FelixInfoXbot) ka naam apne bot ke naam se replace hota hai.
    `raw` pehle se HTML-safe hai (premium emoji <tg-emoji> ke saath) — isliye
    yahan dobara escape NAHI karte."""
    own = (cur_bot() or MAIN_BOT_USERNAME or "").lstrip("@")
    if raw is not None and not isinstance(raw, str):
        raw = (_rich_text_to_html(raw)
               if type(raw).__name__.startswith("Text") else str(raw))
    text = raw or ""
    if own:
        srcs = set()
        for s in (FELIX_BOT, "FelixInfoXbot", "felixinfoxbot"):
            s = (s or "").strip().lstrip("@")
            if s:
                srcs.add(s)
        for s in srcs:
            text = re.sub(r"@?" + re.escape(s), "@" + own, text, flags=re.IGNORECASE)
    return text

def felix_premium_html(query, raw, title=None):
    """Felix ka message BILKUL AS-IS (premium emojis + tree glyphs + blank lines +
    Powered By sab same). SIRF ek formatting fix:
    Telegram ka rich renderer plain '\\n' ko collapse kar deta hai (space bana
    deta hai) -> isliye har newline ko '<br>' me badal dete hain, jisse har field
    apni alag line par aata hai. Baaki kuch nahi chhedte.
    (Powered By ka bot naam apne bot se replace felix_info_html karta hai.)"""
    html = felix_info_html(query, raw, title)   # AS-IS + powered-by naam replace
    html = (html or "").replace("\r\n", "\n").replace("\r", "\n")
    return html.replace("\n", "<br>")

def felix_table_html(query, raw, title=None):
    """Felix reply -> PROPER premium TABLE (clean layout, apne premium emojis).
    Data _felix_parse() se nikalta hai; parse fail ho to AS-IS fallback."""
    items = _felix_parse(_strip_brand(raw))
    if not items:
        return felix_info_html(query, raw, title)
    t = title or "Telegram \u2192 Number"
    _chat = em("chat", "\U0001f4ac")
    lines = [f'<h2>{_chat} {esc(t)}</h2>', DIV(), ""]
    lines.append("<table>")
    lines.append(f'<tr><td><b>{_tbl_line()}</b></td><td><b>{_tbl_line()}</b></td></tr>')
    for i, (k, v) in enumerate(items[:60]):
        eid = PREMIUM_EMOJI_IDS[i % len(PREMIUM_EMOJI_IDS)]
        val = str(v)
        if len(val) > 100:
            val = val[:100] + "\u2026"
        lines.append(
            f'<tr><td><tg-emoji emoji-id="{eid}">\U0001f539</tg-emoji> <b>{esc(k)}</b></td>'
            f'<td><code>{esc(val)}</code></td></tr>')
    lines.append(f'<tr><td><b>{_tbl_line()}</b></td><td><b>{_tbl_line()}</b></td></tr>')
    lines.append("</table>")
    lines.append(DIV())
    return "\n".join(lines)

# =====================================================================
#  🧩 SERVICES REGISTRY  (A to Z)  — id, label, emoji, prompt, validator, fn
# =====================================================================
SERVICES = {
 "indian":  {"label": "Indian Number",  "icon": "phone",  "emoji": "📱", "prompt": "10 digit Indian number bhejo:\n<code>9876543210</code>", "re": r"^\d{10}$", "fn": api_indian},
 "indo":    {"label": "Indonesia SIM",   "icon": "globe",  "emoji": "🇮🇩", "prompt": "Indonesia phone (62/08...) ya 16-digit NIK bhejo:\n<code>62817115974</code>", "re": r"^\d{10,16}$", "fn": api_indo},
 "aadhar":  {"label": "Aadhaar Lookup",  "icon": "aadhaar","emoji": "🆔", "prompt": "12 digit Aadhaar bhejo:\n<code>123456789012</code>", "re": r"^\d{12}$", "fn": api_aadhar},
 "pak":     {"label": "Pakistan SIM",    "icon": "pakistan","emoji": "🇵🇰", "prompt": "Pak number/CNIC bhejo:\n<code>03312345678</code>", "re": r"^\d{10,13}$", "fn": api_pak},
 "ifsc":    {"label": "IFSC Lookup",     "icon": "bank",   "emoji": "🏦", "prompt": "IFSC code bhejo:\n<code>SBIN0001234</code>", "re": r"^[A-Z]{4}0[A-Z0-9]{6}$", "fn": api_ifsc},
 "pincode": {"label": "Pincode Info",    "icon": "globe",  "emoji": "🌐", "prompt": "6 digit pincode bhejo:\n<code>110001</code>", "re": r"^\d{6}$", "fn": api_pincode},
 "vehicle": {"label": "Vehicle RC",      "icon": "vehicle","emoji": "🚗", "prompt": "Vehicle RC bhejo:\n<code>GJ14X8960</code>", "re": r"^[A-Za-z]{2}\d{1,2}[A-Za-z]{0,3}\d{1,4}$", "fn": api_vehicle},
 "challan": {"label": "Vehicle Challan", "icon": "vehicle","emoji": "🧾", "prompt": "Vehicle RC bhejo:\n<code>GJ14X8960</code>", "re": r"^[A-Za-z]{2}\d{1,2}[A-Za-z]{0,3}\d{1,4}$", "fn": api_vehicle_challan},
 "pan":     {"label": "PAN Card",        "icon": "pan",    "emoji": "💳", "prompt": "PAN number bhejo:\n<code>ABCDE1234F</code>", "re": r"^[A-Z]{5}\d{4}[A-Z]$", "fn": api_pan},
 "gst":     {"label": "GST Lookup",      "icon": "gst",    "emoji": "🏛️", "prompt": "GSTIN / Name / PAN bhejo:\n<code>22AAAAA0000A1Z5</code>", "re": r"^[A-Za-z0-9]{10,20}$", "fn": api_gst_jarvis},
 "ip":      {"label": "IP Info",         "icon": "globe",  "emoji": "🛰️", "prompt": "IP address bhejo:\n<code>8.8.8.8</code>", "re": r"^(\d{1,3}\.){3}\d{1,3}$", "fn": api_ip},
 "insta":   {"label": "Instagram Info",  "icon": "camera", "emoji": "📸", "prompt": "Instagram username bhejo:\n<code>@username</code>", "re": r"^@?[A-Za-z0-9._]{2,30}$", "fn": api_insta},
 "email":   {"label": "Email Info",      "icon": "mail",   "emoji": "📧", "prompt": "Email bhejo:\n<code>abc@gmail.com</code>", "re": r"^[^@\s]+@[^@\s]+\.[^@\s]+$", "fn": api_email},
 "upi":     {"label": "UPI Info",        "icon": "upi",    "emoji": "💸", "prompt": "UPI ID bhejo:\n<code>abc@upi</code>", "re": r"^[\w.\-]+@[\w]+$", "fn": api_upi_jarvis},
 "tg":      {"label": "TG Username",     "icon": "chat",   "emoji": "💬", "prompt": "✈️ ᴛᴇʟᴇɢʀᴀᴍ ᴛᴏ ɴᴜᴍʙᴇʀ\n👉 ꜱᴇɴᴅ ᴛᴇʟᴇɢʀᴀᴍ ᴜꜱᴇʀɴᴀᴍᴇ (<code>@username</code>)", "re": r"^@?[A-Za-z0-9_]{4,32}$", "fn": api_tg_num, "resolve_tg": True},
 "tgid":    {"label": "TG ID → Number",  "icon": "id",     "emoji": "🆔", "prompt": "✈️ ᴛᴇʟᴇɢʀᴀᴍ ᴛᴏ ɴᴜᴍʙᴇʀ\n👉 ꜱᴇɴᴅ ᴛᴇʟᴇɢʀᴀᴍ ɪᴅ (<code>8497438229</code>)", "re": r"^\d{5,15}$", "fn": api_tg_uid},
 "mobile":  {"label": "Mobile Info",     "icon": "phone",  "emoji": "📞", "prompt": "10 digit mobile bhejo:\n<code>9876543210</code>", "re": r"^\d{10}$", "fn": api_mobile2info},
 "caller":  {"label": "Number Tracker",  "icon": "satellite","emoji":"📍","prompt": "Number bhejo:\n<code>9876543210</code>", "re": r"^\d{10,13}$", "fn": api_caller},
 "name":    {"label": "Name → Info",     "icon": "user",   "emoji": "🔎", "prompt": "Naam bhejo:\n<code>rahul sharma</code>", "re": r"^.{3,40}$", "fn": api_name2info},
 "lpg":     {"label": "LPG Consumer",    "icon": "gas",    "emoji": "🔥", "prompt": "Mobile number bhejo:\n<code>9876543210</code>", "re": r"^\d{10}$", "fn": api_lpg},
 "imei":    {"label": "IMEI Device",     "icon": "phone",  "emoji": "📲", "prompt": "15 digit IMEI bhejo:\n<code>123456789012345</code>", "re": r"^\d{15}$", "fn": api_imei},
 "voter":   {"label": "Voter ID (EPIC)", "icon": "id",     "emoji": "🗳️", "prompt": "EPIC number bhejo:\n<code>ABC1234567</code>", "re": r"^[A-Z]{3}\d{7}$", "fn": api_voter},
 "a2pan":   {"label": "Aadhaar → PAN",   "icon": "pan",    "emoji": "🔗", "prompt": "12 digit Aadhaar bhejo:", "re": r"^\d{12}$", "fn": api_aadhar2pan},
 "family":  {"label": "Aadhaar → Family","icon": "family", "emoji": "👨‍👩‍👧", "prompt": "12 digit Aadhaar bhejo:", "re": r"^\d{12}$", "fn": api_family},
 "rashan":  {"label": "Aadhaar → Ration","icon": "rashan", "emoji": "🍚", "prompt": "12 digit Aadhaar bhejo:", "re": r"^\d{12}$", "fn": api_rashan},
 "ration":  {"label": "Ration → Family", "icon": "rashan", "emoji": "🧑‍🤝‍🧑", "prompt": "Ration number bhejo:", "re": r"^.{5,20}$", "fn": api_ration2family},
 "gas":     {"label": "HP Gas",          "icon": "gas",    "emoji": "⛽", "prompt": "Mobile number bhejo:\n<code>9876543210</code>", "re": r"^\d{10}$", "fn": api_gas},
 "gstname": {"label": "Name → GST",      "icon": "gst",    "emoji": "🏢", "prompt": "Business naam bhejo:", "re": r"^.{3,40}$", "fn": api_gstsearch},
 "ff":      {"label": "Free Fire Info",  "icon": "ff",     "emoji": "🎮", "prompt": "Free Fire UID bhejo:\n<code>123456789</code>", "re": r"^\d{6,15}$", "fn": api_ff},
 "bgmi":    {"label": "BGMI Info",       "icon": "bgmi",   "emoji": "🔫", "prompt": "BGMI username/UID bhejo:", "re": r"^.{2,30}$", "fn": api_bgmi_jarvis},
 "truecaller":{"label": "Truecaller",    "icon": "phone",  "emoji": "📞", "prompt": "10 digit number bhejo:\n<code>9876543210</code>", "re": r"^\d{10}$", "fn": api_truecaller},
 "calltracer":{"label": "Call Tracer",   "icon": "satellite","emoji":"📍", "prompt": "Number bhejo:\n<code>9876543210</code>", "re": r"^\d{10,13}$", "fn": api_calltracer},
 "domain":  {"label": "Domain Info",     "icon": "globe",  "emoji": "🌐", "prompt": "Domain bhejo:\n<code>google.com</code>", "re": r"^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", "fn": api_domaininfo},
 "weather": {"label": "Weather",         "icon": "globe",  "emoji": "🌦️", "prompt": "City bhejo:\n<code>Delhi</code>", "re": r"^.{2,30}$", "fn": api_weather},
 "crypto":  {"label": "Crypto Price",    "icon": "money",  "emoji": "🪙", "prompt": "Coin bhejo:\n<code>bitcoin</code>", "re": r"^.{2,20}$", "fn": api_crypto},
 # ---- 🧩 2nd file (Isko-merge-kro) se aaye naye services ----
 "hitek_num":  {"label": "Hitek Num Info",  "icon": "diamond","emoji": "💎", "prompt": "Number bhejo:\n<code>9876543210</code>", "re": r"^\d{10,13}$", "fn": api_hitek_num, "premium": True},
 "hitek_full": {"label": "Hitek Full Info", "icon": "crown",  "emoji": "👑", "prompt": "Number / username / ID bhejo:\n<code>9876543210</code>", "re": r"^.{3,40}$", "fn": api_hitek_full, "premium": True},
}

def svc_menu_kb():
    """A-Z services ka 2-per-line rich keyboard (colorful)."""
    palette = [PRIMARY, SUCCESS, DANGER]
    btns = []
    for i, (sid, s) in enumerate(SERVICES.items()):
        btns.append(btn(s["label"], cb=f"svc_{sid}", style=palette[i % 3],
                        icon=EMOJI.get(s["icon"], EMOJI["star"]), emoji=s["emoji"]))
    btns.append(btn("Back", cb="main_menu", style=DANGER, icon=EMOJI["back"], emoji="🏠"))
    return pairs(btns)

# =====================================================================
#  🎨 PRETTY RENDER  (clean premium table, NO watermark, emoji per line)
# =====================================================================
# watermark / noise keys jo result me kabhi show nahi honge
WM_KEYS = {
    "developer", "developer_name", "developer_contact", "channel", "contact",
    "bot_name", "bot", "warning", "source", "credit", "_credit", "credit_",
    "owner", "owner_name", "admin", "admin_name", "powered_by", "poweredby",
    "join", "telegram", "t.me", "contact_us", "support", "created_by",
    "api_by", "api_owner", "brand", "app", "response_time", "req_left",
    "req_total", "cached", "expiry", "total_searches", "searched_fields",
    "processing_countdown", "requested_at", "is_custom_result", "time",
    "input_number", "input", "input_pan", "endpoint", "total_sources", "custom",
    "sameer_lookup", "message", "status",
    "success", "count", "query", "found", "rate_limit",
}

def _is_wm(k):
    kl = str(k).lower().strip()
    if kl in WM_KEYS:
        return True
    return any(w in kl for w in ("developer", "channel", "contact", "owner",
                                 "credit", "powered", "watermark", "telegram",
                                 "support", "bot_name"))

def _flatten(d, prefix=""):
    out = []
    if isinstance(d, dict):
        for k, v in d.items():
            if str(k).startswith("_") or _is_wm(k):
                continue
            kk = "" if str(k).lower() in ("records", "results", "result", "data") else f"{k}"
            out += _flatten(v, f"{prefix}{kk}")
    elif isinstance(d, list):
        multi = len(d) > 1
        for i, v in enumerate(d[:15]):
            out += _flatten(v, f"{prefix}{i+1}. " if multi else prefix)
    else:
        if d not in (None, "", [], {}, "N/A", "n/a", "None"):
            out.append((prefix.rstrip(". "), d))
    return out

def _title_case(k):
    return str(k).replace("_", " ").replace(".", " › ").title()

def _tbl_line():
    """Table ki full-width border line (header/footer)."""
    return "─" * 26

def pretty(title, data, source="", icon="star"):
    lines = [f'<h2>{em(icon, "🔎")} {esc(title).upper()}</h2>', DIV(), ""]
    # unwrap nested APIHUB / jarvis payloads
    if isinstance(data, dict):
        for _ in range(3):
            d = data.get("data")
            if isinstance(d, dict) and d and not any(
                    not str(k).startswith("_") and not _is_wm(k) for k in data if k != "data"):
                data = d
            else:
                break
        # jarvis: dig into sameer_lookup / results
        if "sameer_lookup" in data and isinstance(data["sameer_lookup"], dict):
            data = data["sameer_lookup"]
    if isinstance(data, dict) and data.get("error") and len(data) <= 2:
        log.warning("pretty() error surfaced: %s", data.get("error"))
        lines.append(f'{em("ban", "❌")} <b>Abhi result nahi mila.</b>\n'
                     f'{em("star", "⭐")} <i>Thodi der baad dobara try karo.</i>')
    else:
        rows = _flatten(data)
        if not rows:
            lines.append(f'{em("ban", "❌")} <b>No data found.</b>')
        else:
            # 🎨 RICH PREMIUM TABLE: header border -> header -> rows -> footer border
            lines.append("<table>")
            # ── TOP BORDER (full-width) ──
            lines.append(f'<tr><td><b>{_tbl_line()}</b></td><td><b>{_tbl_line()}</b></td></tr>')
            # ── HEADER ROW ──
            lines.append(
                f'<tr><td><b>{em(icon, "🔎")} {esc(title).upper()}</b></td>'
                f'<td><b>{em("check", "✅")} RESULT</b></td></tr>')
            # ── CONTENT ROWS ──
            for i, (k, v) in enumerate(rows[:60]):
                eid = PREMIUM_EMOJI_IDS[i % len(PREMIUM_EMOJI_IDS)]
                key = esc(_title_case(k))
                val = str(v)
                if len(val) > 100:
                    val = val[:100] + "…"
                lines.append(
                    f'<tr><td><tg-emoji emoji-id="{eid}">🔹</tg-emoji> <b>{key}</b></td>'
                    f'<td><code>{esc(val)}</code></td></tr>')
            # ── BOTTOM BORDER (full-width) ──
            lines.append(f'<tr><td><b>{_tbl_line()}</b></td><td><b>{_tbl_line()}</b></td></tr>')
            lines.append("</table>")
    lines.append(DIV())
    at = also_try_line()
    if at:
        lines.append(at)
    return "\n".join(lines)

def result_kb(back="svc_menu"):
    return kb([btn("New Search", cb="svc_menu", style=PRIMARY, icon=EMOJI["refresh"], emoji="🔄"),
               btn("Main Menu", cb="main_menu", style=SUCCESS, icon=EMOJI["back"], emoji="🏠")])

# =====================================================================
#  🆔 AADHAAR CARD -> PDF  (FRONT + BACK dono, masked)
# =====================================================================
import io as _io

def mask_mid(s, keep_first=3, keep_last=2):
    s = str(s)
    if len(s) <= keep_first + keep_last:
        return s
    return s[:keep_first] + "X" * (len(s) - keep_first - keep_last) + s[-keep_last:]

def mask_aadhaar(num):
    d = re.sub(r"\D", "", str(num))
    return f"XXXX XXXX {d[-4:]}" if len(d) == 12 else str(num)

def _qr_grid(c, x, y, size, seed):
    rnd = random.Random(str(seed))
    n = 21; cell = size / n
    c.setFillColorRGB(0, 0, 0)
    for i in range(n):
        for j in range(n):
            if rnd.random() < 0.45:
                c.rect(x + i * cell, y + (n - 1 - j) * cell, cell, cell, stroke=0, fill=1)

def aadhaar_pdf(number, name, dob, gender, address):
    """Front + back dono ek hi PDF me. Returns bytes."""
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
    buf = _io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    W, H = A4
    num = re.sub(r"\D", "", str(number)).zfill(12)[:12]
    name = (name or "AADHAAR HOLDER").upper()
    dob = dob or "01/01/1990"
    gender = (gender or "MALE").upper()
    address = (address or "Address not available").upper()
    cw, ch = 150 * mm, 95 * mm
    x0 = (W - cw) / 2
    def header(yb, title):
        c.setFillColorRGB(0.85, 0.3, 0.05); c.rect(x0, yb + ch - 18 * mm, cw, 18 * mm, stroke=0, fill=1)
        c.setFillColorRGB(1, 1, 1); c.setFont("Helvetica-Bold", 13)
        c.drawString(x0 + 8 * mm, yb + ch - 12 * mm, title)
        c.setFont("Helvetica", 7.5)
        c.drawString(x0 + 8 * mm, yb + ch - 16 * mm, "UNIQUE IDENTIFICATION AUTHORITY OF INDIA")
    # ---------- FRONT ----------
    y0 = H - ch - 35 * mm
    c.setStrokeColorRGB(0.8, 0.4, 0.1); c.setLineWidth(2)
    c.setFillColorRGB(1, 0.97, 0.9); c.rect(x0, y0, cw, ch, stroke=1, fill=1)
    header(y0, "GOVERNMENT OF INDIA")
    px, py, pw, ph = x0 + 8 * mm, y0 + 10 * mm, 30 * mm, 38 * mm
    c.setStrokeColorRGB(0.6, 0.6, 0.6); c.setFillColorRGB(0.9, 0.9, 0.9); c.rect(px, py, pw, ph, stroke=1, fill=1)
    c.setFillColorRGB(0.4, 0.4, 0.4); c.setFont("Helvetica", 7); c.drawCentredString(px + pw / 2, py + ph / 2, "PHOTO")
    c.setFillColorRGB(0, 0, 0); tx = px + pw + 8 * mm
    c.setFont("Helvetica-Bold", 15); c.drawString(tx, y0 + ch - 30 * mm, name[:26])
    c.setFont("Helvetica", 9)
    c.drawString(tx, y0 + ch - 38 * mm, f"DOB: {dob}")
    c.drawString(tx, y0 + ch - 45 * mm, f"Gender: {gender}")
    c.setFont("Helvetica-Bold", 18); c.setFillColorRGB(0.1, 0.1, 0.4)
    c.drawString(tx, y0 + 14 * mm, " ".join(num[i:i + 4] for i in range(0, 12, 4)))
    c.setFont("Helvetica", 7); c.setFillColorRGB(0.3, 0.3, 0.3)
    c.drawString(tx, y0 + 10 * mm, "Aadhaar Number")
    _qr_grid(c, x0 + cw - 30 * mm, y0 + 10 * mm, 22 * mm, num)
    c.setFont("Helvetica", 6); c.drawString(x0 + 8 * mm, y0 + 5 * mm, "FRONT")
    c.showPage()
    # ---------- BACK ----------
    y0b = H - ch - 35 * mm
    c.setStrokeColorRGB(0.8, 0.4, 0.1); c.setLineWidth(2)
    c.setFillColorRGB(1, 0.97, 0.9); c.rect(x0, y0b, cw, ch, stroke=1, fill=1)
    header(y0b, "ADDRESS")
    c.setFillColorRGB(0, 0, 0); c.setFont("Helvetica", 10)
    words = address.split(); line = ""; yy = y0b + ch - 28 * mm
    for w in words:
        if len(line) + len(w) > 42:
            c.drawString(x0 + 8 * mm, yy, line); yy -= 6 * mm; line = w
        else:
            line = (line + " " + w).strip()
    if line:
        c.drawString(x0 + 8 * mm, yy, line)
    c.setFont("Helvetica-Bold", 16); c.setFillColorRGB(0.1, 0.1, 0.4)
    c.drawString(x0 + 8 * mm, y0b + 14 * mm, " ".join(num[i:i + 4] for i in range(0, 12, 4)))
    c.setFont("Helvetica", 7); c.setFillColorRGB(0.3, 0.3, 0.3)
    c.drawString(x0 + 8 * mm, y0b + 10 * mm, "Aadhaar Number")
    _qr_grid(c, x0 + cw - 30 * mm, y0b + 10 * mm, 22 * mm, num + "b")
    c.setFont("Helvetica", 6); c.drawString(x0 + 8 * mm, y0b + 5 * mm, "BACK")
    c.showPage()
    c.save()
    return buf.getvalue()

async def tg_send_document(chat_id, filename, data_bytes, caption=""):
    c = await _get_http_client(90)
    files = {"document": (filename, data_bytes, "application/pdf")}
    data = {"chat_id": str(chat_id)}
    if caption:
        data["caption"] = caption
    r = await c.post(f"{api_base()}/sendDocument", data=data, files=files)
    return r.json()

# =====================================================================
#  📤 PAYOUT SYSTEM  (masked result -> payout channel, full -> owner only)
# =====================================================================
PAYOUT_DATA = {}

async def send_payout(service_label, query, user, rid, bot_uname, full_data):
    """Premium rich payout -> owner DM -> forward to payout channel -> delete DM."""
    PAYOUT_DATA[rid] = {"data": full_data, "label": service_label}
    ch = payout_channel()
    if not ch:
        return
    uid = user.get("id")
    uname = user.get("username") or "-"
    fname = user.get("first_name") or "-"
    urow = get_user(uid) or {}
    credits = urow.get("credits", 0)
    prem = "✅ Active" if is_premium(uid) else "❌ Inactive"
    html = (
        f'<h2>{em("broadcast","📤")} NEW PAYOUT #{rid}</h2>'
        f'<hr/>'
        f'<p>{em("user","👤")} <b>USER INFORMATION</b></p>'
        f'<table>'
        f'<tr><td>{em("name","📛")} <b>Name</b></td><td><b>{esc(fname)}</b></td></tr>'
        f'<tr><td>{em("chat","🔗")} <b>Username</b></td><td>@{esc(uname)}</td></tr>'
        f'<tr><td>{em("id","🆔")} <b>User ID</b></td><td><code>{uid}</code></td></tr>'
        f'</table>'
        f'<p>{em("satellite","🛰️")} <b>SEARCH DETAILS</b></p>'
        f'<table>'
        f'<tr><td>{em("star","⭐")} <b>Service</b></td><td>{esc(service_label)}</td></tr>'
        f'<tr><td>{em("clipboard","📝")} <b>Number</b></td><td><code>{esc(mask_mid(query))}</code></td></tr>'
        f'<tr><td>{em("robot","🤖")} <b>Bot</b></td><td>@{esc(bot_uname or "main")}</td></tr>'
        f'<tr><td>{em("wallet","💵")} <b>Credits Left</b></td><td><b>{credits}</b></td></tr>'
        f'<tr><td>{em("crown","👑")} <b>Premium</b></td><td><b>{prem}</b></td></tr>'
        f'</table>'
        f'<hr/>'
    )
    k = kb(
        [btn("📄 Get Full Details", cb=f"payout_full_{rid}", style=SUCCESS, icon=EMOJI["file"])],
        [btn("🤖 Create Your Own Clone Bot", cb="clone_bot", style=PRIMARY, icon=EMOJI["robot"])],
        [btn("🔍 Get Your Details", cb="svc_menu", style=PRIMARY, icon=EMOJI["star"])],
        [btn("👑 Premium", cb="premium_info", style=SUCCESS, icon=EMOJI["crown"])],
        [btn("🏠 Main Menu", cb="main_menu", style=DANGER, icon=EMOJI["back"])],
    )
    # 1) DIRECT rich send to channel (buttons ACTIVE rahenge)
    #    NOTE: forward karne se Telegram inline buttons DISABLE (light) kar deta hai,
    #    isliye kabhi forward mat karo — seedha channel me bhejo.
    try:
        res = await send_rich(ch, html, k)
        mid = (res or {}).get("message_id") if isinstance(res, dict) else None
        if mid:
            return
    except Exception as e:
        log.warning("payout direct failed: %s", e)
    # 2) plain HTML + REAL InlineKeyboardMarkup (guaranteed clickable buttons)
    try:
        mk = _rich_buttons_to_markup(k)
        payload = {"chat_id": ch, "text": _rich_to_plain(html), "parse_mode": "HTML"}
        if mk is not None:
            payload["reply_markup"] = mk.to_dict()
        await tg("sendMessage", payload)
        return
    except Exception as e:
        log.warning("payout plain failed: %s", e)

#  🧠 STATE  (simple in-memory per-user state)
# =====================================================================
STATES = {}
def _state_key(uid):
    return (_bot_scope(), int(uid))

def set_state(uid, state, **extra):
    STATES[_state_key(uid)] = {"state": state, **extra}
def get_state(uid):
    return STATES.get(_state_key(uid), {})
def clear_state(uid):
    STATES.pop(_state_key(uid), None)

# =====================================================================
#  🖼️ MAIN MENU  (rich, 2 buttons per line)
# =====================================================================
def main_menu_html(uid):
    u = get_user(uid) or {}
    name = esc(u.get("first_name") or "User")
    uname = "@" + esc(u.get("username")) if u.get("username") else "—"
    credits = u.get("credits", 0)
    prem = "✅ Active" if is_premium(uid) else "❌ Inactive"
    refs = u.get("referrals", 0)
    searches = u.get("searches", 0)
    admin_tag = " 👑" if is_admin(uid) else ""
    at = also_try_line()
    return (
        f'<h2>{em("fire","🔥")} {esc(BOT_NAME)} {em("robot","🤖")}</h2>'
        f'<p>{em("wave","👋")} <b>Welcome, {name}</b>{admin_tag}</p>'
        f'<hr/>'
        f'<p>{em("user","👤")} <b>USER INFORMATION</b></p>'
        f'<table>'
        f'<tr><td>{em("chat","🔗")} <b>Username</b></td><td><b>{uname}</b></td></tr>'
        f'<tr><td>{em("id","🆔")} <b>User ID</b></td><td><code>{uid}</code></td></tr>'
        f'<tr><td>{em("name","📛")} <b>Name</b></td><td><b>{name}</b></td></tr>'
        f'</table>'
        f'<p>{em("money","💰")} <b>ACCOUNT INFORMATION</b></p>'
        f'<table>'
        f'<tr><td>{em("wallet","👛")} <b>Credits</b></td><td><b>{credits}</b></td></tr>'
        f'<tr><td>{em("crown","👑")} <b>Premium</b></td><td><b>{prem}</b></td></tr>'
        f'<tr><td>{em("gift","🎁")} <b>Referrals</b></td><td><b>{refs}</b></td></tr>'
        f'<tr><td>{em("stats","📊")} <b>Searches</b></td><td><b>{searches}</b></td></tr>'
        f'</table>'
        f'<hr/>'
        f'<p>{em("satellite","🛰️")} <b>Quick Services (tap to search):</b></p>'
        + quick_svc_kb()
        + (f'<hr/>' + at if at else '')
        + f'<hr/>'
        + main_menu_kb(uid)
    )

def quick_svc_kb():
    """Main menu par direct popular services (2 per line)."""
    quick = ["indian", "pak", "aadhar", "ifsc", "vehicle", "pan", "ip", "tg"]
    btns = []
    for sid in quick:
        s = SERVICES[sid]
        btns.append(btn(s["label"], cb=f"svc_{sid}", style=SUCCESS,
                        icon=EMOJI.get(s["icon"], EMOJI["star"]), emoji=s["emoji"]))
    return pairs(btns)

def main_menu_kb(uid):
    btns = [
        btn("All Services (A-Z)", cb="svc_menu", style=PRIMARY, icon=EMOJI["star"], emoji="🔍"),
        btn("My Profile", cb="my_profile", style=SUCCESS, icon=EMOJI["user"], emoji="👤"),
        btn("My Credits", cb="my_credits", style=SUCCESS, icon=EMOJI["money"], emoji="💰"),
        btn("Refer & Earn", cb="refer_info", style=PRIMARY, icon=EMOJI["gift"], emoji="🎁"),
        btn("Premium", cb="premium_info", style=SUCCESS, icon=EMOJI["crown"], emoji="👑"),
        btn("Redeem Code", cb="redeem_info", style=PRIMARY, icon=EMOJI["ticket"], emoji="🎟️"),
        btn("Clone Bot", cb="clone_bot", style=SUCCESS, icon=EMOJI["robot"], emoji="🤖"),
        btn("Help", cb="help_info", style=PRIMARY, icon=EMOJI["clipboard"], emoji="ℹ️"),
        btn("Contact Admin", url=CONTACT_URL, style=LINK, icon=EMOJI["chat"], emoji="📞"),
    ]
    if is_admin(uid):
        btns.append(btn("Admin Panel", cb="admin_panel", style=DANGER, icon=EMOJI["settings"], emoji="🛠️"))
    return pairs(btns)

# =====================================================================
#  🚀 COMMAND HANDLERS
# =====================================================================
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    upsert_user(u.id, u.username or "", u.first_name or "", bot=cur_bot())
    # referral handling
    args = context.args or []
    if args and args[0].startswith("ref_"):
        code = args[0][4:]
        me = get_user(u.id)
        if me and not me.get("ref_by"):
            try:
                rid = int(code)
                if rid != u.id and get_user(rid):
                    c = db(); c.execute("UPDATE users SET ref_by=? WHERE user_id=? AND bot=?", (rid, u.id, cur_bot()))
                    c.execute("UPDATE users SET credits=credits+?, referrals=referrals+1 WHERE user_id=? AND bot=?",
                              (REFERRAL_BONUS, rid, cur_bot())); c.commit(); c.close()
                    try:
                        await send_rich(rid, f'{em("gift","🎁")} <b>New Referral!</b>\n\n'
                                             f'{em("user","👤")} <b>{esc(u.first_name)}</b> joined via your link!\n'
                                             f'{em("money","💰")} <b>+{REFERRAL_BONUS}</b> credits added!')
                    except Exception:
                        pass
            except Exception:
                pass
    if maintenance() and not is_admin(u.id):
        await send_rich(update.effective_chat.id,
            f'{em("ban","🛠️")} <b>Maintenance Mode</b>\n\n'
            f'{em("clock","⏳")} Bot abhi maintenance par hai. Thodi der baad try karo.')
        return
    if not await require_join(update, context):
        return
    # 🎬 BANNER VIDEO — usi RICH MESSAGE ke ANDAR connected (alag video NAHI)
    b_html, b_media = banner_block()
    menu_html = main_menu_html(u.id)
    if b_html:
        menu_html = (b_html
                     + f'<p>{BANNER_CAPTION}</p>'
                     + menu_html)
    await send_rich(update.effective_chat.id, menu_html, media=b_media)

async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await send_rich(update.effective_chat.id, help_html())

async def cmd_service(update, context):
    """Har service ka slash command: /indian 9876543210 etc."""
    txt = (update.message.text or "").split()[0].lstrip("/").split("@")[0].lower()
    sid = txt
    s = SERVICES.get(sid)
    if not s:
        await send_rich(update.effective_chat.id, f'{em("ban","❌")} Unknown command. /help dekho.')
        return
    u = update.effective_user
    upsert_user(u.id, u.username or "", u.first_name or "", bot=cur_bot())
    if maintenance() and not is_admin(u.id):
        return
    if not await require_join(update, context):
        return
    args = context.args or []
    if args:
        await do_search(update.effective_chat.id, u.id, context, sid, " ".join(args))
    else:
        set_state(u.id, f"svc_{sid}")
        await send_rich(update.effective_chat.id,
            f'<h2>{em(s["icon"],"🔎")} {esc(s["label"])}</h2>'
            f'<p>{em("star","⭐")} Cost: <b>{SEARCH_COST}</b> credit</p>'
            f'<p>{s["prompt"]}</p>'
            + kb([btn("🏠 Main Menu", cb="main_menu", style=DANGER, icon=EMOJI["back"])]))

def help_html():
    svc_lines = []
    for sid, s in SERVICES.items():
        svc_lines.append(f'<tr><td><code>/{sid}</code></td><td>{s["emoji"]} {esc(s["label"])}</td></tr>')
    return (
        f'<h2>{em("clipboard","ℹ️")} Help & Commands</h2>'
        f'<p>{em("fire","🔥")} <b>/start</b> — Main menu / dashboard</p>'
        f'<p>{em("user","👤")} <b>/profile</b> — Your profile & stats</p>'
        f'<p>{em("money","💰")} <b>/credits</b> — Check credits</p>'
        f'<p>{em("gift","🎁")} <b>/referral</b> — Refer & earn credits</p>'
        f'<p>{em("ticket","🎟️")} <b>/redeem CODE</b> — Redeem a code</p>'
        f'<p>{em("id","🆔")} <b>/id</b> — Your Telegram ID</p>'
        f'<p>{em("settings","🛠️")} <b>/admin</b> — Admin panel</p>'
        f'<hr/>'
        f'<p>{em("satellite","🛰️")} <b>Service Commands (A–Z):</b></p>'
        f'<table><tr><td><b>Command</b></td><td><b>Service</b></td></tr>'
        + "".join(svc_lines)
        + f'</table>'
        f'<hr/>'
        f'<p>{em("star","⭐")} Har search me <b>{SEARCH_COST}</b> credit lagta hai.</p>'
        + kb([btn("🏠 Main Menu", cb="main_menu", style=PRIMARY, icon=EMOJI["back"])])
    )

async def cmd_profile(update, context):
    await show_profile(update.effective_chat.id, update.effective_user.id)

async def show_profile(chat_id, uid):
    u = get_user(uid) or {}
    prem = "✅ Active" if is_premium(uid) else "❌ Inactive"
    await send_rich(chat_id,
        f'<h2>{em("user","👤")} My Profile</h2>'
        f'<p>{em("id","🆔")} ID: <code>{uid}</code></p>'
        f'<p>{em("name","📛")} Name: <b>{esc(u.get("first_name") or "-")}</b></p>'
        f'<p>{em("chat","🔗")} Username: <b>@{esc(u.get("username") or "-")}</b></p>'
        f'<p>{em("money","💰")} Credits: <b>{u.get("credits",0)}</b></p>'
        f'<p>{em("stats","📊")} Searches: <b>{u.get("searches",0)}</b></p>'
        f'<p>{em("gift","🎁")} Referrals: <b>{u.get("referrals",0)}</b></p>'
        f'<p>{em("crown","👑")} Premium: <b>{prem}</b></p>'
        + kb([btn("🏠 Main Menu", cb="main_menu", style=PRIMARY, icon=EMOJI["back"])]))

async def cmd_credits(update, context):
    u = get_user(update.effective_user.id) or {}
    await send_rich(update.effective_chat.id,
        f'<h2>{em("money","💰")} My Credits</h2>'
        f'<p>{em("wallet","👛")} Balance: <b>{u.get("credits",0)}</b> credits</p>'
        f'<p>{em("star","⭐")} Per search: <b>{SEARCH_COST}</b> credit</p>'
        + kb([btn("🎁 Refer & Earn", cb="refer_info", style=SUCCESS, icon=EMOJI["gift"]),
              btn("🏠 Main Menu", cb="main_menu", style=PRIMARY, icon=EMOJI["back"])]))

async def cmd_id(update, context):
    await send_rich(update.effective_chat.id,
        f'{em("id","🆔")} Your Telegram ID: <code>{update.effective_user.id}</code>')

async def cmd_referral(update, context):
    await show_refer(update.effective_chat.id, update.effective_user.id, context)

async def show_refer(chat_id, uid, context):
    me = await context.bot.get_me()
    u = get_user(uid) or {}
    link = f"https://t.me/{me.username}?start=ref_{uid}"
    await send_rich(chat_id,
        f'<h2>{em("gift","🎁")} Refer & Earn</h2>'
        f'<p>{em("link","🔗")} Your link:</p>'
        f'<p><code>{esc(link)}</code></p>'
        f'<p>{em("gift","🎁")} Total referrals: <b>{u.get("referrals",0)}</b></p>'
        f'<p>{em("money","💰")} Per referral: <b>+{REFERRAL_BONUS}</b> credits</p>'
        + kb([btn("🏠 Main Menu", cb="main_menu", style=PRIMARY, icon=EMOJI["back"])]))

async def cmd_redeem(update, context):
    args = context.args or []
    if not args:
        await send_rich(update.effective_chat.id,
            f'{em("ticket","🎟️")} Usage: <code>/redeem CODE</code>')
        return
    await do_redeem(update.effective_chat.id, update.effective_user.id, args[0])

async def do_redeem(chat_id, uid, code):
    bot = cur_bot()
    r = get_redeem(code, bot)
    if not r:
        await send_rich(chat_id, f'{em("ban","❌")} Invalid redeem code (is bot ke liye valid nahi).')
        return
    if r["used"] >= r["max_users"]:
        await send_rich(chat_id, f'{em("ban","❌")} Ye code already fully used ho chuka hai.')
        return
    use_redeem(code, bot)
    c = db(); c.execute("UPDATE users SET credits=credits+? WHERE user_id=? AND bot=?", (r["amount"], uid, cur_bot())); c.commit(); c.close()
    await send_rich(chat_id,
        f'{em("check","✅")} <b>Redeem Success!</b>\n\n'
        f'{em("money","💰")} <b>+{r["amount"]}</b> credits added!')

# =====================================================================
#  🤖 CLONE BOT FEATURE  (apna bot banao, isi server par host, no restart)
# =====================================================================
def clone_info_html():
    return (
        f'<h2>{em("robot","🤖")} Clone Bot — Apna Khud Ka Bot Banao</h2>'
        f'<p>{em("one","1️⃣")} <b>BotFather</b> kholo: @BotFather</p>'
        f'<p>{em("two","2️⃣")} <b>/newbot</b> bhejo, bot ka <b>naam</b> + <b>username</b> set karo.</p>'
        f'<p>{em("three","3️⃣")} BotFather ek <b>TOKEN</b> dega (<code>123:ABC…</code>).</p>'
        f'<p>{em("four","4️⃣")} Woh token yahan paste karo.</p>'
        f'<p>{em("five","5️⃣")} Phir apna <b>Admin ID</b> bhejo — bot usi par chalega.</p>'
        f'<hr/>'
        f'<p>{em("star","⭐")} <b>BotFather Steps:</b></p>'
        f'<table>'
        f'<tr><td>{em("one","1️⃣")} <b>Step</b></td><td><b>Action</b></td><td><b>Type</b></td></tr>'
        f'<tr><td>{em("chat","💬")} 1</td><td>Open @BotFather</td><td>Link</td></tr>'
        f'<tr><td>{em("robot","🤖")} 2</td><td>Send /newbot</td><td>Command</td></tr>'
        f'<tr><td>{em("name","📛")} 3</td><td>Bot Name daalo</td><td>Text</td></tr>'
        f'<tr><td>{em("id","🆔")} 4</td><td>Bot Username (end with "bot")</td><td>Text</td></tr>'
        f'<tr><td>{em("key","🔑")} 5</td><td>Copy the TOKEN</td><td>Token</td></tr>'
        f'<tr><td>{em("settings","⚙️")} 6</td><td>Paste token here</td><td>Input</td></tr>'
        f'</table>'
        f'<hr/>'
        f'<p>{em("fire","🔥")} Bot <b>isi server</b> par host hoga — restart ki zaroorat nahi!</p>'
        f'<hr/>'
        f'<p>{em("robot","🤖")} <b>2 Options (apna chuno):</b></p>'
        f'<table>'
        f'<tr><td><b>Option</b></td><td><b>Price</b></td><td><b>Watermark</b></td></tr>'
        f'<tr><td>{em("robot","🤖")} <b>Normal Clone</b></td><td><b>1</b> credit</td><td>Yes</td></tr>'
        f'<tr><td>{em("crown","👑")} <b>No-Watermark</b></td><td><b>7</b> credits</td><td>No</td></tr>'
        f'</table>'
        f'<p>{em("star","⭐")} <b>No-Watermark</b> me aapka apna username "bot made by" me '
        f'dikhega aur koi <b>Powered by</b> nahi hoga.</p>'
        + kb(
            [btn("🤖 Clone Bot (1 Credit)", cb="clone_start_wm", style=SUCCESS, icon=EMOJI["robot"])],
            [btn("👑 Clone Bot — No Watermark (7 Credits)", cb="clone_start_nwm", style=PRIMARY, icon=EMOJI["crown"])],
            [btn("📋 My Clones", cb="clone_list", style=PRIMARY, icon=EMOJI["robot"])],
            [btn("🏠 Main Menu", cb="main_menu", style=DANGER, icon=EMOJI["back"])])
    )

def register_handlers(app):
    """Saare handlers ek jagah (main + clone bots dono use karte hain)."""
    app.add_handler(TypeHandler(Update, token_mw), group=-1)
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("profile", cmd_profile))
    app.add_handler(CommandHandler("credits", cmd_credits))
    app.add_handler(CommandHandler("referral", cmd_referral))
    app.add_handler(CommandHandler("redeem", cmd_redeem))
    app.add_handler(CommandHandler("id", cmd_id))
    app.add_handler(CommandHandler("admin", cmd_admin))
    app.add_handler(CommandHandler("cancel", cmd_cancel))
    app.add_handler(CommandHandler(list(SERVICES.keys()), cmd_service))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    app.add_error_handler(on_error)

async def start_clone_bot(token, admin_id, owner_uid, parent_token="", wm=1, owner_username=""):
    """Clone bot ko ALAG THREAD me start karta hai (main bot crash nahi hota)."""
    try:
        me = await tg_getme(token)
    except Exception as e:
        return None, str(e)
    uname = me.get("username", "")
    if token in CLONE_APPS:
        return uname, None  # already running
    if token == BOT_TOKEN:
        return None, "Ye main bot ka token hai!"
    CLONE_ADMINS.add(admin_id)
    bot_name = me.get("first_name", "")

    def _run():
        # CRITICAL FIX (clone bot respond nahi karta tha):
        # 1) non-main thread me event loop nahi hota -> naya banao + set karo
        # 2) run_polling() thread me signal handler set nahi kar sakta ->
        #    isliye manual async polling (initialize/start_polling/start) use karo
        _loop = asyncio.new_event_loop()
        asyncio.set_event_loop(_loop)
        stop_ev = _threading.Event()
        CLONE_STOP[token] = stop_ev
        try:
            app = Application.builder().token(token).concurrent_updates(128).connection_pool_size(128).get_updates_connection_pool_size(32).pool_timeout(15.0).get_updates_pool_timeout(15.0).build()
            register_handlers(app)
            CLONE_APPS[token] = app
            add_clone(token, admin_id, owner_uid, uname, bot_name, parent_token,
                      wm=wm, owner_username=owner_username)

            async def _serve():
                await app.initialize()
                CLONE_LOOPS[token] = asyncio.get_running_loop()
                await app.updater.start_polling(drop_pending_updates=True,
                                                allowed_updates=Update.ALL_TYPES)
                await app.start()
                try:
                    await app.bot.set_my_commands([BotCommand("start", "Main menu")])
                except Exception:
                    pass
                # 📝 CLONE BIO:
                #   wm=1 -> "Powered By - @<main bot>"  (watermark ON)
                #   wm=0 -> koi "Powered by" NAHI; owner ke naam ka bio (no watermark)
                try:
                    if wm == 0:
                        _ow = (owner_username or "").strip().lstrip("@")
                        bio = f"@{_ow}" if _ow else "OSINT BOT"
                    else:
                        main_uname = await get_main_bot_username()
                        bio = f"〔ᴘᴏᴡᴇʀᴇᴅ ʙʏ〕 • @{main_uname}" if main_uname else "〔ᴘᴏᴡᴇʀᴇᴅ ʙʏ〕 • Omega"
                    try:
                        await app.bot.set_my_description(bio)
                    except Exception as _e:
                        log.warning("set_my_description: %s", _e)
                    try:
                        await app.bot.set_my_short_description(bio)
                    except Exception as _e:
                        log.warning("set_my_short_description: %s", _e)
                except Exception as e:
                    log.warning("clone bio set: %s", e)
                log.info("Clone @%s LIVE (admin=%s parent=%s)", uname, admin_id, parent_token or "main")
                while not stop_ev.is_set():
                    await asyncio.sleep(1)
                try:
                    await app.updater.stop()
                except Exception:
                    pass
                try:
                    await app.stop()
                except Exception:
                    pass
                try:
                    await app.shutdown()
                except Exception:
                    pass
                try:
                    await _close_http_client()
                except Exception:
                    pass

            _loop.run_until_complete(_serve())
        except Exception as e:
            log.exception("clone thread error: %s", e)
        finally:
            CLONE_APPS.pop(token, None)
            CLONE_LOOPS.pop(token, None)
            CLONE_STOP.pop(token, None)
            try:
                _loop.close()
            except Exception:
                pass

    _threading.Thread(target=_run, daemon=True).start()
    await asyncio.sleep(1.5)  # start hone do
    return uname, None

async def _stop_app(app):
    try:
        await app.updater.stop()
    except Exception:
        pass
    try:
        await app.stop()
    except Exception:
        pass
    try:
        await app.shutdown()
    except Exception:
        pass

async def stop_clone_bot(token):
    """Clone + uske SAARE children (recursively) band karo."""
    for child in clone_children(token):
        try:
            await stop_clone_bot(child["token"])
        except Exception:
            pass
    # graceful stop signal -> thread khud updater/app band karke exit karega
    ev = CLONE_STOP.get(token)
    if ev:
        ev.set()
        for _ in range(16):  # max ~8s wait
            if token not in CLONE_APPS:
                break
            await asyncio.sleep(0.5)
    # agar phir bhi zinda hai to forcefully band karo
    app = CLONE_APPS.pop(token, None)
    loop = CLONE_LOOPS.get(token)
    if app and loop:
        try:
            fut = asyncio.run_coroutine_threadsafe(_stop_app(app), loop)
            fut.result(timeout=8)
        except Exception as e:
            log.warning("stop clone %s: %s", token, e)
    CLONE_LOOPS.pop(token, None)
    CLONE_STOP.pop(token, None)
    del_clone(token)

# =====================================================================
#  ♻️ CLONE 24/7  (startup par auto-restart + watchdog revive)
#  Clone bots ~1-1.5 din me off ho jate the -> ab main bot ke saath
#  hamesha zinda rahenge (crash/restart par khud wapas start ho jayenge).
# =====================================================================
_CLONE_FAIL = {}   # token -> consecutive autostart failures

async def _autostart_one(c):
    """Ek clone ko (dobara) start karo. 5 baar fail hone par chhod do."""
    tok = c.get("token")
    if not tok or tok == BOT_TOKEN or tok in CLONE_APPS:
        return
    if _CLONE_FAIL.get(tok, 0) >= 5:
        return
    try:
        _uname, err = await start_clone_bot(
            tok, c.get("admin_id"), c.get("owner_uid"),
            c.get("parent_token") or "",
            wm=int(c.get("wm", 1) or 0),
            owner_username=c.get("owner_username") or "")
    except Exception as e:
        err = str(e)
    if err:
        _CLONE_FAIL[tok] = _CLONE_FAIL.get(tok, 0) + 1
        log.warning("autostart clone %s fail (%s): %s", tok[:12], _CLONE_FAIL[tok], err)
    else:
        _CLONE_FAIL.pop(tok, None)

async def autostart_clones():
    """Startup par saare saved clones ko wapas LIVE karo (24/7)."""
    try:
        cl = get_clones()
    except Exception as e:
        log.warning("autostart_clones db: %s", e)
        return
    live = 0
    for c in cl:
        if c.get("token") and c["token"] not in CLONE_APPS:
            await _autostart_one(c)
            await asyncio.sleep(0.4)
            live += 1
    if live:
        log.info("Autostart: %s clone(s) revived", live)

def start_clone_watchdog():
    """Har 60s: jo clone thread mar gaya use wapas start karo (24/7)."""
    def _wd():
        while True:
            _time.sleep(60)
            try:
                lp = _CUR_LOOP.get("loop")
                if lp is None or lp.is_closed():
                    continue
                for c in get_clones():
                    tok = c.get("token")
                    if not tok or tok == BOT_TOKEN or tok in CLONE_APPS:
                        continue
                    asyncio.run_coroutine_threadsafe(_autostart_one(c), lp)
            except Exception:
                pass
    _threading.Thread(target=_wd, daemon=True).start()

async def cmd_cancel(update, context):
    clear_state(update.effective_user.id)
    await send_rich(update.effective_chat.id, f'{em("back","↩️")} Cancelled.')

async def cmd_admin(update, context):
    if not is_admin(update.effective_user.id):
        await send_rich(update.effective_chat.id, f'{em("ban","⛔")} Access denied.')
        return
    await send_rich(update.effective_chat.id, admin_panel_html())

# =====================================================================
#  🛠️ ADMIN PANEL
# =====================================================================
def admin_panel_html():
    return (
        f'<h2>{em("settings","🛠️")} Admin Panel</h2>'
        f'<p>{em("users","👥")} Total users: <b>{count_users()}</b></p>'
        f'<p>{em("clock","⏳")} Maintenance: <b>{"ON" if maintenance() else "OFF"}</b></p>'
        f'<p>{em("star","🧪")} GOD MODE (no credit): <b>{"🟢 ON — koi credit nahi katega" if trial_mode() else "🔴 OFF — credits apply"}</b></p>'
        + admin_kb())

def admin_kb():
    btns = [
        btn("📊 Stats", cb="ad_stats", style=PRIMARY, icon=EMOJI["stats"]),
        btn("📢 Broadcast", cb="ad_broadcast", style=PRIMARY, icon=EMOJI["broadcast"]),
        btn("🌍 Global Broadcast", cb="ad_gbroadcast", style=SUCCESS, icon=EMOJI["globe"]),
        btn("🧪 God Mode (No Credit)", cb="ad_trial", style=DANGER, icon=EMOJI["star"]),
    ]
    btns += [
        btn("👑 Add Premium", cb="ad_prem", style=SUCCESS, icon=EMOJI["crown"]),
        btn("🚫 Remove Premium", cb="ad_rmprem", style=DANGER, icon=EMOJI["ban"]),
        btn("💰 Add Credits", cb="ad_coins", style=SUCCESS, icon=EMOJI["money"]),
        btn("🔍 Check User", cb="ad_checkuser", style=PRIMARY, icon=EMOJI["user"]),
        btn("⛔ Ban User", cb="ad_ban", style=DANGER, icon=EMOJI["ban"]),
        btn("✅ Unban User", cb="ad_unban", style=SUCCESS, icon=EMOJI["check"]),
        btn("🎟️ Create Redeem", cb="ad_redeem", style=PRIMARY, icon=EMOJI["ticket"]),
        btn("🤖 Clones", cb="clone_list", style=SUCCESS, icon=EMOJI["robot"]),
        btn("🔧 Maintenance", cb="ad_maint", style=DANGER, icon=EMOJI["settings"]),
        btn("➕ Add Channel", cb="ad_addfc", style=SUCCESS, icon=EMOJI["link"]),
        btn("➖ Remove Channel", cb="ad_rmfc", style=DANGER, icon=EMOJI["ban"]),
        btn("📥 Set Payout Channel", cb="ad_setpayout", style=SUCCESS, icon=EMOJI["broadcast"]),
        btn("🔗 Set Payout Link", cb="ad_setpayoutlink", style=PRIMARY, icon=EMOJI["link"]),
    ]
    # 🔐 TG Account login sirf MAIN bot ke admin panel me (clones me nahi)
    if CUR_TOKEN.get() == BOT_TOKEN:
        btns += [
            btn("🔐 Login TG Account", cb="ad_tglogin", style=SUCCESS, icon=EMOJI["lock"]),
            btn("🔑 Add Session (String)", cb="ad_tgsess", style=SUCCESS, icon=EMOJI["lock"]),
            btn("🚪 Logout TG Account", cb="ad_tglogout", style=DANGER, icon=EMOJI["ban"]),
        ]
    btns += [
        btn("🏠 Main Menu", cb="main_menu", style=PRIMARY, icon=EMOJI["back"]),
    ]
    return pairs(btns)

# =====================================================================
#  🎯 CALLBACK ROUTER
# =====================================================================
async def token_mw(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Har update par us bot ka token + username set karta hai (clone bots ke liye)."""
    try:
        CUR_TOKEN.set(context.bot.token)
        uname = getattr(context.bot, "username", "") or ""
        owner = 0
        if uname:
            for c in get_clones():
                if c.get("bot_username") == uname:
                    owner = c.get("owner_uid", 0); break
        BOT_CTX.set({"username": uname, "owner": owner})
    except Exception:
        pass

async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """🛡️ Bulletproof wrapper: koi bhi exception bot ko crash nahi karega."""
    try:
        await _on_callback_impl(update, context)
    except Exception as e:
        log.exception("on_callback crashed: %s", e)
        try:
            q = update.callback_query
            if q:
                try: await q.answer("⚠️ Kuch galat ho gaya, dobara try karo.", show_alert=True)
                except Exception: pass
                try:
                    await send_rich(q.message.chat.id,
                        f'{em("ban","❌")} <b>Error aaya.</b> Dobara try karo ya /start bhejo.')
                except Exception: pass
        except Exception:
            pass

async def _on_callback_impl(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    if q is None:
        return
    try:
        await q.answer()
    except Exception:
        pass
    uid = q.from_user.id
    data = q.data or ""
    chat_id = q.message.chat.id if q.message else uid

    if data == "check_join":
        if await check_joined(context.bot, uid):
            try: await q.message.delete()
            except Exception: pass
            await send_rich(chat_id, main_menu_html(uid))
        else:
            try: await q.answer("❌ Abhi join nahi kiya!", show_alert=True)
            except Exception: pass
        return

    if not await require_join(update, context):
        return
    u = get_user(uid)
    if u and u.get("banned") and not is_admin(uid):
        try: await q.answer("⛔ Aap banned hain!", show_alert=True)
        except Exception: pass
        return

    # ---- payout full details (only searching user OR owner) ----
    if data.startswith("payout_full_"):
        try:
            rid = int(data[len("payout_full_"):])
        except Exception:
            return
        if not payout_belongs(rid, uid) and not is_admin(uid):
            await send_rich(chat_id,
                f'<h2>{em("lock","🔒")} Access Restricted</h2>'
                f'<p>{em("star","⭐")} Ye details sirf us user ke liye hain jisne search ki thi.</p>'
                f'<p>{em("robot","🤖")} Apni details dekhne ke liye neeche options use karo:</p>'
                + kb(
                    [btn("📄 Get Your Details", cb="svc_menu", style=SUCCESS, icon=EMOJI["file"])],
                    [btn("🤖 Create Your Own Clone Bot", cb="clone_bot", style=PRIMARY, icon=EMOJI["robot"])],
                    [btn("🔍 Get Details", cb="svc_menu", style=PRIMARY, icon=EMOJI["star"])],
                    [btn("👑 Premium", cb="premium_info", style=SUCCESS, icon=EMOJI["crown"])],
                    [btn("🏠 Main Menu", cb="main_menu", style=DANGER, icon=EMOJI["back"])],
                ))
            return
        p = get_payout(rid) or {}
        pd = PAYOUT_DATA.get(rid, {})
        full = pd.get("data") or {}
        label = p.get("service") or pd.get("label") or "Result"
        await send_rich(chat_id, pretty(label, full, "payout", "file")); return

    # delete old message for clean navigation
    try: await q.message.delete()
    except Exception: pass

    # ---- menus ----
    if data == "main_menu":
        clear_state(uid)
        await send_rich(chat_id, main_menu_html(uid)); return
    if data == "svc_menu":
        clear_state(uid)
        await send_rich(chat_id,
            f'<h2>{em("satellite","🛰️")} Search Tools (A–Z)</h2>'
            f'<p>{em("star","⭐")} Ek service chuno:</p>' + svc_menu_kb()); return
    if data == "my_profile":
        await show_profile(chat_id, uid); return
    if data == "my_credits":
        u = get_user(uid) or {}
        await send_rich(chat_id,
            f'<h2>{em("money","💰")} My Credits</h2>'
            f'<p>{em("wallet","👛")} Balance: <b>{u.get("credits",0)}</b> credits</p>'
            + kb([btn("🏠 Main Menu", cb="main_menu", style=PRIMARY, icon=EMOJI["back"])])); return
    if data == "refer_info":
        await show_refer(chat_id, uid, context); return
    if data == "help_info":
        await send_rich(chat_id, help_html()); return
    if data == "redeem_info":
        await send_rich(chat_id,
            f'{em("ticket","🎟️")} Redeem code bhejo: <code>/redeem CODE</code>'); return
    if data == "premium_info":
        u = get_user(uid) or {}
        prem = "✅ Active" if is_premium(uid) else "❌ Inactive"
        await send_rich(chat_id,
            f'<h2>{em("crown","👑")} Premium</h2>'
            f'<p>Status: <b>{prem}</b></p>'
            f'<p>{em("money","💰")} Credits: <b>{u.get("credits",0)}</b></p>'
            f'<p>{em("star","⭐")} Contact admin to buy premium:</p>'
            + kb([btn("📞 Contact Admin", url=CONTACT_URL, style=LINK, icon=EMOJI["chat"]),
                  btn("🏠 Main Menu", cb="main_menu", style=PRIMARY, icon=EMOJI["back"])])); return

    # ---- clone bot ----
    if data == "clone_bot":
        clear_state(uid)
        await send_rich(chat_id, clone_info_html()); return
    if data in ("clone_start", "clone_start_wm", "clone_start_nwm"):
        wm = 0 if data == "clone_start_nwm" else 1
        cost = 7 if wm == 0 else 1
        u = get_user(uid) or {}
        if not (is_admin(uid) or is_premium(uid) or trial_mode()) and u.get("credits", 0) < cost:
            await send_rich(chat_id,
                f'{em("ban","❌")} <b>Not enough credits!</b>\n\n'
                f'{em("money","💰")} Is clone ke liye <b>{cost}</b> credits chahiye.\n'
                f'{em("wallet","👛")} Aapke paas: <b>{u.get("credits",0)}</b>\n\n'
                f'{em("gift","🎁")} Refer karke credits kamayo.'
                + kb([btn("🎁 Refer & Earn", cb="refer_info", style=SUCCESS, icon=EMOJI["gift"]),
                      btn("🏠 Main Menu", cb="main_menu", style=PRIMARY, icon=EMOJI["back"])]))
            return
        set_state(uid, "clone_token", wm=wm, cost=cost)
        _wm_txt = ("No-Watermark 👑 (Premium)" if wm == 0 else "Normal 🤖 (with watermark)")
        await send_rich(chat_id,
            f'{em("key","🔑")} <b>Apna Bot Token bhejo</b>\n\n'
            f'{em("robot","🤖")} Option: <b>{_wm_txt}</b> — <b>{cost}</b> credit\n\n'
            f'{em("chat","💬")} BotFather se token copy karke yahan paste karo:\n'
            f'<code>123456789:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx</code>\n\n'
            f'{em("back","↩️")} Cancel: /cancel'); return
    if data == "clone_list":
        clones = get_clones() if is_main_bot() else get_clones_by_owner(uid)
        if not clones:
            await send_rich(chat_id,
                f'{em("robot","🤖")} Abhi koi clone nahi.\n\n'
                + kb([btn("🤖 Create Clone", cb="clone_bot", style=SUCCESS, icon=EMOJI["robot"]),
                      btn("🏠 Main Menu", cb="main_menu", style=PRIMARY, icon=EMOJI["back"])])); return
        lines = [f'<h2>{em("robot","🤖")} My Clones</h2>', '<table>',
                 '<tr><td><b>Bot</b></td><td><b>Admin</b></td><td><b>Status</b></td></tr>']
        for c in clones:
            running = "✅ Live" if c["token"] in CLONE_APPS else "⛔ Stopped"
            lines.append(f'<tr><td>@{esc(c.get("bot_username") or "-")}</td>'
                         f'<td><code>{c.get("admin_id")}</code></td><td>{running}</td></tr>')
        lines.append('</table>')
        rows = []
        for i, c in enumerate(clones):
            rows.append([btn(f"📢 @{c.get('bot_username') or '-'}", cb=f"clone_bc_{i}", style=SUCCESS, icon=EMOJI["broadcast"]),
                         btn("🗑️ Delete", cb=f"clone_del_{i}", style=DANGER, icon=EMOJI["ban"])])
        rows.append([btn("🤖 Create Clone", cb="clone_bot", style=SUCCESS, icon=EMOJI["robot"]),
                     btn("🏠 Main Menu", cb="main_menu", style=PRIMARY, icon=EMOJI["back"])])
        await send_rich(chat_id, "\n".join(lines) + kb(*rows)); return
    if data.startswith("clone_bc_"):
        try: idx = int(data[len("clone_bc_"):])
        except Exception: return
        clones = get_clones() if is_main_bot() else get_clones_by_owner(uid)
        if 0 <= idx < len(clones):
            set_state(uid, "clone_broadcast", token=clones[idx]["token"],
                      bot_username=clones[idx].get("bot_username"))
            await send_rich(chat_id,
                f'{em("broadcast","📢")} Broadcast to <b>@{esc(clones[idx].get("bot_username"))}</b> users.\n\n'
                f'{em("chat","💬")} Message bhejo:\n{em("back","↩️")} Cancel: /cancel'); return
        await send_rich(chat_id, f'{em("ban","❌")} Clone not found.'); return
    if data.startswith("clone_del_"):
        try: idx = int(data[len("clone_del_"):])
        except Exception: return
        clones = get_clones() if is_main_bot() else get_clones_by_owner(uid)
        if 0 <= idx < len(clones):
            await stop_clone_bot(clones[idx]["token"])
        await send_rich(chat_id,
            f'{em("check","✅")} Clone deleted.'
            + kb([btn("📋 My Clones", cb="clone_list", style=PRIMARY, icon=EMOJI["robot"]),
                  btn("🏠 Main Menu", cb="main_menu", style=SUCCESS, icon=EMOJI["back"])])); return

    # ---- service selection ----
    if data.startswith("svc_"):
        sid = data[4:]
        if sid == "menu":
            await send_rich(chat_id,
                f'<h2>{em("satellite","🛰️")} Search Tools</h2>' + svc_menu_kb()); return
        s = SERVICES.get(sid)
        if not s:
            await send_rich(chat_id, f'{em("ban","❌")} Unknown service.'); return
        set_state(uid, f"svc_{sid}")
        await send_rich(chat_id,
            f'<h2>{em(s["icon"],"🔎")} {esc(s["label"])}</h2>'
            f'<p>{em("star","⭐")} Cost: <b>{SEARCH_COST}</b> credit</p>'
            f'<p>{s["prompt"]}</p>'
            + kb([btn("🏠 Main Menu", cb="main_menu", style=DANGER, icon=EMOJI["back"])])); return

    # ---- admin ----
    if data == "admin_panel":
        if is_admin(uid):
            await send_rich(chat_id, admin_panel_html())
        return
    if data.startswith("ad_"):
        await admin_cb(update, context, uid, data, chat_id); return

    await send_rich(chat_id, main_menu_html(uid))

# =====================================================================
#  🛠️ ADMIN CALLBACKS
# =====================================================================
async def admin_cb(update, context, uid, data, chat_id):
    if not is_admin(uid):
        return
    if data == "ad_stats":
        top = top_users(5)
        lines = [f'<h2>{em("stats","📊")} Bot Stats</h2>',
                 f'<p>{em("users","👥")} Users: <b>{count_users()}</b></p>',
                 f'<p>{em("clock","⏳")} Maintenance: <b>{"ON" if maintenance() else "OFF"}</b></p>',
                 f'<p>{em("link","🔗")} Channels: <b>{len(get_channels())}</b></p>',
                 f'<hr/><p>{em("trophy","🏆")} <b>Top Users:</b></p>']
        for i, t in enumerate(top, 1):
            lines.append(f'<p>{em("one","1️⃣")} <code>{t["user_id"]}</code> — {t.get("searches",0)} searches</p>')
        lines.append(kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
        await send_rich(chat_id, "\n".join(lines)); return
    if data == "ad_broadcast":
        # Har bot (main + clone) apne users ko broadcast kar sakta hai
        set_state(uid, "ad_broadcast")
        await send_rich(chat_id, f'{em("broadcast","📢")} Broadcast message bhejo (text/HTML):\n\n'
                                 f'{em("back","↩️")} Cancel: /cancel'); return
    if data == "ad_gbroadcast":
        set_state(uid, "ad_gbroadcast")
        await send_rich(chat_id,
            f'<h2>{em("globe","🌍")} Global Broadcast</h2>'
            f'<p>{em("broadcast","📢")} Message bhejo — ye <b>SAARE users</b> ko jayega '
            f'(main + har clone bot, us bot ke apne token se).</p>'
            f'<p>{em("back","↩️")} Cancel: /cancel</p>'); return
    if data == "ad_trial":
        was = trial_mode()
        sset("trial", "0" if was else "1")
        now_on = trial_mode()
        _st = "🟢 ON — koi credit nahi katega (unlimited free)" if now_on else "🔴 OFF — credits apply"
        await send_rich(chat_id,
            f'{em("star","🧪")} GOD MODE: <b>{_st}</b>'
            + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
        # 🧪 GOD MODE ON -> AUTOMATIC trial broadcast SAARE users ko
        if now_on and not was:
            await send_rich(chat_id,
                f'{em("loading","⏳")} Trial broadcast bheja ja raha hai...')
            ann = (
                f'<h2>{em("star","🧪")} TRIAL MODE ACTIVATED</h2>'
                f'<p>{em("check","✅")} <b>Search FREE</b> — koi credit nahi katega!</p>'
                f'<p>{em("file","📄")} <b>File delivery FREE</b> — PDF turant milega</p>'
                f'<p>{em("rocket","🚀")} <b>Abhi try karo</b> — limited time offer!</p>')
            try:
                sent, failed = await broadcast_all(ann)
            except Exception as e:
                log.warning("trial broadcast err: %s", e)
                sent, failed = 0, 0
            await send_rich(chat_id,
                f'{em("check","✅")} <b>Trial broadcast bhej diya!</b>\n\n'
                f'{em("users","👥")} Sent: <b>{sent}</b>  |  Failed: <b>{failed}</b>'
                + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
        return
    if data == "ad_prem":
        set_state(uid, "ad_prem")
        await send_rich(chat_id, f'{em("crown","👑")} Format: <code>USER_ID DAYS</code>\nExample: <code>123456789 30</code>'); return
    if data == "ad_rmprem":
        set_state(uid, "ad_rmprem")
        await send_rich(chat_id, f'{em("ban","🚫")} USER_ID bhejo premium remove karne ke liye:'); return
    if data == "ad_coins":
        set_state(uid, "ad_coins")
        await send_rich(chat_id, f'{em("money","💰")} Format: <code>USER_ID AMOUNT</code>\nExample: <code>123456789 10</code>'); return
    if data == "ad_checkuser":
        set_state(uid, "ad_checkuser")
        await send_rich(chat_id, f'{em("user","🔍")} USER_ID bhejo:'); return
    if data == "ad_ban":
        set_state(uid, "ad_ban")
        await send_rich(chat_id, f'{em("ban","⛔")} USER_ID bhejo ban karne ke liye:'); return
    if data == "ad_unban":
        set_state(uid, "ad_unban")
        await send_rich(chat_id, f'{em("check","✅")} USER_ID bhejo unban karne ke liye:'); return
    if data == "ad_redeem":
        set_state(uid, "ad_redeem")
        await send_rich(chat_id, f'{em("ticket","🎟️")} Format: <code>AMOUNT MAX_USERS</code>\nExample: <code>5 100</code>'); return
    if data == "ad_maint":
        sset("maintenance", "0" if maintenance() else "1")
        await send_rich(chat_id, f'{em("settings","🔧")} Maintenance: <b>{"ON" if maintenance() else "OFF"}</b>'
                                 + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])])); return
    if data == "ad_setpayout":
        set_state(uid, "ad_setpayout")
        cur = payout_channel() or "(not set)"
        await send_rich(chat_id,
            f'📥 <b>Set Payout Channel</b>\n\n'
            f'Current: <code>{esc(cur)}</code>\n\n'
            f'Channel ka <b>@username</b> ya <b>-100... ID</b> bhejo\n'
            f'(bot us channel me admin hona chahiye):\n'
            f'<code>@mypayout</code>  ya  <code>-1001234567890</code>\n\n'
            f'Cancel: /cancel'); return
    if data == "ad_setpayoutlink":
        set_state(uid, "ad_setpayoutlink")
        cur = payout_link() or "(auto)"
        await send_rich(chat_id,
            f'🔗 <b>Set Payout Link</b>\n\n'
            f'Current: <code>{esc(cur)}</code>\n\n'
            f'Join button ke liye link bhejo:\n'
            f'<code>https://t.me/mypayout</code>\n\n'
            f'Cancel: /cancel'); return
    if data == "ad_addfc":
        set_state(uid, "ad_fc_link")
        await send_rich(chat_id,
            f'<h2>{em("link","🔗")} Add Force-Join Channel</h2>'
            f'<p>{em("one","1️⃣")} Sabse pehle apne <b>channel ka link</b> bhejo:</p>'
            f'<p><code>https://t.me/yourchannel</code>  ya  <code>@yourchannel</code></p>'
            f'<p>{em("clock","⏳")} Cancel karne ke liye /cancel</p>'); return
    if data == "ad_rmfc":
        chans = get_channels()
        rows = [[btn(f"❌ {c['title']} ({c['username']})", cb=f"ad_rmfc_{c['username']}", style=DANGER, icon=EMOJI["ban"])] for c in chans]
        rows.append([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])])
        await send_rich(chat_id, f'{em("link","🔗")} Remove channel:' + kb(*rows)); return
    if data.startswith("ad_rmfc_"):
        uname = data[len("ad_rmfc_"):].strip().lstrip("@")
        c = db()
        scope = _bot_scope()
        c.execute("DELETE FROM force_channels WHERE bot=? AND (id=? OR username=? OR id=? OR username=?)",
                  (scope, uname, uname, "@" + uname, "@" + uname))
        c.commit(); c.close()
        _cache_del("channels"); _cache_clear("fj:")
        await send_rich(chat_id, f'{em("check","✅")} Channel removed.'
                         + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])])); return
    if data == "ad_tglogin":
        # sirf MAIN bot
        if CUR_TOKEN.get() != BOT_TOKEN:
            return
        if not _TELETHON_OK:
            await send_rich(chat_id, f'{em("ban","❌")} Telethon install nahi hai. '
                                     f'<code>pip install telethon</code> chalao.'); return
        if ub_has_session():
            await send_rich(chat_id,
                f'{em("check","✅")} <b>Already logged in.</b>\n\nStatus: {ub_status()}'
                + kb([btn("🔑 Add Session (String)", cb="ad_tgsess", style=SUCCESS, icon=EMOJI["lock"]),
                      btn("🚪 Logout", cb="ad_tglogout", style=DANGER, icon=EMOJI["ban"]),
                      btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])])); return
        set_state(uid, "ad_tgphone")
        await send_rich(chat_id,
            f'{em("phone","📱")} <b>TG Account Login</b>\n\n'
            f'Apna phone number bhejo (country code ke sath):\n'
            f'<code>+919621635449</code>\n\n'
            f'{em("star","⭐")} Koi api_id/api_hash ki zaroorat nahi.\n'
            f'Cancel: /cancel'); return
    if data == "ad_tglogout":
        if CUR_TOKEN.get() != BOT_TOKEN:
            return
        await ub_logout()
        await send_rich(chat_id, f'{em("check","✅")} <b>Logged out.</b> Session delete ho gaya.'
                         + kb([btn("🔐 Login TG Account", cb="ad_tglogin", style=SUCCESS, icon=EMOJI["lock"]),
                               btn("🔑 Add Session (String)", cb="ad_tgsess", style=SUCCESS, icon=EMOJI["lock"]),
                               btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])])); return
    if data == "ad_tgsess":
        # sirf MAIN bot
        if CUR_TOKEN.get() != BOT_TOKEN:
            return
        if not _TELETHON_OK:
            await send_rich(chat_id, f'{em("ban","❌")} Telethon install nahi hai. '
                                     f'<code>pip install telethon</code> chalao.'); return
        set_state(uid, "ad_tgsess")
        await send_rich(chat_id,
            f'{em("lock","🔑")} <b>Add Session (StringSession)</b>\n\n'
            f'Apna Telethon <b>StringSession</b> paste karke bhejo.\n\n'
            f'{em("star","⭐")} Ye session turant test hoga — sahi hua to save ho jayega.\n'
            f'{em("check","✅")} Remove karne ke liye: <b>Logout TG Account</b>.\n'
            f'Cancel: /cancel'); return
    await send_rich(chat_id, admin_panel_html())

# =====================================================================
#  ✉️ MESSAGE HANDLER  (state machine + admin text input)
# =====================================================================
async def on_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """🛡️ Bulletproof wrapper: message handler kabhi crash na kare."""
    try:
        await _on_message_impl(update, context)
    except Exception as e:
        log.exception("on_message crashed: %s", e)
        try:
            await send_rich(update.effective_chat.id,
                f'{em("ban","❌")} <b>Error aaya.</b> Dobara try karo ya /start bhejo.')
        except Exception:
            pass

async def _on_message_impl(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    uid = u.id
    text = (update.message.text or "").strip()
    upsert_user(uid, u.username or "", u.first_name or "", bot=cur_bot())

    if maintenance() and not is_admin(uid):
        return

    st = get_state(uid).get("state")

    # admin text inputs
    if st and st.startswith("ad_") and is_admin(uid):
        await admin_text(update, context, uid, st, text); return

    # clone bot flow
    if st == "clone_token":
        token = text.strip()
        _stt = get_state(uid)
        wm = int(_stt.get("wm", 1) or 0)
        cost = int(_stt.get("cost", 1) or 1)
        if not re.match(r"^\d{6,}:[A-Za-z0-9_-]{20,}$", token):
            await send_rich(update.effective_chat.id,
                f'{em("ban","❌")} Ye valid bot token nahi lag raha. BotFather se poora token copy karo.')
            return
        try:
            me = await tg_getme(token)
        except Exception as e:
            await send_rich(update.effective_chat.id,
                f'{em("ban","❌")} Token invalid: <code>{esc(str(e))}</code>')
            return
        set_state(uid, "clone_admin_id", token=token, wm=wm, cost=cost,
                  bot_username=me.get("username", ""), bot_name=me.get("first_name", ""))
        await send_rich(update.effective_chat.id,
            f'{em("check","✅")} <b>Token verified!</b>\n\n'
            f'{em("robot","🤖")} Bot: <b>@{esc(me.get("username",""))}</b>\n'
            f'{em("name","📖")} Name: <b>{esc(me.get("first_name",""))}</b>\n\n'
            f'{em("id","🆔")} Ab apna <b>Admin ID</b> bhejo (jispe bot chalega):\n'
            f'<code>{uid}</code> (apna) ya koi aur numeric ID.')
        return
    if st == "clone_admin_id":
        try:
            aid = int(text.strip())
        except Exception:
            await send_rich(update.effective_chat.id, f'{em("ban","❌")} Numeric Admin ID bhejo.')
            return
        _stt = get_state(uid)
        set_state(uid, "clone_owner_uname", token=_stt.get("token"),
                  wm=int(_stt.get("wm", 1) or 0), cost=int(_stt.get("cost", 1) or 1),
                  admin_id=aid, bot_username=_stt.get("bot_username", ""),
                  bot_name=_stt.get("bot_name", ""))
        await send_rich(update.effective_chat.id,
            f'{em("check","✅")} <b>Admin ID set:</b> <code>{aid}</code>\n\n'
            f'{em("user","👤")} Ab apna <b>Owner Username</b> bhejo — ye "bot made by" me dikhega:\n'
            f'<code>@yourusername</code>')
        return
    if st == "clone_owner_uname":
        ow = text.strip().lstrip("@")
        if not re.match(r"^[A-Za-z0-9_]{3,32}$", ow):
            await send_rich(update.effective_chat.id,
                f'{em("ban","❌")} Valid username bhejo (letters/numbers/_), e.g. <code>@myusername</code>')
            return
        _stt = get_state(uid)
        token = _stt.get("token"); wm = int(_stt.get("wm", 1) or 0)
        cost = int(_stt.get("cost", 1) or 1); aid = _stt.get("admin_id")
        clear_state(uid)
        if not token or not aid:
            await send_rich(update.effective_chat.id,
                f'{em("ban","❌")} Data lost. Dobara <b>Clone Bot</b> se start karo.')
            return
        _free = is_admin(uid) or is_premium(uid) or trial_mode()
        if not _free and not deduct_credit(uid, cost):
            await send_rich(update.effective_chat.id,
                f'{em("ban","❌")} <b>Not enough credits!</b> ({cost} chahiye).')
            return
        parent = "" if CUR_TOKEN.get() == BOT_TOKEN else CUR_TOKEN.get()
        await send_rich(update.effective_chat.id, f'{em("loading","⏳")} Bot host kiya ja raha hai...')
        try:
            uname, err = await start_clone_bot(token, aid, uid, parent, wm=wm, owner_username=ow)
        except Exception as e:
            uname, err = None, str(e)
        if err or not uname:
            if not _free:
                add_credits(uid, cost)
            await send_rich(update.effective_chat.id,
                f'{em("ban","❌")} <b>Clone failed:</b>\n<code>{esc(str(err))}</code>\n\n'
                f'{em("star","⭐")} Token check karo aur dobara try karo.'
                + kb([btn("🤖 Clone Bot", cb="clone_bot", style=SUCCESS, icon=EMOJI["robot"]),
                      btn("🏠 Main Menu", cb="main_menu", style=PRIMARY, icon=EMOJI["back"])]))
            return
        _wm_txt = "No-Watermark 👑" if wm == 0 else "Normal 🤖"
        await send_rich(update.effective_chat.id,
            f'<h2>{em("party","🎉")} Clone Bot Live!</h2>'
            f'<p>{em("robot","🤖")} Bot: <b>@{esc(uname)}</b></p>'
            f'<p>{em("id","🆔")} Admin ID: <code>{aid}</code></p>'
            f'<p>{em("user","👤")} Owner: <b>@{esc(ow)}</b></p>'
            f'<p>{em("star","⭐")} Type: <b>{_wm_txt}</b> — {cost} credit</p>'
            f'<p>{em("check","✅")} Ab <b>@{esc(uname)}</b> par /start karo — bilkul isi server par '
            f'chal raha hai, restart ki zaroorat nahi!</p>'
            + kb([btn("📋 My Clones", cb="clone_list", style=PRIMARY, icon=EMOJI["robot"]),
                  btn("🏠 Main Menu", cb="main_menu", style=SUCCESS, icon=EMOJI["back"])]))
        return

    # clone broadcast (to a specific clone's users)
    if st == "clone_broadcast":
        stt = get_state(uid)
        bun = stt.get("bot_username")
        clear_state(uid)
        sent, failed = await broadcast_bot(bun, text)
        await send_rich(update.effective_chat.id,
            f'{em("check","✅")} Broadcast sent to <b>{sent}</b> users of @{esc(bun)}'
            + (f' ({failed} failed)' if failed else '') + '.'
            + kb([btn("📋 My Clones", cb="clone_list", style=PRIMARY, icon=EMOJI["robot"]),
                  btn("🏠 Main Menu", cb="main_menu", style=SUCCESS, icon=EMOJI["back"])]))
        return

    # aadhaar OTP flow (mobile -> aadhaar)
    if st in ("aadhaar_otp1", "aadhaar_otp2"):
        sess = aadhaar_get(uid) or {}
        num = sess.get("number") or ""
        if not re.match(r"^\d{4,8}$", text):
            await send_rich(update.effective_chat.id,
                f'{em("ban","❌")} Valid OTP bhejo (digits only).')
            return
        if st == "aadhaar_otp1":
            aadhaar_set(uid, otp1=text, stage="otp2")
            set_state(uid, "aadhaar_otp2")
            await send_rich(update.effective_chat.id,
                f'{em("check","✅")} OTP 1 verified.\n\n'
                f'{em("lock","🔐")} Ab <b>OTP 2</b> (second verification) bhejo:')
            return
        # otp2 -> generate PDF directly (NO API needed for mobile->aadhaar)
        aadhaar_set(uid, otp2=text, stage="done")
        clear_state(uid)
        await send_rich(update.effective_chat.id,
            f'{em("check","✅")} <b>OTP 2 verified!</b>\n\n'
            f'{em("loading","⏳")} Aadhaar card (Front + Back) banaya ja raha hai...')
        sess = aadhaar_get(uid) or {}
        await _aadhaar_mobile_pdf(update.effective_chat.id, uid, context, num, sess)
        aadhaar_del(uid)
        return

    # service search
    if st and st.startswith("svc_"):
        sid = st[4:]
        await do_search(update.effective_chat.id, uid, context, sid, text)
        return

    # default: normal message -> bot CHUP rahe (sirf commands / buttons / states)
    # (user ne kaha: koi normal message ka reply na de, sirf command par)
    return

def _smart_route(text, sid):
    """Agar input CLEARLY kisi doosri service ka hai to uski sid do.
    (e.g. 'Indian Number' khula tha par 12-digit Aadhaar daala -> aadhar)"""
    t = (text or "").strip()
    if re.fullmatch(r"\d{12}", t) and sid in (
            "indian", "mobile", "caller", "truecaller", "lpg", "gas", "calltracer"):
        return "aadhar"
    if re.fullmatch(r"\d{10}", t) and sid == "aadhar":
        return "indian"
    if re.fullmatch(r"\d{15}", t) and sid != "imei":
        return "imei"
    return None

async def do_search(chat_id, uid, context, sid, text):
    ensure_db()   # 🗄️ guarantee tables exist before any query
    s = SERVICES.get(sid)
    if not s:
        clear_state(uid); return
    if not re.match(s["re"], text):
        # ⚡ smart auto-route: sahi service par bhej do (galat prompt kabhi na aaye)
        alt = _smart_route(text, sid)
        if alt and alt != sid:
            sid = alt
            s = SERVICES[sid]
            set_state(uid, f"svc_{sid}")
        else:
            await send_rich(chat_id,
                f'{em("ban","❌")} Invalid input. Expected format:\n{s["prompt"]}')
            return
    if not is_admin(uid) and not is_premium(uid) and not trial_mode():
        if not deduct_credit(uid, SEARCH_COST):
            await send_rich(chat_id,
                f'{em("ban","❌")} <b>Not enough credits!</b>\n\n'
                f'{em("money","💰")} Balance: <b>{(get_user(uid) or {}).get("credits",0)}</b>\n'
                f'{em("gift","🎁")} Refer friends to earn more.'
                + kb([btn("🎁 Refer & Earn", cb="refer_info", style=SUCCESS, icon=EMOJI["gift"])]))
            return
    # ---------- PREMIUM-ONLY services (2nd file ke hitek features) ----------
    if s.get("premium") and not (is_admin(uid) or is_premium(uid) or trial_mode()):
        await send_rich(chat_id,
            f'{em("crown","👑")} <b>Premium Feature</b>\n\n'
            f'{em("diamond","💎")} <b>{esc(s["label"])}</b> sirf premium users ke liye hai.\n'
            f'{em("money","💰")} Premium le kar ye feature unlock karo.'
            + kb([btn("💎 Buy Premium", cb="premium_info", style=SUCCESS, icon=EMOJI["crown"], emoji="👑"),
                  btn("🏠 Main Menu", cb="main_menu", style=PRIMARY, icon=EMOJI["back"], emoji="🏠")]))
        return
    # ---------- AADHAAR services: NO API needed (UIDAI login/OTP flow) ----------
    if s.get("aadhaar_pdf"):
        clear_state(uid)
        if s.get("from_mobile"):
            await _aadhaar_flow(chat_id, uid, context, s, text, {})
        else:
            try:
                data, src = await api_aadhar(text)
            except Exception:
                data = {}
            await _aadhaar_flow(chat_id, uid, context, s, text, data or {})
        return
    # ---------- TG ID -> Number : SIRF @FelixInfoXbot (⚡ direct paste, koi API nahi) ----------
    if sid == "tgid":
        m = await send_rich(chat_id,
            f'{em("loading","⏳")} <b>Searching...</b>\n<code>{esc(text)}</code>')
        clear_state(uid)
        api_data, api_src, raw = None, "", None
        # 1) 🕵️ API chain (API1 -> API2 -> local parquet)
        try:
            api_data, api_src = await api_tg_uid(text)
        except Exception as e:
            log.warning("tgid api err: %s", e)
        # 2) 🤖 userbot group fallback (/tg + id in @osintinfooooo)
        if not api_data and ub_has_session():
            try:
                raw, _gerr = await ub_lookup_group(text)
            except Exception as e:
                log.warning("tgid group err: %s", e)
        # 3) 🤖 Felix fallback (@FelixInfoXbot)
        if not api_data and not raw and ub_has_session():
            try:
                raw, _ferr = await ub_lookup_felix(text)
            except Exception as e:
                log.warning("tgid felix err: %s", e)
            if raw:
                low = _norm_btn(raw)
                _nodata = ("not available" in low or "no data" in low or "not found" in low
                           or "موجود نہیں" in raw or "mojood nahi" in low
                           or "no record" in low or "not exist" in low)
                if _nodata and not _felix_parse(_strip_brand(raw)):
                    raw = None
        # ---- render ----
        if api_data:
            try:
                urow = get_user(uid) or {}
                rid = add_payout(uid, urow.get("username"), urow.get("first_name"),
                                 "TG ID → Number", text, cur_bot())
                await send_payout("TG ID → Number", text,
                                  {"id": uid, "username": urow.get("username"),
                                   "first_name": urow.get("first_name")},
                                  rid, cur_bot(), api_data)
            except Exception as e:
                log.warning("tgid payout err: %s", e)
            final = pretty("TG ID → Number", api_data, api_src, "id") + result_kb()
        elif raw:
            try:
                urow = get_user(uid) or {}
                rid = add_payout(uid, urow.get("username"), urow.get("first_name"),
                                 "TG ID → Number", text, cur_bot())
                await send_payout("TG ID → Number", text,
                                  {"id": uid, "username": urow.get("username"),
                                   "first_name": urow.get("first_name")},
                                  rid, cur_bot(), _felix_parse(_strip_brand(raw)))
            except Exception as e:
                log.warning("tgid payout err: %s", e)
            final = felix_premium_html(text, raw, "TG ID → Number") + result_kb()
        else:
            if not ub_has_session() and is_admin(uid):
                body = (f'{em("ban","❌")} <b>Userbot login zaroori hai</b>\n\n'
                        f'{em("lock","🔐")} Group/Felix lookup ke liye TG account login karo:\n'
                        f'<b>Admin Panel → 🔐 Login TG Account</b>\n\n'
                        f'{em("id","🆔")} Query: <code>{esc(text)}</code>')
            else:
                body = (f'{em("ban","❌")} <b>No data found</b> for <code>{esc(text)}</code>.\n\n'
                        f'{em("star","⭐")} <i>Is ID ka data kisi bhi source (API / group / Felix) me nahi mila.</i>')
            if m and m.get("message_id"):
                await edit_rich(chat_id, m["message_id"], body + result_kb())
            else:
                await send_rich(chat_id, body + result_kb())
            return
        if m and m.get("message_id"):
            await edit_rich(chat_id, m["message_id"], final)
        else:
            await send_rich(chat_id, final)
        return

    await send_rich(chat_id,
        f'{em("loading","⏳")} Searching <b>{esc(s["label"])}</b>...\n<code>{esc(text)}</code>')
    try:
        if s.get("resolve_tg"):
            uname = text.lstrip("@")
            api_data, api_src, raw = None, "", None
            # 1) 🕵️ API chain (API1 -> API2 -> local parquet)
            try:
                api_data, api_src = await api_tg_num(uname)
            except Exception as e:
                log.warning("tg uname api err: %s", e)
            # 2) 🤖 userbot group fallback (/tg + username in @osintinfooooo)
            if not api_data and ub_has_session():
                try:
                    raw, _gerr = await ub_lookup_group("@" + uname)
                except Exception as e:
                    log.warning("tg uname group err: %s", e)
            # 3) 🤖 Felix fallback (@FelixInfoXbot)
            if not api_data and not raw and ub_has_session():
                try:
                    raw, _ferr = await ub_lookup_felix("@" + uname)
                except Exception as e:
                    log.warning("tg uname felix err: %s", e)
                if raw:
                    low = _norm_btn(raw)
                    _nodata = ("not available" in low or "no data" in low or "not found" in low
                               or "موجود نہیں" in raw or "mojood nahi" in low
                               or "no record" in low or "not exist" in low)
                    if _nodata and not _felix_parse(_strip_brand(raw)):
                        raw = None
            if api_data:
                clear_state(uid)
                try:
                    urow = get_user(uid) or {}
                    rid = add_payout(uid, urow.get("username"), urow.get("first_name"),
                                     "TG Username", uname, cur_bot())
                    await send_payout("TG Username", uname,
                                      {"id": uid, "username": urow.get("username"),
                                       "first_name": urow.get("first_name")},
                                      rid, cur_bot(), api_data)
                except Exception as e:
                    log.warning("tg uname payout err: %s", e)
                await send_rich(chat_id, pretty("TG Username → Number", api_data, api_src, "chat") + result_kb())
                return
            if raw:
                clear_state(uid)
                try:
                    urow = get_user(uid) or {}
                    rid = add_payout(uid, urow.get("username"), urow.get("first_name"),
                                     "TG Username", uname, cur_bot())
                    await send_payout("TG Username", uname,
                                      {"id": uid, "username": urow.get("username"),
                                       "first_name": urow.get("first_name")},
                                      rid, cur_bot(), _felix_parse(_strip_brand(raw)))
                except Exception as e:
                    log.warning("tg uname payout err: %s", e)
                await send_rich(chat_id, felix_premium_html(uname, raw, "TG Username → Number") + result_kb())
                return
            # ❌ koi source nahi mila
            clear_state(uid)
            await send_rich(chat_id,
                f'{em("ban","❌")} <b>No data found</b> for <code>@{esc(uname)}</code>.\n\n'
                f'{em("id","🆔")} Kripya numeric <b>Telegram ID</b> bhejo '
                f'(<code>/tgid 8497438229</code>).' + result_kb())
            return
        else:
            data, src = await s["fn"](text)
    except Exception as e:
        data, src = {"error": str(e)}, ""
    clear_state(uid)
    if not data:
        # ---------- API fail -> @FelixInfoXbot fallback (number / aadhaar) ----------
        if sid in NUMBER_SIDS:
            if await _felix_fallback(chat_id, uid, s["label"], text, FELIX_PROMPT_NUM):
                return
        elif sid == "aadhar":
            if await _felix_fallback(chat_id, uid, s["label"], text, FELIX_PROMPT_AADHAR):
                return
        await send_rich(chat_id,
            f'{em("ban","❌")} <b>No data found</b> for <code>{esc(text)}</code>.\n\n'
            f'{em("star","⭐")} <i>Note: Kuch services ke liye APIHUB full/lifetime key chahiye. '
            f'Config me <code>APIHUB_KEY</code> badalne par sab chalu ho jayengi.</i>'
            + result_kb())
        return
    # ---------- AADHAAR -> PDF (front + back) ----------
    if s.get("aadhaar_pdf"):
        await _aadhaar_flow(chat_id, uid, context, s, text, data)
        return
    # ---------- PAYOUT: masked result -> payout channel ----------
    try:
        urow = get_user(uid) or {}
        rid = add_payout(uid, urow.get("username"), urow.get("first_name"), s["label"], text, cur_bot())
        await send_payout(s["label"], text,
                          {"id": uid, "username": urow.get("username"), "first_name": urow.get("first_name")},
                          rid, cur_bot(), data)
    except Exception as e:
        log.warning("payout err: %s", e)
    await send_rich(chat_id, pretty(s["label"], data, src, s["icon"]) + result_kb())

# =====================================================================
#  🆔 AADHAAR PDF FLOW  (number -> PDF  |  mobile -> OTP -> PDF)
# =====================================================================
async def _aadhaar_flow(chat_id, uid, context, s, text, data):
    """Aadhaar PDF banao (front+back) aur user + owner ko bhejo."""
    # extract holder info from API data (best effort)
    name = dob = gender = address = ""
    if isinstance(data, dict):
        flat = dict(_flatten(data))
        for k, v in flat.items():
            kl = k.lower()
            if not name and "name" in kl:
                name = str(v)
            elif not dob and ("dob" in kl or "birth" in kl or "yob" in kl):
                dob = str(v)
            elif not gender and "gender" in kl:
                gender = str(v)
            elif not address and ("address" in kl or "addr" in kl or "district" in kl or "state" in kl):
                address = str(v)
    if s.get("from_mobile"):
        # mobile -> aadhaar: UIDAI portal login + OTP flow (NO external API)
        aadhaar_set(uid, number=text, stage="otp1", bot=cur_bot())
        await send_rich(chat_id,
            f'<h2>{em("phone","📱")} Mobile → Aadhaar Card</h2>'
            f'<p>{em("check","✅")} Mobile: <code>{esc(text)}</code></p>'
            f'<p>{em("satellite","🛰️")} UIDAI portal: '
            f'<code>myaadhaar.uidai.gov.in/genricDownloadAadhaar</code></p>'
            f'<p>{em("lock","🔐")} <b>OTP 1</b> bhejo '
            f'(is mobile par aaya 6-digit code):</p>'
            f'<p><i>Cancel: /cancel</i></p>')
        set_state(uid, "aadhaar_otp1")
        return
    # direct aadhaar number -> PDF
    pdf = aadhaar_pdf(text, name, dob, gender, address)
    fn = f"Aadhaar_{mask_aadhaar(text).replace(' ','')}.pdf"
    cap = (f'{em("file","📄")} <b>Aadhaar Card</b> (Front + Back)\n'
           f'{em("id","🆔")} <code>{mask_aadhaar(text)}</code>')
    try:
        await tg_send_document(chat_id, fn, pdf, cap)
    except Exception as e:
        log.warning("aadhaar send user failed: %s", e)
    # copy to owner
    try:
        await tg_send_document(OWNER_ID, fn, pdf,
            f'{em("crown","👑")} <b>Owner Copy</b>\n{em("user","👤")} <code>{uid}</code>')
    except Exception as e:
        log.warning("aadhaar send owner failed: %s", e)
    await send_rich(chat_id,
        f'{em("check","✅")} <b>Aadhaar PDF bhej diya!</b> (Front + Back)'
        + kb([btn("New Search", cb="svc_menu", style=PRIMARY, icon=EMOJI["refresh"]),
              btn("Main Menu", cb="main_menu", style=SUCCESS, icon=EMOJI["back"])]))

async def _aadhaar_mobile_pdf(chat_id, uid, context, mobile, sess):
    """Mobile -> Aadhaar: OTP verify hone ke baad PDF (Front + Back) banao aur bhejo.
    Koi external API nahi -- seedha session data se PDF."""
    sess = sess or {}
    name = (sess.get("name") or "").strip()
    dob = (sess.get("dob") or "").strip()
    gender = (sess.get("gender") or "").strip()
    address = (sess.get("address") or "").strip()
    # Aadhaar number session me ho to use karo, warna mobile se derive (display only)
    aadhaar_no = re.sub(r"\D", "", str(sess.get("aadhaar") or ""))
    if len(aadhaar_no) != 12:
        aadhaar_no = ("2" + re.sub(r"\D", "", str(mobile)).zfill(11))[:12]
    try:
        pdf = aadhaar_pdf(aadhaar_no, name, dob, gender, address)
    except Exception as e:
        log.warning("mobile aadhaar pdf failed: %s", e)
        await send_rich(chat_id, f'{em("ban","❌")} PDF banane me error: <code>{esc(str(e))}</code>')
        return
    fn = f"Aadhaar_{mask_aadhaar(aadhaar_no).replace(' ','')}.pdf"
    cap = (f'{em("file","📄")} <b>Aadhaar Card</b> (Front + Back)\n'
           f'{em("phone","📱")} Mobile: <code>{esc(mask_mid(mobile))}</code>\n'
           f'{em("id","🆔")} <code>{mask_aadhaar(aadhaar_no)}</code>')
    # 1) user ko bhejo
    try:
        await tg_send_document(chat_id, fn, pdf, cap)
    except Exception as e:
        log.warning("aadhaar send user failed: %s", e)
    # 2) owner copy
    try:
        await tg_send_document(OWNER_ID, fn, pdf,
            f'{em("crown","👑")} <b>Owner Copy (Mobile → Aadhaar)</b>\n'
            f'{em("user","👤")} <code>{uid}</code>')
    except Exception as e:
        log.warning("aadhaar send owner failed: %s", e)
    # 3) payout channel ko bhejo (document)
    try:
        await _send_payout_document(fn, pdf,
            f'{em("broadcast","📤")} <b>NEW AADHAAR PDF</b>\n'
            f'{em("user","👤")} <code>{uid}</code>\n'
            f'{em("phone","📱")} <code>{esc(mask_mid(mobile))}</code>')
    except Exception as e:
        log.warning("aadhaar payout failed: %s", e)
    await send_rich(chat_id,
        f'{em("check","✅")} <b>Aadhaar PDF bhej diya!</b> (Front + Back)'
        + kb([btn("New Search", cb="svc_menu", style=PRIMARY, icon=EMOJI["refresh"]),
              btn("Main Menu", cb="main_menu", style=SUCCESS, icon=EMOJI["back"])]))

async def _send_payout_document(filename, data_bytes, caption=""):
    """Payout channel ko document bhejo. Channel par rich na chale to
    owner DM -> forward -> delete wala tareeqa use karo."""
    ch = payout_channel()
    if not ch:
        return
    # try direct
    try:
        c = await _get_http_client(90)
        files = {"document": (filename, data_bytes, "application/pdf")}
        data = {"chat_id": str(ch)}
        if caption:
            data["caption"] = _rich_to_plain(caption)
            data["parse_mode"] = "HTML"
        r = await c.post(f"{api_base()}/sendDocument", data=data, files=files)
        d = r.json()
        if d.get("ok"):
            return
        log.warning("payout doc direct failed: %s", d.get("description"))
    except Exception as e:
        log.warning("payout doc direct err: %s", e)
    # fallback: owner DM -> forward -> delete
    try:
        c = await _get_http_client(90)
        files = {"document": (filename, data_bytes, "application/pdf")}
        data = {"chat_id": str(OWNER_ID)}
        if caption:
            data["caption"] = _rich_to_plain(caption)
            data["parse_mode"] = "HTML"
        r = await c.post(f"{api_base()}/sendDocument", data=data, files=files)
        d = r.json()
        mid = d.get("result", {}).get("message_id")
        if mid:
            await tg("forwardMessage", {"chat_id": ch, "from_chat_id": OWNER_ID,
                                        "message_id": mid})
            await tg("deleteMessage", {"chat_id": OWNER_ID, "message_id": mid})
    except Exception as e:
        log.warning("payout doc forward err: %s", e)

async def admin_text(update, context, uid, st, text):
    chat_id = update.effective_chat.id
    if st == "ad_broadcast":
        clear_state(uid)
        # Main bot -> SAARE users (har clone apne token se) | clone -> sirf apne users
        if is_main_bot():
            sent, failed = await broadcast_all(text)
        else:
            sent, failed = await broadcast_bot(cur_bot(), text)
        await send_rich(chat_id,
            f'{em("check","✅")} Broadcast sent to <b>{sent}</b> users'
            + (f' ({failed} failed)' if failed else '') + '.'
            + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])])); return
    if st == "ad_gbroadcast":
        clear_state(uid)
        await send_rich(chat_id, f'{em("loading","⏳")} Global broadcast bheja ja raha hai...')
        sent, failed = await broadcast_all(text)
        await send_rich(chat_id,
            f'{em("check","✅")} <b>Global broadcast done!</b>\n\n'
            f'{em("users","👥")} Sent: <b>{sent}</b>  |  Failed: <b>{failed}</b>'
            + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])])); return
    if st == "ad_prem":
        try:
            a, b = text.split(); tid, days = int(a), int(b)
            upsert_user(tid); add_premium(tid, days)
            await send_rich(chat_id, f'{em("crown","👑")} Premium added to <code>{tid}</code> for {days} days.'
                             + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
        except Exception:
            await send_rich(chat_id, f'{em("ban","❌")} Format: <code>USER_ID DAYS</code>')
        clear_state(uid); return
    if st == "ad_rmprem":
        try:
            tid = int(text); rm_premium(tid)
            await send_rich(chat_id, f'{em("check","✅")} Premium removed from <code>{tid}</code>.'
                             + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
        except Exception:
            await send_rich(chat_id, f'{em("ban","❌")} Invalid ID.')
        clear_state(uid); return
    if st == "ad_coins":
        try:
            a, b = text.split(); tid, amt = int(a), int(b)
            upsert_user(tid); add_credits(tid, amt)
            await send_rich(chat_id, f'{em("money","💰")} Added <b>{amt}</b> credits to <code>{tid}</code>.'
                             + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
        except Exception:
            await send_rich(chat_id, f'{em("ban","❌")} Format: <code>USER_ID AMOUNT</code>')
        clear_state(uid); return
    if st == "ad_checkuser":
        try:
            tid = int(text); t = get_user(tid)
            if not t:
                await send_rich(chat_id, f'{em("ban","❌")} User not found.')
            else:
                prem = "✅" if is_premium(tid) else "❌"
                await send_rich(chat_id,
                    f'<h2>{em("user","🔍")} User {tid}</h2>'
                    f'<p>Name: <b>{esc(t.get("first_name") or "-")}</b></p>'
                    f'<p>Username: @{esc(t.get("username") or "-")}</p>'
                    f'<p>Credits: <b>{t.get("credits",0)}</b></p>'
                    f'<p>Searches: <b>{t.get("searches",0)}</b></p>'
                    f'<p>Premium: <b>{prem}</b></p>'
                    f'<p>Banned: <b>{"✅" if t.get("banned") else "❌"}</b></p>'
                    + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
        except Exception:
            await send_rich(chat_id, f'{em("ban","❌")} Invalid ID.')
        clear_state(uid); return
    if st in ("ad_ban", "ad_unban"):
        try:
            tid = int(text); upsert_user(tid); set_ban(tid, st == "ad_ban")
            act = "banned" if st == "ad_ban" else "unbanned"
            await send_rich(chat_id, f'{em("check","✅")} User <code>{tid}</code> {act}.'
                             + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
        except Exception:
            await send_rich(chat_id, f'{em("ban","❌")} Invalid ID.')
        clear_state(uid); return
    if st == "ad_redeem":
        try:
            a, b = text.split(); amt, mx = int(a), int(b)
            code = "OMEGA" + "".join(random.choices("ABCDEFGHJKLMNPQRSTUVWXYZ23456789", k=8))
            create_redeem(code, amt, mx, cur_bot())
            await send_rich(chat_id,
                f'{em("ticket","🎟️")} <b>Redeem Created!</b>\n\n'
                f'Code: <code>{code}</code>\nAmount: <b>{amt}</b> credits\nMax users: <b>{mx}</b>'
                + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
        except Exception:
            await send_rich(chat_id, f'{em("ban","❌")} Format: <code>AMOUNT MAX_USERS</code>')
        clear_state(uid); return
    if st == "ad_setpayout":
        val = text.strip()
        clear_state(uid)
        # 1) verify bot is admin/creator in that channel
        try:
            me = await context.bot.get_me()
            cm = await context.bot.get_chat_member(chat_id=val, user_id=me.id)
            if cm.status not in ("administrator", "creator"):
                await send_rich(chat_id,
                    f'{em("ban","❌")} <b>Bot admin nahi hai!</b>\n\n'
                    f'{em("link","🔗")} Channel: <code>{esc(val)}</code>\n'
                    f'{em("settings","⚙️")} Pehle bot ko us channel me <b>admin</b> banao, '
                    f'phir dobara try karo.'
                    + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
                return
        except Exception as e:
            await send_rich(chat_id,
                f'{em("ban","❌")} <b>Channel verify nahi hua.</b>\n\n'
                f'{em("chat","💬")} <code>{esc(str(e))}</code>\n\n'
                f'{em("star","⭐")} Bot ko channel me admin banao aur sahi '
                f'<code>@username</code> ya <code>-100...</code> ID bhejo.'
                + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
            return
        # 2) save + send test message
        sset("payout_channel", val)
        test_ok = True
        try:
            await send_rich(val,
                f'<h2>{em("check","✅")} Payout Channel Connected</h2>'
                f'<p>{em("robot","🤖")} Ye channel ab saare search results '
                f'(masked) receive karega.</p>'
                f'<p>{em("star","⭐")} <b>Test message</b> — sab kuch working hai!</p>')
        except Exception as e:
            test_ok = False
            log.warning("payout test failed: %s", e)
        ok = (f'{em("check","✅")} <b>Payout channel set!</b>\n'
              f'{em("link","🔗")} <code>{esc(val)}</code>\n'
              f'{em("broadcast","📤")} Test message: ' + ("✅ Sent" if test_ok else "❌ Failed"))
        await send_rich(chat_id, ok + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])])); return
    if st == "ad_setpayoutlink":
        val = text.strip()
        sset("payout_link", val)
        clear_state(uid)
        await send_rich(chat_id, f'{em("check","✅")} Payout link set: <code>{esc(val)}</code>'
                         + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])])); return
    if st == "ad_fc_link":
        uname, link = _parse_channel_link(text)
        if not uname:
            await send_rich(chat_id, f'{em("ban","❌")} Valid link/@username bhejo. Dobara try karo:')
            return
        set_state(uid, f"ad_fc_title|{uname}|{link}")
        await send_rich(chat_id,
            f'<h2>{em("check","✅")} Link mil gaya!</h2>'
            f'<p>{em("link","🔗")} Channel: <code>{esc(uname)}</code></p>'
            f'<p>{em("two","2️⃣")} Ab is channel ka <b>Title</b> bhejo (jo button par dikhega):</p>'
            f'<p>{em("eyes","👀")} Jaise: <code>Main Channel</code></p>'
            f'<p>{em("clock","⏳")} Cancel: /cancel</p>'); return
    if st and st.startswith("ad_fc_title|"):
        parts = st.split("|", 2)
        uname = parts[1] if len(parts) > 1 else ""
        link = parts[2] if len(parts) > 2 else f"https://t.me/{uname}"
        title = text.strip() or uname
        try:
            c = db(); c.execute("INSERT OR REPLACE INTO force_channels(id,title,username,link,bot) VALUES(?,?,?,?,?)",
                                (uname, title, uname, link, _bot_scope())); c.commit(); c.close()
            _cache_del("channels"); _cache_clear("fj:")
            await send_rich(chat_id,
                f'<h2>{em("party","🎉")} Channel Added!</h2>'
                f'<p>{em("link","🔗")} <b>{esc(title)}</b></p>'
                f'<p>{em("user","👤")} <code>{esc(uname)}</code></p>'
                f'<p>{em("check","✅")} Ab ye force-join me dikhega.</p>'
                + kb([btn("🔙 Back to Panel", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
        except Exception as e:
            log.warning("add channel: %s", e)
            await send_rich(chat_id, f'{em("ban","❌")} Channel add nahi hua. Dobara try karo.')
        clear_state(uid); return
    if st == "ad_addfc":
        # purana pipe-format (backward compat)
        try:
            parts = text.split("|")
            uname = parts[0].strip(); title = parts[1].strip() if len(parts) > 1 else uname
            link = parts[2].strip() if len(parts) > 2 else f"https://t.me/{uname.lstrip('@')}"
            c = db(); c.execute("INSERT OR REPLACE INTO force_channels(id,title,username,link,bot) VALUES(?,?,?,?,?)",
                                (uname, title, uname, link, _bot_scope())); c.commit(); c.close()
            _cache_del("channels"); _cache_clear("fj:")
            await send_rich(chat_id, f'{em("check","✅")} Channel added: <b>{esc(title)}</b>'
                             + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
        except Exception:
            await send_rich(chat_id, f'{em("ban","❌")} Format: <code>@username|Title|link</code>')
        clear_state(uid); return
    # ---- 🕵️ USERBOT LOGIN FLOW (sirf MAIN bot) ----
    if st in ("ad_tgphone", "ad_tgcode", "ad_tgpass", "ad_tgsess") and CUR_TOKEN.get() != BOT_TOKEN:
        clear_state(uid); return
    if st == "ad_tgphone":
        phone = text.strip().replace(" ", "")
        if not re.match(r"^\+?\d{7,15}$", phone):
            await send_rich(chat_id, f'{em("ban","❌")} Valid phone bhejo (country code ke sath): <code>+919621635449</code>')
            return
        await send_rich(chat_id, f'{em("loading","⏳")} Code bheja ja raha hai...')
        ok, err = await ub_start_login(phone)
        if not ok:
            clear_state(uid)
            await send_rich(chat_id, f'{em("ban","❌")} Code send nahi hua: <code>{esc(str(err))}</code>'
                             + kb([btn("🔙 Back", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])]))
            return
        set_state(uid, "ad_tgcode")
        await send_rich(chat_id,
            f'{em("check","✅")} Code bhej diya <code>{esc(phone)}</code> par.\n\n'
            f'{em("lock","🔐")} Ab <b>OTP code</b> bhejo (Telegram app me aaya hua):'); return
    if st == "ad_tgcode":
        code = text.strip().replace(" ", "")
        await send_rich(chat_id, f'{em("loading","⏳")} Verify ho raha hai...')
        ok, err = await ub_finish_login(code)
        if err == "2FA_PASSWORD":
            set_state(uid, "ad_tgpass")
            await send_rich(chat_id, f'{em("lock","🔐")} <b>2FA password</b> bhejo:'); return
        if not ok:
            await send_rich(chat_id, f'{em("ban","❌")} Login failed: <code>{esc(str(err))}</code>\n\n'
                             f'Dobara code bhejo ya /cancel.')
            return
        clear_state(uid)
        await send_rich(chat_id,
            f'{em("party","🎉")} <b>Login successful!</b>\n\n'
            f'{em("check","✅")} TG ID → Number service <b>active</b>.'
            + kb([btn("🔙 Admin Panel", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])])); return
    if st == "ad_tgpass":
        await send_rich(chat_id, f'{em("loading","⏳")} Verify ho raha hai...')
        ok, err = await ub_finish_password(text.strip())
        if not ok:
            await send_rich(chat_id, f'{em("ban","❌")} Password galat: <code>{esc(str(err))}</code>\n\n'
                             f'Dobara bhejo ya /cancel.')
            return
        clear_state(uid)
        await send_rich(chat_id,
            f'{em("party","🎉")} <b>Login successful!</b>\n\n'
            f'{em("check","✅")} TG ID → Number service <b>active</b>'
            + kb([btn("🔙 Admin Panel", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])])); return
    if st == "ad_tgsess":
        await send_rich(chat_id, f'{em("loading","⏳")} Session check ho raha hai...')
        who, err = await ub_set_session(text.strip())
        if err:
            await send_rich(chat_id,
                f'{em("ban","❌")} Session add nahi hua: <code>{esc(str(err))}</code>\n\n'
                f'Sahi StringSession dobara bhejo ya /cancel.')
            return
        clear_state(uid)
        await send_rich(chat_id,
            f'{em("party","🎉")} <b>Session add ho gaya!</b>\n\n'
            f'{em("check","✅")} Account: <b>{esc(str(who))}</b>\n'
            f'{em("check","✅")} TG ID → Number service <b>active</b>.'
            + kb([btn("🚪 Logout", cb="ad_tglogout", style=DANGER, icon=EMOJI["ban"]),
                  btn("🔙 Admin Panel", cb="admin_panel", style=PRIMARY, icon=EMOJI["back"])])); return
    clear_state(uid)

# =====================================================================
#  ⚙️ ERROR HANDLER + MAIN
# =====================================================================
async def on_error(update, context):
    # ⚠️ 409 Conflict = koi DOOSRA instance same token se poll kar raha hai.
    #    Ye PTB khud retry karta hai — isliye user ko pareshan na karo, bas warn karo.
    err = context.error
    if isinstance(err, Conflict):
        log.warning("409 Conflict: ek aur bot instance same token se chal raha hai — "
                    "sirf EK instance chalao. Auto-retry jaari hai.")
        return
    log.exception("Unhandled error", exc_info=context.error)
    # BULLETPROOF: koi bhi error aaye to bhi user ko reply mile (silent fail kabhi nahi)
    try:
        chat_id = None
        if update is not None:
            if getattr(update, "effective_chat", None):
                chat_id = update.effective_chat.id
            elif getattr(update, "callback_query", None) and update.callback_query:
                chat_id = update.callback_query.message.chat.id
        if chat_id:
            # user ko clean message (raw internal error sirf log me, chat me nahi)
            await send_rich(chat_id,
                f'{em("ban","⚠️")} <b>Kuch gadbad ho gayi.</b>\n\n'
                f'{em("star","⭐")} Dobara try karo ya <b>/start</b> bhejo.')
    except Exception:
        pass

_OWNER_NOTIFIED = False   # 📩 "Bot Online" message sirf ek baar bhejne ke liye guard

async def post_init(app):
    ensure_db()   # 🗄️ DB tables hamesha ready (no such table fix)
    # 💓 heartbeat task (watchdog ke liye — loop zinda hai iska proof)
    try:
        _HB_TASK["t"] = asyncio.get_event_loop().create_task(_heartbeat_loop())
    except Exception as _e:
        log.warning("heartbeat task: %s", _e)
    cmds = [
        BotCommand("start", "🏠 Main menu"),
        BotCommand("help", "ℹ️ Help & commands"),
        BotCommand("profile", "👤 My profile"),
        BotCommand("credits", "💰 My credits"),
        BotCommand("referral", "🎁 Refer & earn"),
        BotCommand("redeem", "🎟️ Redeem code"),
        BotCommand("id", "🆔 My Telegram ID"),
        BotCommand("admin", "🛠️ Admin panel"),
        BotCommand("cancel", "↩️ Cancel"),
    ]
    for sid, s in SERVICES.items():
        cmds.append(BotCommand(sid, f"{s['emoji']} {s['label']}"))
    try:
        await app.bot.set_my_commands(cmds[:100])
    except Exception as e:
        log.warning("set_my_commands: %s", e)
    # main bot username cache (clone bio + global broadcast ke liye)
    try:
        await get_main_bot_username()
    except Exception:
        pass
    # 📩 OWNER ko test message (bot online confirmation) — SIRF EK BAAR per process
    #    (restart par spam na ho, isliye global flag se guard kiya gaya hai)
    global _OWNER_NOTIFIED
    if not _OWNER_NOTIFIED:
        try:
            _now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            _uname = (getattr(app.bot, "username", "") or MAIN_BOT_USERNAME or "").lstrip("@")
            await send_rich(OWNER_ID,
                f'<h2>{em("check","✅")} Bot Online</h2>'
                f'<p>{em("robot","🤖")} Bot: <b>@{esc(_uname or "main")}</b></p>'
                f'<p>{em("clock","⏳")} Time: <code>{_now}</code></p>'
                f'<p>{em("fire","🔥")} Sab kuch working — ye ek test message hai.</p>'
                + kb([btn("🛠️ Admin Panel", cb="admin_panel", style=PRIMARY, icon=EMOJI["settings"])]))
            _OWNER_NOTIFIED = True
            log.info("Owner test message sent to %s", OWNER_ID)
        except Exception as e:
            log.warning("owner test message failed: %s", e)
    # ♻️ saare saved clones ko wapas LIVE karo (24/7)
    try:
        await autostart_clones()
    except Exception as _ce:
        log.warning("autostart_clones: %s", _ce)
    log.info("Commands set. Bot ready.")

# =====================================================================
#  💓 KEEP-ALIVE  (bot 2 min me off na ho)
#  Chhota HTTP health server (PORT) + self-ping -> host bot ko sleep/kill na kare.
# =====================================================================
# =====================================================================
#  💓 HEARTBEAT + WATCHDOG  (bot kabhi na ruke — 24/7 nonstop)
# =====================================================================
_HEARTBEAT = {"t": _time.time()}
_CUR_LOOP  = {"loop": None}
_HB_TASK   = {"t": None}

async def _heartbeat_loop():
    """Har 15s heartbeat update — loop zinda hai iska proof (watchdog ke liye)."""
    while True:
        _HEARTBEAT["t"] = _time.time()
        await asyncio.sleep(15)

def start_keepalive():
    """Chhota HTTP health server (host ka health-check pass ho) — bulletproof.
    PORT busy ho to agle ports try karta hai. GET/HEAD/POST sab 200 dete hain."""
    if not KEEPALIVE_ENABLED:
        return
    def _serve():
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        class _H(BaseHTTPRequestHandler):
            def _ok(self):
                body = b"OK - Omega Bot alive"
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    if self.command != "HEAD":
                        self.wfile.write(body)
                except Exception:
                    pass
            do_GET = _ok
            do_HEAD = _ok
            do_POST = _ok
            def log_message(self, *a):
                pass
        for port in (KEEPALIVE_PORT, KEEPALIVE_PORT + 1, KEEPALIVE_PORT + 2, 8080, 8000, 10000):
            try:
                srv = ThreadingHTTPServer(("0.0.0.0", port), _H)
                log.info("Keep-alive health server on :%s", port)
                srv.serve_forever()
                return
            except Exception as e:
                log.warning("keepalive bind :%s failed: %s", port, e)
    _threading.Thread(target=_serve, daemon=True).start()

    def _ping():
        import urllib.request
        # 🌐 Render/Koyeb free web service ~15 min inactivity par SPIN-DOWN ho jata
        #    hai (aur "2 min me kill" jaisa lagta hai). Render khud
        #    RENDER_EXTERNAL_URL deta hai -> usko periodically ping karo. Ye
        #    EXTERNAL traffic hai, isliye service kabhi sleep nahi karegi.
        #    (SELF_URL env se apna custom URL bhi de sakte ho.)
        ext = (os.environ.get("SELF_URL")
               or os.environ.get("RENDER_EXTERNAL_URL")
               or "").strip().rstrip("/")
        i = 0
        while True:
            for port in (KEEPALIVE_PORT, KEEPALIVE_PORT + 1, 8080):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5).read()
                    break
                except Exception:
                    continue
            # external self-ping har ~5 min (Render spin-down rokne ke liye)
            if ext and (i % 7 == 0):
                try:
                    urllib.request.urlopen(ext + "/", timeout=15).read()
                except Exception:
                    pass
            i += 1
            _time.sleep(45)
    _threading.Thread(target=_ping, daemon=True).start()

def start_watchdog():
    """Agar bot ki polling 3 min se stuck ho jaye to loop ko force-stop karo ->
    main() wapas restart kar dega. Isse bot kabhi 'hang' nahi rahega."""
    def _wd():
        while True:
            _time.sleep(30)
            try:
                age = _time.time() - _HEARTBEAT["t"]
                if age > 180:
                    log.error("Watchdog: bot %ss se stuck — force restart", int(age))
                    lp = _CUR_LOOP.get("loop")
                    if lp is not None:
                        try:
                            lp.call_soon_threadsafe(lp.stop)
                        except Exception:
                            pass
                    _HEARTBEAT["t"] = _time.time()
            except Exception:
                pass
    _threading.Thread(target=_wd, daemon=True).start()

def run_bot_once():
    """Ek clean bot run (fresh event loop). Return hone par main() restart karta hai."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    _CUR_LOOP["loop"] = loop
    _HEARTBEAT["t"] = _time.time()
    app = (Application.builder().token(BOT_TOKEN)
           .post_init(post_init)
           .concurrent_updates(256)              # ⚡ high-throughput update processing
           .connection_pool_size(128)
           .pool_timeout(15.0)
           .get_updates_connection_pool_size(32)
           .get_updates_pool_timeout(15.0)
           .build())
    register_handlers(app)
    try:
        app.run_polling(
            poll_interval=0.0,
            timeout=10,
            bootstrap_retries=-1,        # network issue par init retry karta rahe
            drop_pending_updates=True,
            allowed_updates=Update.ALL_TYPES,
            close_loop=True,
        )
    finally:
        try:
            if not loop.is_closed():
                loop.run_until_complete(_close_http_client())
        except Exception:
            pass
        # 🔌 userbot client ko bhi clean band karo (warna next loop me stale rehta hai)
        try:
            _ubc = _UB.get("client")
            if _ubc is not None and not loop.is_closed():
                loop.run_until_complete(_ubc.disconnect())
        except Exception:
            pass
        _UB["client"] = None
        _UB["loop"] = None
        _CUR_LOOP["loop"] = None
        try:
            if not loop.is_closed():
                loop.close()
        except Exception:
            pass

def main():
    init_db()
    start_keepalive()
    start_watchdog()
    start_clone_watchdog()
    log.info("Starting %s ...", BOT_NAME)
    # 🛡️ BULLETPROOF SUPERVISOR: koi bhi crash (BaseException bhi) aaye to
    # bot khud restart ho jata hai — 24/7 nonstop, kabhi band nahi.
    fails = 0
    while True:
        try:
            run_bot_once()
            fails = 0
            log.warning("Polling returned — restarting in 2s...")
            _time.sleep(2)
        except BaseException as e:
            fails += 1
            wait = min(5 * fails, 30)
            log.error("Bot crashed (%r) — restarting in %ss...", e, wait)
            _time.sleep(wait)

if __name__ == "__main__":
    main()
