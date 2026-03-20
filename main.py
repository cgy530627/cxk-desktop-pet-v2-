import os
import sys
import random
import json
import time
from PyQt5.QtGui import *
from PyQt5.QtCore import *
from PyQt5.QtWidgets import *
from PyQt5 import QtCore, QtGui, QtWidgets

# 配置文件
CONFIG = {
    "pet_size": (200, 200),
    "animation_speed": 60,  # 毫秒
    "move_interval": 3000,  # 毫秒
    "interaction_delay": 3000,  # 毫秒
    # ===== 关键修改部分 =====
    "dance_sequences": {
        "default": ["dance1", "dance2"],  # 只保留两种舞蹈动作
        "special": ["special1", "special2"]  # 只保留两种特殊动作
    }
}


class DesktopPet(QWidget):
    def __init__(self):
        super().__init__()
        self.is_follow_mouse = False
        self.is_auto_moving = True
        self.current_action = "idle"
        self.animation_sequence = []
        self.current_frame = 0
        self.move_direction = [1, 1]  # x, y方向
        self.move_speed = 30
        self.interaction_text = ""
        self.interaction_timer = QTimer()
        self.setup_ui()
        self.setup_timers()
        self.setup_tray()
        self.load_animations()

    def setup_ui(self):
        # 设置窗口属性
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAutoFillBackground(False)

        # 设置窗口大小
        self.resize(*CONFIG["pet_size"])

        # 创建动画标签
        self.label = QLabel(self)
        self.label.setAlignment(Qt.AlignCenter)
        self.label.setGeometry(0, 0, *CONFIG["pet_size"])

        # 创建交互文本标签
        self.text_label = QLabel(self)
        self.text_label.setAlignment(Qt.AlignCenter)
        self.text_label.setGeometry(10, 170, 200, 30)
        self.text_label.setStyleSheet("color: white; font-weight: bold; background-color: rgba(0, 0, 0, 0);")
        self.text_label.hide()

        # 将宠物放置在屏幕中央
        self.center_on_screen()

        self.show()

    def center_on_screen(self):
        # 获取屏幕尺寸
        screen_geo = QDesktopWidget().screenGeometry()
        # 计算中央位置
        x = (screen_geo.width() - CONFIG["pet_size"][0]) // 2
        y = (screen_geo.height() - CONFIG["pet_size"][1]) // 2
        # 移动到中央
        self.move(x, y)

    def setup_timers(self):
        # 动画定时器
        self.animation_timer = QTimer()
        self.animation_timer.timeout.connect(self.update_animation)
        self.animation_timer.start(CONFIG["animation_speed"])

        # 自动移动定时器
        self.move_timer = QTimer()
        self.move_timer.timeout.connect(self.auto_move)
        self.move_timer.start(CONFIG["move_interval"])

        # 交互文本定时器
        self.interaction_timer.timeout.connect(self.hide_interaction_text)

    def setup_tray(self):
        # 创建系统托盘图标
        tray_icon = QSystemTrayIcon(self)
        tray_icon.setIcon(QIcon("resources/icon.png"))

        # 创建托盘菜单
        tray_menu = QMenu()

        # ===== 动作选择菜单 =====
        # 舞蹈动作选择
        dance1_action = QAction("捂裆派", self)
        dance1_action.triggered.connect(lambda: self.set_animation("dance1"))
        tray_menu.addAction(dance1_action)

        dance2_action = QAction("华山劈", self)
        dance2_action.triggered.connect(lambda: self.set_animation("dance2"))
        tray_menu.addAction(dance2_action)

        tray_menu.addSeparator()

        # 特殊动作选择
        special1_action = QAction("铁山靠", self)
        special1_action.triggered.connect(lambda: self.set_animation("special1"))
        tray_menu.addAction(special1_action)

        special2_action = QAction("气波功", self)
        special2_action.triggered.connect(lambda: self.set_animation("special2"))
        tray_menu.addAction(special2_action)

        tray_menu.addSeparator()

        # 原有菜单选项
        dance_action = QAction("全屏移动", self)
        dance_action.triggered.connect(self.start_dancing)
        tray_menu.addAction(dance_action)

        stop_action = QAction("停止移动", self)
        stop_action.triggered.connect(self.stop_moving)
        tray_menu.addAction(stop_action)

        quit_action = QAction("退出", self)
        quit_action.triggered.connect(self.quit)
        tray_menu.addAction(quit_action)

        tray_icon.setContextMenu(tray_menu)
        tray_icon.show()

    def load_animations(self):
        # 加载动画资源
        self.animations = {
            "idle": [self.load_image(f"idle/{i}.png") for i in range(1, 26)],
            "dance1": [self.load_image(f"dance1/{i}.png") for i in range(1, 18)],
            "dance2": [self.load_image(f"dance2/{i}.png") for i in range(1, 19)],
            "special1": [self.load_image(f"special1/{i}.png") for i in range(1, 48)],
            "special2": [self.load_image(f"special2/{i}.png") for i in range(1, 26)],
        }

        # 设置初始动画
        self.set_animation("idle")

    def load_image(self, path):
        # 加载图像并处理
        image_path = os.path.join("resources", path)
        if not os.path.exists(image_path):
            # 创建占位图像
            img = QImage(200, 200, QImage.Format_ARGB32)
            img.fill(Qt.transparent)
            return QPixmap.fromImage(img)

        pixmap = QPixmap(image_path)
        return pixmap.scaled(CONFIG["pet_size"][0], CONFIG["pet_size"][1],
                             Qt.KeepAspectRatio, Qt.SmoothTransformation)

    def set_animation(self, action):
        if action in self.animations and self.current_action != action:
            self.current_action = action
            self.animation_sequence = self.animations[action]
            self.current_frame = 0
            self.update_animation()

    def update_animation(self):
        if not self.animation_sequence:
            return

        self.label.setPixmap(self.animation_sequence[self.current_frame])
        self.current_frame = (self.current_frame + 1) % len(self.animation_sequence)

    def auto_move(self):
        if not self.is_auto_moving or self.is_follow_mouse:
            return

        # 有80%的几率改变动作
        if random.random() < 0.8:
            if random.random() < 0.5:  # 50%几率普通舞蹈
                dance_type = random.choice(CONFIG["dance_sequences"]["default"])
                self.set_animation(dance_type)
            else:  # 50%几率特殊动作
                special_type = random.choice(CONFIG["dance_sequences"]["special"])
                self.set_animation(special_type)

        # 移动逻辑
        current_pos = self.pos()
        screen_geo = QDesktopWidget().screenGeometry()

        # 边界检测
        if current_pos.x() <= 0 or current_pos.x() >= screen_geo.width() - CONFIG["pet_size"][0]:
            self.move_direction[0] *= -1
        if current_pos.y() <= 0 or current_pos.y() >= screen_geo.height() - CONFIG["pet_size"][1]:
            self.move_direction[1] *= -1

        # 执行移动
        new_x = current_pos.x() + self.move_speed * self.move_direction[0]
        new_y = current_pos.y() + self.move_speed * self.move_direction[1]
        self.move(new_x, new_y)

    def show_interaction_text(self, text):
        self.interaction_text = text
        self.text_label.setText(text)
        self.text_label.show()
        self.interaction_timer.start(CONFIG["interaction_delay"])

    def hide_interaction_text(self):
        self.text_label.hide()
        self.interaction_timer.stop()

    def start_dancing(self):
        self.set_animation(random.choice(CONFIG["dance_sequences"]["default"]))
        self.is_auto_moving = True
        self.show_interaction_text("Crush on you! Baby")

    def stop_moving(self):
        self.is_auto_moving = False
        self.set_animation("idle")
        self.show_interaction_text("休息一下...")

    def quit(self):
        self.hide()
        QApplication.quit()

    # 鼠标事件处理
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_follow_mouse = True
            self.mouse_drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()
            self.setCursor(Qt.ClosedHandCursor)
            self.set_animation("special1")
            self.show_interaction_text("你干嘛，哎哟!")

    def mouseMoveEvent(self, event):
        if Qt.LeftButton and self.is_follow_mouse:
            self.move(event.globalPos() - self.mouse_drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self.is_follow_mouse = False
        self.setCursor(Qt.ArrowCursor)
        self.set_animation("idle")

    def contextMenuEvent(self, event):
        # 右键菜单
        menu = QMenu(self)

        # ===== 新增：动作选择菜单 =====
        # 舞蹈动作选择
        dance1_action = menu.addAction("捂裆派")
        dance1_action.triggered.connect(lambda: self.set_animation("dance1"))

        dance2_action = menu.addAction("华山劈")
        dance2_action.triggered.connect(lambda: self.set_animation("dance2"))

        menu.addSeparator()

        # 特殊动作选择
        special1_action = menu.addAction("铁山靠")
        special1_action.triggered.connect(lambda: self.set_animation("special1"))

        special2_action = menu.addAction("气波功")
        special2_action.triggered.connect(lambda: self.set_animation("special2"))

        menu.addSeparator()

        # 原有菜单选项
        dance_action = menu.addAction("全屏移动")
        dance_action.triggered.connect(self.start_dancing)

        stop_action = menu.addAction("停止移动")
        stop_action.triggered.connect(self.stop_moving)

        menu.addSeparator()

        quit_action = menu.addAction("退出")
        quit_action.triggered.connect(self.quit)

        menu.exec_(event.globalPos())


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    pet = DesktopPet()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()