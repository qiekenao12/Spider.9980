import customtkinter as ctk
import cv2
import threading
import os
import sys
import subprocess
from PIL import Image
import time

# 导入你原有脚本中的类和函数
from tkinter import filedialog
from config_manager import ConfigManager

try:
    from collect_data import LightweightDataCollector
    from face_recognition import LightweightFaceRecognizer, switch_to_application, send_notification
except ImportError as e:
    print(f"错误: 缺少必要的文件。请确保所有脚本都在同一目录下。\n详情: {e}")
    sys.exit(1)

# 设置外观模式
ctk.set_appearance_mode("Dark")  # Modes: "System" (standard), "Dark", "Light"
ctk.set_default_color_theme("blue")  # Themes: "blue" (standard), "green", "dark-blue"

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        # 窗口设置
        self.title(" 摸鱼助手")
        self.geometry("1120x570")
        
        self.is_collecting = False
        self.is_monitoring = False
        self.cap = None
        self.video_thread = None
        self.stop_event = threading.Event()

        # 初始化游戏进程变量
        self.game_process = None

        self.vscode_triggered = False

        # 初始化配置管理器
        self.config_manager = ConfigManager()
        self.config = self.config_manager.get_config()
        
        # 初始化核心类
        self.collector = LightweightDataCollector()
        self.recognizer = LightweightFaceRecognizer()
        
        # 尝试加载已有的模型
        if os.path.exists('models/lightweight_model.pkl'):
            try:
                self.recognizer.load_model('models/lightweight_model.pkl')
                print("模型已加载")
            except Exception:
                print("模型加载失败或不匹配")

        # 布局配置
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.create_sidebar()
        self.create_main_view()
        
        # 默认显示首页
        self.select_frame_by_name("home")

    def _reset_trigger(self):
        """冷却时间结束，重置触发状态"""
        self.vscode_triggered = False
        self.log_message("警报冷却结束，系统重新进入警戒状态！")

    def create_sidebar(self):
        """创建左侧导航栏"""
        self.sidebar_frame = ctk.CTkFrame(self, width=140, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, rowspan=4, sticky="nsew")
        self.sidebar_frame.grid_rowconfigure(6, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="BossComing", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        # 导航按钮
        self.btn_home = ctk.CTkButton(self.sidebar_frame, text="主控台", command=lambda: self.select_frame_by_name("home"))
        self.btn_home.grid(row=1, column=0, padx=20, pady=10)

        self.btn_collect = ctk.CTkButton(self.sidebar_frame, text="数据采集", command=lambda: self.select_frame_by_name("collect"))
        self.btn_collect.grid(row=2, column=0, padx=20, pady=10)
        
       # 之前的代码保持不变

        self.btn_train = ctk.CTkButton(self.sidebar_frame, text="模型训练", command=lambda: self.select_frame_by_name("train"))
        self.btn_train.grid(row=3, column=0, padx=20, pady=10)

        self.btn_settings = ctk.CTkButton(self.sidebar_frame, text="通知设置", command=lambda: self.select_frame_by_name("settings"))
        self.btn_settings.grid(row=4, column=0, padx=20, pady=10)

        # 新增的分割线
        ctk.CTkLabel(self.sidebar_frame, text="-----------", text_color="gray").grid(row=5, column=0)

        # 原有的红点游戏按钮
        self.btn_game = ctk.CTkButton(self.sidebar_frame, text="红点生存", fg_color="transparent", border_width=2, text_color=("gray10", "#DCE4EE"), command=self.launch_game)
        self.btn_game.grid(row=7, column=0, padx=20, pady=(0, 20))
        
        # 新增的台球游戏按钮
        self.btn_billiards = ctk.CTkButton(self.sidebar_frame, text="3D/2D 台球", fg_color="transparent", border_width=2, text_color=("gray10", "#DCE4EE"), command=self.launch_billiards)
        self.btn_billiards.grid(row=8, column=0, padx=20, pady=(0, 20))

        # 新增俄罗斯方块按钮
        self.btn_tetris = ctk.CTkButton(self.sidebar_frame, text="俄罗斯方块", fg_color="transparent", border_width=2, text_color=("gray10", "#DCE4EE"), command=self.launch_tetris)
        self.btn_tetris.grid(row=9, column=0, padx=20, pady=(0, 20))

        # 新增小说阅读器按钮
        self.btn_novel = ctk.CTkButton(self.sidebar_frame, text="小说阅读器", fg_color="transparent", border_width=2, text_color=("gray10", "#DCE4EE"), command=self.launch_novel_reader)
        self.btn_novel.grid(row=10, column=0, padx=20, pady=(0, 20))

    def create_main_view(self):
        """创建主要内容区域"""
        # --- 主控台 (Home) Frame ---
        self.home_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        
        # 视频预览区
        self.video_label = ctk.CTkLabel(self.home_frame, text="", width=640, height=480, fg_color="black", corner_radius=10)
        self.video_label.grid(row=0, column=0, padx=20, pady=20, rowspan=2)
        
        # 控制区
        self.control_panel = ctk.CTkFrame(self.home_frame)
        self.control_panel.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        
        ctk.CTkLabel(self.control_panel, text="监控状态", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)
        
        self.status_label = ctk.CTkLabel(self.control_panel, text="未运行", text_color="gray")
        self.status_label.pack(pady=5)
        
        self.btn_toggle_monitor = ctk.CTkButton(self.control_panel, text="启动监控", fg_color="green", command=self.toggle_monitoring)
        self.btn_toggle_monitor.pack(pady=20, padx=20)
        
        self.log_box = ctk.CTkTextbox(self.control_panel, width=200, height=300)
        self.log_box.pack(pady=10, padx=10, fill="both", expand=True)
        self.log_message("系统就绪...")

        # --- 数据采集 (Collect) Frame ---
        self.collect_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        
        ctk.CTkLabel(self.collect_frame, text="人脸数据采集", font=ctk.CTkFont(size=24)).pack(pady=20)
        
        input_frame = ctk.CTkFrame(self.collect_frame)
        input_frame.pack(pady=10)
        
        ctk.CTkLabel(input_frame, text="人员姓名 (英文):").pack(side="left", padx=10)
        self.entry_name = ctk.CTkEntry(input_frame, placeholder_text="Boss")
        self.entry_name.pack(side="left", padx=10)
        self.entry_name.insert(0, "Boss")
        
        self.collect_status = ctk.CTkLabel(self.collect_frame, text="点击开始采集，按 'C' 键截图")
        self.collect_status.pack(pady=10)
        
        self.btn_start_collect = ctk.CTkButton(self.collect_frame, text="开始/停止 摄像头", command=self.toggle_collection)
        self.btn_start_collect.pack(pady=10)
        
        # 采集专用的视频显示
        self.collect_video_label = ctk.CTkLabel(self.collect_frame, text="", width=500, height=375, fg_color="black")
        self.collect_video_label.pack(pady=10)

        # --- 模型训练 (Train) Frame ---
        self.train_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        ctk.CTkLabel(self.train_frame, text="模型训练中心", font=ctk.CTkFont(size=24)).pack(pady=20)
        
        self.train_log = ctk.CTkTextbox(self.train_frame, width=600, height=400)
        self.train_log.pack(pady=20)
        
        self.btn_run_train = ctk.CTkButton(self.train_frame, text="开始训练模型", command=self.run_training, width=200, height=40)
        self.btn_run_train.pack(pady=10)

        # --- 通知设置 (Settings) Frame ---
        self.settings_frame = ctk.CTkFrame(self, corner_radius=0, fg_color="transparent")
        ctk.CTkLabel(self.settings_frame, text="通知与应用设置", font=ctk.CTkFont(size=24)).pack(pady=20)

        # 通知设置部分
        notification_frame = ctk.CTkFrame(self.settings_frame)
        notification_frame.pack(pady=10, padx=20, fill="x")
        ctk.CTkLabel(notification_frame, text="ServerChan 通知设置", font=ctk.CTkFont(weight="bold")).pack(pady=5)

        sckey_frame = ctk.CTkFrame(notification_frame, fg_color="transparent")
        sckey_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(sckey_frame, text="SCKEY:").pack(side="left")
        self.entry_sckey = ctk.CTkEntry(sckey_frame, width=350)
        self.entry_sckey.pack(side="left", fill="x", expand=True, padx=5)

        title_frame = ctk.CTkFrame(notification_frame, fg_color="transparent")
        title_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(title_frame, text="标题:").pack(side="left")
        self.entry_title = ctk.CTkEntry(title_frame)
        self.entry_title.pack(side="left", fill="x", expand=True, padx=5)

        content_frame = ctk.CTkFrame(notification_frame, fg_color="transparent")
        content_frame.pack(fill="x", padx=10, pady=5)
        ctk.CTkLabel(content_frame, text="内容:").pack(side="left")
        self.entry_content = ctk.CTkEntry(content_frame)
        self.entry_content.pack(side="left", fill="x", expand=True, padx=5)

        # 应用切换设置部分
        app_switch_frame = ctk.CTkFrame(self.settings_frame)
        app_switch_frame.pack(pady=10, padx=20, fill="x")
        ctk.CTkLabel(app_switch_frame, text="应用切换设置", font=ctk.CTkFont(weight="bold")).pack(pady=5)

        # 应用选择方式
        self.var_app_type = ctk.StringVar(value="vscode")  # 默认选择 VS Code
        
        radio_frame = ctk.CTkFrame(app_switch_frame, fg_color="transparent")
        radio_frame.pack(fill="x", padx=10, pady=5)
        
        # self.radio_vscode = ctk.CTkRadioButton(radio_frame, text="使用 VS Code", variable=self.var_app_type, value="vscode", command=self.on_app_type_change)
        # self.radio_vscode.pack(side="left", padx=5)
        
        self.radio_custom = ctk.CTkRadioButton(radio_frame, text="使用自定义应用", variable=self.var_app_type, value="custom", command=self.on_app_type_change)
        self.radio_custom.pack(side="left", padx=20)

        custom_app_frame = ctk.CTkFrame(app_switch_frame, fg_color="transparent")
        custom_app_frame.pack(fill="x", padx=10, pady=5)
        self.btn_select_app = ctk.CTkButton(custom_app_frame, text="选择自定义应用 (.exe)", command=self.select_custom_app)
        self.btn_select_app.pack(side="left", padx=5)
        self.label_custom_app = ctk.CTkLabel(custom_app_frame, text="未选择", text_color="gray", wraplength=400)
        self.label_custom_app.pack(side="left", fill="x", expand=True, padx=5)

        # 保存按钮
        self.btn_save_settings = ctk.CTkButton(self.settings_frame, text="保存设置", command=self.save_settings)
        self.btn_save_settings.pack(pady=20)

    def select_frame_by_name(self, name):
        """切换页面"""
        # 隐藏所有页面
        self.home_frame.grid_forget()
        self.collect_frame.grid_forget()
        self.train_frame.grid_forget()
        self.settings_frame.grid_forget()
        
        # 停止当前可能正在运行的视频流（如果切换了Tab）
        if self.is_collecting and name != "collect":
            self.toggle_collection()
        if self.is_monitoring and name != "home":
            self.toggle_monitoring()

        # 改变按钮颜色
        self.btn_home.configure(fg_color=("gray75", "gray25") if name == "home" else "transparent")
        self.btn_collect.configure(fg_color=("gray75", "gray25") if name == "collect" else "transparent")
        self.btn_train.configure(fg_color=("gray75", "gray25") if name == "train" else "transparent")
        self.btn_settings.configure(fg_color=("gray75", "gray25") if name == "settings" else "transparent")

        # 显示选中的页面
        if name == "home":
            self.home_frame.grid(row=0, column=1, sticky="nsew")
        elif name == "collect":
            self.collect_frame.grid(row=0, column=1, sticky="nsew")
        elif name == "train":
            self.train_frame.grid(row=0, column=1, sticky="nsew")
        elif name == "settings":
            self.settings_frame.grid(row=0, column=1, sticky="nsew")
            self.load_settings()

    def log_message(self, msg):
        """向主控台日志写入信息"""
        try:
            self.log_box.insert("end", f"{msg}\n")
            self.log_box.see("end")
        except:
            pass

    def load_settings(self):
        """加载配置并更新设置页面的UI"""
        self.config = self.config_manager.load_config()
        
        # 加载通知设置
        notification_cfg = self.config.get('notification', {})
        self.entry_sckey.delete(0, "end")
        self.entry_sckey.insert(0, notification_cfg.get('sckey', ''))
        self.entry_title.delete(0, "end")
        self.entry_title.insert(0, notification_cfg.get('title', ''))
        self.entry_content.delete(0, "end")
        self.entry_content.insert(0, notification_cfg.get('content', ''))

        # 加载应用切换设置
        app_switch_cfg = self.config.get('app_switch', {})
        use_vscode = app_switch_cfg.get('use_vscode', True)
        custom_app_path = app_switch_cfg.get('custom_app_path', '')
        
        # 根据配置设置应用类型
        if use_vscode or not custom_app_path:
            self.var_app_type.set("vscode")
            self.label_custom_app.configure(text=custom_app_path if custom_app_path else "未选择")
            self.btn_select_app.configure(state="disabled")
        else:
            self.var_app_type.set("custom")
            self.label_custom_app.configure(text=custom_app_path)
            self.btn_select_app.configure(state="normal")

    def save_settings(self):
        """保存设置页面的当前配置"""
        # 更新通知配置
        self.config['notification']['sckey'] = self.entry_sckey.get()
        self.config['notification']['title'] = self.entry_title.get()
        self.config['notification']['content'] = self.entry_content.get()
        
        # 更新应用切换配置
        app_type = self.var_app_type.get()
        if app_type == "vscode":
            self.config['app_switch']['use_vscode'] = True
            self.config['app_switch']['custom_app_path'] = ""
        else:
            self.config['app_switch']['use_vscode'] = False
            custom_path = self.label_custom_app.cget("text")
            self.config['app_switch']['custom_app_path'] = custom_path if custom_path != "未选择" else ""
        
        self.config_manager.update_config(self.config)
        self.log_message("设置已保存!")

    def select_custom_app(self):
        """打开文件对话框选择自定义应用"""
        # 只允许选择 .exe 文件
        filepath = filedialog.askopenfilename(
            title="选择一个可执行文件",
            filetypes=(("Executable files", "*.exe"), ("All files", "*.*"))
        )
        if filepath:
            self.label_custom_app.configure(text=filepath)
            # 当用户选择了自定义应用，自动选择自定义应用选项
            self.var_app_type.set("custom")
            self.btn_select_app.configure(state="normal")

    def on_app_type_change(self):
        """当应用类型单选按钮状态改变时调用"""
        app_type = self.var_app_type.get()
        if app_type == "vscode":
            self.btn_select_app.configure(state="disabled")
        else:
            self.btn_select_app.configure(state="normal")

    # 添加到任意合适位置，例如 launch_game 方法上方

    # 关闭游戏进程的方法
    def kill_game_process(self):
        """强制关闭当前运行的游戏子进程"""
        # poll() is None 表示进程还在运行
        if self.game_process and self.game_process.poll() is None:
            self.log_message("正在紧急关闭游戏进程...")
            try:
                # 尝试优雅地终止 (SIGTERM)
                self.game_process.terminate()
                # 等待最多2秒让它自己退出
                try:
                    self.game_process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    # 如果还不退出，强制杀死 (SIGKILL)
                    self.log_message("游戏未响应，强制杀死进程。")
                    self.game_process.kill()
            except Exception as e:
                self.log_message(f"关闭游戏出错: {e}")
            finally:
                self.game_process = None
    # 功能逻辑结束

    def launch_game(self):
        """启动红点游戏子进程"""
        # 启动前先清理旧进程
        self.kill_game_process()

        self.log_message("正在启动红点游戏...")
        try:
            # 将 Popen 的返回值赋给 self.game_process
            if sys.platform == "win32":
                self.game_process = subprocess.Popen([sys.executable, "avoid_red_dots_game.py"], creationflags=subprocess.CREATE_NEW_CONSOLE)
            else:
                self.game_process = subprocess.Popen([sys.executable, "avoid_red_dots_game.py"])
        except Exception as e:
            self.log_message(f"游戏启动失败: {e}")
            self.game_process = None

    def launch_tetris(self):
        """启动俄罗斯方块子进程"""
        # 1. 启动前先清理旧游戏进程 (这保证了不会同时开多个游戏)
        self.kill_game_process()
        
        self.log_message("正在启动俄罗斯方块...")
        try:
            # 2. 启动进程并记录到 self.game_process
            # 这样 _monitoring_loop 里的 kill_game_process() 就能控制它了
            if sys.platform == "win32":
                self.game_process = subprocess.Popen([sys.executable, "tetris_game.py"], creationflags=subprocess.CREATE_NEW_CONSOLE)
            else:
                self.game_process = subprocess.Popen([sys.executable, "tetris_game.py"])
                
        except Exception as e:
            self.log_message(f"俄罗斯方块启动失败: {e}")
            self.game_process = None

    # [main_gui.py] -> Class App -> 添加到 launch_tetris 下面

    def launch_novel_reader(self):
        """启动小说阅读器子进程"""
        # 1. 启动前先清理旧进程 (不管是游戏还是小说，一次只能运行一个)
        self.kill_game_process()
        
        self.log_message("正在启动小说阅读器...")
        try:
            # 2. 启动进程并记录到 self.game_process
            # 这样检测到老板时，阅读器会被立即关闭
            if sys.platform == "win32":
                self.game_process = subprocess.Popen([sys.executable, "novel_reader.py"], creationflags=subprocess.CREATE_NEW_CONSOLE)
            else:
                self.game_process = subprocess.Popen([sys.executable, "novel_reader.py"])
                
        except Exception as e:
            self.log_message(f"小说阅读器启动失败: {e}")
            self.game_process = None

    def run_training(self):
        """运行模型训练"""
        self.train_log.delete("0.0", "end")
        self.train_log.insert("end", "开始训练...\n")
        self.btn_run_train.configure(state="disabled")
        
        def _train_thread():
            try:
                # 重定向标准输出到文本框
                import io
                from contextlib import redirect_stdout
                
                f = io.StringIO()
                with redirect_stdout(f):
                    # 这里的调用方式取决于你的脚本结构
                    # 我们直接实例化一个新的识别器来训练
                    temp_recognizer = LightweightFaceRecognizer()
                    if not os.path.exists('data/train') or not os.listdir('data/train'):
                        print("错误：data/train 目录为空，请先采集数据。")
                    else:
                        acc = temp_recognizer.train('data/train')
                        temp_recognizer.save_model('models/lightweight_model.pkl')
                        print(f"训练完成！准确率: {acc:.2f}")
                        
                output = f.getvalue()
                self.train_log.insert("end", output)
                
                # 更新主程序的识别器
                self.recognizer.load_model('models/lightweight_model.pkl')
                self.train_log.insert("end", "\n模型已重新加载到主系统。\n")
                
            except Exception as e:
                self.train_log.insert("end", f"\n训练出错: {e}")
                import traceback
                self.train_log.insert("end", traceback.format_exc())
            finally:
                self.btn_run_train.configure(state="normal")

        threading.Thread(target=_train_thread, daemon=True).start()

    def toggle_collection(self):
        """开关采集模式"""
        if self.is_collecting:
            self.is_collecting = False
            self.stop_event.set()
            self.btn_start_collect.configure(text="开始摄像头", fg_color="blue")
            self.collect_status.configure(text="摄像头已关闭")
        else:
            self.is_collecting = True
            self.stop_event.clear()
            self.btn_start_collect.configure(text="停止摄像头", fg_color="red")
            self.collect_status.configure(text=f"正在采集: {self.entry_name.get()} (按 'C' 保存)")
            threading.Thread(target=self._collection_loop, daemon=True).start()

    def _collection_loop(self):
        name = self.entry_name.get()
        save_dir = os.path.join('data/train', name)
        os.makedirs(save_dir, exist_ok=True)
        
        cap = cv2.VideoCapture(0)
        count = len(os.listdir(save_dir))
        
        # 为了响应键盘事件，我们需要一个巧妙的方法
        # 因为我们没有 cv2.imshow 窗口，无法使用 cv2.waitKey
        # 这里我们使用一个简单的绑定到GUI按键事件的方法
        
        def on_key(event):
            nonlocal count
            if self.is_collecting and event.char == 'c':
                ret, frame = cap.read()
                if ret:
                    # 使用检测器提取人脸
                    faces = self.collector.face_detector.detect_faces(frame)
                    if faces:
                        face = max(faces, key=lambda f: f[2] * f[3])
                        face_roi = self.collector.face_detector.extract_face(frame, face)
                        if face_roi is not None:
                            filename = os.path.join(save_dir, f"{name}_{count:03d}.jpg")
                            cv2.imwrite(filename, face_roi)
                            count += 1
                            self.collect_status.configure(text=f"已保存: {count} 张")
                            print(f"Saved {filename}")

        # 绑定按键到主窗口
        self.bind('<Key>', on_key)
        
        while self.is_collecting and not self.stop_event.is_set():
            ret, frame = cap.read()
            if ret:
                # 绘制人脸框用于预览
                faces = self.collector.face_detector.detect_faces(frame)
                frame = self.collector.face_detector.draw_faces(frame, faces)
                
                # 转换格式显示
                self._display_frame(frame, self.collect_video_label)
            
            time.sleep(0.03)
            
        cap.release()
        self.unbind('<Key>')

    def toggle_monitoring(self):
        """开关监控模式"""
        if self.is_monitoring:
            self.is_monitoring = False
            self.stop_event.set()
            self.btn_toggle_monitor.configure(text="启动监控", fg_color="green")
            self.status_label.configure(text="已停止", text_color="gray")
        else:
            if not self.recognizer.is_trained:
                self.log_message("错误：模型未训练，无法启动监控。")
                return
                
            self.is_monitoring = True
            self.stop_event.clear()
            self.btn_toggle_monitor.configure(text="停止监控", fg_color="red")
            self.status_label.configure(text="正在监控中...", text_color="green")
            threading.Thread(target=self._monitoring_loop, daemon=True).start()

    def _monitoring_loop(self):
        cap = cv2.VideoCapture(0)
        self.log_message("摄像头已启动，开始监控...")
        
        target_persons = ["Boss"] # 可以根据需要修改
        
        while self.is_monitoring and not self.stop_event.is_set():
            ret, frame = cap.read()
            if not ret:
                break
            
            # 识别逻辑
            try:
                results = self.recognizer.predict_faces(frame)
                
                detected_names = []
                for result in results:
                    identity = result['identity']
                    confidence = result['confidence']
                    x, y, w, h = result['bbox']
                    
                    color = (0, 255, 0) if identity == "Unknown" else (0, 0, 255)
                    cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
                    cv2.putText(frame, f"{identity} ({confidence:.2f})", (x, y-10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
                    
                    
                    # 添加到Class App的_monitoring_loop方法内部

                    detected_names.append(identity)
                    
                    # 触发逻辑
                    if identity in target_persons and confidence > 0.6 and not self.vscode_triggered:
                    
                        self.log_message(f"警告: 检测到 {identity}!")
                        self.log_message("执行紧急预案...")
                        
                        # 1. 锁定状态
                        self.vscode_triggered = True
                        
                        # 2. 关闭游戏
                        self.kill_game_process()
                        
                        # 3. 不再最小化界面
                        
                        # 4. 读取配置并执行切屏
                        # 获取当前配置的应用路径
                        app_config = self.config.get('app_switch', {})
                        use_vscode = app_config.get('use_vscode', True)
                        custom_path = app_config.get('custom_app_path', '')
                        
                        
                        # 确定目标：如果是 VS Code 模式，传 None；如果是自定义模式，传路径
                        target_app = None if use_vscode else custom_path
                        
                        
                        # 执行切屏，传入目标路径
                        self.after(100, lambda: switch_to_application(target_app))
                        
                        # 发送通知
                        self.after(100, lambda: send_notification())
                        
                        # 5. 启动冷却
                        threading.Timer(20, self._reset_trigger).start()


            except Exception as e:
                print(f"Loop Error: {e}")

            # 显示画面
            self._display_frame(frame, self.video_label)
            time.sleep(0.03)
            
        cap.release()
        self.video_label.configure(image=None)
        self.log_message("监控已结束")


    def _display_frame(self, frame, label_widget):
        """在 CTkLabel 中显示 OpenCV 图像"""
        # OpenCV 是 BGR，Pillow 需要 RGB
        rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(rgb_image)
        
        # 保持比例调整大小
        ctk_image = ctk.CTkImage(light_image=pil_image, dark_image=pil_image, size=(640, 480))
        label_widget.configure(image=ctk_image)
        label_widget.image = ctk_image # 保持引用防止被垃圾回收

    def on_closing(self):
        self.is_collecting = False
        self.is_monitoring = False
        self.stop_event.set()
        self.destroy()
    
    def launch_billiards(self):
        """启动台球游戏子进程"""
        # 启动前先清理旧进程
        self.kill_game_process()
        
        self.log_message("正在启动台球游戏...")
        try:
             # 记录进程
            if sys.platform == "win32":
                self.game_process = subprocess.Popen([sys.executable, "billiards_game.py"], creationflags=subprocess.CREATE_NEW_CONSOLE)
            else:
                self.game_process = subprocess.Popen([sys.executable, "billiards_game.py"])
        except Exception as e:
            self.log_message(f"台球启动失败: {e}")
            self.game_process = None

if __name__ == "__main__":
    app = App()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()