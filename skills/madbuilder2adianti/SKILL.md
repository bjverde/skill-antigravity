---
name: madbuilder2adianti
description: Converte e padroniza arquivos gerados pelo MadBuilder v4 (especialmente Models em app/model) para o padrão nativo do Adianti Framework 8 / Template, incluindo auditoria automática, soft delete, unidade, comentários padrão e ordenação de constantes e addAttribute conforme PessoaExample.php, com script Python de conversão em lote.
---

# Skill: MadBuilder v4 para Adianti Framework 8 (`madbuilder2adianti`)

> [!NOTE]
> Após a separação entre o **MadBuilder v4** e o **Adianti Framework 8**, algumas convenções geradas pelo MadBuilder (especialmente constantes de auditoria automática nas Models) diferem dos nomes esperados pelo `TRecord` nativo do Adianti. Esta skill define o playbook determinístico e a automação em Python para migrar, padronizar comentários e ordenar constantes e `addAttribute()` seguindo rigorosamente [PessoaExample.php](../adianti_persistence/examples/PessoaExample.php).

---

## 📐 Padrões Técnicos

### 1. Tabela De → Para de Constantes de Auditoria (Models `TRecord`)

| MadBuilder v4 | Adianti Framework 8 (Template) | Comportamento no Adianti 8 |
| :--- | :--- | :--- |
| `CREATED_BY_USER_ID` | `CREATEDBY` + `//const USERBYATT  = 'userid';` | Grava o ID do usuário logado (`TSession::getValue('userid')`) no `INSERT` (padrão). |
| `UPDATED_BY_USER_ID` | `UPDATEDBY` + `//const USERBYATT  = 'userid';` | Grava o ID do usuário logado no `UPDATE` (padrão). |
| `DELETED_BY_USER_ID` | `DELETEDBY` + `//const USERBYATT  = 'userid';` | Grava o ID do usuário logado no Soft Delete (`delete()` com `DELETEDAT`). |
| `CREATED_BY` | `CREATEDBY` + `const USERBYATT  = 'login';` | Quando o MadBuilder gravava o **login** na criação (descomentada por fugir do padrão). |
| `UPDATED_BY` | `UPDATEDBY` + `const USERBYATT  = 'login';` | Quando o MadBuilder gravava o **login** na alteração. |
| `DELETED_BY` | `DELETEDBY` + `const USERBYATT  = 'login';` | Quando o MadBuilder gravava o **login** na exclusão lógica. |
| `CREATED_BY_UNIT_ID` | `CREATEDIN` | Grava a unidade logada (`TSession::getValue('userunitid')`) no `INSERT`. |
| `UPDATED_BY_UNIT_ID` / `DELETED_BY_UNIT_ID` | *Sem constante nativa* | Requer implementação manual via hook `onBeforeStore` / `onBeforeDelete`. |

### 2. Ordem Obrigatória e Comentários Padrão (`PessoaExample.php`)

Baseado no Livro do Adianti 8 (seção **3.3.3 Campos automáticos**, págs. 49–50, e **3.3.11 Soft Deletes**, pág. 61), em `TRecord.php` e no modelo [PessoaExample.php](../adianti_persistence/examples/PessoaExample.php). Cada constante que existir na Model deve seguir **exatamente** esta ordem e comentário:

| Ordem | Constante | Comentário Obrigatório (`PessoaExample.php`) |
| :---: | :--- | :--- |
| 1 | `TABLENAME` / `PRIMARYKEY` / `IDPOLICY` | Em `IDPOLICY`: `// {max, serial, uuid, uuid7}` |
| 2 | `CREATEDBY` | `// Auditoria automática de usuário que incluiu o registro` |
| 3 | `CREATEDAT` | `// Auditoria automática de data e hora de inclusão do registro` |
| 4 | `UPDATEDBY` | `// Auditoria automática de usuário que alterou o registro` |
| 5 | `UPDATEDAT` | `// Auditoria automática de data e hora de alteração do registro` |
| 6 | `DELETEDBY` | `// Auditoria automática de usuário que excluiu o registro (softdelete)` |
| 7 | `DELETEDAT` | `// Auditoria automática de data e hora de exclusão do registro (softdelete)` |
| 8 | `CREATEDIN` | `// Grava TSession::getValue('userunitid') no INSERT` *(separado por linha em branco do bloco acima)* |
| 9 | `//const USERBYATT` | `// 'userid' (padrão) \| 'login' \| 'usercustomcode'` *(comentada quando usa o padrão `'userid'`; ativa apenas para `'login'` ou `'usercustomcode'`)* |

### 3. Ordem Obrigatória dos `parent::addAttribute()` no `__construct()`

Para os atributos existentes na tabela, seguir a ordem de [PessoaExample.php](../adianti_persistence/examples/PessoaExample.php):
1. FKs de domínio (`*_id`, exceto unidade/auditoria)
2. Campos normais da tabela
3. Coluna de `CREATEDIN` (ex: `system_unit_id`)
4. Timestamps / Soft Delete: `CREATEDAT`, `UPDATEDAT`, `DELETEDAT`
5. Auditoria de usuário: `CREATEDBY`, `UPDATEDBY`, `DELETEDBY`

> [!IMPORTANT]
> - **Apenas as constantes e colunas que existem na Model** devem ser padronizadas — o script verifica cada uma individualmente.
> - **`USERBYATT` comentada por padrão:** como o `TRecord` já assume `'userid'`, a constante deve aparecer comentada (`//const USERBYATT  = 'userid';       // 'userid' (padrão) | 'login' | 'usercustomcode'`) para manter explícitas as outras opções.
> - **Comentários em todas as constantes:** toda constante de auditoria, unidade e `IDPOLICY` deve exibir o comentário padrão de `PessoaExample.php`.
> - `DELETEDBY` **só funciona** em conjunto com `DELETEDAT` (Soft Delete).
> - Para regras gerais de criação de Models (`set_`/`get_`, `_to_string`, `checkDependencies`, Hooks), siga a skill [adianti_persistence](../adianti_persistence/SKILL.md).

### 4. Exemplo de Model Convertida (Padrão `PessoaExample.php`)

```php
<?php

class Cliente extends TRecord
{
    const TABLENAME  = 'cliente';
    const PRIMARYKEY = 'id';
    const IDPOLICY   = 'serial'; // {max, serial, uuid, uuid7}

    const CREATEDBY  = 'created_by'; // Auditoria automática de usuário que incluiu o registro
    const CREATEDAT  = 'created_at'; // Auditoria automática de data e hora de inclusão do registro
    const UPDATEDBY  = 'updated_by'; // Auditoria automática de usuário que alterou o registro
    const UPDATEDAT  = 'updated_at'; // Auditoria automática de data e hora de alteração do registro
    const DELETEDBY  = 'deleted_by'; // Auditoria automática de usuário que excluiu o registro (softdelete)
    const DELETEDAT  = 'deleted_at'; // Auditoria automática de data e hora de exclusão do registro (softdelete)

    const CREATEDIN  = 'system_unit_id'; // Grava TSession::getValue('userunitid') no INSERT
    //const USERBYATT  = 'userid';       // 'userid' (padrão) | 'login' | 'usercustomcode'

    public function __construct($id = NULL, $callObjectLoad = TRUE)
    {
        parent::__construct($id, $callObjectLoad);
        parent::addAttribute('tipo_cliente_id');
        parent::addAttribute('nome');
        parent::addAttribute('email');
        parent::addAttribute('system_unit_id');
        parent::addAttribute('created_at');
        parent::addAttribute('updated_at');
        parent::addAttribute('deleted_at');
        parent::addAttribute('created_by');
        parent::addAttribute('updated_by');
        parent::addAttribute('deleted_by');
    }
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
Após revisar o relatório do `--dry-run`, execute sem `--dry-run`:

```powershell
# Padrão: converte, padroniza comentários, ordena constantes e addAttribute() conforme PessoaExample.php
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
| `--userbyatt` | Define explicitamente o valor de `USERBYATT` (`userid` comentada; `login` ou `usercustomcode` ativa). |
| `--no-add-userbyatt` | Não insere `USERBYATT` automaticamente quando ela estiver ausente. |
| `--no-reorder` | Não reordena constantes nem `parent::addAttribute()`. |
| `--no-reorder-attributes` | Mantém a reordenação das constantes, mas não reordena `parent::addAttribute()` em `__construct()`. |

> [!TIP]
> O script verifica cada constante de auditoria e cada `parent::addAttribute()` existente na Model e aplica o modelo de `PessoaExample.php` (incluindo os comentários padrão em todas as constantes e `//const USERBYATT` comentada para `'userid'`). Também ignora linhas comentadas, preserva `CRLF`/`LF`, pula `addAttribute()` multi-linha com callbacks por segurança e emite alertas quando detectar:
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
- [ ] Constantes ordenadas e comentadas exatamente conforme [PessoaExample.php](../adianti_persistence/examples/PessoaExample.php): `TABLENAME`/`PRIMARYKEY`/`IDPOLICY` → `CREATEDBY`/`CREATEDAT`/`UPDATEDBY`/`UPDATEDAT`/`DELETEDBY`/`DELETEDAT` → `CREATEDIN`, `//const USERBYATT`
- [ ] `//const USERBYATT  = 'userid';       // 'userid' (padrão) | 'login' | 'usercustomcode'` presente **comentada** (ou ativa apenas se usar `'login'`/`'usercustomcode'`)
- [ ] `parent::addAttribute(...)` presentes para todas as colunas e ordenados conforme `PessoaExample.php` (FKs de domínio → campos normais → `CREATEDIN` → timestamps → auditoria de usuário)
- [ ] `DELETEDAT` presente sempre que houver `DELETEDBY`
- [ ] Revisão dos padrões complementares de `TRecord` conforme [adianti_persistence](../adianti_persistence/SKILL.md)
