#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
轻量级人脸识别系统 - 兼容Python 3.8.10，无需TensorFlow
基于OpenCV和传统机器学习方法，专注于快速测试和开发
支持识别特定人员时自动切换到VS Code
"""

import cv2
import numpy as np
import os
import pickle
import json
import subprocess
import platform
import sys
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
from sklearn.decomposition import PCA
import time
from tqdm import tqdm
import argparse
from config_manager import ConfigManager

class LightweightFaceRecognizer:
    """轻量级人脸识别器 - 专为Python 3.8.10优化"""
    
    def __init__(self):
        self.detector = None
        self.recognizer = None
        self.label_encoder = LabelEncoder()
        self.pca = None  # 动态创建PCA
        self.is_trained = False
        self.feature_size = 0
        self.confidence_threshold = 0.5
        
        # 初始化人脸检测器
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.detector = cv2.CascadeClassifier(cascade_path)
        
        if self.detector.empty():
            raise ValueError("无法加载人脸检测器")
        
        print("轻量级人脸识别系统初始化完成")
    
    def extract_basic_features(self, image):
        """提取基础图像特征 - 优化的版本"""
        # 转换为灰度图
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        # 调整图像大小到标准尺寸
        gray = cv2.resize(gray, (64, 64))
        
        # 1. 直方图特征
        hist = cv2.calcHist([gray], [0], None, [32], [0, 256])
        hist = hist.flatten()
        hist = hist.astype(float)
        
        # 2. 梯度特征
        grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        grad_mag = np.sqrt(grad_x**2 + grad_y**2)
        grad_hist = np.histogram(grad_mag, bins=16, range=(0, 100))[0]
        grad_hist = grad_hist.astype(float)
        
        # 3. LBP特征（简化版本）
        lbp_hist = self._extract_simple_lbp(gray)
        
        # 合并所有特征
        features = np.concatenate([hist, grad_hist, lbp_hist])
        
        # 归一化
        if features.sum() > 0:
            features /= features.sum()
        
        return features
    
    def _extract_simple_lbp(self, gray_image):
        """简化的LBP特征提取"""
        # 基本的LBP实现，不依赖skimage
        lbp = np.zeros_like(gray_image)
        kernel = np.array([[1, 2, 4],
                          [128, 0, 8],
                          [64, 32, 16]])
        
        for i in range(1, gray_image.shape[0] - 1):
            for j in range(1, gray_image.shape[1] - 1):
                center = gray_image[i, j]
                neighbors = gray_image[i-1:i+2, j-1:j+2]
                # 移除中心像素
                neighbors[1, 1] = 0
                # 创建二进制模式
                binary_pattern = (neighbors >= center).astype(int)
                lbp[i, j] = np.sum(binary_pattern * kernel)
        
        # 计算直方图
        lbp_hist, _ = np.histogram(lbp.ravel(), bins=16, range=(0, 255))
        return lbp_hist.astype(float) / (lbp_hist.sum() + 1e-7)
    
    def extract_features(self, image):
        """提取人脸特征"""
        # 检测人脸
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.detector.detectMultiScale(gray, 1.1, 4, minSize=(30, 30))
        
        if len(faces) == 0:
            return None
        
        # 使用最大的人脸
        face = max(faces, key=lambda x: x[2] * x[3])
        x, y, w, h = face
        
        # 提取人脸区域
        face_roi = image[y:y+h, x:x+w]
        if face_roi.size == 0:
            return None
        
        # 提取特征
        features = self.extract_basic_features(face_roi)
        return features
    
    def detect_faces(self, image):
        """检测人脸，返回边界框"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.detector.detectMultiScale(gray, 1.1, 4, minSize=(30, 30))
        return [(x, y, w, h) for (x, y, w, h) in faces]
    
    def train(self, data_dir, test_size=0.2, random_state=42):
        """训练模型 - 二元分类：训练集中的人 vs 其他人"""
        print("开始训练轻量级人脸识别模型（二元分类）...")
        
        # 收集训练数据
        X = []
        y = []
        
        person_count = 0
        training_persons = []
        
        # 首先收集训练集中的人员
        for person_name in os.listdir(data_dir):
            person_dir = os.path.join(data_dir, person_name)
            if not os.path.isdir(person_dir):
                continue
            
            person_count += 1
            training_persons.append(person_name)
            print(f"处理 {person_name} 的图像...")
            image_files = [f for f in os.listdir(person_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
            
            for image_file in tqdm(image_files, desc=f"处理{person_name}"):
                image_path = os.path.join(person_dir, image_file)
                image = cv2.imread(image_path)
                
                if image is None:
                    continue
                
                features = self.extract_features(image)
                if features is not None:
                    X.append(features)
                    y.append(person_name)  # 用实际的人名标记
        
        if len(X) == 0:
            raise ValueError("没有找到有效的训练数据")
        
        X = np.array(X)
        y = np.array(y)
        
        print(f"收集了 {len(X)} 个样本，{person_count} 个训练人员，特征维度: {X.shape[1]}")
        print(f"训练人员: {training_persons}")
        
        # 动态决定是否使用PCA
        use_pca = X.shape[0] > 20 and X.shape[1] > 10
        if use_pca:
            max_components = min(X.shape[0] - 1, X.shape[1], 30)
            if max_components >= 5:
                n_components = max(5, min(max_components, X.shape[0] // 3))
                print(f"应用PCA降维，保留{n_components}个主成分...")
                self.pca = PCA(n_components=n_components, whiten=True)
            else:
                use_pca = False
        
        # 划分训练和测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state, stratify=None
        )
        
        # 应用PCA降维
        if use_pca and self.pca is not None:
            X_train_pca = self.pca.fit_transform(X_train)
            X_test_pca = self.pca.transform(X_test)
        else:
            X_train_pca = X_train
            X_test_pca = X_test
            print("跳过PCA降维（数据量较小）")
        
        # 训练分类器
        print("训练分类器...")
        n_estimators = min(50, max(10, len(X_train) // 2))
        
        # 使用Random Forest分类器
        self.recognizer = RandomForestClassifier(
            n_estimators=n_estimators, 
            random_state=random_state,
            max_depth=min(10, max(3, len(X_train) // 5)),
            min_samples_split=2,
            min_samples_leaf=1
        )
        
        try:
            self.recognizer.fit(X_train_pca, y_train)
            print("Random Forest分类器训练完成")
        except Exception as e:
            print(f"SVM训练失败: {e}")
            # 备选：简单分类器
            self.recognizer = "simple_classifier"
        
        # 评估模型
        if len(X_test) > 0:
            if self.recognizer != "simple_classifier":
                y_pred = self.recognizer.predict(X_test_pca)
                accuracy = accuracy_score(y_test, y_pred)
                
                print(f"\n模型评估结果:")
                print(f"测试集准确率: {accuracy:.3f}")
                print(f"训练集大小: {len(X_train)}")
                print(f"测试集大小: {len(X_test)}")
                print(f"分类报告:")
                print(classification_report(y_test, y_pred))
            else:
                accuracy = 0.0
        else:
            accuracy = 0.0
        
        # 保存标签编码器信息
        self.label_encoder.classes_ = training_persons
        self.feature_size = X.shape[1]
        self.is_trained = True
        
        # 创建标签映射：每个训练人员映射到对应的人名，其他人映射为"Unknown"
        self.person_mapping = {person: person for person in training_persons}
        print(f"人员映射: {self.person_mapping}")
        
        print("模型训练完成！")
        print("这是一个二元分类器：")
        print("- 能够识别训练集中的人员（会显示具体姓名）")
        print("- 其他人会被识别为'Unknown'（陌生人）")
        
        return accuracy
    
    def predict(self, image, threshold=None):
        """预测人脸身份"""
        if not self.is_trained:
            raise ValueError("模型尚未训练")
        
        if threshold is None:
            threshold = self.confidence_threshold
        
        features = self.extract_features(image)
        if features is None:
            return None, 0.0
        
        # 应用PCA（如果存在）
        if self.pca is not None:
            features_pca = self.pca.transform([features])
        else:
            features_pca = [features]
        
        # 预测
        prediction = self.recognizer.predict(features_pca)[0]
        confidence = self.recognizer.predict_proba(features_pca)[0].max()
        
        if confidence < threshold:
            return "Unknown", confidence
        
        return prediction, confidence
    
    def predict_faces(self, image, threshold=None):
        """预测图像中的所有人脸"""
        if not self.is_trained:
            raise ValueError("模型尚未训练")
        
        if threshold is None:
            threshold = self.confidence_threshold
        
        faces = self.detect_faces(image)
        results = []
        
        for (x, y, w, h) in faces:
            # 提取人脸区域
            face_roi = image[y:y+h, x:x+w]
            if face_roi.size == 0:
                continue
            
            # 预测身份
            identity, confidence = self.predict(face_roi, threshold)
            
            results.append({
                'bbox': (x, y, w, h),
                'identity': identity,
                'confidence': confidence
            })
        
        return results
    
    def save_model(self, model_path):
        """保存模型"""
        if not self.is_trained:
            raise ValueError("模型尚未训练")
        
        os.makedirs(os.path.dirname(model_path), exist_ok=True)
        
        model_data = {
            'recognizer': self.recognizer,
            'label_encoder': self.label_encoder,
            'pca': self.pca,
            'is_trained': True,
            'feature_size': self.feature_size,
            'confidence_threshold': self.confidence_threshold
        }
        
        with open(model_path, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"模型已保存")
    
    def load_model(self, model_path):
        """加载模型"""
        if not os.path.exists(model_path):
            raise ValueError(f"模型文件不存在: {model_path}")
        
        with open(model_path, 'rb') as f:
            model_data = pickle.load(f)
        
        self.recognizer = model_data['recognizer']
        self.label_encoder = model_data['label_encoder']
        self.pca = model_data['pca']
        self.is_trained = model_data['is_trained']
        self.feature_size = model_data.get('feature_size', 0)
        self.confidence_threshold = model_data.get('confidence_threshold', 0.5)
        
        print(f"模型已加载")
        print(f"特征维度: {self.feature_size}, 置信度阈值: {self.confidence_threshold}")

def setup_directories():
    """设置必要的目录结构"""
    directories = [
        'data/train',
        'data/test', 
        'models',
        'logs'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
    
    print("目录结构设置完成")

def train_model():
    """训练模型的便捷函数"""
    print("开始训练轻量级人脸识别模型")
    setup_directories()
    
    # 创建识别器
    recognizer = LightweightFaceRecognizer()
    
    # 检查训练数据
    train_data_dir = 'data/train'
    model_path = 'models/lightweight_model.pkl'
    
    if not os.path.exists(train_data_dir):
        print(f"训练数据目录不存在: {train_data_dir}")
        print("请先运行数据收集: python collect_data.py --action capture --person Boss --num_images 30")
        return
    
    if not os.listdir(train_data_dir):
        print(f"训练数据目录为空: {train_data_dir}")
        print("请先收集训练数据")
        return
    
    try:
        # 训练模型
        accuracy = recognizer.train(train_data_dir)
        
        # 保存模型
        recognizer.save_model(model_path)
        
        print(f"训练成功！最终准确率: {accuracy:.3f}")
        print("接下来可以运行: python lightweight_face_recognition.py --mode recognition")
        
    except Exception as e:
        print(f"训练失败: {e}")

def send_notification():
    """发送 ServerChan 通知，信息来自配置文件"""
    try:
        config = ConfigManager().get_config()
        ncfg = config.get('notification', {})
        sckey = ncfg.get('sckey', '')
        title = ncfg.get('title', 'Boss is coming!')
        content = ncfg.get('content', 'Stop slacking off!')
        if not sckey:
            print("未配置 SCKEY，跳过通知")
            return
        url = f"https://sc.ftqq.com/{sckey}.send"
        import requests
        params = {"text": title, "desp": content}
        resp = requests.get(url, params=params, timeout=10)
        print(f"通知已发送，状态码: {resp.status_code}")
    except Exception as e:
        print(f"发送通知时出错: {e}")

# lightweight_face_recognition.py

# Windows 系统特定导入和函数

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    psapi = ctypes.windll.psapi

    # 常量定义
    SW_MAXIMIZE = 3
    SW_RESTORE = 9
    HWND_TOPMOST = -1
    HWND_NOTOPMOST = -2
    SWP_NOMOVE = 0x0002
    SWP_NOSIZE = 0x0001
    SWP_SHOWWINDOW = 0x0040
    KEYEVENTF_EXTENDEDKEY = 0x0001
    KEYEVENTF_KEYUP = 0x0002
    VK_MENU = 0x12 # Alt key

    def get_process_name_by_hwnd(hwnd):
        """通过窗口句柄获取进程的可执行文件名"""
        try:
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            # 打开进程权限
            PROCESS_QUERY_INFORMATION = 0x0400
            PROCESS_VM_READ = 0x0010
            h_process = kernel32.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
            
            if h_process:
                buffer = ctypes.create_unicode_buffer(1024)
                # 获取进程镜像文件名
                if psapi.GetProcessImageFileNameW(h_process, buffer, 1024) > 0:
                    full_path = buffer.value
                    kernel32.CloseHandle(h_process)
                    return os.path.basename(full_path) # 返回文件名，如 "chrome.exe"
                kernel32.CloseHandle(h_process)
        except Exception:
            pass
        return ""

    def switch_to_application(target_path=None):
        """
        通用切屏函数
        :param target_path: 目标应用的 .exe 路径。如果为 None，默认找 VS Code
        """
        print(f"应用切换逻辑: target_path={target_path}")
        
        # 如果没有指定路径，默认为VS Code
        if not target_path:
            target_title_keyword = "Visual Studio Code"
            target_name = "code.exe"
        else:
            # 检查路径是否存在
            if not os.path.exists(target_path):
                print(f"应用路径不存在: {target_path}")
                return False
            
            # 如果指定了路径，提取文件名
            target_name = os.path.basename(target_path).lower()
            target_title_keyword = None  # 有exe名，不依赖标题关键字
        
        # 先尝试查找应用窗口
        print(f"正在寻找已运行的目标应用: {target_name if target_name else target_title_keyword}...")
        
        found_hwnd = None
        
        def _enum_callback(hwnd, lParam):
            nonlocal found_hwnd
            if not user32.IsWindowVisible(hwnd):
                return True
            
            # 如果有exe名称，优先通过进程名匹配
            if target_name:
                try:
                    proc_name = get_process_name_by_hwnd(hwnd).lower()
                    if proc_name == target_name:
                        found_hwnd = hwnd
                        print(f"通过进程名找到: {proc_name}")
                        return False  # 找到停止
                except Exception:
                    pass  # 忽略进程名获取失败
            
            # 默认模式，通过标题匹配
            elif target_title_keyword:
                try:
                    length = user32.GetWindowTextLengthW(hwnd)
                    buff = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buff, length + 1)
                    if target_title_keyword in buff.value:
                        found_hwnd = hwnd
                        print(f"通过标题找到: {buff.value}")
                        return False
                except Exception:
                    pass  # 忽略标题获取失败
            
            return True
        
        # 搜索窗口
        try:
            user32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)(_enum_callback), 0)
        except Exception as e:
            print(f"窗口搜索失败: {e}")
        
        # 如果找到窗口，直接激活
        if found_hwnd:
            print(f"找到窗口句柄: {found_hwnd}，执行激活...")
            
            try:
                user32.keybd_event(VK_MENU, 0, KEYEVENTF_EXTENDEDKEY, 0)
                user32.keybd_event(VK_MENU, 0, KEYEVENTF_EXTENDEDKEY | KEYEVENTF_KEYUP, 0)
                
                user32.AllowSetForegroundWindow(found_hwnd)
                if user32.IsIconic(found_hwnd):
                    user32.ShowWindow(found_hwnd, SW_RESTORE)
                
                user32.ShowWindow(found_hwnd, SW_MAXIMIZE)
                user32.SetForegroundWindow(found_hwnd)
                
                user32.SetWindowPos(found_hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
                user32.SetWindowPos(found_hwnd, HWND_NOTOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
                
                print("窗口激活成功!")
                return True
                
            except Exception as e:
                print(f"窗口激活失败: {e}")
        
        # 如果没有找到窗口，启动应用
        print(f"未找到已运行的窗口，启动应用...")
        
        if not target_path:
            # 默认启动VS Code
            try:
                # 尝试常见的VS Code安装路径
                vscode_paths = [
                    r"C:\Users\%s\AppData\Local\Programs\Microsoft VS Code\Code.exe" % os.getenv('USERNAME', ''),
                    r"C:\Program Files\Microsoft VS Code\Code.exe",
                    r"C:\Program Files (x86)\Microsoft VS Code\Code.exe",
                    "code"  # 如果VS Code在PATH中
                ]
                
                for vscode_path in vscode_paths:
                    try:
                        if vscode_path == "code":
                            process = subprocess.Popen(["code"], shell=True)
                            print(f"通过命令行启动VS Code成功! 进程ID: {process.pid}")
                            time.sleep(2)
                            return True
                        else:
                            expanded_path = os.path.expandvars(vscode_path)
                            if os.path.exists(expanded_path):
                                process = subprocess.Popen([expanded_path, "--new-window"])
                                print(f"VS Code启动成功! 进程ID: {process.pid}")
                                time.sleep(2)
                                return True
                    except Exception:
                        continue
                        
                print("VS Code启动失败")
                return False
            except Exception as e:
                print(f"VS Code启动失败: {e}")
                return False
        else:
            # 启动自定义应用
            try:
                print(f"正在启动应用: {target_path}")
                
                # 方式1：直接启动
                try:
                    process = subprocess.Popen(target_path, shell=False)
                    print(f"应用启动成功! 进程ID: {process.pid}")
                    time.sleep(2)
                    return True
                except Exception as e1:
                    print(f"直接启动失败: {e1}")
                    
                    # 方式2：使用shell=True
                    try:
                        process = subprocess.Popen(target_path, shell=True)
                        print(f"使用shell启动成功! 进程ID: {process.pid}")
                        time.sleep(2)
                        return True
                    except Exception as e2:
                        print(f"Shell启动失败: {e2}")
                        
                        # 方式3：使用start命令
                        try:
                            subprocess.Popen(f'start "" "{target_path}"', shell=True)
                            print(f"使用start命令启动成功!")
                            time.sleep(2)
                            return True
                        except Exception as e3:
                            print(f"Start命令启动失败: {e3}")
                            return False
            except Exception as e:
                print(f"应用启动失败: {e}")
                return False

else:
    # 非 Windows 系统占位
    def switch_to_application(target_path=None):
        print("Function not implemented for non-Windows systems yet.")


def run_recognition():
    """运行实时识别的便捷函数"""
    print("启动实时人脸识别")
    
    # 配置要监控的人员列表
    target_persons = ["Boss"]  # 可以自定义要监控的人员
    
    # 检查模型是否存在
    model_path = 'models/lightweight_model.pkl'
    if not os.path.exists(model_path):
        print("模型文件不存在，请先训练模型")
        print("运行: python lightweight_face_recognition.py --mode train")
        return
    
    try:
        # 加载模型
        recognizer = LightweightFaceRecognizer()
        recognizer.load_model(model_path)
        
        # 启动摄像头
        print("启动摄像头...")
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            print("无法打开摄像头")
            return
        
        print("按 'q' 键退出，'s' 键截图")
        print(f"监控人员: {target_persons} (识别到这些人员时会自动切换到VS Code)")
        
        screenshot_count = 0
        vscode_launched = False  # 跟踪VS Code是否已经启动
        switch_cooldown = 0      # 切屏冷却时间，避免频繁操作
        
        while True:
            ret, frame = cap.read()
            if not ret:
                print("无法读取摄像头画面")
                break
            
            # 检测和识别
            results = recognizer.predict_faces(frame)
            
            # 检查是否识别到目标人员
            for result in results:
                identity = result['identity']
                confidence = result['confidence']
                
                # 如果识别到目标人员且置信度足够高
                if identity in target_persons and confidence > 0.6:
                    if switch_cooldown <= 0:
                        print(f"检测到目标人员: {identity} (置信度: {confidence:.2f})")
                        
                        # 只在首次识别时启动VS Code并发送通知
                        if not vscode_launched:
                            print("启动/切换到指定应用...")
                            switch_to_application()
                            print("发送通知...")
                            send_notification()
                            vscode_launched = True
                            print("VS Code已启动，通知已发送，人脸识别界面将在1秒后自动关闭...")
                            
                            # 延迟关闭界面，给用户时间看到启动信息
                            import time
                            time.sleep(1)
                            
                            # 清理资源
                            cap.release()
                            cv2.destroyAllWindows()
                            print("人脸识别界面已关闭，VS Code已激活")
                            return  # 退出函数
                        else:
                            print("再次检测到目标人员 (VS Code已启动)")
                        
                        switch_cooldown = 30  # 30帧的冷却时间
                    break
            
            # 绘制结果 - GUI界面使用英文
            for result in results:
                bbox = result['bbox']
                identity = result['identity']
                confidence = result['confidence']
                
                x, y, w, h = bbox
                
                # 选择颜色 - 根据识别结果
                if identity != "Unknown":
                    # 训练集中的人员 - 红色（高优先级）
                    color = (0, 0, 255)  # 红色 - 训练集中的人员
                    border_thickness = 3
                else:
                    # 陌生人 - 黄色
                    color = (255, 255, 0)  # 黄色 - 陌生人
                    border_thickness = 2
                
                # 绘制边界框
                cv2.rectangle(frame, (x, y), (x+w, y+h), color, border_thickness)
                
                # GUI界面显示 - 使用英文
                if identity != "Unknown":
                    label = f"{identity}: {confidence:.2f}"
                else:
                    label = f"Stranger: {confidence:.2f}"
                
                cv2.putText(frame, label, (x, y-10), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # GUI界面显示信息 - 使用英文
            cv2.putText(frame, f"Detected {len(results)} faces", (10, 30), 
                      cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            cv2.putText(frame, "Press 'q' to quit, 's' for screenshot", (10, 60), 
                      cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            # 显示监控状态
            status_text = f"Monitoring: {', '.join(target_persons)}"
            if vscode_launched:
                status_text += " | VS Code: ON"
            cv2.putText(frame, status_text, (10, frame.shape[0]-20), 
                      cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            
            # 显示VS Code启动状态提示
            if not vscode_launched:
                cv2.putText(frame, "Waiting for target person...", (10, frame.shape[0]-50), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 0), 1)
            else:
                cv2.putText(frame, "Target detected - VS Code activated", (10, frame.shape[0]-50), 
                          cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1)
            
            cv2.imshow("Lightweight Face Recognition System", frame)
            
            # 减少冷却时间
            if switch_cooldown > 0:
                switch_cooldown -= 1
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s'):
                # 截图功能
                screenshot_path = f"screenshot_{screenshot_count:03d}.jpg"
                cv2.imwrite(screenshot_path, frame)
                print(f"截图已保存: {screenshot_path}")
                screenshot_count += 1
        
        cap.release()
        cv2.destroyAllWindows()
        
    except Exception as e:
        print(f"识别过程出错: {e}")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='轻量级人脸识别系统')
    parser.add_argument('--mode', choices=['train', 'recognition'], 
                       default='recognition', help='运行模式')
    parser.add_argument('--confidence', type=float, default=0.5, 
                       help='置信度阈值')
    
    args = parser.parse_args()
    
    print("轻量级人脸识别系统 - Python 3.8.10兼容版")
    print("=" * 50)
    print(f"运行模式: {args.mode}")
    print(f"置信度阈值: {args.confidence}")
    print("=" * 50)
    
    if args.mode == 'train':
        train_model()
    else:
        run_recognition()

if __name__ == "__main__":
    main()