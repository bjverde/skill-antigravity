---
name: PDF to Markdown
description: Extrator de texto de PDFs para formato Markdown usando pypdf.
---

# PDF to Markdown Extraction Skill

> [!NOTE]
> Esta skill permite extrair texto de arquivos PDF (livros técnicos, manuais e especificações) e convertê-los em Markdown estruturado utilizando `pypdf` através do script [pdf2md.py](./scripts/pdf2md.py).

## 📐 Padrões Técnicos e Argumentos

| Argumento | Obrigatório | Descrição | Padrão |
| :--- | :---: | :--- | :--- |
| `--input` (`-i`) | Sim | Caminho absoluto ou relativo para o arquivo `.pdf` | — |
| `--output` (`-o`) | Sim | Caminho de destino para o arquivo `.md` gerado | — |
| `--start` (`-s`) | Não | Página inicial no PDF (1-indexed) | `1` |
| `--end` (`-e`) | Não | Página final no PDF (1-indexed) | Última página |

> [!IMPORTANT]
> **Dependência obrigatória:** `pypdf` (`pip install pypdf`). Antes de extrair capítulos específicos, valide os números reais das páginas no PDF (1-indexed), pois podem diferir da numeração impressa no sumário.

## 🚀 Uso pelo Agente
Sempre que o usuário fornecer um PDF ou pedir para ler um manual de referência que esteja em PDF, use o script localizado em [pdf2md.py](./scripts/pdf2md.py).

### Comando de Execução
```bash
python .agent/skills/pdf_to_markdown/scripts/pdf2md.py --input <CAMINHO_PDF> --output <CAMINHO_MD> --start <PAGINA_INICIAL> --end <PAGINA_FINAL>
```

> [!TIP]
> Omita `--end` para extrair até o final do documento, ou omita `--start` para iniciar da página 1.

## Casos de Uso
1. **Leitura de Documentação**: Extrair capítulos de livros técnicos (ex: Adianti Framework).
2. **Análise de Requisitos**: Converter PDFs de especificação para markdown para facilitar a busca e análise.
3. **Migração de Dados**: Recuperar textos de documentos PDF para inserção em novos sistemas.

## Notas de Implementação
O script realiza uma limpeza básica e formata os cabeçalhos com o nome do arquivo e o intervalo de páginas extraído.

---

## 🏁 Checklist de Conclusão

- [ ] A biblioteca `pypdf` está instalada no ambiente Python?
- [ ] Os intervalos `--start` e `--end` foram conferidos com base na paginação real do PDF (1-indexed)?
- [ ] O arquivo `.md` gerado foi salvo em UTF-8 e verificado quanto ao início e fim esperados?
