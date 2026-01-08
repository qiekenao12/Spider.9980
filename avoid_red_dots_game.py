#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
避开红点小游戏

游戏规则：
1. 控制角色避开红色障碍物
2. 收集能量点获得防护罩
3. 通过移动获得分数
4. 尽可能长时间生存

Controls:
- 方向键或WASD移动角色
- 空格键：暂停游戏
- ESC键：退出游戏
"""

import pygame
import random
import math
import sys
import os
from enum import Enum

# 初始化pygame
pygame.init()

# 初始化字体模块
pygame.font.init()

# 游戏常量
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 800
FPS = 60

# 颜色定义 - 更美观的配色方案
BLACK = (15, 15, 25)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
DARK_GRAY = (45, 45, 60)
RED = (220, 60, 60)
GREEN = (60, 220, 120)
BLUE = (60, 120, 220)
PURPLE = (180, 60, 220)
YELLOW = (255, 220, 60)
CYAN = (60, 220, 220)
ORANGE = (255, 140, 60)

# 渐变颜色
GRADIENT_TOP = (25, 25, 40)
GRADIENT_BOTTOM = (10, 10, 20)
UI_GRADIENT_START = (35, 35, 55)
UI_GRADIENT_END = (25, 25, 40)

class Particle:
    """粒子效果类 - 简化版本"""
    def __init__(self, x, y, color, velocity_x, velocity_y, life, size):
        self.x = x
        self.y = y
        self.color = color
        self.velocity_x = velocity_x
        self.velocity_y = velocity_y
        self.life = life
        self.max_life = life
        self.size = size
        
    def update(self):
        self.x += self.velocity_x
        self.y += self.velocity_y
        self.life -= 1
        
    def draw(self, screen):
        if self.life > 0:
            # 简化为纯色圆形，避免透明度计算
            color = self.color
            if isinstance(color, tuple) and len(color) == 4:  # 移除alpha通道
                color = color[:3]
            
            pygame.draw.circle(screen, color, (int(self.x), int(self.y)), max(1, int(self.size * self.life / self.max_life)))
    
    def is_alive(self):
        return self.life > 0

class FontManager:
    """字体管理器"""
    def __init__(self):
        self.fonts = {}
        self._init_fonts()
    
    def _init_fonts(self):
        """初始化字体"""
        # 尝试多种字体
        font_paths = [
            # Windows系统字体
            "C:/Windows/Fonts/simhei.ttf",  # 黑体
            "C:/Windows/Fonts/simsun.ttc",  # 宋体
            "C:/Windows/Fonts/msyh.ttc",    # 微软雅黑
            "C:/Windows/Fonts/arial.ttf",   # Arial
            # 常见字体文件名
            "arial.ttf",
            "DejaVuSans.ttf",
            "simhei.ttf",
            "simsun.ttc"
        ]
        
        # 默认字体大小 - 调整为更小的尺寸，避免超出方框
        font_sizes = {
            'small': 18,     # 从24调整为18
            'normal': 28,    # 从36调整为28
            'big': 48,       # 从72调整为48  
            'title': 60      # 从84调整为60
        }
        
        for size_name, size in font_sizes.items():
            font = None
            
            # 尝试从字体路径加载
            for font_path in font_paths:
                try:
                    if os.path.exists(font_path):
                        font = pygame.font.Font(font_path, size)
                        break
                except:
                    continue
            
            # 如果加载失败，使用系统默认字体
            if font is None:
                try:
                    font = pygame.font.Font(None, size)
                except:
                    font = pygame.font.SysFont('arial', size)
            
            self.fonts[size_name] = font
    
    def get_font(self, size_name='normal'):
        """获取字体"""
        return self.fonts.get(size_name, self.fonts.get('normal'))
    
    def render_text(self, text, color=WHITE, size_name='normal', anti_alias=True):
        """渲染文本 - 优化版本，避免方框"""
        font = self.get_font(size_name)
        try:
            # 启用抗锯齿并确保透明背景
            return font.render(text, anti_alias, color)
        except:
            # 如果渲染失败，尝试使用ASCII字符
            try:
                ascii_text = ''.join(ord(char) < 128 and char or '?' for char in text)
                return font.render(ascii_text, anti_alias, color)
            except:
                # 最后回退方案
                return font.render('Text', anti_alias, color)

class GameState(Enum):
    MENU = 1
    PLAYING = 2
    PAUSED = 3
    GAME_OVER = 4

class Player:
    """玩家角色类"""
    
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.width = 30
        self.height = 30
        self.speed = 5
        self.max_speed = 8
        self.color = CYAN
        self.shield_active = False
        self.shield_duration = 0
        self.max_shield_duration = 600  # 10秒防护罩
        self.last_position = (x, y)
        self.movement_score = 0
        self.total_distance = 0
        self.trail_particles = []
        
    def update(self, keys_pressed):
        """更新玩家状态"""
        # 保存上一帧位置
        self.last_position = (self.x, self.y)
        
        # 移动控制
        if keys_pressed[pygame.K_LEFT] or keys_pressed[pygame.K_a]:
            self.x -= self.speed
        if keys_pressed[pygame.K_RIGHT] or keys_pressed[pygame.K_d]:
            self.x += self.speed
        if keys_pressed[pygame.K_UP] or keys_pressed[pygame.K_w]:
            self.y -= self.speed
        if keys_pressed[pygame.K_DOWN] or keys_pressed[pygame.K_s]:
            self.y += self.speed  # 修复：应该是 += 而不是 -=
            
        # 边界检查
        self.x = max(0, min(SCREEN_WIDTH - self.width, self.x))
        self.y = max(0, min(SCREEN_HEIGHT - self.height, self.y))
        
        # 计算移动距离和得分
        distance = math.sqrt((self.x - self.last_position[0])**2 + (self.y - self.last_position[1])**2)
        self.total_distance += distance
        if distance > 0:  # 只有实际移动才增加分数
            self.movement_score += max(1, int(distance * 0.2))  # 调整系数从0.1到0.2，并确保至少有1分
            
        # 更新防护罩
        if self.shield_active:
            self.shield_duration -= 1
            if self.shield_duration <= 0:
                self.shield_active = False
                self.shield_duration = 0
                
        # 创建移动轨迹粒子
        if distance > 0:
            for _ in range(2):
                particle = Particle(
                    self.x + self.width//2 + random.randint(-10, 10),
                    self.y + self.height//2 + random.randint(-10, 10),
                    CYAN,
                    random.randint(-1, 1),
                    random.randint(-1, 1),
                    random.randint(15, 30),
                    random.randint(2, 4)
                )
                self.trail_particles.append(particle)
        
        # 更新粒子
        for particle in self.trail_particles[:]:
            particle.update()
            if not particle.is_alive():
                self.trail_particles.remove(particle)
    
    def draw(self, screen):
        """绘制玩家"""
        # 绘制轨迹粒子
        for particle in self.trail_particles:
            particle.draw(screen)
        
        # 绘制防护罩效果
        if self.shield_active:
            # 防护罩光环效果 - 更华丽
            shield_radius = 25 + 8 * math.sin(pygame.time.get_ticks() * 0.02)
            pygame.draw.circle(screen, BLUE, (int(self.x + self.width//2), int(self.y + self.height//2)), int(shield_radius), 2)
            pygame.draw.circle(screen, CYAN, (int(self.x + self.width//2), int(self.y + self.height//2)), int(shield_radius-3), 1)
            pygame.draw.circle(screen, (100, 200, 255), (int(self.x + self.width//2), int(self.y + self.height//2)), int(shield_radius-6), 1)
        
        # 绘制玩家主体 - 更精美
        pygame.draw.rect(screen, self.color, (self.x, self.y, self.width, self.height), border_radius=6)
        pygame.draw.rect(screen, WHITE, (self.x, self.y, self.width, self.height), 2, border_radius=6)
        
        # 绘制玩家眼睛
        eye_size = 4
        pygame.draw.circle(screen, BLACK, (int(self.x + 8), int(self.y + 10)), eye_size)
        pygame.draw.circle(screen, BLACK, (int(self.x + 22), int(self.y + 10)), eye_size)
        # 眼睛高光
        pygame.draw.circle(screen, WHITE, (int(self.x + 7), int(self.y + 9)), 1)
        pygame.draw.circle(screen, WHITE, (int(self.x + 21), int(self.y + 9)), 1)
    
    def activate_shield(self):
        """激活防护罩"""
        self.shield_active = True
        self.shield_duration = self.max_shield_duration
        
    def get_rect(self):
        """获取碰撞检测矩形"""
        return pygame.Rect(self.x, self.y, self.width, self.height)

class RedDot:
    """红点障碍物类"""
    
    def __init__(self, x, y, speed_x, speed_y):
        self.x = x
        self.y = y
        self.radius = random.randint(10, 18)
        self.speed_x = speed_x
        self.speed_y = speed_y
        self.color = RED
        self.trail = []  # 轨迹效果
        self.glow_effect = random.randint(0, 360)
        
    def update(self):
        """更新红点位置"""
        # 保存轨迹
        self.trail.append((self.x, self.y))
        if len(self.trail) > 8:
            self.trail.pop(0)
            
        self.x += self.speed_x
        self.y += self.speed_y
        
        # 边界反弹
        if self.x <= self.radius or self.x >= SCREEN_WIDTH - self.radius:
            self.speed_x = -self.speed_x
        if self.y <= self.radius or self.y >= SCREEN_HEIGHT - self.radius:
            self.speed_y = -self.speed_y
            
        # 保持在边界内
        self.x = max(self.radius, min(SCREEN_WIDTH - self.radius, self.x))
        self.y = max(self.radius, min(SCREEN_HEIGHT - self.radius, self.y))
        
        # 更新光晕效果
        self.glow_effect += 3
        
    def draw(self, screen):
        """绘制红点"""
        # 绘制轨迹效果
        for i, (trail_x, trail_y) in enumerate(self.trail):
            alpha = int(100 * (i / len(self.trail)))
            trail_radius = self.radius * (i / len(self.trail))
            if trail_radius > 0:
                pygame.draw.circle(screen, (*self.color, alpha), (int(trail_x), int(trail_y)), int(trail_radius))
        
        # 绘制发光效果
        glow_size = self.radius + 6 + math.sin(self.glow_effect * 0.1) * 2
        for i in range(3):
            alpha = 80 - i * 25
            glow_color = (*self.color, alpha)
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), int(glow_size - i * 2))
        
        # 绘制主体
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), self.radius, 2)
        
        # 内部高光
        pygame.draw.circle(screen, (255, 150, 150), (int(self.x), int(self.y)), self.radius - 3)
        
    def get_rect(self):
        """获取碰撞检测矩形"""
        return pygame.Rect(int(self.x - self.radius), int(self.y - self.radius), 
                          self.radius * 2, self.radius * 2)

class EnergyPoint:
    """能量点类"""
    
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius = 12
        self.color = GREEN
        self.pulse_phase = 0
        self.active = True
        self.rotation = 0
        
    def update(self):
        """更新能量点"""
        self.pulse_phase += 0.3
        self.rotation += 2
        
    def draw(self, screen):
        """绘制能量点"""
        if not self.active:
            return
            
        # 脉冲效果
        pulse_radius = self.radius + 4 * math.sin(self.pulse_phase)
        
        # 外层光环
        pygame.draw.circle(screen, GREEN, (int(self.x), int(self.y)), int(pulse_radius), 2)
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), int(pulse_radius - 2), 1)
        
        # 绘制旋转的能量符号
        points = []
        for i in range(6):
            angle = self.rotation + i * 60
            x = self.x + math.cos(math.radians(angle)) * self.radius
            y = self.y + math.sin(math.radians(angle)) * self.radius
            points.append((x, y))
        
        pygame.draw.polygon(screen, GREEN, points)
        pygame.draw.polygon(screen, WHITE, points, 1)
        
        # 主体
        pygame.draw.circle(screen, YELLOW, (int(self.x), int(self.y)), 4)
        
        # 内部十字
        cross_size = 6
        pygame.draw.line(screen, WHITE, 
                        (int(self.x - cross_size), int(self.y)), 
                        (int(self.x + cross_size), int(self.y)), 2)
        pygame.draw.line(screen, WHITE, 
                        (int(self.x), int(self.y - cross_size)), 
                        (int(self.x), int(self.y + cross_size)), 2)
    
    def get_rect(self):
        """获取碰撞检测矩形"""
        return pygame.Rect(int(self.x - self.radius), int(self.y - self.radius), 
                          self.radius * 2, self.radius * 2)

class GradientBackground:
    """渐变背景类 - 优化版本"""
    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.offset = 0
        self.background_surface = None
        self.grid_surface = None
        self._create_background_cache()
        
    def _create_background_cache(self):
        """创建背景缓存，提高性能"""
        self.background_surface = pygame.Surface((self.width, self.height))
        
        # 简化渐变算法，只计算少量点然后插值
        for y in range(0, self.height, 4):  # 每4行计算一次
            ratio = y / self.height
            r = int(GRADIENT_TOP[0] * (1 - ratio) + GRADIENT_BOTTOM[0] * ratio)
            g = int(GRADIENT_TOP[1] * (1 - ratio) + GRADIENT_BOTTOM[1] * ratio)
            b = int(GRADIENT_TOP[2] * (1 - ratio) + GRADIENT_BOTTOM[2] * ratio)
            
            color = (r, g, b)
            pygame.draw.line(self.background_surface, color, (0, y), (self.width, y), 4)
        
        # 创建网格表面
        self.grid_surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        
    def update(self):
        """更新背景动画"""
        self.offset += 0.2  # 减少动画速度
        
    def draw(self, screen):
        """绘制渐变背景"""
        # 绘制渐变背景
        screen.blit(self.background_surface, (0, 0))
        
        # 简化网格效果，只绘制少量线条
        grid_offset = int(self.offset) % 100  # 增加网格间距
        self.grid_surface.fill((0, 0, 0, 0))  # 清空透明层
        
        # 只绘制垂直线，减少性能消耗
        for x in range(0, self.width, 100):
            pygame.draw.line(self.grid_surface, (30, 30, 50, 20), 
                           (x + grid_offset, 0), (x + grid_offset, self.height), 1)
        
        screen.blit(self.grid_surface, (0, 0))

class Game:
    """游戏主类"""
    
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("避开红点")
        self.clock = pygame.time.Clock()
        
        # 初始化字体管理器
        self.font_manager = FontManager()
        
        self.state = GameState.MENU
        self.reset_game()
        
        # 美化效果
        self.particles = []
        self.background = GradientBackground(SCREEN_WIDTH, SCREEN_HEIGHT)
        self.ui_animation_timer = 0
        
    def reset_game(self):
        """重置游戏"""
        self.player = Player(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
        self.red_dots = []
        self.energy_points = []
        self.score = 0
        self.survival_time = 0
        self.game_start_time = pygame.time.get_ticks()
        self.dot_spawn_timer = 0
        self.energy_spawn_timer = 0
        self.max_red_dots = 8
        self.max_energy_points = 3
        
        # 生成初始红点
        for _ in range(3):
            self.spawn_red_dot()
    
    def create_explosion_particles(self, x, y, color, count=15):
        """创建爆炸粒子效果"""
        for _ in range(count):
            particle = Particle(
                x, y, color,
                random.randint(-4, 4), random.randint(-4, 4),
                random.randint(20, 50),
                random.randint(2, 6)
            )
            self.particles.append(particle)
    
    def spawn_red_dot(self):
        """生成红点"""
        # 避免在玩家附近生成
        while True:
            x = random.randint(50, SCREEN_WIDTH - 50)
            y = random.randint(50, SCREEN_HEIGHT - 50)
            
            # 检查与玩家的距离
            distance = math.sqrt((x - self.player.x)**2 + (y - self.player.y)**2)
            if distance > 120:
                break
        
        # 随机速度
        speed_x = random.uniform(-2.5, 2.5)
        speed_y = random.uniform(-2.5, 2.5)
        if abs(speed_x) < 0.5:
            speed_x = 1 if speed_x > 0 else -1
        if abs(speed_y) < 0.5:
            speed_y = 1 if speed_y > 0 else -1
            
        self.red_dots.append(RedDot(x, y, speed_x, speed_y))
    
    def spawn_energy_point(self):
        """生成能量点"""
        # 避免在玩家和红点附近生成
        while True:
            x = random.randint(50, SCREEN_WIDTH - 50)
            y = random.randint(50, SCREEN_HEIGHT - 50)
            
            # 检查与玩家的距离
            player_distance = math.sqrt((x - self.player.x)**2 + (y - self.player.y)**2)
            
            # 检查与红点的距离
            too_close_to_dots = False
            for dot in self.red_dots:
                dot_distance = math.sqrt((x - dot.x)**2 + (y - dot.y)**2)
                if dot_distance < 80:
                    too_close_to_dots = True
                    break
            
            if player_distance > 50 and not too_close_to_dots:
                break
                
        self.energy_points.append(EnergyPoint(x, y))
    
    def handle_events(self):
        """处理事件"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
                
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False
                    
                if self.state == GameState.MENU:
                    if event.key == pygame.K_SPACE:
                        self.state = GameState.PLAYING
                        self.reset_game()
                        
                elif self.state == GameState.PLAYING:
                    if event.key == pygame.K_SPACE:
                        self.state = GameState.PAUSED
                        
                elif self.state == GameState.PAUSED:
                    if event.key == pygame.K_SPACE:
                        self.state = GameState.PLAYING
                        
                elif self.state == GameState.GAME_OVER:
                    if event.key == pygame.K_SPACE:
                        self.state = GameState.MENU
                        
        return True
    
    def update(self):
        """更新游戏逻辑"""
        # 更新背景和UI动画
        self.background.update()
        self.ui_animation_timer += 1
        
        if self.state != GameState.PLAYING:
            return
            
        keys_pressed = pygame.key.get_pressed()
        self.player.update(keys_pressed)
        
        # 更新红点
        for dot in self.red_dots:
            dot.update()
            
        # 更新能量点
        for energy in self.energy_points:
            energy.update()
            
        # 生成新的红点
        self.dot_spawn_timer += 1
        if self.dot_spawn_timer >= 120 and len(self.red_dots) < self.max_red_dots:  # 每2秒
            self.spawn_red_dot()
            self.dot_spawn_timer = 0
            
        # 生成新的能量点
        self.energy_spawn_timer += 1
        if self.energy_spawn_timer >= 600 and len(self.energy_points) < self.max_energy_points:  # 每10秒
            self.spawn_energy_point()
            self.energy_spawn_timer = 0
            
        # 碰撞检测 - 红点
        player_rect = self.player.get_rect()
        for dot in self.red_dots[:]:
            dot_rect = dot.get_rect()
            if player_rect.colliderect(dot_rect):
                if self.player.shield_active:
                    # 防护罩激活，移除红点并创建粒子效果
                    self.red_dots.remove(dot)
                    self.score += 50
                    self.create_explosion_particles(dot.x, dot.y, RED)
                else:
                    # 游戏结束
                    self.state = GameState.GAME_OVER
                    break
                    
        # 碰撞检测 - 能量点
        for energy in self.energy_points[:]:
            if energy.active:
                energy_rect = energy.get_rect()
                if player_rect.colliderect(energy_rect):
                    energy.active = False
                    self.energy_points.remove(energy)
                    self.player.activate_shield()
                    self.score += 100
                    self.create_explosion_particles(energy.x, energy.y, GREEN)
                    
        # 更新分数
        self.survival_time += 1
        self.score += 1  # 生存时间分数
        
        # 更新粒子效果
        for particle in self.particles[:]:
            particle.update()
            if not particle.is_alive():
                self.particles.remove(particle)
        
    def draw(self):
        """绘制游戏"""
        # 绘制渐变背景
        self.background.draw(self.screen)
        
        if self.state == GameState.MENU:
            self.draw_menu()
        elif self.state == GameState.PLAYING:
            self.draw_game()
        elif self.state == GameState.PAUSED:
            self.draw_game()
            self.draw_pause_screen()
        elif self.state == GameState.GAME_OVER:
            self.draw_game()
            self.draw_game_over()
            
        # 绘制粒子效果（在最上层）
        for particle in self.particles:
            particle.draw(self.screen)
            
        pygame.display.flip()
    
    def draw_menu(self):
        """绘制菜单界面"""
        # 标题动画效果
        title_bounce = math.sin(self.ui_animation_timer * 0.05) * 10
        title = self.font_manager.render_text("避开红点小游戏", WHITE, 'title')
        title_rect = title.get_rect(center=(SCREEN_WIDTH//2, 200 + title_bounce))
        
        # 标题光晕效果
        title_glow = self.font_manager.render_text("避开红点小游戏", CYAN, 'title')
        for offset in [(3, 3), (-3, -3), (3, -3), (-3, 3)]:
            glow_rect = title_glow.get_rect(center=(SCREEN_WIDTH//2 + offset[0], 200 + title_bounce + offset[1]))
            glow_surface = title_glow.copy()
            glow_surface.set_alpha(100)
            self.screen.blit(glow_surface, glow_rect)
        
        self.screen.blit(title, title_rect)
        
        subtitle = self.font_manager.render_text("避开红色障碍物，收集能量点，挑战生存极限！", YELLOW, 'normal')
        subtitle_rect = subtitle.get_rect(center=(SCREEN_WIDTH//2, 280))
        self.screen.blit(subtitle, subtitle_rect)
        
        # 装饰性分隔线
        line_width = 500
        start_x = (SCREEN_WIDTH - line_width) // 2
        pygame.draw.line(self.screen, CYAN, (start_x, 320), (start_x + line_width, 320), 2)
        
        # 游戏说明 - 美化布局
        instructions = [
            ("游戏规则：", CYAN),
            ("1.控制角色避开红色障碍物", WHITE),
            ("2.收集绿色能量点获得防护罩", WHITE),
            ("3.通过移动获得额外分数", WHITE),
            ("4.尽可能长时间生存", WHITE),
            ("", WHITE),
            ("操作说明：", CYAN),
            ("方向键或WASD：移动角色", WHITE),
            ("空格键：暂停游戏", WHITE),
            ("ESC键：退出游戏", WHITE),
            ("", WHITE),
            ("按空格键开始游戏", YELLOW)
        ]
        
        y_offset = 380
        for i, (text, color) in enumerate(instructions):
            if text:
                # 添加文字闪烁效果
                if "开始游戏" in text:
                    alpha = int(128 + 127 * math.sin(self.ui_animation_timer * 0.1))
                    text_surface = self.font_manager.render_text(text, color, 'normal')
                    text_surface.set_alpha(alpha)
                    text_rect = text_surface.get_rect(center=(SCREEN_WIDTH//2, y_offset))
                    self.screen.blit(text_surface, text_rect)
                else:
                    text_surface = self.font_manager.render_text(text, color, 'normal')  # 从'small'改为'normal'，增大字体
                    text_rect = text_surface.get_rect(center=(SCREEN_WIDTH//2, y_offset))
                    self.screen.blit(text_surface, text_rect)
            y_offset += 35
    
    def draw_game(self):
        """绘制游戏界面"""
        # 绘制游戏对象
        self.player.draw(self.screen)
        
        for dot in self.red_dots:
            dot.draw(self.screen)
            
        for energy in self.energy_points:
            energy.draw(self.screen)
            
        # 绘制UI
        self.draw_ui()
    
    def draw_ui(self):
        """绘制用户界面 - 美化版本，减小尺寸减少遮挡"""
        # 减小UI背景尺寸
        ui_bg = pygame.Surface((280, 160), pygame.SRCALPHA)  # 从340x200减小到280x160
        
        # 创建渐变背景
        for i in range(160):  # 从200减小到160
            alpha = int(180 * (1 - i / 160))
            color = (UI_GRADIENT_START[0], UI_GRADIENT_START[1], UI_GRADIENT_START[2], alpha)
            pygame.draw.line(ui_bg, color, (0, i), (280, i))
        
        self.screen.blit(ui_bg, (10, 10))
        
        # 减小边框尺寸
        pygame.draw.rect(self.screen, CYAN, (10, 10, 280, 160), 2, border_radius=8)  # 从340x200改为280x160
        
        # 绘制分数信息 - 使用动画效果，减小间距
        ui_bounce = math.sin(self.ui_animation_timer * 0.1) * 2
        
        score_color = WHITE
        score_text = self.font_manager.render_text(f"分数: {self.score}", score_color, 'normal')
        self.screen.blit(score_text, (20, 18 + ui_bounce))  # 减小边距从25到20
        
        survival_time_seconds = self.survival_time // FPS
        time_color = CYAN if survival_time_seconds < 30 else YELLOW if survival_time_seconds < 60 else ORANGE
        time_text = self.font_manager.render_text(f"生存时间: {survival_time_seconds}秒", time_color, 'normal')
        self.screen.blit(time_text, (20, 48 + ui_bounce))  # 从60减小到48
        
        movement_color = GREEN
        movement_text = self.font_manager.render_text(f"移动分数: {self.player.movement_score}", movement_color, 'normal')
        self.screen.blit(movement_text, (20, 78 + ui_bounce))  # 从100减小到78
        
        # 防护罩状态 - 增强视觉效果
        if self.player.shield_active:
            shield_glow = math.sin(self.ui_animation_timer * 0.3) * 0.5 + 0.5
            shield_color = (int(GREEN[0] * shield_glow), int(GREEN[1] * shield_glow), int(GREEN[2] * shield_glow))
            time_left = self.player.shield_duration // FPS
            shield_text = self.font_manager.render_text(f"防护罩: 激活 (剩余{time_left}秒)", shield_color, 'normal')
            self.screen.blit(shield_text, (20, 108 + ui_bounce))  # 从140减小到108
        else:
            shield_text = self.font_manager.render_text("防护罩: 未激活", RED, 'normal')
            self.screen.blit(shield_text, (20, 108 + ui_bounce))  # 从140减小到108
    
    def draw_pause_screen(self):
        """绘制暂停界面"""
        # 半透明背景
        pause_bg = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        pause_bg.fill((0, 0, 0, 180))
        self.screen.blit(pause_bg, (0, 0))
        
        # 暂停文字动画
        pause_bounce = math.sin(self.ui_animation_timer * 0.05) * 8
        pause_text = self.font_manager.render_text("游戏暂停", WHITE, 'title')
        pause_rect = pause_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 - 50 + pause_bounce))
        self.screen.blit(pause_text, pause_rect)
        
        continue_text = self.font_manager.render_text("按空格键继续", CYAN, 'normal')
        continue_rect = continue_text.get_rect(center=(SCREEN_WIDTH//2, SCREEN_HEIGHT//2 + 50))
        
        # 添加文字闪烁效果
        alpha = int(128 + 127 * math.sin(self.ui_animation_timer * 0.1))
        continue_surface = continue_text.copy()
        continue_surface.set_alpha(alpha)
        self.screen.blit(continue_surface, continue_rect)
    
    def draw_game_over(self):
        """绘制游戏结束界面"""
        # 半透明背景
        game_over_bg = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        game_over_bg.fill((0, 0, 0, 200))
        self.screen.blit(game_over_bg, (0, 0))
        
        # 游戏结束文字动画
        game_over_pulse = math.sin(self.ui_animation_timer * 0.1) * 0.3 + 0.7
        game_over_color = (int(RED[0] * game_over_pulse), int(RED[1] * game_over_pulse), int(RED[2] * game_over_pulse))
        
        game_over_text = self.font_manager.render_text("游戏结束", game_over_color, 'title')
        game_over_rect = game_over_text.get_rect(center=(SCREEN_WIDTH//2, 250))
        self.screen.blit(game_over_text, game_over_rect)
        
        # 最终分数 - 加上移动距离分数
        total_final_score = self.score + self.player.movement_score
        final_score = self.font_manager.render_text(f"最终分数: {total_final_score}", WHITE, 'big')
        final_score_rect = final_score.get_rect(center=(SCREEN_WIDTH//2, 350))
        self.screen.blit(final_score, final_score_rect)
        
        survival_time_seconds = self.survival_time // FPS
        survival_text = self.font_manager.render_text(f"生存时间: {survival_time_seconds}秒", CYAN, 'normal')
        survival_rect = survival_text.get_rect(center=(SCREEN_WIDTH//2, 400))
        self.screen.blit(survival_text, survival_rect)
        
        movement_text = self.font_manager.render_text(f"移动距离分数: {self.player.movement_score}", GREEN, 'normal')
        movement_rect = movement_text.get_rect(center=(SCREEN_WIDTH//2, 450))
        self.screen.blit(movement_text, movement_rect)
        
        # 性能评级
        if self.score >= 10000:
            rating = "完美!"
            rating_color = YELLOW
        elif self.score >= 5000:
            rating = "优秀!"
            rating_color = GREEN
        elif self.score >= 2000:
            rating = "良好!"
            rating_color = BLUE
        else:
            rating = "继续努力!"
            rating_color = GRAY
            
        rating_text = self.font_manager.render_text(f"评级: {rating}", rating_color, 'normal')
        rating_rect = rating_text.get_rect(center=(SCREEN_WIDTH//2, 500))
        self.screen.blit(rating_text, rating_rect)
        
        restart_text = self.font_manager.render_text("按空格键返回主菜单", WHITE, 'normal')
        restart_rect = restart_text.get_rect(center=(SCREEN_WIDTH//2, 580))
        
        # 添加闪烁效果
        alpha = int(128 + 127 * math.sin(self.ui_animation_timer * 0.08))
        restart_surface = restart_text.copy()
        restart_surface.set_alpha(alpha)
        self.screen.blit(restart_surface, restart_rect)
    
    def run(self):
        """运行游戏主循环"""
        running = True
        while running:
            running = self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        
        pygame.quit()
        sys.exit()

def main():
    """主函数"""
    print("启动避开红点小游戏")
    print("游戏目标：避开红点，收集能量点，尽可能长时间生存！")
    print("操作说明：")
    print("方向键或WASD：移动角色")
    print("空格键：暂停/继续游戏")
    print("ESC键：退出游戏")
    print("=" * 60)
    
    game = Game()
    game.run()

if __name__ == "__main__":
    main()