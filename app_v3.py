import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import platform
import time
import tempfile
from datetime import datetime
from collections import deque

import psutil
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, Image
from reportlab.lib.styles import getSampleStyleSheet


class SystemMonitor:
    def __init__(self, root):
        self.root = root
        self.root.title("System Monitoring With AI - Version 3.0")
        self.root.geometry("1200x950")
        self.root.minsize(950, 750)
        self.root.configure(bg="#101827")

        self.history = deque(maxlen=30)
        self.cpu_history = deque(maxlen=30)
        self.ram_history = deque(maxlen=30)
        self.disk_history = deque(maxlen=30)
        self.top_processes = []
        self.search_var = tk.StringVar()

        self.previous_net = psutil.net_io_counters()
        self.previous_time = time.time()
        self.last_process_update = 0
        self.running = True

        self.create_interface()
        self.update_system()
        self.root.protocol("WM_DELETE_WINDOW", self.close_app)

    def create_interface(self):
        header = tk.Frame(self.root, bg="#101827")
        header.pack(fill="x", pady=(12, 5))

        tk.Label(
            header, text="SYSTEM MONITORING WITH AI",
            font=("Arial", 25, "bold"),
            fg="#38BDF8", bg="#101827"
        ).pack()

        tk.Label(
            header,
            text="ADVANCED REAL-TIME PERFORMANCE DASHBOARD | VERSION 3.0",
            font=("Arial", 10), fg="white", bg="#101827"
        ).pack(pady=5)

        cards = tk.Frame(self.root, bg="#101827")
        cards.pack(fill="x", padx=15, pady=8)
        self.cpu_value = self.create_card(cards, "CPU USAGE")
        self.ram_value = self.create_card(cards, "RAM USAGE")
        self.disk_value = self.create_card(cards, "DISK USAGE")
        self.temp_value = self.create_card(cards, "CPU TEMP")

        buttons = tk.Frame(self.root, bg="#101827")
        buttons.pack(fill="x", pady=8)

        tk.Button(
            buttons, text="GENERATE PDF REPORT",
            command=self.generate_report,
            bg="#0284C7", fg="white",
            font=("Arial", 10, "bold"), padx=15, pady=8
        ).pack(side="left", padx=20)

        tk.Button(
            buttons, text="REFRESH PROCESS LIST",
            command=self.update_processes,
            bg="#15803D", fg="white",
            font=("Arial", 10, "bold"), padx=15, pady=8
        ).pack(side="left", padx=10)

        info_frame = self.create_section(self.root, "SYSTEM INFORMATION")
        self.info_label = tk.Label(
            info_frame, text="Loading...",
            font=("Arial", 10), fg="white", bg="#1E293B",
            justify="left", anchor="w"
        )
        self.info_label.pack(fill="x", padx=10, pady=8)

        network_frame = self.create_section(self.root, "NETWORK MONITORING")
        self.network_label = tk.Label(
            network_frame,
            text="Download: 0 KB/s | Upload: 0 KB/s",
            font=("Arial", 11), fg="white", bg="#1E293B"
        )
        self.network_label.pack(pady=8)

        ai_frame = self.create_section(
            self.root, "AI SYSTEM ANALYSIS & SMART ALERTS"
        )
        self.ai_label = tk.Label(
            ai_frame, text="AI LEARNING: collecting samples...",
            font=("Arial", 11, "bold"),
            fg="#FACC15", bg="#1E293B"
        )
        self.ai_label.pack(pady=(8, 3))

        self.health_label = tk.Label(
            ai_frame, text="System Health: Checking...",
            font=("Arial", 10), fg="white", bg="#1E293B"
        )
        self.health_label.pack(pady=(3, 8))

        process_frame = self.create_section(
            self.root, "RUNNING PROCESS MONITOR"
        )
        search_frame = tk.Frame(process_frame, bg="#1E293B")
        search_frame.pack(fill="x", padx=8, pady=8)

        tk.Label(
            search_frame, text="Search Process:",
            fg="white", bg="#1E293B",
            font=("Arial", 10, "bold")
        ).pack(side="left", padx=5)

        search_box = tk.Entry(
            search_frame, textvariable=self.search_var,
            font=("Arial", 10), width=25
        )
        search_box.pack(side="left", padx=5)
        search_box.bind("<KeyRelease>", lambda event: self.show_processes())

        tk.Button(
            search_frame, text="SEARCH",
            command=self.show_processes,
            bg="#7C3AED", fg="white"
        ).pack(side="left", padx=5)

        tk.Button(
            search_frame, text="CLEAR",
            command=self.clear_search,
            bg="#475569", fg="white"
        ).pack(side="left", padx=5)

        columns = ("PID", "Process Name", "CPU %", "RAM %")
        self.process_table = ttk.Treeview(
            process_frame, columns=columns,
            show="headings", height=5
        )
        for column in columns:
            self.process_table.heading(column, text=column)
            self.process_table.column(column, width=150, anchor="center")
        self.process_table.pack(fill="x", padx=8, pady=8)

        graph_frame = tk.Frame(self.root, bg="#101827")
        graph_frame.pack(fill="both", expand=True, padx=15, pady=8)

        self.figure = Figure(figsize=(9, 2.5), dpi=90)
        self.ax = self.figure.add_subplot(111)
        self.figure.patch.set_facecolor("#1E293B")
        self.canvas = FigureCanvasTkAgg(self.figure, master=graph_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def create_section(self, parent, title):
        frame = tk.LabelFrame(
            parent, text=f" {title} ",
            font=("Arial", 10, "bold"),
            fg="#38BDF8", bg="#1E293B", padx=5, pady=3
        )
        frame.pack(fill="x", padx=15, pady=5)
        return frame

    def create_card(self, parent, title):
        card = tk.Frame(parent, bg="#1E293B", padx=10, pady=8)
        card.pack(side="left", expand=True, fill="x", padx=5)
        tk.Label(
            card, text=title, font=("Arial", 10, "bold"),
            fg="#CBD5E1", bg="#1E293B"
        ).pack()
        value = tk.Label(
            card, text="--", font=("Arial", 22, "bold"),
            fg="#38BDF8", bg="#1E293B"
        )
        value.pack(pady=5)
        return value

    def get_temperature(self):
        try:
            sensors = psutil.sensors_temperatures()
            for readings in sensors.values():
                for reading in readings:
                    if reading.current is not None:
                        return f"{reading.current:.1f} °C"
        except (AttributeError, OSError):
            pass
        return "Not Available"

    def update_information(self):
        processor = platform.processor() or "Not reported"
        total_ram = psutil.virtual_memory().total / (1024 ** 3)
        boot_time = datetime.fromtimestamp(
            psutil.boot_time()
        ).strftime("%d-%m-%Y %H:%M")
        self.info_label.config(
            text=(
                f"Computer: {platform.node()}    Processor: {processor}\n"
                f"Operating System: {platform.platform()}\n"
                f"Total RAM: {total_ram:.2f} GB    Last Boot: {boot_time}"
            )
        )

    def update_processes(self):
        process_list = []
        for process in psutil.process_iter(
            ["pid", "name", "memory_percent"]
        ):
            try:
                details = process.info
                process_list.append({
                    "pid": details["pid"],
                    "name": details["name"] or "Unknown",
                    "cpu": process.cpu_percent(interval=None),
                    "ram": details["memory_percent"] or 0.0
                })
            except (
                psutil.NoSuchProcess, psutil.AccessDenied,
                psutil.ZombieProcess
            ):
                continue

        process_list.sort(key=lambda item: item["ram"], reverse=True)
        self.top_processes = process_list[:50]
        self.last_process_update = time.time()
        self.show_processes()

    def show_processes(self):
        if not hasattr(self, "process_table"):
            return
        query = self.search_var.get().strip().lower()
        for item in self.process_table.get_children():
            self.process_table.delete(item)

        for process in self.top_processes:
            if query and query not in process["name"].lower():
                continue
            self.process_table.insert(
                "", "end",
                values=(
                    process["pid"], process["name"][:35],
                    f"{process['cpu']:.1f}%",
                    f"{process['ram']:.2f}%"
                )
            )

    def clear_search(self):
        self.search_var.set("")
        self.show_processes()

    def analyze_with_ai(self, values):
        if len(self.history) < 10:
            self.history.append(values)
            return (
                f"AI LEARNING: {len(self.history)}/10 SAMPLES",
                "#FACC15"
            )

        previous = list(self.history)
        anomaly = False
        for index, value in enumerate(values):
            samples = [row[index] for row in previous]
            average = sum(samples) / len(samples)
            variance = sum(
                (sample - average) ** 2 for sample in samples
            ) / len(samples)
            deviation = variance ** 0.5
            threshold = max(3 * deviation, 20 if index < 3 else 1024)
            if abs(value - average) > threshold:
                anomaly = True

        self.history.append(values)
        if anomaly:
            return "AI ALERT: UNUSUAL SYSTEM ACTIVITY DETECTED", "#F87171"
        return "AI STATUS: NORMAL ACTIVITY", "#4ADE80"

    def draw_graph(self):
        self.ax.clear()
        self.ax.set_facecolor("#1E293B")
        self.ax.plot(list(self.cpu_history), label="CPU")
        self.ax.plot(list(self.ram_history), label="RAM")
        self.ax.plot(list(self.disk_history), label="DISK")
        self.ax.set_ylim(0, 100)
        self.ax.set_title("LIVE SYSTEM PERFORMANCE", color="white")
        self.ax.tick_params(colors="white")
        self.ax.grid(alpha=0.2)
        self.ax.legend(facecolor="#1E293B", labelcolor="white")
        for spine in self.ax.spines.values():
            spine.set_color("#64748B")
        self.figure.tight_layout()
        self.canvas.draw_idle()

    def update_system(self):
        if not self.running:
            return
        try:
            cpu = psutil.cpu_percent(interval=None)
            ram = psutil.virtual_memory().percent
            disk = psutil.disk_usage(os.path.abspath(os.sep)).percent
            temperature = self.get_temperature()

            current_net = psutil.net_io_counters()
            current_time = time.time()
            elapsed = max(current_time - self.previous_time, 0.001)
            download = max(
                0, current_net.bytes_recv - self.previous_net.bytes_recv
            ) / elapsed / 1024
            upload = max(
                0, current_net.bytes_sent - self.previous_net.bytes_sent
            ) / elapsed / 1024

            self.previous_net = current_net
            self.previous_time = current_time

            self.cpu_value.config(text=f"{cpu:.1f}%")
            self.ram_value.config(text=f"{ram:.1f}%")
            self.disk_value.config(text=f"{disk:.1f}%")
            self.temp_value.config(text=temperature)
            self.network_label.config(
                text=f"Download: {download:.2f} KB/s | Upload: {upload:.2f} KB/s"
            )

            ai_text, ai_color = self.analyze_with_ai(
                [cpu, ram, disk, download, upload]
            )
            self.ai_label.config(text=ai_text, fg=ai_color)

            if cpu >= 90 or ram >= 90 or disk >= 95:
                health = "WARNING - HIGH RESOURCE USAGE"
                health_color = "#F87171"
                alert_key = f"{cpu >= 90}-{ram >= 90}-{disk >= 95}"
                if alert_key != self.last_alert:
                    messagebox.showwarning(
                        "System Alert",
                        "High CPU, RAM, or Disk usage detected!"
                    )
                    self.last_alert = alert_key
            else:
                health = "GOOD - SYSTEM RUNNING NORMALLY"
                health_color = "#4ADE80"
                self.last_alert = ""

            self.health_label.config(
                text=f"System Health: {health}", fg=health_color
            )

            self.cpu_history.append(cpu)
            self.ram_history.append(ram)
            self.disk_history.append(disk)

            self.update_information()
            self.draw_graph()

            if time.time() - self.last_process_update >= 5:
                self.update_processes()

        except Exception as error:
            print("Monitoring Error:", error)

        if self.running:
            self.root.after(1000, self.update_system)

    def generate_report(self):
        filename = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Files", "*.pdf")],
            initialfile="System_Monitoring_Report_V3.pdf"
        )
        if not filename:
            return

        graph_path = None
        try:
            graph_file = tempfile.NamedTemporaryFile(
                suffix=".png", delete=False
            )
            graph_path = graph_file.name
            graph_file.close()
            self.figure.savefig(graph_path, facecolor=self.figure.get_facecolor())

            document = SimpleDocTemplate(filename, pagesize=A4)
            styles = getSampleStyleSheet()
            content = [
                Paragraph("SYSTEM MONITORING WITH AI", styles["Title"]),
                Spacer(1, 10),
                Paragraph("Version 3.0 - System Performance Report", styles["Heading2"]),
                Paragraph(
                    "Generated: " + datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
                    styles["Normal"]
                ),
                Spacer(1, 15)
            ]

            report_data = [
                ["Metric", "Current Value"],
                ["CPU Usage", self.cpu_value.cget("text")],
                ["RAM Usage", self.ram_value.cget("text")],
                ["Disk Usage", self.disk_value.cget("text")],
                ["CPU Temperature", self.temp_value.cget("text")],
                ["Network", self.network_label.cget("text")],
                ["AI Analysis", self.ai_label.cget("text")],
                ["System Health", self.health_label.cget("text")]
            ]
            table = Table(report_data, colWidths=[150, 350])
            table.setStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0284C7")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("PADDING", (0, 0), (-1, -1), 7)
            ])
            content.append(table)
            content.append(Spacer(1, 15))
            content.append(Paragraph("Performance History", styles["Heading2"]))
            content.append(Image(graph_path, width=480, height=180))
            content.append(Spacer(1, 12))
            content.append(Paragraph("Top Running Processes", styles["Heading2"]))

            process_data = [["PID", "Process", "CPU %", "RAM %"]]
            for process in self.top_processes[:15]:
                process_data.append([
                    str(process["pid"]), process["name"][:25],
                    f"{process['cpu']:.1f}", f"{process['ram']:.2f}"
                ])

            process_table = Table(process_data, repeatRows=1)
            process_table.setStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0284C7")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("PADDING", (0, 0), (-1, -1), 6)
            ])
            content.append(process_table)
            document.build(content)

            messagebox.showinfo(
                "Report Created", "PDF report saved successfully."
            )
        except Exception as error:
            messagebox.showerror("PDF Report Error", str(error))
        finally:
            if graph_path and os.path.exists(graph_path):
                try:
                    os.remove(graph_path)
                except OSError:
                    pass

    def close_app(self):
        self.running = False
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = SystemMonitor(root)
    root.mainloop()
