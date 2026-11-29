---
name: madbuilder2adianti
description: Converte e padroniza arquivos gerados pelo MadBuilder v4 (especialmente Models em app/model) para o padrão nativo do Adianti Framework 8 / Template, incluindo auditoria automática, soft delete, unidade, ordenação de constantes conforme PessoaExample.php e script Python de conversão em lote.
---

# Skill: MadBuilder v4 para Adianti Framework 8 (`madbuilder2adianti`)

> [!NOTE]
> Após a separação entre o **MadBuilder v4** e o **Adianti Framework 8**, algumas convenções geradas pelo MadBuilder (especialmente constantes de auditoria automática nas Models) diferem dos nomes esperados pelo `TRecord` nativo do Adianti. Esta skill define o playbook determinístico e a automação em Python para migrar e validar esses arquivos seguindo rigorosamente o padrão de [PessoaExample.php](../adianti_persistence/examples/PessoaExample.php).

---

## 📐 Padrões Técnicos

### 1. Tabela De → Para de Constantes de Auditoria (Models `TRecord`)

| MadBuilder v4 | Adianti Framework 8 (Template) | Comportamento no Adianti 8 |
| :--- | :--- | :--- |
| `CREATED_BY_USER_ID` | `CREATEDBY` + `//const USERBYATT = 'userid';` | Grava o ID do usuário logado (`TSession::getValue('userid')`) no `INSERT` (padrão). |
| `UPDATED_BY_USER_ID` | `UPDATEDBY` + `//const USERBYATT = 'userid';` | Grava o ID do usuário logado no `UPDATE` (padrão). |
| `DELETED_BY_USER_ID` | `DELETEDBY` + `//const USERBYATT = 'userid';` | Grava o ID do usuário logado no Soft Delete (`delete()` com `DELETEDAT`). |
| `CREATED_BY` | `CREATEDBY` + `const USERBYATT = 'login';` | Quando o MadBuilder gravava o **login** na criação (descomentada por fugir do padrão). |
| `UPDATED_BY` | `UPDATEDBY` + `const USERBYATT = 'login';` | Quando o MadBuilder gravava o **login** na alteração. |
| `DELETED_BY` | `DELETEDBY` + `const USERBYATT = 'login';` | Quando o MadBuilder gravava o **login** na exclusão lógica. |
| `CREATED_BY_UNIT_ID` | `CREATEDIN` | Grava a unidade logada (`TSession::getValue('userunitid')`) no `INSERT`. |
| `UPDATED_BY_UNIT_ID` / `DELETED_BY_UNIT_ID` | *Sem constante nativa* | Requer implementação manual via hook `onBeforeStore` / `onBeforeDelete`. |

### 2. Ordem Obrigatória e Referência Completa de Auditoria no Adianti 8

Baseado no Livro do Adianti 8 (seção **3.3.3 Campos automáticos**, págs. 49–50, e **3.3.11 Soft Deletes**, pág. 61), em `TRecord.php` e no modelo de referência [PessoaExample.php](../adianti_persistence/examples/PessoaExample.php). As constantes devem aparecer **exatamente nesta ordem**:

| Ordem | Constante | Finalidade | Observação |
| :---: | :--- | :--- | :--- |
| 1 | `TABLENAME` / `PRIMARYKEY` / `IDPOLICY` | Identificação da tabela e PK | `IDPOLICY`: `max`, `serial`, `uuid`, `uuid7`. |
| 2 | `CREATEDAT` | Data/hora de criação (`INSERT`). | Preenchido automaticamente. |
| 3 | `UPDATEDAT` | Data/hora da última alteração (`UPDATE`). | Preenchido automaticamente. |
| 4 | `DELETEDAT` | Data/hora da exclusão lógica (**Soft Delete**). | Transforma `delete()` em `UPDATE` e oculta excluídos nas buscas padrão. |
| 5 | `CREATEDBY` | Usuário que criou o registro (`INSERT`). | Depende do **Template**. |
| 6 | `UPDATEDBY` | Usuário que realizou a última alteração (`UPDATE`). | Depende do **Template**. |
| 7 | `DELETEDBY` | Usuário que realizou a exclusão lógica (**Soft Delete**). | Só é gravado quando `DELETEDAT` também está definido. Depende do **Template**. |
| 8 | `CREATEDIN` | Unidade organizacional da sessão (`userunitid`) no `INSERT`. | **Somente no projeto Template.** |
| 9 | `//const USERBYATT` | Define qual informação será gravada em `CREATEDBY`, `UPDATEDBY` e `DELETEDBY`: `'userid'` (padrão), `'login'` ou `'usercustomcode'`. | **Deve aparecer comentada na Model quando usar o padrão `'userid'`, deixando explícitos os outros valores possíveis.** Descomente apenas para `'login'` ou `'usercustomcode'`. **Somente no Template.** |

> [!IMPORTANT]
> - **Ordem das constantes:** siga sempre a ordem de [PessoaExample.php](../adianti_persistence/examples/PessoaExample.php) (`TABLENAME`/`PRIMARYKEY`/`IDPOLICY` → `CREATEDAT`/`UPDATEDAT`/`DELETEDAT` → `CREATEDBY`/`UPDATEDBY`/`DELETEDBY` → `CREATEDIN` → `//const USERBYATT`).
> - **`USERBYATT` comentada por padrão:** como o `TRecord` já assume `'userid'` como padrão, a constante deve ficar comentada na Model (`//const USERBYATT  = 'userid';         // 'userid' (padrão) | 'login' | 'usercustomcode'`) para documentar explicitamente as outras opções.
> - **Todas** as colunas referenciadas nas constantes acima precisam estar declaradas em `parent::addAttribute(...)` no construtor da Model (na ordem: FKs, campos normais, timestamps e auditoria).
> - `DELETEDBY` **só funciona** em conjunto com `DELETEDAT` (Soft Delete).
> - Para regras gerais de criação de Models (`set_`/`get_`, `_to_string`, `checkDependencies`, Hooks), siga a skill [adianti_persistence](../adianti_persistence/SKILL.md).

### 3. Exemplo de Model Convertida (Padrão `PessoaExample.php`)

```php
<?php

class Cliente extends TRecord
{
    const TABLENAME  = 'cliente';
    const PRIMARYKEY = 'id';
    const IDPOLICY   = 'serial'; // {max, serial, uuid, uuid7}

    // Campos automáticos de timestamp / Soft Delete
    const CREATEDAT  = 'created_at';
    const UPDATEDAT  = 'updated_at';
    const DELETEDAT  = 'deleted_at';

    // Auditoria automática de usuário e unidade (padrão nativo do Adianti Template)
    const CREATEDBY  = 'created_by';
    const UPDATEDBY  = 'updated_by';
    const DELETEDBY  = 'deleted_by';

    const CREATEDIN  = 'system_unit_id'; // Grava TSession::getValue('userunitid') no INSERT
    //const USERBYATT  = 'userid';         // 'userid' (padrão) | 'login' | 'usercustomcode'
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
Após revisar o relatório do `--dry-run`, execute sem `--dry-run` para converter os nomes, reordenar as constantes conforme [PessoaExample.php](../adianti_persistence/examples/PessoaExample.php) e incluir `//const USERBYATT` quando ausente:

```powershell
# Padrão: converte, ordena e insere '//const USERBYATT = 'userid';' comentada (ou ativa se inferir 'login')
python .agent/skills/madbuilder2adianti/scripts/convert_models.py --path "system/app/model" --recursive

# Forçando explicitamente USERBYATT ('userid' comentada; 'login' ou 'usercustomcode' ativa)
python .agent/skills/madbuilder2adianti/scripts/convert_models.py --path "system/app/model" --recursive --userbyatt userid
```

#### Argumentos do Script [convert_models.py](./scripts/convert_models.py)

| Argumento | Descrição |
| :--- | :--- |
| `--path`, `-p` | Caminho de um arquivo `.php` ou diretório de Models (obrigatório). |
| `--recursive`, `-r` | Percorre subdiretórios recursivamente. |
| `--dry-run` | Apenas simula e exibe o relatório de mudanças e alertas, sem modificar arquivos. |
| `--userbyatt` | Define explicitamente o valor de `USERBYATT` (`userid` inserida comentada; `login` ou `usercustomcode` inserida ativa). |
| `--no-add-userbyatt` | Não insere `USERBYATT` automaticamente quando ela estiver ausente. |
| `--no-reorder` | Não reordena constantes nem `parent::addAttribute()`. |
| `--no-reorder-attributes` | Mantém a reordenação das constantes, mas não reordena `parent::addAttribute()` em `__construct()`. |

> [!TIP]
> O script **ignora linhas comentadas** (exceto reconhecer `//const USERBYATT` para não duplicar), **comenta automaticamente** `const USERBYATT = 'userid';` quando já existir ativa com o valor padrão, **preserva as quebras de linha originais** (`CRLF`/`LF`), **reordena as constantes de auditoria e os `parent::addAttribute()` simples conforme `PessoaExample.php`** (pulando `addAttribute` multi-linha com callbacks por segurança) e emite alertas automáticos quando detectar:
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
- [ ] Constantes ordenadas exatamente conforme [PessoaExample.php](../adianti_persistence/examples/PessoaExample.php): `TABLENAME`/`PRIMARYKEY`/`IDPOLICY` → `CREATEDAT`/`UPDATEDAT`/`DELETEDAT` → `CREATEDBY`/`UPDATEDBY`/`DELETEDBY` → `CREATEDIN` → `//const USERBYATT`
- [ ] `//const USERBYATT  = 'userid';         // 'userid' (padrão) | 'login' | 'usercustomcode'` presente **comentada** (ou ativa apenas se usar `'login'`/`'usercustomcode'`)
- [ ] `DELETEDAT` presente sempre que houver `DELETEDBY`
- [ ] Todas as colunas de auditoria e unidade presentes em `parent::addAttribute(...)`
- [ ] Revisão dos padrões complementares de `TRecord` conforme [adianti_persistence](../adianti_persistence/SKILL.md)
