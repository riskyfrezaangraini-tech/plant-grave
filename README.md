# 🚀 Proyek AIoT: Smart Grapevine Disease Monitoring & Treatment System
**Tantangan AIoT 2026: "Dari Layar ke Dunia Nyata: Ketika AI Mengendalikan Perangkat Fisik"**

Sistem ini mengintegrasikan model Deep Learning (CNN MobileNetV2) pengklasifikasi penyakit tanaman anggur dengan sirkuit fisik berbasis **NodeMCU ESP8266/ESP32**, **Modul Relay 4-Channel**, **Layar I2C OLED**, **Active Buzzer**, dan **Tombol Manual Override**. 

Sistem ini berjalan dalam arsitektur **Direct Serial Control (Opsi A)** yang responsif secara real-time. Ketika daun tanaman anggur dihadapkan ke webcam, sistem akan mengidentifikasi kondisi daun, menyaring noise (debounce), menginstruksikan NodeMCU secara otomatis untuk mengaktifkan relay/katup penyemprot fungisida spesifik, memperbarui tampilan layar OLED, menyuarakan notifikasi (Text-to-Speech), dan mencatat riwayat deteksi ke halaman Web Dashboard lokal secara real-time.

---

## 🗺️ 1. Diagram Skematik & Perkabelan (Wiring)

Diagram skematik lengkap dan rapi telah disimpan di berkas:
👉 **[schematic.png](file:///c:/Users/ASUS/Downloads/datagrape_submission/aiot_system/schematic.png)** *(Catatan: Gambar ini dibuat secara programatis ketika Anda pertama kali menjalankan aplikasi Python).*

### 🔌 Tabel Perkabelan Fisik (Wiring Connection)

| Komponen | Pin Komponen | Pin NodeMCU (ESP8266) | Pin ESP32 (Opsional) | Keterangan / Deskripsi |
| :--- | :--- | :--- | :--- | :--- |
| **Layar OLED SSD1306** | VCC | 3V3 | 3V3 | Sumber daya OLED (3.3V) |
| | GND | GND | GND | Ground Bersama |
| | SCL | D1 (GPIO 5) | GPIO 22 | Jalur Clock I2C |
| | SDA | D2 (GPIO 4) | GPIO 21 | Jalur Data I2C |
| **Active Buzzer** | VCC (+) | D7 (GPIO 13) | GPIO 18 | Dikontrol Active HIGH oleh Pin Data |
| | GND (-) | GND | GND | Ground Bersama |
| **Push Button** | PIN (Leg 1) | D0 (GPIO 16) | GPIO 17 | Mode Input Pullup (Ditekan = LOW) |
| | GND (Leg 2) | GND | GND | Ground Bersama |
| **Relay 4-Channel** | VCC | VU / VIN (5V) | VIN (5V) | Sumber daya modul relay (5V dari USB) |
| | GND | GND | GND | Ground Bersama |
| | IN1 | D3 (GPIO 0) | GPIO 23 | Kendali Relay 1: **Black Rot** (Fungisida A) |
| | IN2 | D4 (GPIO 2) | GPIO 22 (atau 2) | Kendali Relay 2: **ESCA** (Fungisida B) |
| | IN3 | D5 (GPIO 14) | GPIO 21 (atau 21) | Kendali Relay 3: **Healthy** (Irrigation/LED) |
| | IN4 | D6 (GPIO 12) | GPIO 19 | Kendali Relay 4: **Leaf Blight** (Fungisida C) |

⚠️ **Safety First:** Jangan gunakan listrik rumah tangga PLN 220V untuk demonstrasi! Gunakan lampu LED 5V/Lampu DC kecil bertegangan rendah (5V-12V) pada output relay untuk mensimulasikan aktuator penyemprot fungisida.

---

## 🛠️ 2. Persiapan & Instalasi

### 💻 A. Sisi Laptop (Python)
Gunakan command prompt/terminal di folder proyek ini dan jalankan perintah berikut untuk menginstal semua pustaka pendukung:

```bash
pip install opencv-python numpy pyserial flask pyttsx3 requests tensorflow
```

*Catatan:*
- Jika laptop Anda lambat saat memuat TensorFlow utuh, Anda bisa menggunakan `tflite_runtime` yang jauh lebih ringan.
- Jika pustaka `pyserial` atau `pyttsx3` tidak terpasang, aplikasi Python akan secara otomatis masuk ke **Simulation Mode (Mode Simulasi)** sehingga Anda tetap bisa menguji Webcam dan Web Dashboard di laptop tanpa hardware.

### 🔌 B. Sisi NodeMCU (Arduino IDE)
1. Buka Arduino IDE.
2. Buka Menu **Tools -> Manage Libraries...**
3. Cari dan instal pustaka berikut:
   - **Adafruit SSD1306**
   - **Adafruit GFX Library**
4. Buka berkas [nodemcu_controller.ino](file:///c:/Users/ASUS/Downloads/datagrape_submission/aiot_system/nodemcu_controller/nodemcu_controller.ino) di Arduino IDE.
5. Hubungkan NodeMCU ke laptop dengan kabel data micro USB.
6. Pilih board Anda (**NodeMCU 1.0 ESP-12E Module** atau **ESP32 Dev Module**) dan pilih Port COM yang sesuai.
7. Klik tombol **Upload**.

---

## 🏃 3. Cara Menjalankan Sistem

1. Hubungkan rangkaian NodeMCU yang sudah diprogram ke port USB laptop.
2. Jalankan aplikasi Python utama dengan mengeksekusi perintah berikut:
   ```bash
   python aiot_system/aiot_app.py
   ```
3. Sistem akan secara otomatis:
   - Mendeteksi Port COM yang aktif dan menghubungkan koneksi Serial ke NodeMCU.
   - Menghasilkan diagram skematik [schematic.png](file:///c:/Users/ASUS/Downloads/datagrape_submission/aiot_system/schematic.png) jika belum ada.
   - Memulai webcam laptop secara real-time.
   - Mengaktifkan Web Dashboard lokal di alamat **`http://localhost:5000`**.
   - Menyuarakan konfirmasi suara penyambungan lewat speaker laptop.
4. Buka browser Anda (Google Chrome/Edge) dan akses **`http://localhost:5000`** untuk melihat panel monitor visual yang cantik.

---

## 💡 4. Fitur Cerdas & Level Pencapaian

Sistem ini dirancang secara profesional dengan fitur-fitur tangguh yang melampaui prototipe biasa:

*   **⭐ Level Silver (Aksi Fisik, OLED & Buzzer):**
    *   **Layar OLED SSD1306** menampilkan status mode sistem (AI vs Manual), kelas penyakit terdeteksi, nilai akurasi (%), dan status saklar relay 1-4 secara langsung.
    *   **Active Buzzer** menghasilkan pola nada beep yang berbeda berdasarkan kategori penyakit yang terdeteksi untuk sinyal peringatan suara di lapangan.
    *   **Manual Cycle Push-Button** pada pin D0 bertindak sebagai *Manual Override*. Jika ditekan, sistem beralih dari mode AI otomatis ke kendali manual untuk menyalakan/mematikan relay secara bergiliran.
*   **⭐⭐ Level Gold (Web Dashboard & Debounce Logic):**
    *   **Dashboard Visual Premium:** Dibangun menggunakan Flask dengan desain dark-mode yang elegan, menampilkan live feed kamera dengan overlay HUD, indikator LED menyala untuk status relay, serta tabel riwayat log deteksi yang diupdate otomatis via AJAX.
    *   **Debounce Logic:** Mengimplementasikan jendela buffer 5 frame. Penyakit hanya akan memicu perpindahan relay jika terdeteksi minimal 4 kali dalam 5 frame terakhir secara berurutan. Ini menstabilkan sistem dan menghindari relay bergetar/flickering.
    *   **State Change Detection:** Python hanya mengirimkan sinyal ke serial jika terjadi perubahan status daun yang stabil (misalnya dari Sehat berubah menjadi Black Rot). Ini mencegah buffer serial penuh dan membuat pengiriman data sangat efisien.
    *   **CSV Logger:** Menyimpan semua data riwayat deteksi ke berkas [detection_history.csv](file:///c:/Users/ASUS/Downloads/datagrape_submission/aiot_system/detection_history.csv) secara otomatis untuk audit berkala.
*   **⭐⭐⭐ Level Platinum (Multi-Relay Automation & Voice TTS):**
    *   **Text-to-Speech (TTS) Engine:** Laptop Anda akan membacakan diagnosis penyakit daun anggur secara lisan melalui speaker latar belakang saat kondisi daun berubah (misal: *"Warning. Black Rot disease detected. Activating treatment system"*).
    *   **Multi-Relay Automation:** Pintu relay 1, 2, dan 4 secara otomatis mengendalikan katup pompa fungisida kimia yang berbeda tergantung jenis infeksi jamur yang menyerang daun tanaman anggur, sedangkan relay 3 menyalakan indikator hijau/pompa air pengairan biasa saat tanaman sehat.

---

## 📊 5. Panduan Demonstrasi Video (Maksimal 3 Menit)

Gunakan perekam layar (seperti OBS Studio) atau kamera handphone untuk membuat video demonstrasi dengan durasi maksimal 3 menit yang memperlihatkan:

1.  **Inferensi Model di Laptop (30 Detik):** Tampilkan aplikasi berjalan, jendela preview webcam mendeteksi gambar daun anggur sehat/sakit, dan tunjukkan Web Dashboard di browser `http://localhost:5000` merespons secara real-time.
2.  **Perangkat Fisik Nyata (30 Detik):** Perlihatkan rakitan fisik NodeMCU, OLED Display, Buzzer, dan Modul Relay yang terhubung dengan rapi ke lampu LED indikator.
3.  **Momen Sihir AIoT (1.5 Menit):**
    *   Dekatkan gambar daun anggur **Healthy (Sehat)** ke webcam -> Terdengar asisten suara berkata *"Leaf is healthy"* -> Layar OLED menampilkan `STATUS: HEALTHY` -> Relay 3 menyala (LED Hijau hidup) -> Buzzer berbunyi beep sekali pendek.
    *   Ganti dengan gambar daun daun terkena **Black Rot** -> Terdengar asisten suara berkata *"Warning. Black Rot disease detected..."* -> Layar OLED beralih ke `WARN: BLACK ROT` -> Relay 1 menyala secara otomatis (LED Merah hidup) -> Buzzer berbunyi beep cepat ganda.
    *   Demonstrasikan perpindahan ke kelas lainnya (**ESCA** atau **Leaf Blight**) untuk menunjukkan relay yang aktif berpindah ke port lainnya secara cerdas.
    *   Tekan **Push-Button fisik** di NodeMCU -> Mode sirkuit berubah menjadi **Manual Override** -> Tunjukkan relay menyala berurutan secara manual bebas dari pengaruh kamera laptop.
