import sys
from PyQt5.QtWidgets import QApplication
from views.main_window import MainWindow
from models.database import check_connection

if __name__ == "__main__":
    # Проверяем, что таблица items существует (иначе выбросит исключение)
    check_connection()

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())