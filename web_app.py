from flask import Flask, jsonify, render_template, send_file
import psutil
import platform
from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__)

# Previous network readings
network = psutil.net_io_counters()
previous_sent = network.bytes_sent
previous_recv = network.bytes_recv


def get_disk():
    disk_path = "C:\\" if platform.system() == "Windows" else "/"
    return psutil.disk_usage(disk_path)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/stats")
def system_stats():
    global previous_sent, previous_recv

    cpu = psutil.cpu_percent(interval=0.5)
    memory = psutil.virtual_memory()
    disk = get_disk()

    network = psutil.net_io_counters()

    upload = round(
        (network.bytes_sent - previous_sent) / (1024 ** 2), 3
    )
    download = round(
        (network.bytes_recv - previous_recv) / (1024 ** 2), 3
    )

    previous_sent = network.bytes_sent
    previous_recv = network.bytes_recv

    # Top 10 running processes
    processes = []

    for process in psutil.process_iter(
        ["pid", "name", "memory_percent"]
    ):
        try:
            info = process.info

            processes.append({
                "pid": info["pid"],
                "name": info["name"] or "Unknown",
                "memory": round(info["memory_percent"] or 0, 2),
                "cpu": round(process.cpu_percent(interval=None), 2)
            })

        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    processes.sort(
        key=lambda x: x["memory"],
        reverse=True
    )

    data = {
        "cpu": cpu,
        "ram": memory.percent,
        "disk": disk.percent,
        "total_ram": round(memory.total / (1024 ** 3), 2),
        "used_ram": round(memory.used / (1024 ** 3), 2),
        "upload": upload,
        "download": download,
        "system": platform.system(),
        "processor": platform.processor(),
        "time": datetime.now().strftime("%H:%M:%S"),
        "processes": processes[:10]
    }

    return jsonify(data)


@app.route("/download-report")
def download_report():

    cpu = psutil.cpu_percent(interval=0.5)
    memory = psutil.virtual_memory()
    disk = get_disk()
    network = psutil.net_io_counters()

    buffer = BytesIO()

    pdf = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        title="System Monitoring Report"
    )

    styles = getSampleStyleSheet()
    elements = []

    elements.append(
        Paragraph("SYSTEM MONITORING WITH AI", styles["Title"])
    )

    elements.append(Spacer(1, 20))

    elements.append(
        Paragraph("System Performance Report", styles["Heading2"])
    )

    elements.append(Spacer(1, 15))

    report_data = [
        ["Metric", "Current Value"],
        ["CPU Usage", f"{cpu}%"],
        ["RAM Usage", f"{memory.percent}%"],
        ["Total RAM", f"{memory.total / (1024 ** 3):.2f} GB"],
        ["Used RAM", f"{memory.used / (1024 ** 3):.2f} GB"],
        ["Disk Usage", f"{disk.percent}%"],
        ["Network Upload", f"{network.bytes_sent / (1024 ** 2):.2f} MB"],
        ["Network Download", f"{network.bytes_recv / (1024 ** 2):.2f} MB"],
        ["Operating System", platform.system()],
        ["Processor", platform.processor()],
        ["Report Date", datetime.now().strftime("%d-%m-%Y %H:%M:%S")]
    ]

    table = Table(report_data, colWidths=[220, 220])

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 1, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 10),
        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
    ]))

    elements.append(table)

    pdf.build(elements)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="System_Monitoring_Report.pdf",
        mimetype="application/pdf"
    )


if __name__ == "__main__":
    app.run(debug=True)