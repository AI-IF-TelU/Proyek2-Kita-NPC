"""DEP-03: simulator NPC Kita-NPC (Streamlit + Ollama lokal).

    streamlit run app/app.py

Mode Bandingkan: pesan yang sama dikirim ke E0 dan model fine-tuning, jawaban berdampingan.
Mode Roleplay: satu model aktif. Model dan alias dibaca dari deployment/models.json.
"""
from __future__ import annotations

import base64
import html
from pathlib import Path

import streamlit as st

import npc_chat

APP = Path(__file__).resolve().parent
MODE_COMPARE = "Compare (E0 vs fine-tuned)"
MODE_ROLEPLAY = "Roleplay (one model)"

st.set_page_config(page_title="Kita-NPC Simulator", page_icon="🍺", layout="wide")


@st.cache_data
def data_uri(rel_path: str) -> str:
    raw = (APP / rel_path).read_bytes()
    return "data:image/jpeg;base64," + base64.b64encode(raw).decode()


def shorten(text: str, limit: int = 220) -> str:
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


def stage(character: dict, player: dict, npc_line: str | None, player_line: str | None) -> None:
    """Panggung visual: background tempat, portrait NPC dan player, serta bubble ucapan terakhir."""
    npc_bubble = f'<div class="bubble npc">{html.escape(shorten(npc_line))}</div>' if npc_line else ""
    player_bubble = f'<div class="bubble player">{html.escape(shorten(player_line))}</div>' if player_line else ""
    st.markdown(
        f"""
<style>
.stage {{position:relative;height:340px;border-radius:14px;overflow:hidden;
  background:url('{data_uri(character["assets"]["background"])}') center/cover;
  box-shadow:0 4px 18px rgba(0,0,0,.35);font-family:'Trebuchet MS',sans-serif;}}
.stage .shade {{position:absolute;inset:0;background:linear-gradient(transparent 45%,rgba(0,0,0,.65));}}
.stage .place {{position:absolute;top:12px;left:16px;color:#ffe8b0;background:rgba(0,0,0,.55);
  padding:4px 12px;border-radius:8px;font-size:15px;letter-spacing:.5px;}}
.stage .actor {{position:absolute;bottom:14px;width:150px;text-align:center;}}
.stage .actor img {{width:150px;height:150px;border-radius:12px;border:3px solid #f2c46d;
  image-rendering:pixelated;box-shadow:0 2px 10px rgba(0,0,0,.6);}}
.stage .actor.npc {{left:18px;}} .stage .actor.player {{right:18px;}}
.stage .name {{margin-top:4px;color:#fff;background:rgba(0,0,0,.65);border-radius:6px;padding:2px 6px;font-size:13px;}}
.stage .bubble {{position:absolute;max-width:38%;padding:10px 14px;border-radius:14px;font-size:14px;
  line-height:1.35;color:#2b1d0e;background:#fff7e6;border:2px solid #f2c46d;box-shadow:0 2px 8px rgba(0,0,0,.4);}}
.stage .bubble.npc {{left:185px;bottom:120px;}} .stage .bubble.player {{right:185px;bottom:120px;background:#e9f3ff;border-color:#8bb8f0;}}
</style>
<div class="stage">
  <div class="shade"></div>
  <div class="place">📍 {html.escape(character["location"])}</div>
  {npc_bubble}{player_bubble}
  <div class="actor npc"><img src="{data_uri(character["assets"]["portrait"])}"/>
    <div class="name">{html.escape(character["name"])}</div></div>
  <div class="actor player"><img src="{data_uri(player["portrait"])}"/>
    <div class="name">{html.escape(player["name"])}</div></div>
</div>""",
        unsafe_allow_html=True,
    )


def show_history(history: list[dict], character: dict, player: dict) -> None:
    for m in history:
        if m["role"] == "user":
            with st.chat_message("user", avatar=str(APP / player["portrait"])):
                st.markdown(m["content"])
        else:
            with st.chat_message("assistant", avatar=str(APP / character["assets"]["portrait"])):
                st.markdown(m["content"])
                st.caption(f"⏱ {m['seconds']:.1f} s · {m['alias']}")


cfg = npc_chat.load_models()
presets = npc_chat.load_presets()
player = presets["player"]
characters = {c["id"]: c for c in presets["characters"]}

# ---------- Sidebar ----------
with st.sidebar:
    st.title("🗡️ Kita-NPC Simulator")
    ready, status = npc_chat.server_status(cfg)
    (st.success if ready else st.error)(status)

    char_id = st.selectbox("Character preset", list(characters),
                           format_func=lambda i: f"{characters[i]['name']} — {characters[i]['role']}")
    character = characters[char_id]
    mode = st.radio("Mode", [MODE_COMPARE, MODE_ROLEPLAY])
    if mode == MODE_COMPARE:
        active = list(cfg["compare"])
    else:
        keys = list(cfg["models"])
        model_key = st.selectbox("Model", keys, index=keys.index(cfg["default"]),
                                 format_func=lambda k: cfg["models"][k]["label"])
        active = [model_key]

    session_key = f"{char_id}|{'+'.join(active)}"
    if st.button("🔄 Reset session", use_container_width=True):
        st.session_state.pop(session_key, None)

    st.markdown("**Quick prompts**")
    quick = None
    for i, prompt in enumerate(character["quick_prompts"]):
        if st.button(prompt, key=f"quick-{char_id}-{i}", use_container_width=True):
            quick = prompt

    st.caption("Models: " + ", ".join(f"{m['label']} = `{m['alias']}`" for m in cfg["models"].values()))

histories: dict[str, list[dict]] = st.session_state.setdefault(session_key, {k: [] for k in active})

# ---------- Input ----------
user_text = st.chat_input(f"Say something to {character['name'].split()[0]}…") or quick
error = None
if user_text:
    if not ready:
        error = status
    else:
        replies = {}
        with st.spinner(f"{character['name'].split()[0]} is thinking…"):
            try:
                for key in active:
                    msgs = npc_chat.build_messages(character, histories[key], user_text)
                    replies[key] = npc_chat.chat(cfg, key, msgs)
            except npc_chat.OllamaError as e:
                error = f"{e} Check that `ollama serve` is running, then send the message again."
        if not error:  # simpan giliran hanya jika semua model menjawab, agar riwayat tetap sejajar
            for key, reply in replies.items():
                histories[key] += [
                    {"role": "user", "content": user_text},
                    {"role": "assistant", "content": reply.text, "seconds": reply.seconds,
                     "alias": cfg["models"][key]["alias"]},
                ]

# ---------- Stage ----------
main_key = active[-1]  # fine-tuning di Mode Bandingkan, model terpilih di Roleplay
last = histories[main_key]
stage(character, player,
      npc_line=last[-1]["content"] if last else None,
      player_line=last[-2]["content"] if len(last) >= 2 else None)

with st.expander("📜 Lihat Kartu Persona v2"):
    st.code(npc_chat.system_card(character), language=None)
    st.caption("Sent as the `system` message. The Modelfile has no SYSTEM, so this card defines the NPC.")

if error:
    st.error(error)

# ---------- Dialog ----------
if mode == MODE_COMPARE:
    cols = st.columns(len(active))
    for col, key in zip(cols, active):
        with col:
            st.subheader(cfg["models"][key]["label"])
            show_history(histories[key], character, player)
else:
    st.subheader(cfg["models"][active[0]]["label"])
    show_history(histories[active[0]], character, player)

if not any(histories.values()):
    st.info(f"Greet {character['name'].split()[0]} or pick a quick prompt in the sidebar.")
