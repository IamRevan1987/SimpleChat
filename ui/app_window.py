import sys
import subprocess
import os
import time
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QTextEdit, QLineEdit, QPushButton, 
                               QLabel, QSlider, QFrame, QSplitter, QProgressBar,
                               QScrollArea)
from PySide6.QtCore import Qt, Signal, QThread, QObject, QSize, Slot, QTimer
from PySide6.QtGui import QFont, QIcon, QPixmap, QImage
from pathlib import Path

try:
    import markdown
    HAS_MARKDOWN = True
except ImportError:
    HAS_MARKDOWN = False

from core.config_manager import config_manager
from core.memory_engine import MemoryEngine
from core.rag_client import RAGClient
from core.llm_engine import LLMEngine
from core.tts_engine import TTSEngine
from core.tts_engine import TTSEngine
from core.guardrails import Guardrails
from core.model_router import ModelRouter

# Define paths
ASSETS_DIR = Path("assets")
HOLOCRON_IMG = ASSETS_DIR / "Holocron.png"

class ChatInput(QTextEdit):
    submit_signal = Signal()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Return and not (event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
            self.submit_signal.emit()
            event.accept()
        else:
            super().keyPressEvent(event)

class LLMWorker(QObject):
    finished = Signal(str)
    progress = Signal(str)
    started = Signal()
    stopped = Signal()

    def __init__(self, llm_engine, user_input, rag_context):
        super().__init__()
        self.llm = llm_engine
        self.user_input = user_input
        self.rag_context = rag_context
        self.is_running = True

    def run(self):
        self.started.emit()
        # Start generation in separate thread/process inside LLMEngine
        # But here we need to consume the queue to emit signals to UI
        self.llm.generate_response(self.user_input, self.rag_context)
        
        full_text = ""
        while self.is_running:
            try:
                # Non-blocking get with timeout to check running flag
                chunk = self.llm.response_queue.get(timeout=0.1)
                
                if chunk is None: # Sentinel
                    break
                
                full_text += chunk
                self.progress.emit(chunk)
                
            except:
                continue
        
        self.finished.emit(full_text)

    def stop(self):
        self.is_running = False
        self.llm.stop()
        self.stopped.emit()

class WarmupWorker(QObject):
    finished = Signal(str)

    def __init__(self, llm_engine, rag_client):
        super().__init__()
        self.llm = llm_engine
        self.rag = rag_client

    def run(self):
        # This blocks, so we run in thread
        summary = self.llm.warmup_with_rag(self.rag)
        self.finished.emit(summary)

class SimpleChatWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(config_manager.get('app_name'))
        self.resize(1200, 800)

        # Initialize Core Systems
        self.memory = MemoryEngine(config_manager.get_nested('memory', 'max_history'))
        self.rag = RAGClient(config_manager.get_nested('rag', 'api_url'))
        self.guardrails = Guardrails(config_manager)
        self.tts = TTSEngine(config_manager)
        self.llm_engine = LLMEngine(config_manager, self.memory)
        self.model_router = ModelRouter()

        # Load Stylesheet
        with open("ui/styles.qss", "r") as f:
            self.setStyleSheet(f.read())

        # Main Layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.main_layout = QHBoxLayout(central_widget)
        self.main_layout.setContentsMargins(0, 0, 0, 0)
        self.main_layout.setSpacing(0)

        self.setup_sidebar()
        self.setup_chat_area()
        self.setup_right_panel()

        self.llm_worker = None
        self.worker_thread = None
        
        # Customizations: Timezone & Startup
        os.environ['TZ'] = 'America/Los_Angeles'
        time.tzset()
        
        self.tts_buffer = ""
        
        QTimer.singleShot(1000, self.startup_greeting)

    def startup_greeting(self):
        import datetime
        now = datetime.datetime.now()
        time_str = now.strftime("%I:%M %p")
        
        # Launch Warmup Thread
        self.warmup_thread = QThread()
        self.warmup_worker = WarmupWorker(self.llm_engine, self.rag)
        self.warmup_worker.moveToThread(self.warmup_thread)
        self.warmup_thread.started.connect(self.warmup_worker.run)
        self.warmup_worker.finished.connect(self.handle_warmup_finished)
        self.warmup_worker.finished.connect(self.warmup_thread.quit)
        self.warmup_worker.finished.connect(self.warmup_worker.deleteLater)
        self.warmup_thread.finished.connect(self.warmup_thread.deleteLater)
        
        self.append_chat("System", "Initializing Neural Link (Librarian & Orchestrator)...")
        self.warmup_thread.start()

    def handle_warmup_finished(self, summary):
        import datetime
        now = datetime.datetime.now()
        time_str = now.strftime("%I:%M %p")
        
        greeting = f"Welcome Dave, it is {time_str} in Los Angeles. I have connected to the Holonet. {summary}"
        
        self.append_chat("Charles", greeting)
        self.tts.speak(greeting)

    def setup_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(5, 20, 5, 20)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Icons (using text/unicode for now if images missing, ideally icons)
        btn_home = QPushButton("🏠") # EchoArchive
        btn_home.setToolTip("EchoArchive")
        btn_home.setObjectName("sidebarButton")
        
        btn_voice = QPushButton("🎤") # VocalCore
        btn_voice.setToolTip("VocalCore")
        btn_voice.setObjectName("sidebarButton")

        btn_shield = QPushButton("🛡️") # Security
        btn_shield.setToolTip("ResponseShield")
        btn_shield.setObjectName("sidebarButton")

        layout.addWidget(btn_home)
        layout.addWidget(btn_voice)
        layout.addWidget(btn_shield)
        layout.addStretch()

        self.main_layout.addWidget(sidebar)

    def setup_chat_area(self):
        chat_container = QWidget()
        chat_container.setObjectName("chatArea")
        layout = QVBoxLayout(chat_container)
        
        # Header
        header = QLabel(f"Charles Interface v{config_manager.get('version')}")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setStyleSheet("font-size: 24px; font-weight: bold; color: #58a6ff; margin: 10px;")
        layout.addWidget(header)

        # Chat Display
        self.chat_display = QTextEdit()
        self.chat_display.setObjectName("chatDisplay")
        self.chat_display.setReadOnly(True)
        layout.addWidget(self.chat_display)
        
        # Progress/Status Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.setStyleSheet("QProgressBar {border: none; background: #0d1117;} QProgressBar::chunk {background-color: #58a6ff;}")
        layout.addWidget(self.progress_bar)

        # Input Area
        input_frame = QFrame()
        input_frame.setObjectName("inputContainer")
        # Compact design
        input_frame.setMaximumHeight(120) 
        input_layout = QVBoxLayout(input_frame)
        input_layout.setContentsMargins(10, 5, 10, 5)
        input_layout.setSpacing(5)

        self.input_field = ChatInput()
        self.input_field.setObjectName("inputField")
        self.input_field.setPlaceholderText("Enter Query... (Enter to send, Shift+Enter for new line)")
        self.input_field.setFixedHeight(50)
        self.input_field.submit_signal.connect(self.send_message)
        input_layout.addWidget(self.input_field)

        # Buttons Row
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(5)
        
        self.btn_send = QPushButton("Send")
        self.btn_send.clicked.connect(self.send_message)
        self.btn_send.setFixedWidth(80) # Compact button
        
        self.btn_stop = QPushButton("Stop")
        self.btn_stop.setObjectName("stopButton")
        self.btn_stop.clicked.connect(self.stop_all)
        self.btn_stop.setFixedWidth(80)
        
        self.btn_clear = QPushButton("Clear Memory")
        self.btn_clear.setObjectName("clearButton")
        self.btn_clear.clicked.connect(self.clear_memory)
        self.btn_clear.setFixedWidth(140)
        
        self.btn_play_last = QPushButton("Play Last")
        self.btn_play_last.clicked.connect(self.play_last)
        self.btn_play_last.setFixedWidth(100)

        # Re-ordering for aesthetics: Clear - Spacer - Play Last, Stop, Send
        btn_layout.addWidget(self.btn_clear)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_play_last)
        btn_layout.addWidget(self.btn_stop)
        btn_layout.addWidget(self.btn_send)

        input_layout.addLayout(btn_layout)
        layout.addWidget(input_frame)

        self.main_layout.addWidget(chat_container, stretch=2)

    def setup_right_panel(self):
        panel = QFrame()
        panel.setObjectName("rightPanel")
        layout = QVBoxLayout(panel)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # Viz Title
        # title = QLabel("Visualization")
        # title.setObjectName("panelTitle")
        # layout.addWidget(title)

        # Holocron Image
        self.holocron_label = QLabel()
        self.holocron_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if HOLOCRON_IMG.exists():
            pixmap = QPixmap(str(HOLOCRON_IMG))
            self.holocron_label.setPixmap(pixmap.scaled(200, 200, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        else:
            self.holocron_label.setText("[Holocron Image Missing]")
            self.holocron_label.setStyleSheet("border: 1px dashed #30363d; color: #8b949e; padding: 20px;")
        
        layout.addWidget(self.holocron_label)
        
        # Spacer
        layout.addSpacing(20)

        # Speed Slider - Snapping Increments
        # Values: .5, .75, 1, 1.25, 1.5, 1.75, 2, 2.5
        self.speed_options = [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5]
        
        self.label_speed = QLabel(f"Speed: {config_manager.get_nested('tts', 'speed')}x")
        layout.addWidget(self.label_speed)
        self.slider_speed = QSlider(Qt.Orientation.Horizontal)
        self.slider_speed.setRange(0, len(self.speed_options) - 1)
        
        # Find current index
        current_speed = config_manager.get_nested('tts', 'speed') or 1.0
        try:
            idx = self.speed_options.index(current_speed)
        except ValueError:
            # Snap to closest if not exact match
            idx = min(range(len(self.speed_options)), key=lambda i: abs(self.speed_options[i]-current_speed))
            
        self.slider_speed.setValue(idx)
        self.slider_speed.valueChanged.connect(self.update_tts_settings)
        layout.addWidget(self.slider_speed)

        # Volume Slider: 0 - 100
        vol_val = int((config_manager.get_nested('tts', 'volume') or 1.0) * 100)
        self.label_vol = QLabel(f"Volume: {vol_val}%")
        layout.addWidget(self.label_vol)
        self.slider_vol = QSlider(Qt.Orientation.Horizontal)
        self.slider_vol.setRange(0, 100)
        self.slider_vol.setValue(vol_val)
        self.slider_vol.valueChanged.connect(self.update_tts_settings)
        layout.addWidget(self.slider_vol)

        layout.addStretch()
        
        # Exit Button
        btn_exit = QPushButton("Exit Protocol")
        btn_exit.setObjectName("stopButton")
        btn_exit.clicked.connect(self.close)
        layout.addWidget(btn_exit)

        self.main_layout.addWidget(panel)

    def send_message(self):
        user_text = self.input_field.toPlainText().strip()
        if not user_text:
            return

        # Sanitize
        clean_text = self.guardrails.sanitize_input(user_text)

        # UI Update
        self.append_chat("User", clean_text)
        self.input_field.clear()
        self.btn_send.setEnabled(False)
        self.progress_bar.setRange(0, 0) # Infinite loading

        # 1. Routing
        intent = self.model_router.classify(clean_text)
        librarian_answer = None

        if intent == "RAG":
            # self.append_chat("System", "Consulting the Librarian...", is_streaming=False)
            
            # 2. RAG Retrieval & Synthesis (Remote Holonet)
            # This is a blocking call to the Ministral-3b on the server
            librarian_answer = self.rag.ask_librarian(clean_text)
        
        # 3. Orchestrator Generation (Llama 3.2)
        # Pass the Librarian's answer as the "RAG Context" for the Orchestrator to present.
        orchestrator_context = [f"LIBRARIAN FACTUAL REPORT: {librarian_answer}"] if librarian_answer else []
        
        self.start_llm_worker(clean_text, orchestrator_context)

    def start_llm_worker(self, user_text, rag_context):
        self.worker_thread = QThread()
        self.llm_worker = LLMWorker(self.llm_engine, user_text, rag_context)
        self.llm_worker.moveToThread(self.worker_thread)

        self.worker_thread.started.connect(self.llm_worker.run)
        self.llm_worker.progress.connect(self.handle_stream_chunk)
        self.llm_worker.finished.connect(self.handle_generation_finished)
        
        # Connect worker finished to cleanup
        self.llm_worker.finished.connect(self.worker_thread.quit)
        self.llm_worker.finished.connect(self.llm_worker.deleteLater)
        self.worker_thread.finished.connect(self.worker_thread.deleteLater)

        self.current_ai_response = "" # user sees stream, we buffer for memory/TTS
        self.append_chat("Charles", "", is_streaming=True) # Prepare block

        self.worker_thread.start()

    def handle_stream_chunk(self, chunk):
        self.current_ai_response += chunk
        # Update UI
        cursor = self.chat_display.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        
        # Enforce Green Color for AI chunks
        fmt = cursor.charFormat()
        from PySide6.QtGui import QColor
        fmt.setForeground(QColor("#39ff14"))
        fmt.setFontWeight(700) # Bold
        cursor.setCharFormat(fmt)
        
        cursor.insertText(chunk)
        self.chat_display.setTextCursor(cursor)
        self.chat_display.ensureCursorVisible()
        
        # TTS Streaming (Engine handles buffering now)
        self.tts.speak(chunk)

    def handle_generation_finished(self, full_text):
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(100)
        self.btn_send.setEnabled(True)
        
        # Speak any remaining text
        if self.tts_buffer.strip():
            self.tts.speak(self.tts_buffer)
        self.tts_buffer = ""
        
        # Memory Update
        self.memory.add_interaction(self.input_field.toPlainText(), full_text) 
        
        self.append_chat("System", "\n[End of Transmission]")

    def format_text(self, text):
        if HAS_MARKDOWN:
            return markdown.markdown(text)
        else:
            # Simple fallback
            return text.replace("\n", "<br>")

    def append_chat(self, role, text, is_streaming=False):
        color = "#58a6ff" if role == "Charles" else "#d29922" # Blue vs Gold
        
        # Inline style for robust coloring
        text_style = "color: #39ff14; font-weight: bold;" if role == "Charles" else "color: #c9d1d9;"
        
        # Format content
        formatted_content = self.format_text(text)

        # Using HTML for formatting
        html = f"""
        <div style="margin-bottom: 10px;">
            <b style="color: {color};">{role}:</b><br>
            <span style="{text_style}">{formatted_content}</span>
        </div>
        """
        self.chat_display.append(html) # Appends new block

    def stop_all(self):
        # Safely stop LLM Worker
        if self.llm_worker:
            try:
                self.llm_worker.stop()
            except RuntimeError:
                # Ignore "Signal source has been deleted" if worker is already gone
                pass
            except Exception as e:
                print(f"Error stopping LLM: {e}")
            self.llm_worker = None
            
        self.tts.stop()
        self.tts_buffer = "" # Clear buffer
        self.progress_bar.setRange(0, 100)
        self.btn_send.setEnabled(True)
        self.chat_display.append("\n[Stopped by User]")

    def clear_memory(self):
        self.memory.clear_memory()
        self.chat_display.append("\n[Memory Cleared]")

    def play_last(self):
        # We need to track last response separately or fetch from memory
        # Memory has it.
        if self.memory.current_context:
            last_msg = self.memory.current_context[-1]
            if last_msg['role'] == 'assistant':
                self.tts.speak(last_msg['content'])

    def update_tts_settings(self):
        # Speed: Snap to discrete values
        idx = self.slider_speed.value()
        speed_val = self.speed_options[idx]
        self.label_speed.setText(f"Speed: {speed_val}x")
        
        # Volume: 0.0 - 1.0
        vol_pct = self.slider_vol.value()
        vol_val = vol_pct / 100.0
        self.label_vol.setText(f"Volume: {vol_pct}%")
        
        # Update config via manager
        config_manager.set_nested(speed_val, 'tts', 'speed')
        config_manager.set_nested(vol_val, 'tts', 'volume')
        
        # Force restart on next phrase to apply volume/speed changes immediately
        self.tts.stop()

    def closeEvent(self, event):
        self.stop_all()
        # Kill ollama via subprocess if we started it specially, 
        # or leave it if it's a persistent service.
        # Requirement: "Exit button. Initiates 'ollama stop'"
        subprocess.run(["ollama", "stop", config_manager.get_nested('llm', 'model')], check=False)
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = SimpleChatWindow()
    window.show()
    sys.exit(app.exec())
