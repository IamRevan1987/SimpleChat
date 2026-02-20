import sys
from PySide6.QtWidgets import QApplication
from ui.app_window import SimpleChatWindow

def main():
    app = QApplication(sys.argv)
    
    # Optional: Load fonts or global resources here
    
    window = SimpleChatWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
