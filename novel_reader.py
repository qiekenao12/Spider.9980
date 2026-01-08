import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
import os
import re
import threading
import time
from typing import List, Tuple

class NovelReader:
    def __init__(self):
        # 创建主窗口
        self.root = ctk.CTk()
        self.root.title("小说阅读器")
        
        # 窗口设置 - 默认小窗口
        self.window_width = 520
        self.window_height = 600
        self.screen_width = self.root.winfo_screenwidth()
        self.screen_height = self.root.winfo_screenheight()
        self.x = (self.screen_width - self.window_width) // 2
        self.y = (self.screen_height - self.window_height) // 2
        self.root.geometry(f"{self.window_width}x{self.window_height}+{self.x}+{self.y}")
        
        # 窗口可调整
        self.root.resizable(True, True)
        
        # 设置最小尺寸
        self.root.minsize(300, 400)
        
        # 小说内容
        self.novel_content = ""
        self.chapters = []
        self.current_chapter = 0
        self.current_page = 0
        self.pages = []
        
        # 设置变量
        self.font_size = ctk.IntVar(value=14)
        self.theme_mode = ctk.StringVar(value="dark")
        self.auto_scroll = ctk.BooleanVar(value=False)
        self.reading_speed = ctk.IntVar(value=180)  # 阅读速度：字/分钟，默读速度（调慢一些）
        
        # 自动滚动控制
        self.auto_scroll_running = False
        self.auto_scroll_thread = None
        self.stop_event = threading.Event()
        
        # 创建界面
        self.create_widgets()
        
        # 绑定快捷键
        self.bind_shortcuts()
        
        # 加载配置
        self.load_settings()

    def create_widgets(self):
        # 主框架
        self.main_frame = ctk.CTkFrame(self.root)
        self.main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # 顶部工具栏
        self.toolbar = ctk.CTkFrame(self.main_frame)
        self.toolbar.pack(fill="x", pady=(0, 10))
        
        # 打开文件按钮
        self.btn_open = ctk.CTkButton(self.toolbar, text="导入小说", command=self.open_novel, width=100)
        self.btn_open.pack(side="left", padx=5, pady=5)
        
        # 章节导航
        self.chapter_frame = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        self.chapter_frame.pack(side="left", padx=10, pady=5)
        
        self.btn_prev_chapter = ctk.CTkButton(self.chapter_frame, text="◀ 上一章", command=self.prev_chapter, width=80, height=30)
        self.btn_prev_chapter.pack(side="left", padx=2)
        
        self.chapter_label = ctk.CTkLabel(self.chapter_frame, text="未选择章节", width=100)
        self.chapter_label.pack(side="left", padx=5)
        
        self.btn_next_chapter = ctk.CTkButton(self.chapter_frame, text="下一章 ▶", command=self.next_chapter, width=80, height=30)
        self.btn_next_chapter.pack(side="left", padx=2)
        
        # 设置按钮
        self.btn_settings = ctk.CTkButton(self.toolbar, text="设置", command=self.show_settings, width=80)
        self.btn_settings.pack(side="right", padx=5, pady=5)
        
        # 阅读区域
        self.reading_frame = ctk.CTkFrame(self.main_frame)
        self.reading_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        # 文本显示区域
        self.text_frame = ctk.CTkFrame(self.reading_frame)
        self.text_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # 文本框
        self.text_widget = tk.Text(
            self.text_frame,
            wrap="word",
            font=("Microsoft YaHei", 14),
            bg="#2b2b2b" if self.theme_mode.get() == "dark" else "#ffffff",
            fg="#ffffff" if self.theme_mode.get() == "dark" else "#000000",
            relief="flat",
            bd=5
        )
        
        # 滚动条
        self.scrollbar = ctk.CTkScrollbar(self.text_frame, command=self.text_widget.yview)
        self.text_widget.configure(yscrollcommand=self.scrollbar.set)
        
        self.text_widget.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        
        # 底部控制栏
        self.control_frame = ctk.CTkFrame(self.main_frame, height=40)
        self.control_frame.pack(fill="x")
        self.control_frame.pack_propagate(False)
        
        # 页面导航
        self.page_frame = ctk.CTkFrame(self.control_frame, fg_color="transparent")
        self.page_frame.pack(side="left", padx=10, pady=5)
        
        self.btn_prev_page = ctk.CTkButton(self.page_frame, text="◀ 上一页", command=self.prev_page, width=80, height=30)
        self.btn_prev_page.pack(side="left", padx=2)
        
        self.page_label = ctk.CTkLabel(self.page_frame, text="0/0", width=60)
        self.page_label.pack(side="left", padx=5)
        
        self.btn_next_page = ctk.CTkButton(self.page_frame, text="下一页 ▶", command=self.next_page, width=80, height=30)
        self.btn_next_page.pack(side="left", padx=2)
        
        # 自动滚动
        self.auto_frame = ctk.CTkFrame(self.control_frame, fg_color="transparent")
        self.auto_frame.pack(side="right", padx=10, pady=5)
        
        self.auto_scroll_check = ctk.CTkCheckBox(self.auto_frame, text="自动滚动", variable=self.auto_scroll, command=self.toggle_auto_scroll)
        self.auto_scroll_check.pack(side="left", padx=5)
        
        self.btn_start_auto = ctk.CTkButton(self.auto_frame, text="开始", command=self.start_auto_scroll, width=50, height=30, state="disabled")
        self.btn_start_auto.pack(side="left", padx=2)
        
        self.btn_stop_auto = ctk.CTkButton(self.auto_frame, text="停止", command=self.stop_auto_scroll, width=50, height=30, state="disabled")
        self.btn_stop_auto.pack(side="left", padx=2)

    def bind_shortcuts(self):
        """绑定快捷键"""
        self.root.bind("<Control-o>", lambda e: self.open_novel())
        self.root.bind("<Left>", lambda e: self.prev_page())
        self.root.bind("<Right>", lambda e: self.next_page())
        self.root.bind("<Control-Left>", lambda e: self.prev_chapter())
        self.root.bind("<Control-Right>", lambda e: self.next_chapter())
        self.root.bind("<Control-plus>", lambda e: self.increase_font_size())
        self.root.bind("<Control-minus>", lambda e: self.decrease_font_size())
        self.root.bind("<space>", lambda e: self.toggle_auto_scroll())
        self.root.bind("<Escape>", lambda e: self.toggle_fullscreen())
        
        # 聚焦到文本区域
        self.text_widget.bind("<Button-1>", lambda e: self.text_widget.focus_set())

    def open_novel(self):
        """打开小说文件"""
        file_path = filedialog.askopenfilename(
            title="选择小说文件",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.novel_content = f.read()
                
                self.parse_chapters()
                self.current_chapter = 0
                self.current_page = 0
                self.display_chapter()
                
                # 更新窗口标题
                filename = os.path.basename(file_path)
                self.root.title(f"📚 {filename} - 小说阅读器")
                
                messagebox.showinfo("成功", f"成功加载小说：{filename}")
                
            except Exception as e:
                messagebox.showerror("错误", f"无法打开文件：{str(e)}")

    def parse_chapters(self):
        """解析章节"""
        # 使用正则表达式查找章节标题
        chapter_patterns = [
            r'第[一二三四五六七八九十\d]+章.*',
            r'第[一二三四五六七八九十\d]+回.*',
            r'第[一二三四五六七八九十\d]+节.*',
            r'Chapter \d+.*',
            r'CHAPTER \d+.*',
            r'\d+\.\s*.*',
            r'第\d+章.*'
        ]
        
        chapters = []
        lines = self.novel_content.split('\n')
        current_chapter_start = 0
        
        for i, line in enumerate(lines):
            line = line.strip()
            if line:
                for pattern in chapter_patterns:
                    if re.match(pattern, line, re.IGNORECASE):
                        if current_chapter_start < i:
                            chapter_content = '\n'.join(lines[current_chapter_start:i])
                            if chapter_content.strip():
                                chapters.append(chapter_content)
                        current_chapter_start = i
                        break
        
        # 添加最后一章
        if current_chapter_start < len(lines):
            chapter_content = '\n'.join(lines[current_chapter_start:])
            if chapter_content.strip():
                chapters.append(chapter_content)
        
        # 如果没有找到章节，将整个内容作为一章
        if not chapters:
            chapters = [self.novel_content]
        
        self.chapters = chapters

    def display_chapter(self):
        """显示当前章节"""
        if not self.chapters:
            return
        
        # 分页
        self.pages = self.split_to_pages(self.chapters[self.current_chapter])
        
        # 显示第一页
        if self.pages:
            self.current_page = 0
            self.display_page()
        
        # 更新章节标签
        self.chapter_label.configure(text=f"第 {self.current_chapter + 1} 章 / 共 {len(self.chapters)} 章")

    def split_to_pages(self, content: str) -> List[str]:
        """将章节内容分页"""
        if not content:
            return []
        
        lines = content.split('\n')
        pages = []
        current_page = ""
        
        # 获取文本区域的可用高度（估算）
        text_height = self.root.winfo_height() - 200  # 减去工具栏和控制栏高度
        lines_per_page = max(10, text_height // 25)  # 每行约25像素高
        
        line_count = 0
        for line in lines:
            if line.strip():
                current_page += line + '\n'
                line_count += 1
                
                # 如果达到页面行数，保存当前页并开始新页
                if line_count >= lines_per_page:
                    pages.append(current_page.strip())
                    current_page = ""
                    line_count = 0
        
        # 添加最后一页
        if current_page.strip():
            pages.append(current_page.strip())
        
        return pages if pages else [""]

    def display_page(self):
        """显示当前页面"""
        if not self.pages or self.current_page >= len(self.pages):
            return
        
        # 清空文本框
        self.text_widget.delete("1.0", "end")
        
        # 显示当前页面内容
        self.text_widget.insert("1.0", self.pages[self.current_page])
        
        # 滚动到顶部
        self.text_widget.see("1.0")
        
        # 更新页面标签
        self.page_label.configure(text=f"{self.current_page + 1}/{len(self.pages)}")

    def calculate_page_reading_time(self, page_content: str) -> float:
        """计算阅读当前页面所需的时间（秒）"""
        # 去除空白字符，计算实际字数
        char_count = len(page_content.strip().replace('\n', '').replace(' ', ''))
        # 根据阅读速度计算阅读时间（秒），加上思考和停顿时间
        base_time = char_count / self.reading_speed.get() * 60
        # 增加20%的缓冲时间，用于思考和停顿
        reading_time = base_time * 1.2
        return max(reading_time, 3.0)  # 最少3秒，给足够的阅读时间

    def prev_page(self):
        """上一页"""
        if self.current_page > 0:
            self.current_page -= 1
            self.display_page()

    def next_page(self):
        """下一页"""
        if self.pages and self.current_page < len(self.pages) - 1:
            self.current_page += 1
            self.display_page()

    def prev_chapter(self):
        """上一章"""
        if self.current_chapter > 0:
            self.current_chapter -= 1
            self.current_page = 0
            self.display_chapter()

    def next_chapter(self):
        """下一章"""
        if self.current_chapter < len(self.chapters) - 1:
            self.current_chapter += 1
            self.current_page = 0
            self.display_chapter()

    def show_settings(self):
        """显示设置窗口"""
        settings_window = ctk.CTkToplevel(self.root)
        settings_window.title("阅读设置")
        settings_window.geometry("400x300")
        settings_window.transient(self.root)
        settings_window.grab_set()
        
        # 字体大小设置
        font_frame = ctk.CTkFrame(settings_window)
        font_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(font_frame, text="字体大小", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=5)
        
        size_frame = ctk.CTkFrame(font_frame, fg_color="transparent")
        size_frame.pack(pady=5)
        
        ctk.CTkButton(size_frame, text="-", command=self.decrease_font_size, width=30).pack(side="left", padx=5)
        ctk.CTkLabel(size_frame, textvariable=self.font_size, width=30).pack(side="left", padx=5)
        ctk.CTkButton(size_frame, text="+", command=self.increase_font_size, width=30).pack(side="left", padx=5)
        
        # 阅读速度设置
        speed_frame = ctk.CTkFrame(settings_window)
        speed_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(speed_frame, text="阅读速度（字/分钟）", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=5)
        
        speed_control_frame = ctk.CTkFrame(speed_frame, fg_color="transparent")
        speed_control_frame.pack(pady=5)
        
        ctk.CTkButton(speed_control_frame, text="-", command=self.decrease_reading_speed, width=30).pack(side="left", padx=5)
        ctk.CTkLabel(speed_control_frame, textvariable=self.reading_speed, width=40).pack(side="left", padx=5)
        ctk.CTkButton(speed_control_frame, text="+", command=self.increase_reading_speed, width=30).pack(side="left", padx=5)
        
        ctk.CTkLabel(speed_frame, text="一般成人默读速度：200-300字/分钟", font=ctk.CTkFont(size=12), text_color="gray").pack(pady=2)
        
        # 主题设置
        theme_frame = ctk.CTkFrame(settings_window)
        theme_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(theme_frame, text="主题模式", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=5)
        
        theme_buttons = ctk.CTkFrame(theme_frame, fg_color="transparent")
        theme_buttons.pack(pady=5)
        
        ctk.CTkRadioButton(theme_buttons, text="深色模式", variable=self.theme_mode, value="dark", command=self.change_theme).pack(side="left", padx=10)
        ctk.CTkRadioButton(theme_buttons, text="浅色模式", variable=self.theme_mode, value="light", command=self.change_theme).pack(side="left", padx=10)
        
        # 快捷键说明
        help_frame = ctk.CTkFrame(settings_window)
        help_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(help_frame, text="快捷键", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=5)
        
        shortcuts_text = """Ctrl+O: 打开文件
←/→: 翻页
Ctrl+←/→: 切换章节
Ctrl++/-: 调整字体大小
空格: 切换自动滚动
Esc: 切换全屏"""
        
        ctk.CTkLabel(help_frame, text=shortcuts_text, justify="left").pack(pady=5)

    def increase_font_size(self):
        """增大字体"""
        new_size = min(self.font_size.get() + 2, 24)
        self.font_size.set(new_size)
        self.update_font()
        self.display_chapter()  # 重新分页

    def decrease_font_size(self):
        """减小字体"""
        new_size = max(self.font_size.get() - 2, 10)
        self.font_size.set(new_size)
        self.update_font()
        self.display_chapter()  # 重新分页

    def increase_reading_speed(self):
        """增加阅读速度"""
        new_speed = min(self.reading_speed.get() + 25, 500)
        self.reading_speed.set(new_speed)

    def decrease_reading_speed(self):
        """减少阅读速度"""
        new_speed = max(self.reading_speed.get() - 25, 50)
        self.reading_speed.set(new_speed)

    def update_font(self):
        """更新字体"""
        font = ("Microsoft YaHei", self.font_size.get())
        self.text_widget.configure(font=font)

    def change_theme(self):
        """切换主题"""
        if self.theme_mode.get() == "dark":
            self.text_widget.configure(bg="#2b2b2b", fg="#ffffff")
        else:
            self.text_widget.configure(bg="#ffffff", fg="#000000")

    def toggle_auto_scroll(self):
        """切换自动滚动"""
        if self.auto_scroll.get():
            self.btn_start_auto.configure(state="normal")
            self.btn_stop_auto.configure(state="disabled")
        else:
            self.btn_start_auto.configure(state="disabled")
            self.btn_stop_auto.configure(state="disabled")

    def start_auto_scroll(self):
        """开始自动滚动"""
        if not self.auto_scroll_running:
            self.auto_scroll_running = True
            self.stop_event.clear()
            self.auto_scroll_thread = threading.Thread(target=self.auto_scroll_worker, daemon=True)
            self.auto_scroll_thread.start()
            self.btn_start_auto.configure(state="disabled")
            self.btn_stop_auto.configure(state="normal")

    def stop_auto_scroll(self):
        """停止自动滚动"""
        self.auto_scroll_running = False
        self.stop_event.set()
        self.btn_start_auto.configure(state="normal")
        self.btn_stop_auto.configure(state="disabled")

    def auto_scroll_worker(self):
        """自动滚动工作线程"""
        # 开始前先等待3秒，给用户准备时间
        time.sleep(3.0)
        
        while self.auto_scroll_running and not self.stop_event.is_set():
            # 计算当前页面的阅读时间
            current_page_content = self.pages[self.current_page] if self.pages else ""
            reading_time = self.calculate_page_reading_time(current_page_content)
            
            # 根据阅读时间计算滚动间隔
            # 假设每页有 15 行，均匀分配阅读时间
            lines_per_page = 15
            scroll_interval = reading_time / lines_per_page
            
            # 滚动到下一行
            self.text_widget.yview_scroll(1, "units")
            
            # 检查是否滚动到底部
            try:
                # 获取最后一行的行号
                last_line = int(float(self.text_widget.index("end-1c").split('.')[0]))
                # 获取当前视图底部的行号
                visible_lines = int(float(self.text_widget.index("@0,999999").split('.')[0]))
                
                # 如果已经看到接近最后一行，则切换到下一页/章节
                if last_line - visible_lines < 5:  # 提前5行就翻页，给足够时间阅读
                    if self.current_page < len(self.pages) - 1:
                        self.current_page += 1
                        self.display_page()
                        # 翻页后稍作停顿，让用户适应
                        time.sleep(1.5)
                    else:
                        # 当前章节结束，切换到下一章
                        if self.current_chapter < len(self.chapters) - 1:
                            self.current_chapter += 1
                            self.display_chapter()
                            # 章节切换后稍作停顿
                            time.sleep(2.0)
                        else:
                            # 小说结束
                            self.stop_auto_scroll()
                            break
            except:
                pass
            
            # 等待计算出的滚动间隔时间
            time.sleep(scroll_interval)

    def toggle_fullscreen(self):
        """切换全屏"""
        current_state = self.root.attributes("-fullscreen")
        self.root.attributes("-fullscreen", not current_state)

    def load_settings(self):
        """加载设置"""
        settings_file = "novel_reader_settings.txt"
        if os.path.exists(settings_file):
            try:
                with open(settings_file, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    for line in lines:
                        if line.startswith("font_size="):
                            self.font_size.set(int(line.split("=")[1]))
                        elif line.startswith("theme="):
                            self.theme_mode.set(line.split("=")[1].strip())
                        elif line.startswith("reading_speed="):
                            self.reading_speed.set(int(line.split("=")[1]))
                
                self.update_font()
                self.change_theme()
            except:
                pass

    def save_settings(self):
        """保存设置"""
        settings_file = "novel_reader_settings.txt"
        try:
            with open(settings_file, 'w', encoding='utf-8') as f:
                f.write(f"font_size={self.font_size.get()}\n")
                f.write(f"theme={self.theme_mode.get()}\n")
                f.write(f"reading_speed={self.reading_speed.get()}\n")
        except:
            pass

    def run(self):
        """运行应用"""
        # 保存设置
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

    def on_closing(self):
        """窗口关闭时保存设置"""
        self.save_settings()
        self.root.destroy()

def main():
    """主函数"""
    app = NovelReader()
    app.run()

if __name__ == "__main__":
    main()