import sys
from PySide6.QtWidgets import QApplication, QLabel

# تابع برای ایجاد و نمایش پنجره
def main():
    app = QApplication(sys.argv)
    
    # ایجاد و تنظیم لیبل
    label = QLabel("سلام دنیا", parent=None)
    label.setGeometry(10, 10, 200, 50)
    
    # نمایش پنجره
    label.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()