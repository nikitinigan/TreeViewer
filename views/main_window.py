from PyQt5.QtWidgets import (
    QMainWindow, QTreeView, QVBoxLayout, QWidget,
    QAction, QToolBar, QMessageBox, QFileDialog, QMenu
)
from PyQt5.QtCore import Qt, QSize
from models.tree_model import TreeModel

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TreeViewer - иерархический список из БД")
        self.setGeometry(100, 100, 800, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        self.tree_view = QTreeView()
        self.tree_view.setIconSize(QSize(32, 32))

        self.tree_view.setStyleSheet("""
            QTreeView::item {
                height: 36px;
            }
            QTreeView::item:selected {
                background-color: #3399ff;
            }
            QTreeView::item:!selected:hover {
                background-color: #f0f0f0;
            }
            QTreeView::item:selected:!active {
                background-color: #c0c0c0;
            }
        """)

        self.model = TreeModel()
        self.tree_view.setModel(self.model)
        self.tree_view.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree_view.customContextMenuRequested.connect(self.show_context_menu)
        self.tree_view.doubleClicked.connect(self.on_double_click)
        layout.addWidget(self.tree_view)

        toolbar = QToolBar()
        self.addToolBar(toolbar)

        add_action = QAction("Добавить", self)
        add_action.triggered.connect(self.add_item)
        toolbar.addAction(add_action)

        remove_action = QAction("Удалить", self)
        remove_action.triggered.connect(self.remove_item)
        toolbar.addAction(remove_action)

        image_action = QAction("Выбрать изображение", self)
        image_action.triggered.connect(self.choose_image)
        toolbar.addAction(image_action)

    def add_item(self):
        index = self.tree_view.currentIndex()
        self.model.add_child(index)

    def remove_item(self):
        index = self.tree_view.currentIndex()
        if not index.isValid():
            QMessageBox.information(self, "Удаление", "Выберите элемент для удаления.")
            return
        reply = QMessageBox.question(
            self, "Подтверждение",
            "Удалить выбранный элемент и все его подэлементы?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.model.remove_item(index)

    def choose_image(self):
        index = self.tree_view.currentIndex()
        if not index.isValid():
            QMessageBox.information(self, "Изображение", "Выберите элемент для установки изображения.")
            return
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Выберите изображение", "",
            "PNG Images (*.png);;All Files (*)"
        )
        if file_path:
            self.model.set_image(index, file_path)

    def show_context_menu(self, pos):
        index = self.tree_view.indexAt(pos)
        menu = QMenu()
        add_action = menu.addAction("Добавить дочерний")
        remove_action = menu.addAction("Удалить")
        image_action = menu.addAction("Выбрать изображение")
        action = menu.exec_(self.tree_view.viewport().mapToGlobal(pos))
        if action == add_action:
            self.model.add_child(index)
        elif action == remove_action:
            if index.isValid():
                self.model.remove_item(index)
        elif action == image_action:
            if index.isValid():
                self.choose_image()

    def on_double_click(self, index):
        if index.column() == 1:
            self.choose_image()