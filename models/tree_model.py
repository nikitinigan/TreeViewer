from PyQt5.QtCore import Qt, QAbstractItemModel, QModelIndex
from PyQt5.QtGui import QIcon, QBrush, QColor, QPixmap
import os
from .database import get_connection

ICON_SIZE = 48

class TreeItem:
    def __init__(self, id, id_parent, name, state, image_path, parent=None):
        self.id = id
        self.id_parent = id_parent
        self.name = name
        self.state = state
        self.image_path = image_path
        self.parent_item = parent
        self.children = []

    def appendChild(self, item):
        self.children.append(item)

    def child(self, row):
        return self.children[row] if 0 <= row < len(self.children) else None

    def row(self):
        if self.parent_item:
            return self.parent_item.children.index(self)
        return 0

    def columnCount(self):
        return 2

    def data(self, column):
        if column == 0:
            return self.name
        elif column == 1:
            return self.image_path
        return None


class TreeModel(QAbstractItemModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.conn = get_connection()
        self.root_item = TreeItem(-1, -1, "root", 0, "")
        self.setup_model()

    def setup_model(self):
        cursor = self.conn.cursor()
        cursor.execute("SELECT id, id_parent, name, state, image FROM items")
        rows = cursor.fetchall()

        items_by_id = {}
        for row in rows:
            item = TreeItem(
                id=row["id"],
                id_parent=row["id_parent"],
                name=row["name"],
                state=row["state"],
                image_path=row["image"] or ""
            )
            items_by_id[item.id] = item

        for item in items_by_id.values():
            if item.id_parent in items_by_id:
                parent = items_by_id[item.id_parent]
                parent.appendChild(item)
                item.parent_item = parent
            else:
                self.root_item.appendChild(item)
                item.parent_item = self.root_item

    def index(self, row, column, parent=QModelIndex()):
        if not self.hasIndex(row, column, parent):
            return QModelIndex()
        if not parent.isValid():
            parent_item = self.root_item
        else:
            parent_item = parent.internalPointer()
        child_item = parent_item.child(row)
        if child_item:
            return self.createIndex(row, column, child_item)
        return QModelIndex()

    def parent(self, index):
        if not index.isValid():
            return QModelIndex()
        child_item = index.internalPointer()
        parent_item = child_item.parent_item
        if parent_item == self.root_item or parent_item is None:
            return QModelIndex()
        return self.createIndex(parent_item.row(), 0, parent_item)

    def rowCount(self, parent=QModelIndex()):
        if parent.column() > 0:
            return 0
        if not parent.isValid():
            parent_item = self.root_item
        else:
            parent_item = parent.internalPointer()
        return len(parent_item.children)

    def columnCount(self, parent=QModelIndex()):
        return 2

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        item = index.internalPointer()
        col = index.column()

        if role == Qt.DisplayRole or role == Qt.EditRole:
            if col == 0:
                return item.name
            else:
                # Для столбца изображения не показываем путь к файлу
                return ""
        elif role == Qt.DecorationRole and col == 1:
            # Показываем иконку, если файл существует
            if item.image_path and os.path.isfile(item.image_path):
                pixmap = QPixmap(item.image_path)
                if not pixmap.isNull():
                    return QIcon(pixmap.scaled(ICON_SIZE, ICON_SIZE, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        elif role == Qt.BackgroundRole and col == 0:
            if item.state == 0:
                return QBrush(QColor(255, 200, 200))  # красный
            elif item.state == 1:
                return QBrush(QColor(255, 255, 200))  # жёлтый
            elif item.state == 2:
                return QBrush(QColor(200, 255, 200))  # зелёный
        elif role == Qt.ToolTipRole and col == 1:
            return item.image_path if item.image_path else "Нет изображения"
        return None

    def setData(self, index, value, role=Qt.EditRole):
        if not index.isValid() or role != Qt.EditRole:
            return False
        item = index.internalPointer()
        col = index.column()
        if col == 0:
            item.name = value
            cursor = self.conn.cursor()
            cursor.execute("UPDATE items SET name=? WHERE id=?", (value, item.id))
            self.conn.commit()
            self.dataChanged.emit(index, index, [Qt.DisplayRole, Qt.EditRole])
            return True
        return False

    def flags(self, index):
        flags = super().flags(index)
        if index.isValid() and index.column() == 0:
            flags |= Qt.ItemIsEditable
        return flags

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return ["Название", "Изображение"][section]
        return None

    def add_child(self, parent_index):
        if parent_index.isValid():
            parent_item = parent_index.internalPointer()
            parent_id = parent_item.id
        else:
            parent_item = self.root_item
            parent_id = 0

        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO items (id_parent, name, state, image) VALUES (?, ?, ?, ?)",
            (parent_id, "Новый элемент", 0, "")
        )
        self.conn.commit()
        new_id = cursor.lastrowid

        new_item = TreeItem(new_id, parent_id, "Новый элемент", 0, "", parent_item)

        row = len(parent_item.children)
        self.beginInsertRows(parent_index, row, row)
        parent_item.appendChild(new_item)
        self.endInsertRows()
        return True

    def remove_item(self, index):
        if not index.isValid():
            return False
        item = index.internalPointer()
        parent_item = item.parent_item
        if parent_item == self.root_item:
            parent_index = QModelIndex()
        else:
            parent_index = self.createIndex(parent_item.row(), 0, parent_item)

        # Собираем все id для удаления (рекурсивно)
        ids_to_delete = []
        def collect_ids(node):
            ids_to_delete.append(node.id)
            for child in node.children:
                collect_ids(child)
        collect_ids(item)

        cursor = self.conn.cursor()
        placeholders = ','.join(['?'] * len(ids_to_delete))
        cursor.execute(f"DELETE FROM items WHERE id IN ({placeholders})", ids_to_delete)
        self.conn.commit()

        row = item.row()
        self.beginRemoveRows(parent_index, row, row)
        parent_item.children.pop(row)
        self.endRemoveRows()
        return True

    def set_image(self, index, image_path):
        if not index.isValid():
            return False
        item = index.internalPointer()
        item.image_path = image_path
        cursor = self.conn.cursor()
        cursor.execute("UPDATE items SET image=? WHERE id=?", (image_path, item.id))
        self.conn.commit()
        self.dataChanged.emit(index.sibling(index.row(), 1), index.sibling(index.row(), 1), [Qt.DecorationRole])
        return True