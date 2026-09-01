# -*- coding: utf-8 -*-
"""
Criador de Pastas em Lote v2.0
Requisitos:
    pip install customtkinter
"""

import os
import re
import threading
import datetime

import customtkinter as ct
import tkinter as tk
from tkinter import filedialog, messagebox


# ─────────────────────────────────────────────
#  PALETA & CONSTANTES  (idêntica aos outros)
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

SYSTEM_FILES = {"desktop.ini", "thumbs.db", ".ds_store"}

# Caracteres inválidos no Windows
INVALID_RE = re.compile(r'[<>:"/\\|?*]')

TAG_CONFIG = {
    "ok":     {"foreground": GREEN},
    "err":    {"foreground": RED},
    "warn":   {"foreground": YELLOW},
    "sub":    {"foreground": PURPLE},
    "header": {"foreground": ACCENT,     "font": (FONT_MONO[0], 12, "bold")},
    "muted":  {"foreground": TEXT_MUTED},
}


# ─────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────
def sanitize(name: str) -> str:
    name = name.strip()
    name = INVALID_RE.sub("-", name)
    name = re.sub(r"\s+", " ", name)
    name = name.rstrip(". ")
    return name


# ─────────────────────────────────────────────
#  JANELA PRINCIPAL
# ─────────────────────────────────────────────
class CriadorPastas:
    def __init__(self, root: ct.CTk):
        self.root = root
        self.root.title("Criador de Pastas em Lote v2.0")
        self.root.geometry("1100x860")
        self.root.minsize(900, 640)

        ct.set_appearance_mode("dark")
        ct.set_default_color_theme("dark-blue")
        self.root.configure(fg_color=BG)

        # ── variáveis ────────────────────────────
        self.pasta_destino    = tk.StringVar()
        self.remover_invalidos = tk.BooleanVar(value=True)
        self.criar_subpastas  = tk.BooleanVar(value=False)
        self._processing      = False
        self._stop_requested  = False
        self._ultimo_log      = ""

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
            text="  ⊞  CRIADOR DE PASTAS EM LOTE",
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
        # — Configuração —
        ct.CTkLabel(parent, text="CONFIGURAÇÃO",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    ).pack(anchor="w", padx=16, pady=(18, 6))
        self._sep(parent)

        self._folder_row(parent, "Destino", self.pasta_destino, self._browse_destino, ACCENT)

        self._sep(parent)

        # — Opções —
        ct.CTkLabel(parent, text="OPÇÕES",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    ).pack(anchor="w", padx=16, pady=(12, 4))

        ct.CTkCheckBox(
            parent, text="Remover caracteres inválidos",
            variable=self.remover_invalidos,
            font=(FONT_UI[0], 10), text_color=TEXT,
            fg_color=ACCENT, hover_color="#1f6feb", checkmark_color="black",
        ).pack(anchor="w", padx=20, pady=3)

        ct.CTkCheckBox(
            parent, text="Criar subpastas por template",
            variable=self.criar_subpastas,
            command=self._toggle_template,
            font=(FONT_UI[0], 10), text_color=TEXT,
            fg_color=ACCENT, hover_color="#1f6feb", checkmark_color="black",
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

        self.card_total   = self._stat_card(stats, "Total",   "0", ACCENT,  0, 0)
        self.card_criadas = self._stat_card(stats, "Criadas", "0", GREEN,   0, 1)
        self.card_exist   = self._stat_card(stats, "Existiam","0", YELLOW,  1, 0)
        self.card_erros   = self._stat_card(stats, "Erros",   "0", RED,     1, 1)

        self._sep(parent)

        # — Botões —
        btn = ct.CTkFrame(parent, fg_color="transparent")
        btn.pack(fill="x", padx=12, pady=12)

        self.run_btn = ct.CTkButton(
            btn, text="▶  CRIAR PASTAS",
            command=self._execute,
            fg_color=ACCENT, hover_color="#1f6feb",
            text_color="black",
            font=(FONT_UI[0], 13, "bold"),
            height=40, corner_radius=8,
        )
        self.run_btn.pack(fill="x", pady=(0, 6))

        self.stop_btn = ct.CTkButton(
            btn, text="⏹  PARAR",
            command=self._request_stop,
            fg_color=RED, hover_color="#c0392b",
            text_color="white",
            font=(FONT_UI[0], 13, "bold"),
            height=40, corner_radius=8,
        )
        # não faz pack ainda — aparece só durante processamento

        ct.CTkButton(
            btn, text="💾  EXPORTAR LOG",
            command=self._export_log,
            fg_color=SURFACE2, hover_color=BORDER,
            text_color=TEXT, font=FONT_UI,
            height=36, corner_radius=8,
            border_width=1, border_color=BORDER,
        ).pack(fill="x", pady=(0, 6))

        ct.CTkButton(
            btn, text="🗑  LIMPAR",
            command=self._clear,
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

    # ── CONTEÚDO ─────────────────────────────────
    def _build_content(self, parent):
        # Painel superior: entrada de nomes + template lado a lado
        top = ct.CTkFrame(parent, fg_color="transparent")
        top.pack(fill="x", pady=(0, 10))

        # — Nomes das pastas —
        names_frame = ct.CTkFrame(top, fg_color=SURFACE, corner_radius=10)
        names_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))

        self._panel_title(names_frame, "NOMES DAS PASTAS")

        ct.CTkLabel(
            names_frame,
            text="1 nome por linha  ·  linhas com # são ignoradas",
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=12, pady=(0, 6))

        self.names_box = ct.CTkTextbox(
            names_frame,
            font=FONT_MONO, corner_radius=8,
            fg_color=SURFACE2, text_color=TEXT,
            wrap="word", height=160,
        )
        self.names_box.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.names_box.insert("1.0", "FAZ-0001\nFAZ-0002\nFAZ-0003")

        # contador de linhas ao vivo
        self.counter_lbl = ct.CTkLabel(
            names_frame, text="3 pasta(s)",
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED,
        )
        self.counter_lbl.pack(anchor="e", padx=12, pady=(0, 8))

        tw = getattr(self.names_box, "_textbox", self.names_box)
        tw.bind("<KeyRelease>", self._update_counter)

        # — Template de subpastas —
        tmpl_frame = ct.CTkFrame(top, fg_color=SURFACE, corner_radius=10, width=240)
        tmpl_frame.pack(side="left", fill="y")
        tmpl_frame.pack_propagate(False)

        self._panel_title(tmpl_frame, "TEMPLATE DE SUBPASTAS")

        ct.CTkLabel(
            tmpl_frame,
            text="1 subpasta por linha",
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=12, pady=(0, 6))

        self.template_box = ct.CTkTextbox(
            tmpl_frame,
            font=FONT_MONO, corner_radius=8,
            fg_color=SURFACE2, text_color=TEXT_MUTED,
            wrap="word", height=160,
        )
        self.template_box.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self.template_box.insert("1.0", "01 - DWG\n02 - KMZ\n03 - RELATORIOS")
        self.template_box.configure(state="disabled")

        # — Preview badge —
        self.preview_lbl = ct.CTkLabel(
            tmpl_frame,
            text="Subpastas: desativado",
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED,
        )
        self.preview_lbl.pack(anchor="e", padx=12, pady=(0, 8))

        # — Barra de busca no log —
        search_frame = ct.CTkFrame(parent, fg_color=SURFACE, corner_radius=8, height=38)
        search_frame.pack(fill="x", pady=(0, 10))
        search_frame.pack_propagate(False)

        ct.CTkLabel(search_frame, text="🔎", text_color=TEXT_MUTED).pack(side="left", padx=(12, 4))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self._on_search)
        ct.CTkEntry(
            search_frame,
            textvariable=self.search_var,
            placeholder_text="Filtrar log por nome de pasta…",
            fg_color="transparent", border_width=0,
            text_color=TEXT, font=FONT_UI,
        ).pack(fill="both", expand=True, padx=4)

        # — Log —
        self.log_box = ct.CTkTextbox(
            parent,
            font=FONT_MONO, corner_radius=10,
            fg_color=SURFACE, text_color=TEXT,
            wrap="word",
        )
        self.log_box.pack(fill="both", expand=True)

        tw2 = getattr(self.log_box, "_textbox", self.log_box)
        for tag, cfg in TAG_CONFIG.items():
            tw2.tag_configure(tag, **cfg)
        self._tw = tw2

        self._write_placeholder()

        # Enter só fora dos textboxes
        self.root.bind("<Return>", self._on_enter)

    # ══════════════════════════════════════════
    #  WIDGETS AUXILIARES
    # ══════════════════════════════════════════
    def _sep(self, parent):
        ct.CTkFrame(parent, fg_color=BORDER, height=1).pack(fill="x", padx=12, pady=4)

    def _panel_title(self, parent, text):
        ct.CTkLabel(
            parent, text=text,
            font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=12, pady=(12, 4))

    def _folder_row(self, parent, label, var, cmd, color=TEXT):
        frame = ct.CTkFrame(parent, fg_color=SURFACE2, corner_radius=8)
        frame.pack(fill="x", padx=12, pady=4)

        ct.CTkLabel(frame, text=label,
                    font=(FONT_UI[0], 10, "bold"), text_color=color,
                    width=60, anchor="w",
                    ).pack(side="left", padx=(10, 4), pady=8)

        ct.CTkEntry(frame, textvariable=var,
                    fg_color="transparent", border_width=0,
                    text_color=TEXT, font=(FONT_UI[0], 10),
                    placeholder_text="Selecionar pasta…",
                    ).pack(side="left", fill="x", expand=True)

        ct.CTkButton(frame, text="…", width=28, height=24,
                     command=cmd, fg_color=BORDER, hover_color=ACCENT,
                     text_color=TEXT, corner_radius=4,
                     ).pack(side="right", padx=6, pady=6)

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
    def _browse_destino(self):
        d = filedialog.askdirectory(title="Selecione a pasta destino")
        if d:
            self.pasta_destino.set(d)

    def _toggle_template(self):
        if self.criar_subpastas.get():
            self.template_box.configure(state="normal", text_color=TEXT)
            self.preview_lbl.configure(
                text=f"{len(self._parse(self.template_box.get('1.0', tk.END)))} subpasta(s) por pasta"
            )
        else:
            self.template_box.configure(state="disabled", text_color=TEXT_MUTED)
            self.preview_lbl.configure(text="Subpastas: desativado")

    def _update_counter(self, *_):
        n = len(self._parse(self.names_box.get("1.0", tk.END)))
        self.counter_lbl.configure(text=f"{n} pasta(s)")

    def _on_enter(self, event):
        w = event.widget
        tw_names = getattr(self.names_box,    "_textbox", None)
        tw_tmpl  = getattr(self.template_box, "_textbox", None)
        if w in (tw_names, tw_tmpl):
            return  # deixa Enter como quebra de linha
        self._execute()
        return "break"

    def _clear(self):
        self._ultimo_log = ""
        self.search_var.set("")
        self._reset_cards()
        self._write_placeholder()
        self.status_lbl.configure(text="Pronto.")

    def _export_log(self):
        if not self._ultimo_log:
            messagebox.showinfo("Exportar", "Nenhum log para exportar.")
            return
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = filedialog.asksaveasfilename(
            title="Salvar log",
            initialfile=f"log_criacao_pastas_{ts}.txt",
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

    def _request_stop(self):
        self._stop_requested = True
        self.stop_btn.configure(state="disabled", text="Parando…")
        self.status_lbl.configure(text="Parando após a pasta atual…")

    def _execute(self):
        if self._processing:
            return

        destino = self.pasta_destino.get().strip()
        if not destino:
            messagebox.showwarning("Aviso", "Selecione a pasta destino.")
            return
        if not os.path.isdir(destino):
            messagebox.showerror("Erro", "A pasta destino é inválida.")
            return

        nomes = self._parse(self.names_box.get("1.0", tk.END))
        if not nomes:
            messagebox.showerror("Erro", "Digite pelo menos um nome de pasta.")
            return

        sub_template = (
            self._parse(self.template_box.get("1.0", tk.END))
            if self.criar_subpastas.get() else []
        )

        # Preview / confirmação
        sub_txt = f"\n  + {len(sub_template)} subpasta(s) em cada" if sub_template else ""
        resp = messagebox.askyesno(
            "Confirmar criação",
            f"Criar {len(nomes)} pasta(s) em:\n{destino}{sub_txt}\n\nDeseja continuar?",
        )
        if not resp:
            return

        self._reset_cards()
        self._processing     = True
        self._stop_requested = False
        self.run_btn.pack_forget()
        self.stop_btn.pack(fill="x", pady=(0, 6))
        self.progress.start()
        self.status_lbl.configure(text="Criando pastas…")

        threading.Thread(
            target=self._worker,
            args=(destino, nomes, sub_template),
            daemon=True,
        ).start()

    # ══════════════════════════════════════════
    #  WORKER
    # ══════════════════════════════════════════
    def _worker(self, destino: str, nomes: list, sub_template: list):
        linhas: list[str] = []
        sep = "─" * 72
        ts  = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")

        def emit(text: str, tag: str = ""):
            linhas.append(text)
            self.root.after(0, self._append_log, text + "\n", tag)

        try:
            emit(sep, "muted")
            emit(f"  CRIAÇÃO DE PASTAS  ·  {ts}", "header")
            emit(sep, "muted")
            emit(f"  Destino   : {destino}", "muted")
            emit(f"  Pastas    : {len(nomes)}", "muted")
            if sub_template:
                emit(f"  Subpastas : {len(sub_template)} por pasta", "muted")
            emit(sep, "muted")
            emit("", "")

            criadas = existiam = erros = 0

            for name in nomes:
                if self._stop_requested:
                    emit("  ⏹  PARADO PELO USUÁRIO", "warn")
                    emit("", "")
                    break

                folder_name = sanitize(name) if self.remover_invalidos.get() else name.strip()
                if not folder_name:
                    continue

                base_path = os.path.join(destino, folder_name)

                try:
                    if os.path.exists(base_path):
                        existiam += 1
                        emit(f"  ⚠  {folder_name}", "warn")
                        emit(f"     Já existe — pulado", "warn")
                    else:
                        os.makedirs(base_path, exist_ok=True)
                        criadas += 1
                        emit(f"  ✓  {folder_name}", "ok")

                    # Subpastas
                    for sub in sub_template:
                        sub_name = sanitize(sub) if self.remover_invalidos.get() else sub.strip()
                        if not sub_name:
                            continue
                        sub_path = os.path.join(base_path, sub_name)
                        if os.path.exists(sub_path):
                            emit(f"     ⚠  {sub_name}  (subpasta já existe)", "muted")
                        else:
                            os.makedirs(sub_path, exist_ok=True)
                            emit(f"     ↳  {sub_name}", "sub")

                    emit("", "")

                except Exception as e:
                    erros += 1
                    emit(f"  ✗  {folder_name}", "err")
                    emit(f"     Erro: {e}", "err")
                    emit("", "")

            # Resumo
            total = len(nomes)
            emit(sep, "muted")
            emit("  RESUMO", "header")
            emit(sep, "muted")
            emit(f"  Total     : {total}",   "muted")
            emit(f"  ✓ Criadas  : {criadas}", "ok"   if criadas  else "muted")
            emit(f"  ⚠ Existiam : {existiam}","warn" if existiam else "muted")
            emit(f"  ✗ Erros    : {erros}",   "err"  if erros    else "muted")
            emit(sep, "muted")

            self._ultimo_log = "\n".join(linhas)
            self.root.after(0, self._update_cards, total, criadas, existiam, erros)
            self.root.after(0, self._set_status, criadas, existiam, erros)

        except Exception as e:
            self.root.after(0, messagebox.showerror, "Erro", str(e))
        finally:
            self.root.after(0, self._finish)

    # ══════════════════════════════════════════
    #  LOG / EXIBIÇÃO
    # ══════════════════════════════════════════
    def _write_placeholder(self):
        self._tw.configure(state="normal")
        self._tw.delete("1.0", tk.END)
        self._tw.insert(
            tk.END,
            "\n\n  Digite os nomes das pastas, selecione o destino\n"
            "  e clique em ▶ CRIAR PASTAS para iniciar.\n",
            "muted",
        )
        self._tw.configure(state="disabled")

    def _append_log(self, text: str, tag: str = ""):
        self._tw.configure(state="normal")
        self._tw.insert(tk.END, text, tag or "")
        self._tw.see(tk.END)
        self._tw.configure(state="disabled")

    def _render_log(self, texto: str):
        self._tw.configure(state="normal")
        self._tw.delete("1.0", tk.END)
        for line in texto.splitlines(keepends=True):
            s = line.strip()
            if s.startswith("─"):           tag = "muted"
            elif "CRIAÇÃO" in s or "RESUMO" in s: tag = "header"
            elif s.startswith("✓"):         tag = "ok"
            elif s.startswith("✗"):         tag = "err"
            elif s.startswith("⚠") or s.startswith("⏹"): tag = "warn"
            elif s.startswith("↳"):         tag = "sub"
            elif s.startswith("Total") or s.startswith("Destino") or s.startswith("Pasta"): tag = "muted"
            else:                           tag = ""
            self._tw.insert(tk.END, line, tag)
        self._tw.configure(state="disabled")
        self._tw.see(tk.END)

    def _on_search(self, *_):
        term = self.search_var.get().strip().lower()
        if not self._ultimo_log:
            return
        if not term:
            self._render_log(self._ultimo_log)
            return
        out = []
        block: list[str] = []
        for line in self._ultimo_log.splitlines(keepends=True):
            block.append(line)
            if line.strip() == "":
                if any(term in l.lower() for l in block):
                    out.extend(block)
                block = []
        if block:
            out.extend(block)
        self._render_log("".join(out))

    # ── CARDS & STATUS ────────────────────────
    def _update_cards(self, total, criadas, existiam, erros):
        self.card_total.configure(text=str(total))
        self.card_criadas.configure(text=str(criadas))
        self.card_exist.configure(text=str(existiam))
        self.card_erros.configure(text=str(erros))

    def _reset_cards(self):
        for c in (self.card_total, self.card_criadas, self.card_exist, self.card_erros):
            c.configure(text="0")

    def _set_status(self, criadas, existiam, erros):
        if erros:
            self.status_lbl.configure(text=f"Concluído com {erros} erro(s). {criadas} criada(s).")
        elif criadas == 0 and existiam > 0:
            self.status_lbl.configure(text=f"Todas as {existiam} pasta(s) já existiam.")
        else:
            self.status_lbl.configure(text=f"✅ Concluído! {criadas} pasta(s) criada(s).")

    def _finish(self):
        try:
            self.progress.stop()
        except Exception:
            pass
        self.progress.set(1)
        self.stop_btn.pack_forget()
        self.run_btn.pack(fill="x", pady=(0, 6))
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="normal", text="⏹  PARAR")
        self._processing     = False
        self._stop_requested = False

    # ── UTIL ──────────────────────────────────
    def _parse(self, text: str) -> list[str]:
        out = []
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            out.append(line)
        return out

    def _tick_clock(self):
        self.clock_lbl.configure(text=datetime.datetime.now().strftime("%d/%m/%Y  %H:%M:%S"))
        self.root.after(1000, self._tick_clock)


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = ct.CTk()
    CriadorPastas(app)
    app.mainloop()