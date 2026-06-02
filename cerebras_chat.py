import os
import sys
import threading
import tkinter as tk
from tkinter import scrolledtext, messagebox
import re
from cerebras.cloud.sdk import Cerebras

# ==========================================
# 1. HÀM GỌI API CEREBRAS
# ==========================================
def get_cerebras_response(user_message):
    """Gọi API Cerebras và trả về nội dung text"""
    client = Cerebras(api_key=os.environ.get("CEREBRAS_API_KEY"))
    try:
        chat_completion = client.chat.completions.create(
            messages=[
                {"role": "user", "content": user_message},
            ],
            model="gpt-oss-120b",
        )
        return chat_completion.choices[0].message.content 
    except Exception as e:
        return f"Đã xảy ra lỗi: {str(e)}"

# ==========================================
# 2. MARKDOWN PARSER CHO TKINTER
# ==========================================
class MarkdownFormatter:
    """Chuyển đổi Markdown sang định dạng Tkinter Text widget"""
    
    def __init__(self, text_widget):
        self.text_widget = text_widget
        self._setup_tags()
    
    def _setup_tags(self):
        """Cấu hình các tag định dạng"""
        self.text_widget.tag_configure("h1", font=("Arial", 16, "bold"), foreground="#1a73e8", spacing3=10)
        self.text_widget.tag_configure("h2", font=("Arial", 14, "bold"), foreground="#1967d2", spacing3=8)
        self.text_widget.tag_configure("h3", font=("Arial", 12, "bold"), foreground="#185abc", spacing3=6)
        self.text_widget.tag_configure("bold", font=("Consolas", 11, "bold"))
        self.text_widget.tag_configure("italic", font=("Consolas", 11, "italic"))
        self.text_widget.tag_configure("code", font=("Consolas", 11), background="#f5f5f5", foreground="#d93025")
        self.text_widget.tag_configure("code_block", font=("Consolas", 10), background="#263238", foreground="#aed581", spacing3=5)
        self.text_widget.tag_configure("quote", font=("Consolas", 11, "italic"), foreground="#5f6368", lmargin1=20, lmargin2=20)
        self.text_widget.tag_configure("list", font=("Consolas", 11), lmargin1=20, lmargin2=20)
        self.text_widget.tag_configure("link", font=("Consolas", 11, "underline"), foreground="#1a73e8")
    
    def insert_markdown(self, text):
        """Chèn text với định dạng Markdown"""
        lines = text.split('\n')
        in_code_block = False
        code_block_content = []
        
        for line in lines:
            # Xử lý code block (```)
            if line.strip().startswith('```'):
                if in_code_block:
                    # Kết thúc code block
                    self.text_widget.insert(tk.END, '\n'.join(code_block_content) + '\n\n', "code_block")
                    code_block_content = []
                    in_code_block = False
                else:
                    # Bắt đầu code block
                    in_code_block = True
                    lang = line.strip()[3:].strip()  # Lấy ngôn ngữ nếu có
                continue
            
            if in_code_block:
                code_block_content.append(line)
                continue
            
            # Xử lý headers
            if line.startswith('### '):
                self.text_widget.insert(tk.END, line[4:] + '\n', "h3")
            elif line.startswith('## '):
                self.text_widget.insert(tk.END, line[3:] + '\n', "h2")
            elif line.startswith('# '):
                self.text_widget.insert(tk.END, line[2:] + '\n', "h1")
            # Xử lý blockquote
            elif line.startswith('> '):
                self.text_widget.insert(tk.END, line[2:] + '\n', "quote")
            # Xử lý list
            elif line.startswith('- ') or line.startswith('* ') or re.match(r'^\d+\. ', line):
                self.text_widget.insert(tk.END, line + '\n', "list")
            # Xử lý dòng thường với inline formatting
            else:
                self._insert_inline_formatting(line)
                self.text_widget.insert(tk.END, '\n')
        
        # Nếu vẫn còn code block chưa đóng
        if code_block_content:
            self.text_widget.insert(tk.END, '\n'.join(code_block_content) + '\n\n', "code_block")
    
    def _insert_inline_formatting(self, text):
        """Xử lý inline formatting: **bold**, *italic*, `code`"""
        # Tách text thành các phần và áp dụng định dạng
        pattern = r'(\*\*.*?\*\*|\*.*?\*|`.*?`|\[.*?\]\(.*?\))'
        parts = re.split(pattern, text)
        
        for part in parts:
            if part.startswith('**') and part.endswith('**') and len(part) > 4:
                self.text_widget.insert(tk.END, part[2:-2], "bold")
            elif part.startswith('*') and part.endswith('*') and len(part) > 2:
                self.text_widget.insert(tk.END, part[1:-1], "italic")
            elif part.startswith('`') and part.endswith('`') and len(part) > 2:
                self.text_widget.insert(tk.END, part[1:-1], "code")
            elif part.startswith('[') and '](' in part and part.endswith(')'):
                # Xử lý link [text](url)
                match = re.match(r'\[(.*?)\]\((.*?)\)', part)
                if match:
                    link_text, url = match.groups()
                    self.text_widget.insert(tk.END, link_text, "link")
            else:
                self.text_widget.insert(tk.END, part)

# ==========================================
# 3. GIAO DIỆN GUI CHATBOT
# ==========================================
class CerebrasGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🤖 Cerebras Chatbot")
        self.root.geometry("800x750")
        self.root.configure(bg="#f0f0f0")

        # Tiêu đề phía trên
        title_label = tk.Label(
            root, text="CHATBOT CEREBRAS - gpt-oss-120b", 
            font=("Arial", 14, "bold"), bg="#f0f0f0", fg="#333"
        )
        title_label.pack(pady=10)

        # Khu vực hiển thị đoạn chat
        self.chat_area = scrolledtext.ScrolledText(
            root, wrap=tk.WORD, state='disabled', height=25, 
            font=("Consolas", 11), bg="#ffffff", padx=10, pady=10
        )
        self.chat_area.pack(padx=10, pady=5, fill=tk.BOTH, expand=True)

        # Khởi tạo Markdown Formatter
        self.md_formatter = MarkdownFormatter(self.chat_area)

        # Cấu hình màu sắc cho User và Bot
        self.chat_area.tag_configure("bot_tag", foreground="#0066cc", font=("Consolas", 11, "bold"))
        self.chat_area.tag_configure("user_tag", foreground="#cc0000", font=("Consolas", 11, "bold"))
        self.chat_area.tag_configure("loading_tag", foreground="#888888", font=("Consolas", 11, "italic"))

        # Khu vực nhập liệu
        input_frame = tk.Frame(root, bg="#f0f0f0")
        input_frame.pack(fill=tk.X, padx=10, pady=10)

        self.entry = tk.Entry(input_frame, font=("Arial", 12), relief=tk.SOLID, bd=1)
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5), ipady=5)
        self.entry.bind("<Return>", lambda event: self.send_message())
        self.entry.focus()

        self.send_btn = tk.Button(
            input_frame, text="Gửi ➤", command=self.send_message, 
            font=("Arial", 11, "bold"), bg="#4CAF50", fg="white", 
            activebackground="#45a049", cursor="hand2", padx=15
        )
        self.send_btn.pack(side=tk.RIGHT, ipady=5)

        # Hiển thị lời chào đầu tiên
        self._append_message("Xin chào! Tôi là trợ lý AI sử dụng Cerebras. Bạn cần giúp gì nào?", sender="Bot")

    def _append_message(self, text, sender="Bot"):
        """Thêm message vào khung chat với định dạng Markdown"""
        self.chat_area.config(state='normal')
        
        if sender == "Bot":
            self.chat_area.insert(tk.END, "🤖 Bot: ", "bot_tag")
            self.md_formatter.insert_markdown(text)
            self.chat_area.insert(tk.END, "\n" + "="*80 + "\n\n")
        elif sender == "Loading":
            self.chat_area.insert(tk.END, "🤖 Bot: ", "bot_tag")
            self.chat_area.insert(tk.END, "Đang xử lý...\n", "loading_tag")
        else:
            self.chat_area.insert(tk.END, "👤 Bạn: ", "user_tag")
            self.chat_area.insert(tk.END, f"{text}\n\n")
        
        self.chat_area.config(state='disabled')
        self.chat_area.see(tk.END)

    def send_message(self):
        user_msg = self.entry.get().strip()
        if not user_msg:
            return

        self._append_message(user_msg, sender="User")
        self.entry.delete(0, tk.END)
        
        self.send_btn.config(state='disabled', text="Đang gửi...")
        self._append_message("", sender="Loading")

        threading.Thread(target=self._process_api_call, args=(user_msg,), daemon=True).start()

    def _process_api_call(self, user_msg):
        response = get_cerebras_response(user_msg)
        self.root.after(0, self._update_gui_with_response, response)

    def _update_gui_with_response(self, response):
        # Xóa dòng "Đang xử lý..."
        self.chat_area.config(state='normal')
        self.chat_area.delete("end-3l", "end") 
        self.chat_area.config(state='disabled')
        
        self._append_message(response, sender="Bot")
        self.send_btn.config(state='normal', text="Gửi ➤")

# ==========================================
# 4. ĐIỂM BẮT ĐẦU
# ==========================================
if __name__ == "__main__":
    if not os.environ.get("CEREBRAS_API_KEY"):
        error_root = tk.Tk()
        error_root.withdraw()
        messagebox.showerror(
            "Lỗi API Key", 
            "Chưa thiết lập biến môi trường CEREBRAS_API_KEY!\n\n"
            "Vui lòng set biến môi trường trước khi chạy ứng dụng."
        )
        sys.exit(1)

    root = tk.Tk()
    app = CerebrasGUI(root)
    root.mainloop()