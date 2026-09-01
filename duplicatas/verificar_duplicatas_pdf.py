# -*- coding: utf-8 -*-
"""
Verificador de Duplicatas PDF v1.0
Detecta arquivos .pdf duplicados ou com nomes similares (typos, variações)

Requisitos:
    pip install customtkinter
"""

import os
import re
import csv
import threading
import datetime
from pathlib import Path
from difflib import SequenceMatcher
from collections import defaultdict

import customtkinter as ct
import tkinter as tk
from tkinter import filedialog, messagebox


# ─────────────────────────────────────────────
#  PALETA & CONSTANTES
# ─────────────────────────────────────────────
BG         = "#0d1117"
SURFACE    = "#161b22"
SURFACE2   = "#1c2333"
BORDER     = "#30363d"
ACCENT     = "#f85149"   # vermelho PDF
GREEN      = "#3fb950"
RED        = "#f85149"
YELLOW     = "#d29922"
PURPLE     = "#bc8cff"
ORANGE     = "#ffa657"
TEXT       = "#e6edf3"
TEXT_MUTED = "#8b949e"
FONT_MONO  = ("Cascadia Code", 11) if os.name == "nt" else ("Menlo", 11)
FONT_UI    = ("Segoe UI", 11)      if os.name == "nt" else ("SF Pro Display", 11)

TAG_CONFIG = {
    "ok":      {"foreground": GREEN},
    "err":     {"foreground": RED},
    "warn":    {"foreground": YELLOW},
    "header":  {"foreground": ACCENT,  "font": (FONT_MONO[0], 12, "bold")},
    "code":    {"foreground": PURPLE,  "font": (FONT_MONO[0], 11, "bold")},
    "ref":     {"foreground": ORANGE,  "font": (FONT_MONO[0], 11, "bold")},
    "score":   {"foreground": "#79c0ff"},
    "muted":   {"foreground": TEXT_MUTED},
    "dup":     {"foreground": "#bc8cff", "font": (FONT_MONO[0], 11, "bold")},
}


# ─────────────────────────────────────────────
#  LÓGICA DE DETECÇÃO
# ─────────────────────────────────────────────
def normalizar(nome: str) -> str:
    nome = Path(nome).stem
    nome = nome.upper()
    nome = re.sub(r'\s+', ' ', nome).strip()
    return nome

def similaridade(a: str, b: str) -> float:
    return SequenceMatcher(None, a, b).ratio()

def extrair_codigo(nome: str):
    m = re.match(r'^([A-Z]+-\d+)', nome.upper())
    return m.group(1) if m else None

def agrupar_por_codigo(arquivos):
    grupos = defaultdict(list)
    for arq in arquivos:
        codigo = extrair_codigo(arq) or "SEM_CODIGO"
        grupos[codigo].append(arq)
    return grupos

def encontrar_duplicados(pasta: str, threshold: float) -> list:
    pasta_path = Path(pasta)
    if not pasta_path.exists():
        raise FileNotFoundError(f"Pasta não encontrada: {pasta}")

    arquivos = sorted([f.name for f in pasta_path.glob("*.pdf")])
    if not arquivos:
        return []

    grupos_codigo = agrupar_por_codigo(arquivos)
    visitados = set()
    grupos_duplicados = []

    for _codigo, membros in grupos_codigo.items():
        for i in range(len(membros)):
            arq_a = membros[i]
            if arq_a in visitados:
                continue
            grupo_atual = [arq_a]

            for j in range(i + 1, len(membros)):
                arq_b = membros[j]
                if arq_b in visitados:
                    continue
                score = similaridade(normalizar(arq_a), normalizar(arq_b))
                if score >= threshold:
                    grupo_atual.append(arq_b)

            if len(grupo_atual) > 1:
                ref_norm = normalizar(grupo_atual[0])
                detalhes = [
                    {"arquivo": arq, "score": similaridade(ref_norm, normalizar(arq))}
                    for arq in grupo_atual
                ]
                codigo_grupo = extrair_codigo(grupo_atual[0]) or "SEM_CODIGO"
                grupos_duplicados.append({
                    "codigo": codigo_grupo,
                    "arquivos": detalhes,
                    "total": len(grupo_atual),
                })
                for arq in grupo_atual:
                    visitados.add(arq)

    return grupos_duplicados


# ─────────────────────────────────────────────
#  JANELA PRINCIPAL
# ─────────────────────────────────────────────
class VerificadorDuplicatasPDF:
    def __init__(self, root: ct.CTk):
        self.root = root
        self.root.title("Verificador de Duplicatas PDF v1.0")
        self.root.geometry("1100x820")
        self.root.minsize(900, 600)

        ct.set_appearance_mode("dark")
        ct.set_default_color_theme("dark-blue")
        self.root.configure(fg_color=BG)

        self.pasta_pdf        = tk.StringVar()
        self.pasta_relatorios = tk.StringVar(value=os.path.expanduser("~/Desktop"))
        self.threshold_var    = tk.DoubleVar(value=0.85)
        self._processing      = False
        self._last_results    = ""
        self._last_grupos     = []

        self._build_ui()

    def _build_ui(self):
        topbar = ct.CTkFrame(self.root, fg_color=SURFACE, corner_radius=0, height=56)
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)

        ct.CTkLabel(
            topbar,
            text="  📄  VERIFICADOR DE DUPLICATAS PDF",
            font=(FONT_UI[0], 16, "bold"),
            text_color=ACCENT,
        ).pack(side="left", padx=20)

        ct.CTkLabel(
            topbar, text="v1.0",
            font=(FONT_UI[0], 11), text_color=TEXT_MUTED,
        ).pack(side="left")

        self.clock_lbl = ct.CTkLabel(topbar, text="", font=(FONT_UI[0], 11), text_color=TEXT_MUTED)
        self.clock_lbl.pack(side="right", padx=20)
        self._tick_clock()

        main = ct.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=12)

        sidebar_outer = ct.CTkFrame(main, fg_color=SURFACE, corner_radius=12, width=300)
        sidebar_outer.pack(side="left", fill="y", padx=(0, 12))
        sidebar_outer.pack_propagate(False)

        sidebar = ct.CTkScrollableFrame(
            sidebar_outer, fg_color="transparent",
            scrollbar_button_color=BORDER,
            scrollbar_button_hover_color=ACCENT,
        )
        sidebar.pack(fill="both", expand=True)

        content = ct.CTkFrame(main, fg_color="transparent")
        content.pack(side="left", fill="both", expand=True)

        self._build_sidebar(sidebar)
        self._build_content(content)

    def _build_sidebar(self, parent):
        ct.CTkLabel(
            parent, text="CONFIGURAÇÃO",
            font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(18, 6))

        self._sep(parent)

        self._folder_row(parent, "PDF",        self.pasta_pdf,        self._browse_pdf, ACCENT)
        self._folder_row(parent, "Relatórios", self.pasta_relatorios, self._browse_rel, TEXT_MUTED)

        self._sep(parent)

        ct.CTkLabel(
            parent, text="SENSIBILIDADE",
            font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(12, 4))

        slider_frame = ct.CTkFrame(parent, fg_color="transparent")
        slider_frame.pack(fill="x", padx=12, pady=(0, 6))

        self.threshold_lbl = ct.CTkLabel(
            slider_frame,
            text=f"{self.threshold_var.get():.0%}",
            font=(FONT_UI[0], 18, "bold"),
            text_color=ACCENT,
        )
        self.threshold_lbl.pack(anchor="w", padx=4, pady=(0, 4))

        ct.CTkSlider(
            slider_frame,
            from_=0.70, to=0.99,
            variable=self.threshold_var,
            command=self._on_slider,
            progress_color=ACCENT,
            button_color=ACCENT,
            button_hover_color="#c0392b",
        ).pack(fill="x", padx=4)

        tips = ct.CTkFrame(slider_frame, fg_color=SURFACE2, corner_radius=6)
        tips.pack(fill="x", padx=0, pady=(8, 0))
        ct.CTkLabel(
            tips,
            text="  70%  — mais abrangente (pode ter falsos+)\n"
                 "  85%  — recomendado (typos, nums inseridos)\n"
                 "  99%  — apenas diferenças de 1-2 caracteres",
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED, justify="left",
        ).pack(anchor="w", padx=8, pady=6)

        self._sep(parent)

        btn_frame = ct.CTkFrame(parent, fg_color="transparent")
        btn_frame.pack(fill="x", padx=12, pady=12)

        self.verify_btn = ct.CTkButton(
            btn_frame,
            text="▶  VERIFICAR",
            command=self._execute,
            fg_color=ACCENT, hover_color="#c0392b",
            text_color="white",
            font=(FONT_UI[0], 13, "bold"),
            height=40, corner_radius=8,
        )
        self.verify_btn.pack(fill="x", pady=(0, 6))

        ct.CTkButton(
            btn_frame,
            text="💾  EXPORTAR .TXT",
            command=self._export_txt,
            fg_color=SURFACE2, hover_color=BORDER,
            text_color=TEXT, font=FONT_UI,
            height=36, corner_radius=8,
            border_width=1, border_color=BORDER,
        ).pack(fill="x", pady=(0, 6))

        ct.CTkButton(
            btn_frame,
            text="📊  EXPORTAR .CSV",
            command=self._export_csv,
            fg_color=SURFACE2, hover_color=BORDER,
            text_color=TEXT, font=FONT_UI,
            height=36, corner_radius=8,
            border_width=1, border_color=BORDER,
        ).pack(fill="x", pady=(0, 6))

        ct.CTkButton(
            btn_frame,
            text="🗑  LIMPAR",
            command=self._clear,
            fg_color="transparent", hover_color=SURFACE2,
            text_color=TEXT_MUTED, font=FONT_UI,
            height=32, corner_radius=8,
        ).pack(fill="x")

        self._sep(parent)

        ct.CTkLabel(
            parent, text="ESTATÍSTICAS",
            font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(14, 6))

        stats_frame = ct.CTkFrame(parent, fg_color="transparent")
        stats_frame.pack(fill="x", padx=12, pady=4)
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.columnconfigure(1, weight=1)

        self.card_total    = self._stat_card(stats_frame, "Total PDF",   "0", ACCENT,  row=0, col=0)
        self.card_grupos   = self._stat_card(stats_frame, "Grupos dup.", "0", RED,    row=0, col=1)
        self.card_afetados = self._stat_card(stats_frame, "Afetados",   "0", YELLOW, row=1, col=0)
        self.card_ok       = self._stat_card(stats_frame, "Únicos OK",  "0", GREEN,  row=1, col=1)

        self._sep(parent)

        prog_frame = ct.CTkFrame(parent, fg_color="transparent")
        prog_frame.pack(fill="x", padx=12, pady=8)

        self.status_lbl = ct.CTkLabel(
            prog_frame, text="Pronto.",
            font=(FONT_UI[0], 10), text_color=TEXT_MUTED,
            wraplength=240, justify="left",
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
            search_frame,
            textvariable=self.search_var,
            placeholder_text="Filtrar por código, nome ou score…",
            fg_color="transparent", border_width=0,
            text_color=TEXT, font=FONT_UI,
        ).pack(fill="both", expand=True, padx=4)

        self.result_box = ct.CTkTextbox(
            parent, font=FONT_MONO, corner_radius=10,
            fg_color=SURFACE, text_color=TEXT, wrap="word",
            activate_scrollbars=True,
        )
        self.result_box.pack(fill="both", expand=True)

        tw = getattr(self.result_box, "_textbox", self.result_box)
        for tag, cfg in TAG_CONFIG.items():
            tw.tag_configure(tag, **cfg)
        self._tw = tw

        self._write_placeholder()

    def _sep(self, parent):
        ct.CTkFrame(parent, fg_color=BORDER, height=1).pack(fill="x", padx=12, pady=4)

    def _folder_row(self, parent, label, var, cmd, color=TEXT):
        frame = ct.CTkFrame(parent, fg_color=SURFACE2, corner_radius=8)
        frame.pack(fill="x", padx=8, pady=4)

        ct.CTkLabel(
            frame, text=label,
            font=(FONT_UI[0], 10, "bold"), text_color=color, width=70, anchor="w",
        ).pack(side="left", padx=(8, 2), pady=8)

        ct.CTkButton(
            frame, text="…", width=32, height=26, command=cmd,
            fg_color=BORDER, hover_color=ACCENT, text_color=TEXT,
            font=FONT_UI, corner_radius=4,
        ).pack(side="right", padx=(4, 6), pady=6)

        ct.CTkEntry(
            frame, textvariable=var,
            fg_color="transparent", border_width=0,
            text_color=TEXT, font=(FONT_UI[0], 10),
            placeholder_text="Selecionar pasta…",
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

    def _browse_pdf(self):
        d = filedialog.askdirectory(title="Selecionar Pasta PDF")
        if d:
            self.pasta_pdf.set(d)

    def _browse_rel(self):
        d = filedialog.askdirectory(title="Salvar Relatórios Em")
        if d:
            self.pasta_relatorios.set(d)

    def _on_slider(self, val):
        self.threshold_lbl.configure(text=f"{float(val):.0%}")

    def _clear(self):
        self._last_results = ""
        self._last_grupos  = []
        self.search_var.set("")
        for card in (self.card_total, self.card_grupos, self.card_afetados, self.card_ok):
            card.configure(text="0")
        self._write_placeholder()
        self.status_lbl.configure(text="Pronto.")
        self.progress.set(0)

    def _execute(self):
        if self._processing:
            return
        if not self.pasta_pdf.get():
            messagebox.showerror("Campo obrigatório", "Selecione a pasta PDF.")
            return
        self._processing = True
        self.verify_btn.configure(state="disabled")
        self.progress.start()
        self.status_lbl.configure(text="Varrendo arquivos .pdf…")
        threading.Thread(target=self._run_processing, daemon=True).start()

    def _run_processing(self):
        try:
            grupos, texto, stats = self._processar(
                self.pasta_pdf.get(),
                self.threshold_var.get(),
            )
            self.root.after(0, self._show_results, grupos, texto, stats)
        except Exception as e:
            self.root.after(0, messagebox.showerror, "Erro", str(e))
        finally:
            self.root.after(0, self._finish)

    def _finish(self):
        try:
            self.progress.stop()
        except Exception:
            pass
        self.progress.set(1)
        self.verify_btn.configure(state="normal")
        self._processing = False

    def _export_txt(self):
        if not self._last_results:
            messagebox.showinfo("Exportar", "Execute a verificação primeiro.")
            return
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = filedialog.asksaveasfilename(
            title="Salvar relatório TXT",
            initialfile=f"duplicatas_pdf_{ts}.txt",
            initialdir=self.pasta_relatorios.get(),
            defaultextension=".txt",
            filetypes=[("Texto", "*.txt"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self._last_results)
            messagebox.showinfo("Exportado", f"Relatório TXT salvo em:\n{path}")
        except OSError as e:
            messagebox.showerror("Erro ao salvar", str(e))

    def _export_csv(self):
        if not self._last_grupos:
            messagebox.showinfo("Exportar", "Execute a verificação primeiro.")
            return
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = filedialog.asksaveasfilename(
            title="Salvar relatório CSV",
            initialfile=f"duplicatas_pdf_{ts}.csv",
            initialdir=self.pasta_relatorios.get(),
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(["Grupo", "Codigo", "Arquivo", "Score_Similaridade", "Referencia"])
                for idx, grupo in enumerate(self._last_grupos, 1):
                    for item in grupo["arquivos"]:
                        w.writerow([
                            idx,
                            grupo["codigo"],
                            item["arquivo"],
                            f"{item['score']:.4f}",
                            "SIM" if item["score"] >= 0.9999 else "NÃO",
                        ])
            messagebox.showinfo("Exportado", f"Relatório CSV salvo em:\n{path}")
        except OSError as e:
            messagebox.showerror("Erro ao salvar", str(e))

    def _on_search(self, *_):
        term = self.search_var.get().strip().lower()
        if not self._last_results:
            return
        if not term:
            self._render_colorized(self._last_results)
            return
        filtered = []
        block: list = []
        for line in self._last_results.splitlines(keepends=True):
            block.append(line)
            if line.strip() == "":
                if any(term in l.lower() for l in block):
                    filtered.extend(block)
                block = []
        if block and any(term in l.lower() for l in block):
            filtered.extend(block)
        self._render_colorized("".join(filtered))

    def _processar(self, pasta_pdf, threshold):
        pasta_path = Path(pasta_pdf)
        todos_pdf  = sorted([f.name for f in pasta_path.glob("*.pdf")])
        total_pdf  = len(todos_pdf)

        grupos     = encontrar_duplicados(pasta_pdf, threshold)

        afetados   = sum(g["total"] for g in grupos)
        unicos_ok  = total_pdf - afetados

        ts  = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
        sep = "─" * 72

        linhas = [
            sep,
            f"  RELATÓRIO DE DUPLICATAS .PDF  ·  {ts}",
            f"  Pasta     : {pasta_path.resolve()}",
            f"  Threshold : {threshold:.0%}",
            sep, "",
        ]

        if not grupos:
            linhas += [
                "  ✅ Nenhum duplicado ou arquivo similar encontrado!",
                f"     {total_pdf} arquivo(s) verificado(s) — todos únicos.",
                "",
            ]
        else:
            linhas += [
                f"  ⚠️  {len(grupos)} grupo(s) com possíveis duplicatas encontrado(s)",
                f"  📄 Arquivos afetados: {afetados}  |  Únicos OK: {unicos_ok}",
                "",
            ]

            for idx, grupo in enumerate(grupos, 1):
                linhas += [
                    sep,
                    f"  GRUPO {idx:03d}  ·  {grupo['codigo']}  ·  {grupo['total']} arquivos similares",
                    sep,
                ]
                for item in grupo["arquivos"]:
                    if item["score"] >= 0.9999:
                        marcador = "★ REFERÊNCIA"
                    else:
                        marcador = f"  {item['score']:.1%} similar"
                    linhas.append(f"  [{marcador}]  {item['arquivo']}")
                linhas.append("")

        linhas += [
            sep,
            "  RESUMO",
            sep,
            f"    📂 Total de arquivos .pdf : {total_pdf}",
            f"    🔴 Grupos com duplicatas  : {len(grupos)}",
            f"    ⚠️  Arquivos afetados      : {afetados}",
            f"    ✅ Arquivos únicos (OK)   : {unicos_ok}",
            "",
        ]

        texto = "\n".join(linhas)
        stats = {
            "total":    total_pdf,
            "grupos":   len(grupos),
            "afetados": afetados,
            "ok":       unicos_ok,
        }
        self._last_grupos = grupos
        return grupos, texto, stats

    def _write_placeholder(self):
        self._tw.configure(state="normal")
        self._tw.delete("1.0", tk.END)
        self._tw.insert(
            tk.END,
            "\n\n  Selecione a pasta PDF na sidebar\n"
            "  ajuste a sensibilidade e clique em ▶ VERIFICAR.\n\n"
            "  O verificador detecta:\n"
            "    • Arquivos exatamente iguais (mesmo nome)\n"
            "    • Nomes com typos (ex: RELATORIO FINAL → RELATORIO FINALL)\n"
            "    • Números ou caracteres inseridos erroneamente\n"
            "    • Variações sutis no nome do documento\n",
            "muted",
        )
        self._tw.configure(state="disabled")

    def _show_results(self, grupos, texto: str, stats: dict):
        self._last_results = texto
        self._render_colorized(texto)
        self.card_total.configure(text=str(stats["total"]))
        self.card_grupos.configure(text=str(stats["grupos"]))
        self.card_afetados.configure(text=str(stats["afetados"]))
        self.card_ok.configure(text=str(stats["ok"]))

        if stats["grupos"] == 0:
            self.status_lbl.configure(text=f"✅ Tudo OK! {stats['total']} arquivo(s) — todos únicos.")
        else:
            self.status_lbl.configure(
                text=f"⚠️ {stats['grupos']} grupo(s) com duplicatas. {stats['afetados']} arquivo(s) afetados."
            )

    def _render_colorized(self, texto: str):
        self._tw.configure(state="normal")
        self._tw.delete("1.0", tk.END)

        for line in texto.splitlines(keepends=True):
            stripped = line.strip()

            if stripped.startswith("─"):
                tag = "muted"
            elif stripped.startswith("RELATÓRIO") or stripped.startswith("RESUMO"):
                tag = "header"
            elif stripped.startswith("GRUPO"):
                tag = "dup"
            elif stripped.startswith("★ REFERÊNCIA") or "[★" in stripped:
                tag = "ref"
            elif "similar]" in stripped or "% similar" in stripped:
                tag = "score"
            elif "✅" in stripped:
                tag = "ok"
            elif "❌" in stripped or "🔴" in stripped:
                tag = "err"
            elif "⚠️" in stripped or "🚫" in stripped:
                tag = "warn"
            elif stripped.startswith("📂") or stripped.startswith("//"):
                tag = "muted"
            elif re.match(r'^\[', stripped) and "REFERÊNCIA" in stripped:
                tag = "ref"
            elif re.match(r'^\[', stripped):
                tag = "score"
            else:
                tag = None

            if tag:
                self._tw.insert(tk.END, line, tag)
            else:
                self._tw.insert(tk.END, line)

        self._tw.configure(state="disabled")
        self._tw.see("1.0")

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
        VerificadorDuplicatasPDF(app)
        app.mainloop()
    except Exception as _err:
        import tkinter as _tk
        from tkinter import messagebox as _mb
        _r = _tk.Tk()
        _r.withdraw()
        _mb.showerror(
            "Erro ao iniciar",
            f"O programa encontrou um erro ao iniciar:\n\n"
            f"{type(_err).__name__}: {_err}\n\n"
            f"Verifique se o customtkinter está instalado:\n"
            f"  pip install customtkinter",
        )
        _r.destroy()
        raise