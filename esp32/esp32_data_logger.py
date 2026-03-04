# esp32_data_logger.py
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QPushButton, QLabel, QComboBox, 
                             QTextEdit, QGroupBox, QFileDialog, QMessageBox)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont
import pyqtgraph as pg
import serial
import serial.tools.list_ports
import sys
from datetime import datetime
from collections import deque

class SerialReader(QThread):
    """Background thread for reading serial data"""
    data_received = pyqtSignal(str)
    
    def __init__(self, serial_port):
        super().__init__()
        self.serial_port = serial_port
        self.running = True
    
    def run(self):
        while self.running and self.serial_port.is_open:
            if self.serial_port.in_waiting:
                try:
                    data = self.serial_port.readline().decode().strip()
                    self.data_received.emit(data)
                except:
                    pass
    
    def stop(self):
        self.running = False

class DataLogger(QMainWindow):
    def __init__(self):
        super().__init__()
        self.serial_port = None
        self.reader_thread = None
        
        # Data storage
        self.time_data = deque(maxlen=1000)  # Keep last 1000 points on graph
        self.value_data = deque(maxlen=1000)
        self.all_time_data = []  # Store ALL data for CSV
        self.all_value_data = []
        
        self.recording = False
        self.csv_buffer = []
        self.collecting_csv = False
        
        self.init_ui()
        
    def init_ui(self):
        self.setWindowTitle('ESP32 Data Logger with Real-time Graphing')
        self.setGeometry(100, 100, 1200, 800)
        
        # Apply styling
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 6px;
                margin-top: 6px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QPushButton {
                border-radius: 4px;
                padding: 10px;
                font-size: 14px;
                font-weight: bold;
                min-height: 40px;
            }
            QPushButton:hover {
                opacity: 0.9;
            }
        """)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # CREATE STATUS SECTION FIRST (so log() works)
        self.create_status_widgets()
        
        # Connection section
        main_layout.addWidget(self.create_connection_section())
        
        # Recording controls
        main_layout.addWidget(self.create_recording_controls())
        
        # Graph
        main_layout.addWidget(self.create_graph_section())
        
        # Status/Terminal (add the pre-created group)
        main_layout.addWidget(self.status_group)
        
        # Status bar
        self.statusBar().showMessage('Ready - Connect to ESP32 to begin')
        
    def create_connection_section(self):
        conn_group = QGroupBox("🔌 Connection")
        conn_layout = QHBoxLayout()
        
        self.port_combo = QComboBox()
        self.port_combo.setMinimumWidth(250)
        self.refresh_ports()
        conn_layout.addWidget(QLabel("Port:"))
        conn_layout.addWidget(self.port_combo)
        
        refresh_btn = QPushButton("🔄 Refresh")
        refresh_btn.setStyleSheet("background-color: #607D8B; color: white;")
        refresh_btn.clicked.connect(self.refresh_ports)
        conn_layout.addWidget(refresh_btn)
        
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.setStyleSheet("background-color: #4CAF50; color: white; min-width: 120px;")
        self.connect_btn.clicked.connect(self.connect)
        conn_layout.addWidget(self.connect_btn)
        
        self.disconnect_btn = QPushButton("Disconnect")
        self.disconnect_btn.setStyleSheet("background-color: #f44336; color: white; min-width: 120px;")
        self.disconnect_btn.clicked.connect(self.disconnect)
        self.disconnect_btn.setEnabled(False)
        conn_layout.addWidget(self.disconnect_btn)
        
        conn_layout.addStretch()
        
        self.status_label = QLabel("● Not Connected")
        self.status_label.setStyleSheet("color: #f44336; font-weight: bold; font-size: 14px;")
        conn_layout.addWidget(self.status_label)
        
        conn_group.setLayout(conn_layout)
        return conn_group
    
    def create_recording_controls(self):
        rec_group = QGroupBox("🎙️ Recording Controls")
        rec_layout = QHBoxLayout()
        
        self.start_btn = QPushButton("▶️ Start Recording")
        self.start_btn.setStyleSheet("background-color: #4CAF50; color: white; font-size: 16px; min-width: 200px;")
        self.start_btn.clicked.connect(self.start_recording)
        self.start_btn.setEnabled(False)
        rec_layout.addWidget(self.start_btn)
        
        self.stop_btn = QPushButton("⏸️ Stop Recording")
        self.stop_btn.setStyleSheet("background-color: #FF9800; color: white; font-size: 16px; min-width: 200px;")
        self.stop_btn.clicked.connect(self.stop_recording)
        self.stop_btn.setEnabled(False)
        rec_layout.addWidget(self.stop_btn)
        
        self.clear_btn = QPushButton("🗑️ Clear Data")
        self.clear_btn.setStyleSheet("background-color: #9E9E9E; color: white; font-size: 16px; min-width: 150px;")
        self.clear_btn.clicked.connect(self.clear_data)
        self.clear_btn.setEnabled(False)
        rec_layout.addWidget(self.clear_btn)
        
        self.download_btn = QPushButton("💾 Download CSV")
        self.download_btn.setStyleSheet("background-color: #2196F3; color: white; font-size: 16px; min-width: 200px;")
        self.download_btn.clicked.connect(self.download_csv)
        self.download_btn.setEnabled(False)
        rec_layout.addWidget(self.download_btn)
        
        rec_layout.addStretch()
        
        self.sample_count_label = QLabel("Samples: 0")
        self.sample_count_label.setStyleSheet("font-size: 14px; font-weight: bold;")
        rec_layout.addWidget(self.sample_count_label)
        
        rec_group.setLayout(rec_layout)
        return rec_group
    
    def create_graph_section(self):
        graph_group = QGroupBox("📈 Real-time Graph")
        graph_layout = QVBoxLayout()
        
        # Create plot widget
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground('w')
        self.plot_widget.setLabel('left', 'Sensor Value')
        self.plot_widget.setLabel('bottom', 'Time (seconds)')
        self.plot_widget.setTitle('ESP32 Sensor Data', color='k', size='14pt')
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        self.plot_widget.addLegend()
        
        # Create plot line
        self.plot_line = self.plot_widget.plot(
            [], [], 
            pen=pg.mkPen(color='#2196F3', width=2),
            name='Sensor Reading'
        )
        
        graph_layout.addWidget(self.plot_widget)
        graph_group.setLayout(graph_layout)
        return graph_group
    
    def create_status_widgets(self):
        """Create status section early so log() works"""
        self.status_group = QGroupBox("📋 Status Log")
        status_layout = QVBoxLayout()
        
        self.status_text = QTextEdit()
        self.status_text.setReadOnly(True)
        self.status_text.setMaximumHeight(150)
        self.status_text.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #00ff00;
                font-family: 'Courier New', monospace;
                font-size: 11px;
            }
        """)
        status_layout.addWidget(self.status_text)
        
        self.status_group.setLayout(status_layout)
    
    def refresh_ports(self):
        self.port_combo.clear()
        ports = serial.tools.list_ports.comports()
        if not ports:
            self.port_combo.addItem("No ports found")
        for port in ports:
            self.port_combo.addItem(f"{port.device} - {port.description}")
        self.log(f'Found {len(ports)} port(s)')
    
    def connect(self):
        try:
            port_info = self.port_combo.currentText()
            if "No ports found" in port_info:
                QMessageBox.warning(self, "No Ports", "No serial ports available. Please connect your ESP32.")
                return
            
            port_name = port_info.split(" - ")[0]
            
            self.serial_port = serial.Serial(port_name, 115200, timeout=1)
            
            # Start reader thread
            self.reader_thread = SerialReader(self.serial_port)
            self.reader_thread.data_received.connect(self.handle_serial_data)
            self.reader_thread.start()
            
            self.status_label.setText(f"● Connected to {port_name}")
            self.status_label.setStyleSheet("color: #4CAF50; font-weight: bold; font-size: 14px;")
            self.connect_btn.setEnabled(False)
            self.disconnect_btn.setEnabled(True)
            self.start_btn.setEnabled(True)
            self.clear_btn.setEnabled(True)
            
            self.log(f'✅ Connected to {port_name}')
            self.statusBar().showMessage(f'Connected to {port_name}')
        except Exception as e:
            QMessageBox.critical(self, "Connection Error", f"Failed to connect:\n{str(e)}")
            self.log(f'❌ Connection failed: {str(e)}')
    
    def disconnect(self):
        if self.recording:
            self.stop_recording()
        
        if self.reader_thread:
            self.reader_thread.stop()
            self.reader_thread.wait()
        
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
        
        self.status_label.setText("● Disconnected")
        self.status_label.setStyleSheet("color: #f44336; font-weight: bold; font-size: 14px;")
        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(False)
        
        self.log('❌ Disconnected')
        self.statusBar().showMessage('Disconnected')
    
    def start_recording(self):
        if not self.serial_port or not self.serial_port.is_open:
            QMessageBox.warning(self, "Not Connected", "Please connect to ESP32 first!")
            return
        
        try:
            # Clear previous data
            self.time_data.clear()
            self.value_data.clear()
            self.all_time_data.clear()
            self.all_value_data.clear()
            self.plot_line.setData([], [])
            
            # Send start command to ESP32
            self.serial_port.write(b'START_RECORD\n')
            
            self.recording = True
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)
            self.download_btn.setEnabled(False)
            
            self.log('▶️ Recording started')
            self.statusBar().showMessage('Recording... Press Stop when done')
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to start recording:\n{str(e)}")
    
    def stop_recording(self):
        if not self.serial_port or not self.serial_port.is_open:
            return
        
        try:
            # Send stop command to ESP32
            self.serial_port.write(b'STOP_RECORD\n')
            
            self.recording = False
            self.start_btn.setEnabled(True)
            self.stop_btn.setEnabled(False)
            self.download_btn.setEnabled(True)
            
            self.log(f'⏸️ Recording stopped - {len(self.all_time_data)} samples collected')
            self.statusBar().showMessage(f'Recording stopped - {len(self.all_time_data)} samples')
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to stop recording:\n{str(e)}")
    
    def clear_data(self):
        if not self.serial_port or not self.serial_port.is_open:
            return
        
        reply = QMessageBox.question(
            self, 
            'Clear Data', 
            'Are you sure you want to clear all recorded data?',
            QMessageBox.Yes | QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            try:
                self.serial_port.write(b'CLEAR\n')
                
                self.time_data.clear()
                self.value_data.clear()
                self.all_time_data.clear()
                self.all_value_data.clear()
                self.plot_line.setData([], [])
                self.sample_count_label.setText("Samples: 0")
                
                self.log('🗑️ Data cleared')
                self.statusBar().showMessage('Data cleared')
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Failed to clear data:\n{str(e)}")
    
    def download_csv(self):
        if not self.all_time_data:
            QMessageBox.warning(self, "No Data", "No data to download. Record some data first!")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename, _ = QFileDialog.getSaveFileName(
            self, 
            "Save CSV File",
            f"esp32_data_{timestamp}.csv",
            "CSV Files (*.csv);;All Files (*)"
        )
        
        if filename:
            try:
                with open(filename, 'w') as f:
                    f.write('timestamp,value\n')
                    for t, v in zip(self.all_time_data, self.all_value_data):
                        f.write(f'{t},{v}\n')
                
                QMessageBox.information(
                    self, 
                    "Success", 
                    f"✅ CSV saved successfully!\n\nFile: {filename}\nSamples: {len(self.all_time_data)}"
                )
                self.log(f'💾 CSV saved: {filename} ({len(self.all_time_data)} samples)')
                self.statusBar().showMessage(f'CSV saved: {filename}')
            except Exception as e:
                QMessageBox.critical(self, "Save Error", f"Failed to save CSV:\n{str(e)}")
    
    def handle_serial_data(self, data):
        # Handle real-time data updates
        if data.startswith('DATA:'):
            try:
                parts = data.replace('DATA:', '').split(',')
                timestamp = float(parts[0])
                value = float(parts[1])
                
                # Add to display buffer (limited size for graph)
                self.time_data.append(timestamp)
                self.value_data.append(value)
                
                # Add to full data storage (for CSV)
                self.all_time_data.append(timestamp)
                self.all_value_data.append(value)
                
                # Update graph
                self.plot_line.setData(list(self.time_data), list(self.value_data))
                
                # Update sample count
                self.sample_count_label.setText(f"Samples: {len(self.all_time_data)}")
                
            except:
                pass
        else:
            # Regular status messages
            self.log(f'ESP32: {data}')
    
    def log(self, message):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.status_text.append(f"[{timestamp}] {message}")
        # Auto-scroll to bottom
        self.status_text.verticalScrollBar().setValue(
            self.status_text.verticalScrollBar().maximum()
        )
    
    def closeEvent(self, event):
        """Handle window close"""
        if self.serial_port and self.serial_port.is_open:
            self.disconnect()
        event.accept()

def main():
    app = QApplication(sys.argv)
    
    # Set application font
    font = QFont("Segoe UI", 10)
    app.setFont(font)
    
    window = DataLogger()
    window.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()