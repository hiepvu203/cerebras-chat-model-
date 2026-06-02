import os
import json
import streamlit as st
from datetime import datetime
from cerebras.cloud.sdk import Cerebras

# ==========================================
# CẤU HÌNH & TIỆN ÍCH LƯU TRỮ
# ==========================================
HISTORY_FILE = "chat_history.json"

def load_chat_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_chat_history(messages):
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(messages, f, ensure_ascii=False, indent=4)

def format_history_for_export(messages):
    text_content = f"Lịch sử Chat Cerebras - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
    text_content += "=" * 60 + "\n\n"
    for msg in messages:
        role = "👤 Bạn" if msg["role"] == "user" else "🤖 Bot"
        text_content += f"[{role}]:\n{msg['content']}\n\n"
        text_content += "-" * 40 + "\n\n"
    return text_content

# ==========================================
# CẤU HÌNH TRANG STREAMLIT
# ==========================================
st.set_page_config(
    page_title=" Cerebras Chatbot",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# SIDEBAR - CÀI ĐẶT & XUẤT DỮ LIỆU
# ==========================================
with st.sidebar:
    st.title("⚙️ Cài đặt & Dữ liệu")
    
    api_key = st.text_input(
        "API Key",
        type="password",
        value=os.environ.get("CEREBRAS_API_KEY", ""),
        help="Nhập API key hoặc set biến môi trường CEREBRAS_API_KEY"
    )
    
    st.markdown("---")
    
    model = st.selectbox(
        "Chọn Model",
        ["gpt-oss-120b", "llama-3.3-70b", "mixtral-8x7b"],
        index=0
    )
    
    st.markdown("---")
    
    st.subheader("📥 Xuất dữ liệu")
    history_to_export = load_chat_history()
    
    if history_to_export:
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

if "messages" not in st.session_state:
    st.session_state.messages = load_chat_history()

# ==========================================
# GIAO DIỆN CHÍNH
# ==========================================
st.title("🤖 Cerebras Chatbot")
st.caption(f"Model: `{model}` | Bot sẽ nhớ ngữ cảnh của các câu trước đó.")
st.markdown("---")

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# ==========================================
# XỬ LÝ INPUT & GỌI API (ĐÃ SỬA LỖI MEMORY)
# ==========================================
if prompt := st.chat_input("Nhập câu hỏi của bạn..."):
    # 1. Hiển thị & lưu câu hỏi của user
    with st.chat_message("user"):
        st.markdown(prompt)
    
    st.session_state.messages.append({"role": "user", "content": prompt})
    save_chat_history(st.session_state.messages)
    
    # 2. Gọi API
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        message_placeholder.markdown("⏳ Đang xử lý...")
        
        try:
            # ✅ SỬA LỖI: Gửi TOÀN BỘ lịch sử chat (st.session_state.messages) vào API
            # Để AI hiểu được ngữ cảnh (context) của các câu trước đó
            response = client.chat.completions.create(
                messages=st.session_state.messages, 
                model=model,
            )
            
            assistant_response = response.choices[0].message.content
            message_placeholder.markdown(assistant_response)
            
            # 3. Lưu câu trả lời của bot vào history
            st.session_state.messages.append({"role": "assistant", "content": assistant_response})
            save_chat_history(st.session_state.messages)
            
        except Exception as e:
            message_placeholder.error(f"❌ Lỗi API: {str(e)}")