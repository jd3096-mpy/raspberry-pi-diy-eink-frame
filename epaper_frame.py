import os
import time
from shutil import copyfile
from PIL import Image
import spidev
import RPi.GPIO

#--------------------------7寸 e6 800x480 墨水屏驱动---------------------------------

EPD_WIDTH = 800
EPD_HEIGHT = 480

class EPD:
    def __init__(self):
        self.spi = spidev.SpiDev(0,0)
        self.spi.max_speed_hz = 1000000

        self.reset_pin = 17
        self.dc_pin = 25
        self.busy_pin = 24
        self.cs_pin = 26

        self.GPIO = RPi.GPIO
        self.GPIO.setmode(self.GPIO.BCM)
        self.GPIO.setwarnings(False)

        self.GPIO.setup(self.reset_pin,   self.GPIO.OUT)
        self.GPIO.setup(self.dc_pin,      self.GPIO.OUT)
        self.GPIO.setup(self.cs_pin,      self.GPIO.OUT)
        self.GPIO.setup(self.busy_pin,    self.GPIO.IN)

        self.width = EPD_WIDTH
        self.height = EPD_HEIGHT

    def digital_write(self, pin, value):
        self.GPIO.output(pin, value)

    def digital_read(self, pin):
        return self.GPIO.input(pin)

    def reset(self):
        self.digital_write(self.reset_pin,self.GPIO.HIGH)
        time.sleep(0.02)
        self.digital_write(self.reset_pin,self.GPIO.LOW) 
        time.sleep(0.002)
        self.digital_write(self.reset_pin,self.GPIO.HIGH)
        time.sleep(0.02)

    def send_command(self, command):
        self.digital_write(self.dc_pin,self.GPIO.LOW)   
        self.digital_write(self.cs_pin,self.GPIO.LOW)
        self.spi.xfer2(command.to_bytes(1,'big'))
        self.digital_write(self.cs_pin,self.GPIO.HIGH)

    def send_data(self, data):
        self.digital_write(self.dc_pin,self.GPIO.HIGH) 
        self.digital_write(self.cs_pin,self.GPIO.LOW)
        self.spi.xfer2(data.to_bytes(1,'big'))
        self.digital_write(self.cs_pin,self.GPIO.HIGH)

    def send_data2(self, data):
        MAX_SPI_CHUNK = 4096
        self.digital_write(self.dc_pin,self.GPIO.HIGH) 
        self.digital_write(self.cs_pin,self.GPIO.LOW)
        for i in range(0, len(data), MAX_SPI_CHUNK):
            chunk = data[i:i + MAX_SPI_CHUNK]
            self.spi.xfer2(chunk)
        self.digital_write(self.cs_pin,self.GPIO.HIGH)

    def ReadBusyH(self):
        while self.digital_read(self.busy_pin) == 0:
            time.sleep(0.005)

    def TurnOnDisplay(self):
        self.send_command(0x04)
        self.ReadBusyH()
        self.send_command(0x12)
        self.send_data(0x00)
        self.ReadBusyH()
        self.send_command(0x02)
        self.send_data(0x00)
        self.ReadBusyH()

    def init(self):
        self.reset()
        self.ReadBusyH()
        time.sleep(0.03)
        self.send_command(0xAA)   
        self.send_data(0x49)
        self.send_data(0x55)
        self.send_data(0x20)
        self.send_data(0x08)
        self.send_data(0x09)
        self.send_data(0x18)
        self.send_command(0x01)
        self.send_data(0x3F)
        self.send_command(0x00)  
        self.send_data(0x5F)
        self.send_data(0x69)
        self.send_command(0x03)
        self.send_data(0x00)
        self.send_data(0x54)
        self.send_data(0x00)
        self.send_data(0x44) 
        self.send_command(0x05)
        self.send_data(0x40)
        self.send_data(0x1F)
        self.send_data(0x1F)
        self.send_data(0x2C)
        self.send_command(0x06)
        self.send_data(0x6F)
        self.send_data(0x1F)
        self.send_data(0x17)
        self.send_data(0x49)
        self.send_command(0x08)
        self.send_data(0x6F)
        self.send_data(0x1F)
        self.send_data(0x1F)
        self.send_data(0x22)
        self.send_command(0x30)
        self.send_data(0x03)
        self.send_command(0x50)
        self.send_data(0x3F)
        self.send_command(0x60)
        self.send_data(0x02)
        self.send_data(0x00)
        self.send_command(0x61)
        self.send_data(0x03)
        self.send_data(0x20)
        self.send_data(0x01) 
        self.send_data(0xE0)
        self.send_command(0x84)
        self.send_data(0x01)
        self.send_command(0xE3)
        self.send_data(0x2F)
        self.send_command(0x04)
        self.ReadBusyH()

    def show(self, buffer):
        self.send_command(0x10)
        self.send_data2(buffer)
        self.TurnOnDisplay()

    def sleep(self):
        self.send_command(0x07)
        self.send_data(0xA5)

#----------------------------工具函数---------------------------------

def resize_and_crop_center(input_path, target_width=EPD_WIDTH, target_height=EPD_HEIGHT):
    img = Image.open(input_path)
    src_width, src_height = img.size
    target_ratio = target_width / target_height
    src_ratio = src_width / src_height

    if src_ratio > target_ratio:
        new_height = target_height
        new_width = int(new_height * src_ratio)
    else:
        new_width = target_width
        new_height = int(new_width / src_ratio)

    img = img.resize((new_width, new_height), Image.LANCZOS)

    left = (new_width - target_width) // 2
    top = (new_height - target_height) // 2
    right = left + target_width
    bottom = top + target_height

    return img.crop((left, top, right, bottom))

def doudong_buffer(image):
    pal_image = Image.new("P", (1,1))
    pal_image.putpalette( (0,0,0, 255,255,255, 255,255,0, 255,0,0, 0,0,0, 0,0,255, 0,255,0) + (0,0,0)*249 )
    image_7color = image.convert("RGB").quantize(palette=pal_image)
    buf_7color = bytearray(image_7color.tobytes('raw'))
    buf = [0x00] * int(image_7color.size[0] * image_7color.size[1] / 2)
    idx = 0
    for i in range(0, len(buf_7color), 2):
        buf[idx] = (buf_7color[i] << 4) + buf_7color[i+1]
        idx += 1
    return buf
  

def display_image(file_path="ai.jpg"):
    epd = EPD()
    epd.init()
    img = resize_and_crop_center(file_path)
    buf = doudong_buffer(img)
    epd.show(buf)
    epd.sleep()
    print('done')



def display_image(path):
    epd = EPD()
    epd.init()
    img = resize_and_crop_center(path)
    buf = doudong_buffer(img)
    epd.show(buf)
    epd.sleep()
    print('done')
    print(f"[调用 display_image] 显示图片: {path}")


# ================== Raspberry Pi E-Ink Photo Frame Server ==================

from flask import Flask, request
import os
import threading

UPLOAD_FOLDER = "/home/pi/printouts/"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


def make_success_page(filename):
    return f"""
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>电子相框已更新</title>
<style>
body {{
    margin:0;
    background:#efe9df;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial;
    display:flex;
    justify-content:center;
    align-items:center;
    height:100vh;
}}
.card {{
    background:#fff;
    padding:28px 22px;
    border-radius:16px;
    width:90%;
    max-width:420px;
    box-shadow:0 6px 20px rgba(0,0,0,.15);
    text-align:center;
}}
.icon {{
    font-size:3rem;
}}
h2 {{
    margin:12px 0;
    font-size:1.6rem;
}}
p {{
    font-size:1.05rem;
    color:#555;
    line-height:1.5;
}}
.file {{
    margin-top:14px;
    padding:10px;
    background:#f3efe9;
    border-radius:10px;
    font-size:.95rem;
    word-break:break-all;
}}
a {{
    display:inline-block;
    margin-top:18px;
    font-size:1.1rem;
    color:#8b6f47;
    text-decoration:none;
}}
</style>
</head>
<body>
<div class="card">
    <div class="icon">🖼️</div>
    <h2>电子相框已更新</h2>
    <p>图片已发送到树莓派，<br>墨水屏正在刷新显示。</p>
    <div class="file">{filename}</div>
    <a href="/">上传下一张</a>
</div>
</body>
</html>
"""


# ================== 主页面 ==================
html = """
<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>墨水屏电子相框</title>

<style>
body {
    margin:0;
    background:#efe9df;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial;
    display:flex;
    justify-content:center;
    align-items:center;
    height:100vh;
}
.container {
    background:#fff;
    padding:18px;
    border-radius:16px;
    width:95%;
    max-width:420px;
    box-shadow:0 6px 20px rgba(0,0,0,.15);
}
h2 {
    text-align:center;
    margin:6px 0;
}
.desc {
    text-align:center;
    font-size:.95rem;
    color:#555;
    line-height:1.5;
}
input[type=file] {
    margin-top:12px;
    width:100%;
}
canvas {
    margin-top:12px;
    width:100%;
    background:#e6dccf;
    border-radius:10px;
    touch-action:none;
}
.btn {
    margin-top:14px;
    padding:12px;
    width:100%;
    font-size:1.1rem;
    border:none;
    border-radius:12px;
    background:#8b6f47;
    color:#fff;
}
.btn:disabled {
    background:#bfae99;
}
.progress-box {
    margin-top:12px;
    display:none;
}
.progress-bar {
    height:12px;
    background:#d6c9b8;
    border-radius:8px;
    overflow:hidden;
}
.progress {
    height:100%;
    width:0%;
    background:#8b6f47;
}
.progress-text {
    margin-top:6px;
    font-size:.95rem;
    text-align:center;
}
</style>
</head>

<body>
<div class="container">
    <h2>墨水屏电子相框</h2>
    <div class="desc">
        选择照片后，拖动或缩放图片，<br>
        调整为你希望在墨水屏上显示的区域。
    </div>

    <input type="file" id="fileInput" accept="image/*">
    <canvas id="canvas"></canvas>

    <button class="btn" id="uploadBtn">裁剪并更新相框</button>

    <div class="progress-box" id="progressBox">
        <div class="progress-bar">
            <div class="progress" id="progress"></div>
        </div>
        <div class="progress-text" id="progressText">上传中…</div>
    </div>
</div>

<script>
const canvas = document.getElementById("canvas");
const ctx = canvas.getContext("2d");

const CROP_W = 800;
const CROP_H = 480;
canvas.width = CROP_W;
canvas.height = CROP_H;

let img = new Image();
let scale = 1;
let offsetX = 0;
let offsetY = 0;
let dragging = false;
let lastX = 0;
let lastY = 0;
let lastDist = 0;
let originalFilename = "";

function draw() {
    ctx.fillStyle = "#e6dccf";
    ctx.fillRect(0,0,CROP_W,CROP_H);

    if (!img.src) return;

    ctx.save();
    ctx.translate(offsetX, offsetY);
    ctx.scale(scale, scale);
    ctx.drawImage(img, 0, 0);
    ctx.restore();

    ctx.strokeStyle = "#bfae99";
    ctx.lineWidth = 2;
    ctx.strokeRect(0,0,CROP_W,CROP_H);
}

fileInput.onchange = e => {
    const file = e.target.files[0];
    if (!file) return;

    originalFilename = file.name;

    const r = new FileReader();
    r.onload = () => {
        img.onload = () => {
            scale = Math.max(CROP_W/img.width, CROP_H/img.height);
            offsetX = (CROP_W - img.width*scale)/2;
            offsetY = (CROP_H - img.height*scale)/2;
            draw();
        };
        img.src = r.result;
    };
    r.readAsDataURL(file);
};

/* ===== 拖拽 & 缩放（与之前一致） ===== */
canvas.addEventListener("mousedown", e => {
    dragging = true;
    lastX = e.clientX;
    lastY = e.clientY;
});
window.addEventListener("mouseup", () => dragging = false);
window.addEventListener("mousemove", e => {
    if (!dragging) return;
    offsetX += e.clientX - lastX;
    offsetY += e.clientY - lastY;
    lastX = e.clientX;
    lastY = e.clientY;
    draw();
});
canvas.addEventListener("wheel", e => {
    e.preventDefault();
    scale *= e.deltaY > 0 ? 0.9 : 1.1;
    draw();
});

/* ===== 触摸 ===== */
canvas.addEventListener("touchstart", e => {
    e.preventDefault();
    if (e.touches.length === 1) {
        dragging = true;
        lastX = e.touches[0].clientX;
        lastY = e.touches[0].clientY;
    }
    if (e.touches.length === 2) {
        lastDist = Math.hypot(
            e.touches[0].clientX - e.touches[1].clientX,
            e.touches[0].clientY - e.touches[1].clientY
        );
    }
}, {passive:false});

canvas.addEventListener("touchmove", e => {
    e.preventDefault();
    if (e.touches.length === 1 && dragging) {
        const x = e.touches[0].clientX;
        const y = e.touches[0].clientY;
        offsetX += x - lastX;
        offsetY += y - lastY;
        lastX = x;
        lastY = y;
    }
    if (e.touches.length === 2) {
        const d = Math.hypot(
            e.touches[0].clientX - e.touches[1].clientX,
            e.touches[0].clientY - e.touches[1].clientY
        );
        scale *= d / lastDist;
        lastDist = d;
    }
    draw();
}, {passive:false});

canvas.addEventListener("touchend", () => dragging = false);

/* ===== 上传 ===== */
uploadBtn.onclick = () => {
    const dataURL = canvas.toDataURL("image/png");
    const bin = atob(dataURL.split(',')[1]);
    const buf = new Uint8Array(bin.length);
    for (let i=0;i<bin.length;i++) buf[i]=bin.charCodeAt(i);
    const blob = new Blob([buf], {type:"image/png"});

    const fd = new FormData();
    fd.append("file", blob, originalFilename || "image.png");
    fd.append("filename", originalFilename);

    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/", true);

    progressBox.style.display = "block";
    uploadBtn.disabled = true;

    xhr.upload.onprogress = e => {
        if (e.lengthComputable) {
            const p = Math.round(e.loaded / e.total * 100);
            progress.style.width = p + "%";
            progressText.innerText = "上传中 " + p + "%";
        }
    };

    xhr.onload = () => {
        if (xhr.status === 200) {
            document.body.innerHTML = xhr.responseText;
        }
    };

    xhr.send(fd);
};
</script>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        file = request.files.get("file")
        filename = request.form.get("filename") or file.filename
        path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(path)
        threading.Thread(target=display_image, args=(path,)).start()
        return make_success_page(filename)
    return html


app.run(host="0.0.0.0", port=3096)


