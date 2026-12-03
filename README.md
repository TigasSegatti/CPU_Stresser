# CPU Stress Tester

Ferramenta em Python para **gerar carga na CPU com controle individual por núcleo**, com interface gráfica (tkinter) e monitor em tempo real do uso de cada processador lógico.

## Funcionalidades

- Define a carga (0–100%) de **cada processador lógico separadamente**
- Perfis prontos: **Uniforme**, **Alternado**, **Rampa linear**, **Onda multiplicativa** e **Zerar**
- Botões rápidos de 0% e 100% em cada núcleo
- Aba **Controle individual** e aba **Monitor de núcleos** (uso real, alvo e nível de stress por núcleo)
- Aplica novas cargas sem precisar reiniciar o teste (**Iniciar / Aplicar**) e interrompe com **Parar teste**

## Estrutura

```
cpu_stress/
├── cpu_stress.py     # Motor: processos que geram a carga (multiprocessing)
├── interface.py      # Interface gráfica (tkinter) — arquivo principal
├── requirements.txt  # Dependências (psutil)
└── dist/
    └── CPU Stress Tester.exe   # Executável pronto (Windows)
```

## Requisitos

- Python 3.9 ou superior (com **tkinter** — já vem no instalador oficial do Windows e do macOS)
- Biblioteca `psutil`

---

## Como executar

### Opção 1 — Executável (Windows, sem instalar nada)

1. Abra a pasta [`dist/`](dist/) deste repositório.
2. Clique em `CPU Stress Tester.exe` e depois em **Download** (ou baixe o repositório inteiro em **Code → Download ZIP**).
3. Dê dois cliques no arquivo baixado para abrir.

> **Aviso:** o Windows Defender / SmartScreen pode alertar por ser um programa sem assinatura digital. Clique em **Mais informações → Executar assim mesmo**. O código-fonte está neste repositório para conferência.
> A primeira abertura pode levar alguns segundos.

### Opção 2 — Pelo código-fonte (funciona em Windows, Linux e macOS)

```bash
# 1. Clone o repositório (ou baixe o ZIP e extraia)
git clone https://github.com/SEU-USUARIO/SEU-REPOSITORIO.git
cd SEU-REPOSITORIO

# 2. Instale a dependência
pip install -r requirements.txt

# 3. Execute
python interface.py
```

> No Linux/macOS, se `python` não funcionar, use `python3` e `pip3`.

### Opção 3 — Alternativa se der problema

**Ambiente virtual (evita conflito de pacotes / erro de permissão no pip):**

```bash
python -m venv venv

# Windows (PowerShell)
venv\Scripts\Activate.ps1
# Windows (CMD)
venv\Scripts\activate.bat
# Linux / macOS
source venv/bin/activate

pip install -r requirements.txt
python interface.py
```

**Problemas comuns:**

| Problema | Solução |
|---|---|
| `python` não é reconhecido (Windows) | Use `py interface.py` e `py -m pip install -r requirements.txt`, ou reinstale o Python marcando **Add Python to PATH** |
| `ModuleNotFoundError: No module named 'psutil'` | Rode `pip install psutil` (ou `python -m pip install psutil`) |
| `ModuleNotFoundError: No module named 'tkinter'` (Linux) | `sudo apt install python3-tk` (Debian/Ubuntu) · `sudo dnf install python3-tkinter` (Fedora) |
| `ModuleNotFoundError: No module named 'tkinter'` (macOS com Homebrew) | `brew install python-tk` |
| Erro de permissão no `pip install` | Use `pip install --user -r requirements.txt` ou o ambiente virtual acima |
| O `.exe` é bloqueado pelo antivírus ou não abre | Use a Opção 2 ou 3 (rodar pelo código-fonte) |
| Computador fica lento durante o teste | É esperado — use **Parar teste** ou feche a janela para encerrar |

---

## (Opcional) Gerando o executável (.exe)

Em um computador **Windows**, na pasta do projeto:

```bash
pip install pyinstaller psutil
pyinstaller --onefile --windowed --name "CPU Stress Tester" interface.py
```

O arquivo final fica em `dist/CPU Stress Tester.exe`.
Opcional: adicione `--icon=icone.ico` para definir um ícone.

> O `interface.py` já chama `multiprocessing.freeze_support()`, necessário para o executável funcionar corretamente.

## Aviso

Esta ferramenta leva a CPU a até 100% de uso. Evite deixar o teste rodando por muito tempo em notebooks sem boa ventilação e salve seu trabalho antes de iniciar.
