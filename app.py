import os
from html import escape

def e(s):  # for HTML blocks
    return escape(str(s or ""))

def md(s):  # for markdown text: keep quotes readable
    return escape(str(s or ""), quote=False)
import streamlit as st
from core import (SECTORS, STAGES, COUNTRIES, InputProblem, load_records, validate, shortlist,
                  build_prompt, call_gemini, check_answer, report_html, money, freshness,
                  live_news, merge_records, load_investors, match_investors, check_link,
                  live_sec, active_investors, investor_search_url, deal_investors_url)
from datetime import date, timedelta

VERSION = "Fundlight v2.0 (formerly CapitalMatch) · updated Dec 13, 2026"
HERE = os.path.dirname(__file__)

st.set_page_config(page_title="Fundlight · Stop pitching 400 investors", page_icon=os.path.join(HERE, "static", "bubble.png"),
                   layout="wide")
try:
    st.set_option("client.showErrorDetails", False)  # never show stack traces to users
except Exception:
    pass

BUBBLE = ("<svg class='fl-bubble' viewBox='0 0 120 110' aria-hidden='true'><path d='M60 6C29 6 6 24 6 47c0 15 9 28 24 35l-6 22 24-17"
          "c4 .6 8 1 12 1 31 0 54-18 54-41S91 6 60 6z' fill='#F2A007' stroke='{o}' stroke-width='6' stroke-linejoin='round'/>"
          "<text x='60' y='66' text-anchor='middle' font-family='Bricolage Grotesque' font-weight='800' font-size='50' fill='#6E1423'>F!</text></svg>")

LOADER_BUBBLE = BUBBLE.format(o='#FBF3E4').replace("class='fl-bubble'", "class='bub'")


def loader_html(head, n, lines):
    spans = "".join(f"<span>{e(x)}</span>" for x in lines[:4])
    return (f"<div class='fl-load' role='status' aria-live='polite'><div class='ump'><span><b>F!</b> {e(head)}</span><i>● LIVE</i></div>"
            f"<div class='field'>{LOADER_BUBBLE}"
            "<div class='pitch'></div><div class='crease'></div><div class='ball'></div>"
            "<div class='stumps'><i></i><i></i><i></i></div><div class='bails'></div><div class='howzat'>HOWZAT!</div></div>"
            f"<div class='row'><span class='num' style='--to:{int(n)}' aria-hidden='true'></span><span class='lbl'>DEALS CHECKED</span>"
            f"<div class='lines'>{spans}</div></div><div class='prog'><i></i></div></div>")


_PCOL = ["#F2A007", "#D6336C", "#12A4A0", "#FBF3E4"]
PETALS = "<div class='fl-petals' aria-hidden='true'>" + "".join(
    f"<i style='left:{(k * 37) % 100}%;background:{_PCOL[k % 4]};animation-delay:{(k % 7) * 0.12:.2f}s;--dx:{((k * 53) % 120) - 60}px'></i>"
    for k in range(28)) + "</div>"

st.markdown("""<style>
@font-face{font-family:"Bricolage Grotesque";font-weight:800;src:url(app/static/fonts/bricolage-grotesque-latin-800-normal.woff2) format("woff2")}
@font-face{font-family:"Big Shoulders Display";font-weight:900;src:url(app/static/fonts/big-shoulders-display-latin-900-normal.woff2) format("woff2")}
@font-face{font-family:"Inter";font-weight:400;src:url(app/static/fonts/inter-latin-400-normal.woff2) format("woff2")}
@font-face{font-family:"Inter";font-weight:600;src:url(app/static/fonts/inter-latin-600-normal.woff2) format("woff2")}
@font-face{font-family:"Inter";font-weight:700;src:url(app/static/fonts/inter-latin-700-normal.woff2) format("woff2")}
@font-face{font-family:"Noto Sans Telugu";font-weight:700;src:url(app/static/fonts/noto-sans-telugu-700.woff2) format("woff2")}
@property --num{syntax:'<integer>';initial-value:0;inherits:false}
:root{--maroon:#6E1423;--marigold:#F2A007;--lime:#FBF3E4;--ink:#14171F;--turq:#12A4A0;--pink:#D6336C}
.stApp,.stMarkdown,p,li,label,input,textarea{font-family:Inter,system-ui,sans-serif}
[data-testid="stMarkdownContainer"],[data-testid="stMarkdownContainer"] *,[data-testid="stCaptionContainer"],[data-testid="stWidgetLabel"] *,[data-testid="stAlert"] *{font-family:Inter,system-ui,sans-serif}
[data-testid="stIconMaterial"],.material-symbols-rounded,.material-icons{font-family:"Material Symbols Rounded" !important}
[data-testid="stToolbarActions"],[data-testid="stMainMenu"],[data-testid="stAppDeployButton"],[data-testid="stDecoration"],[data-testid="stStatusWidget"],footer{display:none !important}
header[data-testid="stHeader"]{background:transparent !important}
/* hover life */
.fl-panel{transition:transform .2s}.fl-panel:hover{transform:translateY(-6px) rotate(-1.2deg)}
.card{transition:transform .15s,box-shadow .15s}.card:hover{transform:translate(-3px,-3px);box-shadow:8px 8px 0 var(--ink)}
.fl-panel .fl-say{animation:bob 3s ease-in-out infinite}.fl-panel.p2 .fl-say{animation-delay:.4s}.fl-panel.p3 .fl-say{animation-delay:.8s}
/* ===== loader: bowled! ===== */
.fl-load{background:var(--maroon);border:4px solid var(--ink);border-radius:20px;box-shadow:8px 8px 0 var(--ink);overflow:hidden;margin:14px 0;color:var(--lime);position:relative}
.fl-load .ump{background:var(--ink);display:flex;justify-content:space-between;align-items:center;padding:12px 22px;font:900 24px/1 "Big Shoulders Display";letter-spacing:.08em}
.fl-load .ump b{color:var(--marigold)}.fl-load .ump i{font-style:normal;color:var(--pink);animation:blink .8s steps(2) infinite}
.fl-load .field{position:relative;height:150px;margin:0 22px}
.fl-load .pitch{position:absolute;left:0;right:0;bottom:26px;height:10px;background:var(--lime);border-radius:5px;opacity:.9}
.fl-load .crease{position:absolute;right:70px;bottom:20px;width:4px;height:22px;background:var(--lime)}
.fl-load .stumps{position:absolute;right:30px;bottom:36px;display:flex;gap:7px;transform-origin:bottom center;animation:stumps 1.8s infinite}
.fl-load .stumps i{display:block;width:7px;height:74px;background:var(--marigold);border:2px solid var(--ink);border-radius:3px}
.fl-load .bails{position:absolute;right:28px;bottom:112px;width:42px;height:7px;background:var(--marigold);border:2px solid var(--ink);border-radius:3px;animation:bails 1.8s infinite}
.fl-load .ball{position:absolute;left:0;bottom:36px;width:30px;height:30px;border-radius:50%;background:var(--pink);border:3px solid var(--ink);animation:bowl 1.8s cubic-bezier(.4,0,.6,1) infinite}
.fl-load .ball:after{content:"";position:absolute;inset:11px -2px;border-top:2px dashed var(--lime);border-bottom:2px dashed var(--lime);animation:spin .3s linear infinite}
.fl-load .bub{position:absolute;left:46%;top:6px;width:74px;animation:bounce .6s ease-in-out infinite alternate}
.fl-load .row{display:flex;align-items:flex-end;gap:26px;padding:6px 22px 4px;flex-wrap:wrap}
.fl-load .num{min-width:150px;text-align:right;font-variant-numeric:tabular-nums;font:900 96px/.85 "Big Shoulders Display";color:var(--marigold);counter-reset:n var(--num);animation:countloop 2.4s linear infinite}
.fl-load .num:after{content:counter(n)}
.fl-load .lbl{font:900 30px/1 "Big Shoulders Display";letter-spacing:.06em}
.fl-load .lines{position:relative;height:30px;flex:1;min-width:280px;font:800 22px/30px "Bricolage Grotesque"}
.fl-load .lines span{position:absolute;left:0;top:0;opacity:0;animation:cycle 8s infinite}
.fl-load .lines span:nth-child(2){animation-delay:2s}.fl-load .lines span:nth-child(3){animation-delay:4s}.fl-load .lines span:nth-child(4){animation-delay:6s}
.fl-load .prog{height:16px;margin:12px 22px 20px;border:3px solid var(--ink);border-radius:10px;background:var(--ink);overflow:hidden}
.fl-load .prog i{display:block;height:100%;width:100%;background:repeating-linear-gradient(-45deg,var(--marigold) 0 14px,#ffd36b 14px 28px);background-size:40px 40px;animation:stripes .6s linear infinite,grow 14s ease-out forwards;transform-origin:left}
@keyframes bowl{0%{left:0;bottom:36px;opacity:1}40%{left:40%;bottom:112px}58%{left:62%;bottom:36px}80%{left:calc(100% - 84px);bottom:72px;opacity:1}100%{left:calc(100% - 84px);bottom:72px;opacity:0}}
@keyframes stumps{0%,74%{transform:rotate(0)}80%{transform:rotate(22deg) translateX(6px)}92%{transform:rotate(-6deg)}100%{transform:rotate(0)}}
@keyframes bails{0%,74%{transform:none;opacity:1}86%{transform:translate(40px,-60px) rotate(220deg);opacity:1}95%{opacity:0}100%{transform:none;opacity:0}}
@keyframes spin{to{transform:rotate(360deg)}}
.fl-load .howzat{position:absolute;right:96px;top:4px;background:var(--lime);color:var(--maroon);border:3px solid var(--ink);border-radius:14px;padding:4px 12px;font:800 24px/1 "Bricolage Grotesque";opacity:0;transform-origin:bottom right;animation:howzat 1.8s infinite}
@keyframes howzat{0%,76%{opacity:0;transform:scale(.3) rotate(-10deg)}82%{opacity:1;transform:scale(1.15) rotate(4deg)}88%,96%{opacity:1;transform:none}100%{opacity:0}}
@keyframes bounce{from{transform:translateY(0) rotate(-6deg)}to{transform:translateY(-14px) rotate(6deg)}}
@keyframes countloop{from{--num:0}to{--num:var(--to)}}
@keyframes cycle{0%{opacity:0;transform:translateY(14px)}5%,22%{opacity:1;transform:none}27%,100%{opacity:0;transform:translateY(-14px)}}
@keyframes stripes{to{background-position:40px 0}}
@keyframes grow{from{transform:scaleX(.03)}to{transform:scaleX(.94)}}
@keyframes blink{50%{opacity:.2}}
@keyframes bob{50%{transform:translateY(-4px)}}
/* ===== results celebration ===== */
.fl-board{position:relative}
.fl-petals{position:absolute;inset:0;pointer-events:none;overflow:hidden;z-index:3}
.fl-petals i{position:absolute;top:-24px;width:14px;height:20px;border-radius:50% 50% 50% 0;opacity:0;animation:petal 2.6s ease-in forwards}
@keyframes petal{0%{opacity:1;transform:translateY(0) rotate(0)}100%{opacity:0;transform:translateY(420px) translateX(var(--dx)) rotate(540deg)}}
.fl-verdict{animation:slam .5s 1.3s both}
@keyframes slam{0%{opacity:0;transform:scale(2.6) rotate(-8deg)}60%{opacity:1;transform:scale(.92)}100%{opacity:1;transform:none}}
.fl-board .top{animation:flip .6s both}@keyframes flip{from{transform:rotateX(90deg)}to{transform:none}}
.fit .n.cnt{counter-reset:n var(--num);animation:count 1.1s .3s ease-out both}.fit .n.cnt:after{content:counter(n)}
.fit .bar{transform-origin:left;animation:barfill 1.2s .4s cubic-bezier(.2,.9,.3,1.2) both}
@keyframes barfill{from{transform:scaleX(0)}to{transform:scaleX(1)}}
h1,h2,h3,h4,.stSubheader,[data-testid="stHeading"] *{font-family:"Bricolage Grotesque",system-ui,sans-serif !important;font-weight:800 !important;letter-spacing:-.02em;color:var(--ink)}
.block-container{padding-top:4.2rem;max-width:1150px}
.fl-fresh{background:var(--lime);border:3px solid var(--ink);border-radius:12px;padding:10px 14px;font-size:14px;margin-bottom:10px}.fl-fresh b{font:900 22px/1 "Big Shoulders Display";color:var(--maroon)}
/* hero */
.fl-hero{background:var(--maroon);color:var(--lime);border:4px solid var(--ink);border-radius:20px;padding:26px 32px 0;margin-bottom:22px;
  box-shadow:8px 8px 0 var(--ink);position:relative;overflow:hidden}
.fl-brand{display:flex;align-items:center;gap:12px}.fl-bubble{width:64px;height:58px;animation:pop .7s cubic-bezier(.2,1.6,.4,1) both;transform-origin:20% 90%}
.fl-brand:hover .fl-bubble{animation:wiggle .5s}
.fl-wm{font:800 40px/1 "Bricolage Grotesque";color:var(--lime);letter-spacing:-1.5px}
.fl-h1{font:800 54px/1.02 "Bricolage Grotesque",system-ui,sans-serif;letter-spacing:-.03em;color:var(--lime);margin:18px 0 6px}
.fl-h1 span{position:relative;display:inline-block}
.fl-h1 span:after{content:"";position:absolute;left:0;bottom:-4px;height:7px;width:100%;background:var(--pink);transform-origin:left;animation:draw .9s .5s ease-out both}
.fl-hero p{font-size:18px;margin:14px 0 22px;max-width:640px;color:var(--lime)}
.fl-ticker{margin:0 -32px;background:var(--ink);color:var(--lime);overflow:hidden;white-space:nowrap;border-top:4px solid var(--ink)}
.fl-ticker div{display:inline-block;padding:10px 0;font:900 20px/1 "Big Shoulders Display";letter-spacing:.06em;animation:marq 28s linear infinite}
.fl-ticker b{color:var(--marigold)}.fl-ticker i{font-style:normal;color:var(--turq)}
/* comic panels */
.fl-panel{border:4px solid var(--ink);border-radius:6px;padding:14px;height:100%;min-height:150px;animation:rise .6s both}
.fl-panel.p1{background:var(--marigold)}.fl-panel.p2{background:var(--turq);animation-delay:.15s}.fl-panel.p3{background:var(--maroon);animation-delay:.3s}
.fl-say{background:#fff;color:var(--ink);border:3px solid var(--ink);border-radius:14px;padding:12px 14px;font-size:15px;line-height:1.4}
.fl-say small{display:block;font:700 12px/1 ui-monospace,Menlo,monospace;letter-spacing:.08em;margin-bottom:6px}
.fl-say b{font-family:"Bricolage Grotesque";font-weight:800;font-size:17px}
/* buttons */
.stButton button,.stDownloadButton button,[data-testid="stFormSubmitButton"] button{border:3px solid var(--ink) !important;border-radius:99px !important;
  font-weight:700 !important;box-shadow:3px 3px 0 var(--ink);transition:transform .08s,box-shadow .08s}
.stButton button:active,[data-testid="stFormSubmitButton"] button:active{transform:translate(3px,3px) scale(.98);box-shadow:0 0 0 var(--ink)}
[data-testid="stFormSubmitButton"] button{background:var(--marigold) !important;color:var(--ink) !important;font-size:18px !important;padding:12px !important}
[data-testid="stFormSubmitButton"] button p{font-size:18px !important;font-weight:800;font-family:"Bricolage Grotesque" !important}
[data-testid="stForm"]{border:4px solid var(--ink) !important;border-radius:16px;background:#fff;box-shadow:6px 6px 0 var(--ink)}
/* scoreboard */
.fl-board{background:var(--ink);border:4px solid var(--ink);border-radius:18px;overflow:hidden;margin:6px 0 18px;box-shadow:8px 8px 0 var(--maroon)}
.fl-board .top{background:var(--maroon);color:var(--lime);font:900 24px/1 "Big Shoulders Display";letter-spacing:.05em;padding:14px 22px;text-transform:uppercase}
.fl-board .row{display:flex;align-items:flex-end;gap:42px;padding:18px 26px 8px;flex-wrap:wrap}
.fl-n{font:900 120px/.85 "Big Shoulders Display";color:var(--lime)}
.fl-n.cnt{counter-reset:n var(--num);animation:count 1.2s .2s ease-out both}.fl-n.cnt:after{content:counter(n)}
.fl-n.in{color:var(--marigold)}.fl-l{font:900 40px/1 "Big Shoulders Display";color:var(--lime);margin-left:6px}.fl-l.in{color:var(--marigold)}
.fl-chk{margin-left:auto;font:900 30px/1 "Big Shoulders Display";color:#B9BCC6;letter-spacing:.04em;align-self:flex-start}
.fl-verdict{display:inline-block;margin:6px 26px 20px;padding:6px 14px;border-radius:99px;font:800 14px/1.2 Inter;text-transform:uppercase;letter-spacing:.06em;border:2px solid var(--lime)}
.v-strong{background:var(--turq);color:var(--ink)}.v-moderate{background:var(--marigold);color:var(--ink)}.v-weak{background:var(--pink);color:#fff}
.fl-board .sum{color:var(--lime);padding:0 26px 22px;font-size:17px;line-height:1.5}
/* match cards */
.card{border:3px solid var(--ink);border-radius:14px;padding:16px 18px;margin-bottom:14px;background:#fff;box-shadow:5px 5px 0 var(--ink);animation:rise .5s both}
.card.mcard{display:flex;gap:16px;align-items:stretch}
.card .body{flex:1}.card .name{font:800 20px/1.2 "Bricolage Grotesque"}.card .meta{color:#4A4E5A;font-size:13.5px;margin:3px 0 8px}
.card .angle{font-size:14px;margin-top:6px}.card .angle b{color:var(--maroon)}
.fit{width:92px;flex:none;background:var(--ink);border-radius:10px;color:var(--lime);text-align:center;padding:10px 6px;display:flex;flex-direction:column;justify-content:center}
.fit .n{font:900 46px/.9 "Big Shoulders Display"}.fit small{font:700 11px/1.2 Inter;letter-spacing:.08em;color:#B9BCC6}
.fit .bar{height:6px;border-radius:3px;margin-top:8px}.ok{color:var(--turq);font-weight:800}
.panel{background:#fff;border:3px solid var(--ink);border-radius:18px;padding:14px 18px;min-height:90px;position:relative;margin-bottom:22px}
.panel:after{content:"";position:absolute;left:34px;bottom:-16px;width:22px;height:22px;background:#fff;border-right:3px solid var(--ink);border-bottom:3px solid var(--ink);transform:skewY(35deg) rotate(10deg)}
.panel b:first-child{font-family:"Bricolage Grotesque";font-size:18px;color:var(--maroon)}
.step,.card,.panel,.fl-say{color:var(--ink) !important}.card *,.panel *,.fl-say *{color:inherit}
.card a,.panel a,.stMarkdown a{color:var(--maroon) !important;font-weight:600}
.card .fit,.card .fit .n{color:var(--lime) !important}.card .fit small{color:#B9BCC6 !important}
[data-testid="stAlert"]>div{background:#fff !important;border:3px solid var(--ink);border-radius:12px;color:var(--ink) !important}[data-testid="stAlert"] *{color:var(--ink) !important}
.fl-foot{margin-top:30px;background:var(--maroon);color:var(--lime);border-radius:14px;padding:16px 22px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;font-size:14px}
.fl-foot b{font-family:"Bricolage Grotesque"}.fl-foot .tel{font-family:"Noto Sans Telugu";color:var(--marigold)}
@keyframes pop{0%{transform:scale(0) rotate(-20deg)}100%{transform:scale(1)}}
@keyframes wiggle{25%{transform:rotate(-8deg)}75%{transform:rotate(8deg)}}
@keyframes draw{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes marq{from{transform:translateX(0)}to{transform:translateX(-50%)}}
@keyframes rise{from{opacity:0;transform:translateY(18px) rotate(-1deg)}to{opacity:1;transform:none}}
@keyframes count{from{--num:0}to{--num:var(--to)}}
@media (max-width:700px){.fl-h1{font-size:36px}.fl-n{font-size:80px}.card{flex-direction:column}.fit{width:auto}}
@media (prefers-reduced-motion:reduce){*{animation:none !important}}
</style>""", unsafe_allow_html=True)

EXAMPLE = {"company_name": "CareBridge", "sector": "Health care & digital health", "keywords": "remote patient follow-up",
           "stage": "Seed", "amount": "1.5M", "city": "Austin", "country": "United States",
           "pitch": "Remote follow-up care that keeps discharged patients from being readmitted.",
           "use_of_funds": "Hire two nurses and launch with three hospital partners", "recent_first": True, "max_matches": 5}



@st.cache_data
def get_verified():
    return load_records(os.path.join(HERE, "data", "capitalmatch_data.csv"))


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def get_live_news():
    return live_news()  # never raises; returns ([], message) if feeds are down


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def get_live_sec():
    return live_sec()  # never raises; returns ([], message) if the SEC feed is down


@st.cache_data
def get_investors():
    return load_investors(os.path.join(HERE, "data", "investor_links", "investor_links.csv"))


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def link_status(url):
    return check_link(url)


def api_key():
    try:
        return st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        return os.environ.get("GEMINI_API_KEY", "")


def fill_example():
    for k, v in EXAMPLE.items():
        st.session_state[k] = v
    st.session_state.pop("result", None)


def clear_form():
    for k in EXAMPLE:
        st.session_state[k] = (None if k in ("sector", "stage", "country") else
                               True if k == "recent_first" else 5 if k == "max_matches" else "")
    st.session_state.pop("result", None)


try:
    verified = get_verified()
except Exception:
    st.error("The funding data could not be loaded right now. Please refresh the page in a minute.")
    st.stop()
_boot = st.empty()
_boot.markdown(loader_html("WARMING UP", len(verified), ["Fetching this week's funding news…", "Pulling live SEC Form D filings…",
               "Running the quality gate…", "Rolling out the pitch…"]), unsafe_allow_html=True)
live, live_note = get_live_news()
sec_live, sec_note = get_live_sec()
_boot.empty()
records, n_live = merge_records(verified, live + sec_live)
try:
    investors = get_investors()
except Exception:
    investors = []
st.session_state.setdefault("recent_first", True)
st.session_state.setdefault("max_matches", 5)

# ---------------------------------------------------------------- header (empty state explains itself)
st.markdown(f"""<div class="fl-hero"><div class="fl-brand">{BUBBLE.format(o='#FBF3E4')}<span class="fl-wm">fundlight</span></div>
<div class="fl-h1" role="heading" aria-level="1">Stop pitching <span>400 investors.</span></div>
<p>Find the 5 who actually fund companies like yours, with the evidence to check. Fewer pitches. Better aim.</p>
<div class="fl-ticker"><div>{(f"<b>{len(records)}</b> FUNDING RECORDS &nbsp;·&nbsp; <i>✓</i> LIVE SEC FILINGS &nbsp;·&nbsp; <i>✓</i> THIS WEEK'S FUNDING NEWS &nbsp;·&nbsp; FIT SCORE OUT OF 100 &nbsp;·&nbsp; EVERY DEAL LINKS TO ITS SOURCE &nbsp;·&nbsp; NO PERSONAL CONTACT DETAILS, EVER &nbsp;·&nbsp; " * 4)}</div></div></div>""",
            unsafe_allow_html=True)
c1, c2, c3 = st.columns(3)
c1.markdown("<div class='fl-panel p1'><div class='fl-say'><small>1 · YOU</small><b>“Seed round, events app, raising $1M.”</b><br>Sector, stage, amount and a one-line pitch. One minute, plain English.</div></div>", unsafe_allow_html=True)
c2.markdown(f"<div class='fl-panel p2'><div class='fl-say'><small>2 · FUNDLIGHT</small><b>Checks {len(records)} real funding records.</b><br>Crunchbase history, live SEC Form D filings and this week's funding news.</div></div>", unsafe_allow_html=True)
c3.markdown("<div class='fl-panel p3'><div class='fl-say'><small>3 · YOU AGAIN</small><b>“Oh. So it's these 5, and here's why.”</b><br>Fit scores, the deals ruled out, and official pages to apply.</div></div>", unsafe_allow_html=True)

newest, n_recent = freshness(records)
with st.sidebar:
    st.header("About the data")
    st.markdown(f"<div class='fl-fresh'><b>FRESHNESS</b><br>Newest record {newest} · {n_recent} records from the last 12 months</div>", unsafe_allow_html=True)
    st.caption(f"**Live update** (refreshed every 6 hours): {n_live} new records added. {live_note}; {sec_note}. "
               "If a live source is down, the app uses the verified snapshot.")
    st.markdown(f"""**{len(records)} funding records** from three public sources:
- **Crunchbase history:** sector, stage, and amount for startups funded up to Dec 2014
- **SEC Form D filings:** companies and funds legally raising money right now (live)
- **Funding news:** recent rounds from TechCrunch and Crunchbase News (live; each story must name a company, a date, and a link to be used)
- **Where to apply:** official application pages of early-stage investors, checked live. Fundlight never shows personal contact details.

**Good to know**
- Most comparable deals are historical, so Fundlight tells you the *kind* of investor to target rather than naming individual funds.
- Every match links to its source, so you can check it before you pitch.
- Your answers are sent to Google's Gemini to write the analysis. Don't enter confidential information.""")

st.write("")
b1, b2, _ = st.columns([1.3, 1, 4])
b1.button("Try an example raise", on_click=fill_example, help="Fills the form with a sample health-care founder so you can see a full report.")
b2.button("Clear form", on_click=clear_form)

# ---------------------------------------------------------------- input form (Data Contract: founder profile)
with st.form("founder"):
    st.subheader("Describe your raise")
    a, b = st.columns(2)
    company = a.text_input("Company name", key="company_name", placeholder="e.g. CareBridge")
    sector = b.selectbox("Sector", list(SECTORS) + ["Other"], index=None, key="sector",
                         placeholder="Choose the sector that fits best",
                         help="We use this to find deals in the same market as yours.")
    keywords = a.text_input("A few words about what you do (optional)", key="keywords",
                            placeholder="e.g. remote patient follow-up, insurance claims",
                            help="Extra words help us find deals in a niche the sector list doesn't cover.")
    stage = b.selectbox("Stage of this round", STAGES, index=None, key="stage", placeholder="Choose your stage",
                        help="Pre-seed: idea or first product. Seed: early users or revenue. Series A/B: growing and scaling.")
    amount = a.text_input("How much are you raising (USD)?", key="amount", placeholder="e.g. 1.5M or 750K",
                          help="Type a number like 1500000, 1.5M, or 750K.")
    country = b.selectbox("Country", list(COUNTRIES), index=None, key="country", placeholder="Where is your company based?")
    city = a.text_input("City (optional)", key="city", placeholder="e.g. Austin")
    pitch = st.text_area("Your one-line pitch", key="pitch", max_chars=300,
                         placeholder="e.g. Remote follow-up care that keeps discharged patients from being readmitted.",
                         help="One or two sentences. The AI uses this to tell truly similar deals from look-alikes.")
    use_of_funds = st.text_input("What will this round pay for? (optional)", key="use_of_funds",
                                 placeholder="e.g. hire 2 engineers and launch in 3 new cities",
                                 help="Helps the AI suggest how to open the conversation with investors.")
    o1, o2 = st.columns(2)
    recent_first = o1.checkbox("Prioritize recent deals (last 12 months)", key="recent_first",
                               help="Ranks the newest SEC filings and funding news above older historical deals.")
    max_matches = o2.selectbox("How many matches to show", [5, 8], key="max_matches")
    go = st.form_submit_button("Find who to pitch →", type="primary", use_container_width=True)

if go:
    form = {"company_name": company or "", "sector": sector, "keywords": keywords or "", "stage": stage,
            "amount": amount or "", "city": (city or "").strip(), "country": country, "pitch": pitch or "",
            "use_of_funds": (use_of_funds or "").strip(), "max_matches": max_matches or 5,
            "recent_first": bool(recent_first)}
    try:
        problems = []
        if not stage: problems.append("Please choose the stage of this round.")
        if not country: problems.append("Please choose the country your company is based in.")
        try:
            validate(form)
        except InputProblem as e:
            problems = str(e).split("\n") + problems
        if problems:
            raise InputProblem("\n".join(problems))
        form["sector_keywords"] = SECTORS.get(sector, "")
        form["country_code"] = COUNTRIES.get(country, "")
        _load = st.empty()
        _load.markdown(loader_html("THIRD UMPIRE · DECISION PENDING", len(records),
                       [f"Checking {len(records)} real funding records…", "Reading your one-line pitch…",
                        "Ruling out the look-alikes…", "Writing the reasons, one by one…"]), unsafe_allow_html=True)
        cands = shortlist(form, records, n=12 if (max_matches or 5) <= 5 else 16, recent_first=bool(recent_first))
        if not cands:
            _load.empty()
            st.session_state.pop("result", None)
            st.info("We couldn't find any deals similar to yours in the current data. Try a broader sector, or add a few "
                    "keywords that describe what you do, then press **Find who to pitch** again.")
        else:
            res, err = call_gemini(build_prompt(form, cands), api_key())
            result = check_answer(res, err, cands, max_matches=form["max_matches"])
            st.session_state["result"] = {"form": form, "result": result, "n": len(cands)}
        _load.empty()
    except InputProblem as e:
        st.session_state.pop("result", None)
        st.error("**A few things need fixing before we can search:**\n\n" + "\n".join(f"- {p}" for p in str(e).split("\n")))
    except Exception:
        st.session_state.pop("result", None)
        st.error("Something went wrong on our side while building your report. Please press **Find who to pitch** again. "
                 "If it keeps happening, wait a minute and retry.")

# ---------------------------------------------------------------- output (Conductor Brief Part 4, step 4)
if "result" in st.session_state:
    f = st.session_state["result"]["form"]; r = st.session_state["result"]["result"]
    n = st.session_state["result"]["n"]; a = r["analysis"]; q = a["match_quality"]
    st.divider()
    st.subheader(f"Your matches: {f['company_name']}")
    if r["status"] == "fallback":
        st.warning(f"Our AI analyst wasn't available ({r['problem']}), so these results use our matching rules only. "
                   "They're still real deals, but without the written analysis. Press **Find who to pitch** again in a minute for the full report.")
    kept, ruled = len(a["top_matches"]), len(a["rejected"])
    st.markdown(f"""<div class="fl-board">{PETALS}<div class="top">Your raise · {e(f.get('stage'))} · {e(f['company_name'])}</div>
<div class="row"><div><span class="fl-n in cnt" style="--to:{kept}" aria-label="{kept}"></span><span class="fl-l in">IN</span></div>
<div><span class="fl-n cnt" style="--to:{ruled}" aria-label="{ruled}"></span><span class="fl-l">OUT</span></div>
<div class="fl-chk">{n} CHECKED</div></div>
<span class="fl-verdict v-{q}">{q} match</span><div class="sum">{e(a['summary'])}</div></div>""", unsafe_allow_html=True)
    st.caption(f"Data freshness: newest record {newest} · {n_recent} records from the last 12 months"
               + (" · recent deals prioritized" if f.get("recent_first") else ""))

    st.markdown("### Funding deals most like yours")
    if not a["top_matches"]:
        st.info("None of the closest deals were a real match. See *Deals the AI ruled out* below for the reasons.")
    for i, m in enumerate(a["top_matches"], 1):
        s = m["fit_score"]; colr = "#12A4A0" if s >= 75 else "#F2A007" if s >= 50 else "#D6336C"
        angle = f"<div class='angle'><b>Investor angle:</b> {e(m['investor_angle'])}</div>" if m.get("investor_angle") else ""
        named = f"<div class='angle'><b>Named investor:</b> {e(m['investor_names'])}</div>" if m.get("investor_names") else ""
        site = ("&nbsp;·&nbsp; <a href='" + e(investor_search_url(m['investor_names'])) + "' target='_blank'>Investor's website ↗</a>"
                if m.get('investor_names') else "")
        st.markdown(f"""<div class='card mcard' style='animation-delay:{i*0.08:.2f}s'><div class='body'><div class='name'>{i}. {e(m['company_name'])}</div>
<div class='meta'>{e(m.get('sector') or 'Sector not reported')} · {e(m.get('stage') or 'Stage not reported')} · {money(m.get('amount_usd'))}
{' · ' + e(m['geography']) if m.get('geography') else ''} · {e(m.get('date',''))} · <span class='ok'>✓</span> {e(m.get('source',''))}</div>
<div>{e(m['why'])}</div>{angle}{named}<div style='margin-top:8px'><a href='{e(m.get('source_url',''))}' target='_blank'>Check the source ↗</a>
&nbsp;·&nbsp; <a href='{e(deal_investors_url(m['company_name'], m.get('date')))}' target='_blank'>Find who invested ↗</a>{site}</div></div>
<div class='fit'><span class='n cnt' style='--to:{s}' aria-label='{s}'></span><small>FIT / 100</small><span class='bar' style='background:{colr};width:{max(s,8)}%'></span></div></div>""",
                    unsafe_allow_html=True)

    p1, p2 = st.columns(2)
    p1.markdown(f"<div class='panel'><b>Who to target</b><br>{e(a.get('target_investor_profile') or 'Not available for this run.')}</div>", unsafe_allow_html=True)
    p2.markdown(f"<div class='panel'><b>How to open the conversation</b><br>{e(a.get('outreach_tip') or 'Not available for this run.')}</div>", unsafe_allow_html=True)
    active = active_investors(f, records, directory=investors)
    st.markdown("### Investment funds active right now")
    if active:
        st.caption("These funds filed a Form D with the SEC in the last 12 months, which means they are raising or "
                   "deploying money now. Fundlight does not know each fund's focus, so check its website before you pitch.")
        for inv in active:
            st.markdown(f"<div class='card'><div class='name'>{e(inv['fund'])}</div>"
                        f"<div class='meta'>Filed {e(inv['date'])} · {e(inv['filing_name'])}</div>"
                        + (f"<div class='angle'>{e(inv['focus'])}</div>" if inv.get('focus') else "")
                        + f"<a href='{e(inv['filing_url'])}' target='_blank'>View SEC filing ↗</a> &nbsp;·&nbsp; "
                        + (f"<a href='{e(inv['website'])}' target='_blank'>Official website ↗</a></div>" if inv.get('website')
                           else f"<a href='{e(inv['search_url'])}' target='_blank'>Find website &amp; pitch page ↗</a></div>"),
                        unsafe_allow_html=True)
    else:
        st.caption("No recently active funds found in the current data. Try again later; this list refreshes every 6 hours.")
    if a["rejected"]:
        with st.expander(f"Deals the AI ruled out ({len(a['rejected'])}) and why"):
            for x in a["rejected"]:
                st.markdown(f"- **{md(x['company_name'])}**: {md(x['reason'])}")
    if a.get("data_gaps"):
        st.caption(f"What's missing from the data: {a['data_gaps']}")

    st.markdown("### Recent funding activity in your sector (last 90 days)")
    cutoff = (date.today() - timedelta(days=90)).isoformat()
    recent_recs = [x for x in records if (x.get("date") or "") >= cutoff]
    recent = [x for x in shortlist(f, recent_recs, n=20, recent_first=True) if "sector" in x["rule_reasons"]][:5]
    if recent:
        for x in recent:
            inv_txt = f" · led by **{md(x['investor_names'])}**" if x.get("investor_names") else ""
            st.markdown(f"- **{md(x['company_name'])}** · {md(x.get('stage') or 'stage not reported')} · {money(x.get('amount_usd'))} · "
                        f"{md(x['date'])}{inv_txt} · [read the source]({x.get('source_url','')})")
    else:
        st.caption("No funding announcements in your sector in the last 90 days yet. Live news is refreshed every 6 hours.")

    st.markdown("### Where to apply")
    st.caption("Official public application pages from early-stage investors who fund your stage, sector, and region. "
               "Links are checked live. Fundlight does not share personal contact details.")
    apply_list = match_investors(f, investors) if investors else []
    shown = 0
    for inv in apply_list:
        status = link_status(inv["url"])
        if status == "down":
            continue
        badge = "✓ link checked today" if status == "ok" else "ℹ️ couldn't auto-check, opens the official site"
        st.markdown(f"- **[{md(inv['name'])}]({inv['url']})** ({md(inv['type'])}): {md(inv['focus'])}. "
                    f"[{md(inv['link_label'])} ↗]({inv['url']}) · {badge}")
        shown += 1
    if not shown:
        st.caption("No matching application pages right now. Try a different stage or sector.")
    st.session_state["result"]["apply"] = [i for i in apply_list if link_status(i["url"]) != "down"]
    st.session_state["result"]["recent"] = recent
    st.download_button("⬇ Download this report",
                       report_html(f, r, len(records), st.session_state["result"].get("apply", []),
                                   st.session_state["result"].get("recent", []), active),
                       file_name=f"Fundlight_{f['company_name'].replace(' ', '_')}.html", mime="text/html")
    st.caption("Fit scores compare your raise with each deal's sector, stage, size, location, and timing, then the AI adjusts them "
               "after reading your pitch. Always check the source before you pitch.")

st.markdown(f"""<div class="fl-foot"><span><b>You shouldn't have to know the right people to find the right investors.</b></span>
<span>Made in Boston, from Hyderabad · <span class="tel">వెలుగు</span></span></div>""", unsafe_allow_html=True)
st.caption(VERSION)
