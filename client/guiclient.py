import sys
import grpc
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QLineEdit, QPushButton,
                             QTextEdit, QMessageBox, QDialog)
from PyQt5.QtCore import Qt, pyqtSignal, QThread
import pingpong_pb2
import pingpong_pb2_grpc


class GRPCWorker(QThread):
    """gRPC通信线程，在后台处理通信以避免阻塞UI"""
    response_received = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, server_ip, server_port, message):
        super().__init__()
        self.server_ip = server_ip
        self.server_port = server_port
        self.message = message
        self.running = True

    def run(self):
        try:
            # 连接到gRPC服务端
            channel = grpc.insecure_channel(f"{self.server_ip}:{self.server_port}")
            stub = pingpong_pb2_grpc.PingPongServiceStub(channel)

            # 创建并发送请求
            request = pingpong_pb2.PingRequest(message=self.message)
            response = stub.Ping(request)

            # 发送响应信号
            self.response_received.emit(f"服务端响应: {response.message}")

        except Exception as e:
            # 发送错误信号
            self.error_occurred.emit(f"通信错误: {str(e)}")

    def stop(self):
        self.running = False


class ConnectionSetupDialog(QDialog):
    """连接设置对话框，用于输入gRPC服务端IP和端口"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("连接gRPC服务端")
        self.setFixedSize(300, 180)

        # 存储输入的IP和端口
        self.ip = None
        self.port = None

        # 创建界面
        layout = QVBoxLayout()

        # IP地址输入
        ip_layout = QHBoxLayout()
        ip_label = QLabel("服务端IP地址:")
        self.ip_edit = QLineEdit()
        self.ip_edit.setText("127.0.0.1")  # 默认本地地址
        ip_layout.addWidget(ip_label)
        ip_layout.addWidget(self.ip_edit)
        layout.addLayout(ip_layout)

        # 端口输入
        port_layout = QHBoxLayout()
        port_label = QLabel("端口号:")
        self.port_edit = QLineEdit()
        self.port_edit.setText("50051")  # 服务端使用的端口
        port_layout.addWidget(port_label)
        port_layout.addWidget(self.port_edit)
        layout.addLayout(port_layout)

        # 连接按钮
        btn_layout = QHBoxLayout()
        self.connect_btn = QPushButton("连接")
        self.connect_btn.clicked.connect(self.on_connect)
        btn_layout.addWidget(self.connect_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def on_connect(self):
        """处理连接按钮点击事件"""
        try:
            self.ip = self.ip_edit.text().strip()
            self.port = int(self.port_edit.text().strip())

            if not self.ip:
                QMessageBox.critical(self, "输入错误", "请输入服务端IP地址")
                return

            if self.port < 1 or self.port > 65535:
                QMessageBox.critical(self, "输入错误", "端口号必须在1-65535之间")
                return

            self.accept()  # 关闭对话框并返回接受状态

        except ValueError:
            QMessageBox.critical(self, "输入错误", "请输入有效的端口号")


class GRPCClientWindow(QMainWindow):
    """主客户端窗口，用于发送gRPC请求和显示响应"""

    def __init__(self, server_ip, server_port):
        super().__init__()
        self.server_ip = server_ip
        self.server_port = server_port
        self.grpc_worker = None

        self.init_ui()

    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle(f"gRPC客户端 - 连接到 {self.server_ip}:{self.server_port}")
        self.setFixedSize(500, 400)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)

        # 服务端信息
        server_info = f"已连接到 gRPC 服务端: {self.server_ip}:{self.server_port}"
        info_label = QLabel(server_info)
        main_layout.addWidget(info_label)

        # 消息显示区域
        self.log_edit = QTextEdit()
        self.log_edit.setReadOnly(True)
        self.log_edit.append("客户端已启动，准备发送请求...")
        main_layout.addWidget(self.log_edit)

        # 输入区域
        input_label = QLabel("请输入要发送的消息:")
        main_layout.addWidget(input_label)

        input_layout = QHBoxLayout()
        self.message_input = QLineEdit()
        self.message_input.setPlaceholderText("输入消息内容...")
        self.send_btn = QPushButton("发送 Ping 请求")
        self.send_btn.clicked.connect(self.send_request)

        input_layout.addWidget(self.message_input)
        input_layout.addWidget(self.send_btn)
        main_layout.addLayout(input_layout)

        # 状态标签
        self.status_label = QLabel("状态: 就绪")
        self.status_label.setStyleSheet("color: green;")
        main_layout.addWidget(self.status_label)

    def send_request(self):
        """发送gRPC请求到服务端"""
        message = self.message_input.text().strip()
        if not message:
            QMessageBox.warning(self, "输入错误", "请输入要发送的消息")
            return

        # 更新状态
        self.status_label.setText("状态: 正在发送请求...")
        self.status_label.setStyleSheet("color: blue;")
        self.send_btn.setEnabled(False)

        # 记录发送的消息
        self.log_edit.append(f"发送: {message}")

        # 在后台线程中处理gRPC通信
        self.grpc_worker = GRPCWorker(self.server_ip, self.server_port, message)
        self.grpc_worker.response_received.connect(self.on_response)
        self.grpc_worker.error_occurred.connect(self.on_error)
        self.grpc_worker.finished.connect(self.on_worker_finished)
        self.grpc_worker.start()

    def on_response(self, response):
        """处理收到的响应"""
        self.log_edit.append(response)
        QMessageBox.information(self, "请求成功", response)

    def on_error(self, error_msg):
        """处理通信错误"""
        self.log_edit.append(error_msg)
        QMessageBox.critical(self, "通信错误", error_msg)

    def on_worker_finished(self):
        """工作线程结束后更新UI"""
        self.status_label.setText("状态: 就绪")
        self.status_label.setStyleSheet("color: green;")
        self.send_btn.setEnabled(True)
        self.message_input.clear()

    def closeEvent(self, event):
        """窗口关闭时的清理工作"""
        if self.grpc_worker and self.grpc_worker.isRunning():
            self.grpc_worker.stop()
            self.grpc_worker.wait()
        event.accept()


if __name__ == '__main__':
    # 确保中文正常显示
    import matplotlib

    matplotlib.rcParams["font.family"] = ["SimHei", "WenQuanYi Micro Hei", "Heiti TC"]

    app = QApplication(sys.argv)

    # 显示连接设置对话框
    setup_dialog = ConnectionSetupDialog()
    if setup_dialog.exec_() == ConnectionSetupDialog.Accepted:
        # 显示主客户端窗口
        window = GRPCClientWindow(setup_dialog.ip, setup_dialog.port)
        window.show()
        sys.exit(app.exec_())
