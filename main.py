#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 使用Claude ChatGPT DeepSeek
# 25371225刘冠东人工智能导论AI+X作业

import sys
import os
import shutil
import threading
import datetime
import time
import subprocess
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidget, QListWidgetItem, QLabel, QFrame, QSplitter,
    QFileDialog, QTextEdit, QGroupBox, QGridLayout, QPushButton,
    QCheckBox, QLineEdit, QRadioButton, QComboBox, QSpacerItem,
    QSizePolicy, QScrollArea, QDialog, QVBoxLayout as QVBoxLayoutDialog
)
from PySide6.QtCore import Qt, QSize, QTimer, QPoint
from PySide6.QtGui import QFont, QColor

# 公共样式常量，方便复用
_LINE_EDIT_STYLE = "QLineEdit { padding: 5px; border: 1px solid #999999; border-radius: 3px; background-color: #ffffff; color: #000000; }"
_COMBO_STYLE = """
    QComboBox {
        padding: 4px;
        border: 1px solid #999999;
        border-radius: 3px;
        background-color: #ffffff;
        color: #000000;
    }
    QComboBox QAbstractItemView {
        background-color: #ffffff;
        color: #000000;
        selection-background-color: #e3f2fd;
        selection-color: #000000;
        border: 1px solid #999999;
    }
"""
_BTN_BLUE = "QPushButton { padding: 6px 12px; background-color: #0078d4; color: #efefef; border: none; border-radius: 3px; } QPushButton:hover { background-color: #ffffff; } QPushButton:pressed { background-color: #005a9e; } QPushButton:disabled { background-color: #cccccc; color: #666666; }"
_BTN_RED  = "QPushButton { padding: 6px 12px; background-color: #dc3545; color: #ffffff; border: none; border-radius: 3px; } QPushButton:hover { background-color: #c82333; } QPushButton:pressed { background-color: #bd2130; } QPushButton:disabled { background-color: #cccccc; color: #666666; }"
_GROUP_STYLE = "QGroupBox { font-weight: bold; margin-top: 10px; color: #000000; } QLabel { color: #000000; }"
_OUTPUT_STYLE = "QTextEdit { background-color: #ffffff; color: #000000; border: 2px solid #999999; border-radius: 5px; font-family: Consolas; font-size: 10pt; } QScrollBar:vertical { background-color: #f0f0f0; width: 12px; } QScrollBar::handle:vertical { background-color: #c0c0c0; border-radius: 6px; }"


def _make_output_box():
    t = QTextEdit()
    t.setReadOnly(True)
    t.setFont(QFont("Consolas", 10))
    t.setStyleSheet(_OUTPUT_STYLE)
    return t


# ============================================================
#  InfoButton (位于菜单栏左下角的小按钮)
# ============================================================
class InfoButton(QPushButton):
    def __init__(self, parent=None):
        super().__init__("i", parent)
        self.setFixedSize(28, 28)
        self.setCursor(Qt.PointingHandCursor)
        self.setStyleSheet("""
            QPushButton {
                background-color: #1976d2;
                color: white;
                border-radius: 14px;
                font-weight: bold;
                font-size: 14px;
                font-family: 'Segoe UI';
            }
            QPushButton:hover {
                background-color: #0b5ca3;
            }
            QPushButton:pressed {
                background-color: #09487e;
            }
        """)
        self.clicked.connect(self.show_info_dialog)

    def show_info_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("关于")
        dialog.setFixedSize(350, 200)
        dialog.setWindowFlags(Qt.Dialog | Qt.WindowCloseButtonHint)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #f5f5f5;
            }
            QLabel {
                color: #000000;
                font-size: 12px;
            }
        """)

        layout = QVBoxLayoutDialog(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        text = (
            "借助 Claude ChatGPT DeepSeek 开发\n"
            "人工智能导论作业\n"
            "v1.0.0\n"
            "#!/usr/bin/env python3"
        )
        label = QLabel(text)
        label.setAlignment(Qt.AlignCenter)
        label.setWordWrap(True)
        layout.addWidget(label)

        close_btn = QPushButton("关闭")
        close_btn.setFixedWidth(80)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #0078d4;
                color: white;
                padding: 6px 12px;
                border-radius: 3px;
                border: none;
            }
            QPushButton:hover {
                background-color: #005a9e;
            }
        """)
        close_btn.clicked.connect(dialog.accept)
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_layout.addWidget(close_btn)
        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        dialog.exec()


# ============================================================
#  BackupWidget
# ============================================================
class BackupWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.after_id = None
        self.stop_flag = False
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignTop)

        # ---------- 路径 ----------
        group_path = QGroupBox("")
        group_path.setStyleSheet(_GROUP_STYLE)
        gl = QGridLayout(group_path)

        lbl_src = QLabel("目标路径（源）："); lbl_src.setStyleSheet("color:#000000;")
        gl.addWidget(lbl_src, 0, 0)
        self.src_edit = QLineEdit(); self.src_edit.setStyleSheet(_LINE_EDIT_STYLE)
        gl.addWidget(self.src_edit, 0, 1)
        btn_src = QPushButton("浏览"); btn_src.setStyleSheet(_BTN_BLUE)
        btn_src.clicked.connect(lambda: self.choose_folder(self.src_edit))
        gl.addWidget(btn_src, 0, 2)

        lbl_dst = QLabel("备份路径（目标）："); lbl_dst.setStyleSheet("color:#000000;")
        gl.addWidget(lbl_dst, 1, 0)
        self.dst_edit = QLineEdit(); self.dst_edit.setStyleSheet(_LINE_EDIT_STYLE)
        gl.addWidget(self.dst_edit, 1, 1)
        btn_dst = QPushButton("浏览"); btn_dst.setStyleSheet(_BTN_BLUE)
        btn_dst.clicked.connect(lambda: self.choose_folder(self.dst_edit))
        gl.addWidget(btn_dst, 1, 2)

        layout.addWidget(group_path)

        # ---------- 备份规则 ----------
        group_rule = QGroupBox("规则")
        group_rule.setStyleSheet(_GROUP_STYLE)
        rule_layout = QGridLayout(group_rule)

        self.suffix_cb = QCheckBox("指定后缀文件")
        self.suffix_cb.setStyleSheet("color:#000000;")
        self.suffix_cb.stateChanged.connect(lambda: self.suffix_edit.setEnabled(self.suffix_cb.isChecked()))
        rule_layout.addWidget(self.suffix_cb, 0, 0)
        self.suffix_edit = QLineEdit(".doc,.docx,.pptx,.jpg,.png")
        self.suffix_edit.setEnabled(False); self.suffix_edit.setStyleSheet(_LINE_EDIT_STYLE)
        rule_layout.addWidget(self.suffix_edit, 0, 1)
        rule_layout.addWidget(QLabel("示例：.doc,.docx,.jpg"), 0, 2)

        self.date_cb = QCheckBox("指定日期范围")
        self.date_cb.setStyleSheet("color:#000000;")
        self.date_cb.stateChanged.connect(self.toggle_date_range)
        rule_layout.addWidget(self.date_cb, 1, 0)
        drw = QWidget(); drl = QHBoxLayout(drw); drl.setContentsMargins(0,0,0,0)
        self.date_start_edit = QLineEdit("2024-01-01"); self.date_start_edit.setEnabled(False); self.date_start_edit.setStyleSheet(_LINE_EDIT_STYLE)
        self.date_end_edit   = QLineEdit("2025-12-31"); self.date_end_edit.setEnabled(False);   self.date_end_edit.setStyleSheet(_LINE_EDIT_STYLE)
        drl.addWidget(QLabel("从：")); drl.addWidget(self.date_start_edit)
        drl.addWidget(QLabel("至：")); drl.addWidget(self.date_end_edit)
        rule_layout.addWidget(drw, 1, 1)
        rule_layout.addWidget(QLabel("格式：YYYY-MM-DD"), 1, 2)

        self.size_cb = QCheckBox("指定大小范围")
        self.size_cb.setStyleSheet("color:#000000;")
        self.size_cb.stateChanged.connect(self.toggle_size_range)
        rule_layout.addWidget(self.size_cb, 2, 0)
        srw = QWidget(); srl = QHBoxLayout(srw); srl.setContentsMargins(0,0,0,0)
        self.size_min_edit = QLineEdit("20");  self.size_min_edit.setEnabled(False); self.size_min_edit.setStyleSheet(_LINE_EDIT_STYLE)
        self.size_max_edit = QLineEdit("100"); self.size_max_edit.setEnabled(False); self.size_max_edit.setStyleSheet(_LINE_EDIT_STYLE)
        self.size_unit_combo = QComboBox(); self.size_unit_combo.addItems(["KB","MB","GB"])
        self.size_unit_combo.setEnabled(False); self.size_unit_combo.setStyleSheet(_COMBO_STYLE)
        srl.addWidget(QLabel("最小：")); srl.addWidget(self.size_min_edit)
        srl.addWidget(QLabel("最大：")); srl.addWidget(self.size_max_edit)
        srl.addWidget(self.size_unit_combo)
        rule_layout.addWidget(srw, 2, 1)

        layout.addWidget(group_rule)

        # ---------- 定时设置 ----------
        group_timer = QGroupBox("定时设置")
        group_timer.setStyleSheet(_GROUP_STYLE)
        timer_layout = QVBoxLayout(group_timer)
        self.once_radio = QRadioButton("仅一次")
        self.once_radio.setChecked(True); self.once_radio.setStyleSheet("color:#000000;")
        timer_layout.addWidget(self.once_radio)
        pl = QHBoxLayout()
        self.periodic_radio = QRadioButton("定时"); self.periodic_radio.setStyleSheet("color:#000000;")
        self.period_combo = QComboBox(); self.period_combo.addItems(["10min","30min","1hour","1day","1week","1month"])
        self.period_combo.setStyleSheet(_COMBO_STYLE)
        pl.addWidget(self.periodic_radio); pl.addWidget(self.period_combo)
        timer_layout.addLayout(pl)
        layout.addWidget(group_timer)

        # ---------- 按钮 ----------
        bl = QHBoxLayout()
        self.start_btn = QPushButton("启动任务"); self.start_btn.setStyleSheet(_BTN_BLUE)
        self.stop_btn  = QPushButton("停止任务"); self.stop_btn.setEnabled(False); self.stop_btn.setStyleSheet(_BTN_RED)
        self.start_btn.clicked.connect(self.start_backup)
        self.stop_btn.clicked.connect(self.stop_backup)
        bl.addWidget(self.start_btn); bl.addWidget(self.stop_btn)
        layout.addLayout(bl)

        # ---------- 输出 ----------
        og = QGroupBox("命令输出栏"); og.setStyleSheet(_GROUP_STYLE)
        ol = QVBoxLayout(og)
        self.output_text = _make_output_box()
        ol.addWidget(self.output_text)
        layout.addWidget(og)

    def choose_folder(self, le):
        f = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if f: le.setText(f)

    def toggle_date_range(self):
        e = self.date_cb.isChecked()
        self.date_start_edit.setEnabled(e); self.date_end_edit.setEnabled(e)

    def toggle_size_range(self):
        e = self.size_cb.isChecked()
        self.size_min_edit.setEnabled(e); self.size_max_edit.setEnabled(e); self.size_unit_combo.setEnabled(e)

    def log(self, msg):
        self.output_text.append(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {msg}")

    def build_filter(self):
        use_suffix = self.suffix_cb.isChecked()
        use_date   = self.date_cb.isChecked()
        use_size   = self.size_cb.isChecked()
        suffixes = []
        if use_suffix:
            for p in self.suffix_edit.text().split(','):
                p = p.strip().lower()
                if p and not p.startswith('.'): p = '.' + p
                if p: suffixes.append(p)
        date_start = date_end = None
        if use_date:
            try:
                date_start = datetime.datetime.strptime(self.date_start_edit.text().strip(), "%Y-%m-%d").timestamp()
                date_end   = datetime.datetime.strptime(self.date_end_edit.text().strip(),   "%Y-%m-%d").timestamp() + 86400
            except ValueError:
                self.log("日期格式错误，忽略日期规则"); use_date = False
        size_min_b = size_max_b = None
        if use_size:
            try:
                m = {"KB":1024,"MB":1024**2,"GB":1024**3}[self.size_unit_combo.currentText()]
                size_min_b = float(self.size_min_edit.text()) * m
                size_max_b = float(self.size_max_edit.text()) * m
            except ValueError:
                self.log("大小数值错误，忽略大小规则"); use_size = False
        def f(fp):
            if use_suffix and suffixes and os.path.splitext(fp)[1].lower() not in suffixes: return False
            if use_date and date_start and date_end:
                mt = os.path.getmtime(fp)
                if mt < date_start or mt > date_end: return False
            if use_size and size_min_b is not None:
                fs = os.path.getsize(fp)
                if fs < size_min_b or fs > size_max_b: return False
            return True
        return f

    def perform_copy(self, src, dst, ff):
        if not os.path.isdir(src): self.log(f"源文件夹不存在：{src}"); return 0
        os.makedirs(dst, exist_ok=True)
        n = 0
        for rd, dirs, files in os.walk(src):
            for d in dirs: os.makedirs(os.path.join(dst, os.path.relpath(os.path.join(rd,d), src)), exist_ok=True)
            for file in files:
                sp = os.path.join(rd, file); rp = os.path.relpath(sp, src); dp = os.path.join(dst, rp)
                try:
                    if ff(sp):
                        os.makedirs(os.path.dirname(dp), exist_ok=True)
                        self.log(f">>> copy \"{sp}\" -> \"{dp}\"")
                        shutil.copy2(sp, dp); self.log(f"    成功复制：{rp}"); n += 1
                except Exception as e: self.log(f"复制失败 {sp}: {e}")
        return n

    def backup_job(self, src, dst, ff, auto):
        def task():
            self.log("【定时备份】开始..." if auto else "【立即复制】开始...")
            t0 = time.time(); n = self.perform_copy(src, dst, ff)
            self.log(f"完成，共复制 {n} 个文件，耗时 {time.time()-t0:.2f} 秒")
        threading.Thread(target=task, daemon=True).start()

    def start_backup(self):
        src = self.src_edit.text().strip(); dst = self.dst_edit.text().strip()
        if not src or not dst: self.log("错误：请填写路径"); return
        if not os.path.isdir(src): self.log(f"错误：源文件夹不存在：{src}"); return
        ff = self.build_filter()
        if self.once_radio.isChecked():
            self.backup_job(src, dst, ff, True)
            self.start_btn.setEnabled(False); self.stop_btn.setEnabled(True)
        else:
            pk = self.period_combo.currentText()
            im = {"10min":600000,"30min":1800000,"1hour":3600000,"1day":86400000,"1week":604800000,"1month":2592000000}.get(pk,600000)
            self.log(f"【定时备份】间隔 {pk}"); self.backup_job(src, dst, ff, True)
            self.stop_flag = False; self._sched(src, dst, ff, im)
            self.start_btn.setEnabled(False); self.stop_btn.setEnabled(True)

    def _sched(self, src, dst, ff, im):
        if self.stop_flag: return
        self.after_id = QTimer.singleShot(im, lambda: self._do(src, dst, ff, im))

    def _do(self, src, dst, ff, im):
        if self.stop_flag: return
        self.backup_job(src, dst, ff, True); self._sched(src, dst, ff, im)

    def stop_backup(self):
        self.stop_flag = True; self.after_id = None
        self.start_btn.setEnabled(True); self.stop_btn.setEnabled(False)
        self.log("【自动备份】已停止")


# ============================================================
#  DeleteWidget
# ============================================================
class DeleteWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignTop)

        group_path = QGroupBox(""); group_path.setStyleSheet(_GROUP_STYLE)
        gl = QGridLayout(group_path)
        lbl = QLabel("目标路径："); lbl.setStyleSheet("color:#000000;"); gl.addWidget(lbl, 0, 0)
        self.src_edit = QLineEdit(); self.src_edit.setStyleSheet(_LINE_EDIT_STYLE); gl.addWidget(self.src_edit, 0, 1)
        btn = QPushButton("浏览"); btn.setStyleSheet(_BTN_BLUE)
        btn.clicked.connect(lambda: self.choose_folder(self.src_edit)); gl.addWidget(btn, 0, 2)
        layout.addWidget(group_path)

        group_rule = QGroupBox("删除规则"); group_rule.setStyleSheet(_GROUP_STYLE)
        rule_layout = QGridLayout(group_rule)

        self.suffix_cb = QCheckBox("指定后缀文件"); self.suffix_cb.setStyleSheet("color:#000000;")
        self.suffix_cb.stateChanged.connect(lambda: self.suffix_edit.setEnabled(self.suffix_cb.isChecked()))
        rule_layout.addWidget(self.suffix_cb, 0, 0)
        self.suffix_edit = QLineEdit(".doc,.docx,.pptx,.jpg,.png"); self.suffix_edit.setEnabled(False); self.suffix_edit.setStyleSheet(_LINE_EDIT_STYLE)
        rule_layout.addWidget(self.suffix_edit, 0, 1)
        rule_layout.addWidget(QLabel("示例：.doc,.docx,.jpg"), 0, 2)

        self.date_cb = QCheckBox("指定日期范围"); self.date_cb.setStyleSheet("color:#000000;")
        self.date_cb.stateChanged.connect(self.toggle_date_range)
        rule_layout.addWidget(self.date_cb, 1, 0)
        drw = QWidget(); drl = QHBoxLayout(drw); drl.setContentsMargins(0,0,0,0)
        self.date_start_edit = QLineEdit("2024-01-01"); self.date_start_edit.setEnabled(False); self.date_start_edit.setStyleSheet(_LINE_EDIT_STYLE)
        self.date_end_edit   = QLineEdit("2025-12-31"); self.date_end_edit.setEnabled(False);   self.date_end_edit.setStyleSheet(_LINE_EDIT_STYLE)
        drl.addWidget(QLabel("从：")); drl.addWidget(self.date_start_edit)
        drl.addWidget(QLabel("至：")); drl.addWidget(self.date_end_edit)
        rule_layout.addWidget(drw, 1, 1); rule_layout.addWidget(QLabel("格式：YYYY-MM-DD"), 1, 2)

        self.size_cb = QCheckBox("指定大小范围"); self.size_cb.setStyleSheet("color:#000000;")
        self.size_cb.stateChanged.connect(self.toggle_size_range)
        rule_layout.addWidget(self.size_cb, 2, 0)
        srw = QWidget(); srl = QHBoxLayout(srw); srl.setContentsMargins(0,0,0,0)
        self.size_min_edit = QLineEdit("20");  self.size_min_edit.setEnabled(False); self.size_min_edit.setStyleSheet(_LINE_EDIT_STYLE)
        self.size_max_edit = QLineEdit("100"); self.size_max_edit.setEnabled(False); self.size_max_edit.setStyleSheet(_LINE_EDIT_STYLE)
        self.size_unit_combo = QComboBox(); self.size_unit_combo.addItems(["KB","MB","GB"])
        self.size_unit_combo.setEnabled(False); self.size_unit_combo.setStyleSheet(_COMBO_STYLE)
        srl.addWidget(QLabel("最小：")); srl.addWidget(self.size_min_edit)
        srl.addWidget(QLabel("最大：")); srl.addWidget(self.size_max_edit); srl.addWidget(self.size_unit_combo)
        rule_layout.addWidget(srw, 2, 1)
        layout.addWidget(group_rule)

        bl = QHBoxLayout()
        self.start_btn = QPushButton("启动任务"); self.start_btn.setStyleSheet(_BTN_BLUE)
        self.start_btn.clicked.connect(self.start_delete); bl.addWidget(self.start_btn)
        layout.addLayout(bl)

        og = QGroupBox("命令输出栏"); og.setStyleSheet(_GROUP_STYLE)
        ol = QVBoxLayout(og); self.output_text = _make_output_box(); ol.addWidget(self.output_text)
        layout.addWidget(og)

    def choose_folder(self, le):
        f = QFileDialog.getExistingDirectory(self, "选择文件夹")
        if f: le.setText(f)

    def toggle_date_range(self):
        e = self.date_cb.isChecked()
        self.date_start_edit.setEnabled(e); self.date_end_edit.setEnabled(e)

    def toggle_size_range(self):
        e = self.size_cb.isChecked()
        self.size_min_edit.setEnabled(e); self.size_max_edit.setEnabled(e); self.size_unit_combo.setEnabled(e)

    def log(self, msg):
        self.output_text.append(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {msg}")

    def build_filter(self):
        use_suffix = self.suffix_cb.isChecked()
        use_date   = self.date_cb.isChecked()
        use_size   = self.size_cb.isChecked()
        suffixes = []
        if use_suffix:
            for p in self.suffix_edit.text().split(','):
                p = p.strip().lower()
                if p and not p.startswith('.'): p = '.' + p
                if p: suffixes.append(p)
        date_start = date_end = None
        if use_date:
            try:
                date_start = datetime.datetime.strptime(self.date_start_edit.text().strip(), "%Y-%m-%d").timestamp()
                date_end   = datetime.datetime.strptime(self.date_end_edit.text().strip(),   "%Y-%m-%d").timestamp() + 86400
            except ValueError:
                self.log("日期格式错误，忽略日期规则"); use_date = False
        size_min_b = size_max_b = None
        if use_size:
            try:
                m = {"KB":1024,"MB":1024**2,"GB":1024**3}[self.size_unit_combo.currentText()]
                size_min_b = float(self.size_min_edit.text()) * m
                size_max_b = float(self.size_max_edit.text()) * m
            except ValueError:
                self.log("大小数值错误，忽略大小规则"); use_size = False
        def f(fp):
            if use_suffix and suffixes and os.path.splitext(fp)[1].lower() not in suffixes: return False
            if use_date and date_start and date_end:
                mt = os.path.getmtime(fp)
                if mt < date_start or mt > date_end: return False
            if use_size and size_min_b is not None:
                fs = os.path.getsize(fp)
                if fs < size_min_b or fs > size_max_b: return False
            return True
        return f

    def perform_delete(self, src, ff):
        if not os.path.isdir(src): self.log(f"文件夹不存在：{src}"); return 0
        n = 0
        for rd, _, files in os.walk(src):
            for file in files:
                fp = os.path.join(rd, file)
                try:
                    if ff(fp):
                        rp = os.path.relpath(fp, src)
                        self.log(f">>> delete \"{fp}\""); os.remove(fp)
                        self.log(f"    成功删除：{rp}"); n += 1
                except Exception as e: self.log(f"删除失败 {fp}: {e}")
        return n

    def start_delete(self):
        src = self.src_edit.text().strip()
        if not src: self.log("错误：请填写路径"); return
        if not os.path.isdir(src): self.log(f"错误：文件夹不存在：{src}"); return
        ff = self.build_filter(); self.start_btn.setEnabled(False)
        def task():
            self.log("【删除指令】开始..."); t0 = time.time()
            n = self.perform_delete(src, ff)
            self.log(f"完成，共删除 {n} 个文件，耗时 {time.time()-t0:.2f} 秒")
            self.start_btn.setEnabled(True)
        threading.Thread(target=task, daemon=True).start()


# ============================================================
#  SystemWidget  (系统指令界面)
# ============================================================
class SystemWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setAlignment(Qt.AlignTop)

        # ---------- 定时关机 ----------
        group_sd = QGroupBox("定时关机")
        group_sd.setStyleSheet(_GROUP_STYLE)
        sdl = QGridLayout(group_sd)

        lbl = QLabel("延迟时间："); lbl.setStyleSheet("color:#000000;"); sdl.addWidget(lbl, 0, 0)

        self.delay_edit = QLineEdit("30"); self.delay_edit.setStyleSheet(_LINE_EDIT_STYLE)
        sdl.addWidget(self.delay_edit, 0, 1)

        self.delay_unit_combo = QComboBox(); self.delay_unit_combo.addItems(["分钟","小时","天"])
        self.delay_unit_combo.setStyleSheet(_COMBO_STYLE)
        sdl.addWidget(self.delay_unit_combo, 0, 2)

        self.shutdown_btn = QPushButton("设置定时关机")
        self.shutdown_btn.setStyleSheet(_BTN_BLUE)
        self.shutdown_btn.clicked.connect(self.set_shutdown)
        sdl.addWidget(self.shutdown_btn, 0, 3)

        layout.addWidget(group_sd)

        # ---------- 取消关机 ----------
        group_cancel = QGroupBox("取消所有定时关机")
        group_cancel.setStyleSheet(_GROUP_STYLE)
        cl = QHBoxLayout(group_cancel)
        self.cancel_btn = QPushButton("取消所有定时关机")
        self.cancel_btn.setStyleSheet(_BTN_RED)
        self.cancel_btn.clicked.connect(self.cancel_shutdown)
        cl.addWidget(self.cancel_btn)
        cl.addStretch()
        layout.addWidget(group_cancel)

        # ---------- 输出 ----------
        og = QGroupBox("命令输出栏")
        og.setStyleSheet(_GROUP_STYLE)
        ol = QVBoxLayout(og)
        self.output_text = _make_output_box()
        ol.addWidget(self.output_text)
        layout.addWidget(og)

    def log(self, msg):
        self.output_text.append(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {msg}")

    def set_shutdown(self):
        try:
            value = float(self.delay_edit.text().strip())
            if value <= 0:
                raise ValueError
        except ValueError:
            self.log("错误：请输入正数")
            return
        unit = self.delay_unit_combo.currentText()
        seconds = int(value * {"分钟": 60, "小时": 3600, "天": 86400}[unit])
        try:
            if sys.platform == "win32":
                subprocess.run(["shutdown", "/s", "/t", str(seconds)], check=True)
            else:
                subprocess.run(["shutdown", "-h", f"+{max(1, (seconds + 59) // 60)}"], check=True)
            st = datetime.datetime.now() + datetime.timedelta(seconds=seconds)
            self.log(f"【定时关机】{value} {unit} 后关机")
            self.log(f"    预计时间：{st.strftime('%Y-%m-%d %H:%M:%S')}（{seconds} 秒）")
        except subprocess.CalledProcessError as e:
            self.log(f"设置失败：{e}")
        except FileNotFoundError:
            self.log("错误：未找到系统关机命令")

    def cancel_shutdown(self):
        try:
            if sys.platform == "win32":
                subprocess.run(["shutdown", "/a"], check=True)
            else:
                subprocess.run(["shutdown", "-c"], check=True)
            self.log("【取消关机】已取消所有定时关机任务")
        except subprocess.CalledProcessError as e:
            self.log(f"取消失败（可能没有定时任务）：{e}")
        except FileNotFoundError:
            self.log("错误：未找到系统关机命令")


# ============================================================
#  TitleBar
# ============================================================
class TitleBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.drag_pos = None
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        self.title_label = QLabel("BatchUI")
        self.title_label.setStyleSheet("QLabel{color:#000000;font-size:14px;font-weight:bold;}")
        btn_widget = QWidget()
        bl = QHBoxLayout(btn_widget)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(5)
        self.min_btn = QPushButton("─")
        self.min_btn.setFixedSize(30, 25)
        self.min_btn.clicked.connect(self.minimize_window)
        self.close_btn = QPushButton("✕")
        self.close_btn.setFixedSize(30, 25)
        self.close_btn.clicked.connect(self.close_window)
        bs = "QPushButton{background:transparent;color:#000000;border:none;font-size:14px;font-weight:bold;}QPushButton:hover{background:rgba(0,0,0,0.1);}"
        self.min_btn.setStyleSheet(bs)
        self.close_btn.setStyleSheet(bs + "QPushButton:hover{background:#e81123;color:#ffffff;}")
        bl.addWidget(self.min_btn)
        bl.addWidget(self.close_btn)
        layout.addWidget(self.title_label)
        layout.addStretch()
        layout.addWidget(btn_widget)
        self.setFixedHeight(35)
        self.setStyleSheet("TitleBar{background-color:#f5f5f5;border-bottom:1px solid #dddddd;}")

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.drag_pos = e.globalPosition().toPoint()

    def mouseMoveEvent(self, e):
        if e.buttons() == Qt.LeftButton and self.drag_pos:
            self.parent.move(self.parent.pos() + e.globalPosition().toPoint() - self.drag_pos)
            self.drag_pos = e.globalPosition().toPoint()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.drag_pos = None

    def minimize_window(self):
        self.parent.showMinimized()

    def close_window(self):
        self.parent.close()


# ============================================================
#  MainWindow
# ============================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowTitle("Batch")
        self.setMinimumSize(800, 500)
        self.resize(900, 600)

        cw = QWidget()
        cw.setObjectName("centralWidget")
        cw.setStyleSheet("#centralWidget{background-color:#f5f5f5;border-radius:10px;}")
        self.setCentralWidget(cw)

        main_layout = QVBoxLayout(cw)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        self.title_bar = TitleBar(self)
        main_layout.addWidget(self.title_bar)

        cc = QWidget()
        cl = QVBoxLayout(cc)
        cl.setContentsMargins(20, 20, 20, 20)
        cl.setSpacing(0)
        splitter = QSplitter(Qt.Horizontal)
        cl.addWidget(splitter)

        # 左侧菜单栏容器 (包含菜单列表 + 底部Info按钮)
        left_container = QWidget()
        left_layout = QVBoxLayout(left_container)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(0)

        self.menu_list = QListWidget()
        self.menu_list.setVerticalScrollMode(QListWidget.ScrollPerPixel)
        self.menu_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.menu_list.setStyleSheet("""
            QListWidget{background-color:#ffffff;border:none;outline:none;font-size:14px;}
            QListWidget::item{padding:12px 16px;border-bottom:1px solid #e0e0e0;color:#000000;}
            QListWidget::item:selected{background-color:#e3f2fd;color:#000000;border-left:3px solid #1976d2;}
            QListWidget::item:hover{background-color:#f0f0f0;}
        """)

        # 添加菜单项
        for text in ["复制指令", "删除指令", "系统指令"]:
            item = QListWidgetItem(text)
            item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.menu_list.addItem(item)

        self.menu_list.setCurrentRow(0)
        self.menu_list.itemClicked.connect(self.on_menu_clicked)

        left_layout.addWidget(self.menu_list)
        left_layout.addStretch()  # 弹性空间，将Info按钮推到底部

        # 左下角 Info 按钮
        self.info_btn = InfoButton(left_container)
        left_layout.addWidget(self.info_btn, alignment=Qt.AlignLeft | Qt.AlignBottom)

        left_container.setFixedWidth(220)

        self.right_widget = QWidget()
        self.right_layout = QVBoxLayout(self.right_widget)
        self.right_layout.setContentsMargins(0, 0, 0, 0)
        self.right_layout.setAlignment(Qt.AlignTop)

        splitter.addWidget(left_container)
        splitter.addWidget(self.right_widget)
        splitter.setSizes([220, 580])
        splitter.setHandleWidth(1)
        splitter.setStyleSheet("QSplitter::handle{background-color:#dddddd;width:1px;}")

        main_layout.addWidget(cc)

        # 默认显示第一个界面（复制指令）
        self.on_menu_clicked(self.menu_list.currentItem())

    def on_menu_clicked(self, item):
        name = item.text()
        # 清空右侧区域
        for i in reversed(range(self.right_layout.count())):
            w = self.right_layout.itemAt(i).widget()
            if w:
                w.deleteLater()

        if name == "复制指令":
            self.right_layout.addWidget(BackupWidget())
        elif name == "删除指令":
            self.right_layout.addWidget(DeleteWidget())
        elif name == "系统指令":
            self.right_layout.addWidget(SystemWidget())


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()