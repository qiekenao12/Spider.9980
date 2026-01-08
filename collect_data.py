#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据收集脚本 - 专门采集人脸数据，兼容Python 3.8.10
轻量级版本，专注于人脸数据收集，不采集其他物品
"""

import os
import sys
import cv2
import argparse
import shutil
import time
from pathlib import Path

# 设置控制台编码为UTF-8（解决中文显示问题）
if sys.platform.startswith('win'):
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.detach())
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.detach())

class LightweightFaceDetector:
    """轻量级人脸检测器"""
    
    def __init__(self):
        # 初始化人脸检测器
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.detector = cv2.CascadeClassifier(cascade_path)
        
        if self.detector.empty():
            raise ValueError("无法加载人脸检测器")
        
        print("人脸检测器初始化完成")
    
    def detect_faces(self, image):
        """检测图像中的人脸"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.detector.detectMultiScale(
            gray, 
            scaleFactor=1.1, 
            minNeighbors=4, 
            minSize=(30, 30)
        )
        return [(x, y, w, h) for (x, y, w, h) in faces]
    
    def extract_face(self, image, face_bbox):
        """提取人脸区域"""
        x, y, w, h = face_bbox
        face_roi = image[y:y+h, x:x+w]
        
        if face_roi.size == 0:
            return None
        
        # 调整人脸尺寸为标准大小
        face_roi = cv2.resize(face_roi, (128, 128))
        return face_roi
    
    def draw_faces(self, image, faces):
        """在图像上绘制人脸框"""
        for (x, y, w, h) in faces:
            cv2.rectangle(image, (x, y), (x+w, y+h), (0, 255, 0), 2)
        return image

class LightweightDataCollector:
    """轻量级数据收集器 - 只收集人脸数据"""
    
    def __init__(self):
        self.face_detector = LightweightFaceDetector()
        
        # 设置数据目录
        self.train_data_dir = 'data/train'
        self.test_data_dir = 'data/test'
        
        # 创建目录结构
        os.makedirs(self.train_data_dir, exist_ok=True)
        os.makedirs(self.test_data_dir, exist_ok=True)
        
        print("轻量级数据收集器初始化完成")
    
    def capture_faces_from_camera(self, person_name, num_images=30, quality_threshold=0.05):
        """从摄像头捕获人脸数据（只采集人脸）"""
        save_dir = os.path.join(self.train_data_dir, person_name)
        os.makedirs(save_dir, exist_ok=True)
        
        print(f"开始为 {person_name} 采集人脸数据...")
        print(f"目标采集数量: {num_images} 张人脸图像")
        print(">> 使用方法:")
        print("   - 正对摄像头，确保光线充足")
        print("   - 调整头部位置，确保人脸清晰可见")
        print("   - 按 'c' 键捕获人脸")
        print("   - 按 'q' 键退出")
        print("=" * 50)
        
        cap = cv2.VideoCapture(0)
        
        if not cap.isOpened():
            print("无法打开摄像头")
            return 0
        
        captured_count = 0
        last_capture_time = 0
        capture_interval = 1000  # 毫秒
        
        while captured_count < num_images:
            ret, frame = cap.read()
            
            if not ret:
                print("无法读取摄像头帧")
                break
            
            # 检测人脸
            faces = self.face_detector.detect_faces(frame)
            
            # 显示信息
            display_frame = frame.copy()
            
            # 标题信息
            cv2.putText(display_frame, f"Face Data Collection - {person_name}", (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            
            # 进度信息
            progress_text = f"Progress: {captured_count}/{num_images}"
            cv2.putText(display_frame, progress_text, (10, 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            
            # 人脸状态
            if len(faces) > 0:
                # 绘制人脸框
                display_frame = self.face_detector.draw_faces(display_frame, faces)
                
                # 如果有多个人脸，提示选择
                if len(faces) > 1:
                    cv2.putText(display_frame, "WARNING: Multiple faces detected", (10, 90), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
                    cv2.putText(display_frame, "Press 'c' to capture largest face", (10, 120), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                else:
                    cv2.putText(display_frame, "OK: Face detected, press 'c' to capture", (10, 90), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
                # 显示人脸大小信息
                face = max(faces, key=lambda f: f[2] * f[3])
                x, y, w, h = face
                face_area = w * h
                frame_area = frame.shape[0] * frame.shape[1]
                face_ratio = face_area / frame_area
                
                quality_status = "Good" if face_ratio >= 0.05 else "Too Small"
                quality_color = (0, 255, 0) if face_ratio >= 0.05 else (0, 255, 255)
                
                cv2.putText(display_frame, f"Face size: {quality_status} ({face_ratio:.2%})", (10, 150), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, quality_color, 1)
            else:
                cv2.putText(display_frame, "ERROR: No face detected, face camera", (10, 90), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
            
            # 底部提示
            cv2.putText(display_frame, "Keys: 'c'=Capture 'q'=Quit", (10, display_frame.shape[0]-20), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            
            cv2.imshow('Lightweight Face Data Collector', display_frame)
            
            # 处理按键
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                print("用户取消采集")
                break
            elif key == ord('c') and len(faces) > 0:
                current_time = cv2.getTickCount()
                if current_time - last_capture_time > capture_interval:
                    # 选择最大的人脸（通常是最清晰的人脸）
                    face = max(faces, key=lambda f: f[2] * f[3])
                    
                    # 提取人脸
                    face_roi = self.face_detector.extract_face(frame, face)
                    
                    if face_roi is not None:
                        # 质量检查
                        x, y, w, h = face
                        face_area = w * h
                        frame_area = frame.shape[0] * frame.shape[1]
                        face_ratio = face_area / frame_area
                        
                        if face_ratio >= quality_threshold:
                            # 保存图像
                            image_path = os.path.join(save_dir, f"{person_name}_{captured_count:03d}.jpg")
                            cv2.imwrite(image_path, face_roi)
                            
                            captured_count += 1
                            last_capture_time = current_time
                            
                            print(f"已捕获 {captured_count}/{num_images} 张人脸图像")
                        else:
                            print(f"人脸太小，跳过此帧 (大小比例: {face_ratio:.2%})")
        
        cap.release()
        cv2.destroyAllWindows()
        
        print(f"人脸数据采集完成!")

        print(f"实际采集数量: {captured_count}/{num_images}")
        
        return captured_count
    
    def organize_face_data(self, source_dir, target_dir=None, person_name=None):
        """整理人脸数据（只保留包含人脸的图像）"""
        if target_dir is None:
            target_dir = self.train_data_dir
        
        if person_name is None:
            person_name = os.path.basename(os.path.normpath(source_dir))
        
        target_person_dir = os.path.join(target_dir, person_name)
        os.makedirs(target_person_dir, exist_ok=True)
        
        print(f"整理 {person_name} 的人脸数据")


        
        valid_count = 0
        invalid_count = 0
        
        # 查找图像文件
        image_extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp']
        image_files = []
        
        for ext in image_extensions:
            image_files.extend(Path(source_dir).glob(ext))
        
        for i, image_file in enumerate(image_files):
            print(f"处理图像 {i+1}/{len(image_files)}: {image_file.name}")
            
            # 读取图像
            image = cv2.imread(str(image_file))
            if image is None:
                print(f"  无法读取图像")
                invalid_count += 1
                continue
            
            # 检测人脸
            faces = self.face_detector.detect_faces(image)
            
            if len(faces) > 0:
                # 包含人脸，保存到目标目录
                target_path = os.path.join(target_person_dir, f"{person_name}_{valid_count:03d}.jpg")
                shutil.copy2(image_file, target_path)
                valid_count += 1
                print(f"  包含人脸，已保存")
            else:
                # 不包含人脸，跳过
                invalid_count += 1
                print(f"  未检测到人脸，跳过")
        
        print(f"整理结果:")
        print(f"  有效人脸图像: {valid_count} 张")
        print(f"  无效图像: {invalid_count} 张")
        print(f"有效率: {valid_count/(valid_count+invalid_count)*100:.1f}%")
        
        return valid_count
    
    def validate_face_data(self, data_dir=None):
        """验证人脸数据质量（只验证人脸数据）"""
        if data_dir is None:
            data_dir = self.train_data_dir
        
        print(f"验证人脸数据质量")
        print("=" * 50)
        
        total_images = 0
        valid_faces = 0
        invalid_images = 0
        person_stats = {}
        
        if not os.path.exists(data_dir):
            print(f"数据目录不存在: {data_dir}")
            return False
        
        for person_name in os.listdir(data_dir):
            person_dir = os.path.join(data_dir, person_name)
            
            if os.path.isdir(person_dir):
                person_stats[person_name] = {
                    'total': 0, 
                    'valid_faces': 0, 
                    'invalid_images': 0,
                    'image_files': []
                }
                
                print(f"\n检查人员: {person_name}")
                
                for image_file in os.listdir(person_dir):
                    if image_file.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                        total_images += 1
                        person_stats[person_name]['total'] += 1
                        
                        # 检查图像路径
                        image_path = os.path.join(person_dir, image_file)
                        
                        # 读取图像
                        image = cv2.imread(image_path)
                        if image is None:
                            invalid_images += 1
                            person_stats[person_name]['invalid_images'] += 1
                            person_stats[person_name]['image_files'].append(f"{image_file} (无法读取)")
                            continue
                        
                        # 检测人脸
                        faces = self.face_detector.detect_faces(image)
                        
                        if len(faces) > 0:
                            valid_faces += 1
                            person_stats[person_name]['valid_faces'] += 1
                            
                            # 计算人脸大小
                            max_face = max(faces, key=lambda f: f[2] * f[3])
                            x, y, w, h = max_face
                            face_area = w * h
                            frame_area = image.shape[0] * image.shape[1]
                            face_ratio = face_area / frame_area
                            
                            person_stats[person_name]['image_files'].append(
                                f"{image_file} (人脸: {len(faces)}个, 大小:{face_ratio:.1%})"
                            )
                        else:
                            invalid_images += 1
                            person_stats[person_name]['invalid_images'] += 1
                            person_stats[person_name]['image_files'].append(f"{image_file} (✗ 未检测到人脸)")
        
        # 显示统计信息
        print(f"\n数据验证结果汇总:")
        print(f"  总图像数: {total_images}")
        print(f"  包含人脸的图像: {valid_faces}")
        print(f"  不包含人脸的图像: {invalid_images}")
        
        if total_images > 0:
            validity_rate = valid_faces / total_images * 100
            print(f"人脸数据有效率: {validity_rate:.1f}%")
            
            if validity_rate >= 90:
                print("  数据质量: 优秀")
            elif validity_rate >= 80:
                print("  数据质量: 良好")
            elif validity_rate >= 60:
                print("  数据质量: 一般，建议清理无效数据")
            else:
                print("  数据质量: 较差，需要重新采集")
        
        print(f"\n详细人员统计:")
        for person, stats in person_stats.items():
            if stats['total'] > 0:
                face_rate = stats['valid_faces'] / stats['total'] * 100
                print(f"  {person}:")
                print(f"     总数: {stats['total']}, 有效: {stats['valid_faces']}, 无效: {stats['invalid_images']}")
                print(f"     人脸检测率: {face_rate:.1f}%")
        
        return valid_faces >= total_images * 0.8  # 80%以上有效率
    
    def split_face_data(self, test_ratio=0.2):
        """分割人脸数据为训练集和测试集"""
        print(f"分割人脸数据: 训练集 {(1-test_ratio)*100:.0f}%, 测试集 {test_ratio*100:.0f}%")
        print("=" * 50)
        
        # 创建测试目录
        test_dir = self.test_data_dir
        os.makedirs(test_dir, exist_ok=True)
        
        total_train = 0
        total_test = 0
        
        for person_name in os.listdir(self.train_data_dir):
            person_dir = os.path.join(self.train_data_dir, person_name)
            
            if os.path.isdir(person_dir):
                # 获取包含人脸的图像文件
                face_image_files = []
                for image_file in os.listdir(person_dir):
                    if image_file.lower().endswith(('.jpg', '.jpeg', '.png', '.bmp')):
                        image_path = os.path.join(person_dir, image_file)
                        image = cv2.imread(image_path)
                        
                        if image is not None:
                            faces = self.face_detector.detect_faces(image)
                            if len(faces) > 0:
                                face_image_files.append(image_file)
                
                if len(face_image_files) < 3:
                    print(f"{person_name}: 有效人脸图像太少 ({len(face_image_files)}张)，跳过")
                    continue
                
                # 计算分割点
                split_point = int(len(face_image_files) * (1 - test_ratio))
                train_files = face_image_files[:split_point]
                test_files = face_image_files[split_point:]
                
                # 创建目录
                train_person_dir = os.path.join(self.train_data_dir, person_name)
                test_person_dir = os.path.join(test_dir, person_name)
                os.makedirs(test_person_dir, exist_ok=True)
                
                # 复制文件
                for image_file in train_files:
                    src = os.path.join(train_person_dir, image_file)
                    dst = os.path.join(train_person_dir, image_file)  # 训练集文件已在原位置
                    # 不需要复制，文件已经在train目录中
                
                for image_file in test_files:
                    src = os.path.join(train_person_dir, image_file)
                    dst = os.path.join(test_person_dir, image_file)
                    shutil.copy2(src, dst)
                
                total_train += len(train_files)
                total_test += len(test_files)
                
                print(f"  {person_name}: 训练集 {len(train_files)}张, 测试集 {len(test_files)}张")
        
        print(f"\n数据分割完成!")
        print(f"总计: 训练集 {total_train}张, 测试集 {total_test}张")



def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='轻量级人脸数据收集工具 - Python 3.8.10')
    parser.add_argument('--action', choices=['capture', 'organize', 'validate', 'split'], 
                        default='capture', help='要执行的操作')
    parser.add_argument('--person', type=str, default='Boss', help='人员名称')
    parser.add_argument('--num_images', type=int, default=50, help='捕获人脸图像数量')
    parser.add_argument('--source_dir', type=str, help='源目录路径')
    parser.add_argument('--target_dir', type=str, help='目标目录路径')
    parser.add_argument('--data_dir', type=str, help='数据目录路径')
    parser.add_argument('--test_ratio', type=float, default=0.2, help='测试集比例')
    
    args = parser.parse_args()
    
    print(">> 轻量级人脸数据收集工具")
    print("=" * 50)
    print(f"操作模式: {args.action}")
    print(f"人员名称: {args.person}")
    print(f"采集数量: {args.num_images}")
    print("=" * 50)
    
    try:
        collector = LightweightDataCollector()
        
        if args.action == 'capture':
            collector.capture_faces_from_camera(args.person, args.num_images)
        
        elif args.action == 'organize':
            if not args.source_dir:
                print("错误: 整理操作需要指定 --source_dir 参数")
                print("使用示例: python collect_data.py --action organize --source_dir ./raw_images --person Boss")
                return
            
            collector.organize_face_data(args.source_dir, args.target_dir, args.person)
        
        elif args.action == 'validate':
            collector.validate_face_data(args.data_dir)
        
        elif args.action == 'split':
            collector.split_face_data(args.test_ratio)
        
        print("\n操作完成!")
        
    except Exception as e:
        print(f"执行出错: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()