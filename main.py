# 從 PyQt6 匯入 UI 元件、圖像處理、核心功能模組
from PyQt6 import QtWidgets, QtGui, QtCore

# 匯入由 Qt Designer 產生的 UI 介面類別
from fristQT import Ui_MainWindow

# 匯入系統模組（用於程式退出等操作）
import sys

# 匯入 OpenCV 影像處理模組
import cv2


# 定義背景工作執行緒類別，繼承自 QThread，用來在背景擷取攝影機畫面
class myWorker(QtCore.QThread):
    # 定義信號：當有新的 QImage 畫面時發送給主執行緒更新 UI
    change_pixmap__signal = QtCore.pyqtSignal(QtGui.QImage)
    # 定義信號：當偵測到人臉時發送偵測到的人數（int）
    face_detected = QtCore.pyqtSignal(int)

    # 建構子：初始化執行緒
    def __init__(self):
        # 呼叫父類別 QThread 的建構子
        super().__init__()
        # 設定執行旗標為 True，控制迴圈是否持續執行
        self.running = True

    # 執行緒啟動後自動執行的方法（主要邏輯）
    def run(self):
        # 開啟預設攝影機（編號 0）
        cap = cv2.VideoCapture(0)
        # 載入 OpenCV 內建的 Haar Cascade 正面人臉偵測模型
        face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )

        # 持續擷取畫面，直到 running 被設為 False
        while self.running:
            # 從攝影機讀取一幀畫面，ret 為是否成功，frame 為影像資料
            ret, frame = cap.read()
            # 如果成功讀取到畫面
            if ret:
                # 將彩色影像（BGR）轉換為灰階影像，Haar Cascade 需要灰階輸入
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                # 執行人臉偵測，回傳所有偵測到的人臉座標 [(x, y, w, h), ...]
                # scaleFactor=1.1  : 每次縮小影像 10%，逐步搜尋不同大小的人臉
                # minNeighbors=5   : 至少要有 5 個鄰近矩形才認定為人臉（降低誤判）
                # minSize=(30, 30) : 忽略小於 30x30 像素的偵測結果
                faces = face_cascade.detectMultiScale(
                    gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
                )

                # 逐一走訪每個偵測到的人臉，取出左上角座標 (x, y) 與寬高 (w, h)
                for x, y, w, h in faces:
                    # 在原始彩色影像上畫出綠色矩形框，線條寬度為 2
                    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
                    # 在矩形框上方 10 像素處寫上 "Face Tracking" 提示文字
                    cv2.putText(
                        frame,  # 要繪製的影像
                        "Face Tracking",  # 顯示的文字內容
                        (x, y - 10),  # 文字位置（框的左上方）
                        cv2.FONT_HERSHEY_SIMPLEX,  # 字體樣式
                        0.6,  # 字體大小
                        (0, 255, 0),  # 文字顏色（綠色）
                        2,  # 文字線條粗細
                    )

                # 將 OpenCV 的 BGR 格式轉換為 RGB 格式，因為 Qt 使用 RGB 顯示
                display_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                # 取得影像的高度 h、寬度 w、通道數 ch（RGB 為 3）
                h, w, ch = display_rgb.shape
                # 計算每一行像素所佔的位元組數（寬度 × 通道數）
                bytes_per_line = ch * w
                # 將 numpy 陣列轉換為 Qt 可辨識的 QImage 物件
                qt_img = QtGui.QImage(
                    display_rgb.tobytes(),  # 將影像資料轉為 bytes
                    w,  # 影像寬度
                    h,  # 影像高度
                    bytes_per_line,  # 每行位元組數
                    QtGui.QImage.Format.Format_RGB888,  # 指定為 RGB888 格式
                )
                # 透過信號將 QImage 發送給主執行緒，觸發 UI 更新
                self.change_pixmap__signal.emit(qt_img)
                # 透過信號將偵測到的人臉數量發送給主執行緒，更新 label 顯示
                self.face_detected.emit(len(faces))

        # 迴圈結束後，釋放攝影機資源
        cap.release()

    # 停止執行緒的方法
    def stop(self):
        # 將執行旗標設為 False，讓 while 迴圈結束
        self.running = False
        # 等待執行緒安全結束後再返回
        self.wait()


# 定義主視窗類別，同時繼承 UI 介面與 QMainWindow
class mainPython(Ui_MainWindow, QtWidgets.QMainWindow):
    # 建構子：初始化主視窗
    def __init__(self):
        # 呼叫父類別的建構子
        super().__init__()
        # 建立 UI 介面實例
        self.ui = Ui_MainWindow()
        # 將 UI 元件載入到主視窗上
        self.ui.setupUi(self)
        # 將按鈕的點擊事件連接到 handle_clicked 方法
        self.ui.pushButton.clicked.connect(self.handle_clicked)
        # 設定 label 的初始文字為 "hello"
        self.ui.label.setText("hello")
        # 建立背景工作執行緒實例
        self.worker = myWorker()
        # 將執行緒的影像信號連接到 UpdatePython 方法，收到新畫面時更新 UI
        self.worker.change_pixmap__signal.connect(self.UpdatePython)
        # 將執行緒的人臉數量信號連接到 UpdateFaceCount 方法，更新 label 顯示人數
        self.worker.face_detected.connect(self.UpdateFaceCount)
        # 啟動背景執行緒，開始擷取攝影機畫面
        self.worker.start()

    # 接收攝影機畫面並更新到 UI 的 label_2 上
    def UpdatePython(self, val):
        # 將 QImage 轉換為 QPixmap（Qt 用來顯示圖片的格式）
        pixmap = QtGui.QPixmap.fromImage(val)
        # 將圖片縮放至 label_2 的大小，並保持原始比例不變形
        pixmap = pixmap.scaled(
            self.ui.label_2.width(),  # label_2 的寬度
            self.ui.label_2.height(),  # label_2 的高度
            QtCore.Qt.AspectRatioMode.KeepAspectRatio,  # 維持長寬比
        )
        # 將縮放後的圖片設定到 label_2 上顯示
        self.ui.label_2.setPixmap(pixmap)

    # 接收人臉數量並更新到 UI 的 label 上
    def UpdateFaceCount(self, count):
        # 將偵測到的人臉數量顯示在 label 上
        self.ui.label.setText(f"偵測到 {count} 張人臉")

    # 按鈕點擊事件的處理方法
    def handle_clicked(self):
        # 在終端機印出 "clicked" 訊息
        print("clicked")
        # 在 textEdit 元件上顯示 "clicked" 文字（需透過 self.ui 存取）
        self.ui.textEdit.setText("clicked")

    # 視窗關閉事件：確保背景執行緒安全停止後再關閉視窗
    def closeEvent(self, a0):
        # 停止背景工作執行緒（設定 running=False 並等待結束）
        self.worker.stop()
        # 接受關閉事件，讓視窗正常關閉
        a0.accept()


# 程式進入點：只有直接執行此檔案時才會執行以下程式碼
if __name__ == "__main__":
    # 建立 Qt 應用程式實例，傳入命令列參數
    app = QtWidgets.QApplication(sys.argv)
    # 建立主視窗實例
    window = mainPython()
    # 顯示主視窗
    window.show()
    # 進入 Qt 事件迴圈，程式結束時回傳結束碼給系統
    sys.exit(app.exec())
