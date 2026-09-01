# -*- coding: utf-8 -*-
"""
Conversor de Extensão v2.0
Requisitos:
    pip install customtkinter
"""

import os
import threading
import datetime

import customtkinter as ct
import tkinter as tk
from tkinter import filedialog, messagebox


# ─────────────────────────────────────────────
#  PALETA & CONSTANTES  (idêntica ao Verificador)
# ─────────────────────────────────────────────
BG         = "#0d1117"
SURFACE    = "#161b22"
SURFACE2   = "#1c2333"
BORDER     = "#30363d"
ACCENT     = "#58a6ff"
GREEN      = "#3fb950"
RED        = "#f85149"
YELLOW     = "#d29922"
PURPLE     = "#bc8cff"
TEXT       = "#e6edf3"
TEXT_MUTED = "#8b949e"
FONT_MONO  = ("Cascadia Code", 11) if os.name == "nt" else ("Menlo", 11)
FONT_UI    = ("Segoe UI", 11)      if os.name == "nt" else ("SF Pro Display", 11)

# Arquivos de sistema para ignorar silenciosamente
SYSTEM_FILES = {"desktop.ini", "thumbs.db", ".ds_store", "folder.jpg", "folder.png"}

# Tags de cor para o log
TAG_CONFIG = {
    "ok":     {"foreground": GREEN},
    "err":    {"foreground": RED},
    "warn":   {"foreground": YELLOW},
    "header": {"foreground": ACCENT,     "font": (FONT_MONO[0], 12, "bold")},
    "muted":  {"foreground": TEXT_MUTED},
    "skip":   {"foreground": PURPLE},
}

# Extensões mais comuns para os menus dropdown
EXT_SUGESTOES = [".dwg", ".dxf", ".kmz", ".kml", ".shp", ".pdf",
                 ".png", ".jpg", ".tif", ".txt", ".csv", ".xlsx"]


# ─────────────────────────────────────────────
#  JANELA PRINCIPAL
# ─────────────────────────────────────────────
class ConversorExtensao:
    def __init__(self, root: ct.CTk):
        self.root = root
        self.root.title("Conversor de Extensão v2.0")
        self.root.geometry("1100x820")
        self.root.minsize(900, 600)

        ct.set_appearance_mode("dark")
        ct.set_default_color_theme("dark-blue")
        self.root.configure(fg_color=BG)

        # ── variáveis ────────────────────────────
        self.pasta_alvo       = tk.StringVar()
        self.ext_origem       = tk.StringVar(value=".dwg")
        self.ext_destino      = tk.StringVar(value=".dxf")
        self.incluir_subpastas = tk.BooleanVar(value=False)
        self.ignorar_conflitos = tk.BooleanVar(value=True)
        self.case_insensitive  = tk.BooleanVar(value=True)
        self._processing       = False
        self._stop_requested   = False   # sinaliza para o worker parar
        self._ultimo_log       = ""      # para exportar

        self._build_ui()

    # ══════════════════════════════════════════
    #  CONSTRUÇÃO DA UI
    # ══════════════════════════════════════════
    def _build_ui(self):
        # ── topbar ──────────────────────────────
        topbar = ct.CTkFrame(self.root, fg_color=SURFACE, corner_radius=0, height=56)
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)

        ct.CTkLabel(
            topbar,
            text="  ⇄  CONVERSOR DE EXTENSÃO",
            font=(FONT_UI[0], 16, "bold"),
            text_color=ACCENT,
        ).pack(side="left", padx=20)

        ct.CTkLabel(topbar, text="v2.0", font=(FONT_UI[0], 11), text_color=TEXT_MUTED).pack(side="left")

        self.clock_lbl = ct.CTkLabel(topbar, text="", font=(FONT_UI[0], 11), text_color=TEXT_MUTED)
        self.clock_lbl.pack(side="right", padx=20)
        self._tick_clock()

        # ── layout principal ─────────────────────
        main = ct.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=12)

        sidebar = ct.CTkFrame(main, fg_color=SURFACE, corner_radius=12, width=280)
        sidebar.pack(side="left", fill="y", padx=(0, 12))
        sidebar.pack_propagate(False)

        content = ct.CTkFrame(main, fg_color="transparent")
        content.pack(side="left", fill="both", expand=True)

        self._build_sidebar(sidebar)
        self._build_content(content)

    # ── SIDEBAR ──────────────────────────────────
    def _build_sidebar(self, parent):
        # — Pasta —
        ct.CTkLabel(parent, text="CONFIGURAÇÃO",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    ).pack(anchor="w", padx=16, pady=(18, 6))
        self._sep(parent)

        self._folder_row(parent, "Pasta", self.pasta_alvo, self._browse_pasta, ACCENT)

        self._sep(parent)

        # — Extensões —
        ct.CTkLabel(parent, text="EXTENSÕES",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    ).pack(anchor="w", padx=16, pady=(12, 6))

        self._ext_row(parent, "De",   self.ext_origem,  "#79c0ff")
        self._ext_row(parent, "Para", self.ext_destino, "#ffa657")

        self._sep(parent)

        # — Opções —
        ct.CTkLabel(parent, text="OPÇÕES",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    ).pack(anchor="w", padx=16, pady=(12, 4))

        opts = [
            ("Incluir subpastas",           self.incluir_subpastas),
            ("Case-insensitive (.DWG=.dwg)", self.case_insensitive),
            ("Pular se destino já existir",  self.ignorar_conflitos),
        ]
        for label, var in opts:
            ct.CTkCheckBox(
                parent, text=label, variable=var,
                font=(FONT_UI[0], 10), text_color=TEXT,
                fg_color=ACCENT, hover_color="#1f6feb",
                checkmark_color="black",
            ).pack(anchor="w", padx=20, pady=3)

        self._sep(parent)

        # — Estatísticas —
        ct.CTkLabel(parent, text="ESTATÍSTICAS",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    ).pack(anchor="w", padx=16, pady=(12, 6))

        stats = ct.CTkFrame(parent, fg_color="transparent")
        stats.pack(fill="x", padx=12, pady=4)
        stats.columnconfigure(0, weight=1)
        stats.columnconfigure(1, weight=1)

        self.card_total      = self._stat_card(stats, "Encontrados", "0", ACCENT,  0, 0)
        self.card_renomeados = self._stat_card(stats, "Renomeados",  "0", GREEN,   0, 1)
        self.card_pulados    = self._stat_card(stats, "Pulados",     "0", YELLOW,  1, 0)
        self.card_erros      = self._stat_card(stats, "Erros",       "0", RED,     1, 1)

        self._sep(parent)

        # — Botões —
        btn = ct.CTkFrame(parent, fg_color="transparent")
        btn.pack(fill="x", padx=12, pady=12)

        self.run_btn = ct.CTkButton(
            btn, text="▶  RENOMEAR",
            command=self._execute,
            fg_color=ACCENT, hover_color="#1f6feb",
            text_color="black",
            font=(FONT_UI[0], 13, "bold"),
            height=40, corner_radius=8,
        )
        self.run_btn.pack(fill="x", pady=(0, 6))

        # Botão PARAR (aparece só durante o processamento)
        self.stop_btn = ct.CTkButton(
            btn, text="⏹  PARAR",
            command=self._request_stop,
            fg_color=RED, hover_color="#c0392b",
            text_color="white",
            font=(FONT_UI[0], 13, "bold"),
            height=40, corner_radius=8,
        )
        # não faz pack aqui — aparece só quando processar

        ct.CTkButton(
            btn, text="💾  EXPORTAR LOG",
            command=self._export_log,
            fg_color=SURFACE2, hover_color=BORDER,
            text_color=TEXT, font=FONT_UI,
            height=36, corner_radius=8,
            border_width=1, border_color=BORDER,
        ).pack(fill="x", pady=(0, 6))

        ct.CTkButton(
            btn, text="🗑  LIMPAR LOG",
            command=self._clear_log,
            fg_color="transparent", hover_color=SURFACE2,
            text_color=TEXT_MUTED, font=FONT_UI,
            height=32, corner_radius=8,
        ).pack(fill="x")

        self._sep(parent)

        # — Status / progresso —
        prog = ct.CTkFrame(parent, fg_color="transparent")
        prog.pack(fill="x", padx=12, pady=8)

        self.status_lbl = ct.CTkLabel(
            prog, text="Pronto.",
            font=(FONT_UI[0], 10), text_color=TEXT_MUTED,
            wraplength=240, justify="left",
        )
        self.status_lbl.pack(anchor="w", pady=(0, 4))

        self.progress = ct.CTkProgressBar(prog, height=6, corner_radius=4, progress_color=ACCENT)
        self.progress.set(0)
        self.progress.pack(fill="x")

    # ── CONTEÚDO (log) ────────────────────────
    def _build_content(self, parent):
        # Barra de busca
        search_frame = ct.CTkFrame(parent, fg_color=SURFACE, corner_radius=8, height=38)
        search_frame.pack(fill="x", pady=(0, 10))
        search_frame.pack_propagate(False)

        ct.CTkLabel(search_frame, text="🔎", text_color=TEXT_MUTED).pack(side="left", padx=(12, 4))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self._on_search)
        ct.CTkEntry(
            search_frame,
            textvariable=self.search_var,
            placeholder_text="Filtrar log por nome de arquivo…",
            fg_color="transparent", border_width=0,
            text_color=TEXT, font=FONT_UI,
        ).pack(fill="both", expand=True, padx=4)

        # Log textbox
        self.log_box = ct.CTkTextbox(
            parent,
            font=FONT_MONO,
            corner_radius=10,
            fg_color=SURFACE,
            text_color=TEXT,
            wrap="word",
            activate_scrollbars=True,
        )
        self.log_box.pack(fill="both", expand=True)

        # Tags de cor
        tw = getattr(self.log_box, "_textbox", self.log_box)
        for tag, cfg in TAG_CONFIG.items():
            tw.tag_configure(tag, **cfg)
        self._tw = tw

        self._write_placeholder()

    # ══════════════════════════════════════════
    #  WIDGETS AUXILIARES
    # ══════════════════════════════════════════
    def _sep(self, parent):
        ct.CTkFrame(parent, fg_color=BORDER, height=1).pack(fill="x", padx=12, pady=4)

    def _folder_row(self, parent, label, var, cmd, color=TEXT):
        frame = ct.CTkFrame(parent, fg_color=SURFACE2, corner_radius=8)
        frame.pack(fill="x", padx=12, pady=4)

        ct.CTkLabel(frame, text=label,
                    font=(FONT_UI[0], 10, "bold"), text_color=color,
                    width=72, anchor="w",
                    ).pack(side="left", padx=(10, 4), pady=8)

        ct.CTkEntry(frame, textvariable=var,
                    fg_color="transparent", border_width=0,
                    text_color=TEXT, font=(FONT_UI[0], 10),
                    placeholder_text="Selecionar pasta…",
                    ).pack(side="left", fill="x", expand=True)

        ct.CTkButton(frame, text="…", width=28, height=24,
                     command=cmd, fg_color=BORDER, hover_color=ACCENT,
                     text_color=TEXT, font=FONT_UI, corner_radius=4,
                     ).pack(side="right", padx=6, pady=6)

    def _ext_row(self, parent, label, var, color):
        """Linha com label + entry editável + dropdown de atalhos."""
        frame = ct.CTkFrame(parent, fg_color=SURFACE2, corner_radius=8)
        frame.pack(fill="x", padx=12, pady=4)

        ct.CTkLabel(frame, text=label,
                    font=(FONT_UI[0], 10, "bold"), text_color=color,
                    width=40, anchor="w",
                    ).pack(side="left", padx=(10, 4), pady=8)

        # Entry principal: digitação livre com destaque
        entry = ct.CTkEntry(
            frame, textvariable=var,
            fg_color=BG, border_width=1, border_color=BORDER,
            text_color=color, font=(FONT_UI[0], 12, "bold"),
            width=90,
        )
        entry.pack(side="left", padx=(4, 2), pady=6)

        # Separador visual
        ct.CTkLabel(frame, text="ou", font=(FONT_UI[0], 9),
                    text_color=TEXT_MUTED).pack(side="left", padx=2)

        # Dropdown apenas como atalho — escolher preenche o entry
        def _set(choice):
            var.set(choice)

        ct.CTkOptionMenu(
            frame,
            values=EXT_SUGESTOES,
            command=_set,
            fg_color=SURFACE, button_color=BORDER,
            button_hover_color=ACCENT,
            text_color=TEXT_MUTED,
            font=(FONT_UI[0], 10),
            width=100,
            dynamic_resizing=False,
        ).pack(side="left", padx=(2, 6), pady=6)

    def _stat_card(self, parent, label, value, color, row, col):
        card = ct.CTkFrame(parent, fg_color=SURFACE2, corner_radius=10, height=72)
        card.grid(row=row, column=col, padx=4, pady=4, sticky="ew")
        card.pack_propagate(False)
        card.grid_propagate(False)

        ct.CTkFrame(card, fg_color=color, height=3, corner_radius=0).place(x=0, y=0, relwidth=1)
        ct.CTkLabel(card, text=label, font=(FONT_UI[0], 9), text_color=TEXT_MUTED).place(x=10, y=10)
        val = ct.CTkLabel(card, text=value, font=(FONT_UI[0], 20, "bold"), text_color=color)
        val.place(x=10, y=30)
        return val

    # ══════════════════════════════════════════
    #  AÇÕES
    # ══════════════════════════════════════════
    def _browse_pasta(self):
        d = filedialog.askdirectory(title="Selecione a pasta com os arquivos")
        if d:
            self.pasta_alvo.set(d)

    def _clear_log(self):
        self._ultimo_log = ""
        self.search_var.set("")
        self._reset_cards()
        self._write_placeholder()
        self.status_lbl.configure(text="Pronto.")

    def _export_log(self):
        if not self._ultimo_log:
            messagebox.showinfo("Exportar", "Nenhum log para exportar. Execute uma renomeação primeiro.")
            return
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = filedialog.asksaveasfilename(
            title="Salvar log",
            initialfile=f"log_renomeacao_{ts}.txt",
            defaultextension=".txt",
            filetypes=[("Texto", "*.txt"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self._ultimo_log)
            messagebox.showinfo("Exportado", f"Log salvo em:\n{path}")
        except OSError as e:
            messagebox.showerror("Erro ao salvar", str(e))

    def _execute(self):
        if self._processing:
            return

        pasta = self.pasta_alvo.get().strip()
        if not pasta:
            messagebox.showwarning("Aviso", "Selecione a pasta antes de renomear.")
            return
        if not os.path.isdir(pasta):
            messagebox.showerror("Erro", "A pasta selecionada é inválida ou não existe.")
            return

        origem  = self._normalizar_ext(self.ext_origem.get())
        destino = self._normalizar_ext(self.ext_destino.get())

        if not origem or not destino:
            messagebox.showerror("Erro", "Informe a extensão atual e a nova extensão.")
            return
        if origem == destino:
            messagebox.showwarning("Aviso", "As extensões são iguais. Nada a fazer.")
            return

        # Confirmação antes de renomear
        resp = messagebox.askyesno(
            "Confirmar renomeação",
            f"Renomear todos os arquivos '{origem}' → '{destino}'\n"
            f"na pasta:\n{pasta}\n\n"
            f"{'(incluindo subpastas)' if self.incluir_subpastas.get() else '(apenas pasta raiz)'}\n\n"
            "Deseja continuar?",
        )
        if not resp:
            return

        self._reset_cards()
        self._processing     = True
        self._stop_requested = False
        # Troca RENOMEAR por PARAR
        self.run_btn.pack_forget()
        self.stop_btn.pack(fill="x", pady=(0, 6), before=None)
        self.stop_btn.pack(fill="x", pady=(0, 6))
        self.progress.start()
        self.status_lbl.configure(text="Renomeando arquivos…")

        threading.Thread(
            target=self._worker,
            args=(pasta, origem, destino),
            daemon=True,
        ).start()

    def _request_stop(self):
        """Sinaliza para o worker que o usuário quer parar."""
        self._stop_requested = True
        self.stop_btn.configure(state="disabled", text="Parando…")
        self.status_lbl.configure(text="Parando após o arquivo atual…")

    # ── FILTRO DE LOG ─────────────────────────
    def _on_search(self, *_):
        term = self.search_var.get().strip().lower()
        if not self._ultimo_log:
            return
        if not term:
            self._render_log(self._ultimo_log)
            return
        linhas_filtradas = [
            l for l in self._ultimo_log.splitlines(keepends=True)
            if term in l.lower()
            or l.startswith("─")     # mantém separadores
            or "RELATÓRIO" in l
            or "RESUMO" in l
        ]
        self._render_log("".join(linhas_filtradas))

    # ══════════════════════════════════════════
    #  LÓGICA DE RENOMEAÇÃO
    # ══════════════════════════════════════════
    @staticmethod
    def _normalizar_ext(ext: str) -> str:
        ext = (ext or "").strip()
        if not ext:
            return ""
        return ext if ext.startswith(".") else "." + ext

    def _iter_files(self, pasta: str):
        """Gera (dirpath, filename) respeitando a opção de subpastas."""
        if self.incluir_subpastas.get():
            for root, _dirs, files in os.walk(pasta):
                for f in files:
                    yield root, f
        else:
            try:
                for f in os.listdir(pasta):
                    if os.path.isfile(os.path.join(pasta, f)):
                        yield pasta, f
            except OSError as e:
                raise RuntimeError(f"Falha ao ler pasta: {e}") from e

    def _match_ext(self, filename: str, ext: str) -> bool:
        if self.case_insensitive.get():
            return filename.lower().endswith(ext.lower())
        return filename.endswith(ext)

    def _worker(self, pasta: str, ext_origem: str, ext_destino: str):
        linhas: list[str] = []
        sep = "─" * 72
        ts  = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")

        def emit(text: str, tag: str = ""):
            linhas.append(text)
            self.root.after(0, self._append_log, text + "\n", tag)

        try:
            emit(sep, "muted")
            emit(f"  RENOMEAÇÃO  ·  {ts}", "header")
            emit(sep, "muted")
            emit(f"  Pasta     : {pasta}", "muted")
            emit(f"  De        : {ext_origem}", "muted")
            emit(f"  Para      : {ext_destino}", "muted")
            emit(f"  Subpastas : {'SIM' if self.incluir_subpastas.get() else 'NÃO'}", "muted")
            emit(sep, "muted")
            emit("", "")

            total = renomeados = pulados = erros = 0

            for dirpath, filename in self._iter_files(pasta):
                # Verifica se usuário pediu parada
                if self._stop_requested:
                    emit("", "")
                    emit("  ⏹  PARADO PELO USUÁRIO", "warn")
                    break

                # Ignora arquivos de sistema
                if filename.lower() in SYSTEM_FILES or filename.startswith("."):
                    continue
                if not self._match_ext(filename, ext_origem):
                    continue

                total += 1
                src      = os.path.join(dirpath, filename)
                new_name = filename[: -len(ext_origem)] + ext_destino
                dst      = os.path.join(dirpath, new_name)

                # Mostra caminho relativo se subpastas ativas
                rel = os.path.relpath(dirpath, pasta) if self.incluir_subpastas.get() else ""
                display = f"{rel}/{filename}" if rel and rel != "." else filename

                try:
                    if os.path.exists(dst):
                        if self.ignorar_conflitos.get():
                            pulados += 1
                            stem = filename[: -len(ext_origem)]
                            emit(f"  ⚠  {stem}", "skip")
                            emit(f"     Destino já existe — pulado", "skip")
                            emit("", "")
                            continue
                        else:
                            raise FileExistsError(f"Destino já existe: {new_name}")

                    os.rename(src, dst)
                    renomeados += 1
                    stem = filename[: -len(ext_origem)]  # nome sem extensão
                    emit(f"  ✓  {stem}", "ok")
                    if rel and rel != ".":
                        emit(f"     📁 {rel}", "muted")
                    emit(f"     {ext_origem}  →  {ext_destino}", "muted")
                    emit("", "")

                except Exception as e:
                    erros += 1
                    stem = filename[: -len(ext_origem)]
                    emit(f"  ✗  {stem}", "err")
                    emit(f"     Erro: {e}", "err")
                    emit("", "")

            # Resumo final
            emit(sep, "muted")
            emit("  RESUMO", "header")
            emit(sep, "muted")
            emit(f"  Encontrados : {total}",      "muted")
            emit(f"  ✓ Renomeados : {renomeados}", "ok"   if renomeados else "muted")
            emit(f"  ⚠ Pulados    : {pulados}",   "skip" if pulados    else "muted")
            emit(f"  ✗ Erros      : {erros}",     "err"  if erros      else "muted")
            emit(sep, "muted")

            self._ultimo_log = "\n".join(linhas)

            self.root.after(0, self._update_cards, total, renomeados, pulados, erros)
            self.root.after(0, self._set_status, total, renomeados, pulados, erros)

        except Exception as e:
            self.root.after(0, messagebox.showerror, "Erro", str(e))
        finally:
            self.root.after(0, self._finish)

    # ══════════════════════════════════════════
    #  EXIBIÇÃO / LOG
    # ══════════════════════════════════════════
    def _write_placeholder(self):
        self._tw.configure(state="normal")
        self._tw.delete("1.0", tk.END)
        self._tw.insert(
            tk.END,
            "\n\n  Selecione a pasta, configure as extensões\n  e clique em ▶ RENOMEAR para iniciar.\n",
            "muted",
        )
        self._tw.configure(state="disabled")

    def _append_log(self, text: str, tag: str = ""):
        self._tw.configure(state="normal")
        if tag:
            self._tw.insert(tk.END, text, tag)
        else:
            self._tw.insert(tk.END, text)
        self._tw.see(tk.END)
        self._tw.configure(state="disabled")

    def _render_log(self, texto: str):
        """Re-renderiza o log completo com colorização por linha."""
        self._tw.configure(state="normal")
        self._tw.delete("1.0", tk.END)
        for line in texto.splitlines(keepends=True):
            s = line.strip()
            if s.startswith("─"):
                tag = "muted"
            elif "RENOMEAÇÃO" in s or "RESUMO" in s:
                tag = "header"
            elif s.startswith("✓"):
                tag = "ok"
            elif s.startswith("✗"):
                tag = "err"
            elif s.startswith("⚠"):
                tag = "skip"
            elif s.startswith("Pasta") or s.startswith("De") or s.startswith("Sub"):
                tag = "muted"
            else:
                tag = None
            self._tw.insert(tk.END, line, tag or "")
        self._tw.configure(state="disabled")
        self._tw.see(tk.END)

    # ── CARDS & STATUS ────────────────────────
    def _update_cards(self, total, renomeados, pulados, erros):
        self.card_total.configure(text=str(total))
        self.card_renomeados.configure(text=str(renomeados))
        self.card_pulados.configure(text=str(pulados))
        self.card_erros.configure(text=str(erros))

    def _reset_cards(self):
        for c in (self.card_total, self.card_renomeados, self.card_pulados, self.card_erros):
            c.configure(text="0")

    def _set_status(self, total, renomeados, pulados, erros):
        if total == 0:
            self.status_lbl.configure(text="Nenhum arquivo encontrado com essa extensão.")
        elif erros:
            self.status_lbl.configure(text=f"Concluído com {erros} erro(s). {renomeados} renomeado(s).")
        elif pulados and renomeados == 0:
            self.status_lbl.configure(text=f"Todos os {pulados} arquivo(s) já existiam no destino.")
        else:
            self.status_lbl.configure(text=f"✅ Concluído! {renomeados} arquivo(s) renomeado(s).")

    def _finish(self):
        try:
            self.progress.stop()
        except Exception:
            pass
        self.progress.set(1)
        # Restaura botão RENOMEAR
        self.stop_btn.pack_forget()
        self.run_btn.pack(fill="x", pady=(0, 6))
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="normal", text="⏹  PARAR")
        self._processing     = False
        self._stop_requested = False

    # ── RELÓGIO ───────────────────────────────
    def _tick_clock(self):
        self.clock_lbl.configure(text=datetime.datetime.now().strftime("%d/%m/%Y  %H:%M:%S"))
        self.root.after(1000, self._tick_clock)


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = ct.CTk()
    ConversorExtensao(app)
    app.mainloop()