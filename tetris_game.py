#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
俄罗斯方块游戏 

控制说明:
← → : 左右移动
↓ : 快速下降
↑ : 旋转
空格 : 暂停/继续
ESC : 退出游戏
R : 重新开始
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import random
import time
from typing import List, Tuple, Optional

# 俄罗斯方块形状定义
TETROMINOES = {
    'I': [
        ['.....',
         '..#..',
         '..#..',
         '..#..',
         '..#..'],
        ['.....',
         '.....',
         '####.',
         '.....',
         '.....']
    ],
    'O': [
        ['.....',
         '.....',
         '.##..',
         '.##..',
         '.....']
    ],
    'T': [
        ['.....',
         '.....',
         '.#...',
         '###..',
         '.....'],
        ['.....',
         '.....',
         '.#...',
         '.##..',
         '.#...'],
        ['.....',
         '.....',
         '.....',
         '###..',
         '.#...'],
        ['.....',
         '.....',
         '.#...',
         '##...',
         '.#...']
    ],
    'S': [
        ['.....',
         '.....',
         '.##..',
         '##...',
         '.....'],
        ['.....',
         '.#...',
         '.##..',
         '..#..',
         '.....']
    ],
    'Z': [
        ['.....',
         '.....',
         '##...',
         '.##..',
         '.....'],
        ['.....',
         '..#..',
         '.##..',
         '.#...',
         '.....']
    ],
    'J': [
        ['.....',
         '.#...',
         '.#...',
         '##...',
         '.....'],
        ['.....',
         '.....',
         '#....',
         '###..',
         '.....'],
        ['.....',
         '.##..',
         '.#...',
         '.#...',
         '.....'],
        ['.....',
         '.....',
         '###..',
         '..#..',
         '.....']
    ],
    'L': [
        ['.....',
         '..#..',
         '..#..',
         '.##..',
         '.....'],
        ['.....',
         '.....',
         '###..',
         '#....',
         '.....'],
        ['.....',
         '##...',
         '.#...',
         '.#...',
         '.....'],
        ['.....',
         '.....',
         '..#..',
         '###..',
         '.....']
    ]
}

# 颜色映射
COLORS = {
    'I': '#00f0f0',  # 青色
    'O': '#f0f000',  # 黄色
    'T': '#a000f0',  # 紫色
    'S': '#00f000',  # 绿色
    'Z': '#f00000',  # 红色
    'J': '#0000f0',  # 蓝色
    'L': '#f0a000'   # 橙色
}

class Tetromino:
    def __init__(self, shape: str):
        self.shape = shape
        self.color = COLORS[shape]
        self.x = 3  # 起始位置 X
        self.y = 0  # 起始位置 Y
        self.rotation = 0
        self.blocks = self._get_blocks()
    
    def _get_blocks(self) -> List[Tuple[int, int]]:
        """获取当前方块的方块坐标"""
        blocks = []
        shape_def = TETROMINOES[self.shape][self.rotation]
        
        for row_idx, row in enumerate(shape_def):
            for col_idx, cell in enumerate(row):
                if cell == '#':
                    blocks.append((col_idx - 2, row_idx))
        
        return blocks
    
    def rotate(self) -> None:
        """旋转方块"""
        self.rotation = (self.rotation + 1) % len(TETROMINOES[self.shape])
        self.blocks = self._get_blocks()
    
    def get_rotated_blocks(self) -> List[Tuple[int, int]]:
        """获取旋转后的方块坐标（不改变当前状态）"""
        old_rotation = self.rotation
        self.rotate()
        rotated_blocks = self.blocks.copy()
        self.rotation = old_rotation
        self.blocks = self._get_blocks()
        return rotated_blocks

class TetrisGame:
    def __init__(self):
        # 游戏设置
        self.BOARD_WIDTH = 10
        self.BOARD_HEIGHT = 20
        self.BLOCK_SIZE = 30
        
        # 游戏状态
        self.board = [[None for _ in range(self.BOARD_WIDTH)] for _ in range(self.BOARD_HEIGHT)]
        self.current_piece: Optional[Tetromino] = None
        self.next_piece: Optional[Tetromino] = None
        self.score = 0
        self.lines_cleared = 0
        self.level = 1
        self.game_over = False
        self.paused = False
        
        # 时间控制
        self.last_fall_time = 0
        self.fall_speed = 500  # 毫秒
        
        # 创建主窗口
        self.root = ctk.CTk()
        self.root.title("俄罗斯方块")
        self.root.resizable(False, False)
        
        # 居中窗口
        self.center_window()
        
        # 创建界面
        self.create_widgets()
        
        # 生成第一个方块
        self.spawn_piece()
        
        # 绑定键盘事件
        self.bind_events()
        
        # 开始游戏循环
        self.game_loop()
    
    def center_window(self):
        """窗口居中"""
        self.root.update_idletasks()
        width = self.BOARD_WIDTH * self.BLOCK_SIZE + 400
        height = self.BOARD_HEIGHT * self.BLOCK_SIZE + 100
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def create_widgets(self):
        """创建游戏界面"""
        # 主框架
        main_frame = ctk.CTkFrame(self.root)
        main_frame.pack(fill=ctk.BOTH, expand=True, padx=10, pady=10)
        
        # 游戏面板
        self.canvas = tk.Canvas(
            main_frame, 
            bg='#2b2b2b', 
            width=self.BOARD_WIDTH * self.BLOCK_SIZE,
            height=self.BOARD_HEIGHT * self.BLOCK_SIZE,
            highlightthickness=1,
            highlightbackground='white'
        )
        self.canvas.pack(side=ctk.LEFT, padx=10, pady=10)
        
        # 右侧信息面板
        info_frame = ctk.CTkFrame(main_frame)
        info_frame.pack(side=ctk.RIGHT, fill=ctk.Y, padx=10, pady=10)
        
        # 分数显示
        ctk.CTkLabel(info_frame, text="分数", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=5)
        self.score_label = ctk.CTkLabel(info_frame, text="0", font=ctk.CTkFont(size=24))
        self.score_label.pack(pady=5)
        
        # 等级显示
        ctk.CTkLabel(info_frame, text="等级", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=5)
        self.level_label = ctk.CTkLabel(info_frame, text="1", font=ctk.CTkFont(size=24))
        self.level_label.pack(pady=5)
        
        # 消除行数
        ctk.CTkLabel(info_frame, text="消除行数", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=5)
        self.lines_label = ctk.CTkLabel(info_frame, text="0", font=ctk.CTkFont(size=24))
        self.lines_label.pack(pady=5)
        
        # 下一个方块
        ctk.CTkLabel(info_frame, text="下一个", font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)
        self.next_canvas = tk.Canvas(
            info_frame,
            bg='#2b2b2b',
            width=120,
            height=120,
            highlightthickness=1,
            highlightbackground='white'
        )
        self.next_canvas.pack(pady=5)
        
        # 控制按钮
        button_frame = ctk.CTkFrame(info_frame)
        button_frame.pack(fill=ctk.X, pady=20)
        
        self.pause_button = ctk.CTkButton(
            button_frame, 
            text="暂停/继续", 
            command=self.toggle_pause,
            width=100
        )
        self.pause_button.pack(pady=5)
        
        self.restart_button = ctk.CTkButton(
            button_frame, 
            text="重新开始", 
            command=self.restart_game,
            width=100
        )
        self.restart_button.pack(pady=5)
        
        # 控制说明
        control_frame = ctk.CTkFrame(info_frame)
        control_frame.pack(fill=ctk.X, pady=0)
        
        ctk.CTkLabel(control_frame, text="控制说明", font=ctk.CTkFont(size=14, weight="bold")).pack(pady=0)
        
        controls = [
            "← → : 左右移动",
            "↑ ↓ : 旋转/下降",
            "空格 : 暂停/继续",
            "ESC : 退出游戏",
            "R : 重新开始"
        ]
        
        for control in controls:
            ctk.CTkLabel(control_frame, text=control, font=ctk.CTkFont(size=10)).pack(pady=1)
    
    def bind_events(self):
        """绑定键盘事件"""
        self.root.focus_set()
        self.root.bind('<KeyPress>', self.on_key_press)
    
    def on_key_press(self, event):
        """处理键盘输入"""
        key = event.keysym
        
        # ESC键随时可以退出游戏
        if key == 'Escape':
            self.exit_game()
            return
        
        # 空格键和R键在暂停时也能使用
        if key == 'space':
            self.toggle_pause()
            return
        elif key == 'R' or key == 'r':
            self.restart_game()
            return
        
        # 游戏结束时不响应其他按键
        if self.game_over:
            return
        
        # 暂停时不响应游戏控制按键
        if self.paused:
            return
        
        # 处理游戏控制按键
        if key == 'Left':
            self.move_piece(-1, 0)
        elif key == 'Right':
            self.move_piece(1, 0)
        elif key == 'Down':
            self.move_piece(0, 1)
        elif key == 'Up':
            self.rotate_piece()
    
    def spawn_piece(self):
        """生成新方块"""
        if self.next_piece is None:
            # 第一个方块
            shapes = list(TETROMINOES.keys())
            shape = random.choice(shapes)
            self.current_piece = Tetromino(shape)
        else:
            # 使用预生成的方块
            self.current_piece = self.next_piece
        
        # 预生成下一个方块
        shapes = list(TETROMINOES.keys())
        shape = random.choice(shapes)
        self.next_piece = Tetromino(shape)
        
        # 检查游戏是否结束
        if not self.is_valid_position(self.current_piece, 0, 0):
            self.game_over = True
    
    def is_valid_position(self, piece: Tetromino, dx: int, dy: int, rotation: Optional[int] = None) -> bool:
        """检查方块位置是否有效"""
        blocks = piece.blocks if rotation is None else piece.get_rotated_blocks()
        
        for block_x, block_y in blocks:
            x = piece.x + dx + block_x
            y = piece.y + dy + block_y
            
            # 检查边界
            if x < 0 or x >= self.BOARD_WIDTH or y >= self.BOARD_HEIGHT:
                return False
            
            # 检查是否与已有方块冲突（排除超出顶部的方块）
            if y >= 0 and self.board[y][x] is not None:
                return False
        
        return True
    
    def move_piece(self, dx: int, dy: int) -> bool:
        """移动方块"""
        if self.is_valid_position(self.current_piece, dx, dy):
            self.current_piece.x += dx
            self.current_piece.y += dy
            return True
        return False
    
    def rotate_piece(self):
        """旋转方块"""
        new_rotation = (self.current_piece.rotation + 1) % len(TETROMINOES[self.current_piece.shape])
        if self.is_valid_position(self.current_piece, 0, 0, new_rotation):
            self.current_piece.rotate()
    
    def lock_piece(self):
        """锁定当前方块"""
        for block_x, block_y in self.current_piece.blocks:
            x = self.current_piece.x + block_x
            y = self.current_piece.y + block_y
            
            if y >= 0:
                self.board[y][x] = self.current_piece.color
        
        # 检查并清除完整的行
        self.clear_lines()
        
        # 生成新方块
        self.spawn_piece()
    
    def clear_lines(self):
        """清除完整的行"""
        lines_to_clear = []
        
        # 找到完整的行
        for y in range(self.BOARD_HEIGHT):
            if all(cell is not None for cell in self.board[y]):
                lines_to_clear.append(y)
        
        # 清除行
        for y in lines_to_clear:
            del self.board[y]
            self.board.insert(0, [None for _ in range(self.BOARD_WIDTH)])
        
        # 更新分数和等级
        if lines_to_clear:
            lines_count = len(lines_to_clear)
            self.lines_cleared += lines_count
            
            # 计分规则
            line_scores = {1: 40, 2: 100, 3: 300, 4: 1200}
            self.score += line_scores.get(lines_count, 0) * self.level
            
            # 等级提升
            new_level = self.lines_cleared // 10 + 1
            if new_level > self.level:
                self.level = new_level
                self.fall_speed = max(50, 500 - (self.level - 1) * 50)
            
            # 更新显示
            self.update_display()
    
    def update_display(self):
        """更新游戏显示"""
        # 清空画布
        self.canvas.delete("all")
        
        # 绘制游戏板
        for y in range(self.BOARD_HEIGHT):
            for x in range(self.BOARD_WIDTH):
                if self.board[y][x] is not None:
                    self.draw_block(x, y, self.board[y][x])
        
        # 绘制当前方块
        if self.current_piece:
            for block_x, block_y in self.current_piece.blocks:
                x = self.current_piece.x + block_x
                y = self.current_piece.y + block_y
                if 0 <= x < self.BOARD_WIDTH and y >= 0:
                    self.draw_block(x, y, self.current_piece.color)
        
        # 绘制网格
        self.draw_grid()
        
        # 绘制下一个方块
        self.draw_next_piece()
        
        # 更新分数显示
        self.score_label.configure(text=str(self.score))
        self.level_label.configure(text=str(self.level))
        self.lines_label.configure(text=str(self.lines_cleared))
        
        # 如果游戏暂停，绘制暂停覆盖层
        if self.paused:
            self.draw_pause_overlay()
        elif self.game_over:
            self.draw_game_over_overlay()
    
    def draw_pause_overlay(self):
        """绘制暂停覆盖层"""
        # 半透明覆盖层
        overlay = self.canvas.create_rectangle(
            0, 0, 
            self.BOARD_WIDTH * self.BLOCK_SIZE, 
            self.BOARD_HEIGHT * self.BLOCK_SIZE,
            fill='black', stipple='gray50'
        )
        
        # 暂停文字
        center_x = (self.BOARD_WIDTH * self.BLOCK_SIZE) // 2
        center_y = (self.BOARD_HEIGHT * self.BLOCK_SIZE) // 2
        
        self.canvas.create_text(
            center_x, center_y - 20,
            text="游戏暂停",
            fill='white',
            font=('Arial', 24, 'bold')
        )
        
        self.canvas.create_text(
            center_x, center_y + 20,
            text="按空格键继续",
            fill='white',
            font=('Arial', 14)
        )
    
    def draw_game_over_overlay(self):
        """绘制游戏结束覆盖层"""
        # 半透明覆盖层
        overlay = self.canvas.create_rectangle(
            0, 0, 
            self.BOARD_WIDTH * self.BLOCK_SIZE, 
            self.BOARD_HEIGHT * self.BLOCK_SIZE,
            fill='black', stipple='gray50'
        )
        
        # 游戏结束文字
        center_x = (self.BOARD_WIDTH * self.BLOCK_SIZE) // 2
        center_y = (self.BOARD_HEIGHT * self.BLOCK_SIZE) // 2
        
        self.canvas.create_text(
            center_x, center_y - 30,
            text="游戏结束",
            fill='red',
            font=('Arial', 24, 'bold')
        )
        
        self.canvas.create_text(
            center_x, center_y,
            text=f"最终分数: {self.score}",
            fill='white',
            font=('Arial', 16)
        )
        
        self.canvas.create_text(
            center_x, center_y + 30,
            text="按R键重新开始",
            fill='white',
            font=('Arial', 14)
        )
    
    def draw_block(self, x: int, y: int, color: str):
        """绘制单个方块"""
        x1 = x * self.BLOCK_SIZE
        y1 = y * self.BLOCK_SIZE
        x2 = x1 + self.BLOCK_SIZE - 1
        y2 = y1 + self.BLOCK_SIZE - 1
        
        self.canvas.create_rectangle(
            x1, y1, x2, y2,
            fill=color,
            outline='white',
            width=1
        )
    
    def draw_grid(self):
        """绘制网格"""
        # 垂直线
        for x in range(self.BOARD_WIDTH + 1):
            x_pos = x * self.BLOCK_SIZE
            self.canvas.create_line(
                x_pos, 0, x_pos, self.BOARD_HEIGHT * self.BLOCK_SIZE,
                fill='#555555', width=1
            )
        
        # 水平线
        for y in range(self.BOARD_HEIGHT + 1):
            y_pos = y * self.BLOCK_SIZE
            self.canvas.create_line(
                0, y_pos, self.BOARD_WIDTH * self.BLOCK_SIZE, y_pos,
                fill='#555555', width=1
            )
    
    def draw_next_piece(self):
        """绘制下一个方块"""
        self.next_canvas.delete("all")
        
        if self.next_piece:
            # 计算中心偏移
            min_x = min(block_x for block_x, _ in self.next_piece.blocks)
            max_x = max(block_x for block_x, _ in self.next_piece.blocks)
            center_x = (min_x + max_x) / 2 + 2
            
            for block_x, block_y in self.next_piece.blocks:
                x = (block_x - center_x) * 20 + 60
                y = block_y * 20 + 60
                
                x1 = x
                y1 = y
                x2 = x + 18
                y2 = y + 18
                
                self.next_canvas.create_rectangle(
                    x1, y1, x2, y2,
                    fill=self.next_piece.color,
                    outline='white',
                    width=1
                )
    
    def toggle_pause(self):
        """切换暂停状态"""
        if self.game_over:
            return
        
        self.paused = not self.paused
        self.pause_button.configure(text="继续" if self.paused else "暂停")
    
    def exit_game(self):
        """退出游戏"""
        result = messagebox.askyesno("退出游戏", "确定要退出游戏吗？")
        if result:
            self.root.quit()
            self.root.destroy()
    
    def restart_game(self):
        """重新开始游戏"""
        self.board = [[None for _ in range(self.BOARD_WIDTH)] for _ in range(self.BOARD_HEIGHT)]
        self.score = 0
        self.lines_cleared = 0
        self.level = 1
        self.game_over = False
        self.paused = False
        self.fall_speed = 500
        self.current_piece = None
        self.next_piece = None
        
        self.pause_button.configure(text="暂停")
        self.spawn_piece()
        self.update_display()
    
    def game_loop(self):
        """游戏主循环"""
        current_time = time.time() * 1000
        
        if not self.game_over and not self.paused:
            # 自动下降
            if current_time - self.last_fall_time > self.fall_speed:
                if not self.move_piece(0, 1):
                    self.lock_piece()
                self.last_fall_time = current_time
        
        # 更新显示
        self.update_display()
        
        # 继续循环
        self.root.after(50, self.game_loop)
    
    def run(self):
        """运行游戏"""
        self.root.mainloop()

if __name__ == "__main__":
    print("🎮 启动俄罗斯方块游戏...")
    print("=" * 40)
    print("游戏控制:")
    print("← → : 左右移动")
    print("↓ : 快速下降") 
    print("↑ : 旋转")
    print("空格 : 暂停/继续")
    print("ESC : 退出游戏")
    print("R : 重新开始")
    print("=" * 40)
    print("开始游戏！")
    
    # 设置主题
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    
    # 运行游戏
    game = TetrisGame()
    game.run()