import os
import json
import streamlit as st
from datetime import datetime
from cerebras.cloud.sdk import Cerebras

# ==========================================
# CẤU HÌNH & TIỆN ÍCH LƯU TRỮ
# ==========================================
HISTORY_FILE = "chat_history.json"  # File lưu trữ lịch sử

def load_chat_history():
    """Tải lịch sử chat từ file JSON"""
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_chat_history(messages):
    """Lưu lịch sử chat xuống file JSON"""
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=4)

def format_history_for_export(messages):
    """Chuyển đổi lịch sử sang định dạng Text dễ đọc để tải về"""
    text_content = f"Lịch sử Chat Cerebras - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    text_content += "=" * 60 + "\n\n"
    for msg in messages:
        role = "👤 Bạn" if msg["role"] == "user" else "🤖 Bot"
        text_content += f"[{role}] ({datetime.now().strftime('%H:%M:%S')}):\n{msg['content']}\n\n"
        text_content += "-" * 40 + "\n\n"
    return text_content

# ==========================================
# CẤU HÌNH TRANG STREAMLIT
# ==========================================
st.set_page_config(
    page_title="Cerebras Chat",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ==========================================
# SIDEBAR - CÀI ĐẶT & XUẤT DỮ LIỆU
# ==========================================
with st.sidebar:
    st.title("⚙️ Cài đặt & Dữ liệu")
    
    # API Key
    api_key = st.text_input(
        "API Key",
        type="password",
        value=os.environ.get("CEREBRAS_API_KEY", ""),
        help="Nhập API key hoặc set biến môi trường CEREBRAS_API_KEY"
    )
    
    st.markdown("---")
    
    # Chọn Model
    model = st.selectbox(
        "Chọn Model",
        ["gpt-oss-120b", "zai-glm-4.7", "mixtral-8x7b",],
        index=0
    )
    
    st.markdown("---")
    
    # Nút Tải xuống lịch sử chat
    st.subheader(" Xuất dữ liệu")
    history_to_export = load_chat_history()
    
    if history_to_export:
        # Tùy chọn định dạng xuất
        export_format = st.radio("Chọn định dạng:", (".txt", ".json"), horizontal=True)
        
        if export_format == ".txt":
            file_data = format_history_for_export(history_to_export)
            mime_type = "text/plain"
        else:
            file_data = json.dumps(history_to_export, ensure_ascii=False, indent=4)
            mime_type = "application/json"
            
        st.download_button(
            label="⬇️ Tải lịch sử chat",
            data=file_data,
            file_name=f"chat_history_{datetime.now().strftime('%Y%m%d_%H%M%S')}{export_format}",
            mime=mime_type,
            use_container_width=True
        )
    else:
        st.info("Chưa có lịch sử chat để tải về.")

    st.markdown("---")
    
    # Nút xóa lịch sử
    if st.button("🗑️ Xóa toàn bộ lịch sử", use_container_width=True, type="secondary"):
        if os.path.exists(HISTORY_FILE):
            os.remove(HISTORY_FILE)
        st.session_state.messages = []
        st.rerun()

# ==========================================
# KHỞI TẠO ỨNG DỤNG
# ==========================================
if not api_key:
    st.error("⚠️ Vui lòng nhập API Key hoặc set biến môi trường `CEREBRAS_API_KEY`")
    st.stop()

client = Cerebras(api_key=api_key)

# Tải lại lịch sử từ file JSON vào session_state
if "messages" not in st.session_state:
    st.session_state.messages = load_chat_history()

# ==========================================
# GIAO DIỆN CHÍNH
# ==========================================
st.title("🤖 Cerebras Chatbot")
st.caption(f"Model: `{model}` | Dữ liệu tự động lưu vào `{HISTORY_FILE}`")
st.markdown("---")

# Hiển thị lịch sử chat
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Xử lý input
if prompt := st.chat_input("Nhập câu hỏi của bạn..."):
    # 1. Hiển thị message user
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # 2. Lưu vào history và ghi ra file
    st.session_state.messages.append({"role": "user", "content": prompt})
    save_chat_history(st.session_state.messages)
    
    # 3. Gọi API và hiển thị response
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        message_placeholder.markdown("⏳ Đang xử lý...")
        
        try:
            response = client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model=model,
            )
            assistant_response = response.choices[0].message.content
            message_placeholder.markdown(assistant_response)
            
            # 4. Lưu response vào history và ghi ra file
            st.session_state.messages.append({"role": "assistant", "content": assistant_response})
            save_chat_history(st.session_state.messages)
            
        except Exception as e:
            message_placeholder.error(f" Lỗi API: {str(e)}")