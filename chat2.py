"""
Cerebras Streamlit Chatbot — Giao diện web đẹp, chạy local
Cài: pip install streamlit cerebras-cloud-sdk
Chạy: streamlit run streamlit_chat.py
"""

import os
import json
from datetime import datetime
import streamlit as st
from cerebras.cloud.sdk import Cerebras

# ─── CẤU HÌNH ────────────────────────────────────────────────────────────────
MODELS = {
    "zai-glm-4.7"  : "zai-glm-4.7",
    "gpt-oss-120b"  : "gpt-oss-120b"
}
DEFAULT_MODEL  = "zai-glm-4.7"
MAX_TOKENS     = 1024
MAX_HISTORY_TURNS = 10  # Context window 8K của free tier

# ─── PAGE CONFIG ─────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Cerebras Chat",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── CSS ─────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Font */
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Inter:wght@400;500;600&display=swap');
    
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    
    /* Main container */
    .main .block-container { padding-top: 1rem; max-width: 900px; }
    
    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0f0f23 0%, #1a1a3e 100%);
    }
    [data-testid="stSidebar"] * { color: #e2e8f0 !important; }
    
    /* Chat messages */
    [data-testid="stChatMessage"] {
        border-radius: 12px;
        margin-bottom: 8px;
        border: 1px solid rgba(255,255,255,0.06);
    }
    
    /* User message */
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        background: linear-gradient(135deg, #1e3a5f 0%, #1a2744 100%);
    }
    
    /* Assistant message */
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-assistant"]) {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    }
    
    /* Input box */
    [data-testid="stChatInputContainer"] {
        border-top: 1px solid rgba(255,255,255,0.1);
        padding-top: 1rem;
    }
    
    /* Header */
    .chat-header {
        text-align: center;
        padding: 1.5rem 0 1rem;
        border-bottom: 1px solid rgba(255,255,255,0.08);
        margin-bottom: 1.5rem;
    }
    .chat-header h1 {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.8rem;
        background: linear-gradient(135deg, #60a5fa, #a78bfa, #34d399);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
    }
    .chat-header p {
        color: #64748b;
        font-size: 0.85rem;
        margin: 4px 0 0;
    }
    
    /* Stats bar */
    .stats-bar {
        display: flex;
        gap: 12px;
        padding: 8px 0;
        font-size: 0.75rem;
        color: #475569;
    }
    .stat-item {
        background: rgba(255,255,255,0.04);
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 6px;
        padding: 4px 10px;
    }
    
    /* Token warning */
    .token-warning {
        background: rgba(251, 191, 36, 0.1);
        border: 1px solid rgba(251, 191, 36, 0.3);
        border-radius: 8px;
        padding: 8px 12px;
        font-size: 0.8rem;
        color: #fbbf24;
        margin-bottom: 8px;
    }
    
    code { font-family: 'JetBrains Mono', monospace; font-size: 0.85em; }
</style>
""", unsafe_allow_html=True)

# ─── SESSION STATE INIT ───────────────────────────────────────────────────────
# st.session_state tồn tại suốt phiên browser — đây là "memory" của chatbot
if "messages" not in st.session_state:
    st.session_state.messages = []           # List dict {role, content}
if "model" not in st.session_state:
    st.session_state.model = DEFAULT_MODEL
if "total_messages" not in st.session_state:
    st.session_state.total_messages = 0

# ─── SIDEBAR ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Cài đặt")

    # API Key input
    api_key = st.text_input(
        "Cerebras API Key",
        value=os.environ.get("CEREBRAS_API_KEY", ""),
        type="password",
        placeholder="csk-...",
        help="Lấy tại cloud.cerebras.ai"
    )

    # Model selector
    st.session_state.model = st.selectbox(
        "Model",
        options=list(MODELS.keys()),
        format_func=lambda x: MODELS[x],
        index=0,
    )

    # Temperature
    temperature = st.slider("Temperature", 0.0, 1.5, 0.7, 0.05,
                            help="Thấp = ổn định hơn, Cao = sáng tạo hơn")

    # Max tokens
    max_tokens = st.slider("Max tokens / response", 256, 2048, MAX_TOKENS, 128)

    # Context turns info
    used_turns = len(st.session_state.messages) // 2
    st.markdown(f"""
    <div style='margin-top:12px; padding:10px; background:rgba(255,255,255,0.04); 
                border-radius:8px; font-size:0.78rem; color:#94a3b8;'>
        <b>Context:</b> {used_turns}/{MAX_HISTORY_TURNS} lượt<br>
        <b>Messages:</b> {len(st.session_state.messages)}<br>
        <b>Free tier:</b> 8K context window
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # System prompt
    system_prompt = st.text_area(
        "System Prompt",
        value="Bạn là AI assistant thông minh. Trả lời ngắn gọn và chính xác.",
        height=100,
    )

    st.markdown("---")

    # Export history
    if st.button("📥 Export History (JSON)", use_container_width=True):
        data = {
            "exported_at": datetime.now().isoformat(),
            "model": st.session_state.model,
            "messages": st.session_state.messages
        }
        st.download_button(
            "⬇️ Download",
            data=json.dumps(data, ensure_ascii=False, indent=2),
            file_name=f"chat_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
            mime="application/json",
            use_container_width=True,
        )

    # Clear chat
    if st.button("🗑️ Xóa hội thoại", use_container_width=True, type="secondary"):
        st.session_state.messages = []
        st.rerun()

# ─── MAIN AREA ────────────────────────────────────────────────────────────────
st.markdown("""
<div class="chat-header">
    <h1>🧠 Cerebras Chat</h1>
    <p>Powered by Cerebras WSE · Fastest inference on earth</p>
</div>
""", unsafe_allow_html=True)

# Cảnh báo context khi gần đầy
if len(st.session_state.messages) >= MAX_HISTORY_TURNS * 2 * 0.8:
    st.markdown("""
    <div class="token-warning">
        ⚠️ Hội thoại dài, context window gần đầy. Các tin nhắn cũ sẽ bị loại bỏ.
        Dùng nút "Xóa hội thoại" để bắt đầu lại nếu cần.
    </div>
    """, unsafe_allow_html=True)

# Hiển thị toàn bộ messages trong session
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ─── CHAT INPUT & RESPONSE ────────────────────────────────────────────────────
if prompt := st.chat_input("Nhắn tin... (Shift+Enter để xuống dòng)"):
    # Kiểm tra API key
    if not api_key:
        st.error("⚠️ Vui lòng nhập Cerebras API Key ở sidebar")
        st.stop()

    # Hiển thị user message ngay lập tức
    st.chat_message("user").markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})

    # Build context để gửi lên API (giữ MAX_HISTORY_TURNS lượt cuối)
    max_msgs = MAX_HISTORY_TURNS * 2
    context = st.session_state.messages[-max_msgs:]

    messages_payload = [
        {"role": "system", "content": system_prompt}
    ] + context

    # Gọi API với streaming
    client = Cerebras(api_key=api_key)

    with st.chat_message("assistant"):
        response_placeholder = st.empty()
        full_response = ""

        try:
            stream = client.chat.completions.create(
                model=st.session_state.model,
                messages=messages_payload,
                max_tokens=max_tokens,
                temperature=temperature,
                stream=True,   # ← Streaming: nhận từng chunk
            )

            # Streaming loop: cập nhật UI sau mỗi chunk
            for chunk in stream:
                delta = chunk.choices[0].delta
                if delta and delta.content:
                    full_response += delta.content
                    # Hiển thị progressive — thêm cursor ▌ khi đang generate
                    response_placeholder.markdown(full_response + "▌")

            # Xóa cursor khi xong
            response_placeholder.markdown(full_response)

        except Exception as e:
            err_msg = str(e)
            if "429" in err_msg:
                full_response = "⚠️ Rate limit! Free tier: 30 req/phút, 1M token/ngày. Chờ chút rồi thử lại."
            elif "401" in err_msg:
                full_response = "⚠️ API Key không hợp lệ. Kiểm tra lại trong sidebar."
            else:
                full_response = f"⚠️ Lỗi: {err_msg}"
            response_placeholder.error(full_response)

    # Lưu response vào history
    st.session_state.messages.append({"role": "assistant", "content": full_response})
    st.session_state.total_messages += 1

# Empty state khi chưa có tin nhắn
if not st.session_state.messages:
    st.markdown("""
    <div style='text-align:center; padding:3rem; color:#475569;'>
        <div style='font-size:3rem; margin-bottom:1rem;'>💬</div>
        <div style='font-size:1.1rem; font-weight:600; color:#64748b;'>Bắt đầu hội thoại</div>
        <div style='font-size:0.85rem; margin-top:0.5rem;'>Nhập tin nhắn bên dưới để chat với Cerebras AI</div>
    </div>
    """, unsafe_allow_html=True)