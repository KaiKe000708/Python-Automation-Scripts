# -*- coding: utf-8 -*-
"""
Comparador de Pastas v1.0
Requisitos:
    pip install customtkinter

O que este programa faz:
    Compara dois diretórios e identifica quais arquivos existem em um
    mas não no outro — útil para auditar pastas de trabalho, detectar
    arquivos extras ou faltantes antes de uma entrega ou virada de versão.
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

SYSTEM_FILES = {"desktop.ini", "thumbs.db", ".ds_store", "folder.jpg", "folder.png"}

TAG_CONFIG = {
    "ok":      {"foreground": GREEN},
    "err":     {"foreground": RED},
    "warn":    {"foreground": YELLOW},
    "only_a":  {"foreground": "#79c0ff"},   # azul  — só na pasta A
    "only_b":  {"foreground": "#ffa657"},   # laranja — só na pasta B
    "header":  {"foreground": ACCENT,  "font": (FONT_MONO[0], 12, "bold")},
    "muted":   {"foreground": TEXT_MUTED},
    "tip":     {"foreground": PURPLE,  "font": (FONT_MONO[0], 10, "italic")},
    "dup":     {"foreground": PURPLE,  "font": (FONT_MONO[0], 11, "bold")},
}

# ─────────────────────────────────────────────
#  JANELA PRINCIPAL
# ─────────────────────────────────────────────
class ComparadorPastas:
    def __init__(self, root: ct.CTk):
        self.root = root
        self.root.title("Comparador de Pastas v1.0")
        self.root.geometry("1150x880")
        self.root.minsize(900, 640)

        ct.set_appearance_mode("dark")
        ct.set_default_color_theme("dark-blue")
        self.root.configure(fg_color=BG)

        # ── variáveis ────────────────────────────
        self.pasta_a         = tk.StringVar()
        self.pasta_b         = tk.StringVar()
        self.extensao        = tk.StringVar(value="*")   # * = todas
        self.usar_regex      = tk.BooleanVar(value=False)
        self.padrao_regex    = tk.StringVar(value=r"FAZ-\d{4}")
        self.ignorar_case    = tk.BooleanVar(value=True)
        self.incluir_subpastas = tk.BooleanVar(value=False)
        self.modo_comparacao     = tk.StringVar(value="ambos")
        self.detectar_duplicatas = tk.BooleanVar(value=False)
        # "ambos"  → mostra o que falta em A e o que falta em B
        # "so_b"   → mostra só o que está em B mas falta em A  (extras em B)
        # "so_a"   → mostra só o que está em A mas falta em B  (extras em A)

        self._processing     = False
        self._stop_requested = False
        self._ultimo_log     = ""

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
            text="  ⇌  COMPARADOR DE PASTAS",
            font=(FONT_UI[0], 16, "bold"),
            text_color=ACCENT,
        ).pack(side="left", padx=20)
        ct.CTkLabel(topbar, text="v1.0", font=(FONT_UI[0], 11), text_color=TEXT_MUTED).pack(side="left")

        self.clock_lbl = ct.CTkLabel(topbar, text="", font=(FONT_UI[0], 11), text_color=TEXT_MUTED)
        self.clock_lbl.pack(side="right", padx=20)
        self._tick_clock()

        # ── layout principal ─────────────────────
        main = ct.CTkFrame(self.root, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=16, pady=12)

        sidebar_outer = ct.CTkFrame(main, fg_color=SURFACE, corner_radius=12, width=290)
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

        # ════ PASTAS ════
        ct.CTkLabel(parent, text="PASTAS",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    ).pack(anchor="w", padx=16, pady=(18, 2))

        # Dica inline sobre as pastas
        ct.CTkLabel(
            parent,
            text="Escolha as duas pastas que quer comparar.\n"
                 "Pasta A é a sua base (ex: pasta atual).\n"
                 "Pasta B é a que será comparada (ex: pasta nova ou virada).",
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED,
            justify="left", wraplength=255,
        ).pack(anchor="w", padx=16, pady=(0, 6))

        self._sep(parent)
        self._folder_row(parent, "Pasta A", self.pasta_a, self._browse_a, "#79c0ff")
        self._folder_row(parent, "Pasta B", self.pasta_b, self._browse_b, "#ffa657")

        self._sep(parent)

        # ════ FILTRO DE ARQUIVOS ════
        ct.CTkLabel(parent, text="FILTRO DE ARQUIVOS",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    ).pack(anchor="w", padx=16, pady=(12, 2))

        # Dica sobre extensão
        ct.CTkLabel(
            parent,
            text="Filtra quais tipos de arquivo serão comparados.\n"
                 "Use * para comparar todos os arquivos da pasta.\n"
                 "Ou digite só a extensão que quer comparar:\n"
                 "Ex: .dwg  |  .kmz  |  .pdf  |  .xlsx",
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED,
            justify="left", wraplength=255,
        ).pack(anchor="w", padx=16, pady=(0, 6))

        ext_frame = ct.CTkFrame(parent, fg_color=SURFACE2, corner_radius=8)
        ext_frame.pack(fill="x", padx=12, pady=4)
        ct.CTkLabel(ext_frame, text="Extensão",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT,
                    width=70, anchor="w").pack(side="left", padx=(10, 4), pady=8)
        ct.CTkEntry(ext_frame, textvariable=self.extensao,
                    fg_color="transparent", border_width=0,
                    text_color=ACCENT, font=(FONT_UI[0], 12, "bold"),
                    width=80).pack(side="left", padx=4)

        self._sep(parent)

        # ════ FILTRO POR PADRÃO (REGEX) ════
        ct.CTkLabel(parent, text="FILTRO POR PADRÃO (OPCIONAL)",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    ).pack(anchor="w", padx=16, pady=(12, 2))

        # Dica sobre regex
        ct.CTkLabel(
            parent,
            text="Use esta opção se quiser comparar apenas arquivos\n"
                 "que sigam um formato específico no nome.\n\n"
                 "Exemplo: se seus arquivos se chamam\n"
                 "FAZ-0001, FAZ-0278, FAZ-1009...\n"
                 "o padrão padrão já preenchido vai encontrá-los.\n\n"
                 "Se não sabe o que é isso, deixe desativado —\n"
                 "assim todos os arquivos serão comparados normalmente.",
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED,
            justify="left", wraplength=255,
        ).pack(anchor="w", padx=16, pady=(0, 6))

        ct.CTkCheckBox(
            parent, text="Ativar filtro por padrão",
            variable=self.usar_regex,
            command=self._toggle_regex,
            font=(FONT_UI[0], 10), text_color=TEXT,
            fg_color=ACCENT, hover_color="#1f6feb", checkmark_color="black",
        ).pack(anchor="w", padx=20, pady=(2, 4))

        regex_frame = ct.CTkFrame(parent, fg_color=SURFACE2, corner_radius=8)
        regex_frame.pack(fill="x", padx=12, pady=4)
        ct.CTkLabel(regex_frame, text="Padrão",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    width=70, anchor="w").pack(side="left", padx=(10, 4), pady=8)
        self.regex_entry = ct.CTkEntry(
            regex_frame, textvariable=self.padrao_regex,
            fg_color="transparent", border_width=0,
            text_color=TEXT_MUTED, font=(FONT_UI[0], 10),
            state="disabled",
        )
        self.regex_entry.pack(side="left", fill="x", expand=True, padx=4)

        self._sep(parent)

        # ════ OPÇÕES ════
        ct.CTkLabel(parent, text="OPÇÕES",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    ).pack(anchor="w", padx=16, pady=(12, 2))

        ct.CTkLabel(
            parent,
            text="Case-insensitive: ignora diferença entre maiúsculas\n"
                 "e minúsculas. Com esta opção ativada:\n"
                 "Arquivo.DWG = arquivo.dwg = ARQUIVO.DWG\n\n"
                 "Incluir subpastas: faz o programa entrar também\n"
                 "nas pastas que estão dentro da pasta escolhida\n"
                 "e comparar os arquivos de dentro delas.",
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED,
            justify="left", wraplength=255,
        ).pack(anchor="w", padx=16, pady=(0, 4))

        ct.CTkCheckBox(
            parent, text="Case-insensitive",
            variable=self.ignorar_case,
            font=(FONT_UI[0], 10), text_color=TEXT,
            fg_color=ACCENT, hover_color="#1f6feb", checkmark_color="black",
        ).pack(anchor="w", padx=20, pady=2)

        ct.CTkCheckBox(
            parent, text="Incluir subpastas",
            variable=self.incluir_subpastas,
            font=(FONT_UI[0], 10), text_color=TEXT,
            fg_color=ACCENT, hover_color="#1f6feb", checkmark_color="black",
        ).pack(anchor="w", padx=20, pady=2)

        ct.CTkCheckBox(
            parent, text="Detectar duplicatas",
            variable=self.detectar_duplicatas,
            font=(FONT_UI[0], 10), text_color=TEXT,
            fg_color=PURPLE, hover_color="#9b59b6", checkmark_color="white",
        ).pack(anchor="w", padx=20, pady=2)

        ct.CTkLabel(
            parent,
            text="Ativa a busca por arquivos com o mesmo código\n"
                 "aparecendo mais de uma vez na mesma pasta.\n"
                 "Ex: FAZ-0278 com dois arquivos diferentes.\n"
                 "Os duplicados aparecem em roxo no resultado.",
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED,
            justify="left", wraplength=255,
        ).pack(anchor="w", padx=16, pady=(2, 4))

        self._sep(parent)

        # ════ MODO DE COMPARAÇÃO ════
        ct.CTkLabel(parent, text="MODO DE COMPARAÇÃO",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    ).pack(anchor="w", padx=16, pady=(12, 2))

        ct.CTkLabel(
            parent,
            text="Escolha o que quer ver no resultado:\n\n"
                 "Ambos os lados\n"
                 "Mostra tudo: o que falta em A e o que falta em B.\n"
                 "Use quando quiser uma visão completa.\n\n"
                 "Extras em B\n"
                 "Mostra só arquivos que estão em B mas não estão em A.\n"
                 "Use para ver o que foi adicionado em B.\n\n"
                 "Extras em A\n"
                 "Mostra só arquivos que estão em A mas não estão em B.\n"
                 "Use para ver o que está faltando em B.",
            font=(FONT_UI[0], 9), text_color=TEXT_MUTED,
            justify="left", wraplength=255,
        ).pack(anchor="w", padx=16, pady=(0, 6))

        modos = [("Ambos os lados", "ambos"), ("Extras em B", "so_b"), ("Extras em A", "so_a")]
        for label, val in modos:
            ct.CTkRadioButton(
                parent, text=label, variable=self.modo_comparacao, value=val,
                font=(FONT_UI[0], 10), text_color=TEXT,
                fg_color=ACCENT, hover_color="#1f6feb",
            ).pack(anchor="w", padx=20, pady=2)

        self._sep(parent)

        # ════ ESTATÍSTICAS ════
        ct.CTkLabel(parent, text="ESTATÍSTICAS",
                    font=(FONT_UI[0], 10, "bold"), text_color=TEXT_MUTED,
                    ).pack(anchor="w", padx=16, pady=(12, 6))

        stats = ct.CTkFrame(parent, fg_color="transparent")
        stats.pack(fill="x", padx=12, pady=4)
        stats.columnconfigure(0, weight=1)
        stats.columnconfigure(1, weight=1)

        self.card_a      = self._stat_card(stats, "Total A",    "0", "#79c0ff", 0, 0)
        self.card_b      = self._stat_card(stats, "Total B",    "0", "#ffa657", 0, 1)
        self.card_only_a = self._stat_card(stats, "Só em A",    "0", YELLOW,   1, 0)
        self.card_only_b = self._stat_card(stats, "Só em B",    "0", RED,      1, 1)

        # Card de duplicatas (grid extra abaixo dos 4)
        dup_card_frame = ct.CTkFrame(parent, fg_color="transparent")
        dup_card_frame.pack(fill="x", padx=12, pady=(0, 4))
        dup_card_frame.columnconfigure(0, weight=1)
        self.card_dup = self._stat_card(dup_card_frame, "Duplicatas", "0", PURPLE, 0, 0)

        self._sep(parent)

        # ════ BOTÕES ════
        btn = ct.CTkFrame(parent, fg_color="transparent")
        btn.pack(fill="x", padx=12, pady=10)

        self.run_btn = ct.CTkButton(
            btn, text="▶  COMPARAR",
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
        # aparece só durante o processamento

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

        prog = ct.CTkFrame(parent, fg_color="transparent")
        prog.pack(fill="x", padx=12, pady=8)

        self.status_lbl = ct.CTkLabel(
            prog, text="Pronto.",
            font=(FONT_UI[0], 10), text_color=TEXT_MUTED,
            wraplength=255, justify="left",
        )
        self.status_lbl.pack(anchor="w", pady=(0, 4))

        self.progress = ct.CTkProgressBar(prog, height=6, corner_radius=4, progress_color=ACCENT)
        self.progress.set(0)
        self.progress.pack(fill="x")

    # ── CONTEÚDO ─────────────────────────────────
    def _build_content(self, parent):
        # Legenda de cores
        legend = ct.CTkFrame(parent, fg_color=SURFACE, corner_radius=8, height=34)
        legend.pack(fill="x", pady=(0, 8))
        legend.pack_propagate(False)

        ct.CTkLabel(legend, text="Legenda:", font=(FONT_UI[0], 9, "bold"),
                    text_color=TEXT_MUTED).pack(side="left", padx=(12, 8))
        for txt, color in [("Só em A", "#79c0ff"), ("Só em B", "#ffa657"),
                            ("Em ambos (OK)", GREEN), ("Erro", RED)]:
            dot = ct.CTkFrame(legend, fg_color=color, width=8, height=8, corner_radius=4)
            dot.pack(side="left", padx=(0, 3))
            ct.CTkLabel(legend, text=txt, font=(FONT_UI[0], 9),
                        text_color=color).pack(side="left", padx=(0, 12))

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
            placeholder_text="Filtrar resultados por nome de arquivo ou código…",
            fg_color="transparent", border_width=0,
            text_color=TEXT, font=FONT_UI,
        ).pack(fill="both", expand=True, padx=4)

        # Log
        self.log_box = ct.CTkTextbox(
            parent,
            font=FONT_MONO, corner_radius=10,
            fg_color=SURFACE, text_color=TEXT,
            wrap="word",
        )
        self.log_box.pack(fill="both", expand=True)

        tw = getattr(self.log_box, "_textbox", self.log_box)
        for tag, cfg in TAG_CONFIG.items():
            tw.tag_configure(tag, **cfg)
        self._tw = tw

        self._write_placeholder()

    # ══════════════════════════════════════════
    #  WIDGETS AUXILIARES
    # ══════════════════════════════════════════
    def _sep(self, parent):
        ct.CTkFrame(parent, fg_color=BORDER, height=1).pack(fill="x", padx=12, pady=3)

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
                    placeholder_text="Selecionar…",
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
    def _browse_a(self):
        d = filedialog.askdirectory(title="Selecione a Pasta A (referência)")
        if d: self.pasta_a.set(d)

    def _browse_b(self):
        d = filedialog.askdirectory(title="Selecione a Pasta B (comparada)")
        if d: self.pasta_b.set(d)

    def _toggle_regex(self):
        if self.usar_regex.get():
            self.regex_entry.configure(state="normal", text_color=TEXT)
        else:
            self.regex_entry.configure(state="disabled", text_color=TEXT_MUTED)

    def _request_stop(self):
        self._stop_requested = True
        self.stop_btn.configure(state="disabled", text="Parando…")
        self.status_lbl.configure(text="Parando…")

    def _clear(self):
        self._ultimo_log = ""
        self.search_var.set("")
        self._reset_cards()
        self._write_placeholder()
        self.status_lbl.configure(text="Pronto.")

    def _export_log(self):
        if not self._ultimo_log:
            messagebox.showinfo("Exportar", "Nenhum resultado para exportar.")
            return
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = filedialog.asksaveasfilename(
            title="Salvar relatório",
            initialfile=f"comparacao_pastas_{ts}.txt",
            defaultextension=".txt",
            filetypes=[("Texto", "*.txt"), ("Todos", "*.*")],
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self._ultimo_log)
            messagebox.showinfo("Exportado", f"Relatório salvo em:\n{path}")
        except OSError as e:
            messagebox.showerror("Erro ao salvar", str(e))

    def _execute(self):
        if self._processing:
            return
        if not self.pasta_a.get() or not self.pasta_b.get():
            messagebox.showerror("Campos obrigatórios", "Selecione as duas pastas.")
            return
        if not os.path.isdir(self.pasta_a.get()):
            messagebox.showerror("Erro", "Pasta A inválida ou inexistente.")
            return
        if not os.path.isdir(self.pasta_b.get()):
            messagebox.showerror("Erro", "Pasta B inválida ou inexistente.")
            return

        # Valida regex se ativada
        regex = None
        if self.usar_regex.get():
            try:
                flags = re.IGNORECASE if self.ignorar_case.get() else 0
                regex = re.compile(self.padrao_regex.get(), flags)
            except re.error as e:
                messagebox.showerror("Padrão inválido", f"Expressão regular inválida:\n{e}")
                return

        # ── Detecção de extensões diferentes entre as pastas ──────────────────
        # Só faz a detecção se o filtro de extensão for "*" (todos os arquivos)
        if self.extensao.get().strip() == "*":
            ext_a = self._extensoes_dominantes(self.pasta_a.get())
            ext_b = self._extensoes_dominantes(self.pasta_b.get())
            if ext_a and ext_b and ext_a != ext_b:
                resp = messagebox.askyesno(
                    "⚠️  Extensões diferentes detectadas",
                    f"As duas pastas parecem conter tipos de arquivo diferentes:\n\n"
                    f"  Pasta A: predominantemente  {ext_a}\n"
                    f"  Pasta B: predominantemente  {ext_b}\n\n"
                    f"Comparar pastas com extensões diferentes pode gerar\n"
                    f"resultados incorretos — o programa vai achar que todos\n"
                    f"os arquivos estão faltando porque os nomes incluem\n"
                    f"a extensão na comparação.\n\n"
                    f"Dica: se os arquivos têm o mesmo nome mas extensões\n"
                    f"diferentes (ex: FAZ-0001.dwg e FAZ-0001.kmz),\n"
                    f"ative o 'Filtro por padrão' na sidebar para comparar\n"
                    f"apenas pelo código (ex: FAZ-0001), ignorando a extensão.\n\n"
                    f"Deseja continuar mesmo assim?",
                )
                if not resp:
                    return

        self._reset_cards()
        self._processing     = True
        self._stop_requested = False
        self.run_btn.pack_forget()
        self.stop_btn.pack(fill="x", pady=(0, 6))
        self.progress.start()
        self.status_lbl.configure(text="Comparando…")

        threading.Thread(
            target=self._worker,
            args=(self.pasta_a.get(), self.pasta_b.get(), regex),
            daemon=True,
        ).start()

    # ══════════════════════════════════════════
    #  LÓGICA DE COMPARAÇÃO
    # ══════════════════════════════════════════

    def _extensoes_dominantes(self, pasta: str) -> str:
        """
        Retorna a extensão mais comum na pasta (ex: '.dwg').
        Ignora arquivos de sistema. Retorna '' se a pasta estiver vazia.
        """
        from collections import Counter
        contagem: Counter = Counter()
        try:
            for f in os.listdir(pasta):
                if f.lower() in SYSTEM_FILES or f.startswith("."):
                    continue
                if os.path.isfile(os.path.join(pasta, f)):
                    ext = os.path.splitext(f)[1].lower()
                    if ext:
                        contagem[ext] += 1
        except OSError:
            return ""
        if not contagem:
            return ""
        dominante, total = contagem.most_common(1)[0]
        # Só considera "dominante" se representar mais de 50% dos arquivos
        if total / sum(contagem.values()) > 0.5:
            return dominante
        return ""

    def _coletar_duplicatas(self, pasta: str, regex) -> dict[str, list]:
        """
        Retorna {chave: [arquivo1, arquivo2, ...]} apenas para chaves
        que aparecem mais de uma vez (duplicatas reais).

        A chave de agrupamento é:
          - o grupo capturado pelo regex se estiver ativo (ex: FAZ-0011)
          - senão, os primeiros N caracteres do nome até o primeiro separador
            comum (' - ', '_', '.') — garante que "FAZ-0011 - Nome.dwg" e
            "FAZ-0011 - Nome - Copia.dwg" sejam agrupados como FAZ-0011.
        """
        from collections import defaultdict
        import re as _re

        ext  = self.extensao.get().strip().lower()
        case = self.ignorar_case.get()
        tudo: dict = defaultdict(list)

        # Regex de fallback: captura padrão tipo FAZ-XXXX, COD-XXXX, etc.
        # Tenta extrair um código curto do início do nome para agrupamento.
        _fallback_re = _re.compile(r'^([A-Z]{2,6}-\d{2,6})', _re.IGNORECASE)

        def _chave_fallback(filename: str) -> str:
            """Extrai chave curta do nome sem depender de regex do usuário."""
            nome = os.path.splitext(filename)[0]  # remove extensão
            # Tenta padrão tipo FAZ-0011
            m = _fallback_re.match(nome)
            if m:
                return m.group(1)
            # Senão pega tudo antes do primeiro " - " ou "_"
            for sep in (' - ', '_', '.'):
                if sep in nome:
                    return nome.split(sep)[0].strip()
            return nome  # nome completo como último recurso

        def _proc(dirpath, filename):
            if filename.lower() in SYSTEM_FILES or filename.startswith("."):
                return
            if ext and ext != "*":
                ext_norm = ext if ext.startswith(".") else "." + ext
                if not filename.lower().endswith(ext_norm.lower()):
                    return
            if regex:
                m = regex.search(filename)
                if not m:
                    return
                chave = m.group(1) if m.lastindex and m.lastindex >= 1 else m.group(0)
            else:
                chave = _chave_fallback(filename)
            if case:
                chave = chave.upper()
            tudo[chave].append(filename)

        if self.incluir_subpastas.get():
            for root_dir, _dirs, files in os.walk(pasta):
                for f in files:
                    _proc(root_dir, f)
        else:
            for f in os.listdir(pasta):
                if os.path.isfile(os.path.join(pasta, f)):
                    _proc(pasta, f)

        return {k: sorted(v) for k, v in tudo.items() if len(v) > 1}

    def _coletar(self, pasta: str, regex) -> dict[str, str]:
        """
        Retorna {chave: nome_arquivo} onde a chave é:
          - o grupo capturado pelo regex (se ativado), ou
          - o nome do arquivo sem extensão (case-insensitive se opção ativa)
        """
        ext    = self.extensao.get().strip().lower()
        case   = self.ignorar_case.get()
        result: dict[str, str] = {}

        def _processar_arquivo(dirpath: str, filename: str):
            # Ignora arquivos de sistema
            if filename.lower() in SYSTEM_FILES or filename.startswith("."):
                return

            # Filtro de extensão
            if ext and ext != "*":
                ext_norm = ext if ext.startswith(".") else "." + ext
                if not filename.lower().endswith(ext_norm.lower()):
                    return

            # Filtro por padrão (regex)
            if regex:
                m = regex.search(filename)
                if not m:
                    return
                # Usa o grupo capturado como chave (se houver grupo), senão o match completo
                chave = m.group(1) if m.lastindex and m.lastindex >= 1 else m.group(0)
            else:
                # Chave = nome do arquivo (sem extensão para comparação limpa)
                chave = os.path.splitext(filename)[0]

            if case:
                chave = chave.upper()

            # Evita sobrescrever (mantém o primeiro encontrado por chave)
            if chave not in result:
                rel = os.path.relpath(dirpath, pasta) if self.incluir_subpastas.get() else ""
                display = os.path.join(rel, filename) if rel and rel != "." else filename
                result[chave] = display

        if self.incluir_subpastas.get():
            for root_dir, _dirs, files in os.walk(pasta):
                if self._stop_requested:
                    break
                for f in files:
                    _processar_arquivo(root_dir, f)
        else:
            try:
                for f in os.listdir(pasta):
                    if os.path.isfile(os.path.join(pasta, f)):
                        _processar_arquivo(pasta, f)
            except OSError as e:
                raise RuntimeError(f"Erro ao ler pasta: {e}") from e

        return result

    def _worker(self, pasta_a: str, pasta_b: str, regex):
        linhas: list[str] = []
        sep = "─" * 72
        ts  = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")
        modo = self.modo_comparacao.get()

        def emit(text: str, tag: str = ""):
            linhas.append(text)
            self.root.after(0, self._append_log, text + "\n", tag)

        try:
            emit(sep, "muted")
            emit(f"  COMPARAÇÃO DE PASTAS  ·  {ts}", "header")
            emit(sep, "muted")
            emit(f"  Pasta A   : {pasta_a}", "muted")
            emit(f"  Pasta B   : {pasta_b}", "muted")
            ext_txt = self.extensao.get() if self.extensao.get() != "*" else "todos os arquivos"
            emit(f"  Filtro    : {ext_txt}", "muted")
            if self.usar_regex.get():
                emit(f"  Padrão    : {self.padrao_regex.get()}", "muted")
            emit(f"  Subpastas : {'SIM' if self.incluir_subpastas.get() else 'NÃO'}", "muted")
            emit(sep, "muted")
            emit("", "")

            # Coleta
            self.root.after(0, self.status_lbl.configure, {"text": "Lendo Pasta A…"})
            dict_a = self._coletar(pasta_a, regex)
            if self._stop_requested:
                emit("  ⏹  PARADO PELO USUÁRIO", "warn")
                return

            self.root.after(0, self.status_lbl.configure, {"text": "Lendo Pasta B…"})
            dict_b = self._coletar(pasta_b, regex)
            if self._stop_requested:
                emit("  ⏹  PARADO PELO USUÁRIO", "warn")
                return

            # Diferenças
            so_em_a  = {k: v for k, v in dict_a.items() if k not in dict_b}
            so_em_b  = {k: v for k, v in dict_b.items() if k not in dict_a}
            em_ambos = {k for k in dict_a if k in dict_b}

            # Duplicatas
            dup_a: dict = {}
            dup_b: dict = {}
            if self.detectar_duplicatas.get():
                self.root.after(0, self.status_lbl.configure, {"text": "Detectando duplicatas…"})
                dup_a = self._coletar_duplicatas(pasta_a, regex)
                dup_b = self._coletar_duplicatas(pasta_b, regex)

            # ── Exibe resultado conforme o modo ──────
            if modo in ("ambos", "so_b") and so_em_b:
                emit(f"  ARQUIVOS SÓ EM B  ({len(so_em_b)})  — presentes em B, ausentes em A", "header")
                emit("  " + "·" * 68, "muted")
                for chave, nome in sorted(so_em_b.items()):
                    emit(f"  ⊕  {chave}", "only_b")
                    emit(f"     {nome}", "muted")
                    emit("", "")

            if modo in ("ambos", "so_a") and so_em_a:
                emit(f"  ARQUIVOS SÓ EM A  ({len(so_em_a)})  — presentes em A, ausentes em B", "header")
                emit("  " + "·" * 68, "muted")
                for chave, nome in sorted(so_em_a.items()):
                    emit(f"  ⊖  {chave}", "only_a")
                    emit(f"     {nome}", "muted")
                    emit("", "")

            if not so_em_a and not so_em_b:
                emit("  ✓  As pastas têm exatamente os mesmos arquivos!", "ok")
                emit("", "")

            # Seção de duplicatas
            total_dup = len(dup_a) + len(dup_b)
            if self.detectar_duplicatas.get():
                emit(sep, "muted")
                emit(f"  DUPLICATAS  ({total_dup} código(s) com mais de 1 arquivo)", "header")
                emit(sep, "muted")
                if dup_a:
                    emit(f"  Pasta A — {len(dup_a)} código(s) duplicado(s):", "dup")
                    emit("  " + "·" * 68, "muted")
                    for chave, arquivos in sorted(dup_a.items()):
                        emit(f"  ◈  {chave}  ({len(arquivos)} arquivos)", "dup")
                        for arq in arquivos:
                            emit(f"     {arq}", "muted")
                        emit("", "")
                if dup_b:
                    emit(f"  Pasta B — {len(dup_b)} código(s) duplicado(s):", "dup")
                    emit("  " + "·" * 68, "muted")
                    for chave, arquivos in sorted(dup_b.items()):
                        emit(f"  ◈  {chave}  ({len(arquivos)} arquivos)", "dup")
                        for arq in arquivos:
                            emit(f"     {arq}", "muted")
                        emit("", "")
                if not dup_a and not dup_b:
                    emit("  ✓  Nenhuma duplicata encontrada.", "ok")
                    emit("", "")

            # ── Resumo ───────────────────────────────
            emit(sep, "muted")
            emit("  RESUMO", "header")
            emit(sep, "muted")
            emit(f"  Total em A       : {len(dict_a)}", "muted")
            emit(f"  Total em B       : {len(dict_b)}", "muted")
            emit(f"  Em ambos         : {len(em_ambos)}", "ok"     if em_ambos else "muted")
            emit(f"  Só em A (faltam em B) : {len(so_em_a)}", "only_a" if so_em_a else "muted")
            emit(f"  Só em B (faltam em A) : {len(so_em_b)}", "only_b" if so_em_b else "muted")
            emit(sep, "muted")

            # Adicionar duplicatas ao resumo
            if self.detectar_duplicatas.get() and total_dup > 0:
                emit(sep, "muted")
                emit(f"  ◈ Duplicatas em A : {len(dup_a)}", "dup" if dup_a else "muted")
                emit(f"  ◈ Duplicatas em B : {len(dup_b)}", "dup" if dup_b else "muted")
                emit(sep, "muted")

            self._ultimo_log = "\n".join(linhas)
            self.root.after(0, self._update_cards,
                            len(dict_a), len(dict_b), len(so_em_a), len(so_em_b),
                            len(dup_a) + len(dup_b))
            self.root.after(0, self._set_status,
                            len(dict_a), len(dict_b), len(so_em_a), len(so_em_b))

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
            "\n\n  Selecione as duas pastas e clique em ▶ COMPARAR.\n\n"
            "  Azul  ⊕ = arquivo existe em B mas falta em A\n"
            "  Laranja ⊖ = arquivo existe em A mas falta em B\n",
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
            if s.startswith("─") or s.startswith("·"):  tag = "muted"
            elif "COMPARAÇÃO" in s or "RESUMO" in s or "ARQUIVOS" in s: tag = "header"
            elif s.startswith("⊕"):   tag = "only_b"
            elif s.startswith("⊖"):   tag = "only_a"
            elif s.startswith("✓"):   tag = "ok"
            elif s.startswith("⏹"):   tag = "warn"
            elif s.startswith("◈"):   tag = "dup"
            elif s.startswith("Total") or s.startswith("Em ambos") or \
                 s.startswith("Só em") or s.startswith("Pasta") or \
                 s.startswith("Filtro") or s.startswith("Padrão") or \
                 s.startswith("Subpastas"): tag = "muted"
            else: tag = ""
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
    def _update_cards(self, total_a, total_b, only_a, only_b, total_dup=0):
        self.card_a.configure(text=str(total_a))
        self.card_b.configure(text=str(total_b))
        self.card_only_a.configure(text=str(only_a))
        self.card_only_b.configure(text=str(only_b))
        self.card_dup.configure(text=str(total_dup))

    def _reset_cards(self):
        for c in (self.card_a, self.card_b, self.card_only_a, self.card_only_b, self.card_dup):
            c.configure(text="0")

    def _set_status(self, total_a, total_b, only_a, only_b):
        if only_a == 0 and only_b == 0:
            self.status_lbl.configure(text=f"✅ Pastas idênticas! {total_a} arquivo(s) em comum.")
        else:
            partes = []
            if only_b: partes.append(f"{only_b} só em B")
            if only_a: partes.append(f"{only_a} só em A")
            self.status_lbl.configure(text="Diferenças: " + "  |  ".join(partes))

    def _finish(self):
        try: self.progress.stop()
        except: pass
        self.progress.set(1)
        self.stop_btn.pack_forget()
        self.run_btn.pack(fill="x", pady=(0, 6))
        self.run_btn.configure(state="normal")
        self.stop_btn.configure(state="normal", text="⏹  PARAR")
        self._processing     = False
        self._stop_requested = False

    def _tick_clock(self):
        self.clock_lbl.configure(text=datetime.datetime.now().strftime("%d/%m/%Y  %H:%M:%S"))
        self.root.after(1000, self._tick_clock)


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = ct.CTk()
    ComparadorPastas(app)
    app.mainloop()