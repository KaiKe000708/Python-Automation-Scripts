# Python-Automation-Scripts

Coleção de scripts em Python com interface gráfica (GUI), desenvolvidos para automatizar tarefas repetitivas de organização, verificação e conferência de arquivos — usados originalmente em rotinas de trabalho com arquivos de engenharia/topografia (DWG, KMZ, PDF).

Todos os scripts seguem o mesmo padrão visual (tema escuro, inspirado no GitHub Dark) e são construídos com [`customtkinter`](https://github.com/TomSchimansky/CustomTkinter).

---

## 📁 Estrutura do repositório

```
Python-Automation-Scripts/
├── comparacao/
│   ├── comparar_pastas.py
│   └── verificar_dwg_pdf.py
├── duplicatas/
│   ├── verificar_duplicatas_dwg.py
│   └── verificar_duplicatas_pdf.py
├── organizacao/
│   ├── criar_pastas.py
│   └── trocar_extensao.py
├── vigencia/
│   └── verificar_vigencia_kmz_dwg.py
├── requirements.txt
├── LICENSE
└── README.md
```

---

## 🛠️ Scripts

### 📂 comparacao/

| Script | Descrição |
|---|---|
| `comparar_pastas.py` | Compara duas pastas e identifica quais arquivos existem em uma mas não na outra. Suporta filtro por extensão, filtro por padrão (regex) e detecção de arquivos duplicados. Útil para auditar pastas antes de uma entrega ou virada de versão. |
| `verificar_dwg_pdf.py` | Compara arquivos `.dwg` e `.pdf` de duas pastas diferentes, casando-os pelo código presente no nome do arquivo (ex: `FAZ-4282`), garantindo que todo DWG tenha seu PDF correspondente e vice-versa. |

### 📂 duplicatas/

| Script | Descrição |
|---|---|
| `verificar_duplicatas_dwg.py` | Detecta arquivos `.dwg` duplicados ou com nomes muito parecidos (possíveis erros de digitação ou variações de um mesmo arquivo). |
| `verificar_duplicatas_pdf.py` | Mesma funcionalidade acima, aplicada a arquivos `.pdf`. |

### 📂 organizacao/

| Script | Descrição |
|---|---|
| `criar_pastas.py` | Cria múltiplas pastas em lote a partir de uma lista, com sanitização automática de nomes inválidos para o Windows. |
| `trocar_extensao.py` | Renomeia a extensão de vários arquivos de uma vez, em lote. |

### 📂 vigencia/

| Script | Descrição |
|---|---|
| `verificar_vigencia_kmz_dwg.py` | Verifica datas de vigência/validade em arquivos `.kmz` e `.dwg`, sinalizando quais estão próximos do vencimento ou já vencidos. |

---

## ⚙️ Instalação

Clone o repositório e instale as dependências:

```bash
git clone https://github.com/KaiKe000708/Python-Automation-Scripts.git
cd Python-Automation-Scripts
pip install -r requirements.txt
```

## ▶️ Como usar

Cada script é independente e pode ser executado diretamente:

```bash
python comparacao/comparar_pastas.py
```

Isso abre a interface gráfica correspondente | não é necessário passar argumentos por linha de comando.

---

## 🖥️ Requisitos

- Python 3.9 ou superior
- Sistema operacional: desenvolvido e testado no Windows (algumas verificações de nomes de arquivo assumem regras do Windows)

---

## 📄 Licença

Este projeto está sob a licença MIT | veja o arquivo [LICENSE](LICENSE) para mais detalhes.

---

## ✏️ Notas

Este repositório reúne ferramentas que foram criadas de forma independente ao longo do tempo, para resolver necessidades pontuais do dia a dia. Por isso, cada script funciona de forma autônoma (não há dependência entre eles).
