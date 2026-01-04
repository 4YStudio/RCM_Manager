import sys
import os
import subprocess
from pathlib import Path
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QListWidget, QPushButton, QLineEdit, 
                             QLabel, QFormLayout, QMessageBox, QListWidgetItem,
                             QTabWidget, QCheckBox, QGroupBox, QGridLayout, 
                             QScrollArea, QSplitter, QFrame)
from PyQt6.QtGui import QColor, QIcon, QPalette
from PyQt6.QtCore import Qt, QSize

# 自定义 QSS 样式表 (KDE Breeze 风格优化)
STYLE_SHEET = """
QMainWindow { background-color: #232629; color: #eff0f1; }
QWidget { color: #eff0f1; font-family: 'Noto Sans', sans-serif; }

/* 搜索框 */
QLineEdit#SearchInput {
    background-color: #1b1e20;
    border: 1px solid #4d4d4d;
    border-radius: 6px;
    padding: 8px 12px;
    selection-background-color: #3daee9;
}
QLineEdit#SearchInput:focus { border: 1px solid #3daee9; }

/* 列表样式 */
QListWidget {
    background-color: #1b1e20;
    border: 1px solid #4d4d4d;
    border-radius: 4px;
    outline: none;
    padding: 5px;
}
QListWidget::item {
    padding: 10px;
    border-bottom: 1px solid #2d2f31;
    border-radius: 4px;
}
QListWidget::item:selected { background-color: #3daee9; color: white; }
QListWidget::item:hover { background-color: #31363b; }

/* 标签页 */
QTabWidget::pane { border: 1px solid #4d4d4d; top: -1px; background-color: #1b1e20; }
QTabBar::tab {
    background-color: #232629;
    padding: 10px 20px;
    border: 1px solid #4d4d4d;
    border-bottom: none;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
}
QTabBar::tab:selected { background-color: #1b1e20; border-bottom: 2px solid #3daee9; }

/* 按钮 */
QPushButton {
    background-color: #31363b;
    border: 1px solid #4d4d4d;
    border-radius: 4px;
    padding: 8px 15px;
}
QPushButton:hover { background-color: #454a4f; border: 1px solid #3daee9; }
QPushButton#SaveButton {
    background-color: #3daee9;
    color: white;
    font-weight: bold;
    font-size: 13px;
}
QPushButton#SaveButton:hover { background-color: #2980b9; }

/* 分组框 */
QGroupBox {
    border: 1px solid #4d4d4d;
    border-radius: 6px;
    margin-top: 15px;
    font-weight: bold;
    padding-top: 10px;
}
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }

/* 滚动条自适应 */
QScrollBar:vertical {
    border: none; background: #232629; width: 10px; margin: 0;
}
QScrollBar::handle:vertical { background: #4d4d4d; min-height: 20px; border-radius: 5px; }
"""

class KDEMenuManagerV6(QMainWindow):
    def __init__(self):
        super().__init__()
        self.user_dir = Path.home() / ".local/share/kio/servicemenus"
        self.sys_dir = Path("/usr/share/kio/servicemenus")
        self.user_dir.mkdir(parents=True, exist_ok=True)
        
        self.mime_presets = {
            "📁 文件夹": "inode/directory",
            "📄 所有文件": "all/all",
            "📝 纯文本": "text/plain",
            "🖼️ 图片": "image/*",
            "🎬 视频": "video/*",
            "📦 压缩包": "application/zip;application/x-7z-compressed;application/x-rar",
            "⚙️ 可执行文件": "application/x-executable",
            "🌐 HTML": "text/html"
        }
        self.mime_checkboxes = {}

        self.init_ui()
        self.refresh_all()

    def init_ui(self):
        self.setWindowTitle("KDE 6 右键菜单管家 Pro")
        self.resize(1150, 800)
        self.setStyleSheet(STYLE_SHEET)

        central_widget = QWidget()
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(15, 15, 15, 15)
        self.setCentralWidget(central_widget)

        # 1. 顶部栏 (搜索)
        top_bar = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchInput")
        self.search_input.setPlaceholderText("🔍 输入关键字搜索菜单 (支持拼音或中文)...")
        top_bar.addWidget(self.search_input)
        
        self.btn_reload = QPushButton()
        self.btn_reload.setIcon(QIcon.fromTheme("view-refresh"))
        self.btn_reload.clicked.connect(self.refresh_all)
        top_bar.addWidget(self.btn_reload)
        main_layout.addLayout(top_bar)

        # 2. 分割器
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # --- 左侧列表部分 ---
        left_panel = QWidget()
        left_vbox = QVBoxLayout(left_panel)
        left_vbox.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()
        self.list_user = QListWidget()
        self.list_sys = QListWidget()
        self.list_disabled = QListWidget()
        
        self.tabs.addTab(self.list_user, "用户")
        self.tabs.addTab(self.list_sys, "系统")
        self.tabs.addTab(self.list_disabled, "已禁用")
        self.tabs.currentChanged.connect(self.apply_filter)
        
        for l in [self.list_user, self.list_sys, self.list_disabled]:
            l.itemClicked.connect(self.on_item_clicked)
            
        left_vbox.addWidget(self.tabs)
        
        btn_layout_l = QHBoxLayout()
        self.btn_new = QPushButton("新建自定义")
        self.btn_new.setIcon(QIcon.fromTheme("list-add"))
        self.btn_new.clicked.connect(self.clear_inputs)
        
        self.btn_del = QPushButton("恢复默认")
        self.btn_del.setIcon(QIcon.fromTheme("edit-delete"))
        self.btn_del.clicked.connect(self.delete_menu)
        
        btn_layout_l.addWidget(self.btn_new)
        btn_layout_l.addWidget(self.btn_del)
        left_vbox.addLayout(btn_layout_l)
        
        # --- 右侧编辑部分 ---
        right_panel = QFrame()
        right_panel.setFrameShape(QFrame.Shape.StyledPanel)
        right_panel.setObjectName("EditorPanel")
        right_vbox = QVBoxLayout(right_panel)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll_content = QWidget()
        self.form_layout = QFormLayout(scroll_content)
        
        self.label_status = QLabel("新建自定义菜单项")
        self.label_status.setStyleSheet("color: #3daee9; font-size: 16px; font-weight: bold; margin-bottom: 10px;")
        self.form_layout.addRow(self.label_status)

        # 分组1：基本信息
        group_base = QGroupBox("📌 基本信息")
        base_layout = QFormLayout(group_base)
        self.input_filename = QLineEdit()
        self.input_name = QLineEdit()
        self.input_icon = QLineEdit()
        base_layout.addRow("文件标识:", self.input_filename)
        base_layout.addRow("显示名称:", self.input_name)
        base_layout.addRow("图标路径:", self.input_icon)
        self.form_layout.addRow(group_base)

        # 分组2：执行配置
        group_exec = QGroupBox("🚀 执行配置")
        exec_layout = QFormLayout(group_exec)
        self.input_exec = QLineEdit()
        self.input_exec.setPlaceholderText("例如: code, konsole, python3...")
        exec_layout.addRow("执行命令:", self.input_exec)
        self.form_layout.addRow(group_exec)

        # 分组3：适用范围 (MimeTypes)
        group_mime = QGroupBox("🎯 生效范围 (MimeType)")
        mime_vbox = QVBoxLayout(group_mime)
        grid = QGridLayout()
        r, c = 0, 0
        for name, val in self.mime_presets.items():
            cb = QCheckBox(name)
            self.mime_checkboxes[val] = cb
            grid.addWidget(cb, r, c)
            c += 1
            if c > 2: r += 1; c = 0
        mime_vbox.addLayout(grid)
        self.input_mime_custom = QLineEdit()
        self.input_mime_custom.setPlaceholderText("手动指定 (例如: application/pdf;)")
        mime_vbox.addWidget(QLabel("特殊/手动指定:"))
        mime_vbox.addWidget(self.input_mime_custom)
        self.form_layout.addRow(group_mime)

        self.check_disabled = QCheckBox("在菜单中隐藏此项 (NoDisplay)")
        self.form_layout.addRow(self.check_disabled)

        self.btn_save = QPushButton(" 💾 保存并应用更改")
        self.btn_save.setObjectName("SaveButton")
        self.btn_save.setFixedHeight(45)
        self.btn_save.clicked.connect(self.save_menu)
        
        scroll.setWidget(scroll_content)
        right_vbox.addWidget(scroll)
        right_vbox.addWidget(self.btn_save)

        self.splitter.addWidget(left_panel)
        self.splitter.addWidget(right_panel)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 2)
        main_layout.addWidget(self.splitter)
        
        self.search_input.textChanged.connect(self.apply_filter)

    # --- 逻辑部分 (继承自 v5.0 并优化) ---

    def refresh_all(self):
        self.all_data = {"user": [], "sys": [], "disabled": []}
        proc_sys = set()

        if self.user_dir.exists():
            for f in self.user_dir.glob("*.desktop"):
                content = f.read_text(errors='ignore')
                data = {"name": f.name, "path": f}
                if "NoDisplay=true" in content: self.all_data["disabled"].append(data)
                else: self.all_data["user"].append(data)
                proc_sys.add(f.name)

        if self.sys_dir.exists():
            for f in self.sys_dir.glob("*.desktop"):
                if f.name not in proc_sys:
                    self.all_data["sys"].append({"name": f.name, "path": f})

        self.apply_filter()

    def apply_filter(self):
        search = self.search_input.text().lower()
        idx = self.tabs.currentIndex()
        target = [self.list_user, self.list_sys, self.list_disabled][idx]
        key = ["user", "sys", "disabled"][idx]
        
        target.clear()
        colors = ["#27ae60", "#2980b9", "#7f8c8d"] # 绿, 蓝, 灰

        for item in self.all_data[key]:
            if search in item["name"].lower():
                li = QListWidgetItem(item["name"])
                # 绘制状态圆点图标
                li.setIcon(self.create_dot_icon(colors[idx]))
                target.addItem(li)

    def create_dot_icon(self, color_str):
        from PyQt6.QtGui import QPixmap, QPainter
        pix = QPixmap(16, 16)
        pix.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(color_str))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(4, 4, 8, 8)
        painter.end()
        return QIcon(pix)

    def on_item_clicked(self, item):
        fname = item.text()
        user_p = self.user_dir / fname
        sys_p = self.sys_dir / fname
        path = user_p if user_p.exists() else sys_p
        content = path.read_text(errors='ignore')
        
        self.input_filename.setText(fname.replace(".desktop", ""))
        self.input_filename.setEnabled(not user_p.exists() and not sys_p.exists())
        
        if user_p.exists() and sys_p.exists():
            self.label_status.setText("状态: 系统默认项 (已修改并存入本地)")
        elif user_p.exists():
            self.label_status.setText("状态: 用户自定义项")
        else:
            self.label_status.setText("状态: 系统原生项 (只读)")

        lines = content.splitlines()
        self.input_name.setText(self.get_val(lines, "Name[zh_CN]") or self.get_val(lines, "Name"))
        self.input_exec.setText(self.get_val(lines, "Exec").replace(" %u", "").replace(" %f", ""))
        self.input_icon.setText(self.get_val(lines, "Icon") or "system-run")
        self.check_disabled.setChecked("NoDisplay=true" in content)
        
        raw_mime = self.get_val(lines, "MimeType")
        for cb in self.mime_checkboxes.values(): cb.setChecked(False)
        self.input_mime_custom.clear()
        
        if raw_mime:
            ms = [m.strip() for m in raw_mime.split(";") if m.strip()]
            left = []
            for m in ms:
                if m in self.mime_checkboxes: self.mime_checkboxes[m].setChecked(True)
                else: left.append(m)
            self.input_mime_custom.setText(";".join(left))

    def get_val(self, lines, key):
        for l in lines:
            if l.startswith(f"{key}="): return l.split("=", 1)[1]
        return ""

    def clear_inputs(self):
        self.input_filename.setEnabled(True)
        self.input_filename.clear()
        self.input_name.clear()
        self.input_exec.clear()
        self.input_icon.setText("system-run")
        self.input_mime_custom.clear()
        for cb in self.mime_checkboxes.values(): cb.setChecked(False)
        self.check_disabled.setChecked(False)
        self.label_status.setText("状态: 正在创建新菜单")

    def save_menu(self):
        fn = self.input_filename.text().strip()
        if not fn: return
        if not fn.endswith(".desktop"): fn += ".desktop"
        
        sel_mime = [v for v, cb in self.mime_checkboxes.items() if cb.isChecked()]
        custom_m = self.input_mime_custom.text().strip()
        if custom_m: sel_mime.extend([m.strip() for m in custom_m.split(";") if m.strip()])
        mime_str = ";".join(sel_mime) + ";"
        
        content = [
            "[Desktop Entry]", "Type=Service", "ServiceTypes=KonqPopupMenu/Plugin",
            f"MimeType={mime_str}", "Actions=act1;", "X-KDE-Priority=TopLevel"
        ]
        if self.check_disabled.isChecked(): content.append("NoDisplay=true")
        content.append("\n[Desktop Action act1]")
        content.append(f"Name={self.input_name.text()}")
        content.append(f"Name[zh_CN]={self.input_name.text()}")
        content.append(f"Icon={self.input_icon.text()}")
        content.append(f"Exec={self.input_exec.text()} %u")
        
        try:
            (self.user_dir / fn).write_text("\n".join(content))
            os.chmod(self.user_dir / fn, 0o755)
            subprocess.run(["kbuildsycoca6"], capture_output=True)
            self.refresh_all()
            QMessageBox.information(self, "完成", "设置已保存，右键菜单已刷新。")
        except Exception as e:
            QMessageBox.critical(self, "错误", str(e))

    def delete_menu(self):
        idx = self.tabs.currentIndex()
        target = [self.list_user, self.list_sys, self.list_disabled][idx]
        it = target.currentItem()
        if not it: return
        fn = it.text()
        p = self.user_dir / fn
        if p.exists():
            if QMessageBox.question(self, "确认", f"确定删除本地覆盖文件 '{fn}' 吗？") == QMessageBox.StandardButton.Yes:
                p.unlink()
                subprocess.run(["kbuildsycoca6"], capture_output=True)
                self.refresh_all()
        else:
            QMessageBox.warning(self, "提示", "系统内置项无法直接删除，请使用‘禁用’功能。")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    # 强制开启高分屏支持
    window = KDEMenuManagerV6()
    window.show()
    sys.exit(app.exec())