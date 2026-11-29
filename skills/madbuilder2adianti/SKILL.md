---
name: madbuilder2adianti
description: Converte e padroniza arquivos gerados pelo MadBuilder v4 (especialmente Models em app/model) para o padrão nativo do Adianti Framework 8 / Template, incluindo auditoria automática, soft delete, unidade e script Python de conversão em lote.
---

# Skill: MadBuilder v4 para Adianti Framework 8 (`madbuilder2adianti`)

> [!NOTE]
> Após a separação entre o **MadBuilder v4** e o **Adianti Framework 8**, algumas convenções geradas pelo MadBuilder (especialmente constantes de auditoria automática nas Models) diferem dos nomes esperados pelo `TRecord` nativo do Adianti. Esta skill define o playbook determinístico e a automação em Python para migrar e validar esses arquivos sem perda de funcionalidade.

---

## 📐 Padrões Técnicos

### 1. Tabela De → Para de Constantes de Auditoria (Models `TRecord`)

| MadBuilder v4 | Adianti Framework 8 (Template) | Comportamento no Adianti 8 |
| :--- | :--- | :--- |
| `CREATED_BY_USER_ID` | `CREATEDBY` + `USERBYATT = 'userid'` | Grava o ID do usuário logado (`TSession::getValue('userid')`) no `INSERT`. |
| `UPDATED_BY_USER_ID` | `UPDATEDBY` + `USERBYATT = 'userid'` | Grava o ID do usuário logado no `UPDATE`. |
| `DELETED_BY_USER_ID` | `DELETEDBY` + `USERBYATT = 'userid'` | Grava o ID do usuário logado no Soft Delete (`delete()` com `DELETEDAT`). |
| `CREATED_BY` | `CREATEDBY` + `USERBYATT = 'login'` | Quando o MadBuilder gravava o **login** na criação. |
| `UPDATED_BY` | `UPDATEDBY` + `USERBYATT = 'login'` | Quando o MadBuilder gravava o **login** na alteração. |
| `DELETED_BY` | `DELETEDBY` + `USERBYATT = 'login'` | Quando o MadBuilder gravava o **login** na exclusão lógica. |
| `CREATED_BY_UNIT_ID` | `CREATEDIN` | Grava a unidade logada (`TSession::getValue('userunitid')`) no `INSERT`. |
| `UPDATED_BY_UNIT_ID` / `DELETED_BY_UNIT_ID` | *Sem constante nativa* | Requer implementação manual via hook `onBeforeStore` / `onBeforeDelete`. |

### 2. Referência de Auditoria Completa no Adianti 8

Baseado no Livro do Adianti 8 (seção **3.3.3 Campos automáticos**, págs. 49–50, e **3.3.11 Soft Deletes**, pág. 61) e em `TRecord.php`:

| Constante | Finalidade | Observação |
| :--- | :--- | :--- |
| `CREATEDAT` | Data/hora de criação do registro (`INSERT`). | Preenchido automaticamente. |
| `UPDATEDAT` | Data/hora da última alteração (`UPDATE`). | Preenchido automaticamente. |
| `DELETEDAT` | Data/hora da exclusão lógica (**Soft Delete**). | Transforma `delete()` em `UPDATE` e oculta excluídos nas buscas padrão. |
| `CREATEDBY` | Usuário que criou o registro (`INSERT`). | Depende do **Template**. |
| `UPDATEDBY` | Usuário que realizou a última alteração (`UPDATE`). | Depende do **Template**. |
| `DELETEDBY` | Usuário que realizou a exclusão lógica (**Soft Delete**). | Só é gravado quando `DELETEDAT` também está definido. Depende do **Template**. |
| `USERBYATT` | Define qual informação de sessão será gravada em `CREATEDBY`, `UPDATEDBY` e `DELETEDBY`: `'userid'` (código do usuário — padrão), `'login'` (login do usuário) ou `'usercustomcode'` (código personalizado). | **Somente no projeto Template.** |
| `CREATEDIN` | Unidade organizacional da sessão (`userunitid`) na criação (`INSERT`). | **Somente no projeto Template.** |

> [!IMPORTANT]
> - **Todas** as colunas referenciadas nas constantes acima (`created_at`, `updated_at`, `deleted_at`, `created_by`, `updated_by`, `deleted_by`, `system_unit_id`, ou os nomes equivalentes da tabela) precisam estar declaradas em `parent::addAttribute(...)` no construtor da Model.
> - `DELETEDBY` **só funciona** em conjunto com `DELETEDAT` (Soft Delete).
> - Para regras gerais de criação de Models (`IDPOLICY`, `set_`/`get_`, `_to_string`, `checkDependencies`, Hooks), siga a skill [adianti_persistence](../adianti_persistence/SKILL.md).

### 3. Exemplo de Model Convertida

```php
<?php

class Cliente extends TRecord
{
    const TABLENAME  = 'cliente';
    const PRIMARYKEY = 'id';
    const IDPOLICY   = 'serial'; // {max, serial, uuid, uuid7}

    // Unidade organizacional (MadBuilder: CREATED_BY_UNIT_ID -> Adianti: CREATEDIN)
    const CREATEDIN  = 'system_unit_id';

    // Auditoria automática de datas e Soft Delete
    const CREATEDAT  = 'created_at';
    const UPDATEDAT  = 'updated_at';
    const DELETEDAT  = 'deleted_at';

    // Auditoria automática de usuário (MadBuilder: *_BY_USER_ID -> Adianti: *BY)
    const CREATEDBY  = 'created_by';
    const UPDATEDBY  = 'updated_by';
    const DELETEDBY  = 'deleted_by';
    const USERBYATT  = 'userid'; // 'userid' (padrão) | 'login' | 'usercustomcode'
}
```

---

## 🚀 Como Executar

### Passo 1: Download das Models do MadBuilder v4
1. Baixe as classes geradas na pasta `model` do MadBuilder v4.
2. Copie os arquivos `.php` para `<NOVO_PROJETO>/app/model/` (ou subpasta do módulo, ex: `system/app/model/<modulo>/`).

### Passo 2: Auditoria Prévia (`--dry-run`) com o Script Python
Execute o script [convert_models.py](./scripts/convert_models.py) em modo de simulação antes de alterar qualquer arquivo:

```powershell
python .agent/skills/madbuilder2adianti/scripts/convert_models.py --path "system/app/model" --recursive --dry-run
```

### Passo 3: Aplicar a Conversão em Lote
Após revisar o relatório do `--dry-run`, execute sem `--dry-run` para aplicar as substituições e adicionar `USERBYATT` quando necessário:

```powershell
# Padrão (infere 'userid' para *_BY_USER_ID e 'login' para *_BY)
python .agent/skills/madbuilder2adianti/scripts/convert_models.py --path "system/app/model" --recursive

# Forçando explicitamente USERBYATT ('userid', 'login' ou 'usercustomcode')
python .agent/skills/madbuilder2adianti/scripts/convert_models.py --path "system/app/model" --recursive --userbyatt userid
```

#### Argumentos do Script [convert_models.py](./scripts/convert_models.py)

| Argumento | Descrição |
| :--- | :--- |
| `--path`, `-p` | Caminho de um arquivo `.php` ou diretório de Models (obrigatório). |
| `--recursive`, `-r` | Percorre subdiretórios recursivamente. |
| `--dry-run` | Apenas simula e exibe o relatório de mudanças e alertas, sem modificar arquivos. |
| `--userbyatt` | Define explicitamente o valor de `USERBYATT` (`userid`, `login` ou `usercustomcode`). |
| `--no-add-userbyatt` | Não insere `const USERBYATT` automaticamente quando ela estiver ausente. |

> [!TIP]
> O script **ignora linhas comentadas** (`//` e blocos `/* ... */`), **preserva as quebras de linha originais** (`CRLF`/`LF`) e emite alertas automáticos quando detectar:
> - `DELETEDBY` declarado sem `DELETEDAT`;
> - Colunas de auditoria ausentes em `parent::addAttribute(...)`;
> - Constantes de unidade sem equivalente nativo (`UPDATED_BY_UNIT_ID`, `DELETED_BY_UNIT_ID`);
> - Possíveis duplicidades de constantes na mesma classe.

### Passo 4: Revisão Manual de Alertas
Corrija quaisquer avisos apontados pelo script (ex.: colunas faltando em `addAttribute()` ou necessidade de hooks para `UPDATED_BY_UNIT_ID`).

---

## 🏁 Checklist de Conclusão

- [ ] Models baixadas do MadBuilder v4 posicionadas em `app/model/`
- [ ] `CREATED_BY_USER_ID`, `UPDATED_BY_USER_ID` e `DELETED_BY_USER_ID` convertidos para `CREATEDBY`, `UPDATEDBY` e `DELETEDBY`
- [ ] `CREATED_BY_UNIT_ID` convertido para `CREATEDIN` (quando houver controle multiunidade)
- [ ] `USERBYATT` definido (`'userid'`, `'login'` ou `'usercustomcode'`) nas Models com auditoria de usuário no Template
- [ ] `CREATEDAT`, `UPDATEDAT` e `DELETEDAT` conferidos (com `DELETEDAT` obrigatório sempre que houver `DELETEDBY`)
- [ ] Todas as colunas de auditoria e unidade presentes em `parent::addAttribute(...)`
- [ ] Revisão dos padrões complementares de `TRecord` conforme [adianti_persistence](../adianti_persistence/SKILL.md)
