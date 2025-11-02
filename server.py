from flask import Flask, request, send_from_directory, jsonify, render_template_string, send_file
import os, zipfile, io
from werkzeug.utils import secure_filename

app = Flask(__name__)
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)  # إنشاء مجلد الرفع لو مش موجود

HTML = """
<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>🔥 مشاركة الملفات</title>
<link href="https://fonts.googleapis.com/css2?family=Cairo:wght@400;700&display=swap" rel="stylesheet">
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
<style>
:root{--g1:#4f46e5;--g2:#7c3aed;}
body{min-height:100vh;background:linear-gradient(135deg,var(--g1),var(--g2));display:flex;align-items:center;justify-content:center;font-family:'Cairo',sans-serif;color:#333}
.app{background:#fff;border-radius:20px;box-shadow:0 10px 30px rgba(0,0,0,.2);width:min(900px,95vw);overflow:hidden;}
.header{background:linear-gradient(135deg,var(--g1),var(--g2));color:#fff;padding:20px;text-align:center;}
.tabs{display:flex;gap:8px;justify-content:center;margin-top:10px;}
.tab{flex:1;border:none;padding:10px;border-radius:10px;font-weight:bold;cursor:pointer;background:#ddd;color:#000;transition:.3s}
.tab.active{background:#fff;color:#333}
.section{padding:20px;display:none;}
.section.active{display:block;}
.file-item{background:#f9fafb;border:1px solid #e5e7eb;border-radius:8px;padding:8px;margin-bottom:6px;display:flex;justify-content:space-between;align-items:center;}
</style>
</head>
<body>
<div class="app">
  <div class="header">
    <h3>📲 مشاركة الملفات</h3>
    <div class="tabs">
      <button class="tab active" data-id="send">إرسال</button>
      <button class="tab" data-id="receive">استقبال</button>
      <button class="tab" data-id="files">الملفات</button>
    </div>
  </div>

  <div id="send" class="section active">
    <form id="uploadForm">
      <input id="fileInput" type="file" multiple class="form-control mb-3" required>
      <button type="submit" class="btn btn-primary w-100">رفع الملفات</button>
    </form>
    <div id="uploadList" class="mt-3"></div>
  </div>

  <div id="receive" class="section text-center">
    <canvas id="qr" width="200" height="200"></canvas>
    <p class="text-muted small">📱 امسح هذا الكود من الجهاز الآخر</p>
    <button id="copy" class="btn btn-outline-dark btn-sm">📋 نسخ الرابط</button>
  </div>

  <div id="files" class="section">
    <button id="downloadAll" class="btn btn-success w-100 mb-3">⬇️ تحميل جميع الملفات (ZIP)</button>
    <div id="fileList"></div>
  </div>
</div>

<script src="https://cdn.jsdelivr.net/npm/qrcode/build/qrcode.min.js"></script>
<script>
window.addEventListener("load", () => {
    console.log("✅ JavaScript يعمل بشكل سليم");

    const tabs = document.querySelectorAll(".tab");
    const sections = document.querySelectorAll(".section");

    tabs.forEach(btn => {
        btn.onclick = () => {
            tabs.forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            sections.forEach(s => s.classList.remove("active"));
            document.getElementById(btn.dataset.id).classList.add("active");
            if (btn.dataset.id === "files") loadFiles();
        };
    });

    document.getElementById("uploadForm").onsubmit = async e => {
        e.preventDefault();
        const files = [...document.getElementById("fileInput").files];
        if(!files.length){alert("اختر ملفًا أولاً");return;}
        const fd = new FormData();
        for(const file of files){ fd.append("file", file); }
        const r = await fetch("/upload", {method:"POST", body:fd});
        if(r.ok){ alert("✅ تم رفع الملفات"); loadFiles(); document.getElementById("fileInput").value=''; }
    };

    async function loadFiles(){
        const r = await fetch("/files");
        const d = await r.json();
        const box = document.getElementById("fileList");
        box.innerHTML = "";
        if(!d.files.length){box.innerHTML="<p class='text-center text-muted'>لا توجد ملفات حالياً</p>";return;}
        d.files.forEach(f=>{
            const div = document.createElement("div");
            div.className="file-item";
            div.innerHTML = `<span>${f}</span>
            <div>
                <a class='btn btn-sm btn-outline-primary' href='/download/${encodeURIComponent(f)}'>تحميل</a>
                <button class='btn btn-sm btn-outline-danger' onclick="delFile('${f}')">حذف</button>
            </div>`;
            box.appendChild(div);
        });
    }

    window.delFile = async f=>{
        if(!confirm("هل تريد حذف الملف؟"))return;
        await fetch("/delete/"+encodeURIComponent(f),{method:"DELETE"});
        loadFiles();
    }

    document.getElementById("downloadAll").onclick = ()=>window.location="/download_all";

    fetch("/whoami").then(r=>r.json()).then(d=>{
        const base = d.base;
        QRCode.toCanvas(document.getElementById("qr"), base, {width:200});
        document.getElementById("copy").onclick=()=>{
            navigator.clipboard.writeText(base);
            alert("📋 تم نسخ الرابط");
        };
    });

    loadFiles();
});
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/whoami")
def whoami():
    return jsonify({"base": request.host_url})

@app.route("/upload", methods=["POST"])
def upload_file():
    files = request.files.getlist("file")
    for f in files:
        if f.filename:
            filename = secure_filename(f.filename)
            f.save(os.path.join(UPLOAD_FOLDER, filename))
    return jsonify({"msg": "ok"})

@app.route("/files")
def list_files():
    return jsonify({"files": os.listdir(UPLOAD_FOLDER)})

@app.route("/download/<filename>")
def download_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)

@app.route("/download_all")
def download_all():
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zipf:
        for filename in os.listdir(UPLOAD_FOLDER):
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            zipf.write(filepath, filename)
    zip_buffer.seek(0)
    return send_file(zip_buffer, as_attachment=True, download_name="files.zip")

@app.route("/delete/<filename>", methods=["DELETE"])
def delete_file(filename):
    path = os.path.join(UPLOAD_FOLDER, filename)
    if os.path.exists(path):
        os.remove(path)
        return jsonify({"msg": "deleted"})
    return jsonify({"error": "not found"}), 404

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
