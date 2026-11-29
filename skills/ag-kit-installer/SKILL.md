---
name: Ag-Kit Installer
description: Instalação global determinística do Antigravity Kit via Python ou PowerShell.
---
# Ag-Kit Installer

> [!NOTE]
> Esta skill automatiza a instalação global das definições do Antigravity Kit (`vudovn/antigravity-kit`) no Windows, copiando as pastas `agents`, `skills`, `workflows` e `rules` para `%USERPROFILE%\.gemini\antigravity`.

## 📐 Padrões e Requisitos

| Elemento | Detalhamento |
| :--- | :--- |
| **Repositório Origem** | `https://github.com/vudovn/antigravity-kit.git` |
| **Destino Global** | `%USERPROFILE%\.gemini\antigravity` (`agents`, `skills`, `workflows`, `rules`) |
| **Método Preferencial** | Script Python [install_ag_kit.py](./scripts/install_ag_kit.py) |
| **Método Fallback** | Sequência PowerShell nativa (caso Python não esteja disponível) |
| **Pré-requisitos** | **Git** no PATH + **Python 3** (preferido) ou **PowerShell** |

> [!IMPORTANT]
> Sempre teste `python --version` antes de escolher o método de instalação e remova o diretório temporário `./temp_ag_kit_clone` ao final do fallback PowerShell.

## Procedimento para o Agente (IA)

Ao ser invocada, a IA deve seguir este fluxo lógico:

1.  **ETAPA 1: Verificação de Python**
    - Executar `python --version`.
    - Se o comando for bem sucedido, prosseguir para a **ETAPA 2 (Python)**.
    - Se falhar, prosseguir para a **ETAPA 3 (PowerShell)**.

2.  **ETAPA 2: Instalação via Python (Preferencial)**
    - Executar o script: `python .agent/skills/ag-kit-installer/scripts/install_ag_kit.py`
    - Monitorar a saída por erro ou sucesso.

3.  **ETAPA 3: Instalação via PowerShell (Fallback)**
    - Caso o Python falhe, execute a seguinte sequência de comandos no Windows (PowerShell):
    ```powershell
    if (Test-Path "./temp_ag_kit_clone") { Remove-Item -Path "./temp_ag_kit_clone" -Recurse -Force }
    git clone --depth 1 https://github.com/vudovn/antigravity-kit.git ./temp_ag_kit_clone
    $source = "./temp_ag_kit_clone/.agent"
    $dest = "$HOME\.gemini\antigravity"
    New-Item -ItemType Directory -Force -Path $dest
    foreach ($folder in "agents", "skills", "workflows", "rules") {
        if (Test-Path "$source\$folder") {
            if (Test-Path "$dest\$folder") { Remove-Item -Path "$dest\$folder" -Recurse -Force }
            Copy-Item -Path "$source\$folder" -Destination $dest -Recurse -Force
        }
    }
    Remove-Item -Path "./temp_ag_kit_clone" -Recurse -Force
    ```

## Como usar?
Basta solicitar no chat:
*"Use a skill ag-kit-installer para instalar o kit globalmente"*

## Requisitos
- **Git** instalado e no PATH.
- **Python 3** (Opcional, mas preferido) ou **PowerShell**.

---

## 🏁 Checklist de Conclusão

- [ ] Verificado se `git` e `python` estão disponíveis no ambiente?
- [ ] Instalação executada via [install_ag_kit.py](./scripts/install_ag_kit.py) ou fallback PowerShell sem erros?
- [ ] Pastas `agents`, `skills`, `workflows` e `rules` confirmadas em `%USERPROFILE%\.gemini\antigravity`?
- [ ] Diretório temporário `./temp_ag_kit_clone` removido após a cópia?
