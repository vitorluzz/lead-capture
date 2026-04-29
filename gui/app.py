from __future__ import annotations

from pathlib import Path
import os
import platform
import queue
import subprocess
import threading
import tkinter as tk
from tkinter import messagebox
import traceback

import customtkinter as ctk

from scraper.runner import ScraperRunner
from utils.config import load_config, save_config


class LeadScraperApp(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("System")
        ctk.set_default_color_theme("blue")
        super().__init__()

        self.title("Lead Capture")
        self.geometry("1280x820")
        self.minsize(1100, 720)
        self.configure(fg_color=("#F3F7FB", "#0E1726"))

        self.config_data = load_config()
        self.events: queue.Queue = queue.Queue()
        self.worker_thread: threading.Thread | None = None
        self.stop_event = threading.Event()
        self.last_xlsx_path: Path | None = None

        self.max_results_var = tk.StringVar()
        self.delay_var = tk.StringVar()
        self.output_file_var = tk.StringVar()
        self.output_dir_var = tk.StringVar()
        self.headless_var = tk.BooleanVar(value=True)
        self.status_var = tk.StringVar(value="Pronto")
        self.progress_text_var = tk.StringVar(value="Aguardando inicio")
        self.summary_var = tk.StringVar(
            value="Preencha os filtros e inicie a captura para acompanhar a execucao aqui."
        )
        self.run_state_var = tk.StringVar(value="Idle")

        self._build_ui()
        self._load_config_into_fields()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(100, self._process_events)

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=0, minsize=400)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(
            self,
            corner_radius=0,
            fg_color=("#0F172A", "#08111F"),
        )
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(1, weight=1)

        hero = ctk.CTkFrame(
            sidebar,
            corner_radius=24,
            fg_color=("#16243D", "#122033"),
            border_width=1,
            border_color=("#304463", "#233550"),
        )
        hero.grid(row=0, column=0, sticky="ew", padx=22, pady=(22, 18))
        hero.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            hero,
            text="Google Maps Prospecting",
            corner_radius=999,
            fg_color=("#21416D", "#1B3356"),
            text_color="#D8E7FF",
            padx=12,
            pady=6,
            font=ctk.CTkFont(size=12, weight="bold"),
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(18, 10))

        ctk.CTkLabel(
            hero,
            text="Lead Capture",
            font=ctk.CTkFont(size=30, weight="bold"),
            anchor="w",
            text_color="#F8FAFC",
        ).grid(row=1, column=0, sticky="ew", padx=20)

        ctk.CTkLabel(
            hero,
            text=(
                "Capture leads industriais com uma interface mais clara, "
                "configuracao centralizada e acompanhamento visual da execucao."
            ),
            text_color="#B8C7DD",
            justify="left",
            wraplength=320,
            anchor="w",
        ).grid(row=2, column=0, sticky="ew", padx=20, pady=(8, 14))

        stats = ctk.CTkFrame(hero, fg_color="transparent")
        stats.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 18))
        stats.grid_columnconfigure((0, 1), weight=1)
        self._stat_card(stats, "Modo", self.run_state_var, 0, 0)
        self._stat_card(stats, "Status", self.status_var, 0, 1)

        config_card = ctk.CTkFrame(
            sidebar,
            corner_radius=22,
            fg_color=("#131E31", "#0D1727"),
            border_width=1,
            border_color=("#27364F", "#1E2C42"),
        )
        config_card.grid(row=1, column=0, sticky="nsew", padx=22, pady=(0, 18))
        config_card.grid_columnconfigure(0, weight=1)
        config_card.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            config_card,
            text="Configuracao da busca",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#F8FAFC",
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 4))

        ctk.CTkLabel(
            config_card,
            text="Defina as listas e ajuste como o arquivo sera gerado.",
            text_color="#94A7C6",
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 14))

        inputs = ctk.CTkScrollableFrame(
            config_card,
            fg_color="transparent",
            corner_radius=0,
        )
        inputs.grid(row=2, column=0, sticky="nsew", padx=16, pady=(0, 12))
        inputs.grid_columnconfigure(0, weight=1)

        self.keywords_box = self._labeled_textbox(
            inputs,
            "Palavras-chave",
            "Uma por linha. Ex.: usinagem CNC",
            row=0,
        )
        self.cities_box = self._labeled_textbox(
            inputs,
            "Cidades",
            "Uma por linha. Ex.: Campinas - SP",
            row=1,
        )

        fields = ctk.CTkFrame(inputs, fg_color="transparent")
        fields.grid(row=2, column=0, sticky="ew", padx=4, pady=(8, 0))
        fields.grid_columnconfigure((0, 1), weight=1)

        self._entry(fields, "Max por busca", self.max_results_var, 0, 0)
        self._entry(fields, "Delay (s)", self.delay_var, 0, 1)
        self._entry(fields, "Arquivo base", self.output_file_var, 2, 0)
        self._entry(fields, "Pasta de saida", self.output_dir_var, 2, 1)

        options = ctk.CTkFrame(
            inputs,
            corner_radius=18,
            fg_color=("#0E1A2B", "#0A1422"),
            border_width=1,
            border_color=("#23324B", "#1B2940"),
        )
        options.grid(row=3, column=0, sticky="ew", padx=4, pady=(14, 0))
        options.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            options,
            text="Preferencias",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#E6EEF8",
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))

        ctk.CTkLabel(
            options,
            text=(
                "Use navegador oculto para uma execucao mais limpa quando "
                "voce nao precisar acompanhar o browser."
            ),
            text_color="#8EA3C0",
            justify="left",
            wraplength=300,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))

        self.headless_switch = ctk.CTkSwitch(
            options,
            text="Executar com navegador oculto",
            variable=self.headless_var,
            onvalue=True,
            offvalue=False,
            progress_color=("#3B82F6", "#2563EB"),
            button_color="#F8FAFC",
            button_hover_color="#E2E8F0",
            text_color="#E6EEF8",
        )
        self.headless_switch.grid(row=2, column=0, sticky="w", padx=16, pady=(0, 16))

        actions = ctk.CTkFrame(sidebar, fg_color="transparent")
        actions.grid(row=2, column=0, sticky="ew", padx=22, pady=(0, 22))
        actions.grid_columnconfigure((0, 1), weight=1)

        self.start_button = ctk.CTkButton(
            actions,
            text="Iniciar captura",
            height=48,
            corner_radius=16,
            fg_color=("#3B82F6", "#2563EB"),
            hover_color=("#2563EB", "#1D4ED8"),
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._start_run,
        )
        self.start_button.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.stop_button = ctk.CTkButton(
            actions,
            text="Parar",
            height=48,
            corner_radius=16,
            fg_color=("#27364F", "#1B2940"),
            hover_color=("#31435F", "#24354D"),
            font=ctk.CTkFont(size=15, weight="bold"),
            state="disabled",
            command=self._stop_run,
        )
        self.stop_button.grid(row=0, column=1, sticky="ew", padx=(6, 0))

        main_panel = ctk.CTkFrame(
            self,
            corner_radius=0,
            fg_color=("#F3F7FB", "#0E1726"),
        )
        main_panel.grid(row=0, column=1, sticky="nsew")
        main_panel.grid_columnconfigure(0, weight=1)
        main_panel.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(main_panel, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=28, pady=(28, 18))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="Painel de execucao",
            font=ctk.CTkFont(size=28, weight="bold"),
            anchor="w",
            text_color=("#0F172A", "#F8FAFC"),
        ).grid(row=0, column=0, sticky="ew")

        ctk.CTkLabel(
            header,
            text=(
                "Acompanhe o andamento da coleta, revise o log em tempo real "
                "e abra os arquivos gerados ao final."
            ),
            text_color=("#475569", "#9FB0C9"),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(6, 0))

        content = ctk.CTkFrame(main_panel, fg_color="transparent")
        content.grid(row=1, column=0, sticky="nsew", padx=28, pady=(0, 28))
        content.grid_columnconfigure(0, weight=3)
        content.grid_columnconfigure(1, weight=2)
        content.grid_rowconfigure(1, weight=1)

        overview = ctk.CTkFrame(
            content,
            corner_radius=24,
            fg_color=("#FFFFFF", "#111C2E"),
            border_width=1,
            border_color=("#D8E3F0", "#1D2B40"),
        )
        overview.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 18))
        overview.grid_columnconfigure(0, weight=2)
        overview.grid_columnconfigure(1, weight=1)

        left = ctk.CTkFrame(overview, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nsew", padx=(22, 12), pady=22)
        left.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            left,
            text="Visao geral da execucao",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=("#0F172A", "#F8FAFC"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew")

        ctk.CTkLabel(
            left,
            textvariable=self.summary_var,
            text_color=("#475569", "#A8BAD3"),
            justify="left",
            wraplength=560,
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", pady=(6, 16))

        self.progress = ctk.CTkProgressBar(
            left,
            height=16,
            corner_radius=999,
            fg_color=("#E2E8F0", "#223047"),
            progress_color=("#3B82F6", "#38BDF8"),
        )
        self.progress.grid(row=2, column=0, sticky="ew")
        self.progress.set(0)

        ctk.CTkLabel(
            left,
            textvariable=self.progress_text_var,
            text_color=("#64748B", "#8EA3C0"),
            anchor="w",
        ).grid(row=3, column=0, sticky="ew", pady=(10, 0))

        right = ctk.CTkFrame(overview, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(12, 22), pady=22)
        right.grid_columnconfigure(0, weight=1)

        self.status_badge = ctk.CTkLabel(
            right,
            textvariable=self.status_var,
            corner_radius=999,
            fg_color=("#DBEAFE", "#16304F"),
            text_color=("#1D4ED8", "#BFDBFE"),
            padx=14,
            pady=8,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.status_badge.grid(row=0, column=0, sticky="e")

        self.open_button = ctk.CTkButton(
            right,
            text="Abrir planilha",
            height=42,
            corner_radius=14,
            state="disabled",
            fg_color=("#0F172A", "#E2E8F0"),
            hover_color=("#1E293B", "#CBD5E1"),
            text_color=("#F8FAFC", "#0F172A"),
            command=self._open_spreadsheet,
        )
        self.open_button.grid(row=1, column=0, sticky="ew", pady=(20, 10))

        self.open_folder_button = ctk.CTkButton(
            right,
            text="Abrir pasta",
            height=42,
            corner_radius=14,
            state="disabled",
            fg_color=("#E2E8F0", "#1B2940"),
            hover_color=("#CBD5E1", "#24354D"),
            text_color=("#0F172A", "#E2E8F0"),
            command=self._open_output_folder,
        )
        self.open_folder_button.grid(row=2, column=0, sticky="ew")

        log_card = ctk.CTkFrame(
            content,
            corner_radius=24,
            fg_color=("#FFFFFF", "#111C2E"),
            border_width=1,
            border_color=("#D8E3F0", "#1D2B40"),
        )
        log_card.grid(row=1, column=0, sticky="nsew", padx=(0, 9))
        log_card.grid_columnconfigure(0, weight=1)
        log_card.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            log_card,
            text="Log da captura",
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color=("#0F172A", "#F8FAFC"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=22, pady=(18, 8))

        self.log_text = ctk.CTkTextbox(
            log_card,
            wrap="word",
            corner_radius=18,
            border_width=1,
            border_color=("#D9E4F2", "#24354D"),
            fg_color=("#F8FAFC", "#0B1220"),
            text_color=("#0F172A", "#D9E4F2"),
            font=ctk.CTkFont(family="Consolas", size=12),
        )
        self.log_text.grid(row=1, column=0, sticky="nsew", padx=22, pady=(0, 22))
        self.log_text.configure(state="disabled")

        side_panel = ctk.CTkFrame(
            content,
            corner_radius=24,
            fg_color=("#FFFFFF", "#111C2E"),
            border_width=1,
            border_color=("#D8E3F0", "#1D2B40"),
        )
        side_panel.grid(row=1, column=1, sticky="nsew", padx=(9, 0))
        side_panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            side_panel,
            text="Boas praticas",
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color=("#0F172A", "#F8FAFC"),
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=22, pady=(18, 8))

        ctk.CTkLabel(
            side_panel,
            text=(
                "• Use palavras-chave especificas para aumentar a qualidade dos leads.\n\n"
                "• Separe cidades por linha para manter a fila previsivel.\n\n"
                "• Ajuste o delay quando o Maps estiver mais lento.\n\n"
                "• Abra a planilha ao final para revisar contatos e duplicidades."
            ),
            justify="left",
            wraplength=300,
            text_color=("#475569", "#A8BAD3"),
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=22, pady=(0, 18))

    def _labeled_textbox(self, parent, label: str, helper: str, row: int):
        wrapper = ctk.CTkFrame(
            parent,
            corner_radius=18,
            fg_color=("#0E1A2B", "#0A1422"),
            border_width=1,
            border_color=("#23324B", "#1B2940"),
        )
        wrapper.grid(row=row, column=0, sticky="nsew", padx=4, pady=(0, 12))
        wrapper.grid_columnconfigure(0, weight=1)
        wrapper.grid_rowconfigure(2, weight=1)

        ctk.CTkLabel(
            wrapper,
            text=label,
            font=ctk.CTkFont(size=14, weight="bold"),
            anchor="w",
            text_color="#E6EEF8",
        ).grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 4))

        ctk.CTkLabel(
            wrapper,
            text=helper,
            anchor="w",
            text_color="#8EA3C0",
        ).grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 8))

        textbox = ctk.CTkTextbox(
            wrapper,
            height=130,
            wrap="none",
            corner_radius=14,
            border_width=1,
            border_color=("#32435F", "#22324A"),
            fg_color=("#182338", "#0F1B2E"),
            text_color="#F8FAFC",
        )
        textbox.grid(row=2, column=0, sticky="nsew", padx=14, pady=(0, 14))
        return textbox

    def _entry(self, parent, label: str, variable: tk.StringVar, row: int, column: int) -> None:
        padding = (0 if column == 0 else 8, 0)
        ctk.CTkLabel(
            parent,
            text=label,
            anchor="w",
            text_color="#C9D7EB",
        ).grid(
            row=row,
            column=column,
            sticky="ew",
            padx=padding,
            pady=(0, 4),
        )
        ctk.CTkEntry(
            parent,
            textvariable=variable,
            height=40,
            corner_radius=12,
            border_width=1,
            border_color=("#32435F", "#22324A"),
            fg_color=("#182338", "#0F1B2E"),
            text_color="#F8FAFC",
        ).grid(
            row=row + 1,
            column=column,
            sticky="ew",
            padx=padding,
            pady=(0, 12),
        )

    def _stat_card(self, parent, label: str, variable: tk.StringVar, row: int, column: int) -> None:
        card = ctk.CTkFrame(
            parent,
            corner_radius=18,
            fg_color=("#10203A", "#0D182A"),
            border_width=1,
            border_color=("#273A5C", "#21324D"),
        )
        card.grid(
            row=row,
            column=column,
            sticky="ew",
            padx=(0 if column == 0 else 6, 0),
        )
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text=label.upper(),
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#7FA2D6",
            anchor="w",
        ).grid(row=0, column=0, sticky="ew", padx=14, pady=(12, 2))

        ctk.CTkLabel(
            card,
            textvariable=variable,
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#F8FAFC",
            anchor="w",
        ).grid(row=1, column=0, sticky="ew", padx=14, pady=(0, 12))

    def _load_config_into_fields(self) -> None:
        self.keywords_box.insert("1.0", "\n".join(self.config_data["palavras_chave"]))
        self.cities_box.insert("1.0", "\n".join(self.config_data["cidades"]))
        self.max_results_var.set(str(self.config_data["max_resultados_por_busca"]))
        self.delay_var.set(str(self.config_data["delay_entre_requisicoes"]))
        self.output_file_var.set(str(self.config_data["arquivo_saida"]))
        self.output_dir_var.set(str(self.config_data["output_dir"]))
        self.headless_var.set(bool(self.config_data["navegador_headless"]))

    def _start_run(self) -> None:
        if self.worker_thread and self.worker_thread.is_alive():
            return

        try:
            config = self._collect_config_from_fields()
        except ValueError as exc:
            messagebox.showerror("Configuracao invalida", str(exc))
            return

        save_config(config)
        self._clear_log()
        self.progress.set(0)
        self.status_var.set("Iniciando...")
        self.run_state_var.set("Running")
        self.progress_text_var.set("0% concluido")
        self.summary_var.set(
            "Preparando navegador, carregando configuracoes e iniciando a fila de busca."
        )
        self.last_xlsx_path = None
        self.open_button.configure(state="disabled")
        self.open_folder_button.configure(state="disabled")
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.stop_event = threading.Event()

        self.worker_thread = threading.Thread(
            target=self._worker,
            args=(config, self.stop_event),
            daemon=True,
        )
        self.worker_thread.start()

    def _worker(self, config: dict, stop_event: threading.Event) -> None:
        try:
            runner = ScraperRunner(
                config=config,
                progress_callback=lambda current, total, message: self.events.put(
                    ("progress", current, total, message)
                ),
                log_callback=lambda message: self.events.put(("log", message)),
                stop_event=stop_event,
            )
            result = runner.run()
            self.events.put(("finished", result))
        except Exception as exc:
            details = traceback.format_exc()
            self.events.put(("failed", str(exc), details))

    def _stop_run(self) -> None:
        self.stop_event.set()
        self.stop_button.configure(state="disabled")
        self.status_var.set("Parando...")
        self.progress_text_var.set("Interrupcao solicitada")
        self.summary_var.set("A captura vai finalizar o item atual antes de encerrar.")
        self._append_log("[local] Interrupcao solicitada.\n")

    def _collect_config_from_fields(self) -> dict:
        keywords = _lines(self.keywords_box.get("1.0", "end"))
        cities = _lines(self.cities_box.get("1.0", "end"))

        if not keywords:
            raise ValueError("Informe pelo menos uma palavra-chave.")
        if not cities:
            raise ValueError("Informe pelo menos uma cidade.")

        try:
            max_results = int(self.max_results_var.get())
        except ValueError as exc:
            raise ValueError("Max por busca precisa ser um numero inteiro.") from exc

        try:
            delay = float(self.delay_var.get().replace(",", "."))
        except ValueError as exc:
            raise ValueError("Delay precisa ser um numero.") from exc

        if max_results < 1:
            raise ValueError("Max por busca precisa ser maior que zero.")
        if delay < 0.5:
            raise ValueError("Delay minimo: 0.5 segundo.")

        return {
            **self.config_data,
            "palavras_chave": keywords,
            "cidades": cities,
            "max_resultados_por_busca": max_results,
            "delay_entre_requisicoes": delay,
            "arquivo_saida": self.output_file_var.get().strip() or "leads_output",
            "output_dir": self.output_dir_var.get().strip() or "output",
            "navegador_headless": bool(self.headless_var.get()),
        }

    def _process_events(self) -> None:
        try:
            while True:
                event = self.events.get_nowait()
                self._handle_event(event)
        except queue.Empty:
            pass

        self.after(100, self._process_events)

    def _handle_event(self, event: tuple) -> None:
        kind = event[0]
        if kind == "log":
            self._append_log(event[1])
        elif kind == "progress":
            _, current, total, message = event
            fraction = min(max(current / max(total, 1), 0), 1)
            self.progress.set(fraction)
            self.status_var.set(message)
            self.progress_text_var.set(f"{int(fraction * 100)}% concluido")
            self.summary_var.set(f"Processando {current} de {total} etapas. {message}")
        elif kind == "finished":
            result = event[1]
            self.progress.set(1)
            self.status_var.set("Concluido" if not result.stopped else "Interrompido")
            self.run_state_var.set("Finished" if not result.stopped else "Stopped")
            self.progress_text_var.set(
                "100% concluido" if not result.stopped else "Execucao interrompida"
            )
            self.summary_var.set(
                "Os arquivos foram gerados e ja podem ser abertos."
                if not result.stopped
                else "A execucao foi interrompida antes do fim da fila."
            )
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
            self.last_xlsx_path = Path(result.xlsx_path)
            self.open_button.configure(state="normal")
            self.open_folder_button.configure(state="normal")
        elif kind == "failed":
            _, message, details = event
            self.status_var.set("Erro")
            self.run_state_var.set("Failed")
            self.progress_text_var.set("Falha na execucao")
            self.summary_var.set(
                "A execucao encontrou um erro e o log abaixo traz os detalhes tecnicos."
            )
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
            friendly = _friendly_error(message)
            self._append_log(f"\n[erro] {friendly}\n")
            self._append_log(details)
            messagebox.showerror("Erro na execucao", friendly)

    def _append_log(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message)
        if not message.endswith("\n"):
            self.log_text.insert("end", "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _clear_log(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _open_spreadsheet(self) -> None:
        if self.last_xlsx_path is not None:
            _open_path(self.last_xlsx_path)

    def _open_output_folder(self) -> None:
        if self.last_xlsx_path is not None:
            _open_path(self.last_xlsx_path.parent)

    def _on_close(self) -> None:
        if self.worker_thread and self.worker_thread.is_alive():
            should_close = messagebox.askyesno(
                "Busca em andamento",
                "A busca ainda esta em execucao. Deseja interromper e fechar?",
            )
            if not should_close:
                return
            self.stop_event.set()
        self.destroy()


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _open_path(path: Path) -> None:
    path = path.resolve()
    system = platform.system()
    if system == "Windows":
        os.startfile(path)  # type: ignore[attr-defined]
    elif system == "Darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def _friendly_error(message: str) -> str:
    if "Executable doesn't exist" in message or "playwright install" in message:
        return "Chromium do Playwright nao esta instalado. Rode: python -m playwright install chromium"
    return message or "Erro inesperado."


def main() -> None:
    app = LeadScraperApp()
    app.mainloop()
