---
name: adianti-migration
description: Automatiza e padroniza a criação e execução de Migrations PHP no Adianti Framework com o subsistema FormDin 5 (FormDinMigration, FormDinMigrationRunner, versionamento V00x, helpers de schema DDL multi-SGBD, CLI e Web). TRIGGER: migration, criar migration, nova migration, FormDinMigration, FormDinMigrationRunner, db_migrations, run_migrations.php, V001, V028, rollback migration, schema migration.
---

# 🚀 Adianti & FormDin 5 Migrations

> [!NOTE]
> **Atualizado e projetado para o Adianti Framework 8.7+ e FormDin 5.**
> No projeto, o versionamento e a evolução do esquema de banco de dados são gerenciados pelo subsistema **FormDinMigration** (`system/app/lib/widget/FormDin5/migration/`). Toda migration reside em `system/app/database/migrations/` e **DEVE estender obrigatoriamente a classe `FormDinMigration`**.

> [!IMPORTANT]
> **Dependência de Versão do FormDin:**
> O subsistema de migrations depende do **FormDin v5.12.2 ou superior**.
> Para verificar a versão instalada programaticamente, utilize a classe `FormDinHelper` (`system/app/lib/widget/FormDin5/helpers/FormDinHelper.class.php`):
> - Constante de versão: `FormDinHelper::FORMDIN_VERSION`
> - Método de leitura: `FormDinHelper::version()`
> - Checagem de compatibilidade mínima: `FormDinHelper::versionMinimum('5.12.2')` *(retorna `true` se a versão atual for compatível)*.

---

## 📚 Referências Sob Demanda (`references/`)

| Quando consultar | Arquivo de Referência |
| :--- | :--- |
| Catálogo completo de helpers de schema (`tableExists`, `columnExists`, `addColumn`, `dropColumn`, `createOrReplaceView`), exemplos de tabelas com auditoria e permissões | [migration_helpers_guide.md](./references/migration_helpers_guide.md) |

---

## 📐 1. Padrões Técnicos Obrigatórios

| Regra | Diretriz no Projeto |
| :--- | :--- |
| **Classe Base** | **`FormDinMigration`** (NUNCA use `Migration` simples). |
| **Diretório** | `system/app/database/migrations/` |
| **Nomenclatura do Arquivo** | `V<NUMERO><NomeDaAcao>.php` (ex: `V029CreateContratoTable.php`). |
| **Nome da Classe PHP** | **Idêntico** ao nome do arquivo sem o `.php` (ex: `class V029CreateContratoTable extends FormDinMigration`). |
| **Tabela de Controle** | `db_migrations` (mantida no banco `'permission'`). |
| **Bancos de Dados (`Constantes`)** | `Constantes::DATABASE_GESTAOCD` (`'erpcertificadodigital'`), `Constantes::DATABASE_PERMISSION` (`'permission'`) ou `Constantes::DATABASE_LOG` (`'log'`). |
| **Versão Mínima FormDin** | **FormDin v5.12.2+** (validado via `FormDinHelper::versionMinimum('5.12.2')` ou `FormDinHelper::version()`). |
| **Próxima Versão** | A versão mais recente existente é a **`V028`**. A próxima migration a ser criada é a **`V029`**. |

---

## 🏗️ 2. Estrutura Canônica de uma Migration

Toda migration no projeto deve implementar os seguintes métodos abstratos:

```php
<?php
// system/app/database/migrations/V<NUMERO><NomeDaAcao>.php

class V<NUMERO><NomeDaAcao> extends FormDinMigration
{
    /** Identificador único da versão (ex: 'V029') */
    public function getVersion(): string { return 'V<NUMERO>'; }

    /** Descrição amigável do objetivo da migration */
    public function getDescription(): string
    {
        return '<Descrição clara da alteração>';
    }

    /** Conexão de banco de dados onde a migration será executada */
    public function getDatabase(): string 
    { 
        return Constantes::DATABASE_GESTAOCD; // ou Constantes::DATABASE_PERMISSION
    }

    /** Versão semântica do sistema requerida (ex: '2.3.4') */
    public function getSystemVersion(): string 
    { 
        return '2.3.4'; 
    }

    /** Aplica as alterações de banco de dados */
    public function up(): void
    {
        TTransaction::open($this->getDatabase());
        $conn = TTransaction::get();

        echo "    Executando DDL/DML...\n";
        $conn->exec("...");

        TTransaction::close();
    }

    /** Reverte as alterações de banco de dados */
    public function down(): void
    {
        TTransaction::open($this->getDatabase());
        $conn = TTransaction::get();

        echo "    Revertendo DDL/DML...\n";
        $conn->exec("...");

        TTransaction::close();
    }
}
```

> [!CAUTION]
> **Atenção sobre DDL no MySQL/MariaDB:** Instruções DDL (`CREATE TABLE`, `ALTER TABLE`, `DROP COLUMN`) realizam *implicit commit* no MySQL e não podem ser desfeitas via rollback transacional. O método `down()` serve como procedimento de reversão manual explícito.

---

## 🛠️ 3. Helpers de Abstração Multi-SGBD da `FormDinMigration`

A classe base `FormDinMigration` disponibiliza helpers para manter as migrations portáveis (suportando MySQL, PostgreSQL, SQLite, SQL Server, Oracle e Firebird):

```php
// Verificação de existência prévia (Idempotência)
if (!$this->tableExists('minha_tabela')) {
    $this->executeSql("CREATE TABLE minha_tabela (...)");
}

if (!$this->columnExists('minha_tabela', 'nova_coluna')) {
    $this->addColumn('minha_tabela', 'nova_coluna', 'VARCHAR(100) NULL');
}

// Manipulação segura de Views
$this->createOrReplaceView('vw_relatorio', 'SELECT id, nome FROM minha_tabela');
$this->dropView('vw_relatorio_antigo');

// Checagem de SGBD ativo
if ($this->isMysql()) {
    // SQL específico MySQL
}
```

---

## 💻 4. Execução e Gerenciamento (`run_migrations.php`)

O runner oficial do projeto é o `FormDinMigrationRunner`, acionado pelo entry point `run_migrations.php`:

### 4.1. Via Linha de Comando (CLI)

```bash
# Executa todas as migrations pendentes
php run_migrations.php

# Exibe tabela detalhada de status (versão, classe, banco, data de execução, status)
php run_migrations.php --status

# Reverte a última migration aplicada
php run_migrations.php --rollback

# Reverte as últimas N migrations
php run_migrations.php --rollback 3

# Reverte até uma versão específica
php run_migrations.php --to=V010

# Reset completo de todas as migrations
php run_migrations.php --reset
```

### 4.2. Via Navegador (Interface Web)

1. Faça login na aplicação como `admin`.
2. Acesse `http://localhost/gestorcd_ad8/run_migrations.php`.
3. Insira o token de segurança configurado em `general[token]` do `application.php`/`application.ini`.
4. Visualize o status e acione os botões de execução ou rollback.

---

## 🎯 5. Regras Específicas por Tipo de Migration

### 5.1. Migrations de Permissões (`permission`)
- Use sempre `Constantes::DATABASE_PERMISSION`.
- Siga as regras da skill [adianti-permission](../adianti-permission/SKILL.md) gerando chaves primárias via `(SELECT COALESCE(MAX(id), 0) + 1 FROM ...)`.
- Insira em `system_program` e conceda acesso ao grupo desejado em `system_group_program`.
- No método `down()`, remova primeiro o vínculo em `system_group_program` e em seguida o registro em `system_program`.

### 5.2. Migrations de Negócio (`erpcertificadodigital`)
- Use `Constantes::DATABASE_GESTAOCD`.
- Inclua as colunas padrão de auditoria e soft delete conforme [adianti_persistence](../adianti_persistence/SKILL.md):
  - `system_user_id_include INT`, `dt_include DATETIME`
  - `system_user_id_update INT`, `dt_update DATETIME`
  - `system_user_id_del INT`, `dt_del DATETIME`

---

## 🏁 Checklist para Criação de Novas Migrations

- [ ] **Herança correta**: A classe estende `FormDinMigration`?
- [ ] **Versão sequencial**: O número `VXXX` foi calculado com base no último arquivo existente em `system/app/database/migrations/`?
- [ ] **Nome da classe**: O nome da classe é exatamente idêntico ao nome do arquivo sem o `.php`?
- [ ] **Métodos abstratos**: Implementou `getVersion()`, `getDescription()`, `getDatabase()`, `getSystemVersion()`, `up()` e `down()`?
- [ ] **Conexão correta**: Utilizou as constantes de banco (`Constantes::DATABASE_GESTAOCD` ou `Constantes::DATABASE_PERMISSION`)?
- [ ] **Rollback completo**: O método `down()` desfaz fielmente todas as alterações executadas no `up()`?
- [ ] **Testado via CLI**: Executou `php run_migrations.php --status` ou `php run_migrations.php` para validar a sintaxe?
