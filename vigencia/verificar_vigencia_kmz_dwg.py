# -*- coding: utf-8 -*-
"""
Verificador de Vigência v2.0
Requisitos:
    pip install customtkinter
    (Pillow é opcional — melhora ícones, mas não é obrigatório)
"""

import os
import re
import threading
import datetime
from calendar import month_name

import customtkinter as ct
import tkinter as tk
from tkinter import filedialog, messagebox

try:
    from PIL import Image, ImageDraw, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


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

# Tags de cor para o Textbox
TAG_CONFIG = {
    "ok":       {"foreground": GREEN},
    "err":      {"foreground": RED},
    "warn":     {"foreground": YELLOW},
    "header":   {"foreground": ACCENT,  "font": (FONT_MONO[0], 12, "bold")},
    "code":     {"foreground": PURPLE,  "font": (FONT_MONO[0], 11, "bold")},
    "muted":    {"foreground": TEXT_MUTED},
    "label_dwg":{"foreground": "#79c0ff"},
    "label_kmz":{"foreground": "#ffa657"},
    "dup":      {"foreground": "#bc8cff", "font": (FONT_MONO[0], 11, "bold")},
}


# ─────────────────────────────────────────────
#  JANELA PRINCIPAL
# ─────────────────────────────────────────────
class VerificadorVigencia:
    def __init__(self, root: ct.CTk):
        self.root = root
        self.root.title("Verificador de Vigência v2.0")
        self.root.geometry("1100x820")
        self.root.minsize(900, 600)

        ct.set_appearance_mode("dark")
        ct.set_default_color_theme("dark-blue")
        self.root.configure(fg_color=BG)

        # ── variáveis de estado ──────────────────
        self.pasta_dwg        = tk.StringVar()
        self.pasta_kmz        = tk.StringVar()
        self.pasta_relatorios = tk.StringVar(value=os.path.expanduser("~/Desktop"))
        self._processing         = False
        self._last_results       = ""   # guarda texto para exportar
        self.detectar_duplicatas = tk.BooleanVar(value=False)

        # ── regex ────────────────────────────────
        self.re_codigo   = re.compile(r'(FAZ-\d{4})', re.IGNORECASE)
        self.re_vigencia = re.compile(r'(\d{4})\.(\d{2})([A-Z]?)', re.IGNORECASE)

        self._build_ui()

    # ══════════════════════════════════════════
    #  CONSTRUÇÃO DA UI
    # ══════════════════════════════════════════
    def _build_ui(self):
        # ── título / topbar ──────────────────────
        topbar = ct.CTkFrame(self.root, fg_color=SURFACE, corner_radius=0, height=56)
        topbar.pack(fill="x", side="top")
        topbar.pack_propagate(False)

        ct.CTkLabel(
            topbar,
            text="  ⬡  VERIFICADOR DE VIGÊNCIA",
            font=(FONT_UI[0], 16, "bold"),
            text_color=ACCENT,
        ).pack(side="left", padx=20, pady=0)

        ct.CTkLabel(
            topbar,
            text="v2.0",
            font=(FONT_UI[0], 11),
            text_color=TEXT_MUTED,
        ).pack(side="left")

        self.clock_lbl = ct.CTkLabel(topbar, text="", font=(FONT_UI[0], 11), text_color=TEXT_MUTED)
        self.clock_lbl.pack(side="right", padx=20)
        self._tick_clock()

        # ── layout principal (sidebar + conteúdo) ─
        main = ct.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=12)

        sidebar_outer = ct.CTkFrame(main, fg_color=SURFACE, corner_radius=12, width=300)
        sidebar_outer.pack(side="left", fill="y", padx=(0, 12))
        sidebar_outer.pack_propagate(False)

        sidebar = ct.CTkScrollableFrame(
            sidebar_outer,
            fg_color="transparent",
            scrollbar_button_color=BORDER,
            scrollbar_button_hover_color=ACCENT,
        )
        sidebar.pack(fill="both", expand=True)

        content = ct.CTkFrame(main, fg_color="transparent")
        content.pack(side="left", fill="both", expand=True)

        self._build_sidebar(sidebar)
        self._build_content(content)

    # ── SIDEBAR ──────────────────────────────────
    def _build_sidebar(self, parent):
        ct.CTkLabel(
            parent, text="CONFIGURAÇÃO",
            font=(FONT_UI[0], 10, "bold"),
            text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(18, 6))

        self._sep(parent)

        # Pastas
        self._folder_row(parent, "DWG",       self.pasta_dwg,        self._browse_dwg,  "#79c0ff")
        self._folder_row(parent, "KMZ",       self.pasta_kmz,        self._browse_kmz,  "#ffa657")
        self._folder_row(parent, "Relatórios",self.pasta_relatorios, self._browse_rel,  TEXT_MUTED)

        self._sep(parent)

        # ── Botões de ação (logo após as pastas, sempre visíveis) ──
        btn_frame = ct.CTkFrame(parent, fg_color="transparent")
        btn_frame.pack(fill="x", padx=12, pady=12)

        self.verify_btn = ct.CTkButton(
            btn_frame,
            text="▶  VERIFICAR",
            command=self._execute,
            fg_color=ACCENT,
            hover_color="#1f6feb",
            text_color="black",
            font=(FONT_UI[0], 13, "bold"),
            height=40,
            corner_radius=8,
        )
        self.verify_btn.pack(fill="x", pady=(0, 6))

        self.export_btn = ct.CTkButton(
            btn_frame,
            text="💾  EXPORTAR .TXT",
            command=self._export_txt,
            fg_color=SURFACE2,
            hover_color=BORDER,
            text_color=TEXT,
            font=FONT_UI,
            height=36,
            corner_radius=8,
            border_width=1,
            border_color=BORDER,
        )
        self.export_btn.pack(fill="x", pady=(0, 6))

        ct.CTkButton(
            btn_frame,
            text="🗑  LIMPAR",
            command=self._clear,
            fg_color="transparent",
            hover_color=SURFACE2,
            text_color=TEXT_MUTED,
            font=FONT_UI,
            height=32,
            corner_radius=8,
        ).pack(fill="x")

        self._sep(parent)

        # ── Estatísticas ──────────────────────────
        ct.CTkLabel(
            parent, text="ESTATÍSTICAS",
            font=(FONT_UI[0], 10, "bold"),
            text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(14, 6))

        stats_frame = ct.CTkFrame(parent, fg_color="transparent")
        stats_frame.pack(fill="x", padx=12, pady=4)

        self.card_ok    = self._stat_card(stats_frame, "OK",          "0", GREEN,  row=0, col=0)
        self.card_err   = self._stat_card(stats_frame, "Divergentes", "0", RED,    row=0, col=1)
        self.card_warn  = self._stat_card(stats_frame, "Ignorados",   "0", YELLOW, row=1, col=0)
        self.card_total = self._stat_card(stats_frame, "Total",       "0", ACCENT, row=1, col=1)
        stats_frame.columnconfigure(0, weight=1)
        stats_frame.columnconfigure(1, weight=1)

        self._sep(parent)

        # ── Duplicatas ────────────────────────────
        ct.CTkLabel(
            parent, text="DUPLICATAS",
            font=(FONT_UI[0], 10, "bold"),
            text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=16, pady=(12, 4))

        ct.CTkCheckBox(
            parent,
            text="Detectar duplicatas",
            variable=self.detectar_duplicatas,
            font=(FONT_UI[0], 10), text_color=TEXT,
            fg_color="#bc8cff", hover_color="#9b59b6", checkmark_color="white",
        ).pack(anchor="w", padx=20, pady=(0, 2))

        ct.CTkLabel(
            parent,
            text="Detecta se o mesmo código FAZ-XXXX\naparece mais de uma vez na mesma pasta.\nDuplicatas aparecem em roxo no resultado.",
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED,
            justify="left", wraplength=240,
        ).pack(anchor="w", padx=20, pady=(0, 6))

        dup_frame = ct.CTkFrame(parent, fg_color="transparent")
        dup_frame.pack(fill="x", padx=12, pady=(0, 4))
        dup_frame.columnconfigure(0, weight=1)
        self.card_dup = self._stat_card(dup_frame, "Duplicatas", "0", "#bc8cff", row=0, col=0)

        # Barra de progresso
        self._sep(parent)
        prog_frame = ct.CTkFrame(parent, fg_color="transparent")
        prog_frame.pack(fill="x", padx=12, pady=8)

        self.status_lbl = ct.CTkLabel(
            prog_frame, text="Pronto.",
            font=(FONT_UI[0], 10),
            text_color=TEXT_MUTED,
            wraplength=240,
            justify="left",
        )
        self.status_lbl.pack(anchor="w", pady=(0, 4))

        self.progress = ct.CTkProgressBar(prog_frame, height=6, corner_radius=4, progress_color=ACCENT)
        self.progress.set(0)
        self.progress.pack(fill="x")

    # ── CONTEÚDO (resultados) ─────────────────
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
            placeholder_text="Filtrar por código ou vigência…",
            fg_color="transparent",
            border_width=0,
            text_color=TEXT,
            font=FONT_UI,
        ).pack(fill="both", expand=True, padx=4)

        # Textbox de resultados
        self.result_box = ct.CTkTextbox(
            parent,
            font=FONT_MONO,
            corner_radius=10,
            fg_color=SURFACE,
            text_color=TEXT,
            wrap="word",
            activate_scrollbars=True,
        )
        self.result_box.pack(fill="both", expand=True)

        # Configurar tags de cor no widget interno
        tw = getattr(self.result_box, "_textbox", self.result_box)
        for tag, cfg in TAG_CONFIG.items():
            tw.tag_configure(tag, **cfg)
        self._tw = tw  # atalho

        self._write_placeholder()

    # ══════════════════════════════════════════
    #  WIDGETS AUXILIARES
    # ══════════════════════════════════════════
    def _sep(self, parent):
        ct.CTkFrame(parent, fg_color=BORDER, height=1).pack(fill="x", padx=12, pady=4)

    def _folder_row(self, parent, label, var, cmd, color=TEXT):
        frame = ct.CTkFrame(parent, fg_color=SURFACE2, corner_radius=8)
        frame.pack(fill="x", padx=8, pady=4)

        ct.CTkLabel(
            frame, text=label,
            font=(FONT_UI[0], 10, "bold"),
            text_color=color, width=60, anchor="w",
        ).pack(side="left", padx=(8, 2), pady=8)

        # Botão "..." fica à direita primeiro para garantir que nunca seja cortado
        ct.CTkButton(
            frame, text="…", width=32, height=26,
            command=cmd,
            fg_color=BORDER, hover_color=ACCENT,
            text_color=TEXT, font=FONT_UI,
            corner_radius=4,
        ).pack(side="right", padx=(4, 6), pady=6)

        ct.CTkEntry(
            frame, textvariable=var,
            fg_color="transparent", border_width=0,
            text_color=TEXT, font=(FONT_UI[0], 10),
            placeholder_text="Selecionar pasta…",
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

    def _stat_card(self, parent, label, value, color, row=0, col=0):
        """Card em grid 2x2 com altura adequada."""
        card = ct.CTkFrame(parent, fg_color=SURFACE2, corner_radius=10, height=72)
        card.grid(row=row, column=col, padx=4, pady=4, sticky="ew")
        card.pack_propagate(False)
        card.grid_propagate(False)

        # barra colorida no topo
        ct.CTkFrame(card, fg_color=color, height=3, corner_radius=0).place(x=0, y=0, relwidth=1)
        ct.CTkLabel(
            card, text=label,
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED,
        ).place(x=10, y=10)
        val_lbl = ct.CTkLabel(
            card, text=value,
            font=(FONT_UI[0], 20, "bold"), text_color=color,
        )
        val_lbl.place(x=10, y=30)
        return val_lbl

    # ══════════════════════════════════════════
    #  AÇÕES
    # ══════════════════════════════════════════
    def _browse_dwg(self):
        d = filedialog.askdirectory(title="Pasta DWG")
        if d: self.pasta_dwg.set(d)

    def _browse_kmz(self):
        d = filedialog.askdirectory(title="Pasta KMZ")
        if d: self.pasta_kmz.set(d)

    def _browse_rel(self):
        d = filedialog.askdirectory(title="Salvar relatórios em")
        if d: self.pasta_relatorios.set(d)

    def _clear(self):
        self._last_results = ""
        self.search_var.set("")
        self._reset_cards()
        self._write_placeholder()
        self.status_lbl.configure(text="Pronto.")

    def _execute(self):
        if self._processing:
            return
        if not self.pasta_dwg.get() or not self.pasta_kmz.get():
            messagebox.showerror("Campos obrigatórios", "Selecione as pastas DWG e KMZ.")
            return
        self._processing = True
        self.verify_btn.configure(state="disabled")
        self.progress.start()
        self.status_lbl.configure(text="Processando arquivos…")
        threading.Thread(target=self._run_processing, daemon=True).start()

    def _run_processing(self):
        try:
            resultados, stats = self._processar(
                self.pasta_dwg.get(),
                self.pasta_kmz.get(),
                self.pasta_relatorios.get(),
            )
            self.root.after(0, self._show_results, resultados, stats)
        except Exception as e:
            self.root.after(0, messagebox.showerror, "Erro", str(e))
        finally:
            self.root.after(0, self._finish)

    def _finish(self):
        try: self.progress.stop()
        except: pass
        self.progress.set(1)
        self.verify_btn.configure(state="normal")
        self._processing = False

    def _export_txt(self):
        if not self._last_results:
            messagebox.showinfo("Exportar", "Nenhum resultado para exportar. Execute a verificação primeiro.")
            return
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        default = os.path.join(self.pasta_relatorios.get(), f"relatorio_vigencia_{ts}.txt")
        path = filedialog.asksaveasfilename(
            title="Salvar relatório",
            initialfile=f"relatorio_vigencia_{ts}.txt",
            initialdir=self.pasta_relatorios.get(),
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

    # ── BUSCA / FILTRO ────────────────────────
    def _on_search(self, *_):
        term = self.search_var.get().strip().lower()
        if not self._last_results:
            return
        if not term:
            self._render_colorized(self._last_results)
            return
        filtered_lines = []
        block: list[str] = []
        for line in self._last_results.splitlines(keepends=True):
            block.append(line)
            # um bloco de fazenda termina na linha em branco
            if line.strip() == "":
                if any(term in l.lower() for l in block):
                    filtered_lines.extend(block)
                block = []
        if block:
            filtered_lines.extend(block)
        self._render_colorized("".join(filtered_lines))

    # ══════════════════════════════════════════
    #  LÓGICA DE PROCESSAMENTO
    # ══════════════════════════════════════════
    def _extrair_vigencia(self, nome: str) -> str:
        m = self.re_vigencia.search(nome)
        if not m:
            return "VIGÊNCIA NÃO ENCONTRADA"
        _ano, mes, letra = m.groups()
        try:
            mi = int(mes)
            nome_mes = month_name[mi].upper()
            if not nome_mes:
                return "VIGÊNCIA NÃO ENCONTRADA"
        except Exception:
            return "VIGÊNCIA NÃO ENCONTRADA"
        return f"{mi:02d}{(letra or '').upper()} - {nome_mes}"

    def _varrer_duplicatas(self, pasta: str) -> dict[str, list]:
        """
        Varre a pasta de forma INDEPENDENTE e retorna apenas os códigos
        que aparecem em mais de um arquivo — incluindo arquivos que o
        _varrer_pasta descartaria (ex: FAZ-0011 Copia.dwg).
        """
        from collections import defaultdict
        SYSTEM_FILES = {"desktop.ini", "thumbs.db", ".ds_store", "folder.jpg", "folder.png"}
        agrup: dict = defaultdict(list)
        if not os.path.exists(pasta):
            return {}
        try:
            entries = os.listdir(pasta)
        except OSError:
            return {}
        for nome in entries:
            # ignora pastas, arquivos de sistema e ocultos
            if not os.path.isfile(os.path.join(pasta, nome)):
                continue
            if nome.lower() in SYSTEM_FILES or nome.startswith("."):
                continue
            m = self.re_codigo.search(nome)
            if not m:
                continue
            agrup[m.group(1).upper()].append(nome)
        # retorna apenas os que têm mais de 1 arquivo
        return {k: sorted(v) for k, v in agrup.items() if len(v) > 1}

    def _varrer_pasta(self, pasta: str) -> dict[str, dict]:
        out: dict[str, dict] = {}
        if not os.path.exists(pasta):
            return out
        try:
            entries = os.listdir(pasta)
        except OSError as e:
            raise RuntimeError(f"Falha ao ler '{pasta}': {e.strerror or e}") from e
        for nome in entries:
            if not os.path.isfile(os.path.join(pasta, nome)):
                continue
            m = self.re_codigo.search(nome)
            if not m:
                continue
            codigo = m.group(1).upper()
            out[codigo] = {"nome": nome, "vigencia": self._extrair_vigencia(nome)}
        return out

    def _processar(self, pasta_dwg, pasta_kmz, pasta_relatorios):
        dwg = self._varrer_pasta(pasta_dwg)
        kmz = self._varrer_pasta(pasta_kmz)

        # Arquivos de sistema que devem ser ignorados silenciosamente
        SYSTEM_FILES = {"desktop.ini", "thumbs.db", ".ds_store", "folder.jpg", "folder.png"}

        def _arquivos_pasta(pasta):
            if not os.path.exists(pasta):
                return set()
            try:
                return {
                    f for f in os.listdir(pasta)
                    if os.path.isfile(os.path.join(pasta, f))
                    and f.lower() not in SYSTEM_FILES
                    and not f.startswith(".")
                }
            except OSError:
                return set()

        todos_dwg = _arquivos_pasta(pasta_dwg)
        todos_kmz = _arquivos_pasta(pasta_kmz)
        ignorados_dwg = todos_dwg - {v["nome"] for v in dwg.values()}
        ignorados_kmz = todos_kmz - {v["nome"] for v in kmz.values()}

        todos_codigos = sorted(set(dwg) | set(kmz))

        linhas: list[str] = []
        sep = "─" * 72
        ts = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")

        linhas += [
            sep,
            f"  RELATÓRIO DE VIGÊNCIAS  ·  DWG vs KMZ  ·  {ts}",
            sep, "",
        ]

        total_ok = total_err = 0
        divergentes: list[str] = []

        for codigo in todos_codigos:
            dwg_v = dwg.get(codigo, {}).get("vigencia", "VIGÊNCIA NÃO ENCONTRADA")
            kmz_v = kmz.get(codigo, {}).get("vigencia", "VIGÊNCIA NÃO ENCONTRADA")
            ok    = dwg_v == kmz_v

            if ok:
                total_ok += 1
                status = "✅ OK"
            else:
                total_err += 1
                status = "❌ DIVERGENTE"
                divergentes.append(codigo)

            linhas += [
                f"  {codigo}",
                f"    DWG : {dwg_v}",
                f"    KMZ : {kmz_v}",
                f"    {status}",
                "",
            ]

        # Resumo
        total_ignorados = len(ignorados_dwg) + len(ignorados_kmz)
        linhas += [
            sep,
            "  RESUMO",
            sep,
            f"    ✅ OK            : {total_ok}",
            f"    ❌ Divergentes   : {total_err}",
            f"    ⚠️  Não processados: {total_ignorados}",
            f"    📂 Total DWG     : {len(todos_dwg)}",
            f"    📂 Total KMZ     : {len(todos_kmz)}",
            "",
        ]

        if divergentes:
            linhas += [f"  🚨 DIVERGENTES: {', '.join(sorted(divergentes))}", ""]

        for label, ignorados in [("DWG ignorados", ignorados_dwg), ("KMZ ignorados", ignorados_kmz)]:
            if ignorados:
                linhas += [f"  🚫 {label} ({len(ignorados)}):"]
                linhas += [f"      - {n}" for n in sorted(ignorados)]
                linhas += [""]

        # ── Duplicatas ────────────────────────────────────────────────────────
        dup_dwg: dict = {}
        dup_kmz: dict = {}
        total_dup = 0

        if self.detectar_duplicatas.get():
            dup_dwg = self._varrer_duplicatas(pasta_dwg)
            dup_kmz = self._varrer_duplicatas(pasta_kmz)
            total_dup = len(dup_dwg) + len(dup_kmz)

            linhas += [sep, "  DUPLICATAS", sep]

            if dup_dwg:
                linhas += [f"  ◈ DWG — {len(dup_dwg)} código(s) duplicado(s):"]
                for cod, arqs in sorted(dup_dwg.items()):
                    linhas += [f"    ◈  {cod}  ({len(arqs)} arquivos)"]
                    for arq in arqs:
                        linhas += [f"       - {arq}"]
                    linhas += [""]

            if dup_kmz:
                linhas += [f"  ◈ KMZ — {len(dup_kmz)} código(s) duplicado(s):"]
                for cod, arqs in sorted(dup_kmz.items()):
                    linhas += [f"    ◈  {cod}  ({len(arqs)} arquivos)"]
                    for arq in arqs:
                        linhas += [f"       - {arq}"]
                    linhas += [""]

            if not dup_dwg and not dup_kmz:
                linhas += ["  ✅ Nenhuma duplicata encontrada.", ""]

        texto = "\n".join(linhas)
        stats = {
            "ok":    total_ok,
            "err":   total_err,
            "warn":  total_ignorados,
            "total": len(todos_codigos),
            "dup":   total_dup,
        }
        return texto, stats

    # ══════════════════════════════════════════
    #  EXIBIÇÃO / COLORIZAÇÃO
    # ══════════════════════════════════════════
    def _write_placeholder(self):
        self.result_box.configure(state="normal")
        self._tw.delete("1.0", tk.END)
        self.result_box.configure(state="disabled")
        self._tw.configure(state="normal")
        self._tw.insert(tk.END,
            "\n\n  Selecione as pastas DWG e KMZ\n  e clique em ▶ VERIFICAR para iniciar.\n",
            "muted",
        )
        self._tw.configure(state="disabled")

    def _show_results(self, resultados: str, stats: dict):
        self._last_results = resultados
        self._render_colorized(resultados)
        # Atualiza cards
        self.card_ok.configure(text=str(stats["ok"]))
        self.card_err.configure(text=str(stats["err"]))
        self.card_warn.configure(text=str(stats["warn"]))
        self.card_total.configure(text=str(stats["total"]))
        self.card_dup.configure(text=str(stats.get("dup", 0)))
        # Status
        if stats["err"] == 0:
            self.status_lbl.configure(text=f"✅ Tudo OK! {stats['ok']} fazenda(s) verificada(s).")
        else:
            self.status_lbl.configure(text=f"⚠️ {stats['err']} divergência(s) encontrada(s).")

    def _render_colorized(self, texto: str):
        """Insere o texto no widget com tags de cor por padrão de linha."""
        self._tw.configure(state="normal")
        self._tw.delete("1.0", tk.END)

        for line in texto.splitlines(keepends=True):
            stripped = line.strip()

            if stripped.startswith("─") or stripped.startswith("="):
                tag = "muted"
            elif stripped.startswith("RELATÓRIO") or stripped.startswith("RESUMO"):
                tag = "header"
            elif re.match(r'^FAZ-\d{4}', stripped):
                tag = "code"
            elif "DWG :" in stripped:
                tag = "label_dwg"
            elif "KMZ :" in stripped:
                tag = "label_kmz"
            elif "✅" in stripped:
                tag = "ok"
            elif "❌" in stripped:
                tag = "err"
            elif "⚠️" in stripped or "🚨" in stripped or "🚫" in stripped:
                tag = "warn"
            elif stripped.startswith("📂") or stripped.startswith("//"):
                tag = "muted"
            elif stripped.startswith("◈"):
                tag = "dup"
            elif stripped.startswith("DUPLICATAS"):
                tag = "header"
            else:
                tag = None

            if tag:
                self._tw.insert(tk.END, line, tag)
            else:
                self._tw.insert(tk.END, line)

        self._tw.configure(state="disabled")
        self._tw.see(tk.END)

    def _reset_cards(self):
        for card in (self.card_ok, self.card_err, self.card_warn, self.card_total, self.card_dup):
            card.configure(text="0")

    # ── RELÓGIO NO TOPBAR ─────────────────────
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
        VerificadorVigencia(app)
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