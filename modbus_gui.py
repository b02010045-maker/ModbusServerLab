"""Local Modbus TCP test server with a Tkinter control panel."""
from __future__ import annotations

import asyncio
import threading
import tkinter as tk
from tkinter import messagebox, ttk

try:
    from pymodbus.datastore import ModbusDeviceContext, ModbusServerContext, ModbusSequentialDataBlock
    from pymodbus.server import ModbusTcpServer
except ImportError as exc:
    raise SystemExit("找不到 pymodbus。請先執行：python -m pip install -r requirements.txt") from exc


class ModbusPanel:
    SIZE = 100

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Modbus TCP Server Lab")
        self.root.geometry("980x700")
        self.root.minsize(820, 580)
        self.root.configure(bg="#f1f5f9")
        self.context = self._make_context()
        self.server: ModbusTcpServer | None = None
        self.loop: asyncio.AbstractEventLoop | None = None
        self.server_thread: threading.Thread | None = None
        self.server_ready = threading.Event()
        self.server_error: Exception | None = None
        self.values: dict[str, list[int]] = {
            "Coils": [0] * self.SIZE,
            "Discrete Inputs": [0] * self.SIZE,
            "Holding Registers": [0] * self.SIZE,
            "Input Registers": [0] * self.SIZE,
        }
        self._style()
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(250, self._refresh)

    @staticmethod
    def _make_context():
        # Pymodbus datastore offsets are zero-based. Unit/device ID defaults to 1.
        device = ModbusDeviceContext(
            # ModbusDeviceContext applies its default +1 address translation.
            co=ModbusSequentialDataBlock(1, [0] * ModbusPanel.SIZE),
            di=ModbusSequentialDataBlock(1, [0] * ModbusPanel.SIZE),
            hr=ModbusSequentialDataBlock(1, [0] * ModbusPanel.SIZE),
            ir=ModbusSequentialDataBlock(1, [0] * ModbusPanel.SIZE),
        )
        return ModbusServerContext(devices={1: device}, single=False)

    def _style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#f1f5f9")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("TLabel", background="#f1f5f9", foreground="#0f172a", font=("Segoe UI", 10))
        style.configure("Card.TLabel", background="#ffffff", foreground="#0f172a", font=("Segoe UI", 10))
        style.configure("Title.TLabel", font=("Segoe UI", 20, "bold"))
        style.configure("Sub.TLabel", foreground="#64748b")
        style.configure("TButton", font=("Segoe UI", 10), padding=(12, 7))
        style.configure("Accent.TButton", background="#2563eb", foreground="white")
        style.map("Accent.TButton", background=[("active", "#1d4ed8")])
        style.configure("Treeview", rowheight=29, font=("Segoe UI", 10), background="white", fieldbackground="white")
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        style.configure("TNotebook", background="#f1f5f9", borderwidth=0)
        style.configure("TNotebook.Tab", padding=(16, 9), font=("Segoe UI", 10, "bold"))

    def _build(self):
        outer = ttk.Frame(self.root, padding=20)
        outer.pack(fill="both", expand=True)
        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 16))
        ttk.Label(header, text="Modbus TCP Server Lab", style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text="本機通訊測試台｜可即時監看與控制 Modbus 資料", style="Sub.TLabel").pack(anchor="w", pady=(3, 0))

        card = ttk.Frame(outer, style="Card.TFrame", padding=14)
        card.pack(fill="x", pady=(0, 14))
        ttk.Label(card, text="連線設定", style="Card.TLabel", font=("Segoe UI", 11, "bold")).pack(side="left", padx=(0, 16))
        ttk.Label(card, text="IP / Host", style="Card.TLabel").pack(side="left")
        self.host = tk.StringVar(value="127.0.0.1")
        ttk.Entry(card, textvariable=self.host, width=18).pack(side="left", padx=(6, 14))
        ttk.Label(card, text="Port", style="Card.TLabel").pack(side="left")
        self.port = tk.StringVar(value="5020")
        ttk.Entry(card, textvariable=self.port, width=8).pack(side="left", padx=(6, 14))
        self.start_button = ttk.Button(card, text="啟動 Server", style="Accent.TButton", command=self.start_server)
        self.start_button.pack(side="left")
        self.stop_button = ttk.Button(card, text="停止", command=self.stop_server, state="disabled")
        self.stop_button.pack(side="left", padx=(8, 12))
        self.status = tk.StringVar(value="● 尚未啟動")
        ttk.Label(card, textvariable=self.status, style="Card.TLabel", foreground="#64748b").pack(side="right")

        note = ttk.Frame(outer)
        note.pack(fill="x", pady=(0, 12))
        ttk.Label(note, text="介面位址從 1 開始；Modbus 協定位址從 0 開始（例如介面 1 = ModScan Holding Register 40001）", style="Sub.TLabel").pack(anchor="w")
        ttk.Label(note, text="Coils / Discrete Inputs 為 0 或 1；Registers 為 0–65535。每種資料表提供 100 個位址。", style="Sub.TLabel").pack(anchor="w", pady=(3, 0))

        self.tabs = ttk.Notebook(outer)
        self.tabs.pack(fill="both", expand=True)
        self.tables = {}
        self.binary_inputs = {}
        for name in self.values:
            page = ttk.Frame(self.tabs, padding=12)
            self.tabs.add(page, text=name)
            self._build_table(page, name)

    def _build_table(self, page, name):
        top = ttk.Frame(page)
        top.pack(fill="x", pady=(0, 10))
        self.range_labels = getattr(self, "range_labels", {})
        self.range_labels[name] = tk.StringVar(value="位址 1–100")
        ttk.Label(top, textvariable=self.range_labels[name], style="Sub.TLabel").pack(side="left")
        if name in ("Coils", "Discrete Inputs", "Holding Registers", "Input Registers"):
            ttk.Label(top, text="選取列後可在下方調整", style="Sub.TLabel").pack(side="right")
        tree = ttk.Treeview(page, columns=("address", "value", "hex", "binary"), show="headings", height=11, selectmode="browse")
        tree.heading("address", text="位址 (1-based)")
        tree.heading("value", text="目前值")
        tree.heading("hex", text="十六進位")
        tree.heading("binary", text="16 位元二進位")
        tree.column("address", width=180, anchor="center")
        tree.column("value", width=180, anchor="center")
        tree.column("hex", width=180, anchor="center")
        tree.column("binary", width=220, anchor="center")
        tree.pack(fill="both", expand=True)
        scroll = ttk.Scrollbar(tree, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.tables[name] = tree
        controls = ttk.Frame(page, style="Card.TFrame", padding=12)
        controls.pack(fill="x", pady=(12, 0))
        ttk.Label(controls, text="位址", style="Card.TLabel").pack(side="left")
        addr = tk.StringVar(value="1")
        ttk.Entry(controls, textvariable=addr, width=7).pack(side="left", padx=(5, 14))
        if name in ("Coils", "Discrete Inputs", "Holding Registers", "Input Registers"):
            ttk.Label(controls, text="值", style="Card.TLabel").pack(side="left")
            value = tk.IntVar(value=0)
            maximum = 1 if name in ("Coils", "Discrete Inputs") else 65535
            if name in ("Coils", "Discrete Inputs"):
                ttk.Checkbutton(controls, text="ON", variable=value, command=lambda n=name, a=addr, v=value: self._write_control(n, a, v)).pack(side="left", padx=7)
            else:
                scale = tk.Scale(controls, from_=0, to=maximum, orient="horizontal", variable=value, length=310,
                                 showvalue=True, resolution=1, command=lambda _v, n=name, a=addr, v=value: self._write_control(n, a, v))
                scale.pack(side="left", padx=5)
                value_entry = ttk.Entry(controls, textvariable=value, width=8)
                value_entry.pack(side="left", padx=7)
                commit_value = lambda _event=None, n=name, a=addr, v=value: self._write_control(n, a, v)
                value_entry.bind("<Return>", commit_value)
                value_entry.bind("<FocusOut>", commit_value)
            tree.bind("<<TreeviewSelect>>", lambda _e, n=name, a=addr, v=value: self._select_row(n, a, v))
        else:
            ttk.Label(controls, text="可由介面模擬設定；ModScan 讀取此資料表", style="Card.TLabel").pack(side="left", padx=8)
        if name == "Holding Registers":
            binary_frame = ttk.Frame(page, style="Card.TFrame", padding=(12, 8))
            binary_frame.pack(fill="x", pady=(8, 0))
            ttk.Label(binary_frame, text="16 位元二進位輸出", style="Card.TLabel").pack(side="left", padx=(0, 10))
            bit_vars = [tk.IntVar(value=0) for _ in range(16)]
            self.binary_inputs[name] = bit_vars
            for bit in range(15, -1, -1):
                ttk.Checkbutton(
                    binary_frame,
                    text=f"{bit}",
                    variable=bit_vars[bit],
                    command=lambda a=addr, b=bit_vars: self._write_binary_control(a, b),
                ).pack(side="left", padx=2)

    def _read_datastore(self, name, addr):
        device = self.context[1]
        fc = {"Coils": 1, "Discrete Inputs": 2, "Holding Registers": 3, "Input Registers": 4}[name]
        try:
            raw = device.getValues(fc, addr, count=1)
            return int(raw[0]) if raw else 0
        except Exception:
            return self.values[name][addr]

    def _write_datastore(self, name, addr, val):
        fc = {"Coils": 1, "Discrete Inputs": 2, "Holding Registers": 3, "Input Registers": 4}[name]
        self.context[1].setValues(fc, addr, [int(val)])
        self.values[name][addr] = int(val)

    def _refresh(self):
        if not self.root.winfo_exists():
            return
        for name, tree in self.tables.items():
            selected = tree.selection()
            start = int(self.range_labels[name].get().split()[1].split("–")[0])
            for display_addr in range(start, min(start + self.SIZE, self.SIZE + 1)):
                addr = display_addr - 1  # Translate 1-based GUI address to 0-based Modbus offset.
                val = self._read_datastore(name, addr)
                self.values[name][addr] = val
                display = ("ON" if val else "OFF") if name in ("Coils", "Discrete Inputs") else str(val)
                hx = "—" if name in ("Coils", "Discrete Inputs") else f"0x{val:04X}"
                binary = "—" if name in ("Coils", "Discrete Inputs") else f"{val:016b}"
                values = (display_addr, display, hx, binary)
                if tree.exists(str(addr)):
                    tree.item(str(addr), values=values)
                else:
                    tree.insert("", "end", iid=str(addr), values=values)
            valid_ids = {str(display_addr - 1) for display_addr in range(start, min(start + self.SIZE, self.SIZE + 1))}
            for item in tree.get_children():
                if item not in valid_ids:
                    tree.delete(item)
            if selected and tree.exists(selected[0]):
                tree.selection_set(selected[0])
        self.root.after(500, self._refresh)

    def _select_row(self, name, addr_var, val_var):
        tree = self.tables[name]
        selected = tree.selection()
        if not selected:
            return
        addr = int(selected[0])  # Tree item IDs retain the 0-based datastore offset.
        addr_var.set(str(addr + 1))
        value = self._read_datastore(name, addr)
        val_var.set(value)
        if name in self.binary_inputs:
            for bit in range(16):
                self.binary_inputs[name][bit].set((value >> bit) & 1)

    def _write_control(self, name, addr_var, val_var):
        try:
            gui_addr, value = int(addr_var.get()), int(val_var.get())
            limit = 1 if name in ("Coils", "Discrete Inputs") else 65535
            if not 1 <= gui_addr <= self.SIZE or not 0 <= value <= limit:
                raise ValueError
            addr = gui_addr - 1  # Translate the GUI's 1-based address to Modbus offset.
            self._write_datastore(name, addr, value)
        except (ValueError, IndexError):
            limit = 1 if name in ("Coils", "Discrete Inputs") else 65535
            messagebox.showerror("輸入錯誤", f"位址需為 1–{self.SIZE}，值需為 0–{limit}。")

    def _write_binary_control(self, addr_var, bit_vars):
        try:
            addr = int(addr_var.get())
            if not 1 <= addr <= self.SIZE:
                raise ValueError
            value = sum((1 if var.get() else 0) << bit for bit, var in enumerate(bit_vars))
            self._write_datastore("Holding Registers", addr - 1, value)
        except ValueError:
            messagebox.showerror("輸入錯誤", "位址需為 1–100。")

    def start_server(self):
        try:
            host, port = self.host.get().strip(), int(self.port.get())
            if not host or not 1 <= port <= 65535:
                raise ValueError
        except ValueError:
            messagebox.showerror("設定錯誤", "請輸入有效的 Host 與 1–65535 埠號。")
            return
        self.server_error = None
        self.server_ready.clear()
        self.status.set("● 正在啟動…")
        self.start_button.configure(state="disabled")
        self.server_thread = threading.Thread(target=self._server_worker, args=(host, port), daemon=True)
        self.server_thread.start()
        self.root.after(100, self._check_server_start)

    def _server_worker(self, host, port):
        try:
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)
            async def run():
                self.server = ModbusTcpServer(self.context, address=(host, port))
                await self.server.serve_forever(background=True)
                self.server_ready.set()
                self.server_stopped = asyncio.Event()
                await self.server_stopped.wait()
            task = self.loop.create_task(run())
            self.loop.run_until_complete(task)
        except Exception as exc:
            self.server_error = exc
            self.server_ready.set()
        finally:
            if self.loop:
                self.loop.close()

    def _check_server_start(self):
        if not self.server_ready.is_set():
            self.root.after(100, self._check_server_start)
            return
        if self.server_error:
            messagebox.showerror("啟動失敗", f"無法啟動 Modbus Server：\n{self.server_error}\n\n請確認埠號未被占用；使用 502 通常需要系統管理員權限。")
            self.status.set("● 尚未啟動")
            self.start_button.configure(state="normal")
            return
        self.status.set(f"● 監聽中：{self.host.get()}:{self.port.get()} · Unit ID 1")
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")

    def stop_server(self):
        # Capture the objects before clearing the GUI state. The coroutine runs
        # asynchronously, so referring to self.server later races with the
        # assignment below and can produce ``NoneType.shutdown``.
        server = self.server
        loop = self.loop
        stopped = getattr(self, "server_stopped", None)
        if loop and server:
            async def shutdown():
                await server.shutdown()
                if stopped:
                    stopped.set()
            loop.call_soon_threadsafe(lambda: asyncio.create_task(shutdown()))
        self.server = None
        self.status.set("● 已停止")
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")

    def close(self):
        if self.server:
            self.stop_server()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    ModbusPanel(root)
    root.mainloop()
