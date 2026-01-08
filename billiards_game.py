#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
摸鱼台球
"""

import pygame
import math
import sys
import traceback

# 全局错误捕获
try:
    # 初始化
    pygame.init()
    pygame.font.init()

    # 常量定义
    SCREEN_WIDTH = 800
    SCREEN_HEIGHT = 500
    FPS = 60

    # 颜色
    TABLE_COLOR = (34, 139, 34)
    BORDER_COLOR = (101, 67, 33)
    POCKET_COLOR = (20, 20, 20)
    WHITE = (255, 255, 255)
    BLACK = (0, 0, 0)
    RED = (200, 50, 50)
    YELLOW = (220, 220, 50)
    BLUE = (50, 50, 200)

    # 物理参数
    FRICTION = 0.985
    WALL_ELASTICITY = 0.9
    BALL_ELASTICITY = 0.95
    BALL_RADIUS = 12
    POCKET_RADIUS = 25

    class Vector:
        def __init__(self, x, y):
            self.x = float(x)
            self.y = float(y)

        def add(self, other):
            return Vector(self.x + other.x, self.y + other.y)

        def sub(self, other):
            return Vector(self.x - other.x, self.y - other.y)

        def mult(self, scalar):
            return Vector(self.x * scalar, self.y * scalar)

        def dot(self, other):
            return self.x * other.x + self.y * other.y

        def length(self):
            return math.sqrt(self.x**2 + self.y**2)

        def normalize(self):
            l = self.length()
            if l != 0:
                return Vector(self.x / l, self.y / l)
            return Vector(0, 0)

    class Ball:
        def __init__(self, x, y, color, is_cue_ball=False):
            self.pos = Vector(x, y)
            self.vel = Vector(0, 0)
            self.radius = BALL_RADIUS
            self.color = color
            self.is_cue_ball = is_cue_ball
            self.is_active = True
            
        def update(self):
            if not self.is_active:
                return
            self.pos = self.pos.add(self.vel)
            self.vel = self.vel.mult(FRICTION)
            if self.vel.length() < 0.05:
                self.vel = Vector(0, 0)

        def draw(self, screen):
            if not self.is_active:
                return
            
            # 强制转换为整数坐标，防止旧版 Pygame 崩溃
            cx, cy = int(self.pos.x), int(self.pos.y)
            
            # 阴影
            pygame.draw.circle(screen, (20, 50, 20), (cx + 2, cy + 2), self.radius)
            # 球体
            pygame.draw.circle(screen, self.color, (cx, cy), self.radius)
            # 高光
            pygame.draw.circle(screen, (255, 255, 255, 100), (cx - 3, cy - 3), 3)

            if self.is_cue_ball:
                pygame.draw.circle(screen, RED, (cx, cy), 2)

    class Game:
        def __init__(self):
            self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
            pygame.display.set_caption("台球游戏")
            self.clock = pygame.time.Clock()
            
            # 修复：使用默认字体，避免找不到系统字体导致崩溃
            self.font = pygame.font.Font(None, 24)
            
            self.border_size = 40
            self.play_area = {
                'left': self.border_size,
                'right': SCREEN_WIDTH - self.border_size,
                'top': self.border_size,
                'bottom': SCREEN_HEIGHT - self.border_size
            }
            
            self.pockets = [
                (self.border_size, self.border_size),
                (SCREEN_WIDTH//2, self.border_size - 5),
                (SCREEN_WIDTH - self.border_size, self.border_size),
                (self.border_size, SCREEN_HEIGHT - self.border_size),
                (SCREEN_WIDTH//2, SCREEN_HEIGHT - self.border_size + 5),
                (SCREEN_WIDTH - self.border_size, SCREEN_HEIGHT - self.border_size)
            ]
            self.reset_game()

        def reset_game(self):
            self.balls = []
            self.cue_ball = Ball(200, SCREEN_HEIGHT//2, WHITE, True)
            self.balls.append(self.cue_ball)
            
            start_x = 550
            start_y = SCREEN_HEIGHT // 2
            colors = [YELLOW, RED, BLUE, RED, YELLOW, BLUE, RED, YELLOW, BLUE, RED, YELLOW, BLUE, RED, YELLOW, BLACK]
            
            ball_idx = 0
            for i in range(5):
                for j in range(i + 1):
                    if ball_idx < len(colors):
                        x = start_x + i * (BALL_RADIUS * 2 + 1)
                        y = start_y - (i * BALL_RADIUS) + (j * (BALL_RADIUS * 2 + 1))
                        self.balls.append(Ball(x, y, colors[ball_idx]))
                        ball_idx += 1
            self.dragging = False
            self.drag_start = None

        def check_collisions(self):
            # 墙壁碰撞
            for ball in self.balls:
                if not ball.is_active: continue
                if ball.pos.x - ball.radius < self.play_area['left']:
                    ball.pos.x = self.play_area['left'] + ball.radius
                    ball.vel.x *= -1 * WALL_ELASTICITY
                elif ball.pos.x + ball.radius > self.play_area['right']:
                    ball.pos.x = self.play_area['right'] - ball.radius
                    ball.vel.x *= -1 * WALL_ELASTICITY
                if ball.pos.y - ball.radius < self.play_area['top']:
                    ball.pos.y = self.play_area['top'] + ball.radius
                    ball.vel.y *= -1 * WALL_ELASTICITY
                elif ball.pos.y + ball.radius > self.play_area['bottom']:
                    ball.pos.y = self.play_area['bottom'] - ball.radius
                    ball.vel.y *= -1 * WALL_ELASTICITY

            # 球体碰撞
            for i, b1 in enumerate(self.balls):
                if not b1.is_active: continue
                for j in range(i + 1, len(self.balls)):
                    b2 = self.balls[j]
                    if not b2.is_active: continue
                    dist_vec = b1.pos.sub(b2.pos)
                    dist = dist_vec.length()
                    if dist < b1.radius + b2.radius:
                        overlap = (b1.radius + b2.radius - dist) / 2
                        correction = dist_vec.normalize().mult(overlap)
                        b1.pos = b1.pos.add(correction)
                        b2.pos = b2.pos.sub(correction)
                        normal = dist_vec.normalize()
                        rel_vel = b1.vel.sub(b2.vel)
                        vel_along_normal = rel_vel.dot(normal)
                        if vel_along_normal > 0: continue
                        j_val = -(1 + BALL_ELASTICITY) * vel_along_normal
                        j_val /= 2
                        impulse = normal.mult(j_val)
                        b1.vel = b1.vel.add(impulse)
                        b2.vel = b2.vel.sub(impulse)

            # 进袋
            for ball in self.balls:
                if not ball.is_active: continue
                for pocket in self.pockets:
                    dx = ball.pos.x - pocket[0]
                    dy = ball.pos.y - pocket[1]
                    if math.sqrt(dx*dx + dy*dy) < POCKET_RADIUS:
                        ball.is_active = False
                        ball.vel = Vector(0, 0)
                        if ball.is_cue_ball:
                            pygame.time.delay(500)
                            ball.is_active = True
                            ball.pos = Vector(200, SCREEN_HEIGHT//2)
                            ball.vel = Vector(0, 0)

        def draw(self):
            # 桌面
            pygame.draw.rect(self.screen, BORDER_COLOR, (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))
            pygame.draw.rect(self.screen, TABLE_COLOR, 
                            (self.border_size, self.border_size, 
                             SCREEN_WIDTH - 2*self.border_size, SCREEN_HEIGHT - 2*self.border_size))
            for p in self.pockets:
                pygame.draw.circle(self.screen, POCKET_COLOR, p, POCKET_RADIUS)
                pygame.draw.circle(self.screen, (50, 50, 50), p, POCKET_RADIUS - 5, 1)

            # 球
            for ball in self.balls:
                ball.draw(self.screen)

            # 拖拽线
            if self.dragging and self.cue_ball.is_active:
                m_pos = pygame.mouse.get_pos()
                cue_x, cue_y = int(self.cue_ball.pos.x), int(self.cue_ball.pos.y)
                pygame.draw.line(self.screen, WHITE, (cue_x, cue_y), m_pos, 2)

            # 状态文本
            if any(b.vel.length() > 0 for b in self.balls if b.is_active):
                txt = "Wait..."
            else:
                txt = "Drag white ball to shoot!"
            
            # 确保文本位置是整数
            self.screen.blit(self.font.render(txt, True, WHITE), (20, 10))

        def run(self):
            running = True
            while running:
                m_pos = pygame.mouse.get_pos()
                is_moving = any(b.vel.length() > 0 for b in self.balls if b.is_active)
                
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        running = False
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_ESCAPE:
                            running = False
                        if event.key == pygame.K_r:
                            self.reset_game()
                    elif event.type == pygame.MOUSEBUTTONDOWN and not is_moving:
                        if self.cue_ball.is_active:
                            dist = math.sqrt((m_pos[0]-self.cue_ball.pos.x)**2 + 
                                           (m_pos[1]-self.cue_ball.pos.y)**2)
                            if dist < 50:
                                self.dragging = True
                                self.drag_start = m_pos
                    elif event.type == pygame.MOUSEBUTTONUP:
                        if self.dragging:
                            self.dragging = False
                            dx = self.cue_ball.pos.x - m_pos[0]
                            dy = self.cue_ball.pos.y - m_pos[1]
                            power = min(math.sqrt(dx**2 + dy**2) * 0.15, 25)
                            angle = math.atan2(dy, dx)
                            self.cue_ball.vel.x = math.cos(angle) * power
                            self.cue_ball.vel.y = math.sin(angle) * power
                
                for ball in self.balls:
                    ball.update()
                self.check_collisions()
                self.draw()
                pygame.display.flip()
                self.clock.tick(FPS)
            
            pygame.quit()

    if __name__ == "__main__":
        Game().run()

except Exception as e:
    # 错误处理
    # 如果发生崩溃，捕捉错误并写入文件，防止闪退看不到原因
    with open("error_log.txt", "w") as f:
        f.write(traceback.format_exc())
    print("游戏发生错误，详情请查看 error_log.txt")