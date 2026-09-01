# -*- coding: utf-8 -*-
"""
Conferência DWG x PDF v2.0
Compara os arquivos de duas pastas pelo CÓDIGO FIXO (ex: FAZ-4282) presente
no nome do arquivo, filtrando estritamente pela extensão de cada pasta
(.dwg na pasta DWG, .pdf na pasta PDF) — evita pegar arquivo de tipo errado.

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
#  PALETA & CONSTANTES
# ─────────────────────────────────────────────
BG          = "#0d1117"
SURFACE     = "#161b22"
SURFACE2    = "#1c2333"
BORDER      = "#30363d"
ACCENT      = "#58a6ff"
GREEN       = "#3fb950"
RED         = "#f85149"
YELLOW      = "#d29922"
PURPLE      = "#bc8cff"
TEXT        = "#e6edf3"
TEXT_MUTED  = "#8b949e"
FONT_MONO   = ("Cascadia Code", 11) if os.name == "nt" else ("Menlo", 11)
FONT_UI     = ("Segoe UI", 11)      if os.name == "nt" else ("SF Pro Display", 11)

# Pastas e regex padrão (podem ser trocados na tela)
PASTA_DWG_PADRAO   = r"C:\Users\koliveira\Desktop\DWG - MAPAS ANTIGOS"
PASTA_PDF_PADRAO   = r"C:\Users\koliveira\Desktop\PDF - MAPAS ANTIGOS"
REGEX_CODIGO_PADRAO   = r"FAZ-\d{4}"
REGEX_VIGENCIA_PADRAO = r"\d{4}\.\d{2}[A-Z]?"

TAG_CONFIG = {
    "ok":     {"foreground": GREEN},
    "err":    {"foreground": RED},
    "warn":   {"foreground": YELLOW},
    "header": {"foreground": ACCENT, "font": (FONT_MONO[0], 12, "bold")},
    "muted":  {"foreground": TEXT_MUTED},
    "code":   {"foreground": "#79c0ff"},
    "dup":    {"foreground": PURPLE, "font": (FONT_MONO[0], 11, "bold")},
    "rev":    {"foreground": "#ffa657"},
}

SYSTEM_FILES = {"desktop.ini", "thumbs.db", ".ds_store", "folder.jpg", "folder.png"}


# ─────────────────────────────────────────────
#  JANELA PRINCIPAL
# ─────────────────────────────────────────────
class ConferenciaDwgPdf:
    def __init__(self, root: ct.CTk):
        self.root = root
        self.root.title("Conferência DWG x PDF v2.1")
        self.root.geometry("1050x800")
        self.root.minsize(880, 580)

        ct.set_appearance_mode("dark")
        ct.set_default_color_theme("dark-blue")
        self.root.configure(fg_color=BG)

        # ── variáveis de estado ──────────────────
        self.pasta_dwg = tk.StringVar(value=PASTA_DWG_PADRAO)
        self.pasta_pdf = tk.StringVar(value=PASTA_PDF_PADRAO)
        self.pasta_relatorios = tk.StringVar(value=os.path.expanduser("~/Desktop"))
        self.regex_codigo_str   = tk.StringVar(value=REGEX_CODIGO_PADRAO)
        self.regex_vigencia_str = tk.StringVar(value=REGEX_VIGENCIA_PADRAO)
        self.ext_dwg = tk.StringVar(value=".dwg")
        self.ext_pdf = tk.StringVar(value=".pdf")

        self._processing = False
        self._last_results = ""

        self._build_ui()

    # ══════════════════════════════════════════
    #  UI
    # ══════════════════════════════════════════
    def _build_ui(self):
        topbar = ct.CTkFrame(self.root, fg_color=SURFACE, corner_radius=0, height=56)
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)

        ct.CTkLabel(
            topbar, text="  ⬡  CONFERÊNCIA DWG x PDF",
            font=(FONT_UI[0], 16, "bold"), text_color=ACCENT,
        ).pack(side="left", padx=20)

        ct.CTkLabel(topbar, text="v2.1", font=(FONT_UI[0], 11), text_color=TEXT_MUTED).pack(side="left")

        self.clock_lbl = ct.CTkLabel(topbar, text="", font=(FONT_UI[0], 11), text_color=TEXT_MUTED)
        self.clock_lbl.pack(side="right", padx=20)
        self._tick_clock()

        main = ct.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=12)

        sidebar_outer = ct.CTkFrame(main, fg_color=SURFACE, corner_radius=12, width=310)
        sidebar_outer.pack(side="left", fill="y", padx=(0, 12))
        sidebar_outer.pack_propagate(False)

        sidebar = ct.CTkScrollableFrame(
            sidebar_outer, fg_color="transparent",
            scrollbar_button_color=BORDER, scrollbar_button_hover_color=ACCENT,
        )
        sidebar.pack(fill="both", expand=True)

        content = ct.CTkFrame(main, fg_color="transparent")
        content.pack(side="left", fill="both", expand=True)

        self._build_sidebar(sidebar)
        self._build_content(content)

    def _build_sidebar(self, parent):
        ct.CTkLabel(
            parent, text="CONFIGURAÇÃO", font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(18, 6))
        self._sep(parent)

        self._folder_row(parent, "DWG", self.pasta_dwg, self._browse_dwg, "#79c0ff")
        self._folder_row(parent, "PDF", self.pasta_pdf, self._browse_pdf, "#ffa657")
        self._folder_row(parent, "Relatórios", self.pasta_relatorios, self._browse_rel, TEXT_MUTED)

        self._sep(parent)

        # ── Avançado: extensões e regex ───────────
        ct.CTkLabel(
            parent, text="AVANÇADO", font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(12, 6))

        adv_frame = ct.CTkFrame(parent, fg_color=SURFACE2, corner_radius=8)
        adv_frame.pack(fill="x", padx=8, pady=4)

        ct.CTkLabel(
            adv_frame, text="Extensão DWG / PDF", font=(FONT_UI[0], 9, "bold"), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=10, pady=(8, 2))
        ext_row = ct.CTkFrame(adv_frame, fg_color="transparent")
        ext_row.pack(fill="x", padx=10, pady=(0, 8))
        ct.CTkEntry(
            ext_row, textvariable=self.ext_dwg, width=70, fg_color=SURFACE,
            border_width=1, border_color=BORDER, text_color=TEXT, font=(FONT_UI[0], 10),
        ).pack(side="left", padx=(0, 6))
        ct.CTkEntry(
            ext_row, textvariable=self.ext_pdf, width=70, fg_color=SURFACE,
            border_width=1, border_color=BORDER, text_color=TEXT, font=(FONT_UI[0], 10),
        ).pack(side="left")

        ct.CTkLabel(
            adv_frame, text="Regex do código (ex: FAZ-\\d{4})",
            font=(FONT_UI[0], 9, "bold"), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=10, pady=(0, 2))
        ct.CTkEntry(
            adv_frame, textvariable=self.regex_codigo_str, fg_color=SURFACE,
            border_width=1, border_color=BORDER, text_color=TEXT, font=(FONT_MONO[0], 10),
        ).pack(fill="x", padx=10, pady=(0, 8))

        ct.CTkLabel(
            adv_frame, text="Regex da vigência (ex: 2026.01)",
            font=(FONT_UI[0], 9, "bold"), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=10, pady=(0, 2))
        ct.CTkEntry(
            adv_frame, textvariable=self.regex_vigencia_str, fg_color=SURFACE,
            border_width=1, border_color=BORDER, text_color=TEXT, font=(FONT_MONO[0], 10),
        ).pack(fill="x", padx=10, pady=(0, 4))
        ct.CTkLabel(
            adv_frame,
            text="Usada só para diferenciar revisões (2026.01 x\n2026.03) e não confundir com duplicata real.",
            font=(FONT_UI[0], 8), text_color=TEXT_MUTED, justify="left", wraplength=250,
        ).pack(anchor="w", padx=10, pady=(0, 10))

        self._sep(parent)

        btn_frame = ct.CTkFrame(parent, fg_color="transparent")
        btn_frame.pack(fill="x", padx=12, pady=12)

        self.verify_btn = ct.CTkButton(
            btn_frame, text="▶  CONFERIR", command=self._execute,
            fg_color=ACCENT, hover_color="#1f6feb", text_color="black",
            font=(FONT_UI[0], 13, "bold"), height=40, corner_radius=8,
        )
        self.verify_btn.pack(fill="x", pady=(0, 6))

        self.export_btn = ct.CTkButton(
            btn_frame, text="💾  EXPORTAR .TXT", command=self._export_txt,
            fg_color=SURFACE2, hover_color=BORDER, text_color=TEXT,
            font=FONT_UI, height=36, corner_radius=8, border_width=1, border_color=BORDER,
        )
        self.export_btn.pack(fill="x", pady=(0, 6))

        ct.CTkButton(
            btn_frame, text="🗑  LIMPAR", command=self._clear,
            fg_color="transparent", hover_color=SURFACE2, text_color=TEXT_MUTED,
            font=FONT_UI, height=32, corner_radius=8,
        ).pack(fill="x")

        self._sep(parent)

        ct.CTkLabel(
            parent, text="ESTATÍSTICAS", font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(14, 6))

        stats_frame = ct.CTkFrame(parent, fg_color="transparent")
        stats_frame.pack(fill="x", padx=12, pady=4)

        self.card_dwg    = self._stat_card(stats_frame, "Total DWG",       "0", ACCENT, row=0, col=0)
        self.card_pdf    = self._stat_card(stats_frame, "Total PDF",       "0", ACCENT, row=0, col=1)
        self.card_falta  = self._stat_card(stats_frame, "Faltando no PDF", "0", RED,    row=1, col=0)
        self.card_extra  = self._stat_card(stats_frame, "Extras no PDF",   "0", YELLOW, row=1, col=1)
        self.card_dup    = self._stat_card(stats_frame, "Duplicatas reais","0", PURPLE, row=2, col=0)
        self.card_rev    = self._stat_card(stats_frame, "Múltiplas revisões", "0", "#ffa657", row=2, col=1)
        self.card_ign    = self._stat_card(stats_frame, "Sem código",      "0", TEXT_MUTED, row=3, col=0)
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.columnconfigure(1, weight=1)

        self._sep(parent)
        prog_frame = ct.CTkFrame(parent, fg_color="transparent")
        prog_frame.pack(fill="x", padx=12, pady=8)

        self.status_lbl = ct.CTkLabel(
            prog_frame, text="Pronto.", font=(FONT_UI[0], 10), text_color=TEXT_MUTED,
            wraplength=250, justify="left",
        )
        self.status_lbl.pack(anchor="w", pady=(0, 4))

        self.progress = ct.CTkProgressBar(prog_frame, height=6, corner_radius=4, progress_color=ACCENT)
        self.progress.set(0)
        self.progress.pack(fill="x")

    def _build_content(self, parent):
        search_frame = ct.CTkFrame(parent, fg_color=SURFACE, corner_radius=8, height=38)
        search_frame.pack(fill="x", pady=(0, 10))
        search_frame.pack_propagate(False)

        ct.CTkLabel(search_frame, text="🔎", text_color=TEXT_MUTED).pack(side="left", padx=(12, 4))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self._on_search)
        ct.CTkEntry(
            search_frame, textvariable=self.search_var,
            placeholder_text="Filtrar por código ou nome de arquivo…",
            fg_color="transparent", border_width=0, text_color=TEXT, font=FONT_UI,
        ).pack(fill="both", expand=True, padx=4)

        self.result_box = ct.CTkTextbox(
            parent, font=FONT_MONO, corner_radius=10, fg_color=SURFACE,
            text_color=TEXT, wrap="word", activate_scrollbars=True,
        )
        self.result_box.pack(fill="both", expand=True)

        tw = getattr(self.result_box, "_textbox", self.result_box)
        for tag, cfg in TAG_CONFIG.items():
            tw.tag_configure(tag, **cfg)
        self._tw = tw

        self._write_placeholder()

    # ── widgets auxiliares ────────────────────
    def _sep(self, parent):
        ct.CTkFrame(parent, fg_color=BORDER, height=1).pack(fill="x", padx=12, pady=4)

    def _folder_row(self, parent, label, var, cmd, color=TEXT):
        frame = ct.CTkFrame(parent, fg_color=SURFACE2, corner_radius=8)
        frame.pack(fill="x", padx=8, pady=4)

        ct.CTkLabel(
            frame, text=label, font=(FONT_UI[0], 10, "bold"),
            text_color=color, width=60, anchor="w",
        ).pack(side="left", padx=(8, 2), pady=8)

        ct.CTkButton(
            frame, text="…", width=32, height=26, command=cmd,
            fg_color=BORDER, hover_color=ACCENT, text_color=TEXT, font=FONT_UI, corner_radius=4,
        ).pack(side="right", padx=(4, 6), pady=6)

        ct.CTkEntry(
            frame, textvariable=var, fg_color="transparent", border_width=0,
            text_color=TEXT, font=(FONT_UI[0], 10), placeholder_text="Selecionar pasta…",
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

    def _stat_card(self, parent, label, value, color, row=0, col=0):
        card = ct.CTkFrame(parent, fg_color=SURFACE2, corner_radius=10, height=72)
        card.grid(row=row, column=col, padx=4, pady=4, sticky="ew")
        card.pack_propagate(False)
        card.grid_propagate(False)

        ct.CTkFrame(card, fg_color=color, height=3, corner_radius=0).place(x=0, y=0, relwidth=1)
        ct.CTkLabel(card, text=label, font=(FONT_UI[0], 9), text_color=TEXT_MUTED).place(x=10, y=10)
        val_lbl = ct.CTkLabel(card, text=value, font=(FONT_UI[0], 20, "bold"), text_color=color)
        val_lbl.place(x=10, y=30)
        return val_lbl

    # ══════════════════════════════════════════
    #  AÇÕES
    # ══════════════════════════════════════════
    def _browse_dwg(self):
        d = filedialog.askdirectory(title="Pasta DWG")
        if d: self.pasta_dwg.set(d)

    def _browse_pdf(self):
        d = filedialog.askdirectory(title="Pasta PDF")
        if d: self.pasta_pdf.set(d)

    def _browse_rel(self):
        d = filedialog.askdirectory(title="Salvar relatórios em")
        if d: self.pasta_relatorios.set(d)

    def _clear(self):
        self._last_results = ""
        self.search_var.set("")
        self._reset_cards()
        self._write_placeholder()
        self.status_lbl.configure(text="Pronto.")

    def _validar_entradas(self):
        """Valida pastas, extensões e regex antes de processar. Retorna (ok, msg_erro)."""
        pasta_dwg = self.pasta_dwg.get().strip()
        pasta_pdf = self.pasta_pdf.get().strip()

        if not pasta_dwg or not pasta_pdf:
            return False, "Selecione as pastas DWG e PDF."
        if not os.path.isdir(pasta_dwg):
            return False, f"Pasta DWG não encontrada:\n{pasta_dwg}"
        if not os.path.isdir(pasta_pdf):
            return False, f"Pasta PDF não encontrada:\n{pasta_pdf}"
        if os.path.abspath(pasta_dwg) == os.path.abspath(pasta_pdf):
            return False, "As pastas DWG e PDF não podem ser a mesma pasta."
        if not os.access(pasta_dwg, os.R_OK):
            return False, f"Sem permissão de leitura na pasta DWG:\n{pasta_dwg}"
        if not os.access(pasta_pdf, os.R_OK):
            return False, f"Sem permissão de leitura na pasta PDF:\n{pasta_pdf}"

        ext_dwg = self.ext_dwg.get().strip()
        ext_pdf = self.ext_pdf.get().strip()
        if not ext_dwg.startswith("."):
            return False, "A extensão DWG deve começar com ponto, ex: .dwg"
        if not ext_pdf.startswith("."):
            return False, "A extensão PDF deve começar com ponto, ex: .pdf"

        try:
            re.compile(self.regex_codigo_str.get(), re.IGNORECASE)
        except re.error as e:
            return False, f"Regex de código inválida:\n{e}"

        try:
            re.compile(self.regex_vigencia_str.get(), re.IGNORECASE)
        except re.error as e:
            return False, f"Regex de vigência inválida:\n{e}"

        return True, ""

    def _execute(self):
        if self._processing:
            return
        ok, msg = self._validar_entradas()
        if not ok:
            messagebox.showerror("Verifique os dados", msg)
            return
        self._processing = True
        self.verify_btn.configure(state="disabled")
        self.progress.start()
        self.status_lbl.configure(text="Comparando arquivos…")
        threading.Thread(target=self._run_processing, daemon=True).start()

    def _run_processing(self):
        try:
            resultados, stats = self._processar(
                self.pasta_dwg.get().strip(),
                self.pasta_pdf.get().strip(),
                self.ext_dwg.get().strip(),
                self.ext_pdf.get().strip(),
                self.regex_codigo_str.get().strip(),
                self.regex_vigencia_str.get().strip(),
            )
            self.root.after(0, self._show_results, resultados, stats)
        except Exception as e:
            self.root.after(0, messagebox.showerror, "Erro ao processar", str(e))
        finally:
            self.root.after(0, self._finish)

    def _finish(self):
        try: self.progress.stop()
        except Exception: pass
        self.progress.set(1)
        self.verify_btn.configure(state="normal")
        self._processing = False

    def _export_txt(self):
        if not self._last_results:
            messagebox.showinfo("Exportar", "Nenhum resultado para exportar. Execute a conferência primeiro.")
            return
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        pasta_rel = self.pasta_relatorios.get().strip() or os.path.expanduser("~/Desktop")
        if not os.path.isdir(pasta_rel):
            pasta_rel = os.path.expanduser("~/Desktop")
        path = filedialog.asksaveasfilename(
            title="Salvar relatório",
            initialfile=f"conferencia_dwg_pdf_{ts}.txt",
            initialdir=pasta_rel,
            defaultextension=".txt",
            filetypes=[("Texto", "*.txt"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self._last_results)
            messagebox.showinfo("Exportado", f"Relatório salvo em:\n{path}")
        except OSError as e:
            messagebox.showerror("Erro ao salvar", str(e))

    # ── busca ──────────────────────────────────
    def _on_search(self, *_):
        term = self.search_var.get().strip().lower()
        if not self._last_results:
            return
        if not term:
            self._render_colorized(self._last_results)
            return
        linhas_filtradas = [
            line for line in self._last_results.splitlines(keepends=True)
            if term in line.lower()
        ]
        self._render_colorized("".join(linhas_filtradas))

    # ══════════════════════════════════════════
    #  LÓGICA DE PROCESSAMENTO
    # ══════════════════════════════════════════
    def _extrair_vigencia(self, nome: str, re_vigencia: "re.Pattern"):
        """Retorna o texto da vigência encontrada (ex: '2026.01') ou None."""
        m = re_vigencia.search(nome)
        if not m:
            return None
        return m.group(0).upper()

    def _listar_arquivos(self, pasta: str, extensao: str, re_codigo: "re.Pattern",
                          re_vigencia: "re.Pattern"):
        """
        Lê a pasta e agrupa por CÓDIGO FIXO (ex: FAZ-4282), filtrando
        estritamente pela extensão informada (case-insensitive).

        Retorna:
            codigos:      {codigo: [(nome, vigencia_ou_None), ...]}
            ignorados:    lista de nomes com a extensão certa mas sem código reconhecido
            total_bruto:  quantidade real de arquivos com a extensão, na pasta
                           (independente de terem código reconhecido ou não)
        """
        codigos: dict = {}
        ignorados = []
        total_bruto = 0
        ext = extensao.lower()

        try:
            entries = os.listdir(pasta)
        except PermissionError as e:
            raise RuntimeError(f"Sem permissão para ler a pasta '{pasta}': {e}") from e
        except OSError as e:
            raise RuntimeError(f"Falha ao ler a pasta '{pasta}': {e.strerror or e}") from e

        for nome in entries:
            caminho = os.path.join(pasta, nome)
            try:
                if not os.path.isfile(caminho):
                    continue
            except OSError:
                continue
            if nome.lower() in SYSTEM_FILES or nome.startswith("."):
                continue
            if not nome.lower().endswith(ext):
                continue

            total_bruto += 1

            m = re_codigo.search(nome)
            if not m:
                ignorados.append(nome)
                continue
            codigo = m.group(1).upper() if m.groups() else m.group(0).upper()
            vigencia = self._extrair_vigencia(nome, re_vigencia)
            codigos.setdefault(codigo, []).append((nome, vigencia))

        return codigos, ignorados, total_bruto

    def _processar(self, pasta_dwg, pasta_pdf, ext_dwg, ext_pdf, regex_codigo_str, regex_vigencia_str):
        re_codigo = re.compile(f"({regex_codigo_str})", re.IGNORECASE)
        re_vigencia = re.compile(regex_vigencia_str, re.IGNORECASE)

        dwg, ignorados_dwg, total_bruto_dwg = self._listar_arquivos(pasta_dwg, ext_dwg, re_codigo, re_vigencia)
        pdf, ignorados_pdf, total_bruto_pdf = self._listar_arquivos(pasta_pdf, ext_pdf, re_codigo, re_vigencia)

        codigos_dwg = set(dwg)
        codigos_pdf = set(pdf)

        faltando_no_pdf = sorted(codigos_dwg - codigos_pdf)
        extras_no_pdf   = sorted(codigos_pdf - codigos_dwg)

        def _classificar(agrupado: dict):
            """
            Para códigos com mais de 1 arquivo na mesma pasta, separa:
            - duplicatas reais: mesmo código E mesma vigência repetidos
            - revisões diferentes: mesmo código, vigências diferentes (não é erro)
            """
            duplicatas, revisoes = {}, {}
            for codigo, itens in agrupado.items():
                if len(itens) <= 1:
                    continue
                por_vigencia: dict = {}
                for nome, vig in itens:
                    chave_vig = vig if vig else "SEM VIGÊNCIA IDENTIFICADA"
                    por_vigencia.setdefault(chave_vig, []).append(nome)

                dups_deste_codigo = {v: n for v, n in por_vigencia.items() if len(n) > 1}
                if dups_deste_codigo:
                    duplicatas[codigo] = dups_deste_codigo
                if len(por_vigencia) > 1:
                    revisoes[codigo] = sorted(por_vigencia.keys())
            return duplicatas, revisoes

        dup_dwg, rev_dwg = _classificar(dwg)
        dup_pdf, rev_pdf = _classificar(pdf)
        total_dup = sum(len(v) for v in dup_dwg.values()) + sum(len(v) for v in dup_pdf.values())
        total_rev = len(rev_dwg) + len(rev_pdf)

        total_arquivos_dwg = total_bruto_dwg
        total_arquivos_pdf = total_bruto_pdf
        total_ignorados = len(ignorados_dwg) + len(ignorados_pdf)

        sep = "─" * 72
        ts = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")

        linhas = [
            sep,
            f"  CONFERÊNCIA DE ARQUIVOS  ·  DWG vs PDF  ·  {ts}",
            sep, "",
            f"  📂 Pasta DWG : {pasta_dwg}  (extensão: {ext_dwg})",
            f"  📂 Pasta PDF : {pasta_pdf}  (extensão: {ext_pdf})",
            f"  🔤 Regex de código   : {regex_codigo_str}",
            f"  🔤 Regex de vigência : {regex_vigencia_str}",
            "",
            sep,
            "  RESUMO",
            sep,
            f"    📐 Arquivos .{ext_dwg.lstrip('.')} encontrados : {total_arquivos_dwg}",
            f"    📐 Códigos únicos no DWG      : {len(dwg)}",
            f"    📄 Arquivos .{ext_pdf.lstrip('.')} encontrados : {total_arquivos_pdf}",
            f"    📄 Códigos únicos no PDF      : {len(pdf)}",
            f"    ❌ Faltando no PDF            : {len(faltando_no_pdf)}",
            f"    ⚠️  Extras no PDF (sem DWG)    : {len(extras_no_pdf)}",
            f"    ◈  Duplicatas reais (mesmo código+vigência) : {total_dup}",
            f"    🔁 Códigos com múltiplas revisões           : {total_rev}",
            f"    🚫 Arquivos sem código reconhecido          : {total_ignorados}",
            "",
        ]

        linhas += [sep, "  CÓDIGOS DO DWG SEM PDF CORRESPONDENTE", sep]
        if faltando_no_pdf:
            for codigo in faltando_no_pdf:
                for nome, _vig in dwg[codigo]:
                    linhas += [f"    ❌  {codigo}  —  {nome}"]
        else:
            linhas += ["    ✅ Nenhum código faltando. Todos os DWG têm PDF correspondente."]
        linhas += [""]

        linhas += [sep, "  CÓDIGOS DO PDF SEM DWG CORRESPONDENTE (extras)", sep]
        if extras_no_pdf:
            for codigo in extras_no_pdf:
                for nome, _vig in pdf[codigo]:
                    linhas += [f"    ⚠️  {codigo}  —  {nome}"]
        else:
            linhas += ["    ✅ Nenhum código extra no PDF."]
        linhas += [""]

        if dup_dwg or dup_pdf:
            linhas += [sep, "  DUPLICATAS REAIS (mesmo código E mesma vigência repetidos)", sep]
            for label, dup in [("DWG", dup_dwg), ("PDF", dup_pdf)]:
                if not dup:
                    continue
                linhas += [f"  ◈ {label} — {len(dup)} código(s) com duplicata real:"]
                for codigo, por_vig in sorted(dup.items()):
                    for vig, arqs in sorted(por_vig.items()):
                        linhas += [f"    ◈  {codigo}  ·  {vig}  ({len(arqs)} arquivos)"]
                        linhas += [f"       - {a}" for a in sorted(arqs)]
                linhas += [""]
        else:
            linhas += [sep, "  DUPLICATAS REAIS", sep, "    ✅ Nenhuma duplicata real encontrada.", ""]

        if rev_dwg or rev_pdf:
            linhas += [sep, "  MÚLTIPLAS REVISÕES (mesmo código, vigências diferentes — normal)", sep]
            for label, rev in [("DWG", rev_dwg), ("PDF", rev_pdf)]:
                if not rev:
                    continue
                linhas += [f"  🔁 {label} — {len(rev)} código(s) com mais de uma revisão:"]
                for codigo, vigs in sorted(rev.items()):
                    linhas += [f"    🔁  {codigo}  —  vigências: {', '.join(vigs)}"]
                linhas += [""]

        for label, ignorados in [("DWG sem código reconhecido", ignorados_dwg),
                                  ("PDF sem código reconhecido", ignorados_pdf)]:
            if ignorados:
                linhas += [f"  🚫 {label} ({len(ignorados)}):"]
                linhas += [f"      - {n}" for n in sorted(ignorados)]
                linhas += [""]

        linhas += [sep, "  Conferência finalizada.", sep]

        texto = "\n".join(linhas)
        stats = {
            "dwg": total_arquivos_dwg,
            "pdf": total_arquivos_pdf,
            "falta": len(faltando_no_pdf),
            "extra": len(extras_no_pdf),
            "dup": total_dup,
            "rev": total_rev,
            "ign": total_ignorados,
        }
        return texto, stats

    # ══════════════════════════════════════════
    #  EXIBIÇÃO
    # ══════════════════════════════════════════
    def _write_placeholder(self):
        self._tw.configure(state="normal")
        self._tw.delete("1.0", tk.END)
        self._tw.insert(
            tk.END,
            "\n\n  Selecione as pastas DWG e PDF\n  e clique em ▶ CONFERIR para iniciar.\n\n"
            "  Dica: em AVANÇADO você pode ajustar a extensão de cada\n"
            "  pasta e o padrão do código (regex) caso mude no futuro.\n",
            "muted",
        )
        self._tw.configure(state="disabled")

    def _show_results(self, resultados: str, stats: dict):
        self._last_results = resultados
        self._render_colorized(resultados)
        self.card_dwg.configure(text=str(stats["dwg"]))
        self.card_pdf.configure(text=str(stats["pdf"]))
        self.card_falta.configure(text=str(stats["falta"]))
        self.card_extra.configure(text=str(stats["extra"]))
        self.card_dup.configure(text=str(stats["dup"]))
        self.card_rev.configure(text=str(stats["rev"]))
        self.card_ign.configure(text=str(stats["ign"]))

        if stats["falta"] == 0 and stats["dup"] == 0:
            self.status_lbl.configure(text="✅ Tudo certo! Todos os DWG têm PDF correspondente.")
        elif stats["falta"] > 0:
            self.status_lbl.configure(text=f"⚠️ {stats['falta']} código(s) faltando no PDF.")
        else:
            self.status_lbl.configure(text=f"⚠️ {stats['dup']} duplicata(s) real(is) encontrada(s).")

    def _render_colorized(self, texto: str):
        self._tw.configure(state="normal")
        self._tw.delete("1.0", tk.END)

        for line in texto.splitlines(keepends=True):
            stripped = line.strip()

            if stripped.startswith("─") or stripped.startswith("="):
                tag = "muted"
            elif stripped.startswith("CONFERÊNCIA") or stripped.startswith("RESUMO") \
                    or stripped.startswith("CÓDIGOS DO") or stripped.startswith("DUPLICATAS REAIS") \
                    or stripped.startswith("MÚLTIPLAS REVISÕES"):
                tag = "header"
            elif stripped.startswith("◈"):
                tag = "dup"
            elif stripped.startswith("🔁"):
                tag = "rev"
            elif "❌" in stripped:
                tag = "err"
            elif "✅" in stripped:
                tag = "ok"
            elif "⚠️" in stripped or "🚫" in stripped:
                tag = "warn"
            elif stripped.startswith("📂") or stripped.startswith("📐") \
                    or stripped.startswith("📄") or stripped.startswith("🔤"):
                tag = "muted"
            else:
                tag = None

            if tag:
                self._tw.insert(tk.END, line, tag)
            else:
                self._tw.insert(tk.END, line)

        self._tw.configure(state="disabled")
        self._tw.see(tk.END)

    def _reset_cards(self):
        for card in (self.card_dwg, self.card_pdf, self.card_falta,
                     self.card_extra, self.card_dup, self.card_rev, self.card_ign):
            card.configure(text="0")

    def _tick_clock(self):
        now = datetime.datetime.now().strftime("%d/%m/%Y  %H:%M:%S")
        self.clock_lbl.configure(text=now)
        self.root.after(1000, self._tick_clock)


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    try:
        app = ct.CTk()
        ConferenciaDwgPdf(app)
        app.mainloop()
    except Exception as _err:
        import tkinter as _tk
        from tkinter import messagebox as _mb
        _r = _tk.Tk()
        _r.withdraw()
        _mb.showerror(
            "Erro ao iniciar",
            f"O programa encontrou um erro ao iniciar:\n\n{type(_err).__name__}: {_err}\n\n"
            f"Verifique se o customtkinter está instalado:\n"
            f"  pip install customtkinter",
        )
        _r.destroy()
        raise