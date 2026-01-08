# -*- coding: utf-8 -*-
"""
配置文件 - 定义人脸识别系统的各种配置参数
"""

import os

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# 数据目录
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')
TRAIN_DATA_DIR = os.path.join(DATA_DIR, 'train')
TEST_DATA_DIR = os.path.join(DATA_DIR, 'test')
MODEL_DIR = os.path.join(PROJECT_ROOT, 'models')
STATIC_DIR = os.path.join(PROJECT_ROOT, 'static')
TEMPLATES_DIR = os.path.join(PROJECT_ROOT, 'templates')

# 创建必要的目录
for directory in [DATA_DIR, TRAIN_DATA_DIR, TEST_DATA_DIR, MODEL_DIR, STATIC_DIR, TEMPLATES_DIR]:
    os.makedirs(directory, exist_ok=True)

# 图像处理配置
IMAGE_SIZE = 224
IMAGE_CHANNELS = 3
BATCH_SIZE = 32
EPOCHS = 50

# 模型配置
MODEL_NAME = 'boss_face_recognition'
MODEL_PATH = os.path.join(MODEL_DIR, f'{MODEL_NAME}.h5')
ENCODINGS_PATH = os.path.join(MODEL_DIR, 'face_encodings.pkl')

# 摄像头配置
CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

# 人脸检测配置
FACE_DETECTION_CONFIDENCE = 0.5
MIN_FACE_SIZE = (30, 30)

# Web服务配置
FLASK_HOST = '0.0.0.0'
FLASK_PORT = 5000
FLASK_DEBUG = True

# 支持的人脸标签
FACE_LABELS = {
    'boss': 'Boss',
    'unknown': 'Unknown Person'
}